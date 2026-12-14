# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Protocol

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.account.venue import Venue
from avin.domain.chrono.time_range import TimeRange
from avin.domain.market.money import Money
from avin.domain.order.fill import Fill
from avin.domain.order.order import AnyOrder
from avin.domain.port.base import BasePort


class ExecPort(BasePort, Protocol):
    @property
    def venue(self) -> Venue: ...

    async def fetch_accounts(self) -> list[Account]: ...
    async def fetch_balances(self, account_id: Id) -> list[Money]: ...
    async def fetch_orders(self, account_id: Id) -> list[AnyOrder]: ...
    async def fetch_positions(self, account_id: Id) -> list[Position]: ...
    async def fetch_orders_for(
        self,
        account_id: Id,
        time_range: TimeRange,
    ) -> list[AnyOrder]: ...
    async def fetch_fills_for(
        self,
        account_id: Id,
        time_range: TimeRange,
        filter_order_id: Id | None = None,
    ) -> list[Fill]: ...

    async def post_order(self, order: AnyOrder) -> None: ...
    async def amend_order(self, order: AnyOrder) -> None: ...
    async def cancel_order(self, order: AnyOrder) -> None: ...
