# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import contextlib
import logging
import sys
import threading
from collections.abc import Callable
from concurrent.futures import Future

from avin.core.msg import AvinCritical
from avin.runtime.context import Context
from avin.runtime.inbox import Inbox
from avin.runtime.kernel.instance import Kernel
from avin.runtime.outbox import Outbox

log = logging.getLogger(__name__)


class Host:
    """Host a runtime in a dedicated thread.

    Start and stop must be called from the same controlling thread.
    The host supports a single lifecycle.
    """

    def __init__(self, ctx: Context) -> None:
        self._ctx = ctx
        self._kernel = Kernel(ctx)
        self._inbox = Inbox(self._kernel.command_sink)
        self._outbox = Outbox(self._kernel.bus)

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._startup: Future[bool] = Future()

    @property
    def inbox(self) -> Inbox:
        return self._inbox

    @property
    def outbox(self) -> Outbox:
        return self._outbox

    def start(self, notify_cb: Callable[[], None]) -> None:
        log.debug("Host.start()")
        assert self._thread is None

        self._thread = threading.Thread(
            target=self._thread_main,
            args=(notify_cb,),
            name=self._ctx.mode,
            daemon=False,
        )
        self._thread.start()

        exc = self._startup.exception()
        if exc is not None:
            self._thread.join()
            raise exc

    def stop(self) -> None:
        log.debug("Host.stop()")
        if self._thread is None:
            return

        if self._thread.is_alive():
            assert self._loop is not None
            with contextlib.suppress(RuntimeError):
                self._loop.call_soon_threadsafe(self._kernel.stop)

        self._thread.join()
        log.debug("Host end")

    def _thread_main(self, notify_cb: Callable[[], None]) -> None:
        log.debug("Host._thread_main(...)")
        if sys.platform == "win32":
            asyncio.run(self._async_main(notify_cb))
            return

        import uvloop

        uvloop.run(self._async_main(notify_cb))

    async def _async_main(self, notify_cb: Callable[[], None]) -> None:
        log.debug("Host._async_main(...)")
        self._loop = asyncio.get_running_loop()
        self._outbox.start(notify_cb)
        self._inbox.start(self._loop)

        try:
            await self._kernel.run(
                on_ready_callback=lambda: self._startup.set_result(True),
                on_step_callback=self._outbox.flush,
            )
            log.debug("Host loop exit")
        except BaseException as exc:
            self._handle_crash(exc)
        finally:
            self._inbox.stop()
            await self._kernel.shutdown()
            self._outbox.stop()

    def _handle_crash(self, exc: BaseException) -> None:
        if not self._startup.done():
            log.critical("Host startup failed")
            self._startup.set_exception(exc)
            return

        log.critical("Host crashed", exc_info=exc)
        event = AvinCritical(message="Host crashed", detail=str(exc))
        self._outbox.push(event)
        self._outbox.flush()
