# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence
from typing import Protocol

from avin.domain.account.account import Account
from avin.domain.chart.bar import Bar
from avin.domain.command.stream import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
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

    async def sub_bars(self, subs: Sequence[SubBars]) -> None: ...

    async def unsub_bars(self, subs: Sequence[UnsubBars]) -> None: ...

    async def sub_ticks(self, subs: Sequence[SubTicks]) -> None: ...

    async def unsub_ticks(self, subs: Sequence[UnsubTicks]) -> None: ...


class ExecGate(BaseGate, Protocol):
    @property
    def venue(self) -> Venue: ...

    @property
    def accounts(self) -> tuple[Account, ...]: ...

    def account(self, name: str) -> Account | None: ...

    async def sync_all_accounts(self) -> tuple[Account, ...]: ...

    async def sync_account(self, account: Account) -> Account: ...

    async def post_order(self, order: AnyOrder) -> None: ...

    async def amend_order(self, order: AnyOrder) -> None: ...

    async def cancel_order(self, order: AnyOrder) -> None: ...


class Gateway(HistoryGate, StreamGate, ExecGate, Protocol): ...
