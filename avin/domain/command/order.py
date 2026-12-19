# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.venue import Venue
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder

type AmendableOrder = LimitOrder | StopOrder | StopLimitOrder


class PostOrder(msgspec.Struct, frozen=True):
    order: AnyOrder

    def __post_init__(self) -> None:
        if self.order.status is not OrderStatus.NEW:
            raise ValueError(
                f"Can only post order in NEW status, got {self.order.status}"
            )


class AmendOrder(msgspec.Struct, frozen=True):
    order: AmendableOrder
    qty: Quantity | None
    price: Price | None
    stop_price: Price | None
    exec_price: Price | None

    def __post_init__(self) -> None:
        if not self.order.is_open:
            raise ValueError(
                f"Cannot amend closed order in status {self.order.status}"
            )

        if (
            self.qty is None
            and self.price is None
            and self.stop_price is None
            and self.exec_price is None
        ):
            raise ValueError("AmendOrder requires at least one changed field")

        if self.qty is not None and self.qty.is_zero:
            raise ValueError(f"Order quantity must be > 0, got {self.qty}")


class CancelOrder(msgspec.Struct, frozen=True):
    order: AnyOrder

    def __post_init__(self) -> None:
        if not self.order.is_open:
            raise ValueError(
                f"Cannot cancel closed order in status {self.order.status}"
            )


class CancelOrders(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id
    iid: InstrumentId


class CancelAllOrders(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id


type OrderCommand = (
    PostOrder | AmendOrder | CancelOrder | CancelOrders | CancelAllOrders
)
