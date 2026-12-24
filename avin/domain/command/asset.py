# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.indicator.meta import IndicatorMeta
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame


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
    venue: Venue
    iid: InstrumentId


type AssetCommand = LoadAsset


# ── Chart ───────────────────────────────────────────────────────────────────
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


# ── Indicator ───────────────────────────────────────────────────────────────
class AddIndicator(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


class RemoveIndicator(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


class ClearIndicators(msgspec.Struct, frozen=True):
    pass


type IndicatorCommand = AddIndicator | RemoveIndicator | ClearIndicators
