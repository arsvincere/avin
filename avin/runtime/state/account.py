# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterable

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.venue import Venue


class AccountState:
    def __init__(self) -> None:
        self._accounts: dict[Id, Account] = {}

    def get(self, account_id: Id) -> Account | None:
        return self._accounts.get(account_id)

    def put(self, account: Account) -> None:
        self._accounts[account.id] = account

    def list(self) -> Iterable[Account]:
        return self._accounts.values()

    def require(self, account_id: Id) -> Account:
        account = self._accounts.get(account_id)
        if account is None:
            raise LookupError(f"Account for {account_id} not found")

        return account

    def accounts(self, venue: Venue) -> list[Account]:
        return [
            account
            for account in self._accounts.values()
            if account.venue is venue
        ]

    def clear(self) -> None:
        self._accounts.clear()
