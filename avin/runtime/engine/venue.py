# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

import asyncio
import logging

from avin.core.bus import Bus
from avin.domain.account.account import Account
from avin.domain.command.venue import ConnectVenue, DisconnectVenue
from avin.domain.event.account import AccountSynced
from avin.domain.event.protocol import EventSink
from avin.domain.event.venue import VenueConnected, VenueDisconnected
from avin.domain.market.venue import Venue
from avin.gateway.protocol import Gateway
from avin.runtime.kernel.task import Spawner
from avin.runtime.state.facade import State
from avin.service.gateway.service import GatewayService

log = logging.getLogger(__name__)

type Connection = tuple[Gateway, list[Account]]


class VenueEngine:
    def __init__(
        self,
        bus: Bus,
        state: State,
        spawn: Spawner,
        sink: EventSink,
        svc: GatewayService,
    ) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn
        self._sink = sink
        self._svc = svc

        self._busy = False

        self._register_handlers()

    async def shutdown(self) -> None:
        gateway = self._state.venue.gateway
        if gateway is not None:
            await gateway.disconnect()

    def _register_handlers(self) -> None:
        self._bus.register(ConnectVenue, self._on_connect)
        self._bus.register(DisconnectVenue, self._on_disconnect)

    def _on_connect(self, cmd: ConnectVenue) -> None:
        if self._busy:
            log.warning("Another venue operation is in progress")
            return

        gateway = self._state.venue.gateway
        if gateway is not None:
            log.warning("Already connected to %s", gateway.venue)
            return

        self._busy = True
        self._spawn(self._connect(cmd.venue), self._on_connect_done)

    def _on_disconnect(self, cmd: DisconnectVenue) -> None:
        if self._busy:
            log.warning("Another venue operation is in progress")
            return

        gateway = self._state.venue.gateway
        if gateway is None:
            log.warning("No venue connected")
            return

        if gateway.venue is not cmd.venue:
            log.warning(
                "Cannot disconnect %s: connected to %s",
                cmd.venue,
                gateway.venue,
            )
            return

        self._busy = True
        self._spawn(
            self._disconnect(gateway),
            self._on_disconnect_done,
        )

    async def _connect(self, venue: Venue) -> Connection:
        gateway = self._svc.gateway(venue, sink=self._sink)

        try:
            await gateway.connect()
            accounts = await gateway.fetch_accounts()
        except BaseException:
            await gateway.disconnect()
            raise

        return gateway, accounts

    async def _disconnect(self, gateway: Gateway) -> Venue:
        await gateway.disconnect()
        return gateway.venue

    def _on_connect_done(
        self,
        task: asyncio.Task[Connection],
    ) -> None:
        self._busy = False

        if task.cancelled():
            log.debug("Venue connection cancelled")
            return

        if (exc := task.exception()) is not None:
            log.warning("Venue connection failed: %s", exc)
            return

        gateway, accounts = task.result()

        self._state.venue.set_gateway(gateway)
        self._state.venue.set_accounts(accounts)

        self._bus.publish(VenueConnected(gateway.venue))
        for account in accounts:
            self._bus.publish(AccountSynced(account))

    def _on_disconnect_done(
        self,
        task: asyncio.Task[Venue],
    ) -> None:
        self._busy = False

        if task.cancelled():
            log.debug("Venue disconnection cancelled")
            return

        if (exc := task.exception()) is not None:
            log.warning("Venue disconnection failed: %s", exc)
            return

        self._state.venue.clear()
        self._bus.publish(VenueDisconnected(task.result()))
