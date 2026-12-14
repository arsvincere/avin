# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterator
from pathlib import Path

import pytest
from avin.runtime.context import Context
from avin.workspace.data.toml import DataToml
from avin.workspace.root import Workspace

DEFAULT_AVIN_TOML = """\
[dirs]
cfg = "cfg"
log = "log"
market_data = "market_data"
instruments = "instruments"
watchlist = "watchlist"
analytics = "analytics"
search = "search"
terminal = "terminal"
test = "test"
live = "live"
lab = "lab"
"""

DEFAULT_CONFIG_TOML = """\
[log]
level = "off"
history = 7

[default]
venue = "bybit"
watchlist = "default"
timeframe = "1H"
bars_count = 500
tick_days = 5

[terminal]
venue = "bybit"
account = "Bybit Main"
watchlist = "default"
timeframe = "1H"
bars_count = 500
tick_days = 5

[data]
provider = "bybit"
"""

DEFAULT_DATA_TOML = ""

DEFAULT_SECRET_TOML = ""


def make_data_toml(
    tmp_path: Path,
    *,
    provider: str = "bybit",
    instruments: list[str] | None = None,
    bars_first_year: int | None = 2026,
    ticks_first_year: int | None = None,
    download: list[str] | None = None,
    convert: list[tuple[str, str]] | None = None,
) -> DataToml:
    symbols = (
        instruments
        if instruments is not None
        else ["BYBIT.PERPETUAL.BTCUSDT"]
    )
    lines = [
        f"[{provider}]",
        f"instruments = [{', '.join(f'"{x}"' for x in symbols)}]",
    ]
    if download:
        lines.append(f"[{provider}.download]")
        if bars_first_year is not None:
            lines.append(f"bars_first_year = {bars_first_year}")
        if ticks_first_year is not None:
            lines.append(f"ticks_first_year = {ticks_first_year}")
        lines.append(f"data = [{', '.join(f'"{d}"' for d in download)}]")
    if convert:
        lines.append(f"[{provider}.convert]")
        for src, dst in convert:
            lines.append(f'{src} = "{dst}"')

    path = tmp_path / "data.toml"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return DataToml(path)


def write_workspace_files(
    root: Path,
    *,
    avin_toml: str = DEFAULT_AVIN_TOML,
    config_toml: str = DEFAULT_CONFIG_TOML,
    data_toml: str = DEFAULT_DATA_TOML,
    secret_toml: str = DEFAULT_SECRET_TOML,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    avin_file = root / "AVIN.toml"
    avin_file.write_text(avin_toml, encoding="utf-8")

    cfg_dir = root / "cfg"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "config.toml").write_text(config_toml, encoding="utf-8")
    (cfg_dir / "data.toml").write_text(data_toml, encoding="utf-8")
    (cfg_dir / "secret.toml").write_text(secret_toml, encoding="utf-8")

    return avin_file


@pytest.fixture
def tmp_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Workspace]:
    Workspace._reset()
    write_workspace_files(tmp_path)
    monkeypatch.setenv("AVIN_WORKSPACE", str(tmp_path))

    wsp = Workspace.open()
    try:
        yield wsp
    finally:
        Workspace._reset()


@pytest.fixture
def tmp_ctx(tmp_workspace: Workspace) -> Context:
    return Context(tmp_workspace)
