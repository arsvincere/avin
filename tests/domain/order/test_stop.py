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
from avin.domain.order.stop import StopOrder
from tests._factories.order import make_stop_order


def test_kind_and_str() -> None:
    order = make_stop_order(
        "BYBIT.PERPETUAL.BTCUSDT",
        side=Side.SELL,
        qty=0.5,
        stop_price=92000.0,
        reduce_only=True,
    )
    assert isinstance(order, StopOrder)
    assert order.kind is OrderKind.STOP
    assert order.reduce_only is True
    assert str(order) == "Stop [new] Sell BTCUSDT 92000.0 * 0.5 ~ 46000.0"


def test_amend() -> None:
    order = make_stop_order(qty=1.0, stop_price=92000.0)

    with pytest.raises(ValueError, match="requires qty or stop_price"):
        order.amend()

    order.amend(stop_price=Price(91000.0))
    assert order.stop_price == Price(91000.0)
    assert order.qty == Quantity(1.0)

    order.amend(qty=Quantity(2.0), stop_price=Price(90000.0))
    assert order.qty == Quantity(2.0)
    assert order.stop_price == Price(90000.0)


def test_msgspec_union_roundtrip() -> None:
    order = make_stop_order(
        "BYBIT.PERPETUAL.BTCUSDT", side=Side.BUY, qty=1.5, stop_price=98000.0
    )
    encoded = msgspec.json.encode(order)
    decoded = msgspec.json.decode(encoded, type=AnyOrder)

    assert isinstance(decoded, StopOrder)
    assert decoded == order
