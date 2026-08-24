import asyncio
import time
import uuid
from typing import Awaitable, Callable, Dict, List, Optional

from ..constants import (
    GRID_COLS,
    GRID_ROWS,
    MAX_PLAYERS,
    MIN_PLAYERS,
    PLAYER_COLORS,
    STARTING_TROOPS,
    TROOP_CAP,
    TROOP_GENERATION_INTERVAL,
    WIN_THRESHOLD,
)
from ..schemas import GameState, Player, RoomInfo, RoomStatus, Tile
from .input_validator import is_adjacent, validate_troop_move

OnUpdate = Callable[[str, GameState], Awaitable[None]]


class GameRoom:
    def __init__(self, name: str, on_update: OnUpdate):
        self.id = str(uuid.uuid4())
        self.name = name
        self.on_update = on_update

        self.players: Dict[str, Player] = {}
        self.tiles: List[List[Tile]] = [
            [Tile(x=x, y=y, owner=None, troops=0) for x in range(GRID_COLS)]
            for y in range(GRID_ROWS)
        ]
        self.tick = 0
        self.status: RoomStatus = 'waiting'
        self.winner: Optional[str] = None
        self._troop_task: Optional[asyncio.Task] = None
        self._color_index = 0

    def add_player(self, player_id: str, player_name: str) -> Optional[Player]:
        if len(self.players) >= MAX_PLAYERS or self.status != 'waiting':
            return None

        player = Player(id=player_id, name=player_name, color=PLAYER_COLORS[self._color_index])
        self._color_index += 1
        self.players[player_id] = player
        return player

    def remove_player(self, player_id: str) -> None:
        if player_id not in self.players:
            return
        del self.players[player_id]

        for row in self.tiles:
            for tile in row:
                if tile.owner == player_id:
                    tile.owner = None
                    tile.troops = 0

        if not self.players:
            self._stop_game()

    def start_game(self) -> bool:
        if len(self.players) < MIN_PLAYERS or self.status != 'waiting':
            return False

        corners = [
            (0, 0),
            (GRID_COLS - 1, GRID_ROWS - 1),
            (GRID_COLS - 1, 0),
            (0, GRID_ROWS - 1),
        ]

        for i, player_id in enumerate(self.players):
            x, y = corners[i]
            self.tiles[y][x].owner = player_id
            self.tiles[y][x].troops = STARTING_TROOPS

        self.status = 'playing'
        self._troop_task = asyncio.create_task(self._troop_loop())
        return True

    async def _troop_loop(self) -> None:
        interval = TROOP_GENERATION_INTERVAL / 1000
        while True:
            await asyncio.sleep(interval)
            self._generate_troops()
            self.tick += 1
            await self.on_update(self.id, self._build_state())

    async def handle_troop_move(self, player_id: str, raw: dict) -> None:
        if not validate_troop_move(raw) or self.status != 'playing':
            return

        from_x, from_y = raw['fromX'], raw['fromY']
        to_x, to_y = raw['toX'], raw['toY']
        amount = raw['amount']

        from_tile = self.tiles[from_y][from_x]
        to_tile = self.tiles[to_y][to_x]

        if from_tile.owner != player_id:
            return
        if not is_adjacent(from_x, from_y, to_x, to_y):
            return
        if from_tile.troops <= 1:
            return

        send = min(amount, from_tile.troops - 1)
        from_tile.troops -= send

        if to_tile.owner == player_id:
            to_tile.troops = min(TROOP_CAP, to_tile.troops + send)
        elif to_tile.owner is None:
            to_tile.owner = player_id
            to_tile.troops = min(TROOP_CAP, send)
        else:
            if send > to_tile.troops:
                to_tile.owner = player_id
                to_tile.troops = min(TROOP_CAP, send - to_tile.troops)
            else:
                to_tile.troops -= send
                if to_tile.troops == 0:
                    to_tile.owner = None

        self._check_win()
        await self.on_update(self.id, self._build_state())

    def get_players(self) -> Dict[str, Player]:
        return dict(self.players)

    def get_info(self) -> RoomInfo:
        return RoomInfo(
            id=self.id,
            name=self.name,
            playerCount=len(self.players),
            maxPlayers=MAX_PLAYERS,
            status=self.status,
        )

    def can_start(self) -> bool:
        return len(self.players) >= MIN_PLAYERS and self.status == 'waiting'

    def is_full(self) -> bool:
        return len(self.players) >= MAX_PLAYERS

    def is_empty(self) -> bool:
        return len(self.players) == 0

    def get_status(self) -> RoomStatus:
        return self.status

    def _generate_troops(self) -> None:
        for row in self.tiles:
            for tile in row:
                if tile.owner is not None and tile.troops < TROOP_CAP:
                    tile.troops += 1

    def _check_win(self) -> None:
        counts = {player_id: 0 for player_id in self.players}

        for row in self.tiles:
            for tile in row:
                if tile.owner in counts:
                    counts[tile.owner] += 1

        for player_id, count in counts.items():
            if count >= WIN_THRESHOLD:
                self.winner = player_id
                self.status = 'finished'
                self._stop_game()
                return

    def _stop_game(self) -> None:
        if self._troop_task is not None:
            self._troop_task.cancel()
            self._troop_task = None

    def _build_state(self) -> GameState:
        return GameState(
            tiles=[[tile.model_copy() for tile in row] for row in self.tiles],
            players={pid: p.model_copy() for pid, p in self.players.items()},
            tick=self.tick,
            timestamp=int(time.time() * 1000),
            status=self.status,
            winner=self.winner,
        )
