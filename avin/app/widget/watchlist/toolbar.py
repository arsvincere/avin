# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtWidgets import (
    QWidget,
)

from avin.app.style.icon import Icon
from avin.app.ui_context import UiContext
from avin.app.widget.kit import Action, Menu, Spacer, ToolBar, ToolButton
from avin.domain.command.asset import LoadWatchlist


class WatchlistToolBar(ToolBar):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ui = ui
        self._current_name: str = "--"
        self._setup_ui()
        self._connect_signals()

    def set_watchlists(self, names: Sequence[str]) -> None:
        self._menu.clear()

        for name in names:
            action = Action(text=name, parent=self._menu)
            action.setChecked(name == self._current_name)
            self._menu.addAction(action)

    def set_current(self, name: str) -> None:
        self._current_name = name
        self._selector_btn.setText(name)

        for action in self._menu.actions():
            action.setChecked(action.text() == name)

    def _setup_ui(self) -> None:
        self._menu = Menu(self)
        self._selector_btn = ToolButton(
            popup=True,
            menu=self._menu,
            parent=self,
        )
        self._add_btn = ToolButton(icon=Icon.btn.ADD, parent=self)
        self._more_btn = ToolButton(icon=Icon.btn.MORE, parent=self)

        self.addWidget(self._selector_btn)
        self.addWidget(Spacer())
        self.addWidget(self._add_btn)
        self.addWidget(self._more_btn)

    def _connect_signals(self) -> None:
        self._menu.triggered.connect(self._on_action_triggered)

    def _on_action_triggered(self, action: Action) -> None:
        name = action.text()
        if name == self._current_name:
            return

        self._ui.sink.send_command(LoadWatchlist(name))
