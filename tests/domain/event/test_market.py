# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.event.dto import BarDto, TickDto
from avin.domain.time.timeframe import TimeFrame
from tests._factories.instrument import make_symbol
from tests._factories.market import make_bar, make_tick


def test_market_events_creation_and_immutability() -> None:
    symbol = make_symbol()
    bar = make_bar()
    tick = make_tick()

    ev_bar = BarDto(symbol=symbol, tf=TimeFrame.H1, bar=bar)
    ev_tick = TickDto(symbol=symbol, tick=tick)

    assert ev_bar.symbol == symbol
    assert ev_bar.tf is TimeFrame.H1
    assert ev_bar.bar == bar

    assert ev_tick.symbol == symbol
    assert ev_tick.tick == tick

    with pytest.raises(AttributeError):
        ev_bar.bar = bar  # type: ignore[misc]
