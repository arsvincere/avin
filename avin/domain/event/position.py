# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.id import Id
from avin.domain.account.position import Position
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue


class PositionOpened(msgspec.Struct, frozen=True):
    position: Position


class PositionUpdated(msgspec.Struct, frozen=True):
    position: Position


class PositionClosed(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id
    iid: InstrumentId


type PositionEvent = PositionOpened | PositionUpdated | PositionClosed
