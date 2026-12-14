# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtWidgets import QTreeWidgetItem

from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder


class OrderItem(QTreeWidgetItem):
    def __init__(self, order: AnyOrder) -> None:
        super().__init__(
            [
                str(order.symbol.ticker),
                str(order.kind),
                str(order.side),
                str(order.status),
                _format_price(order),
                str(order.qty),
                str(order.filled_qty),
            ]
        )
        self._order = order

    @property
    def order(self) -> AnyOrder:
        return self._order


def _format_price(order: AnyOrder) -> str:
    match order:
        case LimitOrder():
            return str(order.price)

        case MarketOrder():
            return (
                str(order.avg_price) if order.avg_price is not None else "-"
            )

        case StopOrder():
            return str(order.stop_price)

        case StopLimitOrder():
            return f"{order.stop_price} -> {order.exec_price}"
