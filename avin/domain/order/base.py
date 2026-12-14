# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Self

import msgspec

from avin.core.id import Id
from avin.domain.account.venue import Venue
from avin.domain.instrument.symbol import Symbol
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.domain.order.status import OrderStatus


class BaseOrder(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id
    id: Id
    symbol: Symbol
    side: Side
    qty: Quantity
    reduce_only: bool
    fills: tuple[Fill, ...]
    status: OrderStatus
    ext_id: str | None

    def __post_init__(self) -> None:
        # TRIGGERED статус используется для OrderDto а не для доменного ордера
        # Подробнее см. коментарии к OrderStatus
        if self.status is OrderStatus.TRIGGERED:
            raise ValueError("Order cannot be created in TRIGGERED status")

        if self.qty == Quantity.ZERO:
            raise ValueError(f"Order quantity must be > 0, got {self.qty}")

        filled = self.filled_qty
        if filled > self.qty:
            raise ValueError(
                f"Filled quantity {filled} exceeds order quantity {self.qty}"
            )

        match self.status:
            case OrderStatus.NEW | OrderStatus.SUBMITTED | OrderStatus.POSTED:
                if not filled.is_zero:
                    raise ValueError(
                        f"Order in status {self.status} cannot have fills"
                    )

            case OrderStatus.PARTIAL:
                if filled.is_zero or filled == self.qty:
                    raise ValueError(
                        f"Partial order filled quantity must be "
                        f"between 0 and {self.qty}, got={filled}"
                    )

            case OrderStatus.FILLED:
                if filled != self.qty:
                    raise ValueError(
                        f"Filled order quantity {filled} must equal "
                        f"order quantity {self.qty}"
                    )

            case OrderStatus.CANCELED | OrderStatus.REJECTED:
                if filled == self.qty:
                    raise ValueError(
                        f"Order in status {self.status} cannot be fully "
                        f"filled ({filled} == {self.qty})"
                    )

    @property
    def is_pending(self) -> bool:
        return self.status.is_pending

    @property
    def is_active(self) -> bool:
        return self.status.is_active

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
        if not self.status.is_active:
            raise ValueError(f"Cannot amend order in status {self.status}")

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
