# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
import shutil
from pathlib import Path

import avin.storage.helper as helper
from avin.domain.chrono.time import Time
from avin.domain.data.provider import Provider
from avin.storage.helper import atomic_write_bytes
from avin.storage.instruments_key import InstrumentsKey

log = logging.getLogger(__name__)


class InstrumentsStorage:
    def __init__(self, root: Path) -> None:
        self._root = root

    def is_exist(self, key: InstrumentsKey) -> bool:
        return (self._root / key.path()).exists()

    def mtime(self, key: InstrumentsKey) -> Time | None:
        target = self._root / key.path()
        if not target.exists():
            return None

        if key.is_file:
            return Time(target.stat().st_mtime_ns)

        files = [p for p in target.rglob("*.json") if p.is_file()]
        if not files:
            return None

        oldest_ns = min(p.stat().st_mtime_ns for p in files)
        return Time(oldest_ns)

    def keys(
        self, prefix: InstrumentsKey | None = None
    ) -> list[InstrumentsKey]:
        if prefix is not None and not prefix.is_dir:
            raise ValueError(
                f"Expected directory key for prefix, got '{prefix}'"
            )

        base = self._root if prefix is None else self._root / prefix.path()
        if not base.exists():
            return []

        result: list[InstrumentsKey] = []
        for path in sorted(base.rglob("*.json")):
            rel = path.relative_to(self._root)
            result.append(InstrumentsKey.from_path(rel))

        return result

    def size(self, key: InstrumentsKey) -> int:
        target = self._root / key.path()
        if not target.exists():
            raise FileNotFoundError(f"Instruments path not found: {target}")

        if key.is_file:
            return target.stat().st_size

        return sum(p.stat().st_size for p in target.rglob("*") if p.is_file())

    def save(self, key: InstrumentsKey, data: bytes) -> None:
        if not key.is_file:
            raise ValueError(f"Expected file key for save, got '{key}'")

        if not data:
            raise ValueError(f"Cannot save empty data for '{key}'")

        path = self._root / key.path()
        atomic_write_bytes(data, path)

        log.debug(f"Saved {path}")

    def load(self, key: InstrumentsKey) -> bytes:
        if not key.is_file:
            raise ValueError(f"Expected file key for load, got '{key}'")

        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"Instruments file not found: {path}")

        return path.read_bytes()

    def delete(self, key: InstrumentsKey) -> None:
        if key.is_root:
            for provider in Provider:
                self.delete(InstrumentsKey(provider))
            return

        target = self._root / key.path()
        if not target.exists():
            return

        if key.is_file:
            target.unlink()
        else:
            shutil.rmtree(target)

        helper.prune_empty_dirs(target.parent, self._root)
