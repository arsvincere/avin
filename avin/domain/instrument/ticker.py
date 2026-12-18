# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import re

import msgspec


class Ticker(msgspec.Struct, frozen=True):
    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip().upper()
        if not normalized:
            raise ValueError("Ticker cannot be empty")

        if not _TICKER_PATTERN.match(normalized):
            raise ValueError(
                f"Invalid ticker '{self.value}'. "
                "Allowed characters: A-Z, 0-9, '.', '-', '_'"
            )

        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value

    def key(self) -> str:
        return self.value.lower()

    @classmethod
    def from_key(cls, key: str) -> Ticker:
        return cls(key)


_TICKER_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9._-]*$")
