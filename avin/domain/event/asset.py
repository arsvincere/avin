# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

import msgspec

from avin.domain.asset.any import AnyAsset
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.feature.meta import FeatureMeta
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist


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
class BarEvent(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tf: TimeFrame
    bar: Bar


class ChartLoaded(msgspec.Struct, frozen=True):
    chart: Chart


class ChartBackfilled(msgspec.Struct, frozen=True):
    chart: Chart
    bars: Sequence[Bar]


class ChartNewBar(msgspec.Struct, frozen=True):
    chart: Chart
    bar: Bar


class ChartUpdBar(msgspec.Struct, frozen=True):
    chart: Chart
    bar: Bar


type ChartEvent = (
    BarEvent | ChartLoaded | ChartBackfilled | ChartNewBar | ChartUpdBar
)


# ── Footprint ───────────────────────────────────────────────────────────────
class TickEvent(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tick: Tick


type FootprintEvent = TickEvent


# ── Feature ─────────────────────────────────────────────────────────────────
class FeatureAdded(msgspec.Struct, frozen=True):
    meta: FeatureMeta


class FeatureRemoved(msgspec.Struct, frozen=True):
    meta: FeatureMeta


class FeaturesCleared(msgspec.Struct, frozen=True):
    pass


type FeatureEvent = FeatureAdded | FeatureRemoved | FeaturesCleared
