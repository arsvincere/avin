# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.command.position import CloseAllPositions, ClosePosition
from tests._factories.instrument import make_symbol


def test_position_commands_creation_and_immutability() -> None:
    symbol = make_symbol()
    cmd_close = ClosePosition(symbol=symbol)
    cmd_all = CloseAllPositions()

    assert cmd_close.symbol == symbol
    assert isinstance(cmd_all, CloseAllPositions)

    with pytest.raises(AttributeError):
        cmd_close.symbol = symbol  # type: ignore[misc]
