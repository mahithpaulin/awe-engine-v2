'use client'

import { useEffect, useRef, useState, useCallback } from 'react'

export interface ChunkData {
  chunk_id: string
  x: number
  y: number
  state: string
  biome: string
  difficulty: number
  theme: string
  structures: number
  npcs: number
}

export interface PlayerData {
  player_id: string
  chunk_x: number
  chunk_y: number
  x: number
  y: number
  connected_at: number
}

export interface WorldStateData {
  timestamp: number
  chunks: ChunkData[]
  players: PlayerData[]
  metrics: {
    chunks_active: number
    chunks_total: number
    players_active: number
  }
}

type WSState = 'disconnected' | 'connecting' | 'connected' | 'error'

export function useWebSocket() {
  const [state, setState] = useState<WSState>('disconnected')
  const [worldState, setWorldState] = useState<WorldStateData | null>(null)
  const [playersState, setPlayersState] = useState<PlayerData[]>([])
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>()
  const heartbeatTimeoutRef = useRef<NodeJS.Timeout>()
  const playerIdRef = useRef<string>(generatePlayerId())

  const connect = useCallback(() => {
    if (wsRef.current) return

    setState('connecting')
    
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${process.env.NEXT_PUBLIC_API_URL || 'localhost:8000'}/awe/ws/${playerIdRef.current}`

    try {
      const ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        console.log('[v0] WebSocket connected')
        setState('connected')
        
        // Send join message
        ws.send(JSON.stringify({
          type: 'join',
          data: { chunk_x: 0, chunk_y: 0 }
        }))

        // Request initial state
        ws.send(JSON.stringify({
          type: 'state_request',
          data: {}
        }))
      }

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data)
          
          if (message.type === 'world_state') {
            setWorldState(message.data)
            setPlayersState(message.data.players || [])
          } else if (message.type === 'player_moved') {
            setPlayersState(prev => 
              prev.map(p => p.player_id === message.player_id ? message : p)
            )
          } else if (message.type === 'ping') {
            // Respond to heartbeat
            ws.send(JSON.stringify({ type: 'pong' }))
            resetHeartbeatTimeout()
          }
        } catch (err) {
          console.error('[v0] Error parsing WebSocket message:', err)
        }
      }

      ws.onerror = (err) => {
        console.error('[v0] WebSocket error:', err)
        setState('error')
      }

      ws.onclose = () => {
        console.log('[v0] WebSocket disconnected')
        setState('disconnected')
        wsRef.current = null
        
        // Attempt reconnect
        reconnectTimeoutRef.current = setTimeout(() => {
          connect()
        }, 3000)
      }

      wsRef.current = ws
    } catch (err) {
      console.error('[v0] Failed to create WebSocket:', err)
      setState('error')
    }
  }, [])

  const resetHeartbeatTimeout = useCallback(() => {
    if (heartbeatTimeoutRef.current) {
      clearTimeout(heartbeatTimeoutRef.current)
    }
    
    heartbeatTimeoutRef.current = setTimeout(() => {
      console.warn('[v0] Heartbeat timeout')
      if (wsRef.current) {
        wsRef.current.close()
      }
    }, 45000) // 45 seconds
  }, [])

  const sendMessage = useCallback((message: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message))
    }
  }, [])

  useEffect(() => {
    connect()

    return () => {
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current)
      if (heartbeatTimeoutRef.current) clearTimeout(heartbeatTimeoutRef.current)
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [connect])

  return {
    state,
    worldState,
    playersState,
    sendMessage,
    playerId: playerIdRef.current
  }
}

function generatePlayerId(): string {
  return `player_${Math.random().toString(36).substring(2, 11)}_${Date.now()}`
}
