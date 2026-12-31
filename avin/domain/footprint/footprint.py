# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterable, Iterator, Sequence

from avin.domain.chrono.time import Time
from avin.domain.footprint.cluster import Cluster
from avin.domain.footprint.kind import FootprintKind
from avin.domain.footprint.spec import FootprintSpec
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker


class Footprint:
    def __init__(
        self,
        iid: InstrumentId,
        spec: FootprintSpec,
        clusters: Sequence[Cluster] = (),
    ) -> None:
        self._iid = iid
        self._spec = spec
        self._clusters: list[Cluster] = list(clusters)
        self._frame_end: Time | None = None

        if self._clusters and spec.tf is not None:
            self._frame_end = spec.tf.end_frame(self._clusters[-1].time)

    def __len__(self) -> int:
        return len(self._clusters)

    def __bool__(self) -> bool:
        return bool(self._clusters)

    def __iter__(self) -> Iterator[Cluster]:
        return iter(self._clusters)

    def __getitem__(self, index: int) -> Cluster:
        return self._clusters[index]

    def __str__(self) -> str:
        return (
            f"Footprint({self._iid}, {self._spec}, len={len(self._clusters)})"
        )

    @property
    def iid(self) -> InstrumentId:
        return self._iid

    @property
    def ticker(self) -> Ticker:
        return self._iid.ticker

    @property
    def spec(self) -> FootprintSpec:
        return self._spec

    @property
    def kind(self) -> FootprintKind:
        return self._spec.kind

    @property
    def clusters(self) -> list[Cluster]:
        return list(self._clusters)

    @property
    def first(self) -> Cluster | None:
        return self._clusters[0] if self._clusters else None

    @property
    def last(self) -> Cluster | None:
        return self._clusters[-1] if self._clusters else None

    def add_cluster(self, cluster: Cluster) -> None:
        if self._clusters and cluster.time < self._clusters[-1].time:
            raise ValueError(
                f"Cluster time {cluster.time} is before "
                f"last cluster {self._clusters[-1].time}"
            )

        self._clusters.append(cluster)
        if self._spec.tf is not None:
            self._frame_end = self._spec.tf.end_frame(cluster.time)

    def add_tick(self, tick: Tick) -> bool:
        """Adds a tick. Returns True if a new cluster was opened."""
        if not self._clusters:
            self._open_cluster(tick)
            return True

        last = self._clusters[-1]
        if self._should_open_new(last, tick):
            self._open_cluster(tick)
            return True

        last.add(tick)
        return False

    def add_ticks(self, ticks: Iterable[Tick]) -> None:
        for tick in ticks:
            self.add_tick(tick)

    def _should_open_new(self, last: Cluster, tick: Tick) -> bool:
        match self._spec.kind:
            case FootprintKind.TIME:
                assert self._frame_end is not None
                return tick.time >= self._frame_end

            case FootprintKind.VOL:
                assert self._spec.step is not None
                return last.vol >= self._spec.step

            case FootprintKind.AMOUNT:
                assert self._spec.step is not None
                return last.amount >= self._spec.step

            case FootprintKind.TRADES:
                assert self._spec.step is not None
                return last.trades >= self._spec.step

    def _open_cluster(self, tick: Tick) -> None:
        tf = self._spec.tf
        if tf is not None:
            cluster_time = tf.begin_frame(tick.time)
            self._frame_end = tf.end_frame(tick.time)
        else:
            cluster_time = tick.time

        cluster = Cluster.from_ticks((tick,), time=cluster_time)
        self._clusters.append(cluster)
