# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.command.stream import (
    SubBars,
    SubBook,
    SubTicks,
    UnsubBars,
    UnsubBook,
    UnsubTicks,
)
from avin.domain.time.timeframe import TimeFrame
from tests._factories.instrument import make_symbol


def test_market_commands_creation_keys_and_validation() -> None:
    symbol = make_symbol()

    sub_bars = SubBars(symbol=symbol, tf=TimeFrame.H1)
    unsub_bars = UnsubBars(symbol=symbol, tf=TimeFrame.H1)
    assert sub_bars.key() == (symbol, TimeFrame.H1)
    assert unsub_bars.key() == (symbol, TimeFrame.H1)

    sub_ticks = SubTicks(symbol=symbol)
    unsub_ticks = UnsubTicks(symbol=symbol)
    assert sub_ticks.symbol == symbol
    assert unsub_ticks.symbol == symbol

    sub_book = SubBook(symbol=symbol, depth=25)
    unsub_book = UnsubBook(symbol=symbol)
    assert sub_book.symbol == symbol
    assert sub_book.depth == 25
    assert unsub_book.symbol == symbol

    with pytest.raises(ValueError, match="Book depth must be positive"):
        SubBook(symbol=symbol, depth=0)

    with pytest.raises(ValueError, match="Book depth must be positive"):
        SubBook(symbol=symbol, depth=-5)

    with pytest.raises(AttributeError):
        sub_book.depth = 50  # type: ignore[misc]
