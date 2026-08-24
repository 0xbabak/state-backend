from typing import Dict, List, Literal, Optional

from pydantic import BaseModel

RoomStatus = Literal['waiting', 'playing', 'finished']


class Tile(BaseModel):
    x: int
    y: int
    owner: Optional[str] = None
    troops: int = 0


class Player(BaseModel):
    id: str
    name: str
    color: str


class GameState(BaseModel):
    tiles: List[List[Tile]]
    players: Dict[str, Player]
    tick: int
    timestamp: int
    status: RoomStatus
    winner: Optional[str] = None


class TroopMoveInput(BaseModel):
    fromX: int
    fromY: int
    toX: int
    toY: int
    amount: int


class RoomInfo(BaseModel):
    id: str
    name: str
    playerCount: int
    maxPlayers: int
    status: RoomStatus
