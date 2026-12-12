# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Any

import pytest
from avin.domain.command.order import AmendOrder, CancelOrder, PostOrder
from avin.domain.event.order import (
    OrderCanceled,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.id import Id
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce
from avin.gateway.bybit.mapper.order import (
    OrderMapper,
    _from_bybit_order_status,
    _from_bybit_tif,
    _to_bybit_tif,
)
from tests._factories.order import (
    make_limit_order,
    make_market_order,
    make_stop_limit_order,
    make_stop_order,
)


def test_to_bybit_post_payload_all_order_types() -> None:
    mkt = make_market_order(side=Side.BUY, qty=1.5, reduce_only=True)
    assert OrderMapper.to_bybit_post_payload(PostOrder(mkt)) == {
        "category": "linear",
        "symbol": "BTCUSDT",
        "side": "Buy",
        "qty": "1.5",
        "orderLinkId": str(mkt.id),
        "reduceOnly": True,
        "orderType": "Market",
    }

    lim = make_limit_order(
        "BYBIT.SPOT.ETHUSDT",
        side=Side.SELL,
        qty=2.0,
        price=3500.0,
        tif=TimeInForce.POST_ONLY,
    )
    assert OrderMapper.to_bybit_post_payload(PostOrder(lim)) == {
        "category": "spot",
        "symbol": "ETHUSDT",
        "side": "Sell",
        "qty": "2.0",
        "orderLinkId": str(lim.id),
        "orderType": "Limit",
        "price": "3500.0",
        "timeInForce": "PostOnly",
    }

    stp = make_stop_order(side=Side.BUY, qty=1.0, stop_price=105.0)
    assert OrderMapper.to_bybit_post_payload(PostOrder(stp)) == {
        "category": "linear",
        "symbol": "BTCUSDT",
        "side": "Buy",
        "qty": "1.0",
        "orderLinkId": str(stp.id),
        "orderType": "Market",
        "triggerPrice": "105.0",
        "triggerDirection": 1,
    }

    sl = make_stop_limit_order(
        side=Side.SELL,
        qty=0.5,
        stop_price=95.0,
        exec_price=94.5,
        tif=TimeInForce.IOC,
    )
    assert OrderMapper.to_bybit_post_payload(PostOrder(sl)) == {
        "category": "linear",
        "symbol": "BTCUSDT",
        "side": "Sell",
        "qty": "0.5",
        "orderLinkId": str(sl.id),
        "orderType": "Limit",
        "price": "94.5",
        "triggerPrice": "95.0",
        "triggerDirection": 2,
        "timeInForce": "IOC",
    }


def test_to_bybit_amend_and_cancel_payloads() -> None:
    lim = make_limit_order(qty=1.0, price=100.0)
    amend_lim = AmendOrder(
        order=lim,
        qty=Quantity(2.0),
        price=Price(101.0),
        stop_price=None,
        exec_price=None,
    )
    assert OrderMapper.to_bybit_amend_payload(amend_lim) == {
        "category": "linear",
        "symbol": "BTCUSDT",
        "orderLinkId": str(lim.id),
        "qty": "2.0",
        "price": "101.0",
    }

    sl = make_stop_limit_order(qty=1.0, stop_price=95.0, exec_price=94.5)
    amend_sl = AmendOrder(
        order=sl,
        qty=None,
        price=None,
        stop_price=Price(94.0),
        exec_price=Price(93.5),
    )
    assert OrderMapper.to_bybit_amend_payload(amend_sl) == {
        "category": "linear",
        "symbol": "BTCUSDT",
        "orderLinkId": str(sl.id),
        "triggerPrice": "94.0",
        "price": "93.5",
    }

    assert OrderMapper.to_bybit_cancel_payload(CancelOrder(lim)) == {
        "category": "linear",
        "symbol": "BTCUSDT",
        "orderLinkId": str(lim.id),
    }


def _raw_order_item(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "orderId": "ext-1",
        "orderLinkId": str(Id.new()),
        "symbol": "BTCUSDT",
        "side": "Buy",
        "orderType": "Limit",
        "stopOrderType": "",
        "price": "50000.0",
        "qty": "1.0",
        "triggerPrice": "0",
        "timeInForce": "GTC",
        "orderStatus": "New",
        "rejectReason": "EC_NoError",
        "reduceOnly": False,
    }
    base.update(overrides)
    return base


def test_from_bybit_open_orders_all_types_and_errors() -> None:
    oid = Id.new()
    raw = [
        _raw_order_item(orderLinkId=str(oid), orderType="Limit"),
        _raw_order_item(
            orderLinkId="",
            orderType="Market",
            orderStatus="PartiallyFilled",
        ),
        _raw_order_item(
            orderType="Market",
            triggerPrice="49000.0",
            orderStatus="Untriggered",
        ),
        _raw_order_item(
            orderType="Limit",
            triggerPrice="49000.0",
            price="48900.0",
            timeInForce="FOK",
            orderStatus="Filled",
        ),
    ]

    orders = OrderMapper.from_bybit_open_orders("linear", raw)
    assert isinstance(orders[0], LimitOrder)
    assert orders[0].id == oid
    assert orders[0].status is OrderStatus.POSTED

    assert isinstance(orders[1], MarketOrder)
    assert orders[1].status is OrderStatus.PARTIAL

    assert isinstance(orders[2], StopOrder)
    assert orders[2].stop_price == Price(49000.0)
    assert orders[2].status is OrderStatus.POSTED

    assert isinstance(orders[3], StopLimitOrder)
    assert orders[3].exec_price == Price(48900.0)
    assert orders[3].tif is TimeInForce.FOK
    assert orders[3].status is OrderStatus.FILLED

    with pytest.raises(ValueError, match="Unknown Bybit orderType"):
        OrderMapper.from_bybit_open_orders(
            "linear", [_raw_order_item(orderType="Weird")]
        )


def test_from_bybit_ws_orders_and_fills() -> None:
    oid = Id.new()
    ws_orders = {
        "topic": "order",
        "data": [
            _raw_order_item(orderLinkId="", orderStatus="New"),
            _raw_order_item(
                orderLinkId=str(oid), orderStatus="PartiallyFilled"
            ),
            _raw_order_item(
                orderLinkId=str(oid),
                orderStatus="New",
                orderType="Limit",
                price="50000.0",
                qty="1.5",
                triggerPrice="49500.0",
            ),
            _raw_order_item(orderLinkId=str(oid), orderStatus="Filled"),
            _raw_order_item(
                orderLinkId=str(oid),
                orderStatus="Cancelled",
                rejectReason="CancelByUser",
            ),
            _raw_order_item(
                orderLinkId=str(oid),
                orderStatus="Deactivated",
                rejectReason="",
            ),
            _raw_order_item(
                orderLinkId=str(oid),
                orderStatus="Rejected",
                rejectReason="Insufficient margin",
            ),
        ],
    }

    events = OrderMapper.from_bybit_ws_orders(ws_orders)
    assert len(events) == 5

    assert isinstance(events[0], OrderPosted)
    assert events[0].order_id == oid
    assert events[0].qty == Quantity(1.5)
    assert events[0].price == Price(50000.0)
    assert events[0].stop_price == Price(49500.0)

    assert events[1] == OrderFilled(order_id=oid)
    assert events[2] == OrderCanceled(order_id=oid, reason=None)
    assert events[3] == OrderCanceled(
        order_id=oid, reason="Deactivated by exchange"
    )
    assert events[4] == OrderRejected(
        order_id=oid, reason="Insufficient margin"
    )

    with pytest.raises(ValueError, match="Unexpected Bybit orderStatus"):
        OrderMapper.from_bybit_ws_orders(
            {
                "topic": "order",
                "data": [
                    _raw_order_item(
                        orderLinkId=str(oid), orderStatus="UnknownStatus"
                    )
                ],
            }
        )

    ws_fills = {
        "topic": "execution",
        "data": [
            {
                "category": "linear",
                "symbol": "BTCUSDT",
                "orderId": "ext-1",
                "orderLinkId": str(oid),
                "execId": "f-skip",
                "execType": "Funding",
                "side": "Buy",
                "execPrice": "50000",
                "execQty": "1.0",
                "execFee": "0.5",
                "execTime": "1700000000000",
            },
            {
                "category": "linear",
                "symbol": "BTCUSDT",
                "orderId": "ext-1",
                "orderLinkId": str(oid),
                "execId": "f-trade",
                "execType": "Trade",
                "side": "Buy",
                "execPrice": "50000.0",
                "execQty": "1.0",
                "execFee": "0.5",
                "execTime": "1700000000000",
            },
        ],
    }

    fill_events = OrderMapper.from_bybit_ws_fills(ws_fills)
    assert len(fill_events) == 1
    assert fill_events[0].order_id == oid
    assert fill_events[0].fill.ext_id == "f-trade"
    assert fill_events[0].fill.commission == Amount(0.5)


def test_tif_and_status_helpers_errors() -> None:
    with pytest.raises(ValueError, match="Unsupported Bybit TimeInForce"):
        _to_bybit_tif(TimeInForce.DAY)

    with pytest.raises(ValueError, match="Unknown Bybit TimeInForce"):
        _from_bybit_tif("GTD")

    assert _from_bybit_order_status("Cancelled") is OrderStatus.CANCELED
    assert _from_bybit_order_status("Rejected") is OrderStatus.REJECTED

    with pytest.raises(ValueError, match="Unknown Bybit orderStatus"):
        _from_bybit_order_status("Bogus")
