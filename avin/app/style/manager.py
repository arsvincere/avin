# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from pathlib import Path
from string import Template

import msgspec

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from avin.app.style.theme import Theme

_QSS_DIR = Path(__file__).resolve().parent / "qss"


class StyleManager:
    def __init__(self, theme: Theme) -> None:
        self._theme = theme

    @property
    def theme(self) -> Theme:
        return self._theme

    def apply(self, app: QApplication) -> None:
        self._apply_palette(app)
        qss = self._compile_qss()
        app.set_style_sheet(qss)

    def _compile_qss(self) -> str:
        tokens = msgspec.structs.asdict(self._theme)
        parts: list[str] = []

        for path in sorted(_QSS_DIR.glob("*.qss")):
            raw = path.read_text(encoding="utf-8")
            parts.append(Template(raw).substitute(tokens))

        return "\n".join(parts)

    def _apply_palette(self, app: QApplication) -> None:
        t = self._theme
        palette = QPalette()

        palette.set_color(QPalette.ColorRole.Window, QColor(t.bg_base))
        palette.set_color(
            QPalette.ColorRole.WindowText, QColor(t.text_primary)
        )
        palette.set_color(QPalette.ColorRole.Base, QColor(t.bg_panel))
        palette.set_color(QPalette.ColorRole.AlternateBase, QColor(t.bg_base))
        palette.set_color(QPalette.ColorRole.Text, QColor(t.text_primary))
        palette.set_color(QPalette.ColorRole.Button, QColor(t.bg_elevated))
        palette.set_color(
            QPalette.ColorRole.ButtonText, QColor(t.text_primary)
        )
        palette.set_color(QPalette.ColorRole.Highlight, QColor(t.accent))
        palette.set_color(
            QPalette.ColorRole.HighlightedText, QColor(t.text_primary)
        )

        app.set_palette(palette)
