# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.market.venue import Venue
from avin.gateway.protocol import Gateway


class VenueState:
    def __init__(self) -> None:
        self._gateway: Gateway | None = None
        self._accounts: dict[Id, Account] = {}

    @property
    def current_venue(self) -> Venue | None:
        if self._gateway is None:
            return None

        return self._gateway.venue

    @property
    def single_account(self) -> Account | None:
        if len(self._accounts) != 1:
            return None

        return next(iter(self._accounts.values()))

    @property
    def gateway(self) -> Gateway | None:
        return self._gateway

    @property
    def accounts(self) -> tuple[Account, ...]:
        return tuple(self._accounts.values())

    def set_gateway(self, gateway: Gateway) -> None:
        if self.current_venue is not gateway.venue:
            self._accounts.clear()

        self._gateway = gateway

    def set_accounts(self, accounts: list[Account]) -> None:
        self._accounts.clear()
        for account in accounts:
            self._accounts[account.id] = account

    def get_account(self, id: Id) -> Account:
        return self._accounts[id]

    def clear(self) -> None:
        self._gateway = None
        self._accounts.clear()
