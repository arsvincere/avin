# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame


class LoadChart(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    tf: TimeFrame
    bars_count: int

    def __post_init__(self) -> None:
        if self.bars_count <= 0:
            raise ValueError(
                f"Bars count must be positive, got {self.bars_count}"
            )


class BackFillBars(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    tf: TimeFrame
    bars_count: int

    def __post_init__(self) -> None:
        if self.bars_count <= 0:
            raise ValueError(
                f"Bars count must be positive, got {self.bars_count}"
            )


type ChartCommand = LoadChart | BackFillBars
