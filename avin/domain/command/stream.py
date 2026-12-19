# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame


class SubBars(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    tf: TimeFrame

    def key(self) -> tuple[Venue, InstrumentId, TimeFrame]:
        return (self.venue, self.iid, self.tf)


class UnsubBars(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    tf: TimeFrame

    def key(self) -> tuple[Venue, InstrumentId, TimeFrame]:
        return (self.venue, self.iid, self.tf)


class SubTicks(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId


class UnsubTicks(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId


class SubBook(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    depth: int

    def __post_init__(self) -> None:
        if self.depth <= 0:
            raise ValueError(f"Book depth must be positive, got {self.depth}")


class UnsubBook(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId


type StreamCommand = (
    SubBars | UnsubBars | SubTicks | UnsubTicks | SubBook | UnsubBook
)
