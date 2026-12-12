# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.workspace.parser import Parser


class DefaultConfig(msgspec.Struct, frozen=True):
    venue: Venue
    watchlist: str
    timeframe: TimeFrame
    bars_count: int
    tick_days: int

    def __post_init__(self) -> None:
        if not self.watchlist.strip():
            raise ValueError("Default watchlist cannot be empty")

        if self.bars_count < 1:
            raise ValueError(
                f"Invalid 'default.bars_count': "
                f"expected >= 1, got {self.bars_count}"
            )

        if self.tick_days < 1:
            raise ValueError(
                f"Invalid 'default.tick_days': "
                f"expected >= 1, got {self.tick_days}"
            )

    @classmethod
    def from_toml(cls, data: dict[str, object], file: str) -> DefaultConfig:
        section = Parser.section(data, "default", file)

        raw_venue = Parser.string(section, "default.venue", file)
        venue = Venue.from_key(raw_venue)

        watchlist = Parser.string(section, "default.watchlist", file)

        raw_tf = Parser.string(section, "default.timeframe", file)
        timeframe = TimeFrame.from_key(raw_tf)

        bars_count = Parser.integer(
            section, "default.bars_count", file, min_val=1
        )
        tick_days = Parser.integer(
            section, "default.tick_days", file, min_val=1
        )

        return cls(
            venue=venue,
            watchlist=watchlist,
            timeframe=timeframe,
            bars_count=bars_count,
            tick_days=tick_days,
        )
