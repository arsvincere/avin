# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.time import HOUR, Time
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.syncer.step import (
    ConvertStep,
    DownloadStep,
    UpdateStep,
)
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from tests._factories.instrument import make_symbol
from tests._factories.market import make_bar, make_bars
from tests._factories.time import make_range
from tests._fixtures.gateway import FakeGateway


async def test_download_step_apply(data_storage: DataStorage) -> None:
    gate = FakeGateway(provider=Provider.BYBIT)
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    gate.default_range = make_range(
        "2026-01-01 00:00:00", "2026-01-01 02:00:00"
    )
    gate.bars = make_bars(2, start="2026-01-01 00:00:00", tf=TimeFrame.H1)

    step = DownloadStep(data_storage)
    t_2026 = DownloadTask(Provider.BYBIT, symbol, MarketData.BAR_1H, Year(2026))
    t_2025 = DownloadTask(Provider.BYBIT, symbol, MarketData.BAR_1H, Year(2025))

    done = await step.apply(gate, [t_2026, t_2025])
    assert done == [t_2026]


async def test_update_step_apply(data_storage: DataStorage) -> None:
    gate = FakeGateway(provider=Provider.BYBIT)
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")

    now_hour = TimeFrame.H1.begin_frame(Time.now())
    old_t = Time(now_hour.ts - 2 * HOUR)
    new_t = Time(now_hour.ts - HOUR)
    year = Year.from_time(old_t)

    data_storage.save_file(
        DataKey(Provider.BYBIT, symbol, MarketData.BAR_1H, year),
        DfMapper.from_bars([make_bar(old_t)]),
    )
    gate.bars = [make_bar(new_t)]

    step = UpdateStep(data_storage)
    task = UpdateTask(Provider.BYBIT, symbol, MarketData.BAR_1H)

    assert await step.apply(gate, [task]) == [task]
    # Повторно — новых баров нет
    assert await step.apply(gate, [task]) == []


def test_convert_step_apply(data_storage: DataStorage) -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    step = ConvertStep(data_storage)
    task = ConvertTask(
        Provider.BYBIT,
        symbol,
        MarketData.BAR_1M,
        MarketData.BAR_5M,
        Year(2026),
    )

    # Когда исходного файла нет — возвращает пустой список
    assert step.apply([task]) == []

    # Когда файл есть — упирается в заглушку конвертера
    data_storage.save_file(
        task.source_key,
        DfMapper.from_bars(
            make_bars(5, start="2026-01-01 00:00:00", tf=TimeFrame.M1)
        ),
    )
    with pytest.raises(NotImplementedError):
        step.apply([task])
