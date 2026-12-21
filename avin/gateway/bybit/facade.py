# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.chart.bar import Bar
from avin.domain.command.stream import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.event.protocol import EventSink
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.money import Money
from avin.domain.market.venue import Venue
from avin.domain.order.fill import Fill
from avin.domain.order.order import AnyOrder
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.gate.exec import BybitExec
from avin.gateway.bybit.gate.history import BybitHistory
from avin.gateway.bybit.gate.stream import BybitStream
from avin.gateway.bybit.transport.http import BybitHttp
from avin.gateway.bybit.transport.ws import BybitWs
from avin.gateway.mode import GateMode
from avin.gateway.registry import GateRegistry


class BybitGateway:
    def __init__(
        self,
        # cache_path: Path,
        api_key: str | None,
        api_secret: str | None,
        sink: EventSink | None,
        # adapter: Adapter: | None,
    ) -> None:
        self._http = BybitHttp(api_key, api_secret)
        self._ws = BybitWs(
            api_key=api_key,
            api_secret=api_secret,
            on_public=self._on_public_msg,
            on_private=self._on_private_msg,
        )
        self._registry = GateRegistry(Venue.BYBIT)

        self._history = BybitHistory(self._http)
        self._stream: BybitStream | None = None
        self._exec: BybitExec | None = None
        self._mode = GateMode.HISTORY
        self._connected = False

        if sink is not None:
            self._stream = BybitStream(self._ws, sink)
            self._mode |= GateMode.STREAM

        if sink is not None and api_key and api_secret:
            self._exec = BybitExec(self._http, self._ws, self._registry, sink)
            self._mode |= GateMode.EXEC

    @property
    def mode(self) -> GateMode:
        return self._mode

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def venue(self) -> Venue:
        return Venue.BYBIT

    @property
    def provider(self) -> Provider:
        return Provider.BYBIT

    async def connect(self) -> None:
        if self._connected:
            return

        await self._http.open()
        if GateMode.EXEC in self._mode:
            assert self._exec is not None
            await self._exec.start_stream()

        self._connected = True

    async def disconnect(self) -> None:
        if not self._connected:
            return

        self._connected = False
        await self._ws.close()
        await self._http.close()
        self._registry.clear()

    # ── HistoryGate ─────────────────────────────────────────────────────────

    @property
    def available_data(self) -> set[MarketData]:
        return self._history.available_data

    async def available_range(
        self, iid: InstrumentId, md: MarketData
    ) -> TimeRange | None:
        self._require_connected()
        return await self._history.available_range(iid, md)

    async def fetch_info(self, iid: InstrumentId) -> InstrumentInfo | None:
        self._require_connected()
        return await self._history.fetch_info(iid)

    async def fetch_instruments(self) -> list[InstrumentInfo]:
        self._require_connected()
        return await self._history.fetch_instruments()

    async def fetch_bars(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]:
        self._require_connected()
        return await self._history.fetch_bars(iid, tf, time_range)

    async def fetch_ticks(
        self, iid: InstrumentId, time_range: TimeRange
    ) -> list[Tick]:
        self._require_connected()
        return await self._history.fetch_ticks(iid, time_range)

    # ── StreamGate ──────────────────────────────────────────────────────────

    async def sub_bars(self, subs: Sequence[SubBars]) -> None:
        await self._require_stream().sub_bars(subs)

    async def unsub_bars(self, subs: Sequence[UnsubBars]) -> None:
        await self._require_stream().unsub_bars(subs)

    async def sub_ticks(self, subs: Sequence[SubTicks]) -> None:
        await self._require_stream().sub_ticks(subs)

    async def unsub_ticks(self, subs: Sequence[UnsubTicks]) -> None:
        await self._require_stream().unsub_ticks(subs)

    # ── ExecGate ────────────────────────────────────────────────────────────

    async def fetch_accounts(self) -> list[Account]:
        return await self._require_exec().fetch_accounts()

    async def fetch_balances(self, account_id: Id) -> list[Money]:
        return await self._require_exec().fetch_balances(account_id)

    async def fetch_orders(self, account_id: Id) -> list[AnyOrder]:
        return await self._require_exec().fetch_orders(account_id)

    async def fetch_positions(self, account_id: Id) -> list[Position]:
        return await self._require_exec().fetch_positions(account_id)

    async def post_order(self, order: AnyOrder) -> None:
        await self._require_exec().post_order(order)

    async def amend_order(self, order: AnyOrder) -> None:
        await self._require_exec().amend_order(order)

    async def cancel_order(self, order: AnyOrder) -> None:
        await self._require_exec().cancel_order(order)

    async def fetch_orders_for(
        self,
        account_id: Id,
        time_range: TimeRange,
    ) -> list[AnyOrder]:
        return await self._require_exec().fetch_orders_for(
            account_id,
            time_range,
        )

    async def fetch_fills_for(
        self,
        account_id: Id,
        time_range: TimeRange,
        filter_order_id: Id | None = None,
    ) -> list[Fill]:
        return await self._require_exec().fetch_fills_for(
            account_id,
            time_range,
            filter_order_id,
        )

    # ── Internal ────────────────────────────────────────────────────────────

    def _require_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("BybitGateway is not connected")

    def _require_stream(self) -> BybitStream:
        if GateMode.STREAM not in self._mode:
            raise RuntimeError("StreamGate is not enabled")

        self._require_connected()
        assert self._stream is not None
        return self._stream

    def _require_exec(self) -> BybitExec:
        if GateMode.EXEC not in self._mode:
            raise RuntimeError("ExecGate is not enabled")

        self._require_connected()
        assert self._exec is not None
        return self._exec

    def _on_public_msg(
        self,
        category: str,
        topic: str,
        raw: str | bytes,
    ) -> None:
        if GateMode.STREAM not in self._mode:
            raise RuntimeError(
                "Received Bybit public WS message without StreamGate"
            )

        assert self._stream is not None
        self._stream.on_message(category, topic, raw)

    def _on_private_msg(
        self,
        tag: str,
        topic: str,
        raw: str | bytes,
    ) -> None:
        if GateMode.EXEC not in self._mode:
            raise RuntimeError(
                "Received Bybit private WS message without ExecGate"
            )

        assert self._exec is not None
        self._exec.on_message(tag, topic, raw)
