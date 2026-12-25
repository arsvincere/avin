# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.instrument.symbol import Symbol
from avin.domain.market.money import Money
from avin.domain.order.fill import Fill
from avin.domain.order.order import AnyOrder
from avin.domain.order.venue import Venue


# ── Venue ───────────────────────────────────────────────────────────────────
class VenueConnected(msgspec.Struct, frozen=True):
    venue: Venue


class VenueReconnected(msgspec.Struct, frozen=True):
    venue: Venue


class VenueDisconnected(msgspec.Struct, frozen=True):
    venue: Venue


type VenueEvent = VenueConnected | VenueReconnected | VenueDisconnected


# ── Account ─────────────────────────────────────────────────────────────────
class AccountsSynced(msgspec.Struct, frozen=True):
    venue: Venue
    accounts: tuple[Account, ...]


class BalancesSynced(msgspec.Struct, frozen=True):
    account: Account


class OrdersSynced(msgspec.Struct, frozen=True):
    account: Account


class PositionsSynced(msgspec.Struct, frozen=True):
    account: Account


type AccountEvent = (
    AccountsSynced | BalancesSynced | OrdersSynced | PositionsSynced
)


# ── Position ────────────────────────────────────────────────────────────────
class PositionOpened(msgspec.Struct, frozen=True):
    position: Position


class PositionUpdated(msgspec.Struct, frozen=True):
    position: Position


class PositionClosed(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id
    symbol: Symbol


type PositionEvent = PositionOpened | PositionUpdated | PositionClosed


# ── Order ───────────────────────────────────────────────────────────────────
class FillEvent(msgspec.Struct, frozen=True):
    fill: Fill


class OrderPosted(msgspec.Struct, frozen=True):
    order: AnyOrder


class OrderAmended(msgspec.Struct, frozen=True):
    order: AnyOrder


class OrderTriggered(msgspec.Struct, frozen=True):
    order: AnyOrder


class OrderFilled(msgspec.Struct, frozen=True):
    order: AnyOrder


class OrderCanceled(msgspec.Struct, frozen=True):
    order: AnyOrder
    reason: str | None


class OrderRejected(msgspec.Struct, frozen=True):
    order: AnyOrder
    reason: str

    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise ValueError("Rejection reason cannot be empty")


type OrderEvent = (
    FillEvent
    | OrderPosted
    | OrderAmended
    | OrderTriggered
    | OrderFilled
    | OrderCanceled
    | OrderRejected
)


# ── Balance ─────────────────────────────────────────────────────────────────
class BalanceUpdated(msgspec.Struct, frozen=True):
    account_id: Id
    balance: Money


type BalanceEvent = BalanceUpdated
