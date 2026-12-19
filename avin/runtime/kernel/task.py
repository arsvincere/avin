# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging
from collections.abc import Callable, Coroutine
from typing import Any, Protocol

log = logging.getLogger(__name__)


class Spawner(Protocol):
    def __call__[T](
        self,
        coro: Coroutine[Any, Any, T],
        on_done: Callable[[asyncio.Task[T]], None] | None = None,
    ) -> None: ...


class TaskManager:
    def __init__(self) -> None:
        self._tasks: set[asyncio.Task[Any]] = set()
        self._closed = False

    def spawn[T](
        self,
        coro: Coroutine[Any, Any, T],
        on_done: Callable[[asyncio.Task[T]], None] | None = None,
    ) -> None:
        if self._closed:
            coro.close()
            raise RuntimeError("TaskManager is closed")

        try:
            task = asyncio.create_task(coro)
        except BaseException:
            coro.close()
            raise

        self._tasks.add(task)
        task.add_done_callback(lambda task: self._on_done(task, on_done))

    async def shutdown(self) -> None:
        if asyncio.current_task() in self._tasks:
            raise RuntimeError(
                "Managed task cannot shut down its own TaskManager"
            )

        self._closed = True
        tasks = tuple(self._tasks)

        for task in tasks:
            task.cancel()

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
            await asyncio.sleep(0)

    def _on_done[T](
        self,
        task: asyncio.Task[T],
        on_done: Callable[[asyncio.Task[T]], None] | None,
    ) -> None:
        self._tasks.discard(task)

        if not task.cancelled():
            exc = task.exception()
            if exc is not None:
                log.error("Background task failed", exc_info=exc)

        if on_done is not None:
            try:
                on_done(task)
            except Exception, asyncio.CancelledError:
                log.exception("Task completion callback failed")
