# Connective System Integrated
# AWE Engine v2 — Adaptive World Engine

A production-grade, full-stack system for generating procedural multiplayer game worlds on demand using AI.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Game Client (Unity/Godot)                │
│            REST API + WebSocket (multiplayer sync)           │
└────────────────────────────┬────────────────────────────────┘
                             │
                    ┌────────▼────────┐
                    │  FastAPI Backend │
                    │   (Python)       │
                    │   Port: 8000     │
                    └────────┬────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
    ┌───▼──┐           ┌─────▼──┐          ┌────▼────┐
    │WorldM │           │ AIDesigner │        │PostgreSQL│
    │anager │           │ (Gemini)   │        │Database  │
    └───────┘           └────────────┘        └──────────┘
```

**Components:**
- **FastAPI Backend** - Chunk generation pipeline, world simulation, player management
- **React Dashboard** - Real-time visualization of world state, metrics, player activity
- **PostgreSQL** - Persistent storage for chunks and blueprint cache
- **AI Designer** - Gemini integration with deterministic mock fallback

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+ (for Next.js dashboard)
- PostgreSQL 14+ (or use cloud service like Supabase)
- GEMINI_API_KEY (optional—mock always works)

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Copy .env template
cp .env.example .env

# Edit .env with your PostgreSQL connection string
# DATABASE_URL=postgresql://user:password@localhost:5432/awe_engine
# GEMINI_API_KEY=your-api-key-here (optional)

# Run migrations and start server
python main.py
```

Server runs on `http://localhost:8000`
- Health check: `GET /health`
- API docs: `GET /docs` (Swagger UI)
- Metrics: `GET /awe/metrics`
- WebSocket: `ws://localhost:8000/awe/ws/{player_id}`

### Frontend Setup

```bash
cd ../
npm install
# or
pnpm install

# Copy env template
cp .env.local.example .env.local

# Edit .env.local to point to your backend
# NEXT_PUBLIC_API_URL=http://localhost:8000

# Start dev server
npm run dev
```

Dashboard runs on `http://localhost:3000`

## Deployment

### Backend (Python FastAPI)

**Option 1: Railway**
```bash
railway login
railway init
railway up
```

**Option 2: Fly.io**
```bash
flyctl launch
flyctl deploy
```

**Option 3: AWS/Heroku/DigitalOcean**
- Create Dockerfile or use buildpack
- Set environment variables (DATABASE_URL, GEMINI_API_KEY)
- Deploy via your platform's CLI

### Frontend (Next.js)

**Vercel (Recommended)**
```bash
npm install -g vercel
vercel deploy
```

**Other platforms:**
- Build: `npm run build`
- Start: `npm start`
- Environment: Set `NEXT_PUBLIC_API_URL` to your backend URL

## API Reference

### REST Endpoints

#### Get Engine Metrics
```
GET /awe/metrics
Response: { metrics: EngineMetrics }
```

#### Get World State
```
GET /awe/world/state
Response: { chunks: ChunkData[], players: PlayerData[], metrics: {...} }
```

#### Get All Players
```
GET /awe/world/players
Response: { players: PlayerSession[], count: number }
```

#### Get Chunk Blueprint
```
GET /awe/chunk/{x}/{y}/blueprint
Response: { biome, difficulty, node_count, structure_count, npc_count, ... }
```

#### Get Rendered Chunk
```
GET /awe/chunk/{x}/{y}/rendered
Response: { structures: [...], npcs: [...], ... }
```

#### Manual Player Cleanup
```
POST /awe/world/players/cleanup
Response: { evicted_count: number, player_ids: [...] }
```

### WebSocket

Connect to `ws://api.url/awe/ws/{player_id}`

**Messages from Client:**
```typescript
// Join world
{ type: "join", data: { chunk_x: 0, chunk_y: 0 } }

// Update position
{ type: "move", data: { chunk_x: 0, chunk_y: 0, x: 32, y: 32 } }

// Request state snapshot
{ type: "state_request", data: {} }

// Respond to heartbeat
{ type: "pong" }
```

**Messages from Server:**
```typescript
// Joined successfully
{ type: "joined", player_id: "..." }

// World state update
{ type: "world_state", data: { chunks: [...], players: [...], ... } }

// Player position changed
{ type: "player_moved", player_id: "...", chunk_x: 0, chunk_y: 0, x: 32, y: 32 }

// Heartbeat (every 30s)
{ type: "ping", ts: 1234567890 }

// Error
{ type: "error", message: "..." }
```

## Core Concepts

### Chunks
- Infinite grid of 64×64 unit chunks
- Each chunk deterministically seeded by coordinates
- Three states: ACTIVE (in memory), SIMULATED (on disk), UNLOADED (not loaded)

### Biomes
- Forest, Desert, Mountain, Grassland, Swamp
- Deterministically derived from chunk coordinates
- Affects difficulty scaling and NPC/structure composition

### Difficulty
- Ranges 1-10, increases with distance from origin
- Scales enemy counts, structure complexity, event likelihood

### Generation Pipeline
1. **RuleEngine** - Generates constraints (max NPCs, structures, etc.)
2. **AIDesigner** - Calls Gemini (or mock) to create blueprint
3. **StructureBuilder** - Maps abstract prefabs to engine-specific paths
4. **RenderedChunk** - Final output ready for game client

### Caching & Persistence
- **LRU Blueprint Cache** - In-memory cache of generated blueprints (512 entries default)
- **PostgreSQL** - Persistent chunk storage with TTL cleanup
- **Generation Locks** - Per-chunk async locks prevent redundant work

## Bug Fixes in v2

1. ✅ Rule Engine sort inverted (bosses now preserved)
2. ✅ AI Designer empty range crash
3. ✅ Gemini model name fixed
4. ✅ Synchronous Gemini call blocking event loop
5. ✅ Simulated state immediately overwritten
6. ✅ World state snapshot theme double-lookup
7. ✅ Empty player set mass-unloads chunks
8. ✅ Generate chunk mutates world state
9. ✅ WebSocket join overwrites position
10. ✅ Receive JSON not guarded against bad input
11. ✅ WebSocket reconnect leaks old socket

## Configuration

See `.env.example` (backend) and `.env.local.example` (frontend) for all options.

**Key Backend Config:**
- `AWE_RENDER_RADIUS` - Chunk load distance around player (default: 2)
- `AWE_CHUNK_SIZE` - World unit size per chunk (default: 64)
- `AWE_GENERATION_TIMEOUT_S` - AI call timeout (default: 30)
- `AWE_BLUEPRINT_CACHE_SIZE` - LRU cache entries (default: 512)
- `AWE_PLAYER_TIMEOUT_S` - Disconnect after inactivity (default: 120)
- `AWE_HEARTBEAT_INTERVAL_S` - WebSocket ping interval (default: 30)
- `AWE_GEMINI_MODEL` - Model ID (default: gemini-2.0-flash)

## Monitoring

The dashboard at `localhost:3000` provides real-time visibility:
- **World Grid** - Interactive 2D view of chunks and players
- **Metrics Panel** - Engine stats, cache hit rates, AI call counts
- **Players Panel** - List of connected players and their positions
- **Activity Log** - Generation and error events

## Testing

### Local Simulation

```bash
# Terminal 1: Start backend
cd backend
python main.py

# Terminal 2: Start frontend
npm run dev

# Terminal 3: Test with curl
curl http://localhost:8000/awe/metrics
```

### Load Testing

```bash
# Connect multiple WebSocket clients
for i in {1..10}; do
  wscat -c ws://localhost:8000/awe/ws/player_$i &
done

# Send movement updates
{"type": "move", "data": {"chunk_x": 1, "chunk_y": 1, "x": 32, "y": 32}}
```

## Performance Tuning

1. **Increase render radius** - Loads more chunks per player (more memory, better coverage)
2. **Increase cache size** - Fewer AI calls for repeated coords (more memory)
3. **Add database indexes** - Query plan optimization for chunk lookups
4. **Use connection pooling** - Asyncpg already pools (5-20 connections)
5. **Enable AI caching** - Gemini API caches are TTL'd (24 hours default)

## Troubleshooting

### Backend won't start
- Check DATABASE_URL is valid and database exists
- Check Python version is 3.11+
- Run `pip install -r requirements.txt`

### Frontend can't connect to backend
- Verify NEXT_PUBLIC_API_URL matches backend URL
- Check CORS origins in backend config
- Verify WebSocket URL protocol (ws:// or wss://)

### Chunks not generating
- Check logs for AI timeouts (`AWE_GENERATION_TIMEOUT_S`)
- Verify GEMINI_API_KEY is set (if using live AI)
- Fallback to mock always works with no config

### Database connection errors
- Test PostgreSQL: `psql $DATABASE_URL`
- Verify user has CREATE TABLE permissions
- Check connection pool isn't exhausted

## License

MIT

## Contributing

Contributions welcome! Please follow existing code patterns:
- Async-first design
- Type hints everywhere
- Comprehensive error handling
- No external side effects in state mutations

## Connective System
This repository is part of an interconnective network. It generates procedural worlds and consumes agent instructions from agent-runtime-platform.
