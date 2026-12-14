# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio

import click

from avin.app.cli.types import CATEGORY, EXCHANGE, PROVIDER
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.runtime.context import Context


@click.group()
@click.pass_context
def instruments(click_ctx: click.Context) -> None:
    """Manage cached instruments."""

    wsp = click_ctx.obj
    wsp.setup_log()
    ctx = Context.lab(wsp)
    click_ctx.obj = ctx


@instruments.command("cache")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Data provider name (defaults to all providers in data.toml).",
)
@click.pass_obj
def cache(ctx: Context, provider: Provider | None) -> None:
    """Download and cache instruments from data providers."""

    target = str(provider) if provider is not None else "configured providers"
    click.echo(f"Caching instruments for {target}...")
    results = asyncio.run(ctx.svc.instruments.cache(provider))
    if not results:
        click.echo("No providers configured in data.toml.")
        return

    for result in results:
        click.echo(result.report())


@instruments.command("info")
@click.pass_obj
def info(ctx: Context) -> None:
    """Show summary of cached instruments."""

    result = ctx.svc.instruments.info()
    click.echo(result.report())


@instruments.command("list")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    required=True,
    help="Data provider name.",
)
@click.option(
    "-e",
    "--exchange",
    type=EXCHANGE,
    default=None,
    help="Filter by exchange.",
)
@click.option(
    "-c",
    "--category",
    type=CATEGORY,
    default=None,
    help="Filter by instrument category.",
)
@click.option(
    "-l",
    "--limit",
    type=click.IntRange(min=1),
    default=None,
    help="Maximum number of instruments to display.",
)
@click.pass_obj
def list_instruments(
    ctx: Context,
    provider: Provider,
    exchange: Exchange | None,
    category: Category | None,
    limit: int | None,
) -> None:
    """List cached instruments."""

    items = ctx.svc.instruments.get_list(provider, exchange, category)
    total = len(items)
    displayed = items[:limit] if limit is not None else items

    for item in displayed:
        click.echo(str(item.iid))

    if limit is not None and total > limit:
        click.echo(f"... ({limit} of {total})")


@instruments.command("search")
@click.argument("query", default="")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Filter by data provider.",
)
@click.option(
    "-e",
    "--exchange",
    type=EXCHANGE,
    default=None,
    help="Filter by exchange.",
)
@click.option(
    "-c",
    "--category",
    type=CATEGORY,
    default=None,
    help="Filter by instrument category.",
)
@click.pass_obj
def search(
    ctx: Context,
    query: str,
    provider: Provider | None,
    exchange: Exchange | None,
    category: Category | None,
) -> None:
    """Search cached instruments by ticker, ID, or name."""

    items = ctx.svc.instruments.search(query, provider, exchange, category)
    if not items:
        click.echo(f"No instruments matching '{query}'.")
        return

    for item in items:
        click.echo(f"{item.iid} - ({item.name})")


@instruments.command("prune")
@click.pass_obj
def prune(ctx: Context) -> None:
    """Remove cached instruments for providers not listed in data.toml."""

    result = ctx.svc.instruments.prune()
    click.echo(result.report())


@instruments.command("delete")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Data provider name (if omitted, deletes cache for all providers).",
)
@click.option(
    "-Y",
    "--yes",
    is_flag=True,
    help="Confirm deletion without prompt.",
)
@click.pass_obj
def delete(ctx: Context, provider: Provider | None, yes: bool) -> None:
    """Delete cached instruments."""

    target = str(provider) if provider is not None else "ALL providers"
    if not yes:
        click.confirm(
            f"Delete cached instruments for {target}?",
            abort=True,
        )

    result = ctx.svc.instruments.delete(provider)
    click.echo(result.report())
