# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec
import pytest
from avin.domain.time.time import Time
from avin.indicator.waves.extremum import Extr
from avin.indicator.waves.extremum_kind import ExtremumKind
from avin.indicator.waves.rank import Rank


def test_extr_properties_and_with_rank() -> None:
    t = Time.from_str("2026-01-10 12:00")
    e_max = Extr(t=t, rank=Rank.R0, kind=ExtremumKind.MAX, price=105.5, idx=7)

    assert e_max.ts == t.ts
    assert e_max.is_max is True
    assert e_max.is_min is False
    assert str(e_max) == "Extremum 2026-01-10 12:00 R0 Max 105.5"

    assert (
        e_max.is_r0,
        e_max.is_r1,
        e_max.is_r2,
        e_max.is_r3,
        e_max.is_r4,
    ) == (
        True,
        False,
        False,
        False,
        False,
    )
    assert e_max.with_rank(Rank.R1).is_r1 is True
    assert e_max.with_rank(Rank.R2).is_r2 is True
    assert e_max.with_rank(Rank.R3).is_r3 is True

    e_r4 = e_max.with_rank(Rank.R4)
    assert e_r4.is_r4 is True
    assert e_r4 == Extr(
        t=t, rank=Rank.R4, kind=ExtremumKind.MAX, price=105.5, idx=7
    )

    e_min = Extr(t=t, rank=Rank.R1, kind=ExtremumKind.MIN, price=99.0)
    assert e_min.is_min is True
    assert e_min.is_max is False
    assert e_min.idx == 0

    with pytest.raises(AttributeError):
        e_max.price = 110.0  # type: ignore[misc]

    encoded = msgspec.msgpack.encode(e_max)
    assert msgspec.msgpack.decode(encoded, type=Extr) == e_max
