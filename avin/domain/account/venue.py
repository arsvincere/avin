# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum

from avin.domain.data.provider import Provider


class Venue(enum.StrEnum):
    BYBIT = "Bybit"
    TBANK = "T-Bank"

    @property
    def provider(self) -> Provider:
        match self:
            case Venue.BYBIT:
                return Provider.BYBIT
            case Venue.TBANK:
                return Provider.TBANK

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> Venue:
        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown venue '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
