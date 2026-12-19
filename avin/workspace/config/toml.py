# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

from avin.workspace.config.data import DataConfig
from avin.workspace.config.default import DefaultConfig
from avin.workspace.config.log import LogConfig
from avin.workspace.config.terminal import TerminalConfig
from avin.workspace.parser import Parser


class ConfigToml:
    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise FileNotFoundError(f"Config file not found: {path}")

        self._path = path.resolve()
        file = self._path.name
        data = Parser.load(self._path)

        self._log = LogConfig.from_toml(data, file)
        self._default = DefaultConfig.from_toml(data, file)
        self._terminal = TerminalConfig.from_toml(data, file)
        self._data = DataConfig.from_toml(data, file)

    def __str__(self) -> str:
        return str(self._path)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def log(self) -> LogConfig:
        return self._log

    @property
    def default(self) -> DefaultConfig:
        return self._default

    @property
    def terminal(self) -> TerminalConfig:
        return self._terminal

    @property
    def data(self) -> DataConfig:
        return self._data
