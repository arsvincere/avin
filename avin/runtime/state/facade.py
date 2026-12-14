# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.runtime.state.account import AccountState
from avin.runtime.state.asset import AssetState
from avin.runtime.state.feature import FeatureState
from avin.runtime.state.port import PortState
from avin.runtime.state.subscription import SubscriptionState


class State:
    def __init__(
        self,
        *,
        max_assets: int | None = None,
    ) -> None:
        self._asset_state = AssetState(max_assets=max_assets)
        self._feature_state = FeatureState()
        self._subscription_state = SubscriptionState()
        self._account_state = AccountState()
        self._port_state = PortState()

    @property
    def asset(self) -> AssetState:
        return self._asset_state

    @property
    def feature(self) -> FeatureState:
        return self._feature_state

    @property
    def subscription(self) -> SubscriptionState:
        return self._subscription_state

    @property
    def account(self) -> AccountState:
        return self._account_state

    @property
    def port(self) -> PortState:
        return self._port_state

    def clear(self) -> None:
        self._port_state.clear()
        self._account_state.clear()
        self._subscription_state.clear()
        self._feature_state.clear()
        self._asset_state.clear()
