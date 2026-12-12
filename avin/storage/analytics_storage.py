# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import msgspec
import polars as pl

import avin.storage.helper as helper
from avin.domain.data.data_kind import DataKind
from avin.storage.analytics_key import AnalyticsKey
from avin.storage.helper import atomic_write_bytes, atomic_write_json

log = logging.getLogger(__name__)


class AnalyticsStorage:
    def __init__(self, root: Path) -> None:
        self._root = root

    def is_exist(self, key: AnalyticsKey) -> bool:
        return (self._root / key.path()).exists()

    def save_df(self, key: AnalyticsKey, df: pl.DataFrame) -> None:
        if key.kind is not DataKind.DF:
            raise ValueError(f"Expected DF key for save, got '{key}'")
        if df.is_empty():
            raise ValueError(f"Cannot save empty DataFrame for '{key}'")

        path = self._root / key.path()
        helper.atomic_write_parquet(df, path)

        log.debug(f"Saved {path}")

    def load_df(
        self, key: AnalyticsKey, columns: Sequence[str] | None = None
    ) -> pl.DataFrame:
        if key.kind is not DataKind.DF:
            raise ValueError(f"Expected DF key for load, got '{key}'")

        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"Analytics file not found: {path}")

        col_list = list(columns) if columns is not None else None

        return pl.read_parquet(path, columns=col_list)

    def save_json(
        self, key: AnalyticsKey, data: dict[str, Any] | list[Any]
    ) -> None:
        if key.kind is not DataKind.JSON:
            raise ValueError(f"Expected JSON key for save, got '{key}'")

        path = self._root / key.path()
        atomic_write_json(data, path, indent=2)

        log.debug(f"Saved {path}")

    def load_json(self, key: AnalyticsKey) -> dict[str, Any] | list[Any]:
        if key.kind is not DataKind.JSON:
            raise ValueError(f"Expected JSON key for load, got '{key}'")

        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"Analytics file not found: {path}")

        return msgspec.json.decode(path.read_bytes())

    def save_txt(self, key: AnalyticsKey, text: str) -> None:
        if key.kind is not DataKind.TEXT:
            raise ValueError(f"Expected TEXT key for save, got '{key}'")

        path = self._root / key.path()
        atomic_write_bytes(text.encode("utf-8"), path)

        log.debug(f"Saved {path}")

    def load_txt(self, key: AnalyticsKey) -> str:
        if key.kind is not DataKind.TEXT:
            raise ValueError(f"Expected TEXT key for load, got '{key}'")

        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"Analytics file not found: {path}")

        return path.read_text(encoding="utf-8")

    def save_bin(self, key: AnalyticsKey, data: bytes) -> None:
        if key.kind is not DataKind.BIN:
            raise ValueError(f"Expected BIN key for save, got '{key}'")

        path = self._root / key.path()
        atomic_write_bytes(data, path)

        log.debug(f"Saved {path}")

    def load_bin(self, key: AnalyticsKey) -> bytes:
        if key.kind is not DataKind.BIN:
            raise ValueError(f"Expected BIN key for load, got '{key}'")

        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"Analytics file not found: {path}")

        return path.read_bytes()

    def delete(self, key: AnalyticsKey) -> None:
        target = self._root / key.path()
        if not target.exists():
            return

        if key.is_file:
            target.unlink()
        else:
            shutil.rmtree(target)

        helper.prune_empty_dirs(target.parent, self._root)
