# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec


class AvinInfo(msgspec.Struct, frozen=True):
    message: str
    detail: str | None = None

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise ValueError("Message cannot be empty")


class AvinWarning(msgspec.Struct, frozen=True):
    message: str
    detail: str | None = None

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise ValueError("Message cannot be empty")


class AvinError(msgspec.Struct, frozen=True):
    message: str
    detail: str | None = None

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise ValueError("Message cannot be empty")


class AvinCritical(msgspec.Struct, frozen=True):
    message: str
    detail: str | None = None

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise ValueError("Message cannot be empty")


type SystemMessage = AvinInfo | AvinWarning | AvinError | AvinCritical
