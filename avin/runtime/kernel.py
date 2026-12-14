# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import contextlib
import enum
import logging
import threading
from collections.abc import Callable, Coroutine
from typing import Any

from avin.core.bus import Bus
from avin.domain.asset.any import AnyAsset
from avin.domain.command.any import AnyCommand
from avin.domain.command.session import SelectVenue
from avin.domain.event.any import AnyEvent
from avin.domain.event.session import VenueChanged
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue
from avin.gateway.protocol import Gateway
from avin.runtime.context import Context
from avin.runtime.engine.data import DataEngine
from avin.runtime.engine.exec import ExecEngine
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)

_MAX_CACHED_ASSETS = 2000


# TODO: ввести статусы
class KernelStatus(enum.IntEnum):
    # сборка компонентов, регистрация обработчиков на Bus.
    INIT = enum.auto()
    # подключение шлюзов.
    CONNECTING = enum.auto()
    # критически важная фаза: загрузка инструментов, сверка открытых ордеров
    # и позиций, догрузка хвостов графиков. Стратегии и UI еще не получают
    # торговых сигналов.
    SYNCING = enum.auto()
    # штатная работа, включение подписок в реальном времени.
    RUNNING = enum.auto()
    # отмена фоновых задач (spawn), отписка от сокетов, сброс буферов на диск.
    STOPPING = enum.auto()


class Kernel:
    def __init__(
        self,
        ctx: Context,
        venue: Venue | None = None,
        max_cached_assets: int = _MAX_CACHED_ASSETS,
    ) -> None:
        self._ctx = ctx
        self._venue = venue
        self._bus = Bus()
        self._state = State(
            max_assets=max_cached_assets,
            on_asset_evict=self._on_asset_evict,
        )
        self._gw: Gateway | None = (
            self._build_gateway(venue) if venue is not None else None
        )
        self._data_engine = DataEngine(
            bus=self._bus,
            state=self._state,
            spawn=self.spawn,
            gateway=self._gw,
        )
        self._exec_engine = ExecEngine(
            bus=self._bus,
            state=self._state,
            spawn=self.spawn,
            gateway=self._gw,
        )

        self._bus.register(SelectVenue, self._on_select_venue)

        self._cmd_queue: asyncio.Queue[AnyCommand] | None = None
        self._gw_queue: asyncio.Queue[AnyEvent] | None = None
        self._stop_event: asyncio.Event | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread_ident: int | None = None
        self._running = False
        self._bg_tasks: set[asyncio.Task[Any]] = set()
        self._on_started: Callable[[], None] | None = None

    @property
    def bus(self) -> Bus:
        return self._bus

    @property
    def state(self) -> State:
        return self._state

    @property
    def data_engine(self) -> DataEngine:
        return self._data_engine

    @property
    def exec_engine(self) -> ExecEngine:
        return self._exec_engine

    @property
    def venue(self) -> Venue | None:
        return self._venue

    def send_command(self, cmd: AnyCommand) -> None:
        if self._loop is None or self._cmd_queue is None:
            raise RuntimeError("Kernel is not started")

        if threading.get_ident() == self._thread_ident:
            self._cmd_queue.put_nowait(cmd)
        else:
            self._loop.call_soon_threadsafe(self._cmd_queue.put_nowait, cmd)

    def send_event(self, event: AnyEvent) -> None:
        if self._loop is None or self._gw_queue is None:
            return

        if threading.get_ident() == self._thread_ident:
            self._gw_queue.put_nowait(event)
        else:
            self._loop.call_soon_threadsafe(self._gw_queue.put_nowait, event)

    def spawn(self, coro: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(self._run_safe(coro))
        self._bg_tasks.add(task)
        task.add_done_callback(self._bg_tasks.discard)

    async def start(
        self,
        on_started: Callable[[], None] | None = None,
    ) -> None:
        self._loop = asyncio.get_running_loop()
        self._thread_ident = threading.get_ident()
        self._cmd_queue = asyncio.Queue()
        self._gw_queue = asyncio.Queue()
        self._stop_event = asyncio.Event()
        self._on_started = on_started
        self._running = True

        await self._start_gateway()

    def stop(self) -> None:
        self._running = False
        if self._loop is None or self._stop_event is None:
            return

        if threading.get_ident() == self._thread_ident:
            self._stop_event.set()
        else:
            self._loop.call_soon_threadsafe(self._stop_event.set)

    async def shutdown(self) -> None:
        self._running = False
        await self._stop_gateway()
        self._loop = None
        self._thread_ident = None

    async def run_loop(
        self,
        on_step: Callable[[], None] | None = None,
    ) -> None:
        assert self._cmd_queue is not None
        assert self._gw_queue is not None
        assert self._stop_event is not None

        if on_step is not None:
            on_step()

        while self._running:
            has_cmds = False
            while not self._cmd_queue.empty():
                self._bus.send(self._cmd_queue.get_nowait())
                has_cmds = True

            if has_cmds and on_step is not None:
                on_step()

            if not self._running:
                return

            if not self._gw_queue.empty():
                self._bus.send(self._gw_queue.get_nowait())
                if on_step is not None:
                    on_step()
                continue

            cmd_task = asyncio.create_task(self._cmd_queue.get())
            gw_task = asyncio.create_task(self._gw_queue.get())
            stop_task = asyncio.create_task(self._stop_event.wait())
            done, pending = await asyncio.wait(
                {cmd_task, gw_task, stop_task},
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

            if not self._running:
                return

            if cmd_task in done:
                self._bus.send(cmd_task.result())
                while not self._cmd_queue.empty():
                    self._bus.send(self._cmd_queue.get_nowait())

            if gw_task in done:
                self._bus.send(gw_task.result())

            if on_step is not None:
                on_step()

    async def _start_gateway(self) -> None:
        if self._gw is not None:
            await self._gw.connect()
            if self._state.account.current is not None:
                self.spawn(self._exec_engine.sync())

        if self._on_started is not None:
            self._on_started()

    async def _stop_gateway(self) -> None:
        for task in list(self._bg_tasks):
            task.cancel()
        for task in list(self._bg_tasks):
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._bg_tasks.clear()

        if self._gw is not None:
            await self._gw.disconnect()

    def _on_asset_evict(self, iid: InstrumentId, asset: AnyAsset) -> None:
        self._data_engine.on_asset_evicted(iid, asset)

    def _on_select_venue(self, cmd: SelectVenue) -> None:
        if cmd.venue is self._venue:
            return

        self._venue = cmd.venue
        self._bus.publish(VenueChanged(cmd.venue))
        self.spawn(self._switch_venue(cmd.venue))

    async def _switch_venue(self, venue: Venue) -> None:
        await self._stop_gateway()
        self._data_engine.reset()
        self._exec_engine.reset()
        self._state.clear()
        self._state.account.set(None)

        self._gw = self._build_gateway(venue)
        self._data_engine.set_gateway(self._gw)
        self._exec_engine.set_gateway(self._gw)

        await self._start_gateway()

    async def _run_safe(self, coro: Coroutine[Any, Any, None]) -> None:
        try:
            await coro
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.exception(f"Kernel background task failed: {exc}")

    def _build_gateway(self, venue: Venue) -> Gateway:
        return self._ctx.svc.gateway.gateway(venue, sink=self)
