# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.core.id import Id
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from tests._factories.order import make_fill
from tests._factories.time import make_time


def test_init_and_val() -> None:
    oid = Id.new()
    fill = make_fill(
        order_id=oid,
        time="2026-01-15 10:30:00",
        side=Side.BUY,
        price=100.0,
        qty=2.5,
        commission=0.25,
        ext_id="exec-1",
    )

    assert fill.amount == Amount(250.0)
    assert fill.commission == Amount(0.25)
    assert fill.side is Side.BUY
    assert fill.order_id == oid
    assert fill.ext_id == "exec-1"


def test_zero_qty_raises_and_rebate_allowed() -> None:
    with pytest.raises(ValueError, match="Fill quantity must be"):
        make_fill(qty=0.0, ext_id="exec-0")

    rebate_fill = make_fill(
        side=Side.SELL,
        price=50.0,
        qty=1.0,
        commission=-0.15,
        ext_id="exec-2",
    )
    assert rebate_fill.amount == Amount(50.0)
    assert rebate_fill.commission == Amount(-0.15)


def test_msgspec_roundtrip() -> None:
    original = Fill(
        time=make_time("2026-01-15 10:30:00"),
        side=Side.BUY,
        price=Price(95000.0),
        qty=Quantity(0.5),
        commission=Amount(4.75),
        id=Id.new(),
        order_id=Id.new(),
        ext_id="exec-3",
    )
    encoded = msgspec.json.encode(original)
    decoded = msgspec.json.decode(encoded, type=Fill)
    assert decoded == original
