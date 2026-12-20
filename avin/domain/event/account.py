# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.market.money import Money
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder


class AllAccountsSynced(msgspec.Struct, frozen=True):
    venue: Venue
    accounts: tuple[Account, ...]


class AccountSynced(msgspec.Struct, frozen=True):
    account: Account


class BalancesSynced(msgspec.Struct, frozen=True):
    account_id: Id
    balances: tuple[Money, ...]


class BalanceUpdated(msgspec.Struct, frozen=True):
    account_id: Id
    balance: Money


class OrdersSynced(msgspec.Struct, frozen=True):
    account_id: Id
    orders: tuple[AnyOrder, ...]


class PositionsSynced(msgspec.Struct, frozen=True):
    account_id: Id
    positions: tuple[Position, ...]


type AccountEvent = (
    AllAccountsSynced
    | AccountSynced
    | BalancesSynced
    | BalanceUpdated
    | OrdersSynced
    | PositionsSynced
)
