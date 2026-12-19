# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.indicator.waves.rank import Rank


def test_rank_str_next_and_prev() -> None:
    assert [str(r) for r in Rank] == ["R0", "R1", "R2", "R3", "R4"]

    assert Rank.R0.prev() is None
    assert Rank.R0.next() is Rank.R1
    assert Rank.R1.next() is Rank.R2
    assert Rank.R2.next() is Rank.R3
    assert Rank.R3.next() is Rank.R4
    assert Rank.R4.next() is None

    assert Rank.R4.prev() is Rank.R3
    assert Rank.R3.prev() is Rank.R2
    assert Rank.R2.prev() is Rank.R1
    assert Rank.R1.prev() is Rank.R0
