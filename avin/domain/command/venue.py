# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.venue import Venue
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.time.timeframe import TimeFrame


# ── Venue ───────────────────────────────────────────────────────────────────
class ConnectVenue(msgspec.Struct, frozen=True):
    venue: Venue


class DisconnectVenue(msgspec.Struct, frozen=True):
    venue: Venue


type VenueCommand = ConnectVenue | DisconnectVenue


# ── Account ─────────────────────────────────────────────────────────────────
class SyncAccounts(msgspec.Struct, frozen=True):
    venue: Venue


class SyncBalances(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


class SyncOrders(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


class SyncPositions(msgspec.Struct, frozen=True):
    venue: Venue
    account: Account


type AccountCommand = SyncAccounts | SyncBalances | SyncOrders | SyncPositions


# ── Position ────────────────────────────────────────────────────────────────
class ClosePosition(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id
    iid: InstrumentId


class CloseAllPositions(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id


type PositionCommand = ClosePosition | CloseAllPositions


# ── Order ───────────────────────────────────────────────────────────────────
class PostOrder(msgspec.Struct, frozen=True):
    order: AnyOrder

    def __post_init__(self) -> None:
        if self.order.status is not OrderStatus.NEW:
            raise ValueError(
                f"Can only post order in NEW status, got {self.order.status}"
            )


class AmendOrder(msgspec.Struct, frozen=True):
    order: LimitOrder | StopOrder | StopLimitOrder
    qty: Quantity | None
    price: Price | None
    stop_price: Price | None
    exec_price: Price | None

    def __post_init__(self) -> None:
        if not self.order.is_open:
            raise ValueError(
                f"Cannot amend closed order in status {self.order.status}"
            )

        if (
            self.qty is None
            and self.price is None
            and self.stop_price is None
            and self.exec_price is None
        ):
            raise ValueError("AmendOrder requires at least one changed field")

        if self.qty is not None and self.qty.is_zero:
            raise ValueError(f"Order quantity must be > 0, got {self.qty}")


class CancelOrder(msgspec.Struct, frozen=True):
    order: AnyOrder

    def __post_init__(self) -> None:
        if not self.order.is_open:
            raise ValueError(
                f"Cannot cancel closed order in status {self.order.status}"
            )


class CancelOrders(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id
    iid: InstrumentId


class CancelAllOrders(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id


type OrderCommand = (
    PostOrder | AmendOrder | CancelOrder | CancelOrders | CancelAllOrders
)


# ── Subscription ────────────────────────────────────────────────────────────
class SubBars(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    tf: TimeFrame

    def key(self) -> tuple[Venue, InstrumentId, TimeFrame]:
        return (self.venue, self.iid, self.tf)


class UnsubBars(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    tf: TimeFrame

    def key(self) -> tuple[Venue, InstrumentId, TimeFrame]:
        return (self.venue, self.iid, self.tf)


class SubTicks(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId


class UnsubTicks(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId


class SubBook(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId
    depth: int

    def __post_init__(self) -> None:
        if self.depth <= 0:
            raise ValueError(f"Book depth must be positive, got {self.depth}")


class UnsubBook(msgspec.Struct, frozen=True):
    venue: Venue
    iid: InstrumentId


type SubscriptionCommand = (
    SubBars | UnsubBars | SubTicks | UnsubTicks | SubBook | UnsubBook
)
