# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.order_status import OrderStatus
from tests._factories.order import (
    make_fill,
    make_limit_order,
    make_market_order,
)


def test_zero_or_negative_qty_raises() -> None:
    with pytest.raises(ValueError, match="Order quantity must be"):
        make_market_order(qty=0.0)


def test_post_and_status_flags() -> None:
    order = make_limit_order(qty=2.0, price=100.0)
    assert order.status is OrderStatus.NEW
    assert order.is_open is True
    assert order.is_closed is False
    assert order.filled_qty == Quantity(0.0)
    assert order.leaves_qty == Quantity(2.0)
    assert order.avg_price is None
    assert order.commission == Amount(0.0)
    assert order.amount == Amount(0.0)

    with pytest.raises(ValueError, match="External ID cannot be empty"):
        order.post("")

    order.post("brk-123")
    assert order.status is OrderStatus.POSTED
    assert order.ext_id == "brk-123"
    assert order.is_open is True


def test_partial_and_full_fills() -> None:
    order = make_limit_order(qty=10.0, price=100.0)
    order.post("brk-1")

    f1 = make_fill(
        order.id, price=100.0, qty=4.0, commission=0.4, ext_id="f-1"
    )
    order.apply_fill(f1)
    assert order.status is OrderStatus.PARTIAL
    assert order.filled_qty == Quantity(4.0)
    assert order.leaves_qty == Quantity(6.0)
    assert order.avg_price == Price(100.0)
    assert order.commission == Amount(0.4)
    assert order.amount == Amount(400.0)

    f2 = make_fill(
        order.id, price=110.0, qty=6.0, commission=0.6, ext_id="f-2"
    )
    order.apply_fill(f2)
    assert order.status is OrderStatus.FILLED
    assert order.is_closed is True
    assert order.filled_qty == Quantity(10.0)
    assert order.leaves_qty == Quantity(0.0)
    assert order.avg_price == Price(106.0)
    assert order.commission == Amount(1.0)
    assert order.amount == Amount(1060.0)


def test_fill_validation_errors() -> None:
    order = make_market_order(side=Side.SELL, qty=5.0)

    overfill = make_fill(
        order.id, side=Side.SELL, price=50.0, qty=6.0, ext_id="f-1"
    )
    with pytest.raises(ValueError, match="exceeds order quantity"):
        order.apply_fill(overfill)

    order.cancel()
    assert order.status is OrderStatus.CANCELED
    assert order.leaves_qty == Quantity(0.0)

    late_fill = make_fill(
        order.id, side=Side.SELL, price=50.0, qty=1.0, ext_id="f-2"
    )
    with pytest.raises(ValueError, match="Cannot apply fill"):
        order.apply_fill(late_fill)


def test_reject_and_invalid_transitions() -> None:
    order = make_market_order(qty=1.0)
    order.reject()
    assert order.status is OrderStatus.REJECTED
    assert order.is_closed is True

    with pytest.raises(ValueError, match="Cannot change order status"):
        order.cancel()


def test_amend_qty_validation_and_partial_fill() -> None:
    order = make_limit_order(qty=10.0, price=100.0)
    order.post("brk-1")
    order.apply_fill(make_fill(order.id, price=100.0, qty=4.0))

    # Уменьшить до filled_qty или ниже нельзя
    with pytest.raises(ValueError, match="must exceed filled quantity"):
        order.amend(qty=Quantity(4.0))

    with pytest.raises(ValueError, match="must exceed filled quantity"):
        order.amend(qty=Quantity(3.0))

    # Увеличить или уменьшить выше filled_qty можно
    order.amend(qty=Quantity(7.0))
    assert order.qty == Quantity(7.0)
    assert order.leaves_qty == Quantity(3.0)

    # Закрытый ордер нельзя изменять
    order.cancel()
    with pytest.raises(ValueError, match="Cannot amend closed order"):
        order.amend(qty=Quantity(8.0))
