# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.footprint.kind import FootprintKind


class FootprintSpec(msgspec.Struct, frozen=True):
    kind: FootprintKind
    tf: TimeFrame | None = None
    step: float | None = None

    def __post_init__(self) -> None:
        if self.kind is FootprintKind.TIME:
            if self.tf is None or self.step is not None:
                raise ValueError(
                    "TIME footprint requires 'tf' and forbids 'step'"
                )
            return

        if self.tf is not None or self.step is None or self.step <= 0.0:
            raise ValueError(
                f"{self.kind} footprint requires 'step' > 0 and forbids 'tf'"
            )

    def __str__(self) -> str:
        if self.kind is FootprintKind.TIME:
            return f"Time({self.tf})"

        return f"{self.kind}({self.step})"

    @classmethod
    def time(cls, tf: TimeFrame) -> FootprintSpec:
        return cls(kind=FootprintKind.TIME, tf=tf)

    @classmethod
    def vol(cls, step: float) -> FootprintSpec:
        return cls(kind=FootprintKind.VOL, step=step)

    @classmethod
    def amount(cls, step: float) -> FootprintSpec:
        return cls(kind=FootprintKind.AMOUNT, step=step)

    @classmethod
    def trades(cls, step: int) -> FootprintSpec:
        return cls(kind=FootprintKind.TRADES, step=float(step))
