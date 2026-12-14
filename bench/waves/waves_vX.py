# ────────────────────────────────────────────────────────────────────────────
#  Alex Avin
#  Бенч боевого Waves с val и sub_trends (v6)
#  Плюс переход на R0-R4 (v7)
# ────────────────────────────────────────────────────────────────────────────

import csv
import time
from pathlib import Path

from avin import Asset
from avin.domain.chart.chart import Chart
from avin.domain.chrono.time import Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.feature.waves.rank import Rank
from avin.feature.waves.waves import Waves

SYMBOL = "BYBIT.PERPETUAL.BTCUSDT"
TF = TimeFrame.M5
FROM_TIME = "2025-01-01 00:00"
TILL_TIME = "2026-01-01 00:00"
COMMENT = "v8_domain_chart_hooks"
RESULT_PATH = Path(__file__).parent / "results.csv"


def main() -> None:
    t0 = time.perf_counter()
    asset = Asset(SYMBOL)
    tr = TimeRange(Time.from_str(FROM_TIME), Time.from_str(TILL_TIME))
    src_chart = asset.load_chart_range(TF, tr)
    t1 = time.perf_counter()
    load_sec = t1 - t0

    # 1. Прогон на готовом графике
    t2 = time.perf_counter()
    waves_chart = Waves(src_chart)
    t3 = time.perf_counter()

    row_chart = _make_row(
        src_chart, tr, load_sec, t3 - t2, f"{COMMENT}_chart"
    )
    print_result(row_chart, waves_chart)
    save_result(row_chart)
    verify_with_reference(src_chart, waves_chart)

    # 2. Потоковый прогон через chart.add(bar)
    stream_chart = Chart(asset.symbol, TF)
    waves_stream = Waves(stream_chart)
    t4 = time.perf_counter()
    for bar in src_chart.bars:
        stream_chart.add(bar)
    t5 = time.perf_counter()

    row_stream = _make_row(
        stream_chart, tr, load_sec, t5 - t4, f"{COMMENT}_stream"
    )
    print_result(row_stream, waves_stream)
    save_result(row_stream)
    verify_with_reference(stream_chart, waves_stream)


def verify_with_reference(chart: Chart, inc_waves: Waves) -> None:
    from waves_v0 import Chart as OldChart
    from waves_v0 import Waves as WavesRef

    asset = Asset(SYMBOL)
    tr = TimeRange(Time.from_str(FROM_TIME), Time.from_str(TILL_TIME))
    src_chart = asset.load_chart_range(TF, tr)
    bars = src_chart.bars
    chart = OldChart(SYMBOL, TF, bars)

    waves_chart = Waves(src_chart)

    ref_waves = WavesRef(chart)

    for r in Rank:
        ref_extrs = ref_waves.extremums(r + 1)
        inc_extrs = inc_waves.extrs(r)
        assert len(inc_extrs) == len(ref_extrs), (
            f"{r} extr count mismatch: {len(inc_extrs)} != {len(ref_extrs)}"
        )
        for i, (re, ie) in enumerate(zip(ref_extrs, inc_extrs, strict=True)):
            assert (re.t, re.kind, re.price) == (
                ie.t,
                ie.kind,
                ie.price,
            ), f"{r} extr[{i}] mismatch: {ie} != {re}"

        ref_trends = ref_waves.trends(r + 1)
        inc_trends = inc_waves.trends(r)
        assert len(inc_trends) == len(ref_trends), (
            f"{r} trend count mismatch: {len(inc_trends)} != {len(ref_trends)}"
        )
        for i, (rt, it) in enumerate(
            zip(ref_trends, inc_trends, strict=True)
        ):
            assert (
                rt.begin.t,
                rt.end.t,
                rt.length,
                round(rt.vol, 6),
                rt.kind,
            ) == (
                it.begin.t,
                it.end.t,
                it.length,
                round(it.vol, 6),
                it.kind,
            ), f"{r} trend[{i}] mismatch: {it} != {rt}"

    print("VERIFICATION: 100% match with reference waves_v0.py!")


def print_result(row: dict[str, object], waves: Waves) -> None:
    print(f"\nBENCH WAVES: {row['comment']}")
    print("-" * 40)
    print(f"created:   {row['created']}")
    print(f"comment:   {row['comment']}")
    print(f"symbol:    {row['symbol']}")
    print(f"tf:        {row['tf']}")
    print(f"range:     {row['begin']} -> {row['end']}")
    print(f"bars:      {row['bars']}")
    print()
    print(f"Load:      {row['load_sec']} sec")
    print(f"Calculate: {row['calc_sec']} sec")
    print(f"Total:     {row['total_sec']} sec")
    print()
    for r in Rank:
        extrs = len(waves.extrs(r))
        trends = len(waves.trends(r))
        print(f"{r}:        {extrs} extrs, {trends} trends")


def save_result(row: dict[str, object]) -> None:
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    exists = RESULT_PATH.exists()

    with RESULT_PATH.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(row)

    print(f"Saved: {RESULT_PATH}")


def _make_row(
    chart: Chart,
    tr: TimeRange,
    load_sec: float,
    calc_sec: float,
    comment: str,
) -> dict[str, object]:
    return {
        "created": Time.now(),
        "symbol": str(chart.symbol),
        "tf": str(chart.tf),
        "begin": tr.begin,
        "end": tr.end,
        "bars": len(chart),
        "load_sec": f"{load_sec:.3f}",
        "calc_sec": f"{calc_sec:.3f}",
        "total_sec": f"{load_sec + calc_sec:.3f}",
        "comment": comment,
    }


if __name__ == "__main__":
    main()
