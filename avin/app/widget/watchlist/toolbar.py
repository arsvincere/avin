# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QMenu, QToolBar, QToolButton, QWidget

from avin.app.ui_context import UiContext
from avin.domain.command.instrument import LoadWatchlist


class WatchlistToolBar(QToolBar):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ui = ui
        self._current_name: str = ""
        self._setup_ui()
        self.set_watchlists(self._ui.ctx.svc.watchlist.names())

    def set_watchlists(self, names: Sequence[str]) -> None:
        self._menu.clear()
        self._action_group = QActionGroup(self._menu)
        self._action_group.set_exclusive(True)

        for name in names:
            action = QAction(name, self._menu)
            action.set_checkable(True)
            action.set_checked(name == self._current_name)
            action.triggered.connect(
                lambda _checked=False, target=name: self._on_select(target)
            )
            self._action_group.add_action(action)
            self._menu.add_action(action)

    def set_current(self, name: str) -> None:
        self._current_name = name
        self._selector_btn.set_text(name)

        for action in self._menu.actions():
            action.set_checked(action.text() == name)

    def _setup_ui(self) -> None:
        self.set_movable(False)
        self.set_floatable(False)

        self._menu = QMenu(self)
        self._action_group = QActionGroup(self._menu)
        self._action_group.set_exclusive(True)

        self._selector_btn = QToolButton(self)
        self._selector_btn.set_popup_mode(
            QToolButton.ToolButtonPopupMode.InstantPopup
        )
        self._selector_btn.set_menu(self._menu)

        self.add_widget(self._selector_btn)

    def _on_select(self, name: str) -> None:
        if name == self._current_name:
            return

        self._ui.sink.send_command(LoadWatchlist(name))
