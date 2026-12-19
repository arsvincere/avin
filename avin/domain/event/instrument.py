# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.asset.any import AnyAsset
from avin.domain.instrument.watchlist import Watchlist


class UserWatchlistsLoaded(msgspec.Struct, frozen=True):
    names: list[str]


class WatchlistLoaded(msgspec.Struct, frozen=True):
    watchlist: Watchlist


class AssetLoaded(msgspec.Struct, frozen=True):
    asset: AnyAsset


type InstrumentEvent = UserWatchlistsLoaded | WatchlistLoaded | AssetLoaded
