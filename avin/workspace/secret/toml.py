# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import tomli as tomllib


class SecretToml:
    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise FileNotFoundError(f"Secret file not found: {path}")

        self._path = path.resolve()

        with self._path.open("rb") as f:
            data = tomllib.load(f)

        self._secrets = _parse_secrets(data)

    def __str__(self) -> str:
        return str(self._path)

    def __repr__(self) -> str:
        return f"SecretToml(path={str(self._path)!r})"

    @property
    def path(self) -> Path:
        return self._path

    @property
    def bybit_api_key(self) -> str | None:
        return self._secrets["bybit_api_key"]

    @property
    def bybit_api_secret(self) -> str | None:
        return self._secrets["bybit_api_secret"]

    @property
    def tbank_token(self) -> str | None:
        return self._secrets["tbank_token"]

    @property
    def moex_login(self) -> str | None:
        return self._secrets["moex_login"]

    @property
    def moex_password(self) -> str | None:
        return self._secrets["moex_password"]

    @property
    def moex_api_key(self) -> str | None:
        return self._secrets["moex_api_key"]


def _parse_secrets(data: dict[str, object]) -> dict[str, str | None]:
    parsed: dict[str, str | None] = {}
    for key in _SECRET_KEYS:
        if key not in data:
            parsed[key] = None
            continue

        raw = data[key]
        if not isinstance(raw, str):
            raise ValueError(
                f"Invalid type for '{key}' in secret.toml: "
                f"expected str, got {type(raw).__name__}"
            )

        cleaned = raw.strip()
        parsed[key] = cleaned if cleaned else None

    return parsed


_SECRET_KEYS = (
    "bybit_api_key",
    "bybit_api_secret",
    "tbank_token",
    "moex_login",
    "moex_password",
    "moex_api_key",
)
