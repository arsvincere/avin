# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
from typing import override

import PySide6QtAds as QtAds
from PySide6.QtCore import QCoreApplication, Qt, Signal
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
from avin.app.widget.port.widget import PortWidget
from avin.app.widget.watchlist.widget import WatchlistWidget
from avin.core.bus import Bus
from avin.platform.live import LiveNode
from avin.runtime.context import Context

log = logging.getLogger(__name__)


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
            sink=self._node.inbox,
            theme_manager=ThemeManager.init(KANAGAWA),
        )
        self._node.start(self._wakeup.emit)
        self._wakeup.connect(self._on_wakeup)  # need connect before widgets

        try:
            self._setup_window()
            self._setup_toolbar()
            self._setup_dock_manager()
            self._setup_central_widget()
            self._setup_watchlist_dock()
            self._setup_account_dock()
            self._setup_right_dock()
            self._setup_port_widget()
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

    def _setup_window(self) -> None:
        self.setWindowTitle("AVIN Live")

    def _setup_toolbar(self) -> None:
        self._toolbar = LiveToolBar(self)
        self.addToolBar(Qt.ToolBarArea.RightToolBarArea, self._toolbar)
        self._toolbar.shutdown.triggered.connect(self.close)

    def _setup_dock_manager(self) -> None:
        # Включает живую перерисовку виджетов прямо во время перетаскивания
        # сплиттера между панелями
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.OpaqueSplitterResize, True
        )
        # Отслеживает, в какой именно док-панели сейчас находится фокус ввода
        # QApplication.focusWidget(), и помечает её активной
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.FocusHighlighting, True
        )
        # Убирает кнопку закрытия [X] с активной вкладки
        # (закрытие остаётся доступным через контекстное меню вкладки)
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.ActiveTabHasCloseButton, False
        )
        # Убирает кнопку закрытия области [X] из заголовка дока
        # (закрытие остаётся доступным через контекстное меню вкладки)
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.DockAreaHasCloseButton, False
        )
        # Убирает кнопку открепления (undock) из заголовка дока
        # (открепить панель можно перетаскиванием или через контекстное меню)
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.DockAreaHasUndockButton, False
        )
        # Убирает выпадающую стрелку списка вкладок (▼) из заголовка дока
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.DockAreaHasTabsMenuButton, False
        )
        # Включает механизм автоскрытия панелей (pin/unpin к краям окна,
        # как в IDE/VS Code), но без добавления кнопки-булавки в заголовок
        QtAds.CDockManager.setAutoHideConfigFlags(  # type: ignore
            QtAds.CDockManager.eAutoHideFlag.AutoHideFeatureEnabled
        )

        self._dock_manager = QtAds.CDockManager(self)
        self._dock_manager.setStyleSheet("")  # type: ignore

    def _setup_central_widget(self) -> None:
        label = QLabel("Hello, AVIN!", parent=self)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        dock = QtAds.CDockWidget("Chart", self)
        dock.setObjectName("ChartDock")
        dock.setWidget(label)  # type: ignore
        self._dock_manager.setCentralWidget(dock)  # type: ignore

    def _setup_watchlist_dock(self) -> None:
        widget = WatchlistWidget(self._ui, parent=self)
        dock = self._create_dock("Watchlist", widget)
        self._dock_manager.addDockWidget(  # type: ignore
            QtAds.DockWidgetArea.LeftDockWidgetArea, dock
        )

    def _setup_account_dock(self) -> None:
        widget = AccountWidget(self._ui, parent=self)
        dock = self._create_dock("Account", widget)
        self._dock_manager.addDockWidget(  # type: ignore
            QtAds.DockWidgetArea.BottomDockWidgetArea, dock
        )

    def _setup_right_dock(self) -> None:
        label = QLabel("Right Panel", parent=self)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        dock = QtAds.CDockWidget("Order Book", self)
        dock.setObjectName("RightDock")
        dock.setWidget(label)  # type: ignore
        self._dock_manager.addDockWidget(  # type: ignore
            QtAds.DockWidgetArea.RightDockWidgetArea, dock
        )

    def _setup_port_widget(self) -> None:
        self._port_widget = PortWidget(self._ui, parent=self)
        self._toolbar.port.triggered.connect(self._on_port_triggered)
        self._port_widget.closed.connect(self._on_port_closed)

    def _on_port_triggered(self, checked: bool) -> None:
        if not checked:
            self._port_widget.hide()
            return

        btn = self._toolbar.widgetForAction(self._toolbar.port)
        assert btn is not None
        self._port_widget.popup_at(btn)

    def _on_port_closed(self) -> None:
        self._toolbar.port.setChecked(False)

    def _create_dock(
        self,
        title: str,
        widget: QWidget,
        closable: bool = False,
    ) -> QtAds.CDockWidget:
        dock = QtAds.CDockWidget(title, self)
        dock.setObjectName(f"{title}Dock")
        dock.setWidget(widget)  # type: ignore
        if closable:
            dock.setFeature(_DELETE_ON_CLOSE, True)  # type: ignore

        return dock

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

    def _on_wakeup(self) -> None:
        for event in self._node.outbox.drain_events():
            self._ui.bus.publish(event)


_DELETE_ON_CLOSE = QtAds.CDockWidget.DockWidgetFeature.DockWidgetDeleteOnClose
