# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

import msgspec

from avin.domain.asset.any import AnyAsset
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.indicator.meta import IndicatorMeta
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.market.venue import Venue

# ── Watchlist ───────────────────────────────────────────────────────────────


class UserWatchlistsLoaded(msgspec.Struct, frozen=True):
    names: list[str]


class WatchlistLoaded(msgspec.Struct, frozen=True):
    watchlist: Watchlist


type WatchlistEvent = UserWatchlistsLoaded | WatchlistLoaded

# ── Asset ───────────────────────────────────────────────────────────────────


class AssetLoaded(msgspec.Struct, frozen=True):
    asset: AnyAsset


type AssetEvent = AssetLoaded

# ── Chart ───────────────────────────────────────────────────────────────────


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

# ── Indicator ───────────────────────────────────────────────────────────────


class IndicatorAdded(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


class IndicatorRemoved(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


class IndicatorsCleared(msgspec.Struct, frozen=True):
    pass


type IndicatorEvent = IndicatorAdded | IndicatorRemoved | IndicatorsCleared
