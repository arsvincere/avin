# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.market.direction import Direction
from avin.domain.market.side import Side


def test_direction_values_and_str() -> None:
    assert Direction.LONG == 1
    assert Direction.SHORT == -1
    assert str(Direction.LONG) == "Long"
    assert str(Direction.SHORT) == "Short"


def test_direction_sides_and_opposite() -> None:
    assert Direction.LONG.entry_side is Side.BUY
    assert Direction.LONG.exit_side is Side.SELL
    assert Direction.LONG.opposite is Direction.SHORT

    assert Direction.SHORT.entry_side is Side.SELL
    assert Direction.SHORT.exit_side is Side.BUY
    assert Direction.SHORT.opposite is Direction.LONG


def test_direction_from_side() -> None:
    assert Direction.from_side(Side.BUY) is Direction.LONG
    assert Direction.from_side(Side.SELL) is Direction.SHORT


def test_direction_key_and_from_key() -> None:
    assert Direction.LONG.key() == "long"
    assert Direction.SHORT.key() == "short"

    assert Direction.from_key("long") is Direction.LONG
    assert Direction.from_key("  SHORT  ") is Direction.SHORT
    assert Direction.from_key("Long") is Direction.LONG

    with pytest.raises(ValueError, match="Unknown direction"):
        Direction.from_key("unknown")
