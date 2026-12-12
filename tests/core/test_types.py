# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.core.types import unpack_types

type _SimpleAlias = int | str
type _NestedAlias = _SimpleAlias | float


def test_unpack_types_classes_unions_and_type_aliases() -> None:
    assert unpack_types(int) == (int,)
    assert unpack_types(int | str) == (int, str)
    assert unpack_types(int | str | bytes) == (int, str, bytes)
    assert unpack_types(_SimpleAlias) == (int, str)
    assert unpack_types(_NestedAlias) == (int, str, float)
