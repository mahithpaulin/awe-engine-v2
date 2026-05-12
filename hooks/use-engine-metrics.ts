'use client'

import { useEffect, useState } from 'react'

export interface EngineMetrics {
  started_at: number
  uptime_seconds: number
  chunks_generated_total: number
  chunks_active: number
  blueprint_cache_hits: number
  blueprint_cache_misses: number
  ai_calls: {
    live: number
    mock: number
    failed: number
    timeout: number
  }
  generation: {
    count: number
    total_ms: number
    avg_ms: number
  }
  players_peak: number
  ws_connections_total: number
}

export function useEngineMetrics() {
  const [metrics, setMetrics] = useState<EngineMetrics | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const response = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/awe/metrics`
        )
        if (response.ok) {
          const data = await response.json()
          setMetrics(data.metrics)
        }
      } catch (err) {
        console.error('[v0] Error fetching metrics:', err)
      } finally {
        setIsLoading(false)
      }
    }

    fetchMetrics()
    const interval = setInterval(fetchMetrics, 2000) // Fetch every 2 seconds

    return () => clearInterval(interval)
  }, [])

  return { metrics, isLoading }
}
