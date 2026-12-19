# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtWidgets import QVBoxLayout, QWidget

from avin.app.ui_context import UiContext
from avin.app.widget.watchlist.toolbar import WatchlistToolBar
from avin.app.widget.watchlist.tree import WatchlistTree
from avin.domain.command.instrument import LoadUserWatchlists, LoadWatchlist
from avin.domain.event.instrument import UserWatchlistsLoaded, WatchlistLoaded


class WatchlistWidget(QWidget):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ui = ui

        self._setup_ui()
        self._subscribe_bus()

        self._ui.sink.send_command(LoadUserWatchlists())

    def _setup_ui(self) -> None:
        self._toolbar = WatchlistToolBar(self._ui, parent=self)
        self._tree = WatchlistTree(self._ui, parent=self)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self._layout.addWidget(self._toolbar)
        self._layout.addWidget(self._tree)

    def _subscribe_bus(self) -> None:
        self._ui.bus.subscribe(UserWatchlistsLoaded, self._on_user_watchlists)
        self._ui.bus.subscribe(WatchlistLoaded, self._on_watchlist_loaded)

    def _on_user_watchlists(self, event: UserWatchlistsLoaded) -> None:
        names = event.names
        if len(names) > 0:
            self._toolbar.set_watchlists(event.names)
            self._ui.sink.send_command(LoadWatchlist(names[0]))

    def _on_watchlist_loaded(self, event: WatchlistLoaded) -> None:
        self._toolbar.set_current(event.watchlist.name)
        self._tree.set_watchlist(event.watchlist)
