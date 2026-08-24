from fastapi import APIRouter

from ..game.room_manager import RoomManager


def create_room_router(room_manager: RoomManager) -> APIRouter:
    router = APIRouter()

    @router.get('')
    def list_rooms():
        return [room.model_dump(mode='json') for room in room_manager.get_room_list()]

    return router
