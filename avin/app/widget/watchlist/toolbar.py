# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QMenu, QToolBar, QToolButton, QWidget

from avin.app.style.icon import Icon
from avin.app.ui_context import UiContext
from avin.app.widget.kit import Spacer
from avin.domain.command.instrument import LoadWatchlist


class WatchlistToolBar(QToolBar):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ui = ui
        self._current_name: str = "--"
        self._setup_ui()

    def set_watchlists(self, names: Sequence[str]) -> None:
        self._menu.clear()
        self._action_group = QActionGroup(self._menu)
        self._action_group.setExclusive(True)

        for name in names:
            action = QAction(name, self._menu)
            action.setCheckable(True)
            action.setChecked(name == self._current_name)
            action.triggered.connect(
                lambda _checked=False, target=name: self._on_select(target)
            )
            self._action_group.addAction(action)
            self._menu.addAction(action)

    def set_current(self, name: str) -> None:
        self._current_name = name
        self._selector_btn.setText(name)

        for action in self._menu.actions():
            action.setChecked(action.text() == name)

    def _setup_ui(self) -> None:
        self.setMovable(False)
        self.setFloatable(False)

        self._menu = QMenu(self)
        self._action_group = QActionGroup(self._menu)
        self._action_group.setExclusive(True)
        self._selector_btn = QToolButton(self)
        self._selector_btn.setPopupMode(_INSTANT_POPUP)
        self._selector_btn.setMenu(self._menu)

        self._add_btn = QToolButton(self)
        self._add_btn.setIcon(Icon.btn.ADD)

        self._more_btn = QToolButton(self)
        self._more_btn.setIcon(Icon.btn.MORE)

        self.addWidget(self._selector_btn)
        self.addWidget(Spacer())
        self.addWidget(self._add_btn)
        self.addWidget(self._more_btn)

    def _on_select(self, name: str) -> None:
        if name == self._current_name:
            return

        self._ui.sink.send_command(LoadWatchlist(name))


_INSTANT_POPUP = QToolButton.ToolButtonPopupMode.InstantPopup
