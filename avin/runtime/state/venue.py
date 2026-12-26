# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.data.provider import Provider
from avin.domain.order.venue import Venue
from avin.gateway.protocol import Gateway, HistoryGate


class VenueState:
    def __init__(self) -> None:
        self._gateways: dict[Venue, Gateway] = {}
        self._accounts: dict[Id, Account] = {}

    def gateway(self, venue: Venue) -> Gateway:
        return self._gateways[venue]

    def provider(self, provider: Provider) -> HistoryGate:
        for _venue, gate in self._gateways.items():
            if gate.provider == provider:
                return gate

        raise LookupError(f"Gateway for {provider} not found")

    def account(self, account_id: Id) -> Account:
        return self._accounts[account_id]

    def put_gateway(self, gateway: Gateway) -> None:
        self._gateways[gateway.venue] = gateway

    def put_accout(self, account: Account) -> None:
        self._accounts[account.id] = account

    def clear(self) -> None:
        self._gateways.clear()
        self._accounts.clear()
