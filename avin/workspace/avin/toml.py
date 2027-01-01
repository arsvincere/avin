# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import tomli as tomllib

from avin.workspace.parser import Parser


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
    def analytics(self) -> Path:
        return self._dirs["analytics"]

    @property
    def instruments(self) -> Path:
        return self._dirs["instruments"]

    @property
    def watchlist(self) -> Path:
        return self._dirs["watchlist"]

    @property
    def lab(self) -> Path:
        return self._dirs["lab"]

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
    def scanner(self) -> Path:
        return self._dirs["scanner"]

    @property
    def terminal(self) -> Path:
        return self._dirs["terminal"]

    @property
    def trader(self) -> Path:
        return self._dirs["trader"]

    def create_all(self) -> None:
        for path in self._dirs.values():
            path.mkdir(parents=True, exist_ok=True)

    def _parse_dirs(self, data: dict[str, object]) -> dict[str, Path]:
        dirs_section = Parser.section(data, "dirs", "AVIN.toml")

        resolved: dict[str, Path] = {}
        for key in _REQUIRED_DIRS:
            raw = Parser.string(dirs_section, f"dirs.{key}", "AVIN.toml")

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
    # system
    "cfg",
    "log",
    # data
    "market_data",
    "analytics",
    "instruments",
    "watchlist",
    # lab
    "lab",
    "search",
    "test",
    # live
    "live",
    "scanner",
    "terminal",
    "trader",
)
