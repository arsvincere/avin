# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.order.base_order import BaseOrder
from avin.domain.order.order_kind import OrderKind


class MarketOrder(
    BaseOrder,
    frozen=True,
    tag=OrderKind.MARKET.value,
    tag_field="kind",
):
    def __str__(self) -> str:
        if self.avg_price is None:
            return (
                f"{self.kind} [{self.status}] {self.side} "
                f"{self.symbol.ticker} {self.qty}"
            )

        return (
            f"{self.kind} [{self.status}] {self.side} {self.symbol.ticker} "
            f"{self.avg_price} * {self.qty} = {self.amount}"
        )

    @property
    def kind(self) -> OrderKind:
        return OrderKind.MARKET
