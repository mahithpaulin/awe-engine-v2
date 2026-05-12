'use client'

import { useEffect, useState } from 'react'

interface LogEntry {
  id: string
  timestamp: number
  type: 'generation' | 'error' | 'info'
  message: string
}

export function GenerationLog() {
  const [logs, setLogs] = useState<LogEntry[]>([])

  useEffect(() => {
    // In a real implementation, this would connect to a server-sent events stream
    // or WebSocket channel for real-time log updates. For now, show placeholder.
    
    const initialLogs: LogEntry[] = [
      {
        id: '1',
        timestamp: Date.now(),
        type: 'info',
        message: 'Engine initialized'
      }
    ]
    
    setLogs(initialLogs)
  }, [])

  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold text-accent">Activity Log</h3>
      <div className="text-xs space-y-1 max-h-40 overflow-y-auto font-mono">
        {logs.length === 0 ? (
          <div className="text-muted-foreground">No activity</div>
        ) : (
          logs.map(entry => (
            <div
              key={entry.id}
              className={`py-1 px-2 rounded border-l-2 ${
                entry.type === 'error'
                  ? 'border-red-500 text-red-400 bg-red-500/5'
                  : entry.type === 'generation'
                  ? 'border-green-500 text-green-400 bg-green-500/5'
                  : 'border-blue-500 text-blue-400 bg-blue-500/5'
              }`}
            >
              <span className="text-xs text-muted-foreground">
                {new Date(entry.timestamp).toLocaleTimeString()}
              </span>
              {' '}{entry.message}
            </div>
          ))
        )}
      </div>
    </div>
  )
}
