# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import uuid

import msgspec


class Id(msgspec.Struct, frozen=True):
    value: uuid.UUID

    def __str__(self) -> str:
        return str(self.value)

    @classmethod
    def new(cls) -> Id:
        return cls(uuid.uuid4())

    @classmethod
    def from_str(cls, s: str) -> Id:
        return cls(uuid.UUID(s.strip()))
