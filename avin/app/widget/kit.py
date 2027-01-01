# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
)
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QMenu,
    QSizePolicy,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from avin.app.style.manager import ThemeManager


class Spacer(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )


class HBoxLayout(QHBoxLayout):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)

        self.setContentsMargins(0, 0, 0, 0)


class VBoxLayout(QVBoxLayout):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)

        self.setContentsMargins(0, 0, 0, 0)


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


class Switch(QCheckBox):
    def __init__(
        self,
        width: int = 32,
        height: int = 16,
        checked: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._width = width
        self._height = height
        self._offset = 1.0 if checked else 0.0

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed,
        )

        self._anim = QPropertyAnimation(self, b"offset", self)
        self._anim.setDuration(256)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.setChecked(checked)
        self.toggled.connect(self._animate)

    def sizeHint(self) -> QSize:
        return QSize(self._width, self._height)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)

        track_color, thumb_color = self._resolve_colors()

        w = float(self.width())
        h = float(self.height())
        radius = h / 2.0

        painter.setBrush(track_color)
        painter.drawRoundedRect(QRectF(0.0, 0.0, w, h), radius, radius)

        margin = 2.0
        thumb_d = h - margin * 2.0
        travel = w - thumb_d - margin * 2.0
        thumb_x = margin + travel * self._offset

        painter.setBrush(thumb_color)
        painter.drawEllipse(QRectF(thumb_x, margin, thumb_d, thumb_d))
        painter.end()

    def _get_offset(self) -> float:
        return self._offset

    def _set_offset(self, value: float) -> None:
        self._offset = value
        self.update()

    def _animate(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._offset)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def _resolve_colors(self) -> tuple[QColor, QColor]:
        theme = ThemeManager.current().theme
        if not self.isEnabled():
            return QColor(theme.bg_lighter), QColor(theme.fg_muted)

        if self.isChecked():
            track = theme.accent_hover if self.underMouse() else theme.accent
            return QColor(track), QColor(theme.bg_darkest)

        track = theme.bg_selected if self.underMouse() else theme.bg_lightest
        return QColor(track), QColor(theme.fg_primary)

    offset = Property(float, _get_offset, _set_offset)
