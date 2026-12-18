# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from collections.abc import Sequence

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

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
from avin.domain.command.order import CancelOrder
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
        self.add_top_level_items(items)

    def _setup_ui(self) -> None:
        self.set_header_labels(
            ["Ticker", "Kind", "Side", "Status", "Price", "Qty", "Filled"]
        )
        self.set_root_is_decorated(False)
        self.set_sorting_enabled(True)
        self.set_selection_mode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.set_selection_behavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.set_context_menu_policy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)

        header = self.header()
        header.set_stretch_last_section(False)
        header.set_section_resize_mode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 7):
            header.set_section_resize_mode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )

    def _on_context_menu(self, pos: QPoint) -> None:
        item = self.item_at(pos)
        if item is None:
            return

        assert isinstance(item, OrderItem)
        if not item.order.is_open:
            return

        menu = QMenu(self)
        cancel_action = QAction("Cancel Order", menu)
        cancel_action.triggered.connect(
            lambda _checked=False, target=item.order: (
                self._ui.sink.send_command(CancelOrder(target))
            )
        )
        menu.add_action(cancel_action)
        menu.exec(self.viewport().map_to_global(pos))
