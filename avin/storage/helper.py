# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path
from typing import Any

import msgspec
import polars as pl

from avin.core.id import Id


def atomic_write_json(obj: Any, path: Path, indent: int | None) -> None:
    raw = msgspec.json.encode(obj)
    if indent is not None:
        raw = msgspec.json.format(raw, indent=indent)

    atomic_write_bytes(raw, path)


def atomic_write_parquet(df: pl.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = _temp_path(path)

    try:
        df.write_parquet(
            tmp_path,
            compression="zstd",
            compression_level=8,
        )
        tmp_path.replace(path)
    finally:
        tmp_path.unlink(missing_ok=True)


def atomic_write_bytes(data: bytes, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = _temp_path(path)

    try:
        tmp_path.write_bytes(data)
        tmp_path.replace(path)
    finally:
        tmp_path.unlink(missing_ok=True)


def prune_empty_dirs(start_dir: Path, stop_at: Path) -> None:
    current = start_dir
    while current != stop_at and current.is_relative_to(stop_at):
        if not current.exists():
            current = current.parent
            continue
        if any(current.iterdir()):
            break
        current.rmdir()
        current = current.parent


def _temp_path(path: Path) -> Path:
    return path.with_name(f"{path.name}.{Id.new()}.tmp")
