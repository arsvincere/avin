# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QMenu,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QWidget,
)


class ToolButton(QToolButton):
    def __init__(
        self,
        parent: QWidget | None,
        text: str | None = None,
        icon: QIcon | None = None,
        size: tuple[int, int] | None = None,
        popup: bool = False,
        menu: QMenu | None = None,
        checkable: bool = False,
    ) -> None:
        super().__init__(parent)

        if text is not None:
            self.setText(text)
        if icon is not None:
            self.setIcon(icon)
        if popup:
            self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        if size:
            self.setFixedSize(size[0], size[1])
            self.setIconSize(QSize(size[0], size[1]))
        if menu is not None:
            self.setMenu(menu)
        self.setCheckable(checkable)

        self.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Expanding,
        )
        if text is not None and icon is not None:
            self.setToolButtonStyle(
                Qt.ToolButtonStyle.ToolButtonTextBesideIcon
            )


class PushButton(QPushButton):
    def __init__(
        self,
        parent: QWidget | None,
        text: str | None = None,
        icon: QIcon | None = None,
    ) -> None:
        super().__init__(parent)

        if text is not None:
            self.setText(text)

        if icon is not None:
            self.setIcon(icon)
