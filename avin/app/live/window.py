# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import override

import PySide6QtAds as QtAds
from PySide6.QtCore import QCoreApplication, Qt, Signal, Slot
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QWidget,
)

from avin.app.live.layout import WindowLayout
from avin.app.live.toolbar import LiveToolBar
from avin.app.style.manager import ThemeManager
from avin.app.style.theme import KANAGAWA
from avin.app.ui_context import UiContext
from avin.app.widget.account.widget import AccountWidget
from avin.app.widget.kit import DockManager
from avin.app.widget.kit.dock import Dock
from avin.app.widget.status.widget import StatusBar
from avin.app.widget.watchlist.widget import WatchlistWidget
from avin.core.bus import Bus
from avin.platform.live import LiveNode
from avin.runtime.context import Context


class LiveMainWindow(QMainWindow):
    _wakeup = Signal()

    def __init__(
        self,
        ctx: Context,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._node = LiveNode(ctx)
        self._ui = UiContext(
            ctx=ctx,
            bus=Bus(),
            sink=self._node,
            theme_manager=ThemeManager.init(KANAGAWA),
        )
        self._node.start(self._wakeup.emit)
        self._wakeup.connect(self._on_wakeup)  # need connect before widgets

        try:
            self._setup_window()
            self._setup_toolbar()
            self._setup_statusbar()
            self._setup_dock_manager()
            self._setup_central_widget()
            self._setup_watchlist_dock()
            self._setup_right_dock()
            self._setup_account_dock()
            self._connect_signals()
            self._restore_layout()
        except Exception:
            self._node.stop()
            raise

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        WindowLayout.save(
            self._ui.ctx.wsp.dirs.live,
            self,
            self._dock_manager,
        )
        super().closeEvent(event)

    # ── Setup ───────────────────────────────────────────────────────────────

    def _setup_window(self) -> None:
        self.setWindowTitle("AVIN Live")

    def _setup_toolbar(self) -> None:
        self._toolbar = LiveToolBar(self, self._ui)
        self.addToolBar(Qt.ToolBarArea.RightToolBarArea, self._toolbar)
        self._toolbar.shutdown.triggered.connect(self.close)

    def _setup_statusbar(self) -> None:
        self._statusbar = StatusBar(self, self._ui)
        self.setStatusBar(self._statusbar)

    def _setup_dock_manager(self) -> None:
        self._dock_manager = DockManager(self)

    def _setup_central_widget(self) -> None:
        label = QLabel("Hello, AVIN!", parent=self)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        dock = Dock(self, "Chart", label)
        self._dock_manager.setCentralWidget(dock)  # type: ignore

    def _setup_watchlist_dock(self) -> None:
        widget = WatchlistWidget(self, self._ui)
        dock = Dock(self, "Watchlist", widget)
        self._dock_manager.addDockWidget(_LEFT, dock)  # type: ignore

    def _setup_account_dock(self) -> None:
        widget = AccountWidget(self, self._ui)
        dock = Dock(self, "Account", widget)
        self._dock_manager.addDockWidget(_BOTTOM, dock)  # type: ignore

    def _setup_right_dock(self) -> None:
        label = QLabel("Right Panel", parent=self)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        dock = Dock(self, "Order Book", label)
        self._dock_manager.addDockWidget(_RIGHT, dock)  # type: ignore

    def _connect_signals(self) -> None:
        app = QCoreApplication.instance()
        assert app is not None
        app.aboutToQuit.connect(self._node.stop)

    def _restore_layout(self) -> None:
        restored = WindowLayout.restore(
            self._ui.ctx.wsp.dirs.live,
            self,
            self._dock_manager,
        )
        if not restored:
            self.showMaximized()

    # ── Slot ────────────────────────────────────────────────────────────────

    @Slot()
    def _on_wakeup(self) -> None:
        for event in self._node.drain_events():
            self._ui.bus.publish(event)


_LEFT = QtAds.DockWidgetArea.LeftDockWidgetArea
_RIGHT = QtAds.DockWidgetArea.RightDockWidgetArea
_BOTTOM = QtAds.DockWidgetArea.BottomDockWidgetArea
