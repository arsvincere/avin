# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class Spacer(QWidget):
    def __init__(self, parent: QWidget | None) -> None:
        super().__init__(parent)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )


class HBoxLayout(QHBoxLayout):
    def __init__(self, parent: QWidget | None) -> None:
        if parent:
            super().__init__(parent)
        else:
            super().__init__()

        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(0)


class VBoxLayout(QVBoxLayout):
    def __init__(self, parent: QWidget | None) -> None:
        if parent:
            super().__init__(parent)
        else:
            super().__init__()

        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(0)


class GridLayout(QGridLayout):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._rows = 0
        self._cols = 0

        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(0)
        self.setHorizontalSpacing(0)
        self.setVerticalSpacing(0)
        self.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)

    def add_row(self, widgets: Sequence[QWidget]) -> None:
        for col, widget in enumerate(widgets):
            self.addWidget(widget, self._rows, col)

        self._rows += 1
        self._cols = max(self._cols, len(widgets))

    def add_row_layout(self, layout: QLayout) -> None:
        self.addLayout(layout, self._rows, 0, 1, -1)
        self._rows += 1

    def add_col(self, widgets: Sequence[QWidget]) -> None:
        for row, widget in enumerate(widgets):
            self.addWidget(widget, row, self._cols)

        self._cols += 1
        self._rows = max(self._rows, len(widgets))

    def add_col_layout(self, layout: QLayout) -> None:
        self.addLayout(layout, 0, self._cols, -1, 1)
        self._cols += 1
