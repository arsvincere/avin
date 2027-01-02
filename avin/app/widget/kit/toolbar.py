# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import (
    QSize,
)
from PySide6.QtWidgets import (
    QToolBar,
    QWidget,
)


class ToolBar(QToolBar):
    def __init__(self, parent: QWidget | None) -> None:
        super().__init__(parent)

        self.setMovable(False)
        self.setFloatable(False)
        self.setIconSize(QSize(16, 16))
