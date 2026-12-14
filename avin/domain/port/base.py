# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Protocol


class BasePort(Protocol):
    async def connect(self) -> None: ...
    async def disconnect(self) -> None: ...
