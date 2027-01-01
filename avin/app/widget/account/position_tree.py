# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtWidgets import (
    QWidget,
)

from avin.app.ui_context import UiContext
from avin.app.widget.account.position_item import PositionItem
from avin.app.widget.kit import TreeWidget
from avin.domain.account.position import Position


class PositionTree(TreeWidget):
    def __init__(
        self,
        parent: QWidget,
        ui: UiContext,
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
