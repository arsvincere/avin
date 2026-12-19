# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTreeWidget,
    QWidget,
)

from avin.app.ui_context import UiContext
from avin.app.widget.account.position_item import PositionItem
from avin.domain.account.position import Position


class PositionTree(QTreeWidget):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ui = ui
        self._setup_ui()

    def set(self, positions: Sequence[Position]) -> None:
        self.clear()
        items = [PositionItem(p) for p in positions]
        self.addTopLevelItems(items)

    def _setup_ui(self) -> None:
        self.setHeaderLabels(["Ticker", "Dir", "Qty", "Avg Price", "Val"])
        self.setRootIsDecorated(False)
        self.setSortingEnabled(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        # self.customContextMenuRequested.connect(self._on_context_menu)

        header = self.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 5):
            header.setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )

    # def _on_context_menu(self, pos: QPoint) -> None:
    #     item = self.item_at(pos)
    #     if item is None:
    #         return
    #
    #     assert isinstance(item, PositionItem)
    #     menu = QMenu(self)
    #     close_action = QAction("Close Position", menu)
    #     close_action.triggered.connect(
    #         lambda _checked=False, target=item.position: (
    #             self._ui.sink.send_command(ClosePosition(target.iid))
    #         )
    #     )
    #     menu.add_action(close_action)
    #     menu.exec(self.viewport().map_to_global(pos))
