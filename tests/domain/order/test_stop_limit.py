# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce
from tests._factories.order import make_stop_limit_order


def test_kind_and_str() -> None:
    order = make_stop_limit_order(
        "BYBIT.PERPETUAL.BTCUSDT",
        side=Side.SELL,
        qty=0.5,
        stop_price=92000.0,
        exec_price=91900.0,
        reduce_only=True,
        tif=TimeInForce.IOC,
    )
    assert isinstance(order, StopLimitOrder)
    assert order.kind is OrderKind.STOP_LIMIT
    assert order.tif is TimeInForce.IOC
    assert order.reduce_only is True
    assert str(order) == (
        "StopLimit [new] Sell BTCUSDT 92000.0 -> 91900.0 * 0.5 = 45950.0"
    )


def test_amend() -> None:
    order = make_stop_limit_order(
        qty=1.0, stop_price=92000.0, exec_price=91900.0
    )

    with pytest.raises(
        ValueError, match="requires qty, stop_price, or exec_price"
    ):
        order.amend()

    order.amend(stop_price=Price(91500.0))
    assert order.stop_price == Price(91500.0)
    assert order.exec_price == Price(91900.0)

    order.amend(qty=Quantity(2.0), exec_price=Price(91400.0))
    assert order.qty == Quantity(2.0)
    assert order.exec_price == Price(91400.0)


def test_msgspec_union_roundtrip() -> None:
    order = make_stop_limit_order(
        "BYBIT.PERPETUAL.BTCUSDT",
        side=Side.BUY,
        qty=1.0,
        stop_price=96000.0,
        exec_price=96100.0,
    )
    encoded = msgspec.json.encode(order)
    decoded = msgspec.json.decode(encoded, type=AnyOrder)

    assert isinstance(decoded, StopLimitOrder)
    assert decoded == order
