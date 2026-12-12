# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.storage.analytics_storage import AnalyticsStorage
from avin.storage.data import DataStorage
from avin.storage.instruments import InstrumentsStorage
from avin.storage.terminal import TerminalStorage
from avin.storage.watchlist import WatchlistStorage


@pytest.fixture
def data_storage(tmp_path: Path) -> DataStorage:
    return DataStorage(tmp_path / "market_data")


@pytest.fixture
def instruments_storage(tmp_path: Path) -> InstrumentsStorage:
    return InstrumentsStorage(tmp_path / "instruments")


@pytest.fixture
def watchlist_storage(tmp_path: Path) -> WatchlistStorage:
    return WatchlistStorage(tmp_path / "watchlist")


@pytest.fixture
def analytics_storage(tmp_path: Path) -> AnalyticsStorage:
    return AnalyticsStorage(tmp_path / "analytics")


@pytest.fixture
def terminal_storage(tmp_path: Path) -> TerminalStorage:
    return TerminalStorage(tmp_path / "terminal")
