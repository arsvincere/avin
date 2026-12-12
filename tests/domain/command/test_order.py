# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.command.order import (
    AmendOrder,
    CancelAllOrders,
    CancelOrder,
    CancelOrders,
    PostOrder,
)
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from tests._factories.instrument import make_iid
from tests._factories.order import make_limit_order, make_market_order


def test_post_order_valid_and_non_new_raises() -> None:
    order = make_market_order()
    cmd = PostOrder(order=order)
    assert cmd.order is order

    order.post("brk-1")
    with pytest.raises(ValueError, match="Can only post order in NEW status"):
        PostOrder(order=order)


def test_amend_order_valid_and_invariants() -> None:
    order = make_limit_order(qty=2.0, price=100.0)
    cmd = AmendOrder(
        order=order,
        qty=Quantity(3.0),
        price=Price(105.0),
        stop_price=None,
        exec_price=None,
    )
    assert cmd.order is order
    assert cmd.qty == Quantity(3.0)
    assert cmd.price == Price(105.0)

    with pytest.raises(
        ValueError, match="AmendOrder requires at least one changed field"
    ):
        AmendOrder(
            order=order,
            qty=None,
            price=None,
            stop_price=None,
            exec_price=None,
        )

    with pytest.raises(ValueError, match="Order quantity must be positive"):
        AmendOrder(
            order=order,
            qty=Quantity(0.0),
            price=None,
            stop_price=None,
            exec_price=None,
        )

    order.cancel()
    with pytest.raises(ValueError, match="Cannot amend closed order"):
        AmendOrder(
            order=order,
            qty=Quantity(5.0),
            price=None,
            stop_price=None,
            exec_price=None,
        )


def test_cancel_orders_commands() -> None:
    iid = make_iid()
    order = make_market_order(iid)

    cmd_one = CancelOrder(order=order)
    assert cmd_one.order is order

    cmd_iid = CancelOrders(iid=iid)
    assert cmd_iid.iid == iid

    cmd_all = CancelAllOrders()
    assert isinstance(cmd_all, CancelAllOrders)

    order.cancel()
    with pytest.raises(ValueError, match="Cannot cancel closed order"):
        CancelOrder(order=order)
