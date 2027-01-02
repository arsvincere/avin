# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QWidget

from avin.app.style.icon import Icon
from avin.app.ui_context import UiContext
from avin.app.widget.chart.timeframe import TimeFramePopup
from avin.app.widget.kit import ToolBar, ToolButton


class ChartToolBar(ToolBar):
    def __init__(self, parent: QWidget, ui: UiContext) -> None:
        super().__init__(parent)
        self._ui = ui

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        self.timeframe_popup = TimeFramePopup(self, self._ui)

        self.search_btn = ToolButton(self, icon=Icon.btn.SEARCH)
        self.timeframe_btn = ToolButton(self, text="D", popup=True)
        self.tape_btn = ToolButton(self, text="Tape", popup=True)
        self.dom_btn = ToolButton(self, text="Dom", popup=True)
        self.waves_btn = ToolButton(self, text="Waves", popup=True)

        self.addWidget(self.search_btn)
        self.addWidget(self.timeframe_btn)
        self.addWidget(self.tape_btn)
        self.addWidget(self.dom_btn)
        self.addWidget(self.waves_btn)

    def _connect_signals(self) -> None:
        self.timeframe_btn.clicked.connect(self._on_timeframe)

    @Slot()
    def _on_timeframe(self) -> None:
        self.timeframe_popup.popup_at(self.timeframe_btn)
