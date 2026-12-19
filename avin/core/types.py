# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Any, get_args


def unpack_types(alias: object) -> tuple[type[Any], ...]:
    raw = getattr(alias, "__value__", alias)
    args = get_args(raw)
    if not args:
        assert isinstance(raw, type)
        return (raw,)

    result: list[type[Any]] = []
    for arg in args:
        result.extend(unpack_types(arg))
    return tuple(result)
