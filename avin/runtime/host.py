# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import contextlib
import logging
import sys
import threading
from collections.abc import Callable, Iterator
from concurrent.futures import Future

from avin.domain.command.any import AnyCommand
from avin.domain.event.any import AnyEvent
from avin.runtime.context import Context
from avin.runtime.kernel.instance import Kernel

log = logging.getLogger(__name__)


class Host:
    """Host a runtime in a dedicated thread.

    Start and stop must be called from the same controlling thread.
    The host supports a single lifecycle.
    """

    def __init__(self, ctx: Context) -> None:
        self._ctx = ctx
        self._kernel = Kernel(ctx)

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._startup: Future[bool] = Future()

    def send_command(self, cmd: AnyCommand) -> None:
        log.debug(f"Host send command: {cmd}")
        assert self._loop is not None

        self._loop.call_soon_threadsafe(self._kernel.send_command, cmd)

    def drain_events(self) -> Iterator[AnyEvent]:
        return iter(self._kernel.outbox)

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

        try:
            await self._kernel.run(
                on_ready_cb=lambda: self._startup.set_result(True),
                notify_cb=notify_cb,
            )
            log.debug("Host loop exit")
        except BaseException as exc:
            self._handle_crash(exc)
        finally:
            await self._kernel.shutdown()

    def _handle_crash(self, exc: BaseException) -> None:
        if not self._startup.done():
            log.critical("Host startup failed")
            self._startup.set_exception(exc)
            return
