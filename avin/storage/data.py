# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
import shutil
from pathlib import Path

import polars as pl

import avin.storage.helper as helper
from avin.domain.chrono.day import Day
from avin.domain.chrono.time import DAY, Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.year import Year
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.storage.data_key import DataKey

log = logging.getLogger(__name__)


class DataStorage:
    def __init__(self, root: Path) -> None:
        self._root = root

    def is_exist(self, key: DataKey) -> bool:
        return (self._root / key.path()).exists()

    def keys(self, prefix: DataKey | None = None) -> list[DataKey]:
        if prefix is not None and not prefix.is_dir:
            raise ValueError(
                f"Expected directory key for prefix, got '{prefix}'"
            )

        base = self._root if prefix is None else self._root / prefix.path()
        if not base.exists():
            return []

        result: list[DataKey] = []
        for path in sorted(base.rglob("*.parquet")):
            rel = path.relative_to(self._root)
            result.append(DataKey.from_path(rel))

        return result

    def size(self, key: DataKey) -> int:
        target = self._root / key.path()
        if not target.exists():
            raise FileNotFoundError(f"Market data path not found: {target}")

        if key.is_file:
            return target.stat().st_size

        return sum(p.stat().st_size for p in target.rglob("*") if p.is_file())

    def available_providers(self) -> list[Provider]:
        if not self._root.is_dir():
            return []

        return [
            provider
            for provider in Provider
            if (self._root / provider.key()).is_dir()
        ]

    def available_years(self, md_key: DataKey) -> list[Year]:
        if not md_key.is_md:
            raise ValueError(
                f"Expected market data directory key, got '{md_key}'"
            )

        dir_path = self._root / md_key.path()
        if not dir_path.is_dir():
            return []

        if md_key.md is MarketData.TICK:
            years = [
                Year.from_key(path.name)
                for path in dir_path.iterdir()
                if path.is_dir()
            ]
        else:
            years = [
                Year.from_key(path.stem)
                for path in dir_path.glob("*.parquet")
            ]

        years.sort()

        return years

    def available_days(self, key: DataKey) -> list[Day]:
        if key.md is not MarketData.TICK:
            raise ValueError(f"Expected TICK market data key, got '{key}'")

        if key.is_year:
            year_path = self._root / key.path()
            if not year_path.is_dir():
                return []

            days = [Day.from_key(p.stem) for p in year_path.glob("*.parquet")]
            days.sort()

            return days

        if key.is_md:
            days: list[Day] = []
            for year in self.available_years(key):
                days.extend(self.available_days(key + year))

            return days

        raise ValueError(
            f"Expected md or year DataKey for available_days, got '{key}'"
        )

    def last_time(self, key: DataKey) -> Time | None:
        last_key = self._resolve_last_file_key(key)
        if last_key is None:
            return None

        path = self._root / last_key.path()
        last_ts = (
            pl.scan_parquet(path)
            .select(pl.col("timestamp").max())  # pyright: ignore
            .collect()
            .item()
        )
        if last_ts is None:
            raise ValueError(f"Empty parquet file in storage: {path}")

        return Time(int(last_ts))

    def save_file(self, file_key: DataKey, df: pl.DataFrame) -> None:
        if not file_key.is_file:
            raise ValueError(f"Expected file key for save, got '{file_key}'")

        if df.is_empty():
            raise ValueError(f"Cannot save empty DataFrame for '{file_key}'")

        path = self._root / file_key.path()
        helper.atomic_write_parquet(df, path)

        log.debug(f"Saved {path}")

    def load_file(self, file_key: DataKey) -> pl.DataFrame:
        if not file_key.is_file:
            raise ValueError(f"Expected file key for load, got '{file_key}'")

        path = self._root / file_key.path()
        if not path.is_file():
            raise FileNotFoundError(f"MarketData file not found: {path}")

        return pl.read_parquet(path)

    def load_range(
        self, md_key: DataKey, time_range: TimeRange
    ) -> pl.DataFrame | None:
        if not md_key.is_md:
            raise ValueError(
                f"Expected market data directory key, got '{md_key}'"
            )

        if time_range.is_empty:
            raise ValueError("Cannot load empty TimeRange")

        dir_path = self._root / md_key.path()
        if not dir_path.is_dir():
            return None

        paths = self._range_file_paths(md_key, time_range)
        if not paths:
            return None

        scans = [
            pl.scan_parquet(path).filter(  # pyright: ignore
                (pl.col("timestamp") >= time_range.begin.ts)
                & (pl.col("timestamp") < time_range.end.ts)
            )
            for path in paths
        ]
        df = pl.concat(scans).collect()

        if df.is_empty():
            return None

        return df

    def load_last_rows(
        self, md_key: DataKey, rows: int
    ) -> pl.DataFrame | None:
        if not md_key.is_md:
            raise ValueError(
                f"Expected market data directory key, got '{md_key}'"
            )

        if rows < 1:
            raise ValueError(f"'rows' must be >= 1, got {rows}")

        file_keys = self._all_file_keys(md_key)
        if not file_keys:
            return None

        chunks: list[pl.DataFrame] = []
        remaining = rows

        for file_key in reversed(file_keys):
            file_path = self._root / file_key.path()
            chunk = pl.scan_parquet(file_path).tail(remaining).collect()
            if chunk.is_empty():
                continue

            chunks.append(chunk)
            remaining -= len(chunk)
            if remaining <= 0:
                break

        if not chunks:
            return None

        chunks.reverse()

        return pl.concat(chunks)

    def load_last_days(
        self, md_key: DataKey, days: int
    ) -> pl.DataFrame | None:
        if not md_key.is_md:
            raise ValueError(
                f"Expected market data directory key, got '{md_key}'"
            )

        if days < 1:
            raise ValueError(f"'days' must be >= 1, got {days}")

        last_t = self.last_time(md_key)
        if last_t is None:
            return None

        end = Day.from_time(last_t).end
        begin = Time(end.ts - days * DAY)

        return self.load_range(md_key, TimeRange(begin, end))

    def delete(self, key: DataKey) -> None:
        if key.is_root:
            for provider in Provider:
                self.delete(DataKey(provider))
            return

        target = self._root / key.path()
        if not target.exists():
            return

        if key.is_file:
            target.unlink()
        else:
            shutil.rmtree(target)

        helper.prune_empty_dirs(target.parent, self._root)

    def _resolve_last_file_key(self, key: DataKey) -> DataKey | None:
        if key.is_file:
            return key if self.is_exist(key) else None

        if key.md is MarketData.TICK:
            if key.is_year:
                days = self.available_days(key)
                if not days:
                    return None
                return key + days[-1]

            if key.is_md:
                for year in reversed(self.available_years(key)):
                    days = self.available_days(key + year)
                    if days:
                        return key + days[-1]
                return None

        if key.is_md:
            years = self.available_years(key)
            if not years:
                return None
            return key + years[-1]

        raise ValueError(f"Cannot resolve last file for DataKey '{key}'")

    def _range_file_paths(
        self, md_key: DataKey, time_range: TimeRange
    ) -> list[Path]:
        if md_key.md is MarketData.TICK:
            file_keys = [md_key + day for day in time_range.to_days()]
        else:
            file_keys = [md_key + year for year in time_range.to_years()]

        paths: list[Path] = []
        for file_key in file_keys:
            file_path = self._root / file_key.path()
            if file_path.is_file():
                paths.append(file_path)

        return paths

    def _all_file_keys(self, md_key: DataKey) -> list[DataKey]:
        if md_key.md is MarketData.TICK:
            return [md_key + day for day in self.available_days(md_key)]

        return [md_key + year for year in self.available_years(md_key)]
