# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import msgspec

from avin.domain.chrono.timeframe import TimeFrame


class GuiToml:
    def __init__(self, path: Path, chart_cfg: ChartCfg) -> None:
        self._path = path
        self._chart_cfg = chart_cfg

    @property
    def path(self) -> Path:
        return self._path

    @property
    def chart(self) -> ChartCfg:
        return self._chart_cfg

    @classmethod
    def parse(cls, path: Path) -> GuiToml:
        if not path.is_file():
            raise FileNotFoundError(f"Gui config file not found: {path}")

        raw_bytes = path.read_bytes()
        try:
            raw_file = msgspec.toml.decode(raw_bytes, type=_RawDataFile)
        except msgspec.DecodeError as err:
            raise ValueError(f"Error reading {path.name}: {err}") from err

        return _build(raw_file, path)


class ChartCfg(msgspec.Struct, frozen=True):
    timeframes: list[TimeFrame]
    secondary_timeframes: list[TimeFrame]


class _RawChartCfg(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    timeframes: list[str]
    secondary_timeframes: list[str]


class _RawDataFile(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    chart: _RawChartCfg


def _build(raw_file: _RawDataFile, path: Path) -> GuiToml:
    timeframes = [
        TimeFrame.from_key(raw) for raw in raw_file.chart.timeframes
    ]
    secondary_timeframes = [
        TimeFrame.from_key(raw) for raw in raw_file.chart.secondary_timeframes
    ]

    chart_cfg = ChartCfg(
        timeframes=timeframes,
        secondary_timeframes=secondary_timeframes,
    )

    return GuiToml(path, chart_cfg)
