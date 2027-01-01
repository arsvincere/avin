# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from enum import StrEnum


class FileFormat(StrEnum):
    BIN = "bin"
    JSON = "json"
    PARQUET = "parquet"
    TEXT = "txt"

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> FileFormat:
        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown format '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
