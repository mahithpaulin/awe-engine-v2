/* ============================================================================
   AWE ENGINE v2 DASHBOARD — APP.JS
   Mission Control Frontend for Procedural World Generation
   ============================================================================ */

// ============================================================================
// CONFIGURATION & STATE
// ============================================================================

const CONFIG = {
  BACKEND_URL: (() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    return host;
  })(),
  CHUNK_SIZE: 64,
  RENDER_RADIUS: 2,
  METRICS_POLL_INTERVAL: 5000,
  RECONNECT_DELAY: 3000,
  ANIMATION_DURATION: 600,
};

const STATE = {
  playerId: `dashboard-${Math.random().toString(36).substr(2, 5)}`,
  connected: false,
  ws: null,
  chunks: new Map(), // (x,y) -> chunk
  players: new Map(), // player_id -> player
  metrics: {},
  selectedChunk: null,
  hoveredChunk: null,
  selectedBiome: null, // biome filter
  worldState: {
    chunks: [],
    players: [],
    active_chunk_count: 0,
    player_count: 0,
    ai_mode: 'mock',
  },
  canvas: {
    scale: 1.0,
    offsetX: 0,
    offsetY: 0,
    viewportX: 0,
    viewportY: 0,
  },
};

const BIOMES = [
  'forest', 'desert', 'tundra', 'swamp', 
  'volcanic', 'ruins', 'ocean', 'plains'
];

const BIOME_COLORS = {
  forest: '#1a7a3e',
  desert: '#c47820',
  tundra: '#4a9ebe',
  swamp: '#3d7a52',
  volcanic: '#c0392b',
  ruins: '#8e6b3e',
  ocean: '#1565a0',
  plains: '#7aab2e',
};

const DIFFICULTY_COLORS = {
  TRIVIAL: '#4ecdc4',
  EASY: '#00ff88',
  MODERATE: '#ffb800',
  HARD: '#ff6b35',
  EXTREME: '#ff4757',
};

// Player trail storage
const PLAYER_TRAILS = new Map(); // player_id -> [positions]

// Animation frame ID for rendering loop
let renderAnimationId = null;

// Event log
const EVENT_LOG = [];
const MAX_LOG_ENTRIES = 50;

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
  initializeUI();
  initializeCanvas();
  initializeWebSocket();
  initializeEventListeners();
  startRenderLoop();
  pollMetrics();
});

function initializeUI() {
  document.getElementById('playerId').textContent = STATE.playerId;
  
  const protocol = window.location.protocol === 'https:' ? 'https' : 'http';
  const backendUrl = `${protocol}://${window.location.host}`;
  document.getElementById('backendUrl').textContent = backendUrl;

  renderBiomeLegend();
}

function initializeCanvas() {
  const canvas = document.getElementById('worldCanvas');
  const container = document.querySelector('.canvas-container');
  
  canvas.width = container.clientWidth;
  canvas.height = container.clientHeight;
  
  STATE.canvas.viewportX = canvas.width / 2;
  STATE.canvas.viewportY = canvas.height / 2;

  // Viewport centering at (0,0)
  STATE.canvas.offsetX = -STATE.canvas.viewportX / STATE.canvas.scale;
  STATE.canvas.offsetY = -STATE.canvas.viewportY / STATE.canvas.scale;

  // Canvas mouse controls
  canvas.addEventListener('mousemove', onCanvasMouseMove);
  canvas.addEventListener('click', onCanvasClick);
  canvas.addEventListener('wheel', onCanvasWheel, { passive: false });
  canvas.addEventListener('contextmenu', onCanvasContextMenu);
  canvas.addEventListener('mousedown', onCanvasMouseDown);
  canvas.addEventListener('mouseup', onCanvasMouseUp);
  canvas.addEventListener('mouseleave', onCanvasMouseLeave);

  document.addEventListener('keydown', onDocumentKeyDown);
}

function initializeEventListeners() {
  document.getElementById('generateChunkBtn').addEventListener('click', () => {
    if (STATE.selectedChunk) {
      generateChunk(STATE.selectedChunk.x, STATE.selectedChunk.y);
    }
  });

  document.getElementById('clearFiltersBtn').addEventListener('click', () => {
    STATE.selectedBiome = null;
    renderBiomeLegend();
  });

  document.getElementById('blueprintCloseBtn').addEventListener('click', closeBlueprint);
  document.getElementById('blueprintModal').addEventListener('click', (e) => {
    if (e.target.id === 'blueprintModal') closeBlueprint();
  });

  document.querySelectorAll('.context-menu-close').forEach(el => {
    el.addEventListener('click', closeContextMenu);
  });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.context-menu')) {
      closeContextMenu();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeContextMenu();
      closeBlueprint();
    }
  });
}

// ============================================================================
// WEBSOCKET
// ============================================================================

function initializeWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${CONFIG.BACKEND_URL}/awe/ws/${STATE.playerId}`;

  try {
    STATE.ws = new WebSocket(wsUrl);
    
    STATE.ws.onopen = () => {
      STATE.connected = true;
      updateConnectionStatus();
      addLog('WebSocket connected', 'log-entry-generated');
    };

    STATE.ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleWebSocketMessage(data);
    };

    STATE.ws.onerror = (error) => {
      addLog(`WebSocket error: ${error}`, 'log-entry-error');
      STATE.connected = false;
      updateConnectionStatus();
    };

    STATE.ws.onclose = () => {
      STATE.connected = false;
      updateConnectionStatus();
      addLog('WebSocket disconnected, reconnecting...', 'log-entry-error');
      setTimeout(initializeWebSocket, CONFIG.RECONNECT_DELAY);
    };
  } catch (error) {
    addLog(`Failed to create WebSocket: ${error.message}`, 'log-entry-error');
  }
}

function handleWebSocketMessage(data) {
  switch (data.type) {
    case 'world_state':
      STATE.worldState = data;
      updateChunkStates(data.chunks);
      updatePlayerStates(data.players);
      updateStatusDisplay();
      break;

    case 'chunk_generated':
      addLog(`✓ Chunk (${data.chunk_x},${data.chunk_y}) generated as ${data.theme || data.biome}`, 'log-entry-generated');
      break;

    case 'player_joined':
      addLog(`➕ Player ${data.player_id} joined`, 'log-entry-player-joined');
      break;

    case 'player_left':
      addLog(`➖ Player ${data.player_id} left`, 'log-entry-player-left');
      break;

    case 'pong':
      // Heartbeat pong, silent
      break;

    case 'error':
      addLog(`⚠ ${data.message}`, 'log-entry-error');
      break;
  }
}

function sendWebSocketMessage(msg) {
  if (STATE.ws && STATE.ws.readyState === WebSocket.OPEN) {
    STATE.ws.send(JSON.stringify(msg));
  }
}

// ============================================================================
// REST API
// ============================================================================

async function generateChunk(x, y, biome = null, difficulty = null) {
  try {
    const protocol = window.location.protocol === 'https:' ? 'https' : 'http';
    const response = await fetch(`${protocol}://${CONFIG.BACKEND_URL}/awe/chunk/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ chunk_x: x, chunk_y: y, biome, difficulty }),
    });

    if (response.ok) {
      const chunk = await response.json();
      STATE.chunks.set(`${x},${y}`, chunk);
      addLog(`Generated chunk at (${x}, ${y})`, 'log-entry-generated');
    } else {
      addLog(`Generate failed: ${response.status}`, 'log-entry-error');
    }
  } catch (error) {
    addLog(`Generate error: ${error.message}`, 'log-entry-error');
  }
}

async function getBlueprint(x, y) {
  try {
    const protocol = window.location.protocol === 'https:' ? 'https' : 'http';
    const response = await fetch(`${protocol}://${CONFIG.BACKEND_URL}/awe/chunk/${x}/${y}/blueprint`);
    
    if (response.ok) {
      return await response.json();
    }
  } catch (error) {
    addLog(`Blueprint fetch error: ${error.message}`, 'log-entry-error');
  }
  return null;
}

async function fetchMetrics() {
  try {
    const protocol = window.location.protocol === 'https:' ? 'https' : 'http';
    const response = await fetch(`${protocol}://${CONFIG.BACKEND_URL}/awe/metrics`);
    
    if (response.ok) {
      const metrics = await response.json();
      updateMetricsDisplay(metrics);
      STATE.metrics = metrics;
    }
  } catch (error) {
    console.error('Metrics fetch error:', error);
  }
}

// ============================================================================
// CANVAS RENDERING
// ============================================================================

function startRenderLoop() {
  function render() {
    const canvas = document.getElementById('worldCanvas');
    const ctx = canvas.getContext('2d');

    // Clear canvas
    ctx.fillStyle = '#111d30';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Draw chunks in viewport
    drawChunks(ctx, canvas);

    // Draw players
    drawPlayers(ctx, canvas);

    // Draw UI overlays
    drawSelectionOverlay(ctx, canvas);

    renderAnimationId = requestAnimationFrame(render);
  }

  render();
}

function drawChunks(ctx, canvas) {
  const chunkSize = CONFIG.CHUNK_SIZE * STATE.canvas.scale;
  const margin = chunkSize * CONFIG.RENDER_RADIUS;

  const minChunkX = Math.floor((STATE.canvas.offsetX - margin) / CONFIG.CHUNK_SIZE);
  const maxChunkX = Math.ceil((STATE.canvas.offsetX + canvas.width / STATE.canvas.scale + margin) / CONFIG.CHUNK_SIZE);
  const minChunkY = Math.floor((STATE.canvas.offsetY - margin) / CONFIG.CHUNK_SIZE);
  const maxChunkY = Math.ceil((STATE.canvas.offsetY + canvas.height / STATE.canvas.scale + margin) / CONFIG.CHUNK_SIZE);

  for (let x = minChunkX; x <= maxChunkX; x++) {
    for (let y = minChunkY; y <= maxChunkY; y++) {
      drawChunk(ctx, canvas, x, y);
    }
  }
}

function drawChunk(ctx, canvas, chunkX, chunkY) {
  const chunkSize = CONFIG.CHUNK_SIZE * STATE.canvas.scale;
  const screenX = chunkX * CONFIG.CHUNK_SIZE * STATE.canvas.scale - STATE.canvas.offsetX * STATE.canvas.scale;
  const screenY = chunkY * CONFIG.CHUNK_SIZE * STATE.canvas.scale - STATE.canvas.offsetY * STATE.canvas.scale;

  if (screenX > canvas.width || screenY > canvas.height || 
      screenX + chunkSize < 0 || screenY + chunkSize < 0) {
    return;
  }

  const chunkKey = `${chunkX},${chunkY}`;
  const chunk = STATE.worldState.chunks?.find(c => c.chunk_x === chunkX && c.chunk_y === chunkY) || 
                STATE.chunks.get(chunkKey);

  let fillColor = '#1e3050'; // Default unloaded
  let state = 'UNLOADED';

  if (chunk) {
    state = chunk.state;
    const biome = chunk.biome || chunk.theme;
    
    if (STATE.selectedBiome && biome !== STATE.selectedBiome) {
      fillColor = '#111d30';
      ctx.globalAlpha = 0.2;
    } else {
      fillColor = BIOME_COLORS[biome] || '#666';
      
      // Opacity based on state
      if (state === 'ACTIVE') {
        ctx.globalAlpha = 1.0;
      } else if (state === 'GENERATING') {
        ctx.globalAlpha = 0.5;
      } else if (state === 'SIMULATED') {
        ctx.globalAlpha = 0.3;
      } else {
        ctx.globalAlpha = 0.05;
      }
    }
  }

  // Draw chunk rect
  if (state === 'ACTIVE' && chunk) {
    // Glow effect
    ctx.shadowColor = fillColor;
    ctx.shadowBlur = 10;
  }

  ctx.fillStyle = fillColor;
  ctx.fillRect(screenX, screenY, chunkSize, chunkSize);
  ctx.globalAlpha = 1.0;
  ctx.shadowBlur = 0;

  // Border
  ctx.strokeStyle = STATE.selectedBiome ? '#00d4ff44' : '#1e305077';
  ctx.lineWidth = 1;
  ctx.strokeRect(screenX, screenY, chunkSize, chunkSize);

  // Generation spinner
  if (state === 'GENERATING') {
    drawGenerationSpinner(ctx, screenX + chunkSize / 2, screenY + chunkSize / 2, chunkSize * 0.2);
  }

  // Selection border (military style)
  if (STATE.selectedChunk && STATE.selectedChunk.x === chunkX && STATE.selectedChunk.y === chunkY) {
    ctx.strokeStyle = '#00d4ff';
    ctx.lineWidth = 2;
    ctx.strokeRect(screenX, screenY, chunkSize, chunkSize);

    // Corner ticks
    const tickSize = 5;
    ctx.strokeStyle = '#00ffff';
    ctx.lineWidth = 2;
    
    // Top-left
    ctx.beginPath();
    ctx.moveTo(screenX, screenY + tickSize);
    ctx.lineTo(screenX, screenY);
    ctx.lineTo(screenX + tickSize, screenY);
    ctx.stroke();
    
    // Top-right
    ctx.beginPath();
    ctx.moveTo(screenX + chunkSize - tickSize, screenY);
    ctx.lineTo(screenX + chunkSize, screenY);
    ctx.lineTo(screenX + chunkSize, screenY + tickSize);
    ctx.stroke();
    
    // Bottom-right
    ctx.beginPath();
    ctx.moveTo(screenX + chunkSize, screenY + chunkSize - tickSize);
    ctx.lineTo(screenX + chunkSize, screenY + chunkSize);
    ctx.lineTo(screenX + chunkSize - tickSize, screenY + chunkSize);
    ctx.stroke();
    
    // Bottom-left
    ctx.beginPath();
    ctx.moveTo(screenX + tickSize, screenY + chunkSize);
    ctx.lineTo(screenX, screenY + chunkSize);
    ctx.lineTo(screenX, screenY + chunkSize - tickSize);
    ctx.stroke();
  }
}

function drawGenerationSpinner(ctx, centerX, centerY, radius) {
  const angle = (Date.now() / 500) % (Math.PI * 2);
  const arcSpan = Math.PI * 0.33;

  ctx.strokeStyle = '#00d4ff';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(centerX, centerY, radius, angle, angle + arcSpan);
  ctx.stroke();
}

function drawPlayers(ctx, canvas) {
  STATE.worldState.players?.forEach(player => {
    const screenX = player.world_x * STATE.canvas.scale - STATE.canvas.offsetX * STATE.canvas.scale;
    const screenY = player.world_y * STATE.canvas.scale - STATE.canvas.offsetY * STATE.canvas.scale;

    if (screenX < 0 || screenX > canvas.width || screenY < 0 || screenY > canvas.height) {
      return;
    }

    // Player trail
    const trailKey = player.player_id;
    if (!PLAYER_TRAILS.has(trailKey)) {
      PLAYER_TRAILS.set(trailKey, []);
    }
    const trail = PLAYER_TRAILS.get(trailKey);
    
    // Update trail
    trail.unshift({ x: player.world_x, y: player.world_y });
    if (trail.length > 5) trail.pop();

    // Draw trail (fading)
    const opacities = [0.6, 0.4, 0.28, 0.15, 0.06];
    trail.forEach((pos, idx) => {
      const trailX = pos.x * STATE.canvas.scale - STATE.canvas.offsetX * STATE.canvas.scale;
      const trailY = pos.y * STATE.canvas.scale - STATE.canvas.offsetY * STATE.canvas.scale;

      ctx.fillStyle = `rgba(0, 212, 255, ${opacities[idx] || 0})`;
      ctx.beginPath();
      ctx.arc(trailX, trailY, 3 * STATE.canvas.scale * 0.5, 0, Math.PI * 2);
      ctx.fill();
    });

    // Draw player
    ctx.fillStyle = '#00d4ff';
    ctx.beginPath();
    ctx.arc(screenX, screenY, 6 * STATE.canvas.scale, 0, Math.PI * 2);
    ctx.fill();

    // Player ID label
    ctx.fillStyle = '#00d4ff';
    ctx.font = `11px 'Space Mono'`;
    ctx.textAlign = 'center';
    ctx.fillText(player.player_id.substring(0, 8), screenX, screenY - 16);
  });
}

function drawSelectionOverlay(ctx, canvas) {
  // Render coordinates
  document.getElementById('zoomInfo').textContent = `Zoom: ${STATE.canvas.scale.toFixed(2)}x`;
  
  const worldX = STATE.canvas.offsetX;
  const worldY = STATE.canvas.offsetY;
  document.getElementById('coordsInfo').textContent = `${worldX.toFixed(0)}, ${worldY.toFixed(0)}`;
}

// ============================================================================
// CANVAS INTERACTIONS
// ============================================================================

let isDragging = false;
let dragStartX = 0;
let dragStartY = 0;

function onCanvasMouseDown(e) {
  isDragging = true;
  dragStartX = e.clientX;
  dragStartY = e.clientY;
}

function onCanvasMouseUp() {
  isDragging = false;
}

function onCanvasMouseLeave() {
  isDragging = false;
}

function onCanvasMouseMove(e) {
  const canvas = document.getElementById('worldCanvas');
  const rect = canvas.getBoundingClientRect();
  
  if (isDragging && e.buttons === 1) {
    const dx = e.clientX - dragStartX;
    const dy = e.clientY - dragStartY;

    STATE.canvas.offsetX -= dx / STATE.canvas.scale;
    STATE.canvas.offsetY -= dy / STATE.canvas.scale;

    dragStartX = e.clientX;
    dragStartY = e.clientY;
  }

  // Hover detection
  const screenX = e.clientX - rect.left;
  const screenY = e.clientY - rect.top;

  const worldX = screenX / STATE.canvas.scale + STATE.canvas.offsetX;
  const worldY = screenY / STATE.canvas.scale + STATE.canvas.offsetY;

  const hoverChunkX = Math.floor(worldX / CONFIG.CHUNK_SIZE);
  const hoverChunkY = Math.floor(worldY / CONFIG.CHUNK_SIZE);

  STATE.hoveredChunk = { x: hoverChunkX, y: hoverChunkY };
}

function onCanvasClick(e) {
  if (STATE.hoveredChunk) {
    STATE.selectedChunk = STATE.hoveredChunk;
  }
}

function onCanvasWheel(e) {
  e.preventDefault();

  const canvas = document.getElementById('worldCanvas');
  const rect = canvas.getBoundingClientRect();

  const screenX = e.clientX - rect.left;
  const screenY = e.clientY - rect.top;

  const worldX = screenX / STATE.canvas.scale + STATE.canvas.offsetX;
  const worldY = screenY / STATE.canvas.scale + STATE.canvas.offsetY;

  const zoomFactor = e.deltaY > 0 ? 0.9 : 1.1;
  const newScale = Math.max(0.5, Math.min(4, STATE.canvas.scale * zoomFactor));

  STATE.canvas.offsetX = worldX - (screenX / newScale);
  STATE.canvas.offsetY = worldY - (screenY / newScale);
  STATE.canvas.scale = newScale;
}

function onCanvasContextMenu(e) {
  e.preventDefault();

  if (STATE.hoveredChunk) {
    STATE.selectedChunk = STATE.hoveredChunk;
  }

  const menu = document.getElementById('contextMenu');
  menu.style.left = e.clientX + 'px';
  menu.style.top = e.clientY + 'px';
  menu.style.display = 'block';

  // Menu items
  document.getElementById('generateChunkMenu').onclick = () => {
    if (STATE.selectedChunk) {
      generateChunk(STATE.selectedChunk.x, STATE.selectedChunk.y);
      closeContextMenu();
    }
  };

  document.getElementById('inspectBlueprintMenu').onclick = async () => {
    if (STATE.selectedChunk) {
      const blueprint = await getBlueprint(STATE.selectedChunk.x, STATE.selectedChunk.y);
      if (blueprint) {
        openBlueprint(blueprint);
      }
    }
    closeContextMenu();
  };

  document.getElementById('copyCoordMenu').onclick = () => {
    const coords = `${STATE.selectedChunk.x},${STATE.selectedChunk.y}`;
    navigator.clipboard.writeText(coords);
    addLog(`Copied coords: ${coords}`, 'log-entry-generated');
    closeContextMenu();
  };
}

function onDocumentKeyDown(e) {
  const canvas = document.getElementById('worldCanvas');
  const step = 5;

  switch (e.key) {
    case 'ArrowUp':
      STATE.canvas.offsetY -= step / STATE.canvas.scale;
      e.preventDefault();
      break;
    case 'ArrowDown':
      STATE.canvas.offsetY += step / STATE.canvas.scale;
      e.preventDefault();
      break;
    case 'ArrowLeft':
      STATE.canvas.offsetX -= step / STATE.canvas.scale;
      e.preventDefault();
      break;
    case 'ArrowRight':
      STATE.canvas.offsetX += step / STATE.canvas.scale;
      e.preventDefault();
      break;
  }
}

// ============================================================================
// UI UPDATES
// ============================================================================

function updateConnectionStatus() {
  const dot = document.getElementById('connectionStatus');
  const text = document.getElementById('connectionText');

  if (STATE.connected) {
    dot.className = 'status-dot connected';
    text.textContent = 'Connected';
  } else {
    dot.className = 'status-dot error';
    text.textContent = 'Disconnected';
  }
}

function updateStatusDisplay() {
  const state = STATE.worldState;

  document.getElementById('activeChunksDisplay').textContent = state.active_chunk_count || '—';
  document.getElementById('playersOnlineDisplay').textContent = state.player_count || '—';
  document.getElementById('aiModeDisplay').textContent = (state.ai_mode || 'mock').toUpperCase();

  if (STATE.metrics.uptime_seconds) {
    const hours = Math.floor(STATE.metrics.uptime_seconds / 3600);
    const minutes = Math.floor((STATE.metrics.uptime_seconds % 3600) / 60);
    document.getElementById('uptimeDisplay').textContent = `${hours}h ${minutes}m`;
  }
}

function updateMetricsDisplay(metrics) {
  const updateStatWithAnimation = (elementId, newValue, formatter = (v) => v) => {
    const el = document.getElementById(elementId);
    if (el) {
      const oldValue = el.textContent;
      if (oldValue !== formatter(newValue).toString()) {
        el.classList.add('stat-updating');
        el.textContent = formatter(newValue);
        setTimeout(() => el.classList.remove('stat-updating'), CONFIG.ANIMATION_DURATION);
      }
    }
  };

  updateStatWithAnimation('totalGenerated', metrics.chunks_generated_total);
  updateStatWithAnimation('cacheHits', metrics.blueprint_cache_hits);
  updateStatWithAnimation('avgGenTime', metrics.avg_generation_ms, (v) => v.toFixed(1) + 'ms');
  updateStatWithAnimation('aiCalls', metrics.ai_calls_live + metrics.ai_calls_mock);
}

function updateChunkStates(chunks) {
  chunks?.forEach(chunk => {
    STATE.chunks.set(`${chunk.chunk_x},${chunk.chunk_y}`, chunk);
  });
}

function updatePlayerStates(players) {
  STATE.worldState.players = players || [];
}

function renderBiomeLegend() {
  const legend = document.getElementById('biomeLegend');
  legend.innerHTML = '';

  BIOMES.forEach(biome => {
    const swatch = document.createElement('div');
    swatch.className = 'biome-swatch';
    if (STATE.selectedBiome === biome) {
      swatch.classList.add('active');
    }

    const dot = document.createElement('div');
    dot.className = 'biome-dot';
    dot.style.backgroundColor = BIOME_COLORS[biome];

    const label = document.createElement('span');
    label.textContent = biome.charAt(0).toUpperCase() + biome.slice(1);

    swatch.appendChild(dot);
    swatch.appendChild(label);

    swatch.addEventListener('click', () => {
      if (STATE.selectedBiome === biome) {
        STATE.selectedBiome = null;
      } else {
        STATE.selectedBiome = biome;
      }
      renderBiomeLegend();
    });

    legend.appendChild(swatch);
  });
}

function closeContextMenu() {
  document.getElementById('contextMenu').style.display = 'none';
}

function openBlueprint(blueprint) {
  const modal = document.getElementById('blueprintModal');
  document.getElementById('blueprintTitle').textContent = 
    `Blueprint (${blueprint.chunk_x}, ${blueprint.chunk_y})`;
  document.getElementById('blueprintContent').textContent = 
    JSON.stringify(blueprint, null, 2);
  modal.style.display = 'flex';
}

function closeBlueprint() {
  document.getElementById('blueprintModal').style.display = 'none';
}

// ============================================================================
// LOGGING
// ============================================================================

function addLog(message, className = '') {
  const log = document.getElementById('eventLog');
  const entry = document.createElement('div');
  entry.className = `event-entry ${className}`;
  entry.textContent = message;

  log.appendChild(entry);
  EVENT_LOG.push({ message, className, timestamp: Date.now() });

  // Auto-scroll to bottom
  log.scrollTop = log.scrollHeight;

  // Limit entries
  if (log.children.length > MAX_LOG_ENTRIES) {
    log.removeChild(log.firstChild);
  }
}

function pollMetrics() {
  fetchMetrics();
  setTimeout(pollMetrics, CONFIG.METRICS_POLL_INTERVAL);
}

// ============================================================================
// STARTUP
// ============================================================================

// Send initial ping
setTimeout(() => {
  sendWebSocketMessage({ type: 'ping' });
}, 1000);

// Periodic heartbeat
setInterval(() => {
  sendWebSocketMessage({ type: 'ping' });
}, 30000);

addLog('Dashboard initialized', 'log-entry-init');
