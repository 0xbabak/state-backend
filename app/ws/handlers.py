from typing import Any, Dict

from ..connection_manager import ConnectionManager
from ..game.room_manager import RoomManager


async def handle_message(
    player_id: str,
    message: Dict[str, Any],
    room_manager: RoomManager,
    connections: ConnectionManager,
) -> None:
    event = message.get('event')
    data = message.get('data')

    if event == 'createRoom':
        name = data.get('name') if isinstance(data, dict) else None
        if not isinstance(name, str) or not name.strip():
            await connections.send_to(player_id, 'error', 'Invalid room name')
            return
        room = room_manager.create_room(name.strip())
        await connections.send_to(player_id, 'roomCreated', room.get_info().model_dump(mode='json'))

    elif event == 'joinRoom':
        room_id = data.get('roomId') if isinstance(data, dict) else None
        player_name = data.get('playerName') if isinstance(data, dict) else None
        if not room_id or not player_name:
            await connections.send_to(player_id, 'error', 'Invalid join data')
            return

        result = room_manager.join_room(room_id, player_id, player_name.strip())
        if not result['success']:
            await connections.send_to(player_id, 'error', result['error'])
            return

        room = result['room']
        player = result['player']
        connections.join_room(player_id, room_id)
        await connections.send_to(player_id, 'roomJoined', {
            'roomId': room_id,
            'playerId': player_id,
            'playerColor': player.color,
            'players': {pid: p.model_dump(mode='json') for pid, p in room.get_players().items()},
        })
        await connections.send_to_room(room_id, 'playerJoined', player.model_dump(mode='json'), exclude=player_id)

    elif event == 'leaveRoom':
        await room_manager.leave_room(player_id)
        await connections.send_to(player_id, 'roomLeft', None)

    elif event == 'getRooms':
        rooms = [room.model_dump(mode='json') for room in room_manager.get_room_list()]
        await connections.send_to(player_id, 'roomList', rooms)

    elif event == 'startGame':
        result = await room_manager.start_game(player_id)
        if not result['success']:
            await connections.send_to(player_id, 'error', result['error'])

    elif event == 'sendTroops':
        if isinstance(data, dict):
            await room_manager.handle_troop_move(player_id, data)


async def handle_disconnect(player_id: str, room_manager: RoomManager, connections: ConnectionManager) -> None:
    await room_manager.leave_room(player_id)
    connections.disconnect(player_id)
