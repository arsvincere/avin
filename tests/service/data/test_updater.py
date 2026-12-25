# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.day import Day
from avin.domain.time.time import DAY, HOUR, Time
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.updater import DataUpdater
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from tests._factories.instrument import make_symbol
from tests._factories.market import make_bar, make_tick
from tests._fixtures.gateway import FakeGateway


async def test_updater_bars_and_ticks_incremental(
    data_storage: DataStorage,
) -> None:
    gate = FakeGateway(provider=Provider.BYBIT)
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    updater = DataUpdater(data_storage, gate)

    # Несовпадение провайдера в prefix
    with pytest.raises(ValueError, match="does not match prefix"):
        await updater.update(DataKey(Provider.TBANK))

    # Неподдерживаемый провайдером тип данных пропускается
    gate.data_set = {MarketData.BAR_1H, MarketData.TICK}
    m3_key = DataKey(Provider.BYBIT, symbol, MarketData.ORDER_STATS, Year(2026))
    data_storage.save_file(
        m3_key,
        DfMapper.from_bars([make_bar("2026-01-01 00:00:00")]),
    )

    # Сохраняем 1 бар за позапрошлый час (относительно текущего времени)
    now_hour = TimeFrame.H1.begin_frame(Time.now())
    old_bar_t = Time(now_hour.ts - 2 * HOUR)
    new_bar_t = Time(now_hour.ts - HOUR)
    year = Year.from_time(old_bar_t)

    old_bar = make_bar(old_bar_t, c=100.0)
    new_bar = make_bar(new_bar_t, c=105.0)
    bar_year_key = DataKey(Provider.BYBIT, symbol, MarketData.BAR_1H, year)
    data_storage.save_file(bar_year_key, DfMapper.from_bars([old_bar]))
    gate.bars = [new_bar]

    # Сохраняем тики за позавчера, чтобы обновился вчерашний день
    today_begin = Day.from_time(Time.now()).begin
    day_before_yesterday = Day(Time(today_begin.ts - 2 * DAY))
    yesterday = Day(Time(today_begin.ts - DAY))

    old_tick = make_tick(
        Time(day_before_yesterday.begin.ts + HOUR), price=100.0
    )
    new_tick = make_tick(Time(yesterday.begin.ts + HOUR), price=102.0)

    data_storage.save_file(
        DataKey(
            Provider.BYBIT,
            symbol,
            MarketData.TICK,
            day_before_yesterday.year,
            day_before_yesterday,
        ),
        DfMapper.from_ticks([old_tick]),
    )
    gate.ticks = [new_tick]

    res = await updater.update()
    assert len(res.items) == 2
    assert res.total == 2

    # Проверяем, что новый бар склеился со старым в том же годовом файле
    updated_bars = DfMapper.to_bars(data_storage.load_file(bar_year_key))
    assert updated_bars == [old_bar, new_bar]

    # Проверяем, что для вчерашнего дня создался новый дневной файл тиков
    yesterday_key = DataKey(
        Provider.BYBIT, symbol, MarketData.TICK, yesterday.year, yesterday
    )
    assert data_storage.is_exist(yesterday_key) is True
    assert DfMapper.to_ticks(data_storage.load_file(yesterday_key)) == [
        new_tick
    ]

    # Повторный запуск: всё уже актуально (begin >= end) -> пустой результат
    second_res = await updater.update()
    assert second_res.is_empty is True


async def test_updater_handles_empty_gate_responses(
    data_storage: DataStorage,
) -> None:
    gate = FakeGateway(provider=Provider.BYBIT)
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    updater = DataUpdater(data_storage, gate)

    now_hour = TimeFrame.H1.begin_frame(Time.now())
    old_bar_t = Time(now_hour.ts - 2 * HOUR)
    year = Year.from_time(old_bar_t)
    data_storage.save_file(
        DataKey(Provider.BYBIT, symbol, MarketData.BAR_1H, year),
        DfMapper.from_bars([make_bar(old_bar_t)]),
    )

    today_begin = Day.from_time(Time.now()).begin
    d_old = Day(Time(today_begin.ts - 2 * DAY))
    data_storage.save_file(
        DataKey(Provider.BYBIT, symbol, MarketData.TICK, d_old.year, d_old),
        DfMapper.from_ticks([make_tick(Time(d_old.begin.ts + HOUR))]),
    )

    # Биржа не вернула новых данных
    gate.bars = []
    gate.ticks = []

    res = await updater.update()
    assert res.is_empty is True
