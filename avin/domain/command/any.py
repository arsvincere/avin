# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.command.asset import (
    AssetCommand,
    ChartCommand,
    IndicatorCommand,
    WatchlistCommand,
)
from avin.domain.command.venue import (
    AccountCommand,
    OrderCommand,
    PositionCommand,
    SubscriptionCommand,
    VenueCommand,
)

type AnyCommand = (
    AccountCommand
    | AssetCommand
    | ChartCommand
    | IndicatorCommand
    | OrderCommand
    | PositionCommand
    | SubscriptionCommand
    | VenueCommand
    | WatchlistCommand
)
