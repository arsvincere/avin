# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Protocol

from avin.domain.event.dto import OrderDto, PositionDto


class Adapter(Protocol):
    def adapt_order(self, dto: OrderDto) -> None: ...
    def adapt_position(self, dto: PositionDto) -> None: ...
