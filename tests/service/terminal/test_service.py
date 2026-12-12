# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.service.terminal.service import (
    TerminalService,
    _dec_hook,
    _enc_hook,
)
from avin.storage.terminal import TerminalStorage
from avin.workspace.terminal.session import TerminalSessionData
from tests._factories.instrument import make_iid


def test_terminal_service_crud_and_hooks(
    terminal_storage: TerminalStorage,
) -> None:
    svc = TerminalService(terminal_storage)

    assert svc.sessions() == []
    assert svc.is_exist("scalp") is False

    session = TerminalSessionData(
        name="scalp",
        venue=Venue.BYBIT,
        account="Main",
        watchlist="crypto",
        iid=make_iid("BYBIT.PERPETUAL.BTCUSDT"),
        tf=TimeFrame.M5,
        bars_count=300,
        tick_days=2,
    )
    svc.save(session)

    assert svc.is_exist("scalp") is True
    assert svc.sessions() == ["scalp"]

    loaded = svc.load("scalp")
    assert loaded == session

    # Проверка сохранения сессии с iid=None
    default_session = TerminalSessionData.default()
    svc.save(default_session)
    assert svc.load("default") == default_session

    svc.delete("scalp")
    assert svc.is_exist("scalp") is False

    with pytest.raises(NotImplementedError):
        _enc_hook(object())

    with pytest.raises(NotImplementedError):
        _dec_hook(int, "123")
