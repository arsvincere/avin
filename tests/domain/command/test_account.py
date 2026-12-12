# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.command.account import (
    SelectAccount,
    SyncAccount,
    SyncBalances,
    SyncOrders,
    SyncPositions,
)


def test_account_commands_creation_and_validation() -> None:
    cmd = SelectAccount(name="Bybit Main")
    assert cmd.name == "Bybit Main"

    with pytest.raises(ValueError, match="Account name cannot be empty"):
        SelectAccount(name="  \t ")

    assert isinstance(SyncAccount(), SyncAccount)
    assert isinstance(SyncBalances(), SyncBalances)
    assert isinstance(SyncOrders(), SyncOrders)
    assert isinstance(SyncPositions(), SyncPositions)

    with pytest.raises(AttributeError):
        cmd.name = "Other"  # type: ignore[misc]
