# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.event.account import AccountEvent
from avin.domain.event.chart import ChartEvent
from avin.domain.event.indicator import IndicatorEvent
from avin.domain.event.instrument import InstrumentEvent
from avin.domain.event.order import OrderEvent
from avin.domain.event.position import PositionEvent
from avin.domain.event.stream import StreamEvent
from avin.domain.event.venue import VenueEvent

type AnyEvent = (
    AccountEvent
    | ChartEvent
    | IndicatorEvent
    | InstrumentEvent
    | StreamEvent
    | OrderEvent
    | PositionEvent
    | VenueEvent
)
