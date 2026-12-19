# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.market.venue import Venue


class VenueConnected(msgspec.Struct, frozen=True):
    venue: Venue


class VenueDisconnected(msgspec.Struct, frozen=True):
    venue: Venue


type VenueEvent = VenueConnected | VenueDisconnected
