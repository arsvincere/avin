# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import (
    QSize,
)
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QMenu,
    QSizePolicy,
    QToolBar,
    QToolButton,
    QWidget,
)


class ToolBar(QToolBar):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)

        self.setMovable(False)
        self.setFloatable(False)
        self.setIconSize(QSize(16, 16))


class ToolButton(QToolButton):
    def __init__(
        self,
        parent: QWidget,
        text: str | None = None,
        icon: QIcon | None = None,
        popup: bool = False,
        menu: QMenu | None = None,
    ) -> None:
        super().__init__(parent)

        if text is not None:
            self.setText(text)

        if icon is not None:
            self.setIcon(icon)

        if popup:
            self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        if menu is not None:
            self.setMenu(menu)

        self.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Expanding,
        )
