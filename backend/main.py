"""AWE Engine v2 - Main FastAPI application"""
import asyncio
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from awe.config import config
from awe.ai_designer import AIDesigner
from awe.world_manager import MultiplayerWorldManager
from awe.persistence import PostgresPersistence
from api.ws import ConnectionManager
from api.routes import router, set_global_state

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global instances
persistence: PostgresPersistence = None
world_manager: MultiplayerWorldManager = None
connection_manager: ConnectionManager = None
ai_designer: AIDesigner = None


async def cleanup_stale_players():
    """Background task to clean up players who haven't sent heartbeat"""
    while True:
        try:
            await asyncio.sleep(config.player_cleanup_interval_s)
            now = time.time()
            stale = [
                pid for pid, session in world_manager._players.items()
                if now - session.last_seen > config.player_timeout_s
            ]
            for pid in stale:
                world_manager.leave(pid)
                await connection_manager.disconnect(pid)
                logger.info(f"Evicted stale player: {pid}")
        except Exception as e:
            logger.error(f"Error in cleanup_stale_players: {e}")


async def world_tick():
    """Background task for world simulation loop"""
    while True:
        try:
            await asyncio.sleep(0.1)  # ~10 ticks/second
            await world_manager.tick()
        except Exception as e:
            logger.error(f"Error in world_tick: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan context for startup/shutdown"""
    global persistence, world_manager, connection_manager, ai_designer
    
    logger.info("=== AWE Engine v2 Starting ===")
    
    # Initialize persistence
    persistence = PostgresPersistence(config.database_url)
    await persistence.connect()
    await persistence.init_schema()
    
    # Initialize AI designer
    api_key = os.getenv("GEMINI_API_KEY")
    ai_designer = AIDesigner(api_key=api_key)
    
    # Initialize world manager
    connection_manager = ConnectionManager()
    world_manager = MultiplayerWorldManager(
        ai_designer=ai_designer,
        persist_load_fn=persistence.load_chunk,
        persist_save_fn=persistence.save_chunk
    )
    
    # Wire up global state in routes
    set_global_state(world_manager, connection_manager)
    
    # Start background tasks
    cleanup_task = asyncio.create_task(cleanup_stale_players())
    tick_task = asyncio.create_task(world_tick())
    
    logger.info("AWE Engine v2 initialization complete")
    logger.info(f"  Database: {config.database_url}")
    logger.info(f"  Render radius: {config.render_radius}")
    logger.info(f"  Chunk size: {config.chunk_size}")
    
    yield  # Server is running
    
    # Shutdown
    logger.info("=== AWE Engine v2 Shutting Down ===")
    cleanup_task.cancel()
    tick_task.cancel()
    
    try:
        await asyncio.gather(cleanup_task, tick_task)
    except asyncio.CancelledError:
        pass
    
    await persistence.disconnect()
    logger.info("AWE Engine v2 shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="AWE Engine v2",
    description="Adaptive World Engine - Procedural Multiplayer Game World Generation",
    version="2.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request ID middleware
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """Add X-Request-ID to every response"""
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


# Error handling
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    logger.error(f"[{request_id}] Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": str(exc),
            "request_id": request_id
        }
    )


# Include routes
app.include_router(router)


# Mount static dashboard files
dashboard_path = Path(__file__).parent / "api" / "dashboard"
if dashboard_path.exists():
    app.mount("/dashboard", StaticFiles(directory=dashboard_path, html=True), name="dashboard")
    logger.info(f"Dashboard mounted at /dashboard from {dashboard_path}")
else:
    logger.warning(f"Dashboard directory not found: {dashboard_path}")


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "version": "2.0.0"}


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=config.log_level.lower()
    )
