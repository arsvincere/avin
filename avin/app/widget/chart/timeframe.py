# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.app.ui_context import UiContext
from avin.app.widget.kit import Widget


class TimeframeWidget(Widget):
    def __init__(self, parent: Widget, ui: UiContext) -> None:
        super().__init__(parent)
