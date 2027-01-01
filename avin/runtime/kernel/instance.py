# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import enum
import logging
from collections.abc import Callable, Coroutine
from typing import Any

from avin.core.bus import Bus
from avin.core.msg import AvinCritical
from avin.domain.command.any import AnyCommand
from avin.domain.event.any import AnyEvent
from avin.runtime.context import Context
from avin.runtime.engine.data.engine import DataEngine
from avin.runtime.engine.exec.engine import ExecEngine
from avin.runtime.engine.port.engine import PortEngine
from avin.runtime.kernel.outbox import Outbox
from avin.runtime.kernel.task import TaskManager
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class KernelStatus(enum.StrEnum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    STOPPED = "STOPPED"


class Kernel:
    def __init__(self, ctx: Context) -> None:
        self._ctx = ctx
        self._bus = Bus()
        self._state = State(max_assets=ctx.wsp.cfg.live.max_cached_assets)
        self._task = TaskManager()
        self._outbox = Outbox(self._bus)
        self._queue: asyncio.Queue[AnyCommand | AnyEvent] = asyncio.Queue()

        self._data_engine = DataEngine(
            ctx=self._ctx,
            bus=self._bus,
            state=self._state,
            spawn=self.spawn,
        )
        self._exec_engine = ExecEngine(
            _ctx=self._ctx,
            bus=self._bus,
            state=self._state,
            spawn=self.spawn,
            outbox=self._outbox,
        )
        self._port_engine = PortEngine(
            ctx=self._ctx,
            bus=self._bus,
            state=self._state,
            spawn=self.spawn,
            event_sink=self,
        )

        self._status = KernelStatus.CREATED

    @property
    def outbox(self) -> Outbox:
        return self._outbox

    def send_command(self, cmd: AnyCommand) -> None:
        if self._status is not KernelStatus.RUNNING:
            log.warning(f"Kernel is {self._status}, command ignored: {cmd}")
            return

        self._queue.put_nowait(cmd)

    def send_event(self, event: AnyEvent) -> None:
        if self._status is not KernelStatus.RUNNING:
            log.warning(f"Kernel is {self._status}, event ignored: {event}")
            return

        self._queue.put_nowait(event)

    def spawn[T](
        self,
        coro: Coroutine[Any, Any, T],
        on_done: Callable[[asyncio.Task[T]], None] | None = None,
    ) -> None:
        self._task.spawn(coro, on_done)

    async def run(
        self,
        on_ready_cb: Callable[[], None],
        notify_cb: Callable[[], None],
    ) -> None:
        log.debug("Kernel.run(...)")
        assert self._status is KernelStatus.CREATED

        self._status = KernelStatus.RUNNING
        self._outbox.start(notify_cb)
        on_ready_cb()

        try:
            await self._main_loop(notify_cb)
        except BaseException as exc:
            self._handle_crash(exc)
        finally:
            self._status = KernelStatus.STOPPED

    def stop(self) -> None:
        log.debug("Kernel.stop()")
        if self._status is not KernelStatus.RUNNING:
            return

        self._status = KernelStatus.STOPPED
        self._queue.shutdown(immediate=True)

        log.debug(f"Kernel status: {self._status}")

    async def shutdown(self) -> None:
        log.debug("Kernel.shutdown()")
        self._status = KernelStatus.STOPPED
        self._queue.shutdown(immediate=True)

        await self._port_engine.shutdown()
        await self._task.shutdown()
        self._exec_engine.shutdown()
        self._data_engine.shutdown()
        self._state.clear()
        self._outbox.stop()

    async def _main_loop(self, on_step_callback: Callable[[], None]) -> None:
        log.debug("Kernel._main_loop(...)")
        while self._status is KernelStatus.RUNNING:
            try:
                msg = await self._queue.get()
            except asyncio.queues.QueueShutDown:
                log.debug("Kernel main_loop exit")
                return

            log.debug(f"Kernel: {msg}")
            self._bus.send(msg)
            self._queue.task_done()
            on_step_callback()  # TODO: ? а если хендлеры сами...???

            await asyncio.sleep(0)

        log.debug("Kernel main_loop exit")

    def _handle_crash(self, exc: BaseException) -> None:
        log.critical("Kernel crashed", exc_info=exc)
        event = AvinCritical(message="Kernel crashed", detail=str(exc))
        self._outbox.push(event)
        self._outbox.flush()
