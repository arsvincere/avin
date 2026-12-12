# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from avin.domain.account.position import Position
from avin.domain.chart.bar import Bar
from avin.domain.command.market import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.command.order import AmendOrder, CancelOrder, PostOrder
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.money import Money
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame


class BaseGate(Protocol):
    async def connect(self) -> None: ...

    async def disconnect(self) -> None: ...


class HistoryGate(BaseGate, Protocol):
    @property
    def provider(self) -> Provider: ...

    async def available_data(self) -> set[MarketData]: ...

    async def available_range(
        self, iid: InstrumentId, md: MarketData
    ) -> TimeRange | None: ...

    async def fetch_info(
        self, iid: InstrumentId
    ) -> InstrumentInfo | None: ...

    async def fetch_instruments(self) -> list[InstrumentInfo]: ...

    async def fetch_bars(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]: ...

    async def fetch_ticks(
        self, iid: InstrumentId, time_range: TimeRange
    ) -> list[Tick]: ...


class StreamGate(BaseGate, Protocol):
    @property
    def venue(self) -> Venue: ...

    @property
    def provider(self) -> Provider: ...

    async def sub_bars(
        self,
        subscriptions: Sequence[SubBars],
    ) -> None: ...

    async def unsub_bars(
        self,
        subscriptions: Sequence[UnsubBars],
    ) -> None: ...

    async def sub_ticks(
        self,
        subscriptions: Sequence[SubTicks],
    ) -> None: ...

    async def unsub_ticks(
        self,
        subscriptions: Sequence[UnsubTicks],
    ) -> None: ...


class ExecGate(BaseGate, Protocol):
    @property
    def venue(self) -> Venue: ...

    async def post_order(self, cmd: PostOrder) -> None: ...

    async def amend_order(self, cmd: AmendOrder) -> None: ...

    async def cancel_order(self, cmd: CancelOrder) -> None: ...

    async def fetch_balances(self) -> list[Money]: ...

    async def fetch_open_orders(self) -> list[AnyOrder]: ...

    async def fetch_positions(self) -> list[Position]: ...


class Gateway(HistoryGate, StreamGate, ExecGate, Protocol): ...
