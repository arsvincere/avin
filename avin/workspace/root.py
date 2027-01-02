# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
import os
import shutil
from importlib import resources
from pathlib import Path
from typing import ClassVar

from avin.workspace.avin.toml import AvinToml
from avin.workspace.config.toml import ConfigToml
from avin.workspace.data.toml import DataToml
from avin.workspace.gui.toml import GuiToml
from avin.workspace.secret.toml import SecretToml

log = logging.getLogger(__name__)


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
        self._gui = GuiToml.parse(cfg_dir / "gui.toml")

    def __str__(self) -> str:
        return f"Workspace({self._dirs.root})"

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

    @property
    def gui(self) -> GuiToml:
        return self._gui

    def setup_log(self) -> None:
        from avin.workspace.log import setup_workspace_logging

        setup_workspace_logging(self)

    @classmethod
    def open(cls) -> Workspace:
        if cls._instance is None:
            cls._instance = cls(_LOCK)

        return cls._instance

    @classmethod
    def init(cls, root: Path | None = None) -> bool:
        target = Path.cwd() if root is None else root
        return _init_workspace(target)

    @classmethod
    def new(cls, name: str, parent: Path | None = None) -> bool:
        base = Path.cwd() if parent is None else parent
        return _new_workspace(name, base)

    @classmethod
    def setup_cli_log(cls) -> None:
        from avin.workspace.log import setup_cli_logging

        setup_cli_logging()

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


def _init_workspace(root: Path) -> bool:
    target_dir = root.resolve()
    avin_path = target_dir / _WS_FILE

    if avin_path.exists():
        log.error(f"Workspace already exists: {avin_path}")
        return False

    target_dir.mkdir(parents=True, exist_ok=True)
    _copy_template("workspace", _WS_FILE, avin_path)

    dirs = AvinToml(avin_path)
    dirs.create_all()

    for filename in _CFG_FILES:
        _copy_template("workspace", filename, dirs.cfg / filename)

    for filename in _WATCHLIST_FILES:
        _copy_template("watchlist", filename, dirs.watchlist / filename)

    return True


def _new_workspace(name: str, parent: Path) -> bool:
    normalized = name.strip()
    if not normalized:
        log.error("Workspace directory name cannot be empty")
        return False

    target_dir = (parent / normalized).resolve()
    if target_dir.exists():
        log.error(f"Directory already exists: {target_dir}")
        return False

    return _init_workspace(target_dir)


def _copy_template(group: str, filename: str, dst: Path) -> None:
    package = f"avin.workspace.template.{group}"
    src = resources.files(package).joinpath(filename)
    with resources.as_file(src) as src_path:
        shutil.copyfile(src_path, dst)


_WS_FILE = "AVIN.toml"
_WS_ENV_VAR = "AVIN_WORKSPACE"
_CFG_FILES = ("config.toml", "data.toml", "secret.toml", "gui.toml")
_WATCHLIST_FILES = ("Bybit Top.json",)
_LOCK = object()
