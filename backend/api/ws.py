"""AWE Engine v2 - WebSocket connection manager"""
import json
import logging
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for multiplayer coordination"""
    
    def __init__(self):
        self._connections: dict[str, WebSocket] = {}
    
    async def connect(self, player_id: str, websocket: WebSocket) -> None:
        """Accept and register a new connection"""
        await websocket.accept()
        
        # BUG FIX #11: Close old connection before replacing
        if player_id in self._connections:
            try:
                await self._connections[player_id].close(code=1000)
                logger.info(f"Closed previous connection for {player_id}")
            except Exception as e:
                logger.warning(f"Error closing previous connection for {player_id}: {e}")
        
        self._connections[player_id] = websocket
        logger.info(f"Player {player_id} connected via WebSocket")
    
    async def disconnect(self, player_id: str) -> None:
        """Disconnect a player"""
        if player_id in self._connections:
            try:
                await self._connections[player_id].close()
            except Exception:
                pass
            del self._connections[player_id]
            logger.info(f"Player {player_id} disconnected")
    
    async def send(self, player_id: str, data: dict) -> None:
        """Send message to a specific player"""
        if player_id in self._connections:
            try:
                await self._connections[player_id].send_json(data)
            except Exception as e:
                logger.warning(f"Error sending to {player_id}: {e}")
                await self.disconnect(player_id)
    
    async def broadcast(self, data: dict, exclude_player: str = None) -> None:
        """Broadcast message to all connected players"""
        disconnected = []
        for player_id in list(self._connections.keys()):
            if exclude_player and player_id == exclude_player:
                continue
            try:
                await self._connections[player_id].send_json(data)
            except Exception as e:
                logger.warning(f"Broadcast error to {player_id}: {e}")
                disconnected.append(player_id)
        
        for player_id in disconnected:
            await self.disconnect(player_id)
    
    def get_connected_players(self) -> list[str]:
        """Get list of connected player IDs"""
        return list(self._connections.keys())
