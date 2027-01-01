# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import QSize
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QMenu,
    QSizePolicy,
    QToolBar,
    QToolButton,
    QWidget,
)


class Spacer(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )


class ToolBar(QToolBar):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.setMovable(False)
        self.setFloatable(False)
        self.setIconSize(QSize(16, 16))


class ToolButton(QToolButton):
    def __init__(
        self,
        icon: QIcon | None = None,
        popup: bool = False,
        menu: QMenu | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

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


class Menu(QMenu):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)


class Action(QAction):
    def __init__(
        self,
        text: str | None,
        checkable: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        if text is not None:
            self.setText(text)
