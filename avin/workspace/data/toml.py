# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

from avin.domain.data.provider import Provider
from avin.workspace.data.group import GroupSpec


class DataToml:
    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise FileNotFoundError(f"Data config file not found: {path}")

        self._path = path.resolve()
        self._groups = GroupSpec.parse(self._path)

    def __str__(self) -> str:
        return str(self._path)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def groups(self) -> list[GroupSpec]:
        return list(self._groups)

    @property
    def providers(self) -> list[Provider]:
        return list(dict.fromkeys(g.provider for g in self._groups))

    def get_groups_for(self, provider: Provider) -> list[GroupSpec]:
        return [g for g in self._groups if g.provider is provider]
