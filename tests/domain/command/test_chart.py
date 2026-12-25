# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.command.chart import BackFillBars, SelectTimeFrame
from avin.domain.time.timeframe import TimeFrame
from tests._factories.instrument import make_symbol


def test_chart_commands_creation_and_validation() -> None:
    symbol = make_symbol()
    sel = SelectTimeFrame(tf=TimeFrame.H1)
    assert sel.tf is TimeFrame.H1

    bf = BackFillBars(symbol=symbol, tf=TimeFrame.M5, bars_count=500)
    assert bf.symbol == symbol
    assert bf.tf is TimeFrame.M5
    assert bf.bars_count == 500

    with pytest.raises(ValueError, match="Bars count must be positive"):
        BackFillBars(symbol=symbol, tf=TimeFrame.M5, bars_count=0)

    with pytest.raises(ValueError, match="Bars count must be positive"):
        BackFillBars(symbol=symbol, tf=TimeFrame.M5, bars_count=-10)

    with pytest.raises(AttributeError):
        bf.bars_count = 100  # type: ignore[misc]
