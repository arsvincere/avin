# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections import OrderedDict
from collections.abc import Callable, Iterator


class LruCache[K, V]:
    def __init__(
        self,
        *,
        max_size: int | None,
        on_evict: Callable[[K, V], None] | None = None,
        can_evict: Callable[[K, V], bool] | None = None,
    ) -> None:
        if max_size is not None and max_size < 1:
            raise ValueError(f"max_size must be >= 1, got {max_size}")

        self._max_size = max_size
        self._on_evict = on_evict
        self._can_evict = can_evict
        self._items: OrderedDict[K, V] = OrderedDict()

    def __contains__(self, key: K) -> bool:
        return key in self._items

    def __len__(self) -> int:
        return len(self._items)

    def get(self, key: K) -> V | None:
        val = self._items.get(key)
        if val is not None:
            self._items.move_to_end(key)

        return val

    def put(self, key: K, val: V) -> None:
        self._items[key] = val
        self._items.move_to_end(key)

        if self._max_size is None or len(self._items) <= self._max_size:
            return

        for candidate_key, candidate_val in list(self._items.items()):
            if len(self._items) <= self._max_size:
                break
            if candidate_key == key:
                continue
            if self._can_evict is not None and not self._can_evict(
                candidate_key, candidate_val
            ):
                continue

            del self._items[candidate_key]
            if self._on_evict is not None:
                self._on_evict(candidate_key, candidate_val)

    def values(self) -> tuple[V, ...]:
        return tuple(self._items.values())

    def clear(self) -> None:
        self._items.clear()

    def __iter__(self) -> Iterator[K]:
        return iter(self._items)
