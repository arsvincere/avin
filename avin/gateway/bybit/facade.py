# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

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
from avin.domain.event.protocol import EventSink
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.money import Money
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.gate.exec import BybitExec
from avin.gateway.bybit.gate.history import BybitHistory
from avin.gateway.bybit.gate.stream import BybitStream
from avin.gateway.bybit.transport.http import BybitHttp
from avin.gateway.bybit.transport.ws import BybitWs


class BybitGateway:
    def __init__(
        self,
        api_key: str | None,
        api_secret: str | None,
        sink: EventSink | None,
    ) -> None:
        self._http = BybitHttp(api_key, api_secret)
        self._ws = BybitWs(
            api_key=api_key,
            api_secret=api_secret,
            on_public=self._on_public_msg,
            on_private=self._on_private_msg,
        )

        self._history = BybitHistory(self._http)
        self._stream: BybitStream | None = (
            BybitStream(self._ws, sink) if sink is not None else None
        )
        self._exec: BybitExec | None = (
            BybitExec(self._http, self._ws, sink)
            if sink is not None and api_key and api_secret
            else None
        )

    @property
    def venue(self) -> Venue:
        return Venue.BYBIT

    @property
    def provider(self) -> Provider:
        return Provider.BYBIT

    async def connect(self) -> None:
        await self._http.open()
        if self._exec is not None:
            await self._exec.start_stream()

    async def disconnect(self) -> None:
        if self._exec is not None:
            self._exec.reset_stream()

        await self._ws.close()
        await self._http.close()

    # ── HistoryGate ─────────────────────────────────────────────────────────

    async def available_data(self) -> set[MarketData]:
        return await self._history.available_data()

    async def available_range(
        self, iid: InstrumentId, md: MarketData
    ) -> TimeRange | None:
        return await self._history.available_range(iid, md)

    async def fetch_info(self, iid: InstrumentId) -> InstrumentInfo | None:
        return await self._history.fetch_info(iid)

    async def fetch_instruments(self) -> list[InstrumentInfo]:
        return await self._history.fetch_instruments()

    async def fetch_bars(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]:
        return await self._history.fetch_bars(iid, tf, time_range)

    async def fetch_ticks(
        self, iid: InstrumentId, time_range: TimeRange
    ) -> list[Tick]:
        return await self._history.fetch_ticks(iid, time_range)

    # ── StreamGate ──────────────────────────────────────────────────────────

    async def sub_bars(self, subscriptions: Sequence[SubBars]) -> None:
        await self._require_stream().sub_bars(subscriptions)

    async def unsub_bars(self, subscriptions: Sequence[UnsubBars]) -> None:
        await self._require_stream().unsub_bars(subscriptions)

    async def sub_ticks(self, subscriptions: Sequence[SubTicks]) -> None:
        await self._require_stream().sub_ticks(subscriptions)

    async def unsub_ticks(self, subscriptions: Sequence[UnsubTicks]) -> None:
        await self._require_stream().unsub_ticks(subscriptions)

    # ── ExecGate ────────────────────────────────────────────────────────────

    async def post_order(self, cmd: PostOrder) -> None:
        await self._require_exec().post_order(cmd)

    async def amend_order(self, cmd: AmendOrder) -> None:
        await self._require_exec().amend_order(cmd)

    async def cancel_order(self, cmd: CancelOrder) -> None:
        await self._require_exec().cancel_order(cmd)

    async def fetch_balances(self) -> list[Money]:
        return await self._require_exec().fetch_balances()

    async def fetch_open_orders(self) -> list[AnyOrder]:
        return await self._require_exec().fetch_open_orders()

    async def fetch_positions(self) -> list[Position]:
        return await self._require_exec().fetch_positions()

    # ── Internal ────────────────────────────────────────────────────────────

    def _require_stream(self) -> BybitStream:
        if self._stream is None:
            raise RuntimeError("StreamGate requires EventSink")

        return self._stream

    def _require_exec(self) -> BybitExec:
        if self._exec is None:
            raise RuntimeError(
                "ExecGate requires EventSink and Bybit API credentials"
            )

        return self._exec

    def _on_public_msg(self, category: str, msg: dict[str, Any]) -> None:
        if self._stream is not None:
            self._stream.on_message(category, msg)

    def _on_private_msg(self, tag: str, msg: dict[str, Any]) -> None:
        if self._exec is not None:
            self._exec.on_message(tag, msg)
