# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import re
from pathlib import Path
from typing import ClassVar

import msgspec
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from avin.app.style.theme import Theme


class ThemeManager:
    _instance: ClassVar[ThemeManager | None] = None

    def __init__(self, theme: Theme) -> None:
        self._theme = theme
        self._tokens = _build_tokens(theme)

    @property
    def theme(self) -> Theme:
        return self._theme

    def set_theme(self, theme: Theme) -> None:
        app = QApplication.instance()
        assert isinstance(app, QApplication)

        self._theme = theme
        self._tokens = _build_tokens(theme)
        self._apply(app)

    @classmethod
    def current(cls) -> ThemeManager:
        if cls._instance is None:
            raise RuntimeError("ThemeManager is not initialized")
        return cls._instance

    @classmethod
    def init(cls, theme: Theme) -> ThemeManager:
        app = QApplication.instance()
        assert isinstance(app, QApplication)

        manager = cls(theme)
        cls._instance = manager
        manager._apply(app)
        return manager

    def _apply(self, app: QApplication) -> None:
        self._apply_palette(app)
        qss = self._compile_qss()
        app.setStyleSheet(qss)

    def _apply_palette(self, app: QApplication) -> None:
        t = self._theme
        p = QPalette()

        p.setColor(QPalette.ColorRole.Window, QColor(t.bg_base))
        p.setColor(QPalette.ColorRole.WindowText, QColor(t.fg_primary))
        p.setColor(QPalette.ColorRole.Base, QColor(t.bg_lighter))
        p.setColor(QPalette.ColorRole.AlternateBase, QColor(t.bg_base))
        p.setColor(QPalette.ColorRole.Text, QColor(t.fg_primary))
        p.setColor(QPalette.ColorRole.Button, QColor(t.bg_lightest))
        p.setColor(QPalette.ColorRole.ButtonText, QColor(t.fg_primary))
        p.setColor(QPalette.ColorRole.Highlight, QColor(t.accent))
        p.setColor(QPalette.ColorRole.HighlightedText, QColor(t.fg_primary))

        app.setPalette(p)

    def _compile_qss(self) -> str:
        parts: list[str] = []

        for name in _QSS_FILES:
            path = _QSS_DIR / name
            if not path.is_file():
                raise FileNotFoundError(f"QSS file not found: {path}")
            raw = path.read_text(encoding="utf-8")
            parts.append(_VAR_RE.sub(self._replace_var, raw))

        return "\n\n".join(parts)

    def _replace_var(self, match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in self._tokens:
            raise KeyError(f"Unknown theme token: --{key}")
        return self._tokens[key]


def _build_tokens(theme: Theme) -> dict[str, str]:
    return {
        key.replace("_", "-"): str(val)
        for key, val in msgspec.structs.asdict(theme).items()
    }


_QSS_DIR = Path(__file__).resolve().parent.parent / "_res" / "qss"
_VAR_RE = re.compile(r"var\(--([a-z0-9-]+)\)")
_QSS_FILES: tuple[str, ...] = (
    "base.qss",
    "view.qss",
    "control.qss",
    "tab.qss",
    "dock.qss",
    "avin.qss",
)
