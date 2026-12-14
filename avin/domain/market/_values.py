# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import ClassVar, overload

import msgspec


class Amount(msgspec.Struct, frozen=True, order=True):
    raw: int

    ZERO: ClassVar[Amount]

    def __str__(self) -> str:
        return _format_raw(self.raw)

    @property
    def value(self) -> float:
        return self.raw / _SCALE

    @property
    def is_zero(self) -> bool:
        return self.raw == 0

    def __neg__(self) -> Amount:
        return Amount(-self.raw)

    def __abs__(self) -> Amount:
        return Amount(abs(self.raw))

    def __add__(self, other: Amount) -> Amount:
        return Amount(self.raw + other.raw)

    def __sub__(self, other: Amount) -> Amount:
        return Amount(self.raw - other.raw)

    def __mul__(self, factor: float | int) -> Amount:
        factor_raw = _to_raw(factor, "Factor")
        return Amount(_mul_scaled(self.raw, factor_raw))

    def __rmul__(self, factor: float | int) -> Amount:
        return self.__mul__(factor)

    @overload
    def __truediv__(self, other: Quantity) -> Price: ...

    @overload
    def __truediv__(self, other: Price) -> Quantity: ...

    @overload
    def __truediv__(self, other: Amount) -> float: ...

    @overload
    def __truediv__(self, other: float | int) -> Amount: ...

    def __truediv__(
        self, other: Quantity | Price | Amount | float | int
    ) -> Price | Quantity | Amount | float:
        match other:
            case Quantity(raw=qty_raw):
                return Price(_div_scaled(self.raw, qty_raw))
            case Price(raw=price_raw):
                return Quantity(_div_scaled(self.raw, price_raw))
            case Amount(raw=amt_raw):
                if amt_raw == 0:
                    raise ZeroDivisionError("Division by zero")
                return self.raw / amt_raw
            case float() | int():
                factor_raw = _to_raw(other, "Divisor")
                return Amount(_div_scaled(self.raw, factor_raw))

    @classmethod
    def from_raw(cls, raw: int) -> Amount:
        return cls(raw)

    @classmethod
    def from_float(cls, val: float | int) -> Amount:
        return cls(_to_raw(val, "Amount"))

    @classmethod
    def from_str(cls, val: str) -> Amount:
        return cls(_to_raw(val, "Amount"))


class Price(msgspec.Struct, frozen=True, order=True):
    raw: int

    ZERO: ClassVar[Price]

    def __str__(self) -> str:
        return _format_raw(self.raw)

    @property
    def value(self) -> float:
        return self.raw / _SCALE

    @property
    def is_zero(self) -> bool:
        return self.raw == 0

    def round_to(self, step: Price) -> Price:
        if step.raw <= 0:
            raise ValueError(f"Price step must be positive, got {step}")

        steps = round(self.raw / step.raw)
        return Price(steps * step.raw)

    def __neg__(self) -> Price:
        return Price(-self.raw)

    def __add__(self, other: Price) -> Price:
        return Price(self.raw + other.raw)

    def __sub__(self, other: Price) -> Price:
        return Price(self.raw - other.raw)

    @overload
    def __mul__(self, other: Quantity) -> Amount: ...

    @overload
    def __mul__(self, other: float | int) -> Price: ...

    def __mul__(self, other: Quantity | float | int) -> Amount | Price:
        match other:
            case Quantity(raw=qty_raw):
                return Amount(_mul_scaled(self.raw, qty_raw))
            case float() | int():
                factor_raw = _to_raw(other, "Factor")
                return Price(_mul_scaled(self.raw, factor_raw))

    def __rmul__(self, factor: float | int) -> Price:
        factor_raw = _to_raw(factor, "Factor")
        return Price(_mul_scaled(self.raw, factor_raw))

    def __truediv__(self, divisor: float | int) -> Price:
        factor_raw = _to_raw(divisor, "Divisor")
        return Price(_div_scaled(self.raw, factor_raw))

    @classmethod
    def from_raw(cls, raw: int) -> Price:
        return cls(raw)

    @classmethod
    def from_float(cls, val: float | int) -> Price:
        return cls(_to_raw(val, "Price"))

    @classmethod
    def from_str(cls, val: str) -> Price:
        return cls(_to_raw(val, "Price"))


class Quantity(msgspec.Struct, frozen=True, order=True):
    raw: int

    ZERO: ClassVar[Quantity]

    def __post_init__(self) -> None:
        if self.raw < 0:
            raise ValueError(
                f"Quantity cannot be negative, got raw={self.raw}"
            )

    def __str__(self) -> str:
        return _format_raw(self.raw)

    @property
    def value(self) -> float:
        return self.raw / _SCALE

    @property
    def is_zero(self) -> bool:
        return self.raw == 0

    def round_to(self, step: Quantity) -> Quantity:
        if step.raw <= 0:
            raise ValueError(f"Quantity step must be positive, got {step}")

        steps = self.raw // step.raw
        return Quantity(steps * step.raw)

    def __add__(self, other: Quantity) -> Quantity:
        return Quantity(self.raw + other.raw)

    def __sub__(self, other: Quantity) -> Quantity:
        return Quantity(self.raw - other.raw)

    @overload
    def __mul__(self, other: Price) -> Amount: ...

    @overload
    def __mul__(self, other: float | int) -> Quantity: ...

    def __mul__(self, other: Price | float | int) -> Amount | Quantity:
        match other:
            case Price(raw=price_raw):
                return Amount(_mul_scaled(self.raw, price_raw))
            case float() | int():
                factor_raw = _to_raw(other, "Factor")
                return Quantity(_mul_scaled(self.raw, factor_raw))

    def __rmul__(self, factor: float | int) -> Quantity:
        factor_raw = _to_raw(factor, "Factor")
        return Quantity(_mul_scaled(self.raw, factor_raw))

    def __truediv__(self, divisor: float | int) -> Quantity:
        factor_raw = _to_raw(divisor, "Divisor")
        return Quantity(_div_scaled(self.raw, factor_raw))

    @classmethod
    def from_raw(cls, raw: int) -> Quantity:
        return cls(raw)

    @classmethod
    def from_float(cls, val: float | int) -> Quantity:
        return cls(_to_raw(val, "Quantity"))

    @classmethod
    def from_str(cls, val: str) -> Quantity:
        return cls(_to_raw(val, "Quantity"))


Amount.ZERO = Amount(0)
Price.ZERO = Price(0)
Quantity.ZERO = Quantity(0)


def _to_raw(val: float | int | str | Decimal, kind: str) -> int:
    try:
        dec = val if isinstance(val, Decimal) else Decimal(str(val))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid {kind} value: {val!r}") from exc

    if not dec.is_finite():
        raise ValueError(f"{kind} must be finite, got {val!r}")

    scaled = (dec * _SCALE_DEC).to_integral_value(rounding=ROUND_HALF_UP)
    return int(scaled)


def _format_raw(raw: int) -> str:
    sign = "-" if raw < 0 else ""
    abs_raw = abs(raw)
    whole = abs_raw // _SCALE
    frac = abs_raw % _SCALE
    if frac == 0:
        return f"{sign}{whole}"

    frac_str = f"{frac:018d}".rstrip("0")
    return f"{sign}{whole}.{frac_str}"


def _mul_scaled(a: int, b: int) -> int:
    prod = a * b
    if prod >= 0:
        return (prod + _SCALE // 2) // _SCALE

    return -((-prod + _SCALE // 2) // _SCALE)


def _div_scaled(a: int, b: int) -> int:
    if b == 0:
        raise ZeroDivisionError("Division by zero")

    num = a * _SCALE
    if (num >= 0) == (b >= 0):
        return (abs(num) + abs(b) // 2) // abs(b)

    return -((abs(num) + abs(b) // 2) // abs(b))


_SCALE = 1_000_000_000_000_000_000
_SCALE_DEC = Decimal(_SCALE)
