# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.workspace.parser import Parser


# TODO: выпилить, выродился в TerminalSession
class TerminalConfig(msgspec.Struct, frozen=True):
    venue: Venue
    account: str
    watchlist: str
    timeframe: TimeFrame
    bars_count: int
    tick_days: int

    def __post_init__(self) -> None:
        if not self.account.strip():
            raise ValueError("Terminal account cannot be empty")

        if not self.watchlist.strip():
            raise ValueError("Terminal watchlist cannot be empty")

        if self.bars_count < 1:
            raise ValueError(
                f"Invalid 'terminal.bars_count': "
                f"expected >= 1, got {self.bars_count}"
            )

        if self.tick_days < 0:
            raise ValueError(
                f"Invalid 'terminal.tick_days': "
                f"expected >= 0, got {self.tick_days}"
            )

    @classmethod
    def from_toml(cls, data: dict[str, object], file: str) -> TerminalConfig:
        section = Parser.section(data, "terminal", file)

        raw_venue = Parser.string(section, "terminal.venue", file)
        venue = Venue.from_key(raw_venue)

        account = Parser.string(section, "terminal.account", file)
        watchlist = Parser.string(section, "terminal.watchlist", file)

        raw_tf = Parser.string(section, "terminal.timeframe", file)
        timeframe = TimeFrame.from_key(raw_tf)

        bars_count = Parser.integer(
            section, "terminal.bars_count", file, min_val=1
        )
        tick_days = Parser.integer(
            section, "terminal.tick_days", file, min_val=0
        )

        return cls(
            venue=venue,
            account=account,
            watchlist=watchlist,
            timeframe=timeframe,
            bars_count=bars_count,
            tick_days=tick_days,
        )
