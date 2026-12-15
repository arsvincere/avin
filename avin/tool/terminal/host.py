# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import contextlib
import logging
import threading
from collections.abc import Callable
from concurrent.futures import Future

from avin.runtime.context import Context
from avin.runtime.kernel import Kernel
from avin.tool.terminal.inbox import TerminalInbox
from avin.tool.terminal.outbox import TerminalOutbox
from avin.tool.terminal.session import TerminalSession
from avin.workspace.terminal.session import TerminalSessionData

log = logging.getLogger(__name__)


class TerminalHost:
    """Host a terminal runtime in a dedicated thread.

    Start and stop must be called from the same controlling thread.
    The host supports a single lifecycle.
    """

    def __init__(
        self,
        ctx: Context,
        session_data: TerminalSessionData,
    ) -> None:
        self._kernel = Kernel(
            ctx=ctx,
            venue=session_data.venue,
        )
        self._session = TerminalSession.build(
            data=session_data,
            ctx=ctx,
            bus=self._kernel.bus,
            state=self._kernel.state,
            spawn=self._kernel.spawn,
        )
        self._inbox = TerminalInbox()
        self._outbox = TerminalOutbox(self._kernel.bus, self._session)

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._startup: Future[None] = Future()
        self._shutdown: Future[TerminalSessionData] = Future()
        self._stop_called = False

    @property
    def inbox(self) -> TerminalInbox:
        return self._inbox

    @property
    def outbox(self) -> TerminalOutbox:
        return self._outbox

    def start(self, notify_cb: Callable[[], None]) -> None:
        if self._thread is not None:
            raise RuntimeError("TerminalHost has already been started")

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

    def stop(self) -> TerminalSessionData:
        if not self._startup.done():
            raise RuntimeError("TerminalHost has not started")

        if self._startup.exception() is not None:
            raise RuntimeError("TerminalHost startup failed")

        if self._stop_called:
            raise RuntimeError("TerminalHost has already been stopped")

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

        return self._shutdown.result(timeout=0)

    def _run_thread(self, notify_cb: Callable[[], None]) -> None:
        try:
            session_data = asyncio.run(self._run_loop(notify_cb))
            if not self._startup.done():
                raise RuntimeError("TerminalHost exited before startup")

        except BaseException as exc:
            if not self._startup.done():
                self._startup.set_exception(exc)
            else:
                self._shutdown.set_exception(exc)
                log.exception("TerminalHost crashed")

        else:
            self._shutdown.set_result(session_data)

    async def _run_loop(
        self,
        notify_cb: Callable[[], None],
    ) -> TerminalSessionData:
        self._loop = asyncio.get_running_loop()

        async with contextlib.AsyncExitStack() as stack:
            self._outbox.start(notify_cb)
            stack.callback(self._outbox.stop)

            stack.push_async_callback(self._kernel.shutdown)
            await self._kernel.start()

            self._inbox.start(self._loop, self._kernel)
            stack.callback(self._inbox.stop)

            await self._kernel.run_loop(
                on_ready=lambda: self._startup.set_result(None),
                on_step=self._outbox.flush,
            )

        return self._session.to_data()
