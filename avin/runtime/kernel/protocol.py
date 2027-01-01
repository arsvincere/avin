# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any, Protocol


class Spawner(Protocol):
    def __call__[T](
        self,
        coro: Coroutine[Any, Any, T],
        on_done: Callable[[asyncio.Task[T]], None] | None = None,
    ) -> None: ...


class Flusher(Protocol):
    def __call__(self) -> None: ...
