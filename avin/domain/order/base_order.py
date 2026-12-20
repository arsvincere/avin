# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Self

import msgspec

from avin.core.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.market.venue import Venue
from avin.domain.order.fill import Fill
from avin.domain.order.order_status import OrderStatus


class BaseOrder(msgspec.Struct, frozen=True):
    id: Id
    venue: Venue
    account_id: Id
    iid: InstrumentId
    side: Side
    qty: Quantity
    reduce_only: bool
    fills: tuple[Fill, ...]
    status: OrderStatus
    ext_id: str | None

    def __post_init__(self) -> None:
        if self.qty == Quantity.ZERO:
            raise ValueError(f"Order quantity must be > 0, got {self.qty}")

    @property
    def is_open(self) -> bool:
        return self.status.is_open

    @property
    def is_closed(self) -> bool:
        return self.status.is_closed

    @property
    def filled_qty(self) -> Quantity:
        return sum((f.qty for f in self.fills), Quantity.ZERO)

    @property
    def leaves_qty(self) -> Quantity:
        if self.status.is_closed:
            return Quantity.ZERO

        return self.qty - self.filled_qty

    @property
    def avg_price(self) -> Price | None:
        qty = self.filled_qty
        if qty.is_zero:
            return None

        return self.amount / qty

    @property
    def commission(self) -> Amount:
        return sum((f.commission for f in self.fills), Amount.ZERO)

    @property
    def amount(self) -> Amount:
        return sum((f.amount for f in self.fills), Amount.ZERO)

    def submit(self) -> Self:
        self._check_transition(OrderStatus.SUBMITTED)

        return msgspec.structs.replace(
            self,
            status=OrderStatus.SUBMITTED,
        )

    def post(self, ext_id: str) -> Self:
        if not ext_id.strip():
            raise ValueError("External ID cannot be empty")

        self._check_transition(OrderStatus.POSTED)

        return msgspec.structs.replace(
            self,
            ext_id=ext_id,
            status=OrderStatus.POSTED,
        )

    def apply_fill(self, fill: Fill) -> Self:
        if self.status.is_closed:
            raise ValueError(
                f"Cannot apply fill to closed order in status {self.status}"
            )

        if fill.venue is not self.venue:
            raise ValueError(
                f"Fill venue {fill.venue} does not match "
                f"order venue {self.venue}"
            )

        if fill.account_id != self.account_id:
            raise ValueError(
                f"Fill account id {fill.account_id} does not match "
                f"order account id {self.account_id}"
            )

        if fill.order_id != self.id:
            raise ValueError(
                f"Fill order id {fill.order_id} does not match "
                f"order id {self.id}"
            )

        new_filled = self.filled_qty + fill.qty
        if new_filled > self.qty:
            raise ValueError(
                f"Filled quantity {new_filled} exceeds order quantity "
                f"{self.qty}"
            )

        if new_filled == self.qty:
            new_status = OrderStatus.FILLED
        else:
            new_status = OrderStatus.PARTIAL

        self._check_transition(new_status)

        return msgspec.structs.replace(
            self,
            fills=(*self.fills, fill),
            status=new_status,
        )

    def cancel(self) -> Self:
        self._check_transition(OrderStatus.CANCELED)

        return msgspec.structs.replace(self, status=OrderStatus.CANCELED)

    def reject(self) -> Self:
        self._check_transition(OrderStatus.REJECTED)

        return msgspec.structs.replace(self, status=OrderStatus.REJECTED)

    def _validate_amend_qty(self, qty: Quantity | None) -> None:
        if not self.status.is_open:
            raise ValueError(
                f"Cannot amend closed order in status {self.status}"
            )

        if qty is None:
            return

        filled = self.filled_qty
        if qty <= filled:
            raise ValueError(
                f"Amended quantity {qty} must exceed filled quantity {filled}"
            )

    def _check_transition(self, target: OrderStatus) -> None:
        if not self.status.can_set(target):
            raise ValueError(
                f"Cannot change order status from {self.status} to {target}"
            )
