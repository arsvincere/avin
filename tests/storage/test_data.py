# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import polars as pl
import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.day import Day
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.year import Year
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from tests._factories.instrument import make_symbol

_SYMBOL = make_symbol("MOEX.SHARE.SBER")


def _sample_bar_df(timestamps: list[int]) -> pl.DataFrame:
    rows = [
        {
            "datetime": str(Time(ts)),
            "open": 100.0,
            "high": 105.0,
            "low": 99.0,
            "close": 102.0,
            "volume": 1000.0,
            "timestamp": ts,
        }
        for ts in timestamps
    ]
    return pl.DataFrame(rows, schema=DfMapper.BAR_SCHEMA)


def _sample_tick_df(timestamps: list[int]) -> pl.DataFrame:
    rows = [
        {
            "datetime": str(Time(ts)),
            "side": 1,
            "price": 100.0,
            "qty": 2.0,
            "amount": 200.0,
            "timestamp": ts,
        }
        for ts in timestamps
    ]
    return pl.DataFrame(rows, schema=DfMapper.TICK_SCHEMA)


def test_save_load_and_is_exist(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    key = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2025))
    t1 = Time.from_str("2025-01-10 10:00:00")
    t2 = Time.from_str("2025-01-10 10:01:00")
    df = _sample_bar_df([t1.ts, t2.ts])

    assert not storage.is_exist(key)

    storage.save_file(key, df)

    assert storage.is_exist(key)
    assert storage.is_exist(DataKey(Provider.TBANK))
    loaded = storage.load_file(key)
    assert loaded.equals(df)


def test_save_and_load_validation_errors(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    dir_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M)
    file_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2025))

    with pytest.raises(ValueError, match="Expected file key"):
        storage.save_file(dir_key, _sample_bar_df([1_000_000_000]))

    empty_df = pl.DataFrame(schema=DfMapper.BAR_SCHEMA)
    with pytest.raises(ValueError, match="empty DataFrame"):
        storage.save_file(file_key, empty_df)

    with pytest.raises(ValueError, match="Expected file key"):
        storage.load_file(dir_key)

    with pytest.raises(FileNotFoundError, match="MarketData file not found"):
        storage.load_file(file_key)


def test_available_years_days_and_last_time(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    bar_md = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M)
    tick_md = DataKey(Provider.TBANK, _SYMBOL, MarketData.TICK)

    assert storage.available_years(bar_md) == []
    assert storage.available_years(tick_md) == []
    assert storage.available_days(tick_md) == []
    assert storage.available_days(tick_md + Year(2025)) == []
    assert storage.last_time(bar_md) is None
    assert storage.last_time(tick_md) is None
    assert storage.last_time(tick_md + Year(2025)) is None

    k2026 = bar_md + Year(2026)
    k2024 = bar_md + Year(2024)
    t_2024 = Time.from_str("2024-12-31 18:00:00")
    t_2026_first = Time.from_str("2026-01-05 10:00:00")
    t_2026_last = Time.from_str("2026-03-15 14:30:00")

    storage.save_file(
        k2026, _sample_bar_df([t_2026_first.ts, t_2026_last.ts])
    )
    storage.save_file(k2024, _sample_bar_df([t_2024.ts]))

    assert storage.available_years(bar_md) == [Year(2024), Year(2026)]
    assert storage.last_time(bar_md) == t_2026_last

    # Ticks by days
    d1 = Day.from_key("2025-01-10")
    d2 = Day.from_key("2025-01-11")
    t_d1 = Time.from_str("2025-01-10 12:00:00")
    t_d2 = Time.from_str("2025-01-11 18:45:00")
    storage.save_file(tick_md + d1, _sample_tick_df([t_d1.ts]))
    storage.save_file(tick_md + d2, _sample_tick_df([t_d2.ts]))

    # Пустая директория года без файлов
    (tmp_path / (tick_md + Year(2026)).path()).mkdir(parents=True)

    assert storage.available_years(tick_md) == [Year(2025), Year(2026)]
    assert storage.available_days(tick_md + Year(2025)) == [d1, d2]
    assert storage.available_days(tick_md) == [d1, d2]
    assert storage.last_time(tick_md + Year(2025)) == t_d2
    assert storage.last_time(tick_md) == t_d2

    # Ошибки типов ключей
    with pytest.raises(ValueError, match="Expected market data directory"):
        storage.available_years(DataKey(Provider.TBANK, _SYMBOL))

    with pytest.raises(ValueError, match="Expected TICK market data key"):
        storage.available_days(bar_md)

    with pytest.raises(ValueError, match="Expected md or year DataKey"):
        storage.available_days(tick_md + d1)

    with pytest.raises(ValueError, match="Cannot resolve last file"):
        storage.last_time(DataKey(Provider.TBANK, _SYMBOL))


def test_last_time_corrupted_empty_parquet_raises(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    dir_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M)
    file_key = dir_key + Year(2025)

    path = tmp_path / file_key.path()
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(schema=DfMapper.BAR_SCHEMA).write_parquet(path)

    with pytest.raises(ValueError, match="Empty parquet file"):
        storage.last_time(dir_key)


def test_delete_file_dir_and_root_prunes_empty_dirs(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    k2024 = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2024))
    k2025 = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2025))
    k_bybit = DataKey(
        Provider.BYBIT,
        make_symbol("BYBIT.PERPETUAL.BTCUSDT"),
        MarketData.BAR_1H,
        Year(2025),
    )
    ts = Time.from_str("2025-01-10 10:00:00").ts

    storage.save_file(k2024, _sample_bar_df([ts]))
    storage.save_file(k2025, _sample_bar_df([ts]))
    storage.save_file(k_bybit, _sample_bar_df([ts]))

    # Удаление несуществующего ключа — безопасный no-op
    storage.delete(
        DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2020))
    )

    storage.delete(k2024)
    assert not storage.is_exist(k2024)
    assert storage.is_exist(k2025)

    # Полная очистка по корневому DataKey()
    storage.delete(DataKey())
    assert list(tmp_path.iterdir()) == []


def test_keys_and_size(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    assert storage.keys() == []

    k2024 = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2024))
    k2025 = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2025))
    ts = Time.from_str("2025-01-10 10:00:00").ts
    storage.save_file(k2024, _sample_bar_df([ts]))
    storage.save_file(k2025, _sample_bar_df([ts]))

    assert storage.keys() == [k2024, k2025]
    assert storage.keys(DataKey(Provider.TBANK)) == [k2024, k2025]
    assert storage.keys(DataKey(Provider.BYBIT)) == []

    with pytest.raises(ValueError, match="Expected directory key"):
        storage.keys(k2024)

    file_size = storage.size(k2024)
    assert file_size > 0
    assert storage.size(DataKey(Provider.TBANK)) == file_size * 2

    with pytest.raises(FileNotFoundError, match="Market data path not found"):
        storage.size(DataKey(Provider.BYBIT))


def test_load_range_bars_and_ticks(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    md_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M)
    k2024 = md_key + Year(2024)
    k2025 = md_key + Year(2025)

    tr = TimeRange(
        Time.from_str("2024-12-31 23:59:00"),
        Time.from_str("2025-01-01 00:01:00"),
    )

    # Если директория ещё не создана — возвращает None
    assert storage.load_range(md_key, tr) is None

    t1 = Time.from_str("2024-12-31 23:58:00")
    t2 = Time.from_str("2024-12-31 23:59:00")
    t3 = Time.from_str("2025-01-01 00:00:00")
    t4 = Time.from_str("2025-01-01 00:01:00")

    storage.save_file(k2024, _sample_bar_df([t1.ts, t2.ts]))
    storage.save_file(k2025, _sample_bar_df([t3.ts, t4.ts]))

    df = storage.load_range(md_key, tr)
    assert df is not None
    assert df["timestamp"].to_list() == [t2.ts, t3.ts]

    # Диапазон без файлов и диапазон без попадающих строк возвращают None
    assert (
        storage.load_range(
            md_key,
            TimeRange(
                Time.from_str("2023-01-01 00:00:00"),
                Time.from_str("2023-01-02 00:00:00"),
            ),
        )
        is None
    )
    assert (
        storage.load_range(
            md_key,
            TimeRange(
                Time.from_str("2025-06-01 00:00:00"),
                Time.from_str("2025-06-02 00:00:00"),
            ),
        )
        is None
    )

    # Ticks load_range
    tick_md = DataKey(Provider.TBANK, _SYMBOL, MarketData.TICK)
    d1 = Day.from_key("2025-01-10")
    d2 = Day.from_key("2025-01-11")
    tk1 = Time.from_str("2025-01-10 23:00:00")
    tk2 = Time.from_str("2025-01-11 01:00:00")
    storage.save_file(tick_md + d1, _sample_tick_df([tk1.ts]))
    storage.save_file(tick_md + d2, _sample_tick_df([tk2.ts]))

    tick_df = storage.load_range(
        tick_md,
        TimeRange(
            Time.from_str("2025-01-10 22:00:00"),
            Time.from_str("2025-01-11 02:00:00"),
        ),
    )
    assert tick_df is not None
    assert tick_df["timestamp"].to_list() == [tk1.ts, tk2.ts]

    # Ошибки валидации
    with pytest.raises(ValueError, match="Expected market data directory"):
        storage.load_range(k2025, tr)

    with pytest.raises(ValueError, match="empty TimeRange"):
        storage.load_range(md_key, TimeRange(tr.begin, tr.begin))


def test_load_last_rows_and_load_last_days(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    md_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M)
    k2024 = md_key + Year(2024)
    k2025 = md_key + Year(2025)
    with pytest.raises(ValueError, match="Expected market data directory"):
        storage.load_last_rows(k2025, 1)
    with pytest.raises(ValueError, match="'rows' must be >= 1"):
        storage.load_last_rows(md_key, 0)
    with pytest.raises(ValueError, match="Expected market data directory"):
        storage.load_last_days(k2025, 1)
    with pytest.raises(ValueError, match="'days' must be >= 1"):
        storage.load_last_days(md_key, 0)

    # При отсутствии файлов оба метода возвращают None
    assert storage.load_last_rows(md_key, 5) is None
    assert storage.load_last_days(md_key, 3) is None
    t1 = Time.from_str("2024-12-31 23:58:00")
    t2 = Time.from_str("2024-12-31 23:59:00")
    t3 = Time.from_str("2025-01-01 00:00:00")
    storage.save_file(k2024, _sample_bar_df([t1.ts, t2.ts]))
    storage.save_file(k2025, _sample_bar_df([t3.ts]))
    last_rows = storage.load_last_rows(md_key, 2)
    assert last_rows is not None
    assert last_rows["timestamp"].to_list() == [t2.ts, t3.ts]

    # load_last_days(1) вернёт только 2025-01-01
    last_1_day = storage.load_last_days(md_key, 1)
    assert last_1_day is not None
    assert last_1_day["timestamp"].to_list() == [t3.ts]

    # load_last_days(2) захватит и 2024-12-31, и 2025-01-01
    last_2_days = storage.load_last_days(md_key, 2)
    assert last_2_days is not None
    assert last_2_days["timestamp"].to_list() == [t1.ts, t2.ts, t3.ts]


def test_load_last_rows_skips_empty_parquet(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    md_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M)
    k2025 = md_key + Year(2025)
    path = tmp_path / k2025.path()
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(schema=DfMapper.BAR_SCHEMA).write_parquet(path)
    assert storage.load_last_rows(md_key, 5) is None
