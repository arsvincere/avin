# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.chart.bar import Bar
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame


class BarEvent(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    tf: TimeFrame
    bar: Bar


class TickEvent(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    tick: Tick


type StreamEvent = BarEvent | TickEvent
