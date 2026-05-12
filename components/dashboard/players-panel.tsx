'use client'

import { PlayerData } from '@/hooks/use-websocket'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

interface PlayersPanelProps {
  players: PlayerData[]
}

export function PlayersPanel({ players }: PlayersPanelProps) {
  return (
    <div className="p-4 space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-accent">Players</h2>
        <p className="text-xs text-muted-foreground">{players.length} active</p>
      </div>

      <div className="space-y-2 max-h-96 overflow-y-auto">
        {players.length === 0 ? (
          <div className="text-muted-foreground text-sm p-4 text-center">
            No players connected
          </div>
        ) : (
          players.map(player => (
            <Card key={player.player_id} className="bg-card border-border">
              <CardContent className="pt-4">
                <div className="space-y-2">
                  <p className="text-sm font-mono text-accent truncate">{player.player_id}</p>
                  <div className="text-xs space-y-1">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Chunk:</span>
                      <span className="font-mono">({player.chunk_x}, {player.chunk_y})</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Position:</span>
                      <span className="font-mono">({player.x.toFixed(1)}, {player.y.toFixed(1)})</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Connected:</span>
                      <span className="font-mono">{new Date(player.connected_at * 1000).toLocaleTimeString()}</span>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  )
}
