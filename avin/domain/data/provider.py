# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum


class Provider(enum.StrEnum):
    BYBIT = "Bybit"
    TBANK = "T-Bank"
    MOEXALGO = "MOEXALGO"

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> Provider:
        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown DataProvider '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
