# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest
from avin.storage.helper import (
    atomic_write_bytes,
    atomic_write_json,
    atomic_write_parquet,
    prune_empty_dirs,
)


def test_atomic_writes_and_cleanup_on_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    json_path = tmp_path / "a" / "data.json"
    atomic_write_json({"ok": True, "text": "тест"}, json_path, 2)
    assert json_path.is_file()
    assert not json_path.with_name("data.json.tmp").exists()

    pq_path = tmp_path / "b" / "data.parquet"
    df = pl.DataFrame({"x": [1, 2]})
    atomic_write_parquet(df, pq_path)
    assert pl.read_parquet(pq_path).equals(df)

    bin_path = tmp_path / "c" / "data.bin"
    atomic_write_bytes(b"\x01\x02\x03", bin_path)
    assert bin_path.read_bytes() == b"\x01\x02\x03"

    def _boom(self: Path, target: Path) -> Path:
        raise OSError("replace failed")

    monkeypatch.setattr(Path, "replace", _boom)
    with pytest.raises(OSError, match="replace failed"):
        atomic_write_bytes(b"fail", bin_path)
    assert not bin_path.with_name("data.bin.tmp").exists()


def test_prune_empty_dirs_handles_missing_and_non_empty_dirs(
    tmp_path: Path,
) -> None:
    missing_leaf = tmp_path / "existing" / "missing_child"
    (tmp_path / "existing").mkdir()

    prune_empty_dirs(missing_leaf, tmp_path)
    assert not (tmp_path / "existing").exists()
    assert tmp_path.exists()

    keep_dir = tmp_path / "keep"
    nested = keep_dir / "nested"
    nested.mkdir(parents=True)
    (keep_dir / "file.txt").write_text("x", encoding="utf-8")

    prune_empty_dirs(nested, tmp_path)
    assert not nested.exists()
    assert keep_dir.exists()
