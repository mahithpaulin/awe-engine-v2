# AWE Engine v2 — Accessing Both Dashboards

AWE Engine v2 includes **two production-ready dashboards**. This guide shows how to access both in development and production.

---

## Local Development Setup

### Terminal Setup (3 windows)

#### Terminal 1: Backend (FastAPI)
```bash
cd backend
pip install -r requirements.txt
python main.py
```
**Listening on**: http://localhost:8000

#### Terminal 2: Frontend (Next.js)
```bash
npm install
npm run dev
```
**Listening on**: http://localhost:3000

#### Terminal 3: (Optional) Manual Testing
```bash
# Test backend health
curl http://localhost:8000/health

# Test metrics endpoint
curl http://localhost:8000/awe/metrics

# Test WebSocket
wscat -c ws://localhost:8000/awe/ws/test-client
```

---

## Dashboard #1: Static Dashboard (Mission Control)

### Local Access
```
http://localhost:8000/dashboard
```

### What You Get
- **Technology**: Vanilla HTML5/CSS3/JavaScript
- **Features**: Interactive canvas world map, biome filtering, real-time stats
- **Aesthetic**: Deep space mission control UI
- **No Build Required**: Edit and refresh to see changes

### Development Workflow
```bash
# 1. Backend running (Terminal 1)
python main.py

# 2. Open dashboard
open http://localhost:8000/dashboard

# 3. Edit files
vim backend/api/dashboard/app.js
vim backend/api/dashboard/style.css

# 4. Refresh browser (Cmd/Ctrl + Shift + R)
# Changes appear immediately
```

### Files to Edit
- `backend/api/dashboard/index.html` — Layout + modals
- `backend/api/dashboard/style.css` — Colors + animations
- `backend/api/dashboard/app.js` — Canvas + WebSocket + REST

---

## Dashboard #2: React Dashboard (Modern UI)

### Local Access
```
http://localhost:3000
```

### What You Get
- **Technology**: React + TypeScript + shadcn/ui
- **Features**: Real-time charts, responsive layout, integrated with Next.js
- **Aesthetic**: Modern SaaS design
- **Hot Reload**: Changes apply instantly via HMR

### Development Workflow
```bash
# 1. Frontend running (Terminal 2)
npm run dev

# 2. Backend must also be running (Terminal 1)
python main.py

# 3. Set environment variable for backend URL
# Edit .env.local:
NEXT_PUBLIC_AWE_BACKEND_URL=http://localhost:8000

# 4. Open React dashboard
open http://localhost:3000

# 5. Edit components
vim app/page.tsx
vim components/dashboard/world-view.tsx

# 6. Changes apply instantly (no refresh needed)
```

### Files to Edit
- `app/page.tsx` — Main dashboard layout
- `components/dashboard/` — Individual dashboard components
- `hooks/use-websocket.ts` — WebSocket client
- `hooks/use-engine-metrics.ts` — Metrics fetching

---

## Comparison Matrix

| Aspect | Static Dashboard | React Dashboard |
|--------|------------------|-----------------|
| **URL** | `localhost:8000/dashboard` | `localhost:3000` |
| **Tech Stack** | HTML5/CSS3/JS | React/TypeScript/shadcn |
| **Served From** | FastAPI backend | Next.js frontend |
| **Build Step** | None | Yes (Next.js) |
| **Development** | Edit files, refresh | HMR (instant) |
| **File Size** | 50KB gzipped | ~150KB gzipped |
| **Canvas Map** | Yes (2D interactive) | Yes (React component) |
| **Real-Time Updates** | WebSocket | WebSocket |
| **Mobile Friendly** | Responsive | Responsive |
| **Best For** | Ops/monitoring | Rich UI/charts |

---

## Production Deployment

### Option 1: Static Dashboard Only

Deploy backend, access dashboard at `/dashboard`:

```bash
# Deploy backend
cd backend
railway up

# Access dashboard
https://your-railway-app.railway.app/dashboard
```

**Advantages**:
- Single deployment artifact
- No Node.js required
- Lighter compute footprint
- Static files serve fast from FastAPI

### Option 2: React Dashboard Only

Deploy frontend to Vercel, backend to Railway:

```bash
# Deploy backend to Railway
cd backend && railway up

# Deploy frontend to Vercel
cd .. && vercel deploy

# Set env var on Vercel
NEXT_PUBLIC_AWE_BACKEND_URL=https://your-railway-app.railway.app
```

**Access**:
```
https://your-vercel-app.vercel.app
```

**Advantages**:
- Modern React UX
- Vercel CDN for fast frontend
- Can scale frontend separately

### Option 3: Both Dashboards (Recommended)

```bash
# Deploy backend (includes static dashboard)
cd backend && railway up

# Deploy frontend separately
cd .. && vercel deploy

# Both now accessible
Static:  https://your-railway-app.railway.app/dashboard
React:   https://your-vercel-app.vercel.app
```

**Advantages**:
- Choice of dashboards
- Can compare/test both
- Static dashboard always available (no JS execution risk)
- React dashboard can iterate independently

---

## Environment Configuration

### Backend (.env)

```bash
# Required
DATABASE_URL=postgresql://user:pass@localhost/awe_engine
GEMINI_API_KEY=sk-...

# Optional
AWE_LOG_LEVEL=INFO
AWE_RENDER_RADIUS=2
AWE_CHUNK_SIZE=64
AWE_BLUEPRINT_CACHE_SIZE=512
```

### Frontend (.env.local)

```bash
# Tells React dashboard where backend is
NEXT_PUBLIC_AWE_BACKEND_URL=http://localhost:8000

# Or for production:
# NEXT_PUBLIC_AWE_BACKEND_URL=https://your-backend.railway.app
```

---

## Quick Troubleshooting

### Static Dashboard shows "Disconnected"

```bash
# Check backend is running
curl http://localhost:8000/health
# Should return: {"status": "ok", "version": "2.0.0"}

# Check WebSocket is working
wscat -c ws://localhost:8000/awe/ws/test
```

### React Dashboard loads but no data

```bash
# Check env var is set
echo $NEXT_PUBLIC_AWE_BACKEND_URL

# Check backend URL is correct
# Should point to where FastAPI is running
# http://localhost:8000 (local) or https://your-backend.railway.app (prod)

# Restart dev server
npm run dev
```

### Both dashboards stuck at "Connecting"

```bash
# Backend might not have PostgreSQL
# Check DATABASE_URL is set and database is accessible

# Or Gemini API key is missing
echo $GEMINI_API_KEY  # Should show a key, not empty

# Restart backend
python main.py
```

---

## Network Architecture

### Local Development
```
                 Your Browser
                     |
        ┌────────────┼────────────┐
        |            |            |
        v            v            v
    localhost:3000  localhost:8000  WebSocket
    (React)         (Static)        (Backend)
    Next.js         FastAPI         FastAPI
```

### Production (Both Deployed)
```
                   User Browser
                        |
         ┌──────────────┬──────────────┐
         |              |              |
         v              v              v
   Vercel CDN      Railway Backend    WebSocket
   React UI        Static + API       (Backend)
   Next.js         FastAPI            FastAPI
```

---

## Testing Workflow

### Scenario 1: Test New World Generation Feature

1. **Start backend** (includes generation logic)
   ```bash
   cd backend && python main.py
   ```

2. **Open static dashboard**
   ```
   http://localhost:8000/dashboard
   ```

3. **Test generation**
   - Right-click on chunk → "Generate Chunk"
   - Watch spinner, see chunk change state
   - View metrics update in real-time

4. **Inspect blueprint**
   - Right-click chunk → "Inspect Blueprint"
   - See generated JSON structure

### Scenario 2: Test Player Movement

1. **Start backend**
2. **Open static dashboard** in one tab → `localhost:8000/dashboard`
3. **Open React dashboard** in another tab → `localhost:3000`
4. **Send player movement** via REST or WebSocket
5. **Watch both dashboards** update in sync

### Scenario 3: Production Smoke Test

1. Deploy both services (backend + frontend)
2. Open static dashboard: `https://backend.railway.app/dashboard`
3. Verify metrics load, WebSocket connects
4. Open React dashboard: `https://frontend.vercel.app`
5. Verify same data in both UIs

---

## Performance Tips

### Static Dashboard
- Lightweight, no build overhead
- Canvas rendering optimized for viewport
- Best for monitoring during tests
- Use when backend is resource-constrained

### React Dashboard
- Rich interactivity and charts
- Better for presentation/demos
- Can be cached on Vercel CDN
- Best for stakeholder demos

### Both Together
- Use static dashboard for 24/7 monitoring
- Use React dashboard for presentations
- Static is always available if React deployment breaks

---

## Customization

### To customize static dashboard styling:

Edit `backend/api/dashboard/style.css`:
```css
:root {
  --bg-void: #080c14;        /* Change these */
  --cyan: #00d4ff;
  --amber: #ffb800;
  /* etc... */
}
```

No build needed — refresh and changes appear.

### To customize React dashboard:

Edit `components/dashboard/*.tsx` and `app/globals.css`:
```tsx
// HMR will auto-refresh without losing state
```

### To add new REST endpoints:

Both dashboards call the same backend API at:
- `GET /awe/metrics`
- `POST /awe/chunk/generate`
- `GET /awe/chunk/{x}/{y}/blueprint`
- `ws /awe/ws/{playerId}`

Add new endpoints to `backend/api/routes.py` and update both dashboard clients.

---

## Summary

| Goal | How to Access |
|------|---------------|
| **Local dev** | Backend: `localhost:8000` + `localhost:8000/dashboard` |
| **React UI** | `localhost:3000` or `https://vercel-app.vercel.app` |
| **Static UI** | `localhost:8000/dashboard` or `https://railway-app.railway.app/dashboard` |
| **Both together** | Frontend on Vercel + backend on Railway |
| **Backend only** | Deploy to Railway, access `/dashboard` automatically |

---

## Related Documentation

- `DASHBOARD_GUIDE.md` — Detailed static dashboard guide
- `DASHBOARD_SUMMARY.md` — Static dashboard architecture
- `README.md` — Backend API reference
- `DEPLOYMENT.md` — Production deployment
