from typing import Dict, List, Optional

from ..connection_manager import ConnectionManager
from ..schemas import GameState, RoomInfo
from .game_room import GameRoom


class RoomManager:
    def __init__(self, connections: ConnectionManager):
        self.rooms: Dict[str, GameRoom] = {}
        self.player_room_map: Dict[str, str] = {}
        self.connections = connections

    def create_room(self, name: str) -> GameRoom:
        room = GameRoom(name, self._broadcast_state)
        self.rooms[room.id] = room
        return room

    def join_room(self, room_id: str, player_id: str, player_name: str) -> dict:
        room = self.rooms.get(room_id)
        if room is None:
            return {'success': False, 'error': 'Room not found'}
        if room.is_full():
            return {'success': False, 'error': 'Room is full'}
        if room.get_status() != 'waiting':
            return {'success': False, 'error': 'Game already started'}
        if player_id in self.player_room_map:
            return {'success': False, 'error': 'Already in a room'}

        player = room.add_player(player_id, player_name)
        if player is None:
            return {'success': False, 'error': 'Could not join room'}

        self.player_room_map[player_id] = room_id
        return {'success': True, 'room': room, 'player': player}

    async def start_game(self, player_id: str) -> dict:
        room_id = self.player_room_map.get(player_id)
        if not room_id:
            return {'success': False, 'error': 'Not in a room'}

        room = self.rooms.get(room_id)
        if room is None:
            return {'success': False, 'error': 'Room not found'}
        if not room.can_start():
            return {'success': False, 'error': 'Need at least 2 players to start'}

        started = room.start_game()
        if not started:
            return {'success': False, 'error': 'Could not start game'}

        await self.connections.send_to_room(room_id, 'gameStarted', None)
        return {'success': True}

    async def leave_room(self, player_id: str) -> None:
        room_id = self.player_room_map.pop(player_id, None)
        if not room_id:
            return

        room = self.rooms.get(room_id)
        if room is None:
            return

        room.remove_player(player_id)
        self.connections.leave_room(player_id, room_id)
        await self.connections.send_to_room(room_id, 'playerLeft', player_id)

        if room.is_empty():
            del self.rooms[room_id]

    async def handle_troop_move(self, player_id: str, input_data: dict) -> None:
        room_id = self.player_room_map.get(player_id)
        if not room_id:
            return
        room = self.rooms.get(room_id)
        if room is not None:
            await room.handle_troop_move(player_id, input_data)

    def get_player_room(self, player_id: str) -> Optional[GameRoom]:
        room_id = self.player_room_map.get(player_id)
        if not room_id:
            return None
        return self.rooms.get(room_id)

    def get_room_list(self) -> List[RoomInfo]:
        return [room.get_info() for room in self.rooms.values()]

    async def _broadcast_state(self, room_id: str, state: GameState) -> None:
        await self.connections.send_to_room(room_id, 'gameState', state.model_dump(mode='json'))
