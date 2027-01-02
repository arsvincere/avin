# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTreeWidget,
    QWidget,
)


class TreeWidget(QTreeWidget):
    def __init__(self, parent: QWidget | None) -> None:
        super().__init__(parent)

        self.setRootIsDecorated(False)
        self.setSortingEnabled(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        header = self.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        columns = header.count()
        for col in range(1, columns):
            header.setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )
