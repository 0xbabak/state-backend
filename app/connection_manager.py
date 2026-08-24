from typing import Any, Dict, Optional, Set

from fastapi import WebSocket


class ConnectionManager:
    """Tracks live WebSocket connections and their room membership,
    and broadcasts events to every connection in a given room."""

    def __init__(self) -> None:
        self._connections: Dict[str, WebSocket] = {}
        self._rooms: Dict[str, Set[str]] = {}

    async def connect(self, player_id: str, websocket: WebSocket) -> None:
        self._connections[player_id] = websocket

    def disconnect(self, player_id: str) -> None:
        self._connections.pop(player_id, None)
        for members in self._rooms.values():
            members.discard(player_id)

    def join_room(self, player_id: str, room_id: str) -> None:
        self._rooms.setdefault(room_id, set()).add(player_id)

    def leave_room(self, player_id: str, room_id: str) -> None:
        members = self._rooms.get(room_id)
        if members is None:
            return
        members.discard(player_id)
        if not members:
            del self._rooms[room_id]

    async def send_to(self, player_id: str, event: str, data: Any) -> None:
        websocket = self._connections.get(player_id)
        if websocket is None:
            return
        await websocket.send_json({'event': event, 'data': data})

    async def send_to_room(self, room_id: str, event: str, data: Any, exclude: Optional[str] = None) -> None:
        for member_id in list(self._rooms.get(room_id, set())):
            if member_id == exclude:
                continue
            await self.send_to(member_id, event, data)
