# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QButtonGroup, QWidget

from avin.app.ui_context import UiContext
from avin.app.widget.kit import (
    GridLayout,
    HBoxLayout,
    Popup,
    ToolButton,
)


class TimeframePopup(Popup):
    def __init__(self, parent: QWidget, ui: UiContext) -> None:
        super().__init__(parent)
        self._ui = ui

        self._setup_ui()

    def popup_at(self, anchor: QWidget) -> None:
        self.adjustSize()
        bottom_left = anchor.mapToGlobal(QPoint(0, anchor.height()))
        self.move(bottom_left)
        self.show()

    # ── Setup ───────────────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        self.setObjectName("TimeframePopup")

        group = QButtonGroup(self, exclusive=True)
        first_box = HBoxLayout(None)
        first_tfs = self._ui.ctx.wsp.gui.chart.timeframes
        for tf in first_tfs:
            btn = ToolButton(
                self, text=str(tf), size=(32, 32), checkable=True
            )
            first_box.addWidget(btn)
            group.addButton(btn)
        first_box.addStretch(1)

        second_box = HBoxLayout(None)
        second_tfs = self._ui.ctx.wsp.gui.chart.secondary_timeframes
        for tf in second_tfs:
            btn = ToolButton(
                self, text=str(tf), size=(32, 32), checkable=True
            )
            second_box.addWidget(btn)
        second_box.addStretch(1)

        self._layout = GridLayout(self)
        self._layout.add_row_layout(first_box)
        self._layout.add_row_layout(second_box)
