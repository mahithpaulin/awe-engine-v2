# AWE Engine v2 — Dashboard Guide

## Two Dashboards Available

AWE Engine v2 ships with **two production-ready dashboards**:

### 1. React Dashboard (Next.js)
- **Location**: `http://localhost:3000` (when running Next.js frontend)
- **Technology**: React + TypeScript + shadcn/ui
- **Best For**: Rich interactivity, real-time charts, modern UX
- **Features**: Integrated with Next.js ecosystem, component library, responsive design

### 2. Static Dashboard (HTML/CSS/JS)
- **Location**: `http://localhost:8000/dashboard` (served from FastAPI backend)
- **Technology**: Vanilla HTML5/CSS3/JavaScript, HTML5 Canvas
- **Best For**: Mission control ops feel, lightweight, self-contained
- **Features**: Deep space aesthetic, interactive world map, context menus, 10 visual details

---

## Static Dashboard — Detailed Guide

The static dashboard is served directly from the FastAPI backend and provides a "mission control" experience for monitoring live world generation.

### Architecture

```
backend/api/dashboard/
├── index.html      # Single-page layout with all UI chrome
├── style.css       # Dark theme, CSS Grid/Flex, color system
└── app.js          # Canvas rendering, WebSocket client, state management
```

**Zero dependencies** — runs in any modern browser without build steps.

### Getting Started

#### Local Development

```bash
cd backend
pip install -r requirements.txt
python main.py

# Dashboard is now at http://localhost:8000/dashboard
```

#### Production Deployment

When you deploy the backend, the dashboard is automatically served at `/dashboard`:

```bash
# Railway, Fly.io, Docker, etc.
https://your-awe-backend.com/dashboard
```

### Key Features

#### 1. World Map Canvas
- **Interactive 2D grid** showing chunk generation in real-time
- **Pan & Zoom**: Click-and-drag to pan, scroll to zoom (0.5x - 4.0x)
- **Arrow keys**: Navigate the world
- **Chunk states**: ACTIVE (full color), GENERATING (fading spinner), SIMULATED (dimmed), UNLOADED (hidden)

#### 2. Biome Filtering
- Click biome swatches in the sidebar to highlight chunks of that biome
- Other biomes fade to 20% opacity
- Click again or use "Clear Filters" to reset

#### 3. Chunk Selection & Inspection
- **Left-click** on a chunk to select it
- **Right-click** to open context menu with options:
  - ⚡ Generate Chunk
  - 🔍 Inspect Blueprint (JSON modal)
  - 📋 Copy Coords (to clipboard)
- Selected chunks show military-style corner ticks

#### 4. Real-Time Metrics
Three panel cards display:
- **Metrics Panel**: Total generated, cache hits, avg generation time, AI calls
- **Players Panel**: Connected players, positions, chunk coordinates
- **Activity Log**: Event stream (generated, joined, left, errors)

#### 5. Animated Visuals
- **Generation Spinner**: Rotating arc on chunks being generated
- **Player Trails**: Last 5 positions with fading opacity
- **Stat Animations**: Counter bumps when metrics change (600ms ease-out)
- **Log Slide-In**: New events slide in from the right with fade

#### 6. Connection Status
- Green dot = Connected to backend WebSocket
- Amber dot = Connecting
- Red dot = Disconnected (auto-reconnects)

---

## Color System

### Theme Colors

| Variable | Value | Usage |
|----------|-------|-------|
| `--bg-void` | #080c14 | Page background |
| `--bg-panel` | #0d1524 | Panel backgrounds |
| `--bg-surface` | #111d30 | Cards, inputs |
| `--cyan` | #00d4ff | Primary accent, glow |
| `--amber` | #ffb800 | Warnings, MODERATE |
| `--coral` | #ff4757 | Errors, EXTREME |
| `--green` | #00ff88 | Success, ACTIVE |

### Biome Colors

```css
forest:   #1a7a3e     desert:  #c47820
tundra:   #4a9ebe     swamp:   #3d7a52
volcanic: #c0392b     ruins:   #8e6b3e
ocean:    #1565a0     plains:  #7aab2e
```

### Difficulty Colors

```css
TRIVIAL:  #4ecdc4 (teal)
EASY:     #00ff88 (green)
MODERATE: #ffb800 (amber)
HARD:     #ff6b35 (orange)
EXTREME:  #ff4757 (coral)
```

---

## Visual Details (Implemented)

All 10 non-negotiable visual signatures are implemented:

1. **Scanline Overlay** — CSS gradient animates 1px horizontal scan lines
2. **Biome Glow** — ACTIVE chunks glow with biome color (shadowBlur on canvas)
3. **Generation Spinner** — Rotating arc drawn over GENERATING chunks
4. **Player Trails** — Last 5 positions, fading opacity (0.6 → 0.06)
5. **Stat Counter Animation** — 600ms ease-out pulse when numbers change
6. **Event Log Slide-In** — New log entries translateX(100%) → 0 in 200ms
7. **Context Menu** — Custom div at click coords, not browser default
8. **Chunk State Encoding** — Opacity: ACTIVE 1.0, SIMULATED 0.3, UNLOADED 0.05
9. **Selected Chunk Corner Ticks** — Military map style L-shaped marks at 4 corners
10. **Biome Filter Highlight** — 300ms transition, filtered biomes 20% opacity

---

## API Contract

The dashboard communicates with the backend via **WebSocket + REST**:

### WebSocket: `/awe/ws/{playerId}`

**Dashboard connects as**: `dashboard-{random5chars}`

**Server → Client Messages**:
```json
{
  "type": "world_state",
  "chunks": [
    { "chunk_x": 0, "chunk_y": 0, "biome": "forest", "state": "ACTIVE", "theme": "forest" },
    ...
  ],
  "players": [
    { "player_id": "player-1", "world_x": 32, "world_y": 64, "chunk_x": 0, "chunk_y": 1 },
    ...
  ],
  "active_chunk_count": 15,
  "player_count": 3,
  "ai_mode": "live",
  "timestamp": 1234567890.5
}
```

**Client → Server Messages**:
```json
{ "type": "ping" }
{ "type": "position", "x": 32.5, "y": 64.7 }
```

### REST: Polling & Manual Actions

```
GET  /awe/metrics                    → Metrics snapshot
POST /awe/chunk/generate             → Generate chunk manually
GET  /awe/chunk/{x}/{y}/blueprint    → Inspect blueprint JSON
POST /awe/world/players              → List all players
```

---

## Configuration

The dashboard is **zero-config** — it automatically:
1. Detects backend URL from `window.location.host`
2. Generates a unique player ID: `dashboard-{random}`
3. Connects to WebSocket at `/awe/ws/{playerId}`
4. Polls REST endpoints for metrics & blueprints

### Backend Configuration

The backend serves the dashboard via FastAPI's `StaticFiles`:

```python
# main.py
from fastapi.staticfiles import StaticFiles

dashboard_path = Path(__file__).parent / "api" / "dashboard"
app.mount("/dashboard", StaticFiles(directory=dashboard_path, html=True), name="dashboard")
```

---

## Browser Support

- **Chrome/Edge**: Full support (all features)
- **Firefox**: Full support
- **Safari**: Full support (iOS 13+)
- **Canvas API**: Required (HTML5 Canvas for world map)
- **WebSocket API**: Required (for real-time updates)

---

## Performance

- **Rendering**: 60 FPS target, viewport-based chunk culling
- **Canvas Scale**: 0.5x - 4.0x zoom
- **Network**: WebSocket for real-time, REST polling every 5s for metrics
- **File Size**: ~50KB combined (HTML + CSS + JS gzipped)

---

## Troubleshooting

### Dashboard shows "Disconnected"

1. Check backend is running: `http://localhost:8000/health` should return `{"status": "ok"}`
2. Check CORS is configured: Backend should have CORS middleware enabled
3. Check WebSocket URL: Browser console (F12 → Network → WS) should show connection attempt

### Canvas not rendering

1. Clear browser cache (Cmd/Ctrl + Shift + R)
2. Check browser console for JavaScript errors (F12 → Console)
3. Verify canvas container has dimensions (check `canvas-container` width/height)

### Metrics always show "—"

1. Ensure backend is running metrics API: `GET /awe/metrics`
2. Check CORS headers in network tab
3. Verify environment variables are set on backend (GEMINI_API_KEY, DATABASE_URL)

### Players not showing

1. Check WebSocket message in Network tab shows `world_state.players`
2. Verify players are connected to backend (`POST /awe/world/join`)
3. Check `player_count` in status panel

---

## Development

### Live Editing

The dashboard files are served as static files. To update styling or behavior:

1. Edit `backend/api/dashboard/{index.html,style.css,app.js}`
2. Refresh browser (hard refresh: Cmd/Ctrl + Shift + R)
3. Changes apply immediately — no build step needed

### Adding Features

Example: Add a new stat to the metrics panel

1. Add HTML element in `index.html`:
   ```html
   <div class="metric-card">
     <div class="metric-label">New Stat</div>
     <div class="metric-value" id="newStat">—</div>
   </div>
   ```

2. Update in `app.js`:
   ```javascript
   function updateMetricsDisplay(metrics) {
     updateStatWithAnimation('newStat', metrics.new_stat_value);
   }
   ```

3. Refresh browser, new stat appears

### Debugging

Open browser console (F12 → Console):

```javascript
// Check WebSocket connection
console.log(STATE.connected);

// Log current world state
console.log(STATE.worldState);

// Inspect chunk at (0,0)
console.log(STATE.chunks.get('0,0'));

// List all players
console.log(STATE.worldState.players);
```

---

## Deployment

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY backend .
RUN pip install -r requirements.txt
EXPOSE 8000
CMD ["python", "main.py"]
```

Dashboard is automatically included — served at `/dashboard` in container.

### Railway

The `backend/railway.toml` is pre-configured:
```bash
cd backend
railway up
```

Dashboard accessible at `https://your-railway-app.railway.app/dashboard`

### Vercel Deployment (Frontend) + Separate Backend

If running Next.js frontend on Vercel + backend on Railway:

1. Deploy backend to Railway (includes dashboard)
2. Deploy Next.js to Vercel
3. In Vercel env vars, set: `NEXT_PUBLIC_AWE_BACKEND_URL=https://your-railway-app.railway.app`
4. Both dashboards available:
   - React: `https://your-vercel-app.vercel.app`
   - Static: `https://your-railway-app.railway.app/dashboard`

---

## Roadmap / Future Features

- **3D World Viewer**: WebGL-based 3D chunk visualization
- **Player Inspector**: Click player to track their location
- **Rule Engine UI**: Visual constraint editor
- **Chunk State Timeline**: Replay chunk generation history
- **Export**: Save blueprint or world state as JSON/PNG

---

## Support

For issues, check:
- `DEPLOYMENT.md` — Deployment guide
- `README.md` — Backend API reference
- `BUILD_SUMMARY.md` — Architecture overview
