# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

import asyncio
import enum
from collections.abc import Callable, Coroutine
from typing import Any

from avin.core.bus import Bus
from avin.domain.command.any import AnyCommand
from avin.domain.event.any import AnyEvent
from avin.runtime.context import Context
from avin.runtime.engine.venue import VenueEngine
from avin.runtime.kernel.task import TaskManager
from avin.runtime.state.facade import State


class KernelStatus(enum.Enum):
    CREATED = enum.auto()
    STARTING = enum.auto()
    RUNNING = enum.auto()
    STOPPING = enum.auto()
    TEARING_DOWN = enum.auto()
    STOPPED = enum.auto()
    CRASHED = enum.auto()


class Kernel:
    def __init__(
        self,
        ctx: Context,
    ) -> None:
        self._ctx = ctx
        self._bus = Bus()
        self._state = State(max_assets=2000)  # TODO: 2000 -> config

        self._venue_engine = VenueEngine(
            bus=self._bus,
            state=self._state,
            spawn=self.spawn,
            sink=self,
            svc=ctx.svc.gateway,
        )

        self._task = TaskManager()
        self._queue: asyncio.Queue[AnyCommand | AnyEvent] = asyncio.Queue()
        self._status = KernelStatus.CREATED

    @property
    def bus(self) -> Bus:
        return self._bus

    @property
    def state(self) -> State:
        return self._state

    @property
    def status(self) -> KernelStatus:
        return self._status

    def send_command(self, cmd: AnyCommand) -> None:
        if self._status is not KernelStatus.RUNNING:
            raise RuntimeError(
                f"Cannot accept {type(cmd).__name__}: "
                f"kernel is {self._status.name}"
            )

        self._queue.put_nowait(cmd)

    def send_event(self, event: AnyEvent) -> None:
        if self._status is not KernelStatus.RUNNING:
            return  # поздние эвенты с гейта...

        self._queue.put_nowait(event)

    def spawn[T](
        self,
        coro: Coroutine[Any, Any, T],
        on_done: Callable[[asyncio.Task[T]], None] | None = None,
    ) -> None:
        self._task.spawn(coro, on_done)

    async def run(
        self,
        on_ready: Callable[[], None] | None = None,
    ) -> None:
        if self._status is not KernelStatus.CREATED:
            raise RuntimeError("Kernel has already been started")

        try:
            self._status = KernelStatus.STARTING

            # Startup.

            self._status = KernelStatus.RUNNING

            if on_ready is not None:
                on_ready()

            await self._main_loop()

        except BaseException:
            self._status = KernelStatus.CRASHED
            raise

    def stop(self) -> None:
        if self._status is not KernelStatus.RUNNING:
            raise RuntimeError("Kernel is not running")

        self._status = KernelStatus.STOPPING
        self._queue.shutdown(immediate=True)

    async def shutdown(self) -> None:
        if self._status not in (
            KernelStatus.CREATED,
            KernelStatus.STOPPING,
            KernelStatus.CRASHED,
        ):
            raise RuntimeError("Invalid kernel state for shutdown")

        crashed = self._status is KernelStatus.CRASHED
        self._status = KernelStatus.TEARING_DOWN

        try:
            self._queue.shutdown(immediate=True)
            await self._task.shutdown()
            await self._venue_engine.shutdown()
            self._state.clear()

            # Resource cleanup.

        except BaseException:
            self._status = KernelStatus.CRASHED
            raise

        self._status = (
            KernelStatus.CRASHED if crashed else KernelStatus.STOPPED
        )

    async def _main_loop(self) -> None:
        while True:
            try:
                msg = await self._queue.get()
            except asyncio.QueueShutDown:
                return

            self._bus.send(msg)
            self._queue.task_done()
            await asyncio.sleep(0)
