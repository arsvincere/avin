# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Self

import msgspec

from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.order.base_order import BaseOrder
from avin.domain.order.order_kind import OrderKind


class StopOrder(
    BaseOrder,
    frozen=True,
    tag=OrderKind.STOP.value,
    tag_field="kind",
):
    stop_price: Price

    def __str__(self) -> str:
        amount = self.stop_price * self.qty
        return (
            f"{self.kind} [{self.status}] {self.side} {self.iid.ticker} "
            f"{self.stop_price} * {self.qty} ~ {amount}"
        )

    @property
    def kind(self) -> OrderKind:
        return OrderKind.STOP

    def amend(
        self,
        *,
        qty: Quantity | None = None,
        stop_price: Price | None = None,
    ) -> Self:
        if qty is None and stop_price is None:
            raise ValueError("StopOrder.amend requires qty or stop_price")

        self._validate_amend_qty(qty)

        return msgspec.structs.replace(
            self,
            qty=qty if qty is not None else self.qty,
            stop_price=(
                stop_price if stop_price is not None else self.stop_price
            ),
        )
