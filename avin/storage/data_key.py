# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import msgspec

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.time.day import Day
from avin.domain.time.year import Year


class DataKey(msgspec.Struct, frozen=True):
    provider: Provider | None = None
    iid: InstrumentId | None = None
    md: MarketData | None = None
    year: Year | None = None
    day: Day | None = None

    def __post_init__(self) -> None:
        if self.iid is not None and self.provider is None:
            raise ValueError("Cannot specify 'iid' without 'provider'")

        if self.md is not None and self.iid is None:
            raise ValueError("Cannot specify 'md' without 'iid'")

        if self.year is not None and self.md is None:
            raise ValueError("Cannot specify 'year' without 'md'")

        if self.day is not None:
            if self.md is not MarketData.TICK:
                raise ValueError(
                    f"Cannot specify 'day' for market data '{self.md}'"
                )

            if self.year is None:
                raise ValueError("Cannot specify 'day' without 'year'")

            if self.year != self.day.year:
                raise ValueError(
                    f"Day '{self.day}' does not match year '{self.year}'"
                )

    def __str__(self) -> str:
        return str(self.path())

    def __add__(self, other: object) -> DataKey:
        match other:
            case Provider():
                if not self.is_root:
                    raise ValueError(
                        f"Cannot add Provider to DataKey '{self}'"
                    )
                return DataKey(other)

            case InstrumentId():
                if not self.is_provider:
                    raise ValueError(
                        f"Cannot add InstrumentId to DataKey '{self}'"
                    )
                return DataKey(self.provider, other)

            case MarketData():
                if not self.is_instrument:
                    raise ValueError(
                        f"Cannot add MarketData to DataKey '{self}'"
                    )
                return DataKey(self.provider, self.iid, other)

            case Year():
                if not self.is_md:
                    raise ValueError(f"Cannot add Year to DataKey '{self}'")
                return DataKey(self.provider, self.iid, self.md, other)

            case Day():
                if self.is_md:
                    return DataKey(
                        self.provider, self.iid, self.md, other.year, other
                    )
                if self.is_year:
                    return DataKey(
                        self.provider, self.iid, self.md, self.year, other
                    )
                raise ValueError(f"Cannot add Day to DataKey '{self}'")

            case _:
                return NotImplemented

    @property
    def is_root(self) -> bool:
        return self.provider is None

    @property
    def is_provider(self) -> bool:
        return self.provider is not None and self.iid is None

    @property
    def is_instrument(self) -> bool:
        return self.iid is not None and self.md is None

    @property
    def is_md(self) -> bool:
        return self.md is not None and self.year is None

    @property
    def is_year(self) -> bool:
        return self.year is not None and self.day is None

    @property
    def is_day(self) -> bool:
        return self.day is not None

    @property
    def is_file(self) -> bool:
        if self.md is MarketData.TICK:
            return self.day is not None

        return self.year is not None

    @property
    def is_dir(self) -> bool:
        return not self.is_file

    def as_provider_iid(self) -> tuple[Provider, InstrumentId]:
        if self.provider is None or self.iid is None:
            raise ValueError(f"Expected instrument DataKey, got '{self}'")

        return self.provider, self.iid

    def as_provider_iid_md(self) -> tuple[Provider, InstrumentId, MarketData]:
        if self.provider is None or self.iid is None or self.md is None:
            raise ValueError(f"Expected market data DataKey, got '{self}'")

        return self.provider, self.iid, self.md

    def as_provider_iid_md_year(
        self,
    ) -> tuple[Provider, InstrumentId, MarketData, Year]:
        if (
            self.provider is None
            or self.iid is None
            or self.md is None
            or self.year is None
        ):
            raise ValueError(f"Expected year DataKey, got '{self}'")

        return self.provider, self.iid, self.md, self.year

    def as_provider_iid_md_day(
        self,
    ) -> tuple[Provider, InstrumentId, MarketData, Day]:
        if (
            self.provider is None
            or self.iid is None
            or self.md is None
            or self.day is None
        ):
            raise ValueError(f"Expected day DataKey, got '{self}'")

        return self.provider, self.iid, self.md, self.day

    def path(self) -> Path:
        if self.provider is None:
            return Path("")

        p = Path(self.provider.key())

        if self.iid is not None:
            p = (
                p
                / self.iid.exchange.key()
                / self.iid.category.key()
                / self.iid.ticker.key()
            )

        if self.md is not None:
            p = p / self.md.key()

        if self.day is not None and self.year is not None:
            return p / self.year.key() / f"{self.day.key()}.parquet"

        if self.year is not None:
            if self.md is MarketData.TICK:
                return p / self.year.key()
            return p / f"{self.year.key()}.parquet"

        return p

    @classmethod
    def from_path(cls, path: Path) -> DataKey:
        if path.is_absolute():
            raise ValueError(f"Expected relative path, got '{path}'")

        if path.suffix != ".parquet":
            raise ValueError(
                f"Invalid market data key path '{path}': "
                "expected '.parquet' suffix"
            )

        parts = path.parts
        if len(parts) == 6:
            p_key, e_key, c_key, t_key, md_key, y_file = parts
            md = MarketData.from_key(md_key)
            if md is MarketData.TICK:
                raise ValueError(
                    f"Invalid tick key path '{path}': expected day file"
                )
            iid = InstrumentId(
                exchange=Exchange.from_key(e_key),
                category=Category.from_key(c_key),
                ticker=Ticker(t_key),
            )
            return cls(
                provider=Provider.from_key(p_key),
                iid=iid,
                md=md,
                year=Year.from_key(y_file.removesuffix(".parquet")),
            )

        if len(parts) == 7:
            p_key, e_key, c_key, t_key, md_key, y_key, d_file = parts
            md = MarketData.from_key(md_key)
            if md is not MarketData.TICK:
                raise ValueError(
                    f"Invalid bar key path '{path}': unexpected day segment"
                )
            day = Day.from_key(d_file.removesuffix(".parquet"))
            year = Year.from_key(y_key)
            iid = InstrumentId(
                exchange=Exchange.from_key(e_key),
                category=Category.from_key(c_key),
                ticker=Ticker(t_key),
            )
            return cls(
                provider=Provider.from_key(p_key),
                iid=iid,
                md=md,
                year=year,
                day=day,
            )

        raise ValueError(f"Invalid market data key path '{path}'")
