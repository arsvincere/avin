# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.chart.bar import Bar
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.timeframe import TimeFrame


class BarEvent(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tf: TimeFrame
    bar: Bar


class TickEvent(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tick: Tick


type MarketEvent = BarEvent | TickEvent
