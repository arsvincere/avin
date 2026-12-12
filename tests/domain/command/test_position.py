# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.command.position import CloseAllPositions, ClosePosition
from tests._factories.instrument import make_iid


def test_position_commands_creation_and_immutability() -> None:
    iid = make_iid()
    cmd_close = ClosePosition(iid=iid)
    cmd_all = CloseAllPositions()

    assert cmd_close.iid == iid
    assert isinstance(cmd_all, CloseAllPositions)

    with pytest.raises(AttributeError):
        cmd_close.iid = iid  # type: ignore[misc]
