'use client'

import { EngineMetrics } from '@/hooks/use-engine-metrics'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

interface MetricsPanelProps {
  metrics: EngineMetrics | null
  isLoading: boolean
}

export function MetricsPanel({ metrics, isLoading }: MetricsPanelProps) {
  const formatUptime = (seconds: number) => {
    const h = Math.floor(seconds / 3600)
    const m = Math.floor((seconds % 3600) / 60)
    const s = Math.floor(seconds % 60)
    return `${h}h ${m}m ${s}s`
  }

  return (
    <div className="p-4 space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-accent mb-4">Engine Metrics</h2>
      </div>

      {isLoading ? (
        <div className="text-muted-foreground text-sm">Loading metrics...</div>
      ) : metrics ? (
        <>
          {/* Uptime */}
          <Card className="bg-card border-border">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Uptime</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-accent">{formatUptime(metrics.uptime_seconds)}</div>
            </CardContent>
          </Card>

          {/* Chunks */}
          <Card className="bg-card border-border">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Chunks</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Active:</span>
                <span className="font-mono text-accent">{metrics.chunks_active}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Generated:</span>
                <span className="font-mono text-foreground">{metrics.chunks_generated_total}</span>
              </div>
            </CardContent>
          </Card>

          {/* Cache Stats */}
          <Card className="bg-card border-border">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Blueprint Cache</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Hits:</span>
                <span className="font-mono text-accent">{metrics.blueprint_cache_hits}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Misses:</span>
                <span className="font-mono text-foreground">{metrics.blueprint_cache_misses}</span>
              </div>
              {metrics.blueprint_cache_hits + metrics.blueprint_cache_misses > 0 && (
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Hit Rate:</span>
                  <span className="font-mono text-foreground">
                    {(
                      (metrics.blueprint_cache_hits / (metrics.blueprint_cache_hits + metrics.blueprint_cache_misses)) * 100
                    ).toFixed(1)}%
                  </span>
                </div>
              )}
            </CardContent>
          </Card>

          {/* AI Calls */}
          <Card className="bg-card border-border">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">AI Calls</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Live (Gemini):</span>
                <span className="font-mono text-accent">{metrics.ai_calls.live}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Mock:</span>
                <span className="font-mono text-foreground">{metrics.ai_calls.mock}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Failed:</span>
                <span className="font-mono text-red-500">{metrics.ai_calls.failed}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Timeout:</span>
                <span className="font-mono text-yellow-500">{metrics.ai_calls.timeout}</span>
              </div>
            </CardContent>
          </Card>

          {/* Generation Stats */}
          <Card className="bg-card border-border">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Generation</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Count:</span>
                <span className="font-mono text-foreground">{metrics.generation.count}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Avg Time:</span>
                <span className="font-mono text-foreground">{metrics.generation.avg_ms.toFixed(2)}ms</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Total Time:</span>
                <span className="font-mono text-foreground">{(metrics.generation.total_ms / 1000).toFixed(2)}s</span>
              </div>
            </CardContent>
          </Card>

          {/* Peak Players */}
          <Card className="bg-card border-border">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Players</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Peak:</span>
                <span className="font-mono text-foreground">{metrics.players_peak}</span>
              </div>
            </CardContent>
          </Card>
        </>
      ) : (
        <div className="text-muted-foreground text-sm">Unable to load metrics</div>
      )}
    </div>
  )
}
