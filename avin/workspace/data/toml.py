# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import tomllib
from dataclasses import dataclass
from pathlib import Path

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.year import Year


@dataclass(frozen=True, slots=True)
class ProviderConfig:
    provider: Provider
    instruments: list[InstrumentId]
    bars_first_year: Year | None
    ticks_first_year: Year | None
    download: list[MarketData]
    convert: list[tuple[MarketData, MarketData]]

    def __post_init__(self) -> None:
        for pair in self.convert:
            source, target = pair
            if not MarketData.can_convert(source, target):
                raise ValueError(f"Cannot convert {source} to {target}")

        if (
            any(md.is_bar for md in self.download)
            and self.bars_first_year is None
        ):
            raise ValueError(
                f"Missing '{self.provider.key()}.download.bars_first_year' "
                "for bar market data"
            )

        if MarketData.TICK in self.download and self.ticks_first_year is None:
            raise ValueError(
                f"Missing '{self.provider.key()}.download.ticks_first_year' "
                "for tick market data"
            )

        available_sources = set(self.download)
        seen_targets: set[MarketData] = set()
        for source, target in self.convert:
            if source not in available_sources:
                raise ValueError(
                    f"Cannot convert {source} -> {target}: "
                    f"'{source.key()}' is not listed in "
                    f"'{self.provider.key()}.download.data'"
                )
            if target in seen_targets:
                raise ValueError(
                    f"Duplicate conversion target '{target.key()}' in "
                    f"'{self.provider.key()}.convert'"
                )
            seen_targets.add(target)
            available_sources.add(target)

    def first_year(self, md: MarketData) -> Year | None:
        if md.is_bar:
            return self.bars_first_year
        if md.is_tick:
            return self.ticks_first_year

        return None

    def is_allowed(
        self, iid: InstrumentId, md: MarketData, year: Year
    ) -> bool:
        if iid not in self.instruments:
            return False

        if md in self.download:
            fy = self.first_year(md)
            return fy is not None and year >= fy

        for source, target in self.convert:
            if target is md:
                fy = self.first_year(source)
                return fy is not None and year >= fy

        return False


class DataToml:
    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise FileNotFoundError(f"Data manifest file not found: {path}")

        self._path = path.resolve()

        with self._path.open("rb") as f:
            data = tomllib.load(f)

        self._configs = self._parse_configs(data)

    def __str__(self) -> str:
        return str(self._path)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def configs(self) -> list[ProviderConfig]:
        return list(self._configs)

    @property
    def providers(self) -> list[Provider]:
        return [c.provider for c in self._configs]

    def get_config(self, provider: Provider) -> ProviderConfig | None:
        for cfg in self._configs:
            if cfg.provider is provider:
                return cfg

        return None

    def is_allowed(
        self,
        provider: Provider,
        iid: InstrumentId,
        md: MarketData,
        year: Year,
    ) -> bool:
        cfg = self.get_config(provider)
        if cfg is None:
            return False

        return cfg.is_allowed(iid, md, year)

    def _parse_configs(self, data: dict[str, object]) -> list[ProviderConfig]:
        result: list[ProviderConfig] = []

        for key, section in data.items():
            if not isinstance(section, dict):
                raise ValueError(
                    f"Section [{key}] in data.toml must be a table"
                )

            result.append(self._parse_provider_config(key, section))

        return result

    def _parse_provider_config(
        self,
        provider_key: str,
        section: dict[str, object],
    ) -> ProviderConfig:
        provider = Provider.from_key(provider_key)
        instruments = _parse_instruments(provider_key, section)
        bars_fy, ticks_fy, download = _parse_download(provider_key, section)
        convert = _parse_convert(provider_key, section)

        return ProviderConfig(
            provider=provider,
            instruments=instruments,
            bars_first_year=bars_fy,
            ticks_first_year=ticks_fy,
            download=download,
            convert=convert,
        )


# DataToml helpers -----------------------------------------------------------


def _parse_instruments(
    key: str, section: dict[str, object]
) -> list[InstrumentId]:
    raw = section.get("instruments")
    if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
        raise ValueError(
            f"Missing or invalid '{key}.instruments' in data.toml: "
            "expected list of strings"
        )

    return [InstrumentId.parse(item) for item in raw]


def _parse_download(
    key: str, section: dict[str, object]
) -> tuple[Year | None, Year | None, list[MarketData]]:
    download = section.get("download")
    if download is None:
        return None, None, []

    if not isinstance(download, dict):
        raise ValueError(
            f"Section [{key}.download] in data.toml must be a table"
        )

    bars_fy = _parse_optional_year(key, download, "bars_first_year")
    ticks_fy = _parse_optional_year(key, download, "ticks_first_year")

    raw_data = download.get("data", [])
    if not isinstance(raw_data, list) or not all(
        isinstance(x, str) for x in raw_data
    ):
        raise ValueError(
            f"Invalid '{key}.download.data' in data.toml: "
            "expected list of strings"
        )

    data = [MarketData.from_key(item) for item in raw_data]

    return bars_fy, ticks_fy, data


def _parse_optional_year(
    key: str, download: dict[str, object], field: str
) -> Year | None:
    raw = download.get(field)
    if raw is None:
        return None

    if not isinstance(raw, int) or isinstance(raw, bool):
        raise ValueError(
            f"Invalid '{key}.download.{field}' in data.toml: expected int"
        )

    return Year(raw)


def _parse_convert(
    key: str, section: dict[str, object]
) -> list[tuple[MarketData, MarketData]]:
    convert = section.get("convert")
    if convert is None:
        return []

    if not isinstance(convert, dict):
        raise ValueError(
            f"Section [{key}.convert] in data.toml must be a table"
        )

    result: list[tuple[MarketData, MarketData]] = []
    for raw_source, raw_target in convert.items():
        if not isinstance(raw_target, str):
            raise ValueError(
                f"Invalid '{key}.convert.{raw_source}' in data.toml: "
                "expected string"
            )
        source = MarketData.from_key(raw_source)
        target = MarketData.from_key(raw_target)
        result.append((source, target))

    return result
