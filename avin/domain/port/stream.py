# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence
from typing import Protocol

from avin.domain.command.port import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.data.provider import Provider
from avin.domain.port.base import BasePort


class StreamPort(BasePort, Protocol):
    @property
    def provider(self) -> Provider: ...

    async def sub_execution(self) -> None: ...
    async def unsub_execution(self) -> None: ...

    async def sub_bars(self, subs: Sequence[SubBars]) -> None: ...
    async def unsub_bars(self, subs: Sequence[UnsubBars]) -> None: ...

    async def sub_ticks(self, subs: Sequence[SubTicks]) -> None: ...
    async def unsub_ticks(self, subs: Sequence[UnsubTicks]) -> None: ...
