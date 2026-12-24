# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.event.asset import (
    AssetEvent,
    ChartEvent,
    IndicatorEvent,
    WatchlistEvent,
)
from avin.domain.event.dto import GateDto
from avin.domain.event.venue import (
    AccountEvent,
    BalanceEvent,
    OrderEvent,
    PositionEvent,
    VenueEvent,
)

type AnyEvent = (
    AccountEvent
    | AssetEvent
    | BalanceEvent
    | ChartEvent
    | GateDto
    | IndicatorEvent
    | OrderEvent
    | PositionEvent
    | VenueEvent
    | WatchlistEvent
)
