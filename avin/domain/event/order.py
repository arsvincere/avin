# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.order.fill import Fill
from avin.domain.order.order import AnyOrder


class FillEvent(msgspec.Struct, frozen=True):
    fill: Fill


class OrderPosted(msgspec.Struct, frozen=True):
    order: AnyOrder


class OrderAmended(msgspec.Struct, frozen=True):
    order: AnyOrder


class OrderTriggered(msgspec.Struct, frozen=True):
    order: AnyOrder


class OrderFilled(msgspec.Struct, frozen=True):
    order: AnyOrder


class OrderCanceled(msgspec.Struct, frozen=True):
    order: AnyOrder
    reason: str | None


class OrderRejected(msgspec.Struct, frozen=True):
    order: AnyOrder
    reason: str

    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise ValueError("Rejection reason cannot be empty")


type OrderEvent = (
    FillEvent
    | OrderPosted
    | OrderAmended
    | OrderTriggered
    | OrderFilled
    | OrderCanceled
    | OrderRejected
)
