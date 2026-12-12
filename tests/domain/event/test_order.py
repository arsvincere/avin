# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.event.order import (
    FillEvent,
    OrderAmended,
    OrderCanceled,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.id import Id
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from tests._factories.order import make_fill


def test_fill_event_valid_and_mismatch_raises() -> None:
    order_id = Id.new()
    fill = make_fill(order_id=order_id)

    ev = FillEvent(order_id=order_id, fill=fill)
    assert ev.order_id == order_id
    assert ev.fill == fill

    other_id = Id.new()
    with pytest.raises(ValueError, match="does not match event order id"):
        FillEvent(order_id=other_id, fill=fill)


def test_order_posted_valid_and_empty_ext_id_raises() -> None:
    order_id = Id.new()
    ev = OrderPosted(
        order_id=order_id,
        ext_id="brk-1",
        qty=Quantity(2.0),
        price=Price(100.0),
        stop_price=Price(99.0),
    )
    assert ev.order_id == order_id
    assert ev.ext_id == "brk-1"
    assert ev.qty == Quantity(2.0)
    assert ev.price == Price(100.0)
    assert ev.stop_price == Price(99.0)

    default_ev = OrderPosted(order_id=order_id, ext_id="brk-2")
    assert default_ev.qty is None
    assert default_ev.price is None
    assert default_ev.stop_price is None

    with pytest.raises(ValueError, match="Broker ID cannot be empty"):
        OrderPosted(order_id=order_id, ext_id="   ")


def test_order_amended_valid_and_invariants() -> None:
    order_id = Id.new()

    ev_qty = OrderAmended(
        order_id=order_id,
        qty=Quantity(5.0),
        price=None,
        stop_price=None,
    )
    assert ev_qty.qty == Quantity(5.0)

    ev_price = OrderAmended(
        order_id=order_id,
        qty=None,
        price=Price(105.0),
        stop_price=Price(104.0),
    )
    assert ev_price.price == Price(105.0)
    assert ev_price.stop_price == Price(104.0)

    with pytest.raises(
        ValueError, match="requires at least one changed field"
    ):
        OrderAmended(
            order_id=order_id,
            qty=None,
            price=None,
            stop_price=None,
        )

    with pytest.raises(ValueError, match="Order quantity must be positive"):
        OrderAmended(
            order_id=order_id,
            qty=Quantity(0.0),
            price=None,
            stop_price=None,
        )


def test_order_filled_canceled_and_rejected() -> None:
    order_id = Id.new()

    ev_filled = OrderFilled(order_id=order_id)
    assert ev_filled.order_id == order_id

    ev_canceled = OrderCanceled(order_id=order_id, reason="user request")
    assert ev_canceled.order_id == order_id
    assert ev_canceled.reason == "user request"

    ev_canceled_no_reason = OrderCanceled(order_id=order_id, reason=None)
    assert ev_canceled_no_reason.reason is None

    ev_rejected = OrderRejected(
        order_id=order_id, reason="insufficient margin"
    )
    assert ev_rejected.order_id == order_id
    assert ev_rejected.reason == "insufficient margin"

    with pytest.raises(ValueError, match="Rejection reason cannot be empty"):
        OrderRejected(order_id=order_id, reason="  \t ")

    with pytest.raises(AttributeError):
        ev_filled.order_id = Id.new()  # type: ignore[misc]
