# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence
from typing import Any, cast

import pytest
from avin.core.id import Id
from avin.domain.command.order import AmendOrder, CancelOrder, PostOrder
from avin.domain.event.order import FillEvent, OrderFilled
from avin.domain.event.position import PositionClosed
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from avin.domain.market.price import Price
from avin.domain.order.venue import Venue
from avin.gateway.bybit.bak.bak.gate.exec import BybitExec
from avin.gateway.bybit.bak.bak.transport.http import BybitHttp
from avin.gateway.bybit.bak.bak.transport.ws import BybitWs
from avin.gateway.bybit.bak.error import BybitHttpError
from tests._factories.instrument import make_symbol
from tests._factories.order import make_limit_order, make_market_order
from tests._fixtures.gateway import FakeEventSink


class _StubWs:
    def __init__(self) -> None:
        self.private_subs: list[list[str]] = []

    async def subscribe_private(self, topics: Sequence[str]) -> None:
        self.private_subs.append(list(topics))


class _StubHttp:
    def __init__(self) -> None:
        self.posted: list[dict[str, Any]] = []
        self.amended: list[dict[str, Any]] = []
        self.canceled: list[dict[str, Any]] = []
        self.fail_with: BybitHttpError | None = None

        self.wallet_response: list[dict[str, Any]] = []
        self.orders_by_cat: dict[str, list[dict[str, Any]]] = {}
        self.positions_response: list[dict[str, Any]] = []

    async def post_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.fail_with is not None:
            raise self.fail_with
        self.posted.append(payload)
        return {}

    async def amend_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.fail_with is not None:
            raise self.fail_with
        self.amended.append(payload)
        return {}

    async def cancel_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.fail_with is not None:
            raise self.fail_with
        self.canceled.append(payload)
        return {}

    async def fetch_wallet_balance(
        self, account_type: str
    ) -> list[dict[str, Any]]:
        assert account_type == "UNIFIED"
        return self.wallet_response

    async def fetch_open_orders(
        self,
        category: str,
        symbol: str | None = None,
        settle_coin: str | None = None,
    ) -> list[dict[str, Any]]:
        return self.orders_by_cat.get(category, [])

    async def fetch_positions(
        self,
        category: str,
        symbol: str | None = None,
        settle_coin: str | None = None,
    ) -> list[dict[str, Any]]:
        return self.positions_response


def _make_exec() -> tuple[BybitExec, _StubHttp, _StubWs, FakeEventSink]:
    http = _StubHttp()
    ws = _StubWs()
    sink = FakeEventSink()
    gate = BybitExec(
        cast(BybitHttp, http),
        cast(BybitWs, ws),
        sink,
    )
    return gate, http, ws, sink


async def test_stream_lifecycle_and_order_commands() -> None:
    gate, http, ws, _ = _make_exec()
    assert gate.venue is Venue.BYBIT

    await gate.start_stream()
    await gate.start_stream()
    assert ws.private_subs == [["order", "execution", "position"]]

    lim = make_limit_order(qty=1.0, price=50000.0)
    await gate.post_order(PostOrder(lim))
    assert len(http.posted) == 1
    assert http.posted[0]["orderLinkId"] == str(lim.id)

    await gate.amend_order(
        AmendOrder(
            order=lim,
            qty=None,
            price=Price(51000.0),
            stop_price=None,
            exec_price=None,
        )
    )
    assert len(http.amended) == 1
    assert http.amended[0]["price"] == "51000.0"

    await gate.cancel_order(CancelOrder(lim))
    assert len(http.canceled) == 1

    # После reset_stream повторный вызов снова подписывается
    gate.reset_stream()
    await gate.post_order(PostOrder(make_market_order()))
    assert len(ws.private_subs) == 2


async def test_order_commands_propagate_http_errors() -> None:
    gate, http, _, _ = _make_exec()
    http.fail_with = BybitHttpError(10001, "Bad param", "/v5/order/create")
    lim = make_limit_order()

    with pytest.raises(BybitHttpError):
        await gate.post_order(PostOrder(lim))

    with pytest.raises(BybitHttpError):
        await gate.amend_order(
            AmendOrder(
                order=lim,
                qty=None,
                price=Price(101.0),
                stop_price=None,
                exec_price=None,
            )
        )

    with pytest.raises(BybitHttpError):
        await gate.cancel_order(CancelOrder(lim))


async def test_fetch_balances_open_orders_and_positions() -> None:
    gate, http, _, _ = _make_exec()
    http.wallet_response = [
        {
            "accountType": "UNIFIED",
            "coin": [
                {
                    "coin": "USDT",
                    "walletBalance": "500.0",
                    "equity": "500.0",
                    "locked": "0",
                    "unrealisedPnl": "0",
                }
            ],
        }
    ]
    http.orders_by_cat = {
        "linear": [
            {
                "orderId": "o-1",
                "orderLinkId": str(Id.new()),
                "symbol": "BTCUSDT",
                "side": "Buy",
                "orderType": "Market",
                "stopOrderType": "",
                "price": "0",
                "qty": "1.0",
                "triggerPrice": "0",
                "timeInForce": "GTC",
                "orderStatus": "New",
                "rejectReason": "",
                "reduceOnly": False,
            }
        ],
        "spot": [],
    }
    http.positions_response = [
        {
            "symbol": "BTCUSDT",
            "side": "Buy",
            "size": "1.0",
            "avgPrice": "50000.0",
        }
    ]

    assert await gate.fetch_balances() == [
        Money(Amount(500.0), Currency.USDT)
    ]
    orders = await gate.fetch_open_orders()
    assert len(orders) == 1
    positions = await gate.fetch_positions()
    assert len(positions) == 1
    assert positions[0].symbol == make_symbol("BYBIT.PERPETUAL.BTCUSDT")


def test_on_message_routes_private_topics_to_sink() -> None:
    gate, _, _, sink = _make_exec()
    oid = Id.new()

    gate.on_message(
        "private",
        {
            "topic": "order",
            "data": [
                {
                    "orderId": "o-1",
                    "orderLinkId": str(oid),
                    "symbol": "BTCUSDT",
                    "side": "Buy",
                    "orderType": "Market",
                    "stopOrderType": "",
                    "price": "0",
                    "qty": "1.0",
                    "triggerPrice": "0",
                    "timeInForce": "GTC",
                    "orderStatus": "Filled",
                    "rejectReason": "",
                    "reduceOnly": False,
                }
            ],
        },
    )
    gate.on_message(
        "private",
        {
            "topic": "execution",
            "data": [
                {
                    "category": "linear",
                    "symbol": "BTCUSDT",
                    "orderId": "o-1",
                    "orderLinkId": str(oid),
                    "execId": "e-1",
                    "execType": "Trade",
                    "side": "Buy",
                    "execPrice": "50000.0",
                    "execQty": "1.0",
                    "execFee": "0.5",
                    "execTime": "1700000000000",
                }
            ],
        },
    )
    gate.on_message(
        "private",
        {
            "topic": "position",
            "data": [
                {
                    "category": "linear",
                    "symbol": "BTCUSDT",
                    "side": "",
                    "size": "0",
                    "avgPrice": "0",
                }
            ],
        },
    )
    gate.on_message("private", {"topic": "wallet", "data": []})

    assert len(sink.events) == 3
    assert sink.events[0] == OrderFilled(order_id=oid)
    assert isinstance(sink.events[1], FillEvent)
    assert sink.events[2] == PositionClosed(
        symbol=make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    )
