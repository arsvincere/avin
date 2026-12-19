# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QToolBar, QWidget

from avin.app.style.icon import Icon
from avin.app.widget.kit import Spacer


class LiveToolBar(QToolBar):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Live ToolBar", parent)

        self.setObjectName("LiveToolBar")
        self.setOrientation(Qt.Orientation.Vertical)
        self.setMovable(False)
        self.setFloatable(False)
        self.setIconSize(QSize(24, 24))

        self.venue = self._add_toggle(Icon.tool.VENUE, "Venue")
        self.account = self._add_toggle(Icon.tool.ACCOUNT, "Account")
        self.watchlist = self._add_toggle(Icon.tool.WATCHLIST, "Watchlist")
        self.chart = self._add_toggle(Icon.tool.CHART, "Chart")
        self.tape = self._add_toggle(Icon.tool.TAPE, "Tape")
        self.dom = self._add_toggle(Icon.tool.DOM, "Dom")
        self.scanner = self._add_toggle(Icon.tool.SCANNER, "Scanner")
        self.trader = self._add_toggle(Icon.tool.TRADER, "Trader")
        self.report = self._add_toggle(Icon.tool.REPORT, "Report")
        self.informer = self._add_toggle(Icon.tool.INFORMER, "Informer")

        self.addWidget(Spacer())

        self.config = self._add_toggle(Icon.tool.LOG, "Console")
        self.config = self._add_action(Icon.tool.CONFIG, "Settings")
        self.shutdown = self._add_action(Icon.tool.SHUTDOWN, "Exit")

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
