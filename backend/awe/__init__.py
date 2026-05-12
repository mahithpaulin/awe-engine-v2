"""AWE Engine v2 - Package initialization"""
from awe.config import config
from awe.models import (
    ChunkState, Biome, Constraints, NPC, Structure, AIBlueprint,
    RenderedChunk, PlayerSession, EngineMetrics, ErrorResponse
)
from awe.metrics import metrics
from awe.rule_engine import RuleEngine
from awe.ai_designer import AIDesigner
from awe.structure_builder import StructureBuilder
from awe.world_manager import MultiplayerWorldManager
from awe.persistence import PostgresPersistence

__all__ = [
    "config",
    "ChunkState",
    "Biome",
    "Constraints",
    "NPC",
    "Structure",
    "AIBlueprint",
    "RenderedChunk",
    "PlayerSession",
    "EngineMetrics",
    "ErrorResponse",
    "metrics",
    "RuleEngine",
    "AIDesigner",
    "StructureBuilder",
    "MultiplayerWorldManager",
    "PostgresPersistence",
]
