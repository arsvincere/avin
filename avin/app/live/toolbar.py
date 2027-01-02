# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import QSize, Qt, Slot
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QWidget

from avin.app.style.icon import Icon
from avin.app.ui_context import UiContext
from avin.app.widget.kit import Spacer, ToolBar
from avin.app.widget.port.widget import PortWidget


class LiveToolBar(ToolBar):
    def __init__(self, parent: QWidget, ui: UiContext) -> None:
        super().__init__(parent)
        self._ui = ui

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        self.setObjectName("LiveToolBar")
        self.setOrientation(Qt.Orientation.Vertical)
        self.setIconSize(QSize(24, 24))

        self._port_widget = PortWidget(self, self._ui)

        self.port = self._add_toggle(Icon.tool.PORT, "Port")
        self.account = self._add_toggle(Icon.tool.ACCOUNT, "Account")
        self.watchlist = self._add_toggle(Icon.tool.WATCHLIST, "Watchlist")
        self.chart = self._add_toggle(Icon.tool.CHART, "Chart")
        self.tape = self._add_toggle(Icon.tool.TAPE, "Tape")
        self.dom = self._add_toggle(Icon.tool.DOM, "Dom")
        self.scanner = self._add_toggle(Icon.tool.SCANNER, "Scanner")
        self.trader = self._add_toggle(Icon.tool.TRADER, "Trader")
        self.report = self._add_toggle(Icon.tool.REPORT, "Report")
        self.informer = self._add_toggle(Icon.tool.INFORMER, "Informer")
        self.addWidget(Spacer(self))
        self.log = self._add_toggle(Icon.tool.LOG, "Log")
        self.config = self._add_action(Icon.tool.CONFIG, "Config")
        self.shutdown = self._add_action(Icon.tool.SHUTDOWN, "Exit")

    def _connect_signals(self) -> None:
        self.port.triggered.connect(self._on_port_triggered)
        self._port_widget.closed.connect(self._on_port_closed)

    # ── Slot ────────────────────────────────────────────────────────────────

    @Slot()
    def _on_port_triggered(self, checked: bool) -> None:
        if not checked:
            self._port_widget.hide()
            return

        btn = self.widgetForAction(self.port)
        assert btn is not None
        self._port_widget.popup_at(btn)

    @Slot()
    def _on_port_closed(self) -> None:
        self.port.setChecked(False)

    # ── Internal ────────────────────────────────────────────────────────────

    def _add_toggle(self, icon: QIcon, tooltip: str) -> QAction:
        action = QAction(icon, tooltip, self)
        action.setToolTip(tooltip)
        action.setCheckable(True)
        self.addAction(action)

        return action

    def _add_action(self, icon: QIcon, tooltip: str) -> QAction:
        action = QAction(icon, tooltip, self)
        action.setToolTip(tooltip)
        self.addAction(action)

        return action
