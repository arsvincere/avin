# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from typing import Self

import msgspec

from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.order.base_order import BaseOrder
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.time_in_force import TimeInForce


class StopLimitOrder(
    BaseOrder,
    frozen=True,
    tag=OrderKind.STOP_LIMIT.value,
    tag_field="kind",
):
    stop_price: Price
    exec_price: Price
    tif: TimeInForce

    def __str__(self) -> str:
        amount = self.exec_price * self.qty
        return (
            f"{self.kind} [{self.status}] {self.side} {self.iid.ticker} "
            f"{self.stop_price} -> {self.exec_price} * {self.qty} = {amount}"
        )

    @property
    def kind(self) -> OrderKind:
        return OrderKind.STOP_LIMIT

    def amend(
        self,
        *,
        qty: Quantity | None = None,
        stop_price: Price | None = None,
        exec_price: Price | None = None,
    ) -> Self:
        if qty is None and stop_price is None and exec_price is None:
            raise ValueError(
                "StopLimitOrder.amend requires qty, stop_price, or exec_price"
            )

        self._validate_amend_qty(qty)

        return msgspec.structs.replace(
            self,
            qty=qty if qty is not None else self.qty,
            stop_price=(
                stop_price if stop_price is not None else self.stop_price
            ),
            exec_price=(
                exec_price if exec_price is not None else self.exec_price
            ),
        )
