# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtWidgets import (
    QWidget,
)

from avin.app.widget.account.balance_item import BalanceItem
from avin.app.widget.kit import TreeWidget
from avin.domain.market.money import Money


class BalanceTree(TreeWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._setup_ui()

    def set(self, balances: Sequence[Money]) -> None:
        self.clear()
        items = [BalanceItem(m) for m in balances]
        self.addTopLevelItems(items)

    def _setup_ui(self) -> None:
        self.setHeaderLabels(["Currency", "Amount"])
