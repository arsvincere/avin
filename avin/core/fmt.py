# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence
from decimal import Decimal
from typing import Literal

Align = Literal["left", "right"]


class Fmt:
    @staticmethod
    def truncate(text: str, max_len: int = 32) -> str:
        if len(text) <= max_len:
            return text

        return f"{text[: max_len - 3]}..."

    @staticmethod
    def int(value: int) -> str:
        """12345 -> 12 345"""
        return f"{value:,}".replace(",", " ")

    @staticmethod
    def float(value: float) -> str:
        """1.2e-05 -> 0.000012"""
        return format(Decimal(str(value)), "f")

    @staticmethod
    def compact(value: float) -> str:
        """Format with 3 digit and suffix K/M/B
        1_234_567_890 -> 1.23B
        1_234_567 -> 1.23M
        1_234 -> 1.23K
        234 -> 234
        1.123456 -> 1.12
        0.123456 -> 0.123
        0.000456 -> 0.000456
        0.000000456 -> 0.000456
        0.0000000001 -> 0.0000000001
        """
        abs_v = abs(value)
        if abs_v >= 1_000_000_000:
            return f"{value / 1_000_000_000:.3g}B"
        if abs_v >= 1_000_000:
            return f"{value / 1_000_000:.3g}M"
        if abs_v >= 1_000:
            return f"{value / 1_000:.3g}K"

        return format(Decimal(f"{value:.3g}"), "f")

    @staticmethod
    def file_size(num_bytes: int) -> str:
        units = ("B", "KB", "MB", "GB", "TB")
        size = float(num_bytes)

        for unit in units:
            if size < 1024.0 or unit == units[-1]:
                if unit == "B":
                    return f"{int(size)} B"
                return f"{size:.1f} {unit}"
            size /= 1024.0

        return f"{num_bytes} B"

    @staticmethod
    def years(years: list[int]) -> str:
        ordered = sorted(set(years))
        ranges: list[str] = []
        start = prev = ordered[0]

        for y in ordered[1:]:
            if y == prev + 1:
                prev = y
            else:
                ranges.append(
                    f"{start}" if start == prev else f"{start}-{prev}"
                )
                start = prev = y

        ranges.append(f"{start}" if start == prev else f"{start}-{prev}")

        return ", ".join(ranges)

    @staticmethod
    def table(
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        alignments: Sequence[Align] | None = None,
        summary: tuple[str, str] | None = None,
        border: bool = True,
    ) -> str:
        cols = len(headers)
        aligns: list[Align] = (
            list(alignments) if alignments is not None else ["left"] * cols
        )

        all_rows: list[Sequence[str]] = [headers, *rows]
        widths = [max(len(row[i]) for row in all_rows) for i in range(cols)]

        if not border:
            return _format_plain_table(headers, rows, widths, aligns)

        if summary is not None and cols > 0:
            label, val = summary
            min_inner = len(label) + len(val) + 3
            cur_inner = sum(w + 2 for w in widths) + (cols - 1)
            if min_inner > cur_inner:
                widths[-1] += min_inner - cur_inner

        def rule(left: str, cross: str, right: str) -> str:
            inner = cross.join("─" * (w + 2) for w in widths)
            return f"{left}{inner}{right}"

        def fmt_row(row: Sequence[str]) -> str:
            cells: list[str] = []
            for i, cell in enumerate(row):
                w = widths[i]
                padded = (
                    f"{cell:>{w}}" if aligns[i] == "right" else f"{cell:<{w}}"
                )
                cells.append(f" {padded} ")
            return f"│{'│'.join(cells)}│"

        top = rule("┌", "┬", "┐")
        mid = rule("├", "┼", "┤")

        lines = [top, fmt_row(headers), mid]
        lines.extend(fmt_row(row) for row in rows)

        if summary is not None:
            lines.append(rule("├", "┴", "┤"))
            label, val = summary
            inner_width = len(top) - 2
            gap = max(1, inner_width - len(label) - len(val) - 2)
            lines.append(f"│ {label}{' ' * gap}{val} │")
            lines.append(f"└{'─' * inner_width}┘")
        else:
            lines.append(rule("└", "┴", "┘"))

        return "\n".join(lines)


def _format_plain_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    widths: Sequence[int],
    aligns: Sequence[Align],
) -> str:
    def fmt_row(row: Sequence[str]) -> str:
        return "  ".join(
            f"{cell:>{widths[i]}}"
            if aligns[i] == "right"
            else f"{cell:<{widths[i]}}"
            for i, cell in enumerate(row)
        )

    head = fmt_row(headers)
    lines = [head, "-" * len(head)]
    lines.extend(fmt_row(row) for row in rows)

    return "\n".join(lines)
