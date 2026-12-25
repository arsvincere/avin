# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.market.venue import Venue
from avin.gateway.protocol import Gateway


class VenueState:
    def __init__(self) -> None:
        self._gateways: dict[Venue, Gateway] = {}
        self._accounts: dict[Id, Account] = {}

    def gateway(self, venue: Venue) -> Gateway:
        return self._gateways[venue]

    def account(self, account_id: Id) -> Account:
        return self._accounts[account_id]

    def put_gateway(self, gateway: Gateway) -> None:
        self._gateways[gateway.venue] = gateway

    def put_accout(self, account: Account) -> None:
        self._accounts[account.id] = account

    def clear(self) -> None:
        self._gateways.clear()
        self._accounts.clear()
