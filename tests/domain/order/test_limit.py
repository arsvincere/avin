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
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.time_in_force import TimeInForce
from tests._factories.order import make_limit_order


def test_kind_and_str() -> None:
    order = make_limit_order(
        "BYBIT.SPOT.BTCUSDT",
        side=Side.BUY,
        qty=0.5,
        price=95000.0,
        reduce_only=True,
        tif=TimeInForce.POST_ONLY,
    )
    assert isinstance(order, LimitOrder)
    assert order.kind is OrderKind.LIMIT
    assert order.tif is TimeInForce.POST_ONLY
    assert order.reduce_only is True
    assert str(order) == "Limit [new] Buy BTCUSDT 95000.0 * 0.5 = 47500.0"


def test_amend() -> None:
    order = make_limit_order(qty=1.0, price=95000.0)

    with pytest.raises(ValueError, match="requires qty or price"):
        order.amend()

    order.amend(price=Price(96000.0))
    assert order.price == Price(96000.0)
    assert order.qty == Quantity(1.0)

    order.amend(qty=Quantity(2.5), price=Price(97000.0))
    assert order.qty == Quantity(2.5)
    assert order.price == Price(97000.0)


def test_msgspec_union_roundtrip() -> None:
    order = make_limit_order(
        "BYBIT.SPOT.BTCUSDT", side=Side.SELL, qty=2.0, price=100000.0
    )
    encoded = msgspec.json.encode(order)
    decoded = msgspec.json.decode(encoded, type=AnyOrder)

    assert isinstance(decoded, LimitOrder)
    assert decoded == order
