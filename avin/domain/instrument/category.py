# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum


class Category(enum.StrEnum):
    INDEX = "Index"
    SHARE = "Share"
    FUTURE = "Future"
    BOND = "Bond"
    OPTION = "Option"
    ETF = "ETF"
    CURRENCY = "Currency"

    SPOT = "Spot"
    PERPETUAL = "Perpetual"

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> Category:
        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown category '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
