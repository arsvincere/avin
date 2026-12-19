# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import contextlib
import logging
import threading
from collections.abc import Callable
from concurrent.futures import Future

import uvloop

from avin.domain.command.protocol import CommandSink
from avin.domain.event.protocol import EventSource
from avin.runtime.context import Context
from avin.runtime.inbox import Inbox
from avin.runtime.kernel.facade import Kernel
from avin.runtime.outbox import Outbox
from avin.workspace.terminal.session import TerminalSessionData

log = logging.getLogger(__name__)


class LiveHost:
    """Host a live runtime in a dedicated thread.

    Start and stop must be called from the same controlling thread.
    The host supports a single lifecycle.
    """

    def __init__(
        self,
        ctx: Context,
    ) -> None:
        self._ctx = ctx
        self._kernel = Kernel(ctx)
        self._inbox = Inbox(self._kernel)
        self._outbox = Outbox(self._kernel.bus)

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._startup: Future[bool] = Future()
        self._shutdown: Future[TerminalSessionData] = Future()
        self._stop_called = False

    @property
    def inbox(self) -> CommandSink:
        return self._inbox

    @property
    def outbox(self) -> EventSource:
        return self._outbox

    def start(self, notify_cb: Callable[[], None]) -> None:
        log.debug("called LiveHost.start()")

        if self._thread is not None:
            raise RuntimeError("LiveHost has already been started")

        self._thread = threading.Thread(
            target=self._run_thread,
            args=(notify_cb,),
            name="avin-terminal",
            daemon=False,
        )
        self._thread.start()

        # блокирует вызывающий поток до завершения Future
        exc = self._startup.exception()

        if exc is not None:
            self._thread.join()
            raise exc

    def stop(self) -> None:
        log.debug("called LiveHost.stop()")

        if not self._startup.done():
            raise RuntimeError("LiveHost has not started")
        if self._startup.exception() is not None:
            raise RuntimeError("LiveHost startup failed")
        if self._stop_called:
            raise RuntimeError("LiveHost has already been stopped")

        self._stop_called = True

        assert self._thread is not None
        assert self._loop is not None

        if not self._shutdown.done():
            try:
                self._loop.call_soon_threadsafe(self._kernel.stop)
            except RuntimeError:
                # The worker may have closed the event loop after the check.
                if not self._loop.is_closed():
                    raise

        self._thread.join()

        session_data = self._shutdown.result(timeout=0)
        self._ctx.svc.terminal.save(session_data)
        log.debug("LiveHost stop ok")

    def _run_thread(self, notify_cb: Callable[[], None]) -> None:
        log.debug("called LiveHost._run_thread(...)")

        try:
            session_data = uvloop.run(self._run_loop(notify_cb))
            if not self._startup.done():
                raise RuntimeError("LiveHost exited before startup")

        except BaseException as exc:
            if not self._startup.done():
                self._startup.set_exception(exc)
            else:
                self._shutdown.set_exception(exc)
                log.exception("LiveHost crashed")

        else:
            self._shutdown.set_result(session_data)

    async def _run_loop(
        self,
        notify_cb: Callable[[], None],
    ) -> TerminalSessionData:
        log.debug("called LiveHost._run_loop(...)")

        self._loop = asyncio.get_running_loop()

        async with contextlib.AsyncExitStack() as stack:
            self._outbox.start(notify_cb)
            stack.callback(self._outbox.stop)

            stack.push_async_callback(self._kernel.shutdown)

            self._inbox.start(self._loop)
            stack.callback(self._inbox.stop)

            await self._kernel.run(
                on_ready_callback=lambda: self._startup.set_result(True),
                on_step_callback=self._outbox.flush,
            )

        log.debug("LiveHost loop exit")
        return TerminalSessionData.default()  # TODO: заглушка...
