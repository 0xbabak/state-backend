from typing import Any

from ..constants import GRID_COLS, GRID_ROWS

REQUIRED_KEYS = ('fromX', 'fromY', 'toX', 'toY', 'amount')


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_troop_move(raw: Any) -> bool:
    if not isinstance(raw, dict):
        return False
    if not all(key in raw for key in REQUIRED_KEYS):
        return False

    from_x, from_y = raw['fromX'], raw['fromY']
    to_x, to_y = raw['toX'], raw['toY']
    amount = raw['amount']

    if not all(_is_int(v) for v in (from_x, from_y, to_x, to_y, amount)):
        return False

    return (
        0 <= from_x < GRID_COLS and 0 <= from_y < GRID_ROWS and
        0 <= to_x < GRID_COLS and 0 <= to_y < GRID_ROWS and
        amount >= 1
    )


def is_adjacent(x1: int, y1: int, x2: int, y2: int) -> bool:
    return abs(x1 - x2) + abs(y1 - y2) == 1
