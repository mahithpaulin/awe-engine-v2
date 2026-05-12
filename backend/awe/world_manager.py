"""AWE Engine v2 - World manager for chunk lifecycle and multiplayer coordination"""
import asyncio
import logging
import time
from collections import OrderedDict
from typing import Callable, Optional
from awe.models import (
    ChunkState, RenderedChunk, PlayerSession, Constraints, AIBlueprint
)
from awe.config import config
from awe.rule_engine import RuleEngine
from awe.ai_designer import AIDesigner
from awe.structure_builder import StructureBuilder
from awe.metrics import metrics

logger = logging.getLogger(__name__)


class MultiplayerWorldManager:
    """Manages world chunks, player sessions, and generation pipeline"""
    
    def __init__(
        self,
        ai_designer: AIDesigner,
        persist_load_fn: Optional[Callable] = None,
        persist_save_fn: Optional[Callable] = None
    ):
        self.ai_designer = ai_designer
        self.persist_load_fn = persist_load_fn
        self.persist_save_fn = persist_save_fn
        
        # Core state
        self._chunks: dict[tuple[int, int], RenderedChunk] = {}
        self._rendered: dict[tuple[int, int], RenderedChunk] = {}
        self._players: dict[str, PlayerSession] = {}
        
        # Generation state
        self._generation_locks: dict[tuple[int, int], asyncio.Lock] = {}
        self._blueprint_cache: OrderedDict[tuple[int, int], AIBlueprint] = OrderedDict()
        
        # Statistics
        self._last_tick = time.time()
    
    async def tick(self) -> None:
        """Main update loop: update required chunks, manage players"""
        now = time.time()
        
        # Calculate which chunks should be active
        required = self._all_required_chunks()
        
        # Load needed chunks
        for coord in required:
            if coord not in self._rendered:
                await self._load_chunk(coord[0], coord[1])
        
        # Unload unneeded chunks
        to_unload = [
            coord for coord in list(self._rendered.keys())
            if coord not in required
        ]
        for coord in to_unload:
            await self._unload_chunk(self._rendered[coord])
        
        self._last_tick = now
    
    def join(self, player_id: str, chunk_x: int = 0, chunk_y: int = 0) -> None:
        """Player joins world"""
        if player_id not in self._players:
            session = PlayerSession(
                player_id=player_id,
                chunk_x=chunk_x,
                chunk_y=chunk_y,
                x=32.0,
                y=32.0
            )
            self._players[player_id] = session
            metrics.ws_connections_total += 1
            logger.info(f"Player {player_id} joined at ({chunk_x}, {chunk_y})")
    
    def leave(self, player_id: str) -> None:
        """Player leaves world"""
        if player_id in self._players:
            del self._players[player_id]
            logger.info(f"Player {player_id} left")
    
    def get_player(self, player_id: str) -> Optional[PlayerSession]:
        """Get player session"""
        return self._players.get(player_id)
    
    def update_player_position(self, player_id: str, chunk_x: int, chunk_y: int, x: float, y: float) -> None:
        """Update player position"""
        if player_id in self._players:
            self._players[player_id].update_position(chunk_x, chunk_y, x, y)
    
    def world_state_snapshot(self) -> dict:
        """Get current world state for client"""
        chunks_data = []
        for coord, chunk in self._rendered.items():
            # BUG FIX #6: Avoid double dictionary lookup
            rendered = self._rendered.get(coord)
            if rendered:
                chunks_data.append({
                    "chunk_id": rendered.chunk_id,
                    "x": rendered.chunk_x,
                    "y": rendered.chunk_y,
                    "state": rendered.state.value,
                    "biome": rendered.biome,
                    "difficulty": rendered.difficulty,
                    "theme": rendered.theme,
                    "structures": len(rendered.structures),
                    "npcs": len(rendered.npcs)
                })
        
        players_data = [
            {
                "player_id": p.player_id,
                "chunk_x": p.chunk_x,
                "chunk_y": p.chunk_y,
                "x": p.x,
                "y": p.y,
                "connected_at": p.connected_at
            }
            for p in self._players.values()
        ]
        
        return {
            "timestamp": time.time(),
            "chunks": chunks_data,
            "players": players_data,
            "metrics": {
                "chunks_active": len(self._rendered),
                "chunks_total": len(self._chunks),
                "players_active": len(self._players)
            }
        }
    
    def _all_required_chunks(self) -> set[tuple[int, int]]:
        """Compute set of chunks that should be active"""
        required = set()
        
        # BUG FIX #7: If no players, preserve active chunks instead of unloading all
        if not self._players:
            return {
                coord for coord, chunk in self._chunks.items()
                if chunk.state in (ChunkState.ACTIVE, ChunkState.SIMULATED)
            }
        
        # Calculate chunks within render radius of all players
        for session in self._players.values():
            for dx in range(-config.render_radius, config.render_radius + 1):
                for dy in range(-config.render_radius, config.render_radius + 1):
                    required.add((session.chunk_x + dx, session.chunk_y + dy))
        
        return required
    
    async def _load_chunk(self, chunk_x: int, chunk_y: int) -> RenderedChunk:
        """Load or generate a chunk"""
        coord = (chunk_x, chunk_y)
        
        # Check if already loaded
        if coord in self._rendered:
            return self._rendered[coord]
        
        # BUG FIX: Per-chunk generation lock to prevent redundant work
        if coord not in self._generation_locks:
            self._generation_locks[coord] = asyncio.Lock()
        
        async with self._generation_locks[coord]:
            # Check again after acquiring lock
            if coord in self._rendered:
                return self._rendered[coord]
            
            chunk = RenderedChunk(
                chunk_x=chunk_x,
                chunk_y=chunk_y,
                chunk_id=f"chunk_{chunk_x}_{chunk_y}",
                state=ChunkState.LOADING
            )
            self._chunks[coord] = chunk
            self._rendered[coord] = chunk
            
            try:
                chunk.state = ChunkState.GENERATING
                
                # Load from persistence or generate
                loaded_data = None
                if self.persist_load_fn:
                    loaded_data = await self.persist_load_fn(chunk_x, chunk_y)
                
                if loaded_data:
                    # Restore from disk
                    chunk.structures = []
                    chunk.npcs = []
                    chunk.memory = loaded_data.get("memory", {})
                    logger.info(f"Restored chunk {chunk.chunk_id} from storage")
                else:
                    # Generate new chunk
                    seed = self._derive_seed(chunk_x, chunk_y)
                    biome = self._derive_biome(chunk_x, chunk_y, seed)
                    difficulty = self._derive_difficulty(chunk_x, chunk_y)
                    
                    # Check blueprint cache
                    cache_key = (chunk_x, chunk_y)
                    blueprint = self._blueprint_cache.get(cache_key)
                    
                    if blueprint:
                        metrics.blueprint_cache_hits += 1
                        logger.info(f"Blueprint cache hit for {chunk.chunk_id}")
                    else:
                        metrics.blueprint_cache_misses += 1
                        constraints = RuleEngine.generate_constraints(difficulty, biome)
                        blueprint = await self.ai_designer.design_chunk(
                            chunk_x, chunk_y, biome, difficulty, constraints
                        )
                        
                        # Cache blueprint
                        self._blueprint_cache[cache_key] = blueprint
                        if len(self._blueprint_cache) > config.blueprint_cache_size:
                            self._blueprint_cache.popitem(last=False)
                    
                    # Build rendered chunk
                    chunk = StructureBuilder.build_chunk(blueprint, seed)
                    chunk.chunk_x = chunk_x
                    chunk.chunk_y = chunk_y
                    chunk.chunk_id = f"chunk_{chunk_x}_{chunk_y}"
                    self._rendered[coord] = chunk
                    self._chunks[coord] = chunk
                
                chunk.state = ChunkState.ACTIVE
                metrics.chunks_generated_total += 1
                metrics.chunks_active = len(self._rendered)
                
                # Save to persistence
                if self.persist_save_fn:
                    await self.persist_save_fn(chunk)
                
                logger.info(f"Chunk {chunk.chunk_id} → ACTIVE")
                return chunk
            
            except Exception as e:
                logger.error(f"Error loading chunk ({chunk_x}, {chunk_y}): {e}")
                chunk.state = ChunkState.UNLOADED
                self._rendered.pop(coord, None)
                raise
    
    async def _unload_chunk(self, chunk: RenderedChunk) -> None:
        """Unload a chunk to simulated state"""
        coord = (chunk.chunk_x, chunk.chunk_y)
        
        # BUG FIX #5: Keep SIMULATED state while saving, only set UNLOADED after
        chunk.state = ChunkState.SIMULATED
        logger.info(f"Chunk {chunk.chunk_id} → SIMULATED")
        
        if self.persist_save_fn and chunk.memory:
            await self.persist_save_fn(chunk)
        
        self._rendered.pop(coord, None)
        
        chunk.state = ChunkState.UNLOADED
        logger.info(f"Chunk {chunk.chunk_id} → UNLOADED")
        
        metrics.chunks_active = len(self._rendered)
    
    @staticmethod
    def _derive_seed(chunk_x: int, chunk_y: int) -> int:
        """Deterministic seed from chunk coordinates"""
        return ((chunk_x * 73856093) ^ (chunk_y * 19349663)) & 0x7FFFFFFF
    
    @staticmethod
    def _derive_biome(chunk_x: int, chunk_y: int, seed: int) -> str:
        """Deterministic biome from coordinates"""
        biomes = ["forest", "desert", "mountain", "grassland", "swamp"]
        return biomes[seed % len(biomes)]
    
    @staticmethod
    def _derive_difficulty(chunk_x: int, chunk_y: int) -> int:
        """Deterministic difficulty from coordinates"""
        dist = abs(chunk_x) + abs(chunk_y)
        return min(10, max(1, 1 + (dist // 5)))
