# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pyqtgraph as pg
from PySide6.QtWidgets import QWidget

from avin.app.style.manager import ThemeManager


class ChartView(pg.GraphicsLayoutWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)  # type: ignore
        self._setup_ui()

    def _setup_ui(self) -> None:
        theme = ThemeManager.current().theme
        self.setBackground(theme.bg_darkest)  # type: ignore
        self.ci.setContentsMargins(0, 0, 0, 0)  # type: ignore
        self.ci.setSpacing(0)  # type: ignore

        self._main_plot = self.addPlot(row=0, col=0)  # type: ignore
        self._main_plot.showAxis("right")  # type: ignore
        self._main_plot.hideAxis("left")  # type: ignore
        self._main_plot.showGrid(x=True, y=True, alpha=0.15)  # type: ignore
        self._main_plot.setMenuEnabled(False)  # type: ignore
