# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.feature.meta import FeatureMeta
from avin.domain.instrument.instrument_id import InstrumentId


# ── Watchlist ───────────────────────────────────────────────────────────────
class LoadUserWatchlists(msgspec.Struct, frozen=True):
    pass


class LoadWatchlist(msgspec.Struct, frozen=True):
    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Watchlist name cannot be empty")


type WatchlistCommand = LoadUserWatchlists | LoadWatchlist


# ── Asset ───────────────────────────────────────────────────────────────────
class LoadAsset(msgspec.Struct, frozen=True):
    iid: InstrumentId


type AssetCommand = LoadAsset


# ── Chart ───────────────────────────────────────────────────────────────────
class LoadChart(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tf: TimeFrame
    bars_count: int

    def __post_init__(self) -> None:
        if self.bars_count <= 0:
            raise ValueError(
                f"Bars count must be positive, got {self.bars_count}"
            )


class BackfillBars(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tf: TimeFrame
    bars_count: int

    def __post_init__(self) -> None:
        if self.bars_count <= 0:
            raise ValueError(
                f"Bars count must be positive, got {self.bars_count}"
            )


type ChartCommand = LoadChart | BackfillBars


# ── Feature ─────────────────────────────────────────────────────────────────
class AddFeature(msgspec.Struct, frozen=True):
    meta: FeatureMeta


class RemoveFeature(msgspec.Struct, frozen=True):
    meta: FeatureMeta


class ClearFeaturess(msgspec.Struct, frozen=True):
    pass


type FeatureCommand = AddFeature | RemoveFeature | ClearFeaturess
