"""Mapping-profile and canonical-value tests for file POS import."""

import json
from datetime import UTC
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from rada_cloud.errors import AppError
from rada_cloud.pos import (
    MAX_UPLOAD_BYTES,
    MappingProfile,
    _decimal,
    _mapped,
    _source_datetime,
    import_file,
)


def test_profile_maps_public_square_shape_and_ignores_unknown_record_fields() -> None:
    fixture = Path(__file__).parent / "fixtures" / "square_order_format.json"
    record = json.loads(fixture.read_text())
    profile = MappingProfile.model_validate(
        {
            "fields": {
                "ticket_id": "id",
                "created_at": "created_at",
                "updated_at": "updated_at",
                "status": "state",
                "lines": "line_items",
            },
            "line_fields": {
                "line_id": "uid",
                "product_name": "name",
                "quantity": "quantity",
                "unit_price": "base_price_money.amount",
            },
            "timezone": "UTC",
            "currency_decimals": 2,
            "money_representation": "MINOR",
            "status_mapping": {"COMPLETED": "CLOSED"},
        }
    )
    assert _mapped(record, profile)["ticket_id"] == "sample-order-001"
    assert record["line_items"][0]["base_price_money"]["amount"] == 2200


def test_profile_rejects_unknown_or_dangerous_profile_keys() -> None:
    base = {"timezone": "UTC", "currency_decimals": 2, "status_mapping": {}}
    with pytest.raises(ValidationError):
        MappingProfile.model_validate({**base, "fields": {"money": "x"}})
    with pytest.raises(ValidationError):
        MappingProfile.model_validate({**base, "fields": {"ticket_id": "__class__"}})
    with pytest.raises(ValidationError):
        MappingProfile.model_validate({**base, "fields": {}, "eval": "print(1)"})


def test_decimal_and_timezone_conversion_are_exact() -> None:
    assert _decimal("22.00") == Decimal("22.00")
    converted = _source_datetime("2026-12-01T10:15:00", "Africa/Casablanca")
    assert converted.tzinfo is UTC
    assert converted.isoformat().endswith("+00:00")


def test_upload_size_and_content_type_are_rejected_before_database_access() -> None:
    with pytest.raises(AppError, match="Upload exceeds") as too_large:
        import_file(
            None,
            tenant_id=uuid4(),
            integration_id=uuid4(),
            filename="large.json",
            content_type="application/json",
            data=b"0" * (MAX_UPLOAD_BYTES + 1),
        )
    assert too_large.value.code == "UPLOAD_TOO_LARGE"
    with pytest.raises(AppError) as wrong_type:
        import_file(
            None,
            tenant_id=uuid4(),
            integration_id=uuid4(),
            filename="bad.bin",
            content_type="application/octet-stream",
            data=b"payload",
        )
    assert wrong_type.value.code == "UNSUPPORTED_MEDIA_TYPE"
