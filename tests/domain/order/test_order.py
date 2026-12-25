# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder, Order
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce
from tests._factories.instrument import make_symbol


def test_factory_defaults_and_unique_ids() -> None:
    symbol = make_symbol("BYBIT.SPOT.BTCUSDT")
    m1 = Order.market(symbol, Side.BUY, Quantity(1.0))
    m2 = Order.market(symbol, Side.BUY, Quantity(1.0))

    assert isinstance(m1, MarketOrder)
    assert m1.id != m2.id
    assert m1.reduce_only is False
    assert m1.fills == []
    assert m1.ext_id is None
    assert m1.status is OrderStatus.NEW

    lim = Order.limit(symbol, Side.SELL, Quantity(2.0), Price(100.0))
    assert isinstance(lim, LimitOrder)
    assert lim.reduce_only is False
    assert lim.tif is TimeInForce.GTC
    assert lim.status is OrderStatus.NEW

    stp = Order.stop(symbol, Side.SELL, Quantity(1.5), Price(90.0))
    assert isinstance(stp, StopOrder)
    assert stp.reduce_only is False
    assert stp.status is OrderStatus.NEW

    sl = Order.stop_limit(
        symbol, Side.BUY, Quantity(3.0), Price(105.0), Price(106.0)
    )
    assert isinstance(sl, StopLimitOrder)
    assert sl.reduce_only is False
    assert sl.tif is TimeInForce.GTC
    assert sl.status is OrderStatus.NEW


def test_msgspec_heterogeneous_list_roundtrip() -> None:
    symbol = make_symbol("BYBIT.SPOT.BTCUSDT")
    orders: list[AnyOrder] = [
        Order.market(symbol, Side.BUY, Quantity(1.0)),
        Order.limit(symbol, Side.SELL, Quantity(2.0), Price(100.0)),
        Order.stop(symbol, Side.SELL, Quantity(1.5), Price(90.0)),
        Order.stop_limit(
            symbol, Side.BUY, Quantity(3.0), Price(105.0), Price(106.0)
        ),
    ]

    encoded = msgspec.msgpack.encode(orders)
    decoded = msgspec.msgpack.decode(encoded, type=list[AnyOrder])
    assert decoded == orders
