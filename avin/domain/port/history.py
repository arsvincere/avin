# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Protocol

from avin.domain.chart.bar import Bar
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.symbol import Symbol
from avin.domain.port.base import BasePort


class HistoryPort(BasePort, Protocol):
    @property
    def provider(self) -> Provider: ...

    @property
    def available_data(self) -> frozenset[MarketData]: ...

    async def available_range(
        self,
        symbol: Symbol,
        md: MarketData,
    ) -> TimeRange | None: ...

    async def fetch_instruments(self) -> list[InstrumentInfo]: ...

    async def fetch_info(
        self,
        symbol: Symbol,
    ) -> InstrumentInfo | None: ...

    async def fetch_bars(
        self,
        symbol: Symbol,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]: ...

    async def fetch_ticks(
        self,
        symbol: Symbol,
        time_range: TimeRange,
    ) -> list[Tick]: ...
