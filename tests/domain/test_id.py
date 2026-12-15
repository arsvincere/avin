# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import uuid

import msgspec
import pytest
from avin.core.id import Id


class TestId:
    def test_new_generates_unique_uuid4(self) -> None:
        id1 = Id.new()
        id2 = Id.new()

        assert isinstance(id1.value, uuid.UUID)
        assert id1.value.version == 4
        assert id1 != id2
        assert len(str(id1)) == 36
        assert hash(id1) != hash(id2)

    def test_from_str_and_str_roundtrip(self) -> None:
        raw = "550e8400-e29b-41d4-a716-446655440000"
        parsed = Id.from_str(f"  {raw}\n")

        assert str(parsed) == raw
        assert parsed == Id(uuid.UUID(raw))

    @pytest.mark.parametrize("invalid", ["", "not-a-uuid", "12345"])
    def test_from_str_invalid_raises_value_error(self, invalid: str) -> None:
        with pytest.raises(ValueError):
            Id.from_str(invalid)

    def test_msgspec_json_and_msgpack_roundtrip(self) -> None:
        original = Id.new()

        json_data = msgspec.json.encode(original)
        assert msgspec.json.decode(json_data, type=Id) == original

        bin_data = msgspec.msgpack.encode(original)
        assert msgspec.msgpack.decode(bin_data, type=Id) == original
