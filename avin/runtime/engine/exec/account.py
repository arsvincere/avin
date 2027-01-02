# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.core.bus import Bus
from avin.core.msg import AvinInfo
from avin.core.types import unpack_types
from avin.domain.account.account import Account
from avin.domain.account.venue import Venue
from avin.domain.command.port import (
    AccountCommand,
    SyncAccounts,
    SyncBalances,
    SyncOrders,
    SyncPositions,
)
from avin.domain.event.port import (
    AccountsSynced,
    BalancesSynced,
    OrdersSynced,
    PositionsSynced,
)
from avin.runtime.kernel.spawner import Spawner
from avin.runtime.state.facade import State


class AccountHandler:
    def __init__(
        self,
        bus: Bus,
        state: State,
        spawn: Spawner,
    ) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn

        self._register_bus()

    def shutdown(self) -> None:
        commands = unpack_types(AccountCommand)
        for cmd in commands:
            self._bus.unregister(cmd)

    def _register_bus(self) -> None:
        self._bus.register(SyncAccounts, self._on_sync_accounts)
        self._bus.register(SyncBalances, self._on_sync_balances)
        self._bus.register(SyncPositions, self._on_sync_positions)
        self._bus.register(SyncOrders, self._on_sync_orders)
        self._bus.check_group(AccountCommand)

    def _on_sync_accounts(self, cmd: SyncAccounts) -> None:
        self._spawn(self._sync_accounts(cmd.venue))

    def _on_sync_balances(self, cmd: SyncBalances) -> None:
        self._spawn(self._sync_balances(cmd.account))

    def _on_sync_orders(self, cmd: SyncOrders) -> None:
        self._spawn(self._sync_orders(cmd.account))

    def _on_sync_positions(self, cmd: SyncPositions) -> None:
        self._spawn(self._sync_positions(cmd.account))

    async def _sync_accounts(self, venue: Venue) -> None:
        port = self._state.port.require(venue)
        accounts = await port.fetch_accounts()
        for account in accounts:
            self._state.account.put(account)

        self._bus.publish(AccountsSynced(venue, tuple(accounts)))
        self._bus.send(AvinInfo("Accounts synced"))

    async def _sync_balances(self, account: Account) -> None:
        port = self._state.port.require(account.venue)
        balances = await port.fetch_balances(account.id)

        existing = self._state.account.require(account.id)
        existing = existing.with_balances(balances)
        self._state.account.put(existing)

        self._bus.publish(BalancesSynced(existing))
        self._bus.send(AvinInfo("Balances synced"))

    async def _sync_positions(self, account: Account) -> None:
        port = self._state.port.require(account.venue)
        positions = await port.fetch_positions(account.id)

        existing = self._state.account.require(account.id)
        existing = existing.with_positions(positions)
        self._state.account.put(existing)

        self._bus.publish(PositionsSynced(existing))
        self._bus.send(AvinInfo("Positions synced"))

    async def _sync_orders(self, account: Account) -> None:
        port = self._state.port.require(account.venue)
        orders = await port.fetch_orders(account.id)

        existing = self._state.account.require(account.id)
        existing = existing.with_orders(orders)
        self._state.account.put(existing)

        self._bus.publish(OrdersSynced(existing))
        self._bus.send(AvinInfo("Orders synced"))
