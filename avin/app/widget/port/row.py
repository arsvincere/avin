# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QLabel,
    QWidget,
)

from avin.app.style.icon import Icon
from avin.app.ui_context import UiContext
from avin.app.widget.kit import HBoxLayout, Switch
from avin.domain.account.venue import Venue
from avin.domain.command.port import ConnectPort, DisconnectPort


class PortRow(QWidget):
    def __init__(
        self,
        venue: Venue,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._venue = venue
        self._ui = ui

        self._setup_ui()
        self._connect_signals()

    def set_connected(self, connected: bool) -> None:
        self._switch.blockSignals(True)
        try:
            self._switch.setChecked(connected)
        finally:
            self._switch.blockSignals(False)

        self._switch.setEnabled(True)

    def _setup_ui(self) -> None:
        self._logo = QLabel(self)
        pixmap = _port_icon(self._venue).pixmap(QSize(48, 48))
        self._logo.setPixmap(pixmap)
        self._logo.setFixedSize(48, 32)
        self._switch = Switch(
            width=32,
            height=16,
            checked=False,
            parent=self,
        )

        self._layout = HBoxLayout(self)
        self._layout.setContentsMargins(16, 4, 8, 4)
        self._layout.setSpacing(16)
        self._layout.addWidget(self._logo)
        self._layout.addWidget(self._switch)

    def _connect_signals(self) -> None:
        self._switch.toggled.connect(self._on_toggled)

    def _on_toggled(self, checked: bool) -> None:
        self._switch.setEnabled(False)
        if checked:
            self._ui.sink.send_command(ConnectPort(self._venue))
        else:
            self._ui.sink.send_command(DisconnectPort(self._venue))


def _port_icon(venue: Venue) -> QIcon:
    match venue:
        case Venue.BYBIT:
            return Icon.logo.BYBIT
        case Venue.TBANK:
            return Icon.logo.TBANK
