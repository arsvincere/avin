# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""Bybit V5 REST API key & account info schema.

REST Endpoint: GET /v5/user/query-api

Raw JSON example (REST):
{
    "id": "13770661",                     # API key ID
    "note": "AVIN trading bot",           # API key note / label
    "apiKey": "xxxxxxxxxx",               # API key string
    "readOnly": 0,                        # 0: read/write, 1: read-only
    "secret": "",                         # always empty in response
    "permissions": {
        "ContractTrade": ["Order", "Position"],
        "Spot": ["SpotTrade"],
        "Wallet": ["AccountTransfer"],
        "Options": [],
        "Derivatives": [],
        "CopyTrading": [],
        "BlockTrade": [],
        "Exchange": [],
        "NFT": [],
        "Affiliate": []
    },
    "ips": ["*"],                         # IP whitelist ("*" = unrestricted)
    "type": 1,                            # 1: personal, 2: third-party app
    "deadlineDay": 85,                    # days until key expiration
    "expiredAt": "2025-07-02T07:57:04Z",  # expiration timestamp (ISO 8601)
    "createdAt": "2024-04-08T07:57:04Z",  # creation timestamp (ISO 8601)
    "unified": 1,                         # 1: Unified Trading Account (UTA)
    "uta": 1,                             # 1: UTA 2.0, 0: UTA 1.0
    "userID": 24617703,                   # Bybit account UID
    "inviterID": 0,                       # inviter UID (0 if none)
    "vipLevel": "No VIP",                 # VIP tier ("No VIP", "VIP-1"...)
    "mktMakerLevel": "0",                 # market maker level
    "affiliateID": 0,                     # affiliate ID
    "rsaPublicKey": "",                   # RSA public key (empty for HMAC)
    "isMaster": true,                     # true: main account, false: sub
    "parentUid": "0",                     # parent UID ("0" for main account)
    "kycLevel": "LEVEL_DEFAULT",          # KYC verification level
    "kycRegion": "RUS"                    # KYC region code
}
"""

from collections.abc import Sequence

import msgspec

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.account.venue import Venue
from avin.domain.market.money import Money
from avin.domain.order.order import AnyOrder


class BybitHttpAccountResponse(msgspec.Struct, frozen=True):
    # Уникальный числовой идентификатор аккаунта (UID) на Bybit
    user_id: int = msgspec.field(name="userID")

    @property
    def ext_id(self) -> str:
        return str(self.user_id)

    def to_account(
        self,
        account_id: Id,
        balances: Sequence[Money] = (),
        orders: Sequence[AnyOrder] = (),
        positions: Sequence[Position] = (),
    ) -> Account:
        return Account(
            id=account_id,
            venue=Venue.BYBIT,
            name="Unified",
            ext_id=self.ext_id,
            balances=tuple(balances),
            orders=tuple(orders),
            positions=tuple(positions),
        )
