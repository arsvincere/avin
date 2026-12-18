# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

import sys

import click

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from PySide6.QtWidgets import QApplication

from avin.app.live.window import LiveMainWindow
from avin.app.style.manager import StyleManager
from avin.app.style.theme import DARK_THEME
from avin.runtime.context import Context


@click.command("live")
@click.pass_obj
def live(ctx: Context) -> None:
    """Launch AVIN Live."""

    app = QApplication(sys.argv)
    app.set_application_name("AVIN Live")
    app.set_organization_name("AVIN")

    StyleManager(DARK_THEME).apply(app)

    window = LiveMainWindow(ctx)
    window.show()

    sys.exit(app.exec())
