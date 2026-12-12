# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import polars as pl
from avin.domain.data.data_kind import DataKind
from avin.domain.data.market_data import MarketData
from avin.service.analytics.service import AnalyticsService
from avin.storage.analytics_storage import AnalyticsStorage
from tests._factories.instrument import make_perp_info


def test_analytics_service_crud_all_kinds(
    analytics_storage: AnalyticsStorage,
) -> None:
    svc = AnalyticsService(analytics_storage)
    info = make_perp_info("BTCUSDT")
    md = MarketData.BAR_1H

    assert svc.is_exist(info) is False

    # DataFrame
    df = pl.DataFrame({"a": [1, 2], "b": [3, 4]})
    svc.save(info, md, "stats.table", df, DataKind.DF)
    assert svc.is_exist(info, md, "stats.table", DataKind.DF) is True
    loaded_df = svc.load(info, md, "stats.table", DataKind.DF, columns=["b"])
    assert isinstance(loaded_df, pl.DataFrame)
    assert loaded_df.columns == ["b"]

    # JSON
    svc.save(info, md, "stats.summary", {"win_rate": 0.65}, DataKind.JSON)
    loaded_json = svc.load(info, md, "stats.summary", DataKind.JSON)
    assert isinstance(loaded_json, dict)
    assert loaded_json == {"win_rate": 0.65}

    # TEXT
    svc.save(info, md, "stats.note", "ok", DataKind.TEXT)
    loaded_txt = svc.load(info, md, "stats.note", DataKind.TEXT)
    assert isinstance(loaded_txt, str)
    assert loaded_txt == "ok"

    # BIN
    svc.save(info, md, "stats.raw", b"\x01\x02", DataKind.BIN)
    loaded_bin = svc.load(info, md, "stats.raw", DataKind.BIN)
    assert isinstance(loaded_bin, bytes)
    assert loaded_bin == b"\x01\x02"

    # Delete
    svc.delete(info, md, "stats.note", DataKind.TEXT)
    assert svc.is_exist(info, md, "stats.note", DataKind.TEXT) is False
    assert svc.is_exist(info, md, "stats.raw", DataKind.BIN) is True

    svc.delete(info)
    assert svc.is_exist(info) is False
