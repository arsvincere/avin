# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

import msgspec


class Theme(msgspec.Struct, frozen=True):
    name: str

    # Backgrounds
    bg_base: str
    bg_panel: str
    bg_elevated: str
    bg_hover: str
    bg_selected: str

    # Borders
    border_subtle: str
    border_strong: str

    # Text
    text_primary: str
    text_secondary: str
    text_muted: str

    # Accents & Trading
    accent: str
    accent_hover: str
    bid: str
    ask: str
    warning: str

    # Typography & Metrics
    font_ui: str
    font_mono: str
    font_size: int
    radius: int


DARK_THEME = Theme(
    name="Dark",
    bg_base="#121417",
    bg_panel="#181b20",
    bg_elevated="#20242b",
    bg_hover="#282d36",
    bg_selected="#2d3542",
    border_subtle="#252932",
    border_strong="#363c48",
    text_primary="#e6e9ef",
    text_secondary="#9aa3b2",
    text_muted="#636c7e",
    accent="#3b82f6",
    accent_hover="#2563eb",
    bid="#22c55e",
    ask="#ef4444",
    warning="#f59e0b",
    font_ui="Inter, Segoe UI, Sans-Serif",
    font_mono="JetBrains Mono, Monospace",
    font_size=13,
    radius=4,
)
