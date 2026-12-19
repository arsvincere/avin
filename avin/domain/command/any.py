# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.command.account import AccountCommand
from avin.domain.command.chart import ChartCommand
from avin.domain.command.indicator import IndicatorCommand
from avin.domain.command.instrument import InstrumentCommand
from avin.domain.command.order import OrderCommand
from avin.domain.command.position import PositionCommand
from avin.domain.command.stream import StreamCommand
from avin.domain.command.venue import VenueCommand

type AnyCommand = (
    AccountCommand
    | ChartCommand
    | IndicatorCommand
    | InstrumentCommand
    | StreamCommand
    | OrderCommand
    | PositionCommand
    | VenueCommand
)
