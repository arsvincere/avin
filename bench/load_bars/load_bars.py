# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import csv
from pathlib import Path
from time import perf_counter

from avin.domain.chart.chart import Chart
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.time import Time
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.df import bars_from_df
from avin.service.facade import Service
from avin.storage.data_key import DataKey
from avin.workspace.root import Workspace

PROVIDER = Provider.BYBIT
IID = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
MD = MarketData.BAR_1M
TF = TimeFrame.M1
YEAR = Year(2025)
COMMENT = "no_check_schema"
RESULT_PATH = Path("bench/load_bars/results.csv")


def print_result(row: dict[str, object]) -> None:
    print(f"\nBENCH BARS LOAD: {row['comment']}")
    print("-" * 40)
    print(f"created:    {row['created']}")
    print(f"comment:    {row['comment']}")
    print(f"iid:        {row['iid']}")
    print(f"md:         {row['md']}")
    print(f"year:       {row['year']}")
    print(f"rows:       {row['rows']}")
    print()
    print(f"load_df:    {row['load_df_sec']} sec")
    print(f"df_to_bars: {row['df_to_bars_sec']} sec")
    print(f"add_bars:   {row['add_bars_sec']} sec")
    print(f"total:      {row['total_sec']} sec")


def save_result(row: dict[str, object]) -> None:
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    exists = RESULT_PATH.exists()

    with RESULT_PATH.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(row)

    print(f"\nSaved: {RESULT_PATH}")


def main() -> None:
    ws = Workspace.open()
    service = Service(ws)
    key = DataKey(PROVIDER, IID, MD, YEAR)

    t0 = perf_counter()
    df = service.data._storage.load_file(key)
    t1 = perf_counter()

    bars = bars_from_df(df)
    t2 = perf_counter()

    chart = Chart(IID, TF)
    for bar in bars:
        chart.add(bar)
    t3 = perf_counter()

    row: dict[str, object] = {
        "created": Time.now(),
        "iid": str(IID),
        "md": MD.key(),
        "year": str(YEAR),
        "rows": df.height,
        "load_df_sec": f"{t1 - t0:.3f}",
        "df_to_bars_sec": f"{t2 - t1:.3f}",
        "add_bars_sec": f"{t3 - t2:.3f}",
        "total_sec": f"{t3 - t0:.3f}",
        "comment": COMMENT,
    }

    print_result(row)
    save_result(row)
    assert len(chart) == df.height


if __name__ == "__main__":
    main()
