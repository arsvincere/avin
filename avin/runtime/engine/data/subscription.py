# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.command.port import (
    SubBars,
    SubBook,
    SubscriptionCommand,
    SubTicks,
    UnsubBars,
    UnsubBook,
    UnsubTicks,
)
from avin.domain.data.provider import Provider
from avin.domain.event.port import (
    PortConnected,
    PortDisconnected,
    PortReconnected,
)
from avin.runtime.kernel.protocol import Spawner
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class SubscriptionHandler:
    # Здесь не используется inflight, потому что при добавлении подписки, она
    # ставится сразу в стейт со статусом active=False, что и является
    # одновременно меткой что подписка в процессе. А так же статус
    # используется при реконектах, чтобы сбросить подписки стейта и
    # переподписаться на порте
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
        self._sub_bus()

    def shutdown(self) -> None:
        for cmd in unpack_types(SubscriptionCommand):
            self._bus.unregister(cmd)

        self._unsub_bus()

    def _register_bus(self) -> None:
        self._bus.register(SubBars, self._on_sub_bars)
        self._bus.register(UnsubBars, self._on_unsub_bars)
        self._bus.register(SubTicks, self._on_sub_ticks)
        self._bus.register(UnsubTicks, self._on_unsub_ticks)
        self._bus.register(SubBook, self._on_sub_book)
        self._bus.register(UnsubBook, self._on_unsub_book)
        self._bus.check_group(SubscriptionCommand)

    def _sub_bus(self) -> None:
        self._bus.subscribe(PortConnected, self._on_venue_connected)
        self._bus.subscribe(PortReconnected, self._on_venue_reconnected)
        self._bus.subscribe(PortDisconnected, self._on_venue_disconnected)

    def _unsub_bus(self) -> None:
        self._bus.unsubscribe(PortConnected, self._on_venue_connected)
        self._bus.unsubscribe(PortReconnected, self._on_venue_reconnected)
        self._bus.unsubscribe(PortDisconnected, self._on_venue_disconnected)

    # ── Commands ────────────────────────────────────────────────────────────

    def _on_sub_bars(self, cmd: SubBars) -> None:
        log.debug(f"SubscriptionHandler: {cmd}")

        if self._state.subscription.is_bars_exist(cmd.iid, cmd.tf):
            return

        self._state.subscription.set_bars(cmd.iid, cmd.tf, active=False)
        self._spawn(self._sub_bars(cmd))

    def _on_unsub_bars(self, cmd: UnsubBars) -> None:
        log.debug(f"SubscriptionHandler: {cmd}")

        exist = self._state.subscription.is_bars_exist(cmd.iid, cmd.tf)
        if exist:
            self._spawn(self._unsub_bars(cmd))

    def _on_sub_ticks(self, cmd: SubTicks) -> None:
        log.debug(f"SubscriptionHandler: {cmd}")

        if self._state.subscription.is_ticks_exist(cmd.iid):
            return

        self._state.subscription.set_ticks(cmd.iid, active=False)
        self._spawn(self._sub_ticks(cmd))

    def _on_unsub_ticks(self, cmd: UnsubTicks) -> None:
        log.debug(f"SubscriptionHandler: {cmd}")

        exist = self._state.subscription.is_ticks_exist(cmd.iid)
        if exist:
            self._spawn(self._unsub_ticks(cmd))

    def _on_sub_book(self, cmd: SubBook) -> None:
        log.debug(f"SubscriptionHandler: {cmd}")
        pass

    def _on_unsub_book(self, cmd: UnsubBook) -> None:
        log.debug(f"SubscriptionHandler: {cmd}")
        pass

    # ── Venue Lifecycle ─────────────────────────────────────────────────────

    def _on_venue_connected(self, event: PortConnected) -> None:
        self._spawn(self._sync_provider(event.venue.provider))

    def _on_venue_reconnected(self, event: PortReconnected) -> None:
        provider = event.venue.provider
        self._state.subscription.reset_active(provider)
        self._spawn(self._sync_provider(provider))

    def _on_venue_disconnected(self, event: PortDisconnected) -> None:
        self._state.subscription.reset_active(event.venue.provider)

    # ── Async Gate Calls ────────────────────────────────────────────────────

    async def _sub_bars(self, cmd: SubBars) -> None:
        gate = self._state.port.stream_port(cmd.iid.provider)
        await gate.sub_bars([cmd])
        self._state.subscription.set_bars(cmd.iid, cmd.tf, active=True)

    async def _unsub_bars(self, cmd: UnsubBars) -> None:
        gate = self._state.port.stream_port(cmd.iid.provider)
        await gate.unsub_bars([cmd])
        self._state.subscription.remove_bars(cmd.iid, cmd.tf)

    async def _sub_ticks(self, cmd: SubTicks) -> None:
        gate = self._state.port.stream_port(cmd.iid.provider)
        await gate.sub_ticks([cmd])
        self._state.subscription.set_ticks(cmd.iid, active=True)

    async def _unsub_ticks(self, cmd: UnsubTicks) -> None:
        gate = self._state.port.stream_port(cmd.iid.provider)
        await gate.unsub_ticks([cmd])
        self._state.subscription.remove_ticks(cmd.iid)

    async def _sync_provider(self, provider: Provider) -> None:
        gate = self._state.port.stream_port(provider)

        bars = self._state.subscription.pending_bars(provider)
        if bars:
            await gate.sub_bars(bars)
            for sub in bars:
                if self._state.subscription.is_bars_exist(sub.iid, sub.tf):
                    self._state.subscription.set_bars(
                        sub.iid, sub.tf, active=True
                    )

        ticks = self._state.subscription.pending_ticks(provider)
        if ticks:
            await gate.sub_ticks(ticks)
            for sub in ticks:
                if self._state.subscription.is_ticks_exist(sub.iid):
                    self._state.subscription.set_ticks(sub.iid, active=True)
