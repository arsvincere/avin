# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import override

import msgspec

from avin.domain.time.time import Time
from avin.indicator.waves.extremum_kind import ExtremumKind
from avin.indicator.waves.rank import Rank


class Extr(msgspec.Struct, frozen=True):
    t: Time
    rank: Rank
    kind: ExtremumKind
    price: float
    idx: int = 0

    @override
    def __str__(self) -> str:
        return f"Extremum {self.t} {self.rank} {self.kind} {self.price}"

    @property
    def ts(self) -> int:
        return self.t.ts

    @property
    def is_min(self) -> bool:
        return self.kind is ExtremumKind.MIN

    @property
    def is_max(self) -> bool:
        return self.kind is ExtremumKind.MAX

    @property
    def is_r0(self) -> bool:
        return self.rank is Rank.R0

    @property
    def is_r1(self) -> bool:
        return self.rank is Rank.R1

    @property
    def is_r2(self) -> bool:
        return self.rank is Rank.R2

    @property
    def is_r3(self) -> bool:
        return self.rank is Rank.R3

    @property
    def is_r4(self) -> bool:
        return self.rank is Rank.R4

    def with_rank(self, rank: Rank) -> Extr:
        return Extr(
            t=self.t,
            rank=rank,
            kind=self.kind,
            price=self.price,
            idx=self.idx,
        )
