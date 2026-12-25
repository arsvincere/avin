# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Self

import msgspec

from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.order.base_order import BaseOrder
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.time_in_force import TimeInForce


class LimitOrder(
    BaseOrder,
    frozen=True,
    tag=OrderKind.LIMIT.value,
    tag_field="kind",
):
    price: Price
    tif: TimeInForce

    def __str__(self) -> str:
        amount = self.price * self.qty
        return (
            f"{self.kind} [{self.status}] {self.side} {self.symbol.ticker} "
            f"{self.price} * {self.qty} = {amount}"
        )

    @property
    def kind(self) -> OrderKind:
        return OrderKind.LIMIT

    def amend(
        self,
        *,
        qty: Quantity | None = None,
        price: Price | None = None,
    ) -> Self:
        if qty is None and price is None:
            raise ValueError("LimitOrder.amend requires qty or price")

        self._validate_amend_qty(qty)

        return msgspec.structs.replace(
            self,
            qty=qty if qty is not None else self.qty,
            price=price if price is not None else self.price,
        )
