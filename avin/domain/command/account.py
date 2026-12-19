# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.account.account import Account
from avin.domain.market.venue import Venue


class SyncAllAccounts(msgspec.Struct, frozen=True):
    venue: Venue


class SyncAccount(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


class SyncBalances(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


class SyncOrders(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


class SyncPositions(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


type AccountCommand = (
    SyncAllAccounts | SyncAccount | SyncBalances | SyncOrders | SyncPositions
)
