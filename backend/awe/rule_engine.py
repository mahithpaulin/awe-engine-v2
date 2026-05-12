"""AWE Engine v2 - Rule engine for generation constraints"""
import logging
from awe.models import Constraints, NPC, ChunkState

logger = logging.getLogger(__name__)


class RuleEngine:
    """Generates and validates constraints for chunk generation"""
    
    @staticmethod
    def generate_constraints(difficulty: int, biome: str) -> Constraints:
        """Generate constraints based on difficulty and biome"""
        # Difficulty scales from 1-10
        difficulty = max(1, min(10, difficulty))
        
        # Base values
        base_structures = 5
        base_npcs = 8
        base_hostile = 2
        
        # Scale by difficulty
        max_structures = base_structures + (difficulty // 2)
        max_npcs = base_npcs + (difficulty // 2)
        max_hostile = base_hostile + (difficulty // 3)
        
        # Biome modifiers
        biome_modifiers = {
            "forest": {"structures": 1.2, "npcs": 1.1, "hostile": 1.0},
            "desert": {"structures": 0.8, "npcs": 0.9, "hostile": 1.3},
            "mountain": {"structures": 1.3, "npcs": 0.7, "hostile": 1.5},
            "grassland": {"structures": 0.9, "npcs": 1.2, "hostile": 0.8},
            "swamp": {"structures": 0.7, "npcs": 1.1, "hostile": 1.4},
        }
        
        modifiers = biome_modifiers.get(biome, {"structures": 1.0, "npcs": 1.0, "hostile": 1.0})
        
        return Constraints(
            max_structure_count=max(2, int(max_structures * modifiers["structures"])),
            max_npc_count=max(3, int(max_npcs * modifiers["npcs"])),
            max_hostile_npc_count=max(1, int(max_hostile * modifiers["hostile"])),
            allowed_factions=["human", "monster", "undead"][:1 + difficulty // 4],
            event_chance=0.2 + (difficulty / 50.0)  # 0.2 to 0.4
        )
    
    @staticmethod
    def validate_npcs(npcs: list[NPC], constraints: Constraints) -> list[NPC]:
        """Validate and patch NPC counts against constraints"""
        if len(npcs) <= constraints.max_npc_count:
            return npcs
        
        # Separate hostile and non-hostile
        # BUG FIX #1: Sort bosses LAST (so they're NOT trimmed first)
        hostile_npcs = sorted(
            [n for n in npcs if any(f in n.role.lower() for f in ["hostile", "enemy", "boss"])],
            key=lambda n: ("boss" in n.role.lower()),  # bosses get key=True, sort last
            reverse=False
        )
        
        friendly_npcs = [n for n in npcs if n not in hostile_npcs]
        
        # Trim to limits
        max_friendly = constraints.max_npc_count - min(constraints.max_hostile_npc_count, len(hostile_npcs))
        
        result = friendly_npcs[:max_friendly] + hostile_npcs[:constraints.max_hostile_npc_count]
        
        if len(result) < len(npcs):
            logger.info(f"Trimmed NPCs from {len(npcs)} to {len(result)} to meet constraints")
        
        return result
    
    @staticmethod
    def patch_enemy_count(npcs: list[NPC], max_hostile: int) -> list[NPC]:
        """Ensure hostile NPC count doesn't exceed limit"""
        hostile = [n for n in npcs if any(f in n.role.lower() for f in ["hostile", "enemy", "boss"])]
        
        if len(hostile) <= max_hostile:
            return npcs
        
        # BUG FIX #1: Sort bosses last (key=True sorts after key=False)
        hostile_sorted = sorted(
            hostile,
            key=lambda n: ("boss" in n.role.lower()),
            reverse=False
        )
        
        # Keep the strongest ones (bosses), trim the weakest (grunts)
        kept_hostile = hostile_sorted[-max_hostile:]
        friendly = [n for n in npcs if n not in hostile]
        
        return friendly + kept_hostile
