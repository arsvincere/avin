# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
from pathlib import Path

import avin.storage.helper as helper
from avin.storage.helper import atomic_write_bytes

log = logging.getLogger(__name__)


class TerminalStorage:
    def __init__(self, root: Path) -> None:
        self._root = root

    def names(self) -> list[str]:
        if not self._root.is_dir():
            return []

        return sorted(path.stem for path in self._root.glob("*.json"))

    def is_exist(self, name: str) -> bool:
        return self._path(name).is_file()

    def save(self, name: str, data: bytes) -> None:
        path = self._path(name)
        atomic_write_bytes(data, path)

        log.debug(f"Saved {path}")

    def load(self, name: str) -> bytes:
        path = self._path(name)
        if not path.is_file():
            raise FileNotFoundError(
                f"Terminal session file not found: {path}"
            )

        return path.read_bytes()

    def delete(self, name: str) -> None:
        path = self._path(name)
        if not path.is_file():
            return

        path.unlink()
        helper.prune_empty_dirs(path.parent, self._root)

    def _path(self, name: str) -> Path:
        normalized = name.strip()
        if not normalized:
            raise ValueError("Terminal session name cannot be empty")

        if "/" in normalized or "\\" in normalized:
            raise ValueError(
                f"Invalid terminal session name '{name}': "
                "cannot contain path separators"
            )

        return self._root / f"{normalized}.json"
