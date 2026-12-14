# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum


class OrderStatus(enum.StrEnum):
    # Статус TRIGGERED существует только для передачи OrderDto из порта
    # сам ордер в текущей модели никогда не может находиться в этом
    # статусе. При получении OrderDto со статусом TRIGGERED вызывается
    # order.trigger() который требует ордер в статусе POSTED и возвращает
    # новый маркет или лимит ордер в статусе POSTED.
    NEW = "new"
    SUBMITTED = "submitted"
    POSTED = "posted"
    TRIGGERED = "triggered"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELED = "canceled"
    REJECTED = "rejected"

    @property
    def is_pending(self) -> bool:
        return self in _PENDING_STATUSES

    @property
    def is_active(self) -> bool:
        return self in _ACTIVE_STATUSES

    @property
    def is_closed(self) -> bool:
        return self in _CLOSED_STATUSES

    def can_set(self, target: OrderStatus) -> bool:
        return target in _TRANSITIONS[self]


_PENDING_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.NEW,
        OrderStatus.SUBMITTED,
    }
)

_ACTIVE_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.POSTED,
        OrderStatus.TRIGGERED,
        OrderStatus.PARTIAL,
    }
)

_CLOSED_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.FILLED,
        OrderStatus.CANCELED,
        OrderStatus.REJECTED,
    }
)

_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.NEW: frozenset(
        {
            OrderStatus.SUBMITTED,
        }
    ),
    OrderStatus.SUBMITTED: frozenset(
        {
            OrderStatus.POSTED,
            OrderStatus.PARTIAL,
            OrderStatus.FILLED,
            OrderStatus.REJECTED,
        }
    ),
    OrderStatus.POSTED: frozenset(
        {
            OrderStatus.PARTIAL,
            OrderStatus.FILLED,
            OrderStatus.CANCELED,
        }
    ),
    OrderStatus.PARTIAL: frozenset(
        {
            OrderStatus.PARTIAL,
            OrderStatus.FILLED,
            OrderStatus.CANCELED,
        }
    ),
    OrderStatus.FILLED: frozenset(),
    OrderStatus.CANCELED: frozenset(),
    OrderStatus.REJECTED: frozenset(),
}
