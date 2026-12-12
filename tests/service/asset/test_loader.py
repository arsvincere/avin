# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.day import Day
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.asset.loader import DataLoader
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from tests._factories.instrument import make_perp_info
from tests._factories.market import make_bars, make_tick
from tests._factories.time import make_range


def test_data_loader_bars_and_ticks(data_storage: DataStorage) -> None:
    info = make_perp_info("BTCUSDT")
    loader = DataLoader(info, data_storage)
    tr = make_range("2026-01-01 00:00:00", "2026-01-01 02:00:00")

    # Когда данных нет — все 6 методов кидают LookupError
    with pytest.raises(LookupError, match="No bars found"):
        loader.load_chart(TimeFrame.H1, 5)
    with pytest.raises(LookupError, match="No bars found"):
        loader.load_chart_days(TimeFrame.H1, 1)
    with pytest.raises(LookupError, match="No bars found"):
        loader.load_chart_range(TimeFrame.H1, tr)

    with pytest.raises(LookupError, match="No ticks found"):
        loader.load_ticks(5)
    with pytest.raises(LookupError, match="No ticks found"):
        loader.load_ticks_days(1)
    with pytest.raises(LookupError, match="No ticks found"):
        loader.load_ticks_range(tr)

    # Сохраняем бары и тики в storage
    bars = make_bars(3, start="2026-01-01 00:00:00", tf=TimeFrame.H1)
    bar_key = DataKey(Provider.BYBIT, info.iid, MarketData.BAR_1H, Year(2026))
    data_storage.save_file(bar_key, DfMapper.from_bars(bars))

    day = Day.from_key("2026-01-01")
    ticks = [
        make_tick("2026-01-01 00:10:00", price=100.0, qty=1.0),
        make_tick("2026-01-01 01:10:00", price=101.0, qty=2.0),
        make_tick("2026-01-01 03:00:00", price=102.0, qty=3.0),
    ]
    tick_key = DataKey(
        Provider.BYBIT, info.iid, MarketData.TICK, Year(2026), day
    )
    data_storage.save_file(tick_key, DfMapper.from_ticks(ticks))

    # Загрузка графиков
    chart_last = loader.load_chart(TimeFrame.H1, 2)
    assert chart_last.bars == bars[1:]

    chart_days = loader.load_chart_days(TimeFrame.H1, 1)
    assert chart_days.bars == bars

    chart_range = loader.load_chart_range(TimeFrame.H1, tr)
    assert chart_range.bars == bars[:2]

    # Загрузка тиков
    assert loader.load_ticks(2) == ticks[1:]
    assert loader.load_ticks_days(1) == ticks
    assert loader.load_ticks_range(tr) == ticks[:2]
