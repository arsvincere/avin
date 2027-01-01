# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import os
from pathlib import Path
from typing import ClassVar

from avin.workspace.avin.toml import AvinToml
from avin.workspace.config.toml import ConfigToml
from avin.workspace.data.toml import DataToml
from avin.workspace.secret.toml import SecretToml


class Workspace:
    _instance: ClassVar[Workspace | None] = None

    def __init__(self, token: object) -> None:
        if token is not _LOCK:
            raise RuntimeError("Use Workspace.open() to access workspace")

        avin_path = _find_avin_toml()
        self._dirs = AvinToml(avin_path)

        cfg_dir = self._dirs.cfg
        self._cfg = ConfigToml(cfg_dir / "config.toml")
        self._data = DataToml(cfg_dir / "data.toml")
        self._secret = SecretToml(cfg_dir / "secret.toml")

    def __str__(self) -> str:
        return f"Workspace({self._dirs.root})"

    def setup_log(self) -> None:
        from avin.workspace.log import setup_logging

        setup_logging(self)

    @property
    def dirs(self) -> AvinToml:
        return self._dirs

    @property
    def data(self) -> DataToml:
        return self._data

    @property
    def cfg(self) -> ConfigToml:
        return self._cfg

    @property
    def secret(self) -> SecretToml:
        return self._secret

    @classmethod
    def open(cls) -> Workspace:
        if cls._instance is None:
            cls._instance = cls(_LOCK)

        return cls._instance

    @classmethod
    def _reset(cls) -> None:
        cls._instance = None


def _find_avin_toml() -> Path:
    local_file = Path.cwd() / _WS_FILE
    if local_file.is_file():
        return local_file

    env_value = os.environ.get(_WS_ENV_VAR, "").strip()
    if env_value:
        env_path = Path(env_value)
        candidate = env_path / _WS_FILE if env_path.is_dir() else env_path
        if candidate.is_file():
            return candidate

        raise FileNotFoundError(
            f"Workspace file not found at {_WS_ENV_VAR}={env_value!r}"
        )

    raise FileNotFoundError(
        f"Workspace '{_WS_FILE}' not found in current directory "
        f"and '{_WS_ENV_VAR}' is not set"
    )


_WS_FILE = "AVIN.toml"
_WS_ENV_VAR = "AVIN_WORKSPACE"
_LOCK = object()
