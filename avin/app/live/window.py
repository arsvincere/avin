# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

import logging

from PySide6.QtCore import QCoreApplication, Qt, Signal
from PySide6.QtWidgets import (
    QDockWidget,
    QLabel,
    QMainWindow,
    QWidget,
)

from avin.app.ui_context import UiContext
from avin.app.widget.account.widget import AccountWidget
from avin.app.widget.watchlist.widget import WatchlistWidget
from avin.core.bus import Bus
from avin.runtime.context import Context
from avin.tool.live import LiveHost

log = logging.getLogger(__name__)


class LiveMainWindow(QMainWindow):
    _wakeup = Signal()

    def __init__(
        self,
        ctx: Context,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._host = LiveHost(ctx)
        self._ui = UiContext(
            ctx=ctx,
            bus=Bus(),
            sink=self._host.inbox,
        )

        self._setup_window()
        self._setup_dock_options()
        self._setup_central_widget()
        self._setup_watchlist_dock()
        self._setup_account_dock()
        self._setup_right_dock()
        self._connect_signals()

        self._host.start(self._wakeup.emit)

    def _setup_window(self) -> None:
        self.set_window_title("AVIN Terminal")
        self.resize(1280, 720)

    def _setup_dock_options(self) -> None:
        options = (
            QMainWindow.DockOption.AllowNestedDocks
            | QMainWindow.DockOption.AllowTabbedDocks
            | QMainWindow.DockOption.AnimatedDocks
        )
        self.set_dock_options(options)

        self.set_corner(
            Qt.Corner.TopLeftCorner,
            Qt.DockWidgetArea.LeftDockWidgetArea,
        )
        self.set_corner(
            Qt.Corner.BottomLeftCorner,
            Qt.DockWidgetArea.LeftDockWidgetArea,
        )
        self.set_corner(
            Qt.Corner.TopRightCorner,
            Qt.DockWidgetArea.RightDockWidgetArea,
        )
        self.set_corner(
            Qt.Corner.BottomRightCorner,
            Qt.DockWidgetArea.RightDockWidgetArea,
        )

    def _setup_central_widget(self) -> None:
        label = QLabel("Hello, AVIN!", parent=self)
        label.set_alignment(Qt.AlignmentFlag.AlignCenter)
        self.set_central_widget(label)

    def _setup_watchlist_dock(self) -> None:
        widget = WatchlistWidget(self._ui, parent=self)
        dock = QDockWidget("Watchlist", parent=self)
        dock.set_object_name("WatchlistDock")
        dock.set_widget(widget)
        self.add_dock_widget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)

    def _setup_account_dock(self) -> None:
        widget = AccountWidget(self._ui, parent=self)
        dock = QDockWidget("Account", parent=self)
        dock.set_object_name("AccountDock")
        dock.set_widget(widget)
        self.add_dock_widget(Qt.DockWidgetArea.BottomDockWidgetArea, dock)

    def _setup_right_dock(self) -> None:
        label = QLabel("Right Panel", parent=self)
        label.set_alignment(Qt.AlignmentFlag.AlignCenter)
        label.set_fixed_width(200)

        dock = QDockWidget("Order Book", parent=self)
        dock.set_object_name("RightDock")
        dock.set_widget(label)
        self.add_dock_widget(Qt.DockWidgetArea.RightDockWidgetArea, dock)

    def _connect_signals(self) -> None:
        app = QCoreApplication.instance()
        assert app is not None
        app.aboutToQuit.connect(self._host.stop)

        self._wakeup.connect(self._on_wakeup)

    def _on_wakeup(self) -> None:
        for event in self._host.outbox.drain_events():
            log.info(event)
            self._ui.bus.publish(event)
