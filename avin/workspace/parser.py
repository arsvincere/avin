# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path
from typing import Any

import tomli as tomllib


class Parser:
    @staticmethod
    def load(path: Path) -> dict[str, object]:
        try:
            with path.open("rb") as f:
                return tomllib.load(f)
        except tomllib.TOMLDecodeError as err:
            raise ValueError(f"Error reading {path.name}: {err}") from err

    @staticmethod
    def section(
        data: dict[str, object], name: str, file: str
    ) -> dict[str, Any]:
        raw = data.get(name)
        if not isinstance(raw, dict):
            raise ValueError(f"Missing or invalid [{name}] section in {file}")

        return raw  # pyright: ignore

    @staticmethod
    def string(section: dict[str, object], key: str, file: str) -> str:
        field = key.split(".", maxsplit=1)[1]
        raw = section.get(field)
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"Missing or invalid '{key}' in {file}")

        return raw.strip()

    @staticmethod
    def integer(
        section: dict[str, object],
        key: str,
        file: str,
        *,
        min_val: int,
    ) -> int:
        field = key.split(".", maxsplit=1)[1]
        raw = section.get(field)
        if not isinstance(raw, int) or isinstance(raw, bool):
            raise ValueError(f"Missing or invalid integer '{key}' in {file}")

        if raw < min_val:
            raise ValueError(
                f"Invalid '{key}' in {file}: expected >= {min_val}, got {raw}"
            )

        return raw
