# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


import msgspec

from avin.core.id import Id
from avin.domain.chart.bar import Bar
from avin.domain.data.provider import Provider
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.symbol import Symbol
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.time_in_force import TimeInForce
from avin.domain.order.venue import Venue
from avin.domain.time.time import Time
from avin.domain.time.timeframe import TimeFrame


class BarDto(msgspec.Struct, frozen=True):
    provider: Provider
    symbol: Symbol
    tf: TimeFrame
    bar: Bar


class TickDto(msgspec.Struct, frozen=True):
    provider: Provider
    symbol: Symbol
    tick: Tick


class OrderDto(msgspec.Struct, frozen=True):
    id: Id
    venue: Venue
    account_id: Id
    symbol: Symbol
    kind: OrderKind
    status: OrderStatus
    side: Side
    qty: Quantity
    leaves_qty: Quantity
    filled_qty: Quantity
    price: Price | None
    stop_price: Price | None
    avg_price: Price | None
    tif: TimeInForce
    reduce_only: bool
    reject_reason: str | None
    created_time: Time
    updated_time: Time
    ext_id: str


type GateDto = BarDto | TickDto | OrderDto
