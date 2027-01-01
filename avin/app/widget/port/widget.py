# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import override

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QHideEvent
from PySide6.QtWidgets import (
    QFrame,
    QWidget,
)

from avin.app.ui_context import UiContext
from avin.app.widget.kit import VBoxLayout
from avin.app.widget.port.row import PortRow
from avin.domain.account.venue import Venue
from avin.domain.event.port import PortConnected, PortDisconnected


class PortWidget(QFrame):
    closed = Signal()

    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            parent,
            Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint,
        )
        self._ui = ui
        self._rows: dict[Venue, PortRow] = {}

        self._setup_ui()
        self._subscribe_bus()

    def popup_at(self, anchor: QWidget) -> None:
        self.adjustSize()
        top_left = anchor.mapToGlobal(QPoint(0, 0))
        x = top_left.x() - self.width() - 8
        y = top_left.y()
        self.move(x, y)
        self.show()

    @override
    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        self.closed.emit()

    def _setup_ui(self) -> None:
        self.setObjectName("PortWidget")

        self._layout = VBoxLayout(self)
        for venue in Venue:
            row = PortRow(venue, self._ui, parent=self)
            self._rows[venue] = row
            self._layout.addWidget(row)

    def _subscribe_bus(self) -> None:
        self._ui.bus.subscribe(PortConnected, self._on_port_connected)
        self._ui.bus.subscribe(PortDisconnected, self._on_port_disconnected)

    def _on_port_connected(self, event: PortConnected) -> None:
        self._rows[event.venue].set_connected(True)

    def _on_port_disconnected(self, event: PortDisconnected) -> None:
        self._rows[event.venue].set_connected(False)
