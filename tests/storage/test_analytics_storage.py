# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import polars as pl
import pytest
from avin.domain.data.data_kind import DataKind
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.storage.analytics_key import AnalyticsKey
from avin.storage.analytics_storage import AnalyticsStorage

_IID = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")


def _key(name: str, kind: DataKind) -> AnalyticsKey:
    return AnalyticsKey(Provider.BYBIT, _IID, MarketData.BAR_1H, name, kind)


def test_analytics_storage_df_roundtrip_and_errors(tmp_path: Path) -> None:
    storage = AnalyticsStorage(tmp_path)
    df_key = _key("bar.table", DataKind.DF)
    json_key = _key("bar.table", DataKind.JSON)

    assert not storage.is_exist(df_key)

    with pytest.raises(ValueError, match="Expected DF key for save"):
        storage.save_df(json_key, pl.DataFrame({"a": [1]}))

    with pytest.raises(ValueError, match="empty DataFrame"):
        storage.save_df(df_key, pl.DataFrame({"a": []}))

    with pytest.raises(ValueError, match="Expected DF key for load"):
        storage.load_df(json_key)

    with pytest.raises(FileNotFoundError, match="Analytics file not found"):
        storage.load_df(df_key)

    df = pl.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    storage.save_df(df_key, df)
    assert storage.is_exist(df_key)
    assert storage.load_df(df_key).equals(df)
    assert storage.load_df(df_key, columns=["b"]).columns == ["b"]


def test_analytics_storage_json_txt_bin_roundtrips_and_errors(
    tmp_path: Path,
) -> None:
    storage = AnalyticsStorage(tmp_path)
    j_key = _key("bar.summary", DataKind.JSON)
    t_key = _key("bar.report", DataKind.TEXT)
    b_key = _key("bar.dist", DataKind.BIN)

    # JSON
    with pytest.raises(ValueError, match="Expected JSON key for save"):
        storage.save_json(t_key, {"a": 1})
    with pytest.raises(ValueError, match="Expected JSON key for load"):
        storage.load_json(t_key)
    with pytest.raises(FileNotFoundError, match="Analytics file not found"):
        storage.load_json(j_key)

    storage.save_json(j_key, ["a", {"k": 2}])
    assert storage.load_json(j_key) == ["a", {"k": 2}]

    # TEXT
    with pytest.raises(ValueError, match="Expected TEXT key for save"):
        storage.save_txt(b_key, "hi")
    with pytest.raises(ValueError, match="Expected TEXT key for load"):
        storage.load_txt(b_key)
    with pytest.raises(FileNotFoundError, match="Analytics file not found"):
        storage.load_txt(t_key)

    storage.save_txt(t_key, "hello\nworld")
    assert storage.load_txt(t_key) == "hello\nworld"

    # BIN
    with pytest.raises(ValueError, match="Expected BIN key for save"):
        storage.save_bin(j_key, b"123")
    with pytest.raises(ValueError, match="Expected BIN key for load"):
        storage.load_bin(j_key)
    with pytest.raises(FileNotFoundError, match="Analytics file not found"):
        storage.load_bin(b_key)

    storage.save_bin(b_key, b"\x00\x01\x02")
    assert storage.load_bin(b_key) == b"\x00\x01\x02"


def test_analytics_storage_delete_file_and_dir(tmp_path: Path) -> None:
    storage = AnalyticsStorage(tmp_path)
    k1 = _key("bar.a", DataKind.TEXT)
    k2 = _key("bar.b", DataKind.TEXT)
    dir_key = AnalyticsKey(Provider.BYBIT, _IID, MarketData.BAR_1H)

    # Deleting non-existent target is a safe no-op
    storage.delete(k1)

    storage.save_txt(k1, "one")
    storage.save_txt(k2, "two")

    storage.delete(k1)
    assert not storage.is_exist(k1)
    assert storage.is_exist(k2)

    storage.delete(dir_key)
    assert not storage.is_exist(k2)
    assert list(tmp_path.iterdir()) == []
