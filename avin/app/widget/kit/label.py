# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget


class Title(QLabel):
    def __init__(
        self,
        parent: QWidget | None,
        text: str | None = None,
        size: QSize | None = None,
    ):
        super().__init__(parent)

        if text:
            self.setText(text)

        self.setObjectName("Title")
        self.setContentsMargins(0, 0, 0, 0)
        self.setAlignment(
            Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter
        )
        self.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred
        )


class Text(QLabel):
    def __init__(
        self,
        parent: QWidget | None,
        text: str | None = None,
        size: QSize | None = None,
    ):
        super().__init__(parent)

        if text:
            self.setText(text)
        if size:
            self.setFixedSize(size)

        self.setObjectName("Text")
        self.setContentsMargins(0, 0, 0, 0)
        self.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred
        )


class TextMono(QLabel):
    def __init__(
        self,
        parent: QWidget | None,
        text: str | None = None,
        size: QSize | None = None,
    ):
        super().__init__(parent)

        if text:
            self.setText(text)
        if size:
            self.setFixedSize(size)

        self.setObjectName("TextMono")
        self.setContentsMargins(0, 0, 0, 0)
        self.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred
        )


class TextMuted(QLabel):
    def __init__(
        self,
        parent: QWidget | None,
        text: str | None = None,
        size: QSize | None = None,
        padding: int | None = None,
    ):
        super().__init__(parent)

        if text:
            self.setText(text)
        if size:
            self.setFixedSize(size)

        self.setObjectName("TextMuted")
        self.setContentsMargins(0, 0, 0, 0)
        self.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred
        )
