# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec


class BybitConfig(msgspec.Struct, frozen=True):
    api_key: str | None = None
    api_secret: str | None = None


class TBankConfig(msgspec.Struct, frozen=True):
    token: str


type GatewayConfig = BybitConfig | TBankConfig
