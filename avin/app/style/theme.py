# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec


class Theme(msgspec.Struct, frozen=True):
    name: str

    # Backgrounds
    bg_darkest: str
    bg_darker: str
    bg_dark: str
    bg_base: str
    bg_light: str
    bg_lighter: str
    bg_lightest: str
    bg_hover: str
    bg_selected: str

    # Text
    fg_title: str
    fg_primary: str
    fg_secondary: str
    fg_muted: str

    # Borders
    border_high: str
    border_base: str
    border_dim: str

    # Accents
    accent: str
    accent_hover: str

    # Trading
    bid: str
    ask: str
    buy: str
    sell: str
    bear: str
    bull: str

    # Levels
    # critical: str
    error: str
    warning: str
    info: str
    debug: str

    # Typography
    font_title: str
    font_base: str
    font_mono: str
    font_title_size: str
    font_base_size: str
    font_mono_size: str

    # Metrics
    radius: str
    border_size: str
    border_bold_size: str


KANAGAWA = Theme(
    name="Kanagawa",
    # Backgrounds
    bg_darkest="#16161D",
    bg_darker="#181820",
    bg_dark="#1a1a22",
    bg_base="#1F1F28",
    bg_light="#2A2A37",
    bg_lighter="#363646",
    bg_lightest="#54546D",
    bg_hover="#2D4F67",
    bg_selected="#658594",
    # Text
    fg_title="#F2ECBC",
    fg_primary="#DCD7BA",
    fg_secondary="#C8C093",
    fg_muted="#727169",
    # Borders
    border_high="#c5c9c5",
    border_base="#a6a69c",
    border_dim="#727169",
    # Accents
    accent="#7FB4CA",
    accent_hover="#A3D4D5",
    # Trading
    bid="#87a987",
    ask="#c4746e",
    buy="#98BB6C",
    sell="#FF5D62",
    bull="#76946A",
    bear="#C34043",
    # Levels
    error="#C34043",
    warning="#DCA561",
    info="#76946A",
    debug="#727169",
    # Typography
    font_title="Montserrat",
    font_base="Sans-Serif",
    font_mono="Source Code Pro, Monospace",
    font_title_size="16px",
    font_base_size="12px",
    font_mono_size="12px",
    # Metrics
    radius="2px",
    border_size="1px",
    border_bold_size="2px",
)
