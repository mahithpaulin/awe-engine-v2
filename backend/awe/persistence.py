"""AWE Engine v2 - PostgreSQL persistence layer"""
import json
import logging
from typing import Optional
import asyncpg
from awe.models import RenderedChunk, ChunkState

logger = logging.getLogger(__name__)


class PostgresPersistence:
    """Async PostgreSQL persistence for chunks and blueprints"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.pool: Optional[asyncpg.Pool] = None
    
    async def connect(self) -> None:
        """Initialize connection pool"""
        self.pool = await asyncpg.create_pool(
            self.database_url,
            min_size=5,
            max_size=20,
            command_timeout=60
        )
        logger.info("PostgreSQL connection pool initialized")
    
    async def disconnect(self) -> None:
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("PostgreSQL connection pool closed")
    
    async def init_schema(self) -> None:
        """Initialize database schema"""
        if not self.pool:
            raise RuntimeError("Connection pool not initialized")
        
        async with self.pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    chunk_x INT NOT NULL,
                    chunk_y INT NOT NULL,
                    state TEXT NOT NULL,
                    biome TEXT NOT NULL,
                    difficulty INT NOT NULL,
                    theme TEXT NOT NULL,
                    seed INT NOT NULL,
                    data JSONB NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP NOT NULL,
                    INDEX chunks_coords (chunk_x, chunk_y),
                    INDEX chunks_state (state)
                )
            """)
            
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS blueprint_cache (
                    cache_key TEXT PRIMARY KEY,
                    chunk_x INT NOT NULL,
                    chunk_y INT NOT NULL,
                    data JSONB NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    expires_at TIMESTAMP NOT NULL,
                    INDEX blueprint_coords (chunk_x, chunk_y),
                    INDEX blueprint_expires (expires_at)
                )
            """)
            
            logger.info("Database schema initialized")
    
    async def load_chunk(self, chunk_x: int, chunk_y: int) -> Optional[dict]:
        """Load chunk data from database"""
        if not self.pool:
            return None
        
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT data FROM chunks WHERE chunk_x = $1 AND chunk_y = $2",
                    chunk_x,
                    chunk_y
                )
                if row:
                    return row['data']
        except Exception as e:
            logger.error(f"Error loading chunk ({chunk_x}, {chunk_y}): {e}")
        
        return None
    
    async def save_chunk(self, chunk: RenderedChunk) -> None:
        """Save chunk data to database"""
        if not self.pool:
            return
        
        try:
            chunk_data = {
                "structures": [
                    {
                        "id": s.structure_id,
                        "prefab": s.prefab_path,
                        "x": s.x,
                        "y": s.y,
                        "rotation": s.rotation,
                        "scale": s.scale,
                        "metadata": s.metadata,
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
                        "health": n.health,
                        "metadata": n.metadata,
                    }
                    for n in chunk.npcs
                ],
                "memory": chunk.memory or {},
            }
            
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO chunks 
                    (chunk_id, chunk_x, chunk_y, state, biome, difficulty, theme, seed, data, created_at, updated_at)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, NOW(), NOW())
                    ON CONFLICT (chunk_id) DO UPDATE SET
                        state = $4,
                        data = $9,
                        updated_at = NOW()
                """,
                    chunk.chunk_id,
                    chunk.chunk_x,
                    chunk.chunk_y,
                    chunk.state.value,
                    chunk.biome,
                    chunk.difficulty,
                    chunk.theme,
                    chunk.seed,
                    json.dumps(chunk_data)
                )
        except Exception as e:
            logger.error(f"Error saving chunk {chunk.chunk_id}: {e}")
    
    async def save_blueprint(self, cache_key: str, chunk_x: int, chunk_y: int, 
                            blueprint_data: dict, ttl_hours: int = 24) -> None:
        """Save blueprint to cache"""
        if not self.pool:
            return
        
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO blueprint_cache 
                    (cache_key, chunk_x, chunk_y, data, created_at, expires_at)
                    VALUES ($1, $2, $3, $4, NOW(), NOW() + INTERVAL '1 hour' * $5)
                    ON CONFLICT (cache_key) DO UPDATE SET
                        data = $4,
                        expires_at = NOW() + INTERVAL '1 hour' * $5
                """,
                    cache_key,
                    chunk_x,
                    chunk_y,
                    json.dumps(blueprint_data),
                    ttl_hours
                )
        except Exception as e:
            logger.error(f"Error saving blueprint {cache_key}: {e}")
    
    async def load_blueprint(self, cache_key: str) -> Optional[dict]:
        """Load blueprint from cache if not expired"""
        if not self.pool:
            return None
        
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """SELECT data FROM blueprint_cache 
                       WHERE cache_key = $1 AND expires_at > NOW()""",
                    cache_key
                )
                if row:
                    return row['data']
        except Exception as e:
            logger.error(f"Error loading blueprint {cache_key}: {e}")
        
        return None
    
    async def cleanup_expired_blueprints(self) -> int:
        """Remove expired blueprints, return count deleted"""
        if not self.pool:
            return 0
        
        try:
            async with self.pool.acquire() as conn:
                result = await conn.execute(
                    "DELETE FROM blueprint_cache WHERE expires_at <= NOW()"
                )
                # asyncpg returns a string like "DELETE 5"
                count = int(result.split()[-1])
                logger.info(f"Cleaned up {count} expired blueprints")
                return count
        except Exception as e:
            logger.error(f"Error cleaning up blueprints: {e}")
            return 0
