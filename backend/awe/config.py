"""AWE Engine v2 - Engine configuration via pydantic-settings"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class EngineConfig(BaseSettings):
    """Central configuration for AWE Engine, loaded from environment variables."""
    
    # Chunk and world parameters
    render_radius: int = 2
    chunk_size: float = 64.0
    
    # Generation and caching
    generation_timeout_s: float = 30.0
    blueprint_cache_size: int = 512
    
    # Player management
    player_timeout_s: float = 120.0
    player_cleanup_interval_s: float = 60.0
    
    # WebSocket heartbeat
    heartbeat_interval_s: float = 30.0
    heartbeat_timeout_s: float = 10.0
    
    # AI and database
    gemini_model: str = "gemini-2.0-flash"
    database_url: str = "postgresql://awe:password@localhost:5432/awe_engine"
    
    # Logging and CORS
    log_level: str = "INFO"
    cors_origins: list[str] = ["*"]

    model_config = SettingsConfigDict(
        env_prefix="AWE_",
        env_file=".env",
        case_sensitive=False
    )


# Global config instance
config = EngineConfig()
