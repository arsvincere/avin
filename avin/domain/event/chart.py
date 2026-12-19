# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

import msgspec

from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.market.venue import Venue


class ChartLoaded(msgspec.Struct, frozen=True):
    venue: Venue
    chart: Chart


class ChartBackFilled(msgspec.Struct, frozen=True):
    venue: Venue
    chart: Chart
    bars: Sequence[Bar]


class ChartNewBar(msgspec.Struct, frozen=True):
    venue: Venue
    chart: Chart
    bar: Bar


class ChartUpdBar(msgspec.Struct, frozen=True):
    venue: Venue
    chart: Chart
    bar: Bar


type ChartEvent = ChartLoaded | ChartBackFilled | ChartNewBar | ChartUpdBar
