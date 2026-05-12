'use client'

import { useEffect, useState } from 'react'
import { WorldView } from '@/components/dashboard/world-view'
import { PlayersPanel } from '@/components/dashboard/players-panel'
import { MetricsPanel } from '@/components/dashboard/metrics-panel'
import { GenerationLog } from '@/components/dashboard/generation-log'
import { useWebSocket } from '@/hooks/use-websocket'
import { useEngineMetrics } from '@/hooks/use-engine-metrics'

export default function Home() {
  const [selectedChunk, setSelectedChunk] = useState<{ x: number; y: number } | null>(null)
  const { state: wsState, worldState, playersState } = useWebSocket()
  const { metrics, isLoading } = useEngineMetrics()

  return (
    <main className="w-full h-screen bg-background text-foreground">
      {/* Header */}
      <div className="border-b border-border px-6 py-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-accent">AWE Engine v2</h1>
          <p className="text-sm text-muted-foreground">Adaptive World Engine - Multiplayer Procedural Generation</p>
        </div>
        <div className="flex items-center gap-2">
          <div className={`w-3 h-3 rounded-full ${
            wsState === 'connected' ? 'bg-green-500' : wsState === 'connecting' ? 'bg-yellow-500' : 'bg-red-500'
          }`} />
          <span className="text-sm text-muted-foreground capitalize">{wsState}</span>
        </div>
      </div>

      {/* Main Layout: Grid - Left Sidebar, Center Content, Right Panel */}
      <div className="flex h-[calc(100vh-73px)]">
        {/* Left Sidebar */}
        <div className="w-80 border-r border-border overflow-y-auto bg-secondary">
          <MetricsPanel metrics={metrics} isLoading={isLoading} />
        </div>

        {/* Center - World View */}
        <div className="flex-1 border-r border-border overflow-hidden">
          <WorldView
            chunks={worldState?.chunks || []}
            players={worldState?.players || []}
            onChunkSelect={setSelectedChunk}
            selectedChunk={selectedChunk}
          />
        </div>

        {/* Right Sidebar */}
        <div className="w-96 border-l border-border overflow-y-auto bg-secondary flex flex-col">
          <div className="flex-1 overflow-y-auto">
            <PlayersPanel players={playersState} />
          </div>
          <div className="border-t border-border p-4">
            <GenerationLog />
          </div>
        </div>
      </div>
    </main>
  )
}
