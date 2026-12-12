# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.core.math import FLOAT_TOLERANCE
from avin.domain.id import Id
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.order.fill import Fill


class FillEvent(msgspec.Struct, frozen=True):
    order_id: Id
    fill: Fill

    def __post_init__(self) -> None:
        if self.fill.order_id != self.order_id:
            raise ValueError(
                f"Fill order id {self.fill.order_id} does not match "
                f"event order id {self.order_id}"
            )


class OrderPosted(msgspec.Struct, frozen=True):
    order_id: Id
    ext_id: str
    qty: Quantity | None = None
    price: Price | None = None
    stop_price: Price | None = None

    def __post_init__(self) -> None:
        if not self.ext_id.strip():
            raise ValueError("Broker ID cannot be empty")


class OrderAmended(msgspec.Struct, frozen=True):
    order_id: Id
    qty: Quantity | None
    price: Price | None
    stop_price: Price | None

    def __post_init__(self) -> None:
        if (
            self.qty is None
            and self.price is None
            and self.stop_price is None
        ):
            raise ValueError(
                "OrderAmended requires at least one changed field"
            )

        if self.qty is not None and self.qty.value <= FLOAT_TOLERANCE:
            raise ValueError(
                f"Order quantity must be positive, got {self.qty.value}"
            )


class OrderFilled(msgspec.Struct, frozen=True):
    order_id: Id


class OrderCanceled(msgspec.Struct, frozen=True):
    order_id: Id
    reason: str | None


class OrderRejected(msgspec.Struct, frozen=True):
    order_id: Id
    reason: str

    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise ValueError("Rejection reason cannot be empty")


type OrderEvent = (
    FillEvent
    | OrderPosted
    | OrderAmended
    | OrderFilled
    | OrderCanceled
    | OrderRejected
)
