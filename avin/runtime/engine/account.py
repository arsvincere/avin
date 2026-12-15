import asyncio
import logging

from avin.core.bus import Bus
from avin.domain.account.account import Account
from avin.domain.command.account import SyncAccounts
from avin.domain.event.account import AccountSynced
from avin.runtime.kernel.task import Spawner
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class AccountEngine:
    def __init__(
        self,
        bus: Bus,
        state: State,
        spawn: Spawner,
    ) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn

        self._syncing = False

        self._bus.register(SyncAccounts, self._on_sync_accounts)

    def _on_sync_accounts(self, cmd: SyncAccounts) -> None:
        gateway = self._state.venue.gateway

        if gateway is None:
            log.warning("Cannot sync accounts: no venue connected")
            return

        if self._syncing:
            return

        self._syncing = True
        self._spawn(
            gateway.fetch_accounts(),
            self._on_sync_done,
        )

    def _on_sync_done(
        self,
        task: asyncio.Task[list[Account]],
    ) -> None:
        self._syncing = False

        if task.cancelled():
            log.debug("Account sync cancelled")
            return

        if (exc := task.exception()) is not None:
            log.warning("Account sync failed: %s", exc)
            return

        accounts = task.result()

        self._state.venue.sync_accounts(accounts)

        for account in self._state.venue.accounts:
            self._bus.publish(AccountSynced(account))
