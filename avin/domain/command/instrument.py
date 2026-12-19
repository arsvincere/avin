# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue


class LoadUserWatchlists(msgspec.Struct, frozen=True):
    pass


class LoadWatchlist(msgspec.Struct, frozen=True):
    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Watchlist name cannot be empty")


class LoadAsset(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId


type InstrumentCommand = LoadUserWatchlists | LoadWatchlist | LoadAsset
