# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from PySide6.QtWidgets import QVBoxLayout, QWidget

from avin.app.ui_context import UiContext
from avin.app.widget.watchlist.toolbar import WatchlistToolBar
from avin.app.widget.watchlist.tree import WatchlistTree
from avin.domain.event.instrument import WatchlistLoaded
from avin.domain.instrument.watchlist import Watchlist


class WatchlistWidget(QWidget):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ui = ui

        self._setup_ui()
        self._subscribe_events()

    def set_current(self, watchlist: Watchlist) -> None:
        self._toolbar.set_current(watchlist.name)
        self._tree.set(watchlist)

    def _setup_ui(self) -> None:
        self._toolbar = WatchlistToolBar(self._ui, parent=self)
        self._tree = WatchlistTree(self._ui, parent=self)

        layout = QVBoxLayout(self)
        layout.set_contents_margins(0, 0, 0, 0)
        layout.set_spacing(0)
        layout.add_widget(self._toolbar)
        layout.add_widget(self._tree)

    def _subscribe_events(self) -> None:
        self._ui.bus.subscribe(WatchlistLoaded, self._on_watchlist_changed)

    def _on_watchlist_changed(self, event: WatchlistLoaded) -> None:
        self.set_current(event.watchlist)
