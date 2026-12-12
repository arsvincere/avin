# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.data.data_kind import DataKind


def test_data_kind_members_and_values() -> None:
    assert len(DataKind) == 4
    assert DataKind.DF == "parquet"
    assert DataKind.JSON == "json"
    assert DataKind.TEXT == "txt"
    assert DataKind.BIN == "bin"
    assert str(DataKind.DF) == "parquet"
