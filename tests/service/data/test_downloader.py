# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.day import Day
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.downloader import DataDownloader
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from tests._factories.instrument import make_symbol
from tests._factories.market import make_bars, make_tick
from tests._factories.time import make_range
from tests._fixtures.gateway import FakeGateway


async def test_downloader_bars_multi_year_and_year_filter(
    data_storage: DataStorage,
) -> None:
    gate = FakeGateway(provider=Provider.BYBIT)
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")

    # Неподдерживаемый тип данных
    gate.data_set = {MarketData.BAR_1H}
    dl = DataDownloader(data_storage, gate)
    with pytest.raises(ValueError, match="does not support Bar 1M"):
        await dl.download(symbol, MarketData.BAR_1M)

    # Когда available_range возвращает None -> пустой результат
    gate.default_range = None
    empty_res = await dl.download(symbol, MarketData.BAR_1H)
    assert empty_res.is_empty is True

    # Диапазон на стыке 2025 и 2026 годов
    gate.default_range = make_range(
        "2025-12-31 22:00:00", "2026-01-01 02:00:00"
    )
    bars_2025 = make_bars(2, start="2025-12-31 22:00:00", tf=TimeFrame.H1)
    bars_2026 = make_bars(2, start="2026-01-01 00:00:00", tf=TimeFrame.H1)
    gate.bars = [*bars_2025, *bars_2026]

    # Запрос за 2024 год (не пересекается с available_range) -> пусто
    out_of_range = await dl.download(symbol, MarketData.BAR_1H, year=Year(2024))
    assert out_of_range.is_empty is True

    # Запрос без фильтра по году скачает оба года и разложит по файлам
    res = await dl.download(symbol, MarketData.BAR_1H)
    assert len(res.packs) == 2
    assert res.total == 4

    df_2025 = data_storage.load_file(
        DataKey(Provider.BYBIT, symbol, MarketData.BAR_1H, Year(2025))
    )
    df_2026 = data_storage.load_file(
        DataKey(Provider.BYBIT, symbol, MarketData.BAR_1H, Year(2026))
    )
    assert DfMapper.to_bars(df_2025) == bars_2025
    assert DfMapper.to_bars(df_2026) == bars_2026

    # Если биржа вернула пустой список баров за год — файл не создаётся
    gate.bars = []
    no_bars_res = await dl.download(symbol, MarketData.BAR_1H, year=Year(2026))
    assert no_bars_res.is_empty is True


async def test_downloader_ticks_by_days(data_storage: DataStorage) -> None:
    gate = FakeGateway(provider=Provider.BYBIT)
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    dl = DataDownloader(data_storage, gate)

    gate.default_range = make_range(
        "2026-01-01 00:00:00", "2026-01-03 00:00:00"
    )
    t_day1 = make_tick("2026-01-01 12:00:00", price=100.0, qty=1.0)
    # На 2026-01-02 тиков нет — проверим ветку `if not ticks: continue`
    gate.ticks = [t_day1]

    res = await dl.download(symbol, MarketData.TICK)
    assert len(res.packs) == 1
    assert res.total == 1

    day1 = Day.from_key("2026-01-01")
    day2 = Day.from_key("2026-01-02")
    assert data_storage.is_exist(
        DataKey(Provider.BYBIT, symbol, MarketData.TICK, Year(2026), day1)
    )
    assert not data_storage.is_exist(
        DataKey(Provider.BYBIT, symbol, MarketData.TICK, Year(2026), day2)
    )
