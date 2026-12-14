# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.core.msg import SystemMessage
from avin.domain.event.asset import (
    AssetEvent,
    ChartEvent,
    FeatureEvent,
    FootprintEvent,
    WatchlistEvent,
)
from avin.domain.event.dto import PortDto
from avin.domain.event.port import (
    AccountEvent,
    BalanceEvent,
    OrderEvent,
    PortEvent,
    PositionEvent,
)

type AnyEvent = (
    SystemMessage
    | AccountEvent
    | AssetEvent
    | BalanceEvent
    | ChartEvent
    | FeatureEvent
    | FootprintEvent
    | OrderEvent
    | PortDto
    | PortEvent
    | PositionEvent
    | WatchlistEvent
)
