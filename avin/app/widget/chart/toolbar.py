# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtWidgets import QWidget

from avin.app.style.icon import Icon
from avin.app.widget.kit import ToolBar, ToolButton


class ChartToolBar(ToolBar):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)

        self._setup_ui()

    def _setup_ui(self) -> None:
        self.search = ToolButton(self, icon=Icon.btn.SEARCH)
        self.timeframe = ToolButton(self, text="D", popup=True)
        self.tape = ToolButton(self, text="Tape", popup=True)
        self.dom = ToolButton(self, text="Dom", popup=True)
        self.waves = ToolButton(self, text="Waves", popup=True)

        self.addWidget(self.search)
        self.addWidget(self.timeframe)
        self.addWidget(self.tape)
        self.addWidget(self.dom)
        self.addWidget(self.waves)
