# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.core.lru_cache import LruCache


def test_lru_cache_validation_and_unbounded() -> None:
    with pytest.raises(ValueError, match="max_size must be >= 1"):
        LruCache(max_size=0)

    with pytest.raises(ValueError, match="max_size must be >= 1"):
        LruCache(max_size=-5)

    cache: LruCache[str, int] = LruCache(max_size=None)
    assert len(cache) == 0
    assert "a" not in cache
    assert cache.get("a") is None

    cache.put("a", 1)
    cache.put("b", 2)
    assert len(cache) == 2
    assert "a" in cache
    assert list(cache) == ["a", "b"]
    assert cache.values() == (1, 2)

    cache.clear()
    assert len(cache) == 0
    assert cache.values() == ()


def test_lru_cache_eviction_order_and_callbacks() -> None:
    evicted: list[tuple[str, int]] = []
    cache: LruCache[str, int] = LruCache(
        max_size=2,
        on_evict=lambda k, v: evicted.append((k, v)),
        can_evict=lambda k, _v: k != "pinned",
    )

    cache.put("pinned", 10)
    cache.put("temp1", 20)
    assert cache.values() == (10, 20)

    # Обновляем "pinned" через get -> становится самым свежим
    assert cache.get("pinned") == 10
    assert cache.values() == (20, 10)

    # Добавляем "temp2" -> "pinned" защищён, поэтому вытесняется "temp1"
    cache.put("temp2", 30)
    assert evicted == [("temp1", 20)]
    assert list(cache) == ["pinned", "temp2"]

    # Если все элементы кроме нового защищены can_evict -> вытеснять некого
    cache.put("pinned", 11)
    assert len(cache) == 2

    pinned_only: LruCache[str, int] = LruCache(
        max_size=1,
        can_evict=lambda k, _v: False,
    )
    pinned_only.put("k1", 1)
    pinned_only.put("k2", 2)
    assert list(pinned_only) == ["k1", "k2"]
