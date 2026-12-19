# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.market.venue import Venue


class ConnectVenue(msgspec.Struct, frozen=True):
    venue: Venue


class DisconnectVenue(msgspec.Struct, frozen=True):
    venue: Venue


type VenueCommand = ConnectVenue | DisconnectVenue
