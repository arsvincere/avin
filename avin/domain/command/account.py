# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.account.account import Account
from avin.domain.market.venue import Venue


class SyncAccounts(msgspec.Struct, frozen=True):
    venue: Venue


class SyncBalances(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


class SyncOrders(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


class SyncPositions(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


type AccountCommand = SyncAccounts | SyncBalances | SyncOrders | SyncPositions
