# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from collections.abc import Sequence

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTreeWidget,
    QWidget,
)

from avin.app.widget.account.balance_item import BalanceItem
from avin.domain.market.money import Money


class BalanceTree(QTreeWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._setup_ui()

    def set(self, balances: Sequence[Money]) -> None:
        self.clear()
        items = [BalanceItem(m) for m in balances]
        self.add_top_level_items(items)

    def _setup_ui(self) -> None:
        self.set_header_labels(["Currency", "Amount"])
        self.set_root_is_decorated(False)
        self.set_sorting_enabled(True)
        self.set_selection_mode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.set_selection_behavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        header = self.header()
        header.set_stretch_last_section(False)
        header.set_section_resize_mode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        header.set_section_resize_mode(1, QHeaderView.ResizeMode.Stretch)
