# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
from collections.abc import Sequence

import msgspec

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.account.venue import Venue
from avin.domain.chart.bar import Bar
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.command.port import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.event.port import PortConnected
from avin.domain.event.protocol import EventSink
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.symbol import Symbol
from avin.domain.market.money import Money
from avin.domain.order.fill import Fill
from avin.domain.order.order import AnyOrder
from avin.domain.port.cache import InstrumentsCache
from avin.transport.bybit.inbound.balance import BybitWsBalanceMsg
from avin.transport.bybit.inbound.bar import BybitWsBarMsg
from avin.transport.bybit.inbound.fill import BybitWsFillMsg
from avin.transport.bybit.inbound.order import (
    BybitWsOrderMsg,
)
from avin.transport.bybit.inbound.position import BybitWsPositionMsg
from avin.transport.bybit.inbound.tick import BybitWsTickMsg
from avin.transport.bybit.port.account import BybitAccount
from avin.transport.bybit.port.data import BybitData
from avin.transport.bybit.port.instrument import BybitInstrument
from avin.transport.bybit.port.order import BybitOrder
from avin.transport.bybit.port.stream import BybitStream
from avin.transport.bybit.wire.http import BybitHttp
from avin.transport.bybit.wire.ws import BybitWs
from avin.transport.mode import PortMode
from avin.transport.registry import PortRegistry

log = logging.getLogger(__name__)


class BybitPort:
    def __init__(
        self,
        api_key: str | None,
        api_secret: str | None,
        sink: EventSink | None,
        cache: InstrumentsCache | None,
    ) -> None:
        self._sink = sink
        self._cache = cache
        self._http = BybitHttp(api_key, api_secret)
        self._ws = BybitWs(
            api_key=api_key,
            api_secret=api_secret,
            on_public=self._on_public_msg,
            on_private=self._on_private_msg,
        )
        self._registry = PortRegistry(Venue.BYBIT)
        self._connected = False

        # init history
        self._instrument = BybitInstrument(self._http, cache)
        self._data = BybitData(self._http, cache)
        self._mode = PortMode.HISTORY

        # init stream
        if sink is not None:
            self._stream = BybitStream(self._ws)
            self._mode |= PortMode.STREAM
        else:
            self._stream = None

        # init exec
        if sink is not None and api_key and api_secret:
            self._account = BybitAccount(self._http, self._registry)
            self._order = BybitOrder(self._http, self._registry, sink)
            self._mode |= PortMode.EXEC
        else:
            self._account = None
            self._order = None

    @property
    def mode(self) -> PortMode:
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

        try:
            await self._http.open()
            await self._ws.open()
            if self._cache is not None:
                await self._instrument.update_cache()
        except Exception:
            await self._ws.close()
            await self._http.close()
            raise

        self._connected = True
        if self._sink is not None:
            self._sink.send_event(PortConnected(Venue.BYBIT))
            log.info(f"{self.venue} connected")

    async def disconnect(self) -> None:
        if not self._connected:
            return

        self._connected = False
        await self._ws.close()
        await self._http.close()
        self._registry.clear()

        if self._sink is not None:
            self._sink.send_event(PortConnected(Venue.BYBIT))
            log.info(f"{self.venue} disconnected")

    # ── HistoryGate ─────────────────────────────────────────────────────────

    @property
    def available_data(self) -> frozenset[MarketData]:
        return self._data.available_data

    async def available_range(
        self, symbol: Symbol, md: MarketData
    ) -> TimeRange | None:
        self._require_connected()
        return await self._data.available_range(symbol, md)

    async def fetch_info(self, symbol: Symbol) -> InstrumentInfo | None:
        self._require_connected()
        return await self._instrument.fetch_info(symbol)

    async def fetch_instruments(self) -> list[InstrumentInfo]:
        self._require_connected()
        return await self._instrument.fetch_instruments()

    async def fetch_bars(
        self,
        symbol: Symbol,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]:
        self._require_connected()
        return await self._data.fetch_bars(symbol, tf, time_range)

    async def fetch_ticks(
        self, symbol: Symbol, time_range: TimeRange
    ) -> list[Tick]:
        self._require_connected()
        return await self._data.fetch_ticks(symbol, time_range)

    # ── StreamGate ──────────────────────────────────────────────────────────

    async def sub_execution(self) -> None:
        await self._require_stream().sub_execution()

    async def unsub_execution(self) -> None:
        await self._require_stream().unsub_execution()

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
        return await self._require_account().fetch_accounts()

    async def fetch_balances(self, account_id: Id) -> list[Money]:
        return await self._require_account().fetch_balances(account_id)

    async def fetch_orders(self, account_id: Id) -> list[AnyOrder]:
        return await self._require_account().fetch_orders(account_id)

    async def fetch_positions(self, account_id: Id) -> list[Position]:
        return await self._require_account().fetch_positions(account_id)

    async def fetch_orders_for(
        self,
        account_id: Id,
        time_range: TimeRange,
    ) -> list[AnyOrder]:
        return await self._require_account().fetch_orders_for(
            account_id,
            time_range,
        )

    async def fetch_fills_for(
        self,
        account_id: Id,
        time_range: TimeRange,
        filter_order_id: Id | None = None,
    ) -> list[Fill]:
        return await self._require_account().fetch_fills_for(
            account_id,
            time_range,
            filter_order_id,
        )

    async def post_order(self, order: AnyOrder) -> None:
        await self._require_order().post_order(order)

    async def amend_order(self, order: AnyOrder) -> None:
        await self._require_order().amend_order(order)

    async def cancel_order(self, order: AnyOrder) -> None:
        await self._require_order().cancel_order(order)

    # ── Internal ────────────────────────────────────────────────────────────

    def _on_public_msg(
        self,
        category: str,
        topic: str,
        raw: str | bytes,
    ) -> None:
        if PortMode.STREAM not in self._mode:
            raise RuntimeError(
                "Received Bybit public WS message without StreamGate"
            )

        assert self._sink is not None
        if topic.startswith("kline."):
            msg = _BAR_DECODER.decode(raw)
            for event in msg.to_bar_events(category):
                self._sink.send_event(event)
        elif topic.startswith("publicTrade."):
            msg = _TICK_DECODER.decode(raw)
            for event in msg.to_tick_events(category):
                self._sink.send_event(event)

    def _on_private_msg(
        self,
        tag: str,
        topic: str,
        raw: str | bytes,
    ) -> None:
        if PortMode.EXEC not in self._mode:
            raise RuntimeError(
                "Received Bybit private WS message without ExecGate"
            )

        account_ids = self._registry.account_ids
        if not account_ids:
            log.warning(
                f"BybitExec received WS '{topic}' before accounts registered"
            )
            return

        account_id = account_ids[0]
        match topic:
            case "execution":
                self._on_fill(account_id, raw)
            case "order":
                self._on_order(account_id, raw)
            case "position":
                self._on_position(account_id, raw)
            case "wallet":
                self._on_balance(account_id, raw)
            case _:
                log.debug(f"Unhandled Bybit private topic: {topic}")

    def _on_fill(self, account_id: Id, raw: str | bytes) -> None:
        msg = _FILL_DECODER.decode(raw)
        for event in msg.to_fill_events(account_id):
            self._require_sink().send_event(event)

    def _on_order(self, account_id: Id, raw: str | bytes) -> None:
        msg = _ORDER_DECODER.decode(raw)
        for order_dto in msg.to_dtos(account_id):
            self._require_sink().send_event(order_dto)

    def _on_position(self, account_id: Id, raw: str | bytes) -> None:
        msg = _POSITION_DECODER.decode(raw)
        for dto in msg.to_dtos(account_id):
            self._require_sink().send_event(dto)

    def _on_balance(self, account_id: Id, raw: str | bytes) -> None:
        msg = _BALANCE_DECODER.decode(raw)
        for event in msg.to_balance_events(account_id):
            self._require_sink().send_event(event)

    def _require_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("BybitPort is not connected")

    def _require_stream(self) -> BybitStream:
        self._require_connected()
        if PortMode.STREAM not in self._mode:
            raise RuntimeError("StreamPort is not enabled")

        assert self._stream is not None
        return self._stream

    def _require_account(self) -> BybitAccount:
        self._require_connected()
        if PortMode.EXEC not in self._mode:
            raise RuntimeError("ExecPort is not enabled")

        assert self._account is not None
        return self._account

    def _require_order(self) -> BybitOrder:
        self._require_connected()
        if PortMode.EXEC not in self._mode:
            raise RuntimeError("ExecPort is not enabled")

        assert self._order is not None
        return self._order

    def _require_sink(self) -> EventSink:
        self._require_connected()
        if self._sink is None:
            raise RuntimeError("EventPort is not configured")

        assert self._sink is not None
        return self._sink


_BAR_DECODER = msgspec.json.Decoder(BybitWsBarMsg)
_TICK_DECODER = msgspec.json.Decoder(BybitWsTickMsg)
_ORDER_DECODER = msgspec.json.Decoder(BybitWsOrderMsg)
_FILL_DECODER = msgspec.json.Decoder(BybitWsFillMsg)
_POSITION_DECODER = msgspec.json.Decoder(BybitWsPositionMsg)
_BALANCE_DECODER = msgspec.json.Decoder(BybitWsBalanceMsg)
