# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence

import pytest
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
from avin.domain.event.any import AnyEvent
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.money import Money
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame

from tests._factories.time import make_range


class FakeEventSink:
    def __init__(self) -> None:
        self.events: list[AnyEvent] = []

    def send_event(self, event: AnyEvent) -> None:
        self.events.append(event)

    def clear(self) -> None:
        self.events.clear()


class FakeGateway:
    def __init__(
        self,
        *,
        provider: Provider = Provider.BYBIT,
        venue: Venue = Venue.BYBIT,
        sink: FakeEventSink | None = None,
    ) -> None:
        self._provider = provider
        self._venue = venue
        self.sink = sink if sink is not None else FakeEventSink()

        self.connected = False
        self.disconnected = False

        self.data_set: set[MarketData] = {
            MarketData.BAR_1M,
            MarketData.BAR_5M,
            MarketData.BAR_15M,
            MarketData.BAR_1H,
            MarketData.BAR_4H,
            MarketData.BAR_DAY,
            MarketData.TICK,
        }
        self.ranges: dict[tuple[InstrumentId, MarketData], TimeRange] = {}
        self.default_range: TimeRange | None = make_range(
            "2026-01-01 00:00:00", "2026-01-10 00:00:00"
        )
        self.infos: dict[InstrumentId, InstrumentInfo] = {}
        self.instruments: list[InstrumentInfo] = []
        self.bars: list[Bar] = []
        self.ticks: list[Tick] = []

        self.sub_bars_calls: list[list[SubBars]] = []
        self.unsub_bars_calls: list[list[UnsubBars]] = []
        self.sub_ticks_calls: list[list[SubTicks]] = []
        self.unsub_ticks_calls: list[list[UnsubTicks]] = []

        self.posted_orders: list[PostOrder] = []
        self.amended_orders: list[AmendOrder] = []
        self.canceled_orders: list[CancelOrder] = []
        self.balances: list[Money] = []
        self.open_orders: list[AnyOrder] = []
        self.positions: list[Position] = []

    @property
    def provider(self) -> Provider:
        return self._provider

    @property
    def venue(self) -> Venue:
        return self._venue

    async def connect(self) -> None:
        self.connected = True

    async def disconnect(self) -> None:
        self.disconnected = True

    # ── HistoryGate ─────────────────────────────────────────────────────────

    async def available_data(self) -> set[MarketData]:
        return set(self.data_set)

    async def available_range(
        self, iid: InstrumentId, md: MarketData
    ) -> TimeRange | None:
        return self.ranges.get((iid, md), self.default_range)

    async def fetch_info(self, iid: InstrumentId) -> InstrumentInfo | None:
        return self.infos.get(iid)

    async def fetch_instruments(self) -> list[InstrumentInfo]:
        return list(self.instruments)

    async def fetch_bars(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]:
        return [b for b in self.bars if b.t in time_range]

    async def fetch_ticks(
        self, iid: InstrumentId, time_range: TimeRange
    ) -> list[Tick]:
        return [t for t in self.ticks if t.time in time_range]

    # ── StreamGate ──────────────────────────────────────────────────────────

    async def sub_bars(self, subscriptions: Sequence[SubBars]) -> None:
        self.sub_bars_calls.append(list(subscriptions))

    async def unsub_bars(self, subscriptions: Sequence[UnsubBars]) -> None:
        self.unsub_bars_calls.append(list(subscriptions))

    async def sub_ticks(self, subscriptions: Sequence[SubTicks]) -> None:
        self.sub_ticks_calls.append(list(subscriptions))

    async def unsub_ticks(self, subscriptions: Sequence[UnsubTicks]) -> None:
        self.unsub_ticks_calls.append(list(subscriptions))

    # ── ExecGate ────────────────────────────────────────────────────────────

    async def post_order(self, cmd: PostOrder) -> None:
        self.posted_orders.append(cmd)

    async def amend_order(self, cmd: AmendOrder) -> None:
        self.amended_orders.append(cmd)

    async def cancel_order(self, cmd: CancelOrder) -> None:
        self.canceled_orders.append(cmd)

    async def fetch_balances(self) -> list[Money]:
        return list(self.balances)

    async def fetch_open_orders(self) -> list[AnyOrder]:
        return list(self.open_orders)

    async def fetch_positions(self) -> list[Position]:
        return list(self.positions)


@pytest.fixture
def event_sink() -> FakeEventSink:
    return FakeEventSink()


@pytest.fixture
def fake_gateway(event_sink: FakeEventSink) -> FakeGateway:
    return FakeGateway(sink=event_sink)
