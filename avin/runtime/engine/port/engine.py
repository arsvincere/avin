# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.account.venue import Venue
from avin.domain.command.port import (
    ConnectPort,
    DisconnectPort,
    PortCommand,
)
from avin.domain.event.dto import OrderDto, PortDto, PositionDto
from avin.domain.event.port import (
    PortConnected,
    PortDisconnected,
    PortEvent,
    PortReconnected,
)
from avin.domain.event.protocol import EventSink
from avin.domain.port.adapter import Adapter
from avin.domain.port.port import Port
from avin.runtime.context import Context
from avin.runtime.engine.port.bybit import BybitAdapter
from avin.runtime.kernel.protocol import Spawner
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class PortEngine:
    def __init__(
        self,
        ctx: Context,
        bus: Bus,
        state: State,
        spawn: Spawner,
        event_sink: EventSink,
    ) -> None:
        self._ctx = ctx
        self._bus = bus
        self._state = state
        self._spawn = spawn
        self._event_sink = event_sink
        self._adapters: dict[Venue, Adapter] = {}
        self._busy = False

        self._register_bus()

    async def shutdown(self) -> None:
        log.debug("PortEngine.shutdown()")

        for port in self._state.port.list():
            await port.disconnect()

        commands = unpack_types(PortCommand)
        for cmd in commands:
            self._bus.unregister(cmd)

        events = unpack_types(PortEvent)
        for event in events:
            self._bus.unregister(event)

        dtos = unpack_types(PortDto)
        for dto in dtos:
            self._bus.unregister(dto)

        self._adapters.clear()

    def _register_bus(self) -> None:
        # commands
        self._bus.register(ConnectPort, self._on_connect_port)
        self._bus.register(DisconnectPort, self._on_disconnect_port)
        self._bus.check_group(PortCommand)

        # events
        self._bus.register(PortConnected, self._on_port_connected)
        self._bus.register(PortDisconnected, self._on_port_disconnected)
        self._bus.register(PortReconnected, self._on_port_reconnected)
        self._bus.check_group(PortEvent)

        # dto
        self._bus.register(OrderDto, self._on_order_dto)
        self._bus.register(PositionDto, self._on_position_dto)
        self._bus.check_group(PortDto)

    def _on_connect_port(self, cmd: ConnectPort) -> None:
        log.info("Connecting %s", cmd.venue)

        if self._busy:
            log.warning("Another port operation is in progress")
            return

        port = self._state.port.get(cmd.venue)
        if port is not None:
            log.warning("Already connected to %s", port.venue)
            return

        self._busy = True
        self._spawn(self._connect(cmd.venue))

    def _on_disconnect_port(self, cmd: DisconnectPort) -> None:
        log.info("Disconnecting %s", cmd.venue)

        if self._busy:
            log.warning("Another port operation is in progress")
            return

        port = self._state.port.get(cmd.venue)
        if port is None:
            log.warning("No port connected")
            return

        self._busy = True
        self._spawn(self._disconnect(port))

    def _on_port_connected(self, event: PortConnected) -> None:
        log.info("%s connected", event.venue)

        self._busy = False
        self._bus.publish(event)

    def _on_port_disconnected(self, event: PortDisconnected) -> None:
        log.info("%s disconnected", event.venue)

        self._busy = False
        self._bus.publish(event)

    def _on_port_reconnected(self, event: PortReconnected) -> None:
        log.warning("%s reconnected", event.venue)

        self._bus.publish(event)

    def _on_order_dto(self, dto: OrderDto) -> None:
        adapter = self._adapters[dto.venue]
        adapter.adapt_order(dto)

    def _on_position_dto(self, dto: PositionDto) -> None:
        adapter = self._adapters[dto.venue]
        adapter.adapt_position(dto)

    async def _connect(self, venue: Venue) -> None:
        port = self._ctx.svc.port.port(venue, sink=self._event_sink)
        self._state.port.put(port)

        match venue:
            case Venue.BYBIT:
                self._adapters[venue] = BybitAdapter(
                    self._bus,
                    self._state,
                    self._spawn,
                )
            case Venue.TBANK:
                raise NotImplementedError(f"{venue} adapter not implemented")

        try:
            await port.connect()
        except Exception:
            self._state.port.remove(venue)
            self._adapters.pop(venue)
            self._busy = False
            raise

    async def _disconnect(self, port: Port) -> None:
        try:
            await port.disconnect()
            self._state.port.remove(port.venue)
            self._adapters.pop(port.venue)
        except Exception:
            self._busy = False
            raise
