# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtWidgets import (
    QWidget,
)

from avin.app.ui_context import UiContext
from avin.app.widget.account.order_item import OrderItem
from avin.app.widget.kit import TreeWidget
from avin.domain.order.order import AnyOrder


class OrderTree(TreeWidget):
    def __init__(
        self,
        parent: QWidget,
        ui: UiContext,
    ) -> None:
        super().__init__(parent)
        self._ui = ui
        self._setup_ui()

    def set(self, orders: Sequence[AnyOrder]) -> None:
        self.clear()
        items = [OrderItem(o) for o in orders]
        self.addTopLevelItems(items)

    def _setup_ui(self) -> None:
        self.setHeaderLabels(
            ["Ticker", "Kind", "Side", "Status", "Price", "Qty", "Filled"]
        )
