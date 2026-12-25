# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.event.position import (
    PositionClosed,
    PositionOpened,
    PositionUpdated,
)
from tests._factories.account import make_position
from tests._factories.instrument import make_symbol


def test_position_events_creation_and_immutability() -> None:
    pos = make_position()
    symbol = make_symbol()

    ev_opened = PositionOpened(position=pos)
    ev_updated = PositionUpdated(position=pos)
    ev_closed = PositionClosed(symbol=symbol)

    assert ev_opened.position == pos
    assert ev_updated.position == pos
    assert ev_closed.symbol == symbol

    with pytest.raises(AttributeError):
        ev_closed.symbol = symbol  # type: ignore[misc]
