# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.day import Day
from avin.domain.time.year import Year
from avin.service.data.result import (
    DataConvertResult,
    DataDeleteResult,
    DataDownloadResult,
    DataInfoResult,
    DataPruneResult,
    DataUpdateItem,
    DataUpdateResult,
)
from avin.storage.data_key import DataKey
from tests._factories.data import make_bar_pack, make_tick_pack
from tests._factories.instrument import make_symbol


def test_data_info_result_and_validation() -> None:
    empty = DataInfoResult(())
    assert empty.is_empty is True
    assert empty.total_files == 0
    assert empty.total_size == 0
    assert empty.report() == "No market data found."

    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    k2025 = DataKey(Provider.BYBIT, symbol, MarketData.BAR_1H, Year(2025))
    k2026 = DataKey(Provider.BYBIT, symbol, MarketData.BAR_1H, Year(2026))
    res = DataInfoResult(((k2025, 1024), (k2026, 2048)))

    assert res.is_empty is False
    assert res.total_files == 2
    assert res.total_size == 3072
    report = res.report()
    assert "Bybit" in report
    assert "BTCUSDT" in report
    assert "2 files" in report

    dir_key = DataKey(Provider.BYBIT, symbol, MarketData.BAR_1H)
    with pytest.raises(ValueError, match="Expected file DataKey"):
        DataInfoResult(((dir_key, 100),))

    with pytest.raises(ValueError, match="'size' must be >= 0"):
        DataInfoResult(((k2025, -1),))


def test_data_download_result_bars_and_ticks() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    empty = DataDownloadResult(Provider.BYBIT, symbol, MarketData.BAR_1H, ())
    assert empty.is_empty is True
    assert empty.total == 0
    assert empty.report() == (
        "No Bar 1H data found for BYBIT.PERPETUAL.BTCUSDT (Bybit)."
    )

    bar_pack = make_bar_pack(year=2026)
    bar_res = DataDownloadResult(
        Provider.BYBIT, symbol, MarketData.BAR_1H, (bar_pack,)
    )
    assert bar_res.is_empty is False
    assert bar_res.total == len(bar_pack)
    bar_report = bar_res.report()
    assert "Year" in bar_report
    assert "Bars" in bar_report
    assert "2026" in bar_report

    tick_pack = make_tick_pack(day=Day.from_key("2026-01-01"))
    tick_res = DataDownloadResult(
        Provider.BYBIT, symbol, MarketData.TICK, (tick_pack,)
    )
    tick_report = tick_res.report()
    assert "Day" in tick_report
    assert "Ticks" in tick_report
    assert "2026-01-01" in tick_report


def test_data_convert_result_and_validation() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    empty = DataConvertResult(
        Provider.BYBIT, symbol, MarketData.BAR_1M, MarketData.BAR_5M, ()
    )
    assert empty.is_empty is True
    assert empty.total == 0
    assert "No Bar 1M data found to convert" in empty.report()

    res = DataConvertResult(
        Provider.BYBIT,
        symbol,
        MarketData.BAR_1M,
        MarketData.BAR_5M,
        ((Year(2025), 100), (Year(2026), 200)),
    )
    assert res.is_empty is False
    assert res.total == 300
    report = res.report()
    assert "2025" in report
    assert "300" in report

    with pytest.raises(ValueError, match="'count' must be > 0"):
        DataConvertResult(
            Provider.BYBIT,
            symbol,
            MarketData.BAR_1M,
            MarketData.BAR_5M,
            ((Year(2025), 0),),
        )


def test_data_update_prune_and_delete_results() -> None:
    empty_upd = DataUpdateResult(())
    assert empty_upd.is_empty is True
    assert empty_upd.instruments_count == 0
    assert empty_upd.total == 0
    assert empty_upd.report() == "All market data is up to date."

    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    symbol = make_symbol("BYBIT.PERPETUAL.ETHUSDT")
    upd = DataUpdateResult(
        (
            DataUpdateItem(
                Provider.BYBIT, symbol, MarketData.BAR_1H, "2026", 10
            ),
            DataUpdateItem(
                Provider.BYBIT, symbol, MarketData.TICK, "2026-01-01", 50
            ),
            DataUpdateItem(
                Provider.BYBIT, symbol, MarketData.BAR_1H, "2026", 5
            ),
        )
    )
    assert upd.is_empty is False
    assert upd.instruments_count == 2
    assert upd.total == 65
    upd_report = upd.report()
    assert "2 instruments (65 records)" in upd_report

    empty_prune = DataPruneResult(())
    assert empty_prune.is_empty is True
    assert empty_prune.total_files == 0
    assert empty_prune.total_size == 0
    assert empty_prune.report() == "Nothing to prune."

    k2025 = DataKey(Provider.BYBIT, symbol, MarketData.BAR_1H, Year(2025))
    prune = DataPruneResult(((k2025, 4096),))
    assert prune.total_files == 1
    assert prune.total_size == 4096
    assert "Total removed:" in prune.report()

    with pytest.raises(ValueError, match="Expected file DataKey"):
        DataPruneResult(((DataKey(Provider.BYBIT), 100),))

    with pytest.raises(ValueError, match="'size' must be >= 0"):
        DataPruneResult(((k2025, -5),))

    del_ok = DataDeleteResult(k2025, deleted=True)
    assert "Deleted market data:" in del_ok.report()

    del_none = DataDeleteResult(k2025, deleted=False)
    assert "No market data found:" in del_none.report()
