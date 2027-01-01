# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.app.style.manager import ThemeManager
from avin.core.bus import Bus
from avin.domain.command.protocol import CommandSink
from avin.runtime.context import Context


class UiContext(msgspec.Struct):
    ctx: Context
    bus: Bus
    sink: CommandSink
    theme_manager: ThemeManager
