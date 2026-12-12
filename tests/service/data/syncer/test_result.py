# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.year import Year
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from tests._factories.instrument import make_iid


def test_data_sync_result_empty_planned_and_executed() -> None:
    empty = DataSyncResult((), (), ())
    assert empty.is_empty is True
    assert empty.total == 0
    assert empty.report() == "Everything is up to date."

    iid = make_iid("BYBIT.PERPETUAL.BTCUSDT")
    dl = (DownloadTask(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2026)),)
    upd = (UpdateTask(Provider.BYBIT, iid, MarketData.BAR_1H),)
    conv = (
        ConvertTask(
            Provider.BYBIT,
            iid,
            MarketData.BAR_1M,
            MarketData.BAR_5M,
            Year(2026),
        ),
    )

    planned = DataSyncResult(dl, upd, conv, is_status=True)
    assert planned.is_empty is False
    assert planned.total == 3
    planned_report = planned.report()
    assert "To download" in planned_report
    assert "To update" in planned_report
    assert "To convert" in planned_report
    assert "Total planned:" in planned_report
    assert "3 tasks" in planned_report

    synced = DataSyncResult(dl, (), (), is_status=False)
    synced_report = synced.report()
    assert "Downloaded" in synced_report
    assert "To update" not in synced_report
    assert "Total synced:" in synced_report
    assert "1 tasks" in synced_report
