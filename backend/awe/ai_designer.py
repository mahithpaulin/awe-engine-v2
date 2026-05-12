"""AWE Engine v2 - AI blueprint designer"""
import asyncio
import json
import logging
import random
from typing import Optional
from awe.config import config
from awe.models import AIBlueprint, Constraints
from awe.metrics import metrics

logger = logging.getLogger(__name__)

# Try to import Gemini, but it's optional
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class AIDesigner:
    """Generates blueprints using AI (Gemini) or deterministic mock"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        if GEMINI_AVAILABLE and api_key:
            genai.configure(api_key=api_key)
    
    async def design_chunk(
        self,
        chunk_x: int,
        chunk_y: int,
        biome: str,
        difficulty: int,
        constraints: Constraints,
        use_ai: bool = True
    ) -> AIBlueprint:
        """Design a chunk blueprint using AI or mock"""
        
        if use_ai and GEMINI_AVAILABLE and self.api_key:
            try:
                metrics.ai_calls_live += 1
                blueprint = await self._call_ai_gemini(
                    chunk_x, chunk_y, biome, difficulty, constraints
                )
                return blueprint
            except asyncio.TimeoutError:
                logger.warning(f"Gemini call timed out for chunk ({chunk_x}, {chunk_y})")
                metrics.ai_calls_timeout += 1
                return await self._call_ai_mock(chunk_x, chunk_y, biome, difficulty, constraints)
            except Exception as e:
                logger.warning(f"Gemini call failed for chunk ({chunk_x}, {chunk_y}): {e}")
                metrics.ai_calls_failed += 1
                return await self._call_ai_mock(chunk_x, chunk_y, biome, difficulty, constraints)
        else:
            return await self._call_ai_mock(chunk_x, chunk_y, biome, difficulty, constraints)
    
    async def _call_ai_gemini(
        self,
        chunk_x: int,
        chunk_y: int,
        biome: str,
        difficulty: int,
        constraints: Constraints
    ) -> AIBlueprint:
        """Call Gemini API for blueprint generation"""
        
        user_prompt = f"""
Generate a game world chunk blueprint in JSON format for a multiplayer procedural game.

Chunk coordinates: ({chunk_x}, {chunk_y})
Biome: {biome}
Difficulty: {difficulty}/10
Constraints:
- Max structures: {constraints.max_structure_count}
- Max NPCs: {constraints.max_npc_count}
- Max hostile NPCs: {constraints.max_hostile_npc_count}
- Allowed factions: {', '.join(constraints.allowed_factions)}
- Event chance: {constraints.event_chance}

Return JSON with this structure:
{{
  "node_count": <number of layout nodes>,
  "layout_graph": {{"node_1": ["node_2"], "node_2": []}},
  "structures": [
    {{"id": "struct_0", "prefab": "village/house", "x": 0, "y": 0, "rotation": 0, "scale": 1}}
  ],
  "npcs": [
    {{"id": "npc_0", "role": "villager", "faction": "human", "x": 5, "y": 5}}
  ],
  "events": [
    {{"id": "event_0", "type": "encounter", "chance": 0.3}}
  ]
}}

Be concise. Return ONLY valid JSON, no markdown or explanation.
"""
        
        try:
            model = genai.GenerativeModel(config.gemini_model)
            
            # BUG FIX #4: Run synchronous Gemini call in thread pool to avoid blocking event loop
            response = await asyncio.to_thread(
                model.generate_content,
                user_prompt
            )
            
            raw_json = response.text.strip()
            if raw_json.startswith("```json"):
                raw_json = raw_json[7:]
            if raw_json.startswith("```"):
                raw_json = raw_json[3:]
            if raw_json.endswith("```"):
                raw_json = raw_json[:-3]
            
            data = json.loads(raw_json)
            
            return AIBlueprint(
                chunk_x=chunk_x,
                chunk_y=chunk_y,
                biome=biome,
                difficulty=difficulty,
                node_count=data.get("node_count", 4),
                layout_graph=data.get("layout_graph", {}),
                structures=data.get("structures", []),
                npcs=data.get("npcs", []),
                events=data.get("events", []),
            )
        
        except asyncio.TimeoutError:
            raise
        except Exception as e:
            logger.error(f"Error parsing Gemini response: {e}")
            raise
    
    async def _call_ai_mock(
        self,
        chunk_x: int,
        chunk_y: int,
        biome: str,
        difficulty: int,
        constraints: Constraints
    ) -> AIBlueprint:
        """Deterministic mock blueprint generator"""
        metrics.ai_calls_mock += 1
        
        # Seed RNG for deterministic output
        rng = random.Random(f"{chunk_x}_{chunk_y}_{biome}_{difficulty}")
        
        # Generate structures
        # BUG FIX #2: Handle empty range when max_structure_count < 3
        structure_count = rng.randint(
            2,
            max(2, min(6, constraints.max_structure_count))
        )
        structures = []
        for i in range(structure_count):
            structures.append({
                "id": f"struct_{chunk_x}_{chunk_y}_{i}",
                "prefab": rng.choice([
                    "village/house", "village/barn", "forest/cabin",
                    "desert/tent", "mountain/cave", "shrine/temple"
                ]),
                "x": rng.uniform(5, 59),
                "y": rng.uniform(5, 59),
                "rotation": rng.uniform(0, 360),
                "scale": rng.uniform(0.8, 1.2)
            })
        
        # Generate NPCs
        npc_count = rng.randint(2, constraints.max_npc_count)
        npcs = []
        for i in range(npc_count):
            is_hostile = i < constraints.max_hostile_npc_count and rng.random() < 0.4
            role = rng.choice([
                "boss_hostile", "warrior_hostile", "grunt_hostile"
            ] if is_hostile else [
                "villager", "merchant", "guard", "healer"
            ])
            
            npcs.append({
                "id": f"npc_{chunk_x}_{chunk_y}_{i}",
                "role": role,
                "faction": rng.choice(constraints.allowed_factions),
                "x": rng.uniform(10, 54),
                "y": rng.uniform(10, 54),
                "health": 100 if not is_hostile else rng.randint(50, 150)
            })
        
        # Generate layout graph
        layout_graph = {}
        node_count = rng.randint(2, max(2, min(6, constraints.max_structure_count)))
        for i in range(node_count):
            connections = []
            for j in range(i + 1, min(i + 3, node_count)):
                if rng.random() < 0.6:
                    connections.append(f"node_{j}")
            layout_graph[f"node_{i}"] = connections
        
        # Generate events
        events = []
        if rng.random() < constraints.event_chance:
            events.append({
                "id": f"event_{chunk_x}_{chunk_y}_0",
                "type": rng.choice(["encounter", "treasure", "trap", "quest"]),
                "chance": rng.uniform(0.1, 0.5)
            })
        
        logger.info(f"Generated mock blueprint for chunk ({chunk_x}, {chunk_y})")
        
        return AIBlueprint(
            chunk_x=chunk_x,
            chunk_y=chunk_y,
            biome=biome,
            difficulty=difficulty,
            node_count=node_count,
            layout_graph=layout_graph,
            structures=structures,
            npcs=npcs,
            events=events,
            theme=biome
        )
