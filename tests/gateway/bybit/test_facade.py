# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from unittest.mock import AsyncMock, MagicMock

import pytest
from avin.domain.command.order import AmendOrder, CancelOrder, PostOrder
from avin.domain.command.stream import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.market.price import Price
from avin.domain.order.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.bak.facade import BybitGateway
from tests._factories.instrument import make_symbol
from tests._factories.order import make_limit_order, make_market_order
from tests._factories.time import make_range
from tests._fixtures.gateway import FakeEventSink


def test_gateway_modes_and_missing_capabilities() -> None:
    # 1. Только HistoryGate (sink=None)
    hist_only = BybitGateway(api_key=None, api_secret=None, sink=None)
    assert hist_only.venue is Venue.BYBIT
    assert hist_only.provider is Provider.BYBIT

    with pytest.raises(RuntimeError, match="StreamGate requires EventSink"):
        hist_only._require_stream()

    with pytest.raises(
        RuntimeError,
        match="ExecGate requires EventSink and Bybit API credentials",
    ):
        hist_only._require_exec()

    # 2. History + Stream (sink задан, ключей нет)
    sink = FakeEventSink()
    stream_only = BybitGateway(api_key=None, api_secret=None, sink=sink)
    assert stream_only._stream is not None
    assert stream_only._exec is None

    # 3. Полный шлюз (sink + credentials)
    full = BybitGateway(api_key="key", api_secret="secret", sink=sink)
    assert full._stream is not None
    assert full._exec is not None


async def test_gateway_lifecycle_and_delegation() -> None:
    sink = FakeEventSink()
    gw = BybitGateway(api_key="key", api_secret="secret", sink=sink)

    gw._http.open = AsyncMock()  # type: ignore[method-assign]
    gw._http.close = AsyncMock()  # type: ignore[method-assign]
    gw._ws.close = AsyncMock()  # type: ignore[method-assign]

    assert gw._exec is not None
    assert gw._stream is not None

    gw._exec.start_stream = AsyncMock()  # type: ignore[method-assign]
    gw._exec.reset_stream = MagicMock()  # type: ignore[method-assign]
    gw._exec.post_order = AsyncMock()  # type: ignore[method-assign]
    gw._exec.amend_order = AsyncMock()  # type: ignore[method-assign]
    gw._exec.cancel_order = AsyncMock()  # type: ignore[method-assign]
    gw._exec.fetch_balances = AsyncMock(return_value=[])  # type: ignore[method-assign]
    gw._exec.fetch_open_orders = AsyncMock(return_value=[])  # type: ignore[method-assign]
    gw._exec.fetch_positions = AsyncMock(return_value=[])  # type: ignore[method-assign]

    gw._stream.sub_bars = AsyncMock()  # type: ignore[method-assign]
    gw._stream.unsub_bars = AsyncMock()  # type: ignore[method-assign]
    gw._stream.sub_ticks = AsyncMock()  # type: ignore[method-assign]
    gw._stream.unsub_ticks = AsyncMock()  # type: ignore[method-assign]
    gw._stream.on_message = MagicMock()  # type: ignore[method-assign]
    gw._exec.on_message = MagicMock()  # type: ignore[method-assign]

    gw._history.available_data = AsyncMock(return_value={MarketData.BAR_1H})  # type: ignore[method-assign]
    gw._history.available_range = AsyncMock(return_value=None)  # type: ignore[method-assign]
    gw._history.fetch_info = AsyncMock(return_value=None)  # type: ignore[method-assign]
    gw._history.fetch_instruments = AsyncMock(return_value=[])  # type: ignore[method-assign]
    gw._history.fetch_bars = AsyncMock(return_value=[])  # type: ignore[method-assign]
    gw._history.fetch_ticks = AsyncMock(return_value=[])  # type: ignore[method-assign]

    await gw.connect()
    gw._http.open.assert_awaited_once()
    gw._exec.start_stream.assert_awaited_once()

    symbol = make_symbol()
    tr = make_range()
    assert await gw.available_data() == {MarketData.BAR_1H}
    assert await gw.available_range(symbol, MarketData.BAR_1H) is None
    assert await gw.fetch_info(symbol) is None
    assert await gw.fetch_instruments() == []
    assert await gw.fetch_bars(symbol, TimeFrame.H1, tr) == []
    assert await gw.fetch_ticks(symbol, tr) == []

    await gw.sub_bars([SubBars(symbol, TimeFrame.H1)])
    await gw.unsub_bars([UnsubBars(symbol, TimeFrame.H1)])
    await gw.sub_ticks([SubTicks(symbol)])
    await gw.unsub_ticks([UnsubTicks(symbol)])

    lim = make_limit_order()
    await gw.post_order(PostOrder(make_market_order()))
    await gw.amend_order(
        AmendOrder(
            order=lim,
            qty=None,
            price=Price(101.0),
            stop_price=None,
            exec_price=None,
        )
    )
    await gw.cancel_order(CancelOrder(lim))
    assert await gw.fetch_balances() == []
    assert await gw.fetch_open_orders() == []
    assert await gw.fetch_positions() == []

    gw._on_public_msg("linear", {"topic": "kline.60.BTCUSDT"})
    gw._stream.on_message.assert_called_once()

    gw._on_private_msg("private", {"topic": "order"})
    gw._exec.on_message.assert_called_once()

    await gw.disconnect()
    gw._exec.reset_stream.assert_called_once()
    gw._ws.close.assert_awaited_once()
    gw._http.close.assert_awaited_once()
