# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum


class FootprintKind(enum.StrEnum):
    TIME = "Time"
    VOL = "Vol"
    AMOUNT = "Amount"
    TRADES = "Trades"

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> FootprintKind:
        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown footprint kind '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
