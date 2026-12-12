# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.order.order_status import OrderStatus


@pytest.mark.parametrize(
    "status",
    [OrderStatus.NEW, OrderStatus.POSTED, OrderStatus.PARTIAL],
)
def test_open_statuses(status: OrderStatus) -> None:
    assert status.is_open is True
    assert status.is_closed is False


@pytest.mark.parametrize(
    "status",
    [OrderStatus.FILLED, OrderStatus.CANCELED, OrderStatus.REJECTED],
)
def test_closed_statuses(status: OrderStatus) -> None:
    assert status.is_open is False
    assert status.is_closed is True


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (OrderStatus.NEW, OrderStatus.POSTED),
        (OrderStatus.NEW, OrderStatus.PARTIAL),
        (OrderStatus.NEW, OrderStatus.FILLED),
        (OrderStatus.NEW, OrderStatus.CANCELED),
        (OrderStatus.NEW, OrderStatus.REJECTED),
        (OrderStatus.POSTED, OrderStatus.PARTIAL),
        (OrderStatus.POSTED, OrderStatus.FILLED),
        (OrderStatus.POSTED, OrderStatus.CANCELED),
        (OrderStatus.POSTED, OrderStatus.REJECTED),
        (OrderStatus.PARTIAL, OrderStatus.PARTIAL),
        (OrderStatus.PARTIAL, OrderStatus.FILLED),
        (OrderStatus.PARTIAL, OrderStatus.CANCELED),
    ],
)
def test_can_set_allowed(current: OrderStatus, target: OrderStatus) -> None:
    assert current.can_set(target) is True


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (OrderStatus.NEW, OrderStatus.NEW),
        (OrderStatus.POSTED, OrderStatus.NEW),
        (OrderStatus.POSTED, OrderStatus.POSTED),
        (OrderStatus.PARTIAL, OrderStatus.NEW),
        (OrderStatus.PARTIAL, OrderStatus.POSTED),
        (OrderStatus.PARTIAL, OrderStatus.REJECTED),
        (OrderStatus.FILLED, OrderStatus.CANCELED),
        (OrderStatus.FILLED, OrderStatus.PARTIAL),
        (OrderStatus.CANCELED, OrderStatus.POSTED),
        (OrderStatus.CANCELED, OrderStatus.FILLED),
        (OrderStatus.REJECTED, OrderStatus.POSTED),
        (OrderStatus.REJECTED, OrderStatus.CANCELED),
    ],
)
def test_can_set_forbidden(current: OrderStatus, target: OrderStatus) -> None:
    assert current.can_set(target) is False


@pytest.mark.parametrize("member", list(OrderStatus))
def test_msgspec_roundtrip(member: OrderStatus) -> None:
    encoded = msgspec.json.encode(member)
    decoded = msgspec.json.decode(encoded, type=OrderStatus)
    assert decoded is member
