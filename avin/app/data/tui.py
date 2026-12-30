# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import DataTable, Footer, Header, Log, Sparkline, Static


class MarketDataTui(App[None]):
    CSS = """
    Screen { layout: vertical; }
    #body { height: 1fr; }
    #left { width: 45%; border: round $accent; }
    #right { width: 55%; }
    #stats { height: 10; border: round $primary; }
    #logs { height: 1fr; border: round $secondary; }
    """

    BINDINGS = [
        ("r", "refresh", "Refresh"),
        ("c", "cache_selected", "Cache"),
        ("q", "quit", "Quit"),
    ]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="body"):
            yield DataTable(id="instruments")
            with Vertical(id="right"):
                yield Static("Coverage / Throughput", id="stats")
                yield Sparkline([], summary_function=max)
                yield Log(id="logs")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#instruments", DataTable[str])
        table.add_columns("Provider", "Exchange", "Category", "Cached")
