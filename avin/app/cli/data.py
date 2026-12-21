# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging
import time

import click

from avin.app.cli.types import INSTRUMENT_ID, MARKET_DATA, PROVIDER, YEAR
from avin.app.data.tui import MarketDataTui
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.year import Year
from avin.runtime.context import Context

log = logging.getLogger(__name__)


@click.group(invoke_without_command=True)
@click.pass_context
def data(click_ctx: click.Context) -> None:
    """Manage market data."""

    if click_ctx.invoked_subcommand is not None:
        return

    # ctx: Context = click_ctx.obj
    _silence_console_logging_for_tui()
    MarketDataTui().run()


@data.command("info")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Filter by data provider.",
)
@click.pass_obj
def info(ctx: Context, provider: Provider | None) -> None:
    """Show summary of cached market data."""

    result = ctx.svc.data.info(provider)
    click.echo(result.report())


@data.command("download")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    required=True,
    help="Data provider name.",
)
@click.option(
    "-i",
    "--instrument",
    type=INSTRUMENT_ID,
    required=True,
    help="Instrument ID (e.g. bybit.perpetual.btcusdt).",
)
@click.option(
    "-d",
    "--data",
    "md",
    type=MARKET_DATA,
    required=True,
    help="Market data type (e.g. bar_1m, bar_1h, tick).",
)
@click.option(
    "-y",
    "--year",
    type=YEAR,
    default=None,
    help="Year to download (defaults to all available history).",
)
@click.pass_obj
def download(
    ctx: Context,
    provider: Provider,
    instrument: InstrumentId,
    md: MarketData,
    year: Year | None,
) -> None:
    """Download historical market data."""

    click.echo(f"Downloading {md} for {instrument} ({provider})...")
    result = asyncio.run(
        ctx.svc.data.download(provider, instrument, md, year)
    )
    click.echo(result.report())


@data.command("convert")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    required=True,
    help="Data provider name.",
)
@click.option(
    "-i",
    "--instrument",
    type=INSTRUMENT_ID,
    required=True,
    help="Instrument ID (e.g. bybit.perpetual.btcusdt).",
)
@click.option(
    "-d",
    "--data",
    "source",
    type=MARKET_DATA,
    required=True,
    help="Source market data type (e.g. bar_1m).",
)
@click.option(
    "-t",
    "--target",
    type=MARKET_DATA,
    required=True,
    help="Target market data type (e.g. bar_5m).",
)
@click.option(
    "-y",
    "--year",
    type=YEAR,
    default=None,
    help="Year to convert (defaults to all available years).",
)
@click.pass_obj
def convert(
    ctx: Context,
    provider: Provider,
    instrument: InstrumentId,
    source: MarketData,
    target: MarketData,
    year: Year | None,
) -> None:
    """Convert market data to another timeframe or type."""

    click.echo(
        f"Converting {source} -> {target} for {instrument} ({provider})..."
    )
    result = ctx.svc.data.convert(provider, instrument, source, target, year)
    click.echo(result.report())


@data.command("update")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Filter by data provider.",
)
@click.option(
    "-i",
    "--instrument",
    type=INSTRUMENT_ID,
    default=None,
    help="Filter by instrument ID (requires --provider).",
)
@click.option(
    "-d",
    "--data",
    "md",
    type=MARKET_DATA,
    default=None,
    help="Filter by market data type (requires --instrument).",
)
@click.pass_obj
def update(
    ctx: Context,
    provider: Provider | None,
    instrument: InstrumentId | None,
    md: MarketData | None,
) -> None:
    """Update cached market data to the latest completed bars."""

    if provider is None and instrument is not None:
        raise click.UsageError(
            "Cannot specify '--instrument' or '--data' without '--provider'."
        )
    if instrument is None and md is not None:
        raise click.UsageError(
            "Cannot specify '--data' without '--instrument'."
        )

    result = asyncio.run(ctx.svc.data.update(provider, instrument, md))
    click.echo(result.report())


@data.command("delete")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Data provider name (if omitted, deletes data for all providers).",
)
@click.option(
    "-i",
    "--instrument",
    type=INSTRUMENT_ID,
    default=None,
    help="Instrument ID (requires --provider).",
)
@click.option(
    "-d",
    "--data",
    "md",
    type=MARKET_DATA,
    default=None,
    help="Market data type (requires --instrument).",
)
@click.option(
    "-y",
    "--year",
    type=YEAR,
    default=None,
    help="Year to delete (requires --data).",
)
@click.option(
    "-Y",
    "--yes",
    is_flag=True,
    help="Confirm deletion without prompt.",
)
@click.pass_obj
def delete(
    ctx: Context,
    provider: Provider | None,
    instrument: InstrumentId | None,
    md: MarketData | None,
    year: Year | None,
    yes: bool,
) -> None:
    """Delete cached market data."""

    if provider is None and (
        instrument is not None or md is not None or year is not None
    ):
        raise click.UsageError(
            "Cannot specify '--instrument', '--data' or '--year' "
            "without '--provider'."
        )
    if instrument is None and (md is not None or year is not None):
        raise click.UsageError(
            "Cannot specify '--data' or '--year' without '--instrument'."
        )
    if md is None and year is not None:
        raise click.UsageError("Cannot specify '--year' without '--data'.")

    if not yes:
        target = f"{provider}" if provider is not None else "ALL providers"
        click.confirm(f"Delete market data for {target}?", abort=True)

    result = ctx.svc.data.delete(provider, instrument, md, year)
    click.echo(result.report())


@data.command("sync")
@click.option(
    "-f",
    "--force",
    is_flag=True,
    help="Re-download existing files from scratch.",
)
@click.option(
    "-s",
    "--status",
    is_flag=True,
    help="Show sync plan without making any changes.",
)
@click.pass_obj
def sync(
    ctx: Context,
    force: bool,
    status: bool,
) -> None:
    """Sync market data with data.toml manifest."""

    for i in _ATTEMPTS:
        try:
            result = asyncio.run(
                ctx.svc.data.sync(force=force, status=status)
            )
            click.echo(result.report())
            return
        except Exception as exc:
            msg = f"Failed to sync (attempt {i}/{_ATTEMPTS[-1]}): {exc}"
            log.exception(msg)
            time.sleep(_DELAY)


@data.command("prune")
@click.pass_obj
def prune(ctx: Context) -> None:
    """Remove cached market data not listed in data.toml."""

    result = ctx.svc.data.prune()
    click.echo(result.report())


_ATTEMPTS = range(1, 11)
_DELAY = 60


def _silence_console_logging_for_tui() -> None:
    logger = logging.getLogger("avin")
    for handler in list(logger.handlers):
        if isinstance(handler, logging.StreamHandler) and not isinstance(
            handler, logging.FileHandler
        ):
            logger.removeHandler(handler)
            handler.close()
