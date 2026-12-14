# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.command.asset import (
    AssetCommand,
    ChartCommand,
    FeatureCommand,
    WatchlistCommand,
)
from avin.domain.command.port import (
    AccountCommand,
    OrderCommand,
    PortCommand,
    PositionCommand,
    SubscriptionCommand,
)

type AnyCommand = (
    AccountCommand
    | AssetCommand
    | ChartCommand
    | FeatureCommand
    | OrderCommand
    | PortCommand
    | PositionCommand
    | SubscriptionCommand
    | WatchlistCommand
)
