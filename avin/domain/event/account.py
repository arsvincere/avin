# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.account.account import Account
from avin.domain.market.venue import Venue


class AllAccountsSynced(msgspec.Struct, frozen=True):
    venue: Venue
    accounts: tuple[Account, ...]


class AccountSynced(msgspec.Struct, frozen=True):
    account: Account


class BalancesSynced(msgspec.Struct, frozen=True):
    account: Account


class OrdersSynced(msgspec.Struct, frozen=True):
    account: Account


class PositionsSynced(msgspec.Struct, frozen=True):
    account: Account


type AccountEvent = (
    AllAccountsSynced
    | AccountSynced
    | BalancesSynced
    | OrdersSynced
    | PositionsSynced
)
