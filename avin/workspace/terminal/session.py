# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame


class TerminalSessionData(msgspec.Struct):
    name: str
    venue: Venue | None
    account: str | None
    watchlist: str | None
    iid: InstrumentId | None
    tf: TimeFrame
    bars_count: int
    tick_days: int

    def __post_init__(self) -> None:
        normalized = self.name.strip()
        if not normalized:
            raise ValueError("Session name cannot be empty")

        if "/" in normalized or "\\" in normalized:
            raise ValueError(
                f"Invalid session name '{self.name}': "
                "cannot contain path separators"
            )

        if self.bars_count < 1:
            raise ValueError(
                f"Invalid 'bars_count': expected >= 1, got {self.bars_count}"
            )

        if self.tick_days < 0:
            raise ValueError(
                f"Invalid 'tick_days': expected >= 0, got {self.tick_days}"
            )

        self.name = normalized

    @classmethod
    def default(cls) -> TerminalSessionData:
        return cls(
            name="default",
            venue=None,
            account=None,
            watchlist=None,
            iid=None,
            tf=TimeFrame.DAY,
            bars_count=500,
            tick_days=3,
        )
