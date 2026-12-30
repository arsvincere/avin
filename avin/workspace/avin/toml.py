# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import tomli as tomllib


class AvinToml:
    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise FileNotFoundError(f"Workspace file not found: {path}")

        self._path = path.resolve()
        self._root = self._path.parent

        with self._path.open("rb") as f:
            data = tomllib.load(f)

        self._dirs = self._parse_dirs(data)

    def __str__(self) -> str:
        return str(self._path)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def root(self) -> Path:
        return self._root

    @property
    def cfg(self) -> Path:
        return self._dirs["cfg"]

    @property
    def log(self) -> Path:
        return self._dirs["log"]

    @property
    def market_data(self) -> Path:
        return self._dirs["market_data"]

    @property
    def instruments(self) -> Path:
        return self._dirs["instruments"]

    @property
    def watchlist(self) -> Path:
        return self._dirs["watchlist"]

    @property
    def analytics(self) -> Path:
        return self._dirs["analytics"]

    @property
    def terminal(self) -> Path:
        return self._dirs["terminal"]

    @property
    def search(self) -> Path:
        return self._dirs["search"]

    @property
    def test(self) -> Path:
        return self._dirs["test"]

    @property
    def live(self) -> Path:
        return self._dirs["live"]

    @property
    def lab(self) -> Path:
        return self._dirs["lab"]

    def _parse_dirs(self, data: dict[str, object]) -> dict[str, Path]:
        dirs_section = data.get("dirs")
        if not isinstance(dirs_section, dict):
            raise ValueError("Missing or invalid [dirs] section in AVIN.toml")

        resolved: dict[str, Path] = {}
        for key in _REQUIRED_DIRS:
            raw = dirs_section.get(key)
            if not isinstance(raw, str) or not raw.strip():
                raise ValueError(
                    f"Missing or invalid path for 'dirs.{key}' in AVIN.toml"
                )

            if raw.startswith("~") or "$" in raw:
                raise ValueError(
                    f"Path expansion is not supported "
                    f"for 'dirs.{key}': {raw!r}"
                )

            p = Path(raw)
            resolved[key] = (
                p if p.is_absolute() else (self._root / p).resolve()
            )

        return resolved


_REQUIRED_DIRS = (
    "cfg",
    "log",
    "analytics",
    "instruments",
    "market_data",
    "search",
    "terminal",
    "test",
    "watchlist",
    "live",
    "lab",
)
