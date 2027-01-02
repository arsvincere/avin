# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QMenu,
    QWidget,
)


class Menu(QMenu):
    def __init__(self, parent: QWidget | None) -> None:
        super().__init__(parent)


class Action(QAction):
    def __init__(
        self,
        parent: QWidget | None,
        text: str | None,
        checkable: bool = True,
    ) -> None:
        super().__init__(parent)

        if text is not None:
            self.setText(text)
