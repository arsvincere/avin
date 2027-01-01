# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from avin.app.ui_context import UiContext
from avin.app.widget.watchlist.item import WatchlistItem
from avin.domain.command.asset import LoadAsset
from avin.domain.instrument.watchlist import Watchlist


class WatchlistTree(QTreeWidget):
    def __init__(
        self,
        parent: QWidget,
        ui: UiContext,
    ) -> None:
        super().__init__(parent)
        self._ui = ui
        self._watchlist: Watchlist | None = None

        self._setup_ui()
        self._subscribe_bus()
        self._connect_signals()

    def set_watchlist(self, watchlist: Watchlist) -> None:
        self.blockSignals(True)
        try:
            self.clear()
            self._watchlist = watchlist
            items = [WatchlistItem(iid) for iid in watchlist]
            self.addTopLevelItems(items)
        finally:
            self.blockSignals(False)

    def _setup_ui(self) -> None:
        self.setHeaderLabels(["Ticker"])
        header = self.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

        self.setRootIsDecorated(False)

        self.setSortingEnabled(True)
        self.sortByColumn(0, Qt.SortOrder.AscendingOrder)

        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

    def _subscribe_bus(self) -> None: ...

    def _connect_signals(self) -> None:
        self.currentItemChanged.connect(self._on_current_item_changed)

    @Slot()
    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if current is None:
            return

        assert isinstance(current, WatchlistItem)
        self._ui.sink.send_command(LoadAsset(current.iid))
