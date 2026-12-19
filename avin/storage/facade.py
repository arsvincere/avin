# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

from avin.storage.analytics_storage import AnalyticsStorage
from avin.storage.data import DataStorage
from avin.storage.instruments import InstrumentsStorage
from avin.storage.terminal import TerminalStorage
from avin.storage.watchlist import WatchlistStorage


class Storage:
    @staticmethod
    def instrument(root: Path) -> InstrumentsStorage:
        return InstrumentsStorage(root)

    @staticmethod
    def market_data(root: Path) -> DataStorage:
        return DataStorage(root)

    @staticmethod
    def analytics(root: Path) -> AnalyticsStorage:
        return AnalyticsStorage(root)

    @staticmethod
    def watchlist(root: Path) -> WatchlistStorage:
        return WatchlistStorage(root)

    @staticmethod
    def terminal(root: Path) -> TerminalStorage:
        return TerminalStorage(root)
