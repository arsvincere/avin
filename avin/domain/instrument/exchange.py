# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum

from avin.domain.data.provider import Provider
from avin.domain.market.venue import Venue


class Exchange(enum.StrEnum):
    BYBIT = "Bybit"
    MOEX = "MOEX"

    def key(self) -> str:
        return self.name.lower()

    def provider(self) -> Provider | None:
        match self:
            case Exchange.BYBIT:
                return Provider.BYBIT
            case Exchange.MOEX:
                return None

    def venue(self) -> Venue | None:
        match self:
            case Exchange.BYBIT:
                return Venue.BYBIT
            case Exchange.MOEX:
                return None

    @classmethod
    def from_key(cls, key: str) -> Exchange:
        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown exchange '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
