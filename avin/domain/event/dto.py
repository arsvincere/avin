# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


import msgspec

from avin.core.id import Id
from avin.domain.account.venue import Venue
from avin.domain.chrono.time import Time
from avin.domain.instrument.symbol import Symbol
from avin.domain.market.direction import Direction
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.kind import OrderKind
from avin.domain.order.status import OrderStatus
from avin.domain.order.time_in_force import TimeInForce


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


class PositionDto(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id
    symbol: Symbol
    dir: Direction | None
    qty: Quantity
    avg_price: Price


type PortDto = OrderDto | PositionDto
