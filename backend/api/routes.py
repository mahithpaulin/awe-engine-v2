"""AWE Engine v2 - REST and WebSocket API routes"""
import asyncio
import json
import logging
import uuid
from typing import Optional
from fastapi import APIRouter, WebSocket, HTTPException, Header
from pydantic import BaseModel

from awe.config import config
from awe.models import ErrorResponse, PlayerSession
from awe.metrics import metrics
from awe.world_manager import MultiplayerWorldManager
from api.ws import ConnectionManager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/awe", tags=["awe"])

# Global state (injected from main.py)
world_manager: Optional[MultiplayerWorldManager] = None
connection_manager: Optional[ConnectionManager] = None


def set_global_state(wm: MultiplayerWorldManager, cm: ConnectionManager) -> None:
    """Inject global state from main.py"""
    global world_manager, connection_manager
    world_manager = wm
    connection_manager = cm


class GenerateChunkRequest(BaseModel):
    """Request to generate a specific chunk"""
    chunk_x: int
    chunk_y: int
    biome: Optional[str] = None
    difficulty: Optional[int] = None


class PlayerMoveRequest(BaseModel):
    """Update player position"""
    chunk_x: int
    chunk_y: int
    x: float
    y: float


class WebSocketMessage(BaseModel):
    """WebSocket message from client"""
    type: str
    data: dict = {}


# ============================================================================
# REST Endpoints
# ============================================================================

@router.get("/metrics")
async def get_metrics(x_request_id: str = Header(None)):
    """Get current engine metrics"""
    if not x_request_id:
        x_request_id = str(uuid.uuid4())
    
    return {
        "request_id": x_request_id,
        "metrics": metrics.to_dict()
    }


@router.get("/world/players")
async def get_players(x_request_id: str = Header(None)):
    """Get all active player sessions"""
    if not x_request_id:
        x_request_id = str(uuid.uuid4())
    
    if not world_manager:
        raise HTTPException(status_code=500, detail="World manager not initialized")
    
    players = [
        {
            "player_id": p.player_id,
            "chunk_x": p.chunk_x,
            "chunk_y": p.chunk_y,
            "x": p.x,
            "y": p.y,
            "connected_at": p.connected_at,
            "last_seen": p.last_seen
        }
        for p in world_manager._players.values()
    ]
    
    return {
        "request_id": x_request_id,
        "players": players,
        "count": len(players)
    }


@router.get("/world/state")
async def get_world_state(x_request_id: str = Header(None)):
    """Get current world state snapshot"""
    if not x_request_id:
        x_request_id = str(uuid.uuid4())
    
    if not world_manager:
        raise HTTPException(status_code=500, detail="World manager not initialized")
    
    state = world_manager.world_state_snapshot()
    state["request_id"] = x_request_id
    
    return state


@router.get("/chunk/{chunk_x}/{chunk_y}/blueprint")
async def get_blueprint(chunk_x: int, chunk_y: int, x_request_id: str = Header(None)):
    """Get cached or generated blueprint for a chunk"""
    if not x_request_id:
        x_request_id = str(uuid.uuid4())
    
    if not world_manager:
        raise HTTPException(status_code=500, detail="World manager not initialized")
    
    try:
        # Check cache
        coord = (chunk_x, chunk_y)
        blueprint = world_manager._blueprint_cache.get(coord)
        
        if not blueprint:
            # Generate
            from awe.rule_engine import RuleEngine
            seed = MultiplayerWorldManager._derive_seed(chunk_x, chunk_y)
            biome = MultiplayerWorldManager._derive_biome(chunk_x, chunk_y, seed)
            difficulty = MultiplayerWorldManager._derive_difficulty(chunk_x, chunk_y)
            constraints = RuleEngine.generate_constraints(difficulty, biome)
            blueprint = await world_manager.ai_designer.design_chunk(
                chunk_x, chunk_y, biome, difficulty, constraints
            )
        
        return {
            "request_id": x_request_id,
            "chunk_x": chunk_x,
            "chunk_y": chunk_y,
            "biome": blueprint.biome,
            "difficulty": blueprint.difficulty,
            "node_count": blueprint.node_count,
            "structure_count": len(blueprint.structures),
            "npc_count": len(blueprint.npcs),
            "event_count": len(blueprint.events)
        }
    except Exception as e:
        logger.error(f"Error getting blueprint for ({chunk_x}, {chunk_y}): {e}")
        error = ErrorResponse(
            error="BLUEPRINT_GENERATION_FAILED",
            message=str(e),
            request_id=x_request_id,
            chunk_x=chunk_x,
            chunk_y=chunk_y
        )
        raise HTTPException(status_code=500, detail=error.to_dict())


@router.get("/chunk/{chunk_x}/{chunk_y}/rendered")
async def get_rendered_chunk(chunk_x: int, chunk_y: int, x_request_id: str = Header(None)):
    """Get rendered chunk if active"""
    if not x_request_id:
        x_request_id = str(uuid.uuid4())
    
    if not world_manager:
        raise HTTPException(status_code=500, detail="World manager not initialized")
    
    coord = (chunk_x, chunk_y)
    chunk = world_manager._rendered.get(coord)
    
    if not chunk:
        error = ErrorResponse(
            error="CHUNK_NOT_ACTIVE",
            message=f"Chunk ({chunk_x}, {chunk_y}) is not currently active",
            request_id=x_request_id,
            chunk_x=chunk_x,
            chunk_y=chunk_y
        )
        raise HTTPException(status_code=404, detail=error.to_dict())
    
    return {
        "request_id": x_request_id,
        "chunk_id": chunk.chunk_id,
        "chunk_x": chunk.chunk_x,
        "chunk_y": chunk.chunk_y,
        "state": chunk.state.value,
        "biome": chunk.biome,
        "difficulty": chunk.difficulty,
        "theme": chunk.theme,
        "structures": [
            {
                "id": s.structure_id,
                "prefab": s.prefab_path,
                "x": s.x,
                "y": s.y,
                "rotation": s.rotation,
                "scale": s.scale
            }
            for s in chunk.structures
        ],
        "npcs": [
            {
                "id": n.npc_id,
                "role": n.role,
                "faction": n.faction,
                "x": n.x,
                "y": n.y,
                "health": n.health
            }
            for n in chunk.npcs
        ]
    }


@router.post("/world/players/cleanup")
async def cleanup_stale_players(x_request_id: str = Header(None)):
    """Manually trigger stale player cleanup"""
    if not x_request_id:
        x_request_id = str(uuid.uuid4())
    
    if not world_manager or not connection_manager:
        raise HTTPException(status_code=500, detail="World manager not initialized")
    
    import time
    now = time.time()
    stale = [
        pid for pid, session in world_manager._players.items()
        if now - session.last_seen > config.player_timeout_s
    ]
    
    for pid in stale:
        world_manager.leave(pid)
        await connection_manager.disconnect(pid)
        logger.info(f"Evicted stale player: {pid}")
    
    return {
        "request_id": x_request_id,
        "evicted_count": len(stale),
        "player_ids": stale
    }


# ============================================================================
# WebSocket Endpoint
# ============================================================================

@router.websocket("/ws/{player_id}")
async def websocket_endpoint(websocket: WebSocket, player_id: str):
    """WebSocket endpoint for real-time multiplayer communication"""
    if not world_manager or not connection_manager:
        await websocket.close(code=1011, reason="Server not initialized")
        return
    
    await connection_manager.connect(player_id, websocket)
    world_manager.join(player_id)
    
    # Heartbeat task
    async def heartbeat():
        """Send periodic heartbeats to detect stale connections"""
        try:
            while True:
                await asyncio.sleep(config.heartbeat_interval_s)
                await connection_manager.send(
                    player_id,
                    {"type": "ping", "ts": asyncio.get_event_loop().time()}
                )
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.warning(f"Heartbeat error for {player_id}: {e}")
    
    heartbeat_task = asyncio.create_task(heartbeat())
    
    try:
        while True:
            # BUG FIX #10: Guard receive_json against bad JSON
            try:
                data = await websocket.receive_json()
            except json.JSONDecodeError:
                await connection_manager.send(
                    player_id,
                    {"type": "error", "message": "Invalid JSON"}
                )
                continue
            except Exception as e:
                logger.info(f"WebSocket error for {player_id}: {e}")
                break
            
            msg_type = data.get("type", "")
            msg_data = data.get("data", {})
            
            # Handle different message types
            if msg_type == "join":
                chunk_x = msg_data.get("chunk_x", 0)
                chunk_y = msg_data.get("chunk_y", 0)
                # BUG FIX #9: Only join if not already joined
                if not world_manager.get_player(player_id):
                    world_manager.join(player_id, chunk_x, chunk_y)
                
                await connection_manager.send(
                    player_id,
                    {"type": "joined", "player_id": player_id}
                )
            
            elif msg_type == "move":
                chunk_x = msg_data.get("chunk_x")
                chunk_y = msg_data.get("chunk_y")
                x = msg_data.get("x", 0)
                y = msg_data.get("y", 0)
                
                if chunk_x is not None and chunk_y is not None:
                    world_manager.update_player_position(player_id, chunk_x, chunk_y, x, y)
                    
                    # Broadcast player update
                    await connection_manager.broadcast({
                        "type": "player_moved",
                        "player_id": player_id,
                        "chunk_x": chunk_x,
                        "chunk_y": chunk_y,
                        "x": x,
                        "y": y
                    })
            
            elif msg_type == "state_request":
                state = world_manager.world_state_snapshot()
                await connection_manager.send(
                    player_id,
                    {"type": "world_state", "data": state}
                )
            
            elif msg_type == "pong":
                # Client acknowledged heartbeat
                pass
            
            else:
                logger.warning(f"Unknown message type from {player_id}: {msg_type}")
    
    except Exception as e:
        logger.error(f"WebSocket error for {player_id}: {e}")
    
    finally:
        heartbeat_task.cancel()
        world_manager.leave(player_id)
        await connection_manager.disconnect(player_id)
