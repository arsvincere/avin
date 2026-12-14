# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Protocol

from avin.domain.chart.chart import Chart
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.footprint.tick import Tick


class Loader(Protocol):
    def load_chart(self, tf: TimeFrame, bars: int) -> Chart: ...

    def load_chart_days(self, tf: TimeFrame, days: int) -> Chart: ...

    def load_chart_range(self, tf: TimeFrame, tr: TimeRange) -> Chart: ...

    def load_ticks(self, ticks: int) -> list[Tick]: ...

    def load_ticks_days(self, days: int) -> list[Tick]: ...

    def load_ticks_range(self, tr: TimeRange) -> list[Tick]: ...
