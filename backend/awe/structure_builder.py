"""AWE Engine v2 - Structure builder for converting blueprints to rendered chunks"""
import logging
from awe.models import (
    AIBlueprint, RenderedChunk, ChunkState, Structure, NPC
)

logger = logging.getLogger(__name__)


class StructureBuilder:
    """Converts AI blueprints to rendered chunks with game-ready structures"""
    
    # Map abstract blueprint prefab paths to engine-specific paths
    PREFAB_MAPPINGS = {
        "village/house": "prefabs/buildings/house",
        "village/barn": "prefabs/buildings/barn",
        "forest/cabin": "prefabs/buildings/cabin",
        "desert/tent": "prefabs/buildings/tent",
        "mountain/cave": "prefabs/buildings/cave",
        "shrine/temple": "prefabs/buildings/temple",
    }
    
    @staticmethod
    def build_chunk(blueprint: AIBlueprint, seed: int) -> RenderedChunk:
        """Convert blueprint to rendered chunk"""
        
        # Build structures
        structures = []
        for struct_data in blueprint.structures:
            prefab_path = StructureBuilder.PREFAB_MAPPINGS.get(
                struct_data.get("prefab", "village/house"),
                "prefabs/buildings/default"
            )
            
            structures.append(Structure(
                structure_id=struct_data.get("id", f"struct_{len(structures)}"),
                prefab_path=prefab_path,
                x=struct_data.get("x", 0),
                y=struct_data.get("y", 0),
                rotation=struct_data.get("rotation", 0),
                scale=struct_data.get("scale", 1.0),
                metadata=struct_data.get("metadata", {})
            ))
        
        # Build NPCs
        npcs = []
        for npc_data in blueprint.npcs:
            npcs.append(NPC(
                npc_id=npc_data.get("id", f"npc_{len(npcs)}"),
                role=npc_data.get("role", "villager"),
                faction=npc_data.get("faction", "human"),
                x=npc_data.get("x", 0),
                y=npc_data.get("y", 0),
                health=npc_data.get("health", 100),
                metadata=npc_data.get("metadata", {})
            ))
        
        # Create rendered chunk
        chunk = RenderedChunk(
            chunk_x=blueprint.chunk_x,
            chunk_y=blueprint.chunk_y,
            chunk_id=f"chunk_{blueprint.chunk_x}_{blueprint.chunk_y}",
            state=ChunkState.ACTIVE,
            biome=blueprint.biome,
            difficulty=blueprint.difficulty,
            structures=structures,
            npcs=npcs,
            theme=blueprint.theme,
            seed=seed,
            memory=blueprint.metadata
        )
        
        logger.info(
            f"Built chunk {chunk.chunk_id}: {len(structures)} structures, "
            f"{len(npcs)} NPCs, biome={blueprint.biome}, difficulty={blueprint.difficulty}"
        )
        
        return chunk
