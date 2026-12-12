# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable, Sequence

from avin.domain.chart.bar import Bar
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.provider import Provider
from avin.domain.data.tick_pack import TickPack
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.day import Day
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year

from tests._factories.instrument import make_perp_info
from tests._factories.market import make_bars, make_tick
from tests._factories.time import make_day, make_year


def make_bar_pack(
    bars: Sequence[Bar] | None = None,
    *,
    tf: TimeFrame = TimeFrame.H1,
    year: int | Year = 2026,
) -> BarPack:
    y = make_year(year)
    items = (
        list(bars)
        if bars is not None
        else make_bars(count=3, start=f"{y.value}-01-01 00:00:00", tf=tf)
    )
    return BarPack(tf=tf, year=y, bars=items)


def make_tick_pack(
    ticks: Sequence[Tick] | None = None,
    *,
    day: str | Day = "2026-01-01",
) -> TickPack:
    d = make_day(day)
    items = (
        list(ticks)
        if ticks is not None
        else [
            make_tick(f"{d.key()} 10:00:00", price=100.0, qty=1.0),
            make_tick(f"{d.key()} 10:00:01", price=101.0, qty=2.0),
        ]
    )
    return TickPack(day=d, ticks=items)


def make_instrument_pack(
    instruments: Iterable[InstrumentInfo] | None = None,
    *,
    provider: Provider = Provider.BYBIT,
    exchange: Exchange = Exchange.BYBIT,
    category: Category = Category.PERPETUAL,
) -> InstrumentPack:
    items = (
        list(instruments)
        if instruments is not None
        else [make_perp_info("BTCUSDT"), make_perp_info("ETHUSDT")]
    )
    return InstrumentPack(
        provider=provider,
        exchange=exchange,
        category=category,
        instruments=items,
    )
