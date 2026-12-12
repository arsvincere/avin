# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import Order
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce
from avin.domain.time.time import Time

from tests._factories.instrument import make_iid
from tests._factories.time import make_time


def make_market_order(
    iid: str | InstrumentId = "BYBIT.PERPETUAL.BTCUSDT",
    *,
    side: Side = Side.BUY,
    qty: float = 1.0,
    reduce_only: bool = False,
) -> MarketOrder:
    resolved_iid = iid if isinstance(iid, InstrumentId) else make_iid(iid)
    return Order.market(
        iid=resolved_iid,
        side=side,
        qty=Quantity(qty),
        reduce_only=reduce_only,
    )


def make_limit_order(
    iid: str | InstrumentId = "BYBIT.PERPETUAL.BTCUSDT",
    *,
    side: Side = Side.BUY,
    qty: float = 1.0,
    price: float = 100.0,
    reduce_only: bool = False,
    tif: TimeInForce = TimeInForce.GTC,
) -> LimitOrder:
    resolved_iid = iid if isinstance(iid, InstrumentId) else make_iid(iid)
    return Order.limit(
        iid=resolved_iid,
        side=side,
        qty=Quantity(qty),
        price=Price(price),
        reduce_only=reduce_only,
        tif=tif,
    )


def make_stop_order(
    iid: str | InstrumentId = "BYBIT.PERPETUAL.BTCUSDT",
    *,
    side: Side = Side.SELL,
    qty: float = 1.0,
    stop_price: float = 95.0,
    reduce_only: bool = False,
) -> StopOrder:
    resolved_iid = iid if isinstance(iid, InstrumentId) else make_iid(iid)
    return Order.stop(
        iid=resolved_iid,
        side=side,
        qty=Quantity(qty),
        stop_price=Price(stop_price),
        reduce_only=reduce_only,
    )


def make_stop_limit_order(
    iid: str | InstrumentId = "BYBIT.PERPETUAL.BTCUSDT",
    *,
    side: Side = Side.SELL,
    qty: float = 1.0,
    stop_price: float = 95.0,
    exec_price: float = 94.5,
    reduce_only: bool = False,
    tif: TimeInForce = TimeInForce.GTC,
) -> StopLimitOrder:
    resolved_iid = iid if isinstance(iid, InstrumentId) else make_iid(iid)
    return Order.stop_limit(
        iid=resolved_iid,
        side=side,
        qty=Quantity(qty),
        stop_price=Price(stop_price),
        exec_price=Price(exec_price),
        reduce_only=reduce_only,
        tif=tif,
    )


def make_fill(
    order_id: Id | None = None,
    *,
    time: str | Time = "2026-01-15 12:00:00",
    side: Side = Side.BUY,
    price: float = 100.0,
    qty: float = 1.0,
    commission: float = 0.1,
    ext_id: str = "exec-1",
) -> Fill:
    return Fill.new(
        time=make_time(time),
        side=side,
        price=Price(price),
        qty=Quantity(qty),
        commission=Amount(commission),
        order_id=order_id if order_id is not None else Id.new(),
        ext_id=ext_id,
    )
