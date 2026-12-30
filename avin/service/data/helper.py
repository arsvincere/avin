# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.watchlist import Watchlist
from avin.workspace.data.toml import GroupSpec

log = logging.getLogger(__name__)


def collect_symbols(
    group: GroupSpec,
    watchlists: list[Watchlist],
) -> list[Symbol]:
    symbols = set(group.symbols)

    for wl in watchlists:
        for iid in wl:
            if iid.provider is not group.provider:
                log.warning(
                    f"Skip {iid} from watchlist '{wl.name}': "
                    f"expected provider {group.provider}"
                )
                continue
            symbols.add(iid.symbol)

    result = list(symbols)
    result.sort(key=lambda symbol: symbol.ticker.value)

    return result
