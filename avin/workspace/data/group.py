# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
from pathlib import Path

import msgspec

from avin.domain.chrono.day import Day
from avin.domain.chrono.year import Year
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol

log = logging.getLogger(__name__)


class DownloadBarRule(msgspec.Struct, frozen=True):
    data: MarketData
    begin: Year

    def __post_init__(self) -> None:
        if not self.data.is_bar:
            raise ValueError(
                f"DownloadBar expects bar market data, got {self.data}"
            )


class DownloadTickRule(msgspec.Struct, frozen=True):
    data: MarketData
    begin: Day

    def __post_init__(self) -> None:
        if not self.data.is_tick:
            raise ValueError(
                f"DownloadTick expects tick market data, got {self.data}"
            )


class ConvertRule(msgspec.Struct, frozen=True):
    source: MarketData
    target: MarketData

    def __post_init__(self) -> None:
        if not MarketData.can_convert(self.source, self.target):
            raise ValueError(f"Cannot convert {self.source} to {self.target}")


class GroupSpec(msgspec.Struct, frozen=True):
    name: str
    provider: Provider
    watchlist_names: list[str]
    symbols: list[Symbol]
    download_bar: list[DownloadBarRule]
    download_tick: list[DownloadTickRule]
    convert: list[ConvertRule]

    def __post_init__(self) -> None:
        if not self.watchlist_names and not self.symbols:
            raise ValueError(
                f"GroupSpec [{self.provider.key()}] must specify "
                "at least one watchlist or symbol"
            )

        for name in self.watchlist_names:
            if not name.strip():
                log.warning(
                    f"Empty watchlists in data.toml for "
                    f"[{self.provider.key()}]"
                )

        if len(set(self.watchlist_names)) != len(self.watchlist_names):
            log.warning(
                f"Duplicate watchlist in data.toml for "
                f"[{self.provider.key()}]"
            )

        if len(set(self.symbols)) != len(self.symbols):
            log.warning(
                f"Duplicate symbols in data.toml for [{self.provider.key()}]"
            )

        seen_bars: set[MarketData] = set()
        for item in self.download_bar:
            if item.data in seen_bars:
                raise ValueError(
                    f"Duplicate bar download '{item.data.key()}' in "
                    f"data.toml for [{self.provider.key()}]"
                )
            seen_bars.add(item.data)

        if len(self.download_tick) > 1:
            raise ValueError(
                f"Duplicate tick download in data.toml for "
                f"[{self.provider.key()}]"
            )

        available_sources: set[MarketData] = set(seen_bars)
        seen_targets: set[MarketData] = set()
        if self.download_tick:
            available_sources.add(MarketData.TICK)

        for rule in self.convert:
            if rule.source not in available_sources:
                raise ValueError(
                    f"Cannot convert {rule.source} -> {rule.target}: "
                    f"'{rule.source.key()}' is not listed in download"
                )
            if rule.target in seen_targets:
                raise ValueError(
                    f"Duplicate conversion target '{rule.target.key()}' in "
                    f"GroupSpec [{self.provider.key()}]"
                )
            seen_targets.add(rule.target)
            available_sources.add(rule.target)

    def first_year(self, md: MarketData) -> Year | None:
        if md.is_bar:
            for item in self.download_bar:
                if item.data is md:
                    return item.begin

            for item in self.convert:
                if item.target.is_bar and item.target is md:
                    return self.first_year(item.source)

        if md.is_tick:
            if not self.download_tick:
                return None

            day = self.download_tick[0].begin
            return Year.from_time(day.begin)

        return None

    @classmethod
    def parse(cls, path: Path) -> list[GroupSpec]:
        raw_bytes = path.read_bytes()
        try:
            raw_file = msgspec.toml.decode(raw_bytes, type=_RawDataFile)
        except msgspec.DecodeError as err:
            raise ValueError(f"Error reading {path.name}: {err}") from err

        return [_build_group(raw) for raw in raw_file.group]


# ── Internal ────────────────────────────────────────────────────────────────


class _RawDownload(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    data: str
    begin: int | str


class _RawConvert(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    source: str
    target: str


class _RawGroupSpec(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    name: str
    provider: str
    watchlists: list[str]
    symbols: list[str]
    download: list[_RawDownload]
    convert: list[_RawConvert] = msgspec.field(default_factory=list)


class _RawDataFile(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    group: list[_RawGroupSpec] = msgspec.field(default_factory=list)


def _build_group(raw: _RawGroupSpec) -> GroupSpec:
    provider = Provider.from_key(raw.provider)
    symbols = [Symbol.parse(item) for item in raw.symbols]

    download_bar: list[DownloadBarRule] = []
    download_tick: list[DownloadTickRule] = []
    for item in raw.download:
        parsed = _parse_download_item(item)
        match parsed:
            case DownloadBarRule():
                download_bar.append(parsed)
            case DownloadTickRule():
                download_tick.append(parsed)

    convert = [
        ConvertRule(
            source=MarketData.from_key(item.source),
            target=MarketData.from_key(item.target),
        )
        for item in raw.convert
    ]

    return GroupSpec(
        name=raw.name,
        provider=provider,
        watchlist_names=list(raw.watchlists),
        symbols=symbols,
        download_bar=download_bar,
        download_tick=download_tick,
        convert=convert,
    )


def _parse_download_item(
    raw: _RawDownload,
) -> DownloadBarRule | DownloadTickRule:
    md = MarketData.from_key(raw.data)

    if md.is_bar:
        if not isinstance(raw.begin, int) or isinstance(raw.begin, bool):
            raise ValueError(
                f"Invalid 'begin' for '{raw.data}' in data.toml: "
                f"expected int year, got {raw.begin!r}"
            )
        return DownloadBarRule(data=md, begin=Year(raw.begin))

    if md.is_tick:
        if not isinstance(raw.begin, str):
            raise ValueError(
                f"Invalid 'begin' for '{raw.data}' in data.toml: "
                f"expected 'YYYY-MM-DD' string, got {raw.begin!r}"
            )
        return DownloadTickRule(data=md, begin=Day.from_key(raw.begin))

    raise ValueError(f"Unsupported market data in download: '{raw.data}'")
