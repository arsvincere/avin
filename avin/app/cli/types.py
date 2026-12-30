# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterable
from typing import Protocol, Self, cast

import click

from avin.domain.chrono.year import Year
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.symbol import Symbol


class _KeyedEnum(Protocol):
    def key(self) -> str: ...

    @classmethod
    def from_key(cls, key: str) -> Self: ...


class EnumKeyChoice[E: _KeyedEnum](click.Choice):  # pyright: ignore
    def __init__(self, enum_cls: type[E]) -> None:
        self._enum_cls = enum_cls
        members = cast(Iterable[E], enum_cls)
        choices = [m.key() for m in members]
        super().__init__(choices, case_sensitive=False)  # pyright: ignore

    def convert(
        self,
        value: object,
        param: click.Parameter | None,
        ctx: click.Context | None,
    ) -> E:
        if isinstance(value, self._enum_cls):
            return value
        key = super().convert(value, param, ctx)  # pyright: ignore
        return self._enum_cls.from_key(key)  # pyright: ignore


class InstrumentIdType(click.ParamType):  # pyright: ignore
    name = "instrument"

    def convert(
        self,
        value: object,
        param: click.Parameter | None,
        ctx: click.Context | None,
    ) -> Symbol:
        if isinstance(value, Symbol):
            return value

        try:
            return Symbol.parse(str(value))
        except (TypeError, ValueError) as exc:
            self.fail(str(exc), param, ctx)


class YearType(click.ParamType):  # pyright: ignore
    name = "year"

    def convert(
        self,
        value: object,
        param: click.Parameter | None,
        ctx: click.Context | None,
    ) -> Year:
        if isinstance(value, Year):
            return value

        try:
            return Year.from_key(str(value))
        except (TypeError, ValueError) as exc:
            self.fail(str(exc), param, ctx)


PROVIDER = EnumKeyChoice(Provider)
EXCHANGE = EnumKeyChoice(Exchange)
CATEGORY = EnumKeyChoice(Category)
MARKET_DATA = EnumKeyChoice(MarketData)
INSTRUMENT_ID = InstrumentIdType()
YEAR = YearType()
