# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QMenu,
    QTreeWidget,
    QWidget,
)

from avin.app.ui_context import UiContext
from avin.app.widget.account.order_item import OrderItem
from avin.domain.command.port import CancelOrder
from avin.domain.order.order import AnyOrder


class OrderTree(QTreeWidget):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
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
        self.setRootIsDecorated(False)
        self.setSortingEnabled(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)

        header = self.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 7):
            header.setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )

    def _on_context_menu(self, pos: QPoint) -> None:
        item = self.itemAt(pos)
        if item is None:
            return

        assert isinstance(item, OrderItem)
        if not item.order.is_pending:
            return

        menu = QMenu(self)
        cancel_action = QAction("Cancel Order", menu)
        cancel_action.triggered.connect(
            lambda _checked=False, target=item.order: (
                self._ui.sink.send_command(CancelOrder(target))
            )
        )
        menu.addAction(cancel_action)
        menu.exec(self.viewport().mapToGlobal(pos))
