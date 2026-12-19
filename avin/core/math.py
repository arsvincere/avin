# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import math
from collections.abc import Iterable

FLOAT_TOLERANCE = 1e-12


def is_zero(value: float) -> bool:
    return abs(value) <= FLOAT_TOLERANCE


def round_sig(value: float, sig: int = 3) -> float:
    if value == 0.0:
        return 0.0
    digits = sig - 1 - math.floor(math.log10(abs(value)))

    return round(value, digits)


def avg(values: Iterable[float]) -> float:
    total = 0.0
    count = 0
    for val in values:
        total += val
        count += 1

    if count == 0:
        raise ValueError("Cannot compute average of empty sequence")

    return total / count


def wavg(values: Iterable[float], weights: Iterable[float]) -> float:
    total_val = 0.0
    total_weight = 0.0
    for val, weight in zip(values, weights, strict=True):
        if not is_zero(weight):
            total_val += val * weight
            total_weight += weight

    if is_zero(total_weight):
        raise ValueError("Total weight cannot be zero")

    return total_val / total_weight
