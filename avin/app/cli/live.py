# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import sys

import click
from PySide6.QtWidgets import QApplication

from avin.app.live.window import LiveMainWindow
from avin.app.style.manager import ThemeManager
from avin.app.style.theme import KANAGAWA
from avin.runtime.context import Context


@click.command("live")
@click.pass_obj
def live(ctx: Context) -> None:
    """Launch AVIN Live."""

    app = QApplication(sys.argv)
    app.setApplicationName("AVIN Live")
    app.setOrganizationName("AVIN")

    ThemeManager(KANAGAWA).apply(app)

    window = LiveMainWindow(ctx)
    window.show()

    sys.exit(app.exec())
