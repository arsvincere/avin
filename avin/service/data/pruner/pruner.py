# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.chrono.day import Day
from avin.domain.chrono.year import Year
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol
from avin.service.data.helper import collect_symbols
from avin.service.data.pruner.result import DataPruneResult
from avin.service.watchlist.service import WatchlistService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.data.toml import DataToml


class DataPruner:
    def __init__(
        self, storage: DataStorage, wl_svc: WatchlistService
    ) -> None:
        self._storage = storage
        self._wl_svc = wl_svc

    def prune(self, config: DataToml) -> DataPruneResult:
        allowed_bars: dict[tuple[Provider, Symbol, MarketData], Year] = {}
        allowed_ticks: dict[tuple[Provider, Symbol], Day] = {}

        for spec in config.groups:
            watchlists = [
                self._wl_svc.load(name) for name in spec.watchlist_names
            ]
            symbols = collect_symbols(spec, watchlists)

            for symbol in symbols:
                for rule in spec.download_bar:
                    key = (spec.provider, symbol, rule.data)
                    prev = allowed_bars.get(key)
                    if prev is None or rule.begin < prev:
                        allowed_bars[key] = rule.begin

                for rule in spec.convert_bar:
                    src_begin = spec.first_bar_year(rule.source)
                    assert src_begin is not None
                    key = (spec.provider, symbol, rule.target)
                    prev = allowed_bars.get(key)
                    if prev is None or src_begin < prev:
                        allowed_bars[key] = src_begin

                for rule in spec.download_tick:
                    key = (spec.provider, symbol)
                    prev = allowed_ticks.get(key)
                    if prev is None or rule.begin < prev:
                        allowed_ticks[key] = rule.begin

        removed: list[tuple[DataKey, int]] = []
        for file_key in self._storage.keys():
            if _is_allowed_key(file_key, allowed_bars, allowed_ticks):
                continue

            removed.append((file_key, self._storage.size(file_key)))
            self._storage.delete(file_key)

        return DataPruneResult(tuple(removed))


def _is_allowed_key(
    key: DataKey,
    allowed_bars: dict[tuple[Provider, Symbol, MarketData], Year],
    allowed_ticks: dict[tuple[Provider, Symbol], Day],
) -> bool:
    assert key.provider is not None
    assert key.symbol is not None
    assert key.md is not None
    assert key.year is not None

    if key.md.is_bar:
        begin_year = allowed_bars.get((key.provider, key.symbol, key.md))
        return begin_year is not None and key.year >= begin_year

    if key.md.is_tick:
        assert key.day is not None
        begin_day = allowed_ticks.get((key.provider, key.symbol))
        return begin_day is not None and key.day >= begin_day

    return False
