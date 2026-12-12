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
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.storage.data_key import DataKey
from tests._factories.instrument import make_iid


def test_syncer_tasks_keys() -> None:
    iid = make_iid("BYBIT.PERPETUAL.BTCUSDT")

    dl = DownloadTask(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2026))
    assert dl.key == DataKey(
        Provider.BYBIT, iid, MarketData.BAR_1H, Year(2026)
    )

    upd = UpdateTask(Provider.BYBIT, iid, MarketData.TICK)
    assert upd.md_key == DataKey(Provider.BYBIT, iid, MarketData.TICK)

    conv = ConvertTask(
        Provider.BYBIT,
        iid,
        MarketData.BAR_1M,
        MarketData.BAR_5M,
        Year(2026),
    )
    assert conv.source_key == DataKey(
        Provider.BYBIT, iid, MarketData.BAR_1M, Year(2026)
    )
    assert conv.target_key == DataKey(
        Provider.BYBIT, iid, MarketData.BAR_5M, Year(2026)
    )
