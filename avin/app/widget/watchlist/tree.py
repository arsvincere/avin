# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from avin.app.ui_context import UiContext
from avin.app.widget.watchlist.item import WatchlistItem
from avin.domain.command.instrument import LoadAsset
from avin.domain.instrument.watchlist import Watchlist


class WatchlistTree(QTreeWidget):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ui = ui
        self._watchlist: Watchlist | None = None
        self._setup_ui()
        self._connect_signals()

    def set(self, watchlist: Watchlist) -> None:
        self.block_signals(True)
        try:
            self.clear()
            self._watchlist = watchlist
            items = [WatchlistItem(iid) for iid in watchlist]
            self.add_top_level_items(items)
        finally:
            self.block_signals(False)

    def _setup_ui(self) -> None:
        self.set_header_labels(["Ticker"])
        self.set_root_is_decorated(False)
        self.set_sorting_enabled(True)
        self.sort_by_column(0, Qt.SortOrder.AscendingOrder)
        self.set_selection_mode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.set_selection_behavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        header = self.header()
        header.set_stretch_last_section(False)
        header.set_section_resize_mode(0, QHeaderView.ResizeMode.Stretch)

    def _connect_signals(self) -> None:
        self.currentItemChanged.connect(self._on_current_item_changed)

    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if current is None:
            return

        assert isinstance(current, WatchlistItem)
        self._ui.sink.send_command(LoadAsset(current.iid))
