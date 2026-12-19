# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.year import Year
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.root import Workspace

OUT_DIR = Path("tests/_dataset/data")
IID = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")

RANGES: dict[MarketData, TimeRange] = {
    MarketData.BAR_1M: TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-01 03:00"),
    ),
    MarketData.BAR_5M: TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-01 12:00"),
    ),
    MarketData.BAR_15M: TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-03 00:00"),
    ),
    MarketData.BAR_1H: TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-08 00:00"),
    ),
    MarketData.BAR_4H: TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-20 00:00"),
    ),
    MarketData.BAR_DAY: TimeRange.from_year(Year(2025)),
    MarketData.BAR_WEEK: TimeRange.from_year(Year(2025)),
    MarketData.BAR_MONTH: TimeRange.from_year(Year(2025)),
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ws = Workspace.open()
    storage = DataStorage(ws.dirs.market_data)

    for md, time_range in RANGES.items():
        md_key = DataKey(Provider.BYBIT, IID, md)
        try:
            df = storage.load_range(md_key, time_range)
        except FileNotFoundError:
            print(f"Skip {md}: file not found")
            continue

        if df is None:
            print(f"Skip {md}: empty range")
            continue

        out_path = OUT_DIR / f"{md.key()}.parquet"
        df.write_parquet(out_path)
        print(f"Saved {out_path} ({len(df)} bars)")


if __name__ == "__main__":
    main()
