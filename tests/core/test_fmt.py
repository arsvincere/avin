# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.core.fmt import (
    format_compact,
    format_file_size,
    format_float,
    format_int,
    format_table,
    format_years,
    truncate,
)


def test_truncate() -> None:
    assert truncate("BTCUSDT", max_len=10) == "BTCUSDT"
    assert truncate("1234567890", max_len=10) == "1234567890"
    assert truncate("12345678901", max_len=10) == "1234567..."


def test_format_int_and_float() -> None:
    assert format_int(0) == "0"
    assert format_int(12345) == "12 345"
    assert format_int(-1_234_567) == "-1 234 567"

    assert format_float(12.5) == "12.5"
    assert format_float(1.2e-5) == "0.000012"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1_234_567_890.0, "1.23B"),
        (-2_500_000_000.0, "-2.5B"),
        (1_234_567.0, "1.23M"),
        (1_234.0, "1.23K"),
        (234.0, "234"),
        (1.123456, "1.12"),
        (0.123456, "0.123"),
        (0.000456, "0.000456"),
        (0.0000000001, "0.0000000001"),
        (0.0, "0"),
    ],
)
def test_format_compact(value: float, expected: str) -> None:
    assert format_compact(value) == expected


@pytest.mark.parametrize(
    ("num_bytes", "expected"),
    [
        (0, "0 B"),
        (512, "512 B"),
        (1024, "1.0 KB"),
        (1536, "1.5 KB"),
        (1024 * 1024, "1.0 MB"),
        (1024**3, "1.0 GB"),
        (1024**4, "1.0 TB"),
        (2 * 1024**5, "2048.0 TB"),
    ],
)
def test_format_file_size(num_bytes: int, expected: str) -> None:
    assert format_file_size(num_bytes) == expected


def test_format_years() -> None:
    assert format_years([2025]) == "2025"
    assert format_years([2026, 2024, 2025, 2025]) == "2024-2026"
    assert format_years([2020, 2022, 2023, 2024, 2026]) == (
        "2020, 2022-2024, 2026"
    )


def test_format_table_with_border_and_summary() -> None:
    table = format_table(
        headers=["Name", "Count"],
        rows=[["BTC", "10"], ["ETH", "200"]],
        alignments=["left", "right"],
    )
    lines = table.splitlines()
    assert lines[0] == "┌──────┬───────┐"
    assert lines[1] == "│ Name │ Count │"
    assert lines[2] == "├──────┼───────┤"
    assert lines[3] == "│ BTC  │    10 │"
    assert lines[4] == "│ ETH  │   200 │"
    assert lines[5] == "└──────┴───────┘"

    with_summary = format_table(
        headers=["A", "B"],
        rows=[["1", "2"]],
        summary=("Total cached instruments:", "123 456"),
    )
    s_lines = with_summary.splitlines()
    assert len(s_lines[0]) == len(s_lines[-2]) == len(s_lines[-1])
    assert "Total cached instruments:" in s_lines[-2]
    assert s_lines[-2].endswith("123 456 │")


def test_format_table_without_border() -> None:
    plain = format_table(
        headers=["Name", "Val"],
        rows=[["BTC", "10"], ["ETH", "200"]],
        alignments=["left", "right"],
        border=False,
    )
    assert plain.splitlines() == [
        "Name  Val",
        "---------",
        "BTC    10",
        "ETH   200",
    ]
