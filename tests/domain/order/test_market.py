# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
from avin.domain.market.side import Side
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_kind import OrderKind
from tests._factories.order import make_fill, make_market_order


def test_kind_and_str() -> None:
    order = make_market_order(
        "BYBIT.PERPETUAL.BTCUSDT",
        side=Side.BUY,
        qty=0.5,
        reduce_only=True,
    )
    assert isinstance(order, MarketOrder)
    assert order.kind is OrderKind.MARKET
    assert order.reduce_only is True
    assert str(order) == "Market [new] Buy BTCUSDT 0.5"

    fill = make_fill(
        order.id,
        side=Side.BUY,
        price=90000.0,
        qty=0.5,
        commission=4.5,
    )
    order.apply_fill(fill)
    assert str(order) == "Market [filled] Buy BTCUSDT 90000.0 * 0.5 = 45000.0"


def test_msgspec_union_roundtrip() -> None:
    order = make_market_order(
        "BYBIT.PERPETUAL.BTCUSDT", side=Side.SELL, qty=1.2
    )
    encoded = msgspec.json.encode(order)
    decoded = msgspec.json.decode(encoded, type=AnyOrder)

    assert isinstance(decoded, MarketOrder)
    assert decoded == order
