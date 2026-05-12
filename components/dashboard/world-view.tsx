'use client'

import { useMemo, useRef, useEffect } from 'react'
import { ChunkData, PlayerData } from '@/hooks/use-websocket'

interface WorldViewProps {
  chunks: ChunkData[]
  players: PlayerData[]
  onChunkSelect: (chunk: { x: number; y: number } | null) => void
  selectedChunk: { x: number; y: number } | null
}

const BIOME_COLORS = {
  forest: '#22c55e',
  desert: '#eab308',
  mountain: '#94a3b8',
  grassland: '#84cc16',
  swamp: '#8b5cf6'
}

const STATE_COLORS = {
  ACTIVE: '#06b6d4',
  SIMULATED: '#6b7280',
  GENERATING: '#f59e0b',
  LOADING: '#3b82f6',
  UNLOADED: '#1f2937'
}

export function WorldView({
  chunks,
  players,
  onChunkSelect,
  selectedChunk
}: WorldViewProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  
  const bounds = useMemo(() => {
    if (chunks.length === 0) {
      return { minX: -5, maxX: 5, minY: -5, maxY: 5 }
    }
    
    let minX = Infinity, maxX = -Infinity
    let minY = Infinity, maxY = -Infinity
    
    chunks.forEach(c => {
      minX = Math.min(minX, c.x)
      maxX = Math.max(maxX, c.x)
      minY = Math.min(minY, c.y)
      maxY = Math.max(maxY, c.y)
    })
    
    // Add padding
    minX -= 1
    maxX += 1
    minY -= 1
    maxY += 1
    
    return { minX, maxX, minY, maxY }
  }, [chunks])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const width = canvas.width
    const height = canvas.height
    
    // Clear
    ctx.fillStyle = '#0a0e27'
    ctx.fillRect(0, 0, width, height)

    const worldWidth = bounds.maxX - bounds.minX
    const worldHeight = bounds.maxY - bounds.minY
    const cellSize = Math.min(width / (worldWidth + 1), height / (worldHeight + 1))
    
    const offsetX = (width - worldWidth * cellSize) / 2
    const offsetY = (height - worldHeight * cellSize) / 2

    // Draw grid
    ctx.strokeStyle = '#1e293b'
    ctx.lineWidth = 1
    for (let x = bounds.minX; x <= bounds.maxX; x++) {
      const px = offsetX + (x - bounds.minX) * cellSize
      ctx.beginPath()
      ctx.moveTo(px, offsetY)
      ctx.lineTo(px, offsetY + worldHeight * cellSize)
      ctx.stroke()
    }
    for (let y = bounds.minY; y <= bounds.maxY; y++) {
      const py = offsetY + (y - bounds.minY) * cellSize
      ctx.beginPath()
      ctx.moveTo(offsetX, py)
      ctx.lineTo(offsetX + worldWidth * cellSize, py)
      ctx.stroke()
    }

    // Draw chunks
    chunks.forEach(chunk => {
      const x = offsetX + (chunk.x - bounds.minX) * cellSize
      const y = offsetY + (chunk.y - bounds.minY) * cellSize
      
      const isSelected = selectedChunk && selectedChunk.x === chunk.x && selectedChunk.y === chunk.y
      
      ctx.fillStyle = STATE_COLORS[chunk.state as keyof typeof STATE_COLORS] || '#1f2937'
      ctx.fillRect(x + 2, y + 2, cellSize - 4, cellSize - 4)
      
      // Border for selected
      if (isSelected) {
        ctx.strokeStyle = '#06b6d4'
        ctx.lineWidth = 3
        ctx.strokeRect(x + 2, y + 2, cellSize - 4, cellSize - 4)
      }
      
      // Text
      ctx.fillStyle = '#e5e7eb'
      ctx.font = '10px monospace'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillText(`${chunk.x},${chunk.y}`, x + cellSize / 2, y + cellSize / 2 - 6)
      ctx.fillText(`L${chunk.difficulty}`, x + cellSize / 2, y + cellSize / 2 + 6)
    })

    // Draw players
    players.forEach(player => {
      const x = offsetX + (player.chunk_x - bounds.minX) * cellSize + (player.x / 64) * cellSize
      const y = offsetY + (player.chunk_y - bounds.minY) * cellSize + (player.y / 64) * cellSize
      
      ctx.fillStyle = '#3b82f6'
      ctx.beginPath()
      ctx.arc(x, y, 4, 0, Math.PI * 2)
      ctx.fill()
      
      // Outline
      ctx.strokeStyle = '#06b6d4'
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.arc(x, y, 4, 0, Math.PI * 2)
      ctx.stroke()
    })
  }, [chunks, players, bounds, selectedChunk])

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current
    if (!canvas) return

    const rect = canvas.getBoundingClientRect()
    const clickX = (e.clientX - rect.left) / rect.width
    const clickY = (e.clientY - rect.top) / rect.height

    const worldWidth = bounds.maxX - bounds.minX
    const worldHeight = bounds.maxY - bounds.minY
    const cellSize = Math.min(canvas.width / (worldWidth + 1), canvas.height / (worldHeight + 1))
    
    const offsetX = (canvas.width - worldWidth * cellSize) / 2
    const offsetY = (canvas.height - worldHeight * cellSize) / 2

    const chunkX = bounds.minX + Math.floor((clickX * canvas.width - offsetX) / cellSize)
    const chunkY = bounds.minY + Math.floor((clickY * canvas.height - offsetY) / cellSize)

    const chunk = chunks.find(c => c.x === chunkX && c.y === chunkY)
    if (chunk) {
      onChunkSelect({ x: chunk.x, y: chunk.y })
    } else {
      onChunkSelect(null)
    }
  }

  return (
    <div className="flex flex-col h-full gap-4 p-4 bg-background">
      <div>
        <h2 className="text-lg font-semibold text-accent">World Grid</h2>
        <p className="text-xs text-muted-foreground">Click a chunk to inspect details</p>
      </div>
      <canvas
        ref={canvasRef}
        width={800}
        height={600}
        onClick={handleCanvasClick}
        className="flex-1 border border-border rounded cursor-pointer"
      />
    </div>
  )
}
