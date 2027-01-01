# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import final

from avin.app.style._lazy import (
    BtnIcons,
    FileIcons,
    LogoIcons,
    ToolIcons,
)


@final
class Icon:
    btn = BtnIcons()
    file = FileIcons()
    tool = ToolIcons()
    logo = LogoIcons()
