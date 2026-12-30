"""Provisional file based POS ingestion and strict declarative mapping profiles."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Literal, Protocol
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from rada_cloud.db.models import AuditEvent
from rada_cloud.errors import AppError

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_TYPES = {"text/csv", "application/json"}
CANONICAL_FIELDS = {
    "ticket_id",
    "revision",
    "created_at",
    "updated_at",
    "currency",
    "status",
    "lines",
    "line_id",
    "product_ref",
    "product_name",
    "quantity",
    "unit_price",
    "line_status",
    "source_at",
}
TICKET_STATUSES = {"OPEN", "PAID", "CLOSED", "VOIDED", "PARTIALLY_REFUNDED", "REFUNDED"}
LINE_STATUSES = {"ACTIVE", "VOIDED", "DELETED", "REFUNDED"}


class MappingProfile(BaseModel):
    """Validated field-path mapping; keys cannot select executable behavior."""

    model_config = ConfigDict(strict=True, extra="forbid")
    fields: dict[str, str]
    line_fields: dict[str, str] = Field(default_factory=dict)
    timezone: str
    currency_decimals: int = Field(ge=0, le=6)
    money_representation: Literal["MAJOR", "MINOR"] = "MAJOR"
    status_mapping: dict[str, str]
    line_status_mapping: dict[str, str] = Field(default_factory=dict)
    product_mapping: dict[str, str] = Field(default_factory=dict)
    required_fields: list[str] = Field(default_factory=lambda: ["ticket_id", "created_at", "lines"])
    unusable_if_missing: list[str] = Field(default_factory=lambda: ["ticket_id", "created_at"])

    @field_validator(
        "fields", "line_fields", "status_mapping", "line_status_mapping", "product_mapping"
    )
    @classmethod
    def safe_keys(cls, value: dict[str, str]) -> dict[str, str]:
        for key in value:
            if not key or "__" in key or key.startswith("_"):
                raise ValueError("mapping keys must be plain field names")
        return value

    @field_validator("status_mapping")
    @classmethod
    def known_ticket_statuses(cls, value: dict[str, str]) -> dict[str, str]:
        if set(value.values()) - TICKET_STATUSES:
            raise ValueError("status mapping target is not a canonical ticket status")
        return value

    @field_validator("line_status_mapping")
    @classmethod
    def known_line_statuses(cls, value: dict[str, str]) -> dict[str, str]:
        if set(value.values()) - LINE_STATUSES:
            raise ValueError("status mapping target is not a canonical line status")
        return value

    @model_validator(mode="after")
    def mapping_is_supported(self) -> MappingProfile:
        if (set(self.fields) | set(self.line_fields)) - CANONICAL_FIELDS:
            raise ValueError("unknown canonical field")
        if any(
            not path or any(part.startswith("_") for part in path.split("."))
            for path in (*self.fields.values(), *self.line_fields.values())
        ):
            raise ValueError("field paths must be non-empty public paths")
        if (set(self.required_fields) | set(self.unusable_if_missing)) - CANONICAL_FIELDS:
            raise ValueError("unknown required field")
        try:
            ZoneInfo(self.timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("unknown timezone") from exc
        return self


@dataclass(frozen=True)
class ConnectorCapabilities:
    per_line_timestamps: bool
    voids_and_refunds: bool
    revisions: bool
    stable_ids: bool
    expected_delay_seconds: int | None


class PosConnector(Protocol):
    capabilities: ConnectorCapabilities

    def read_records(self, payload: bytes, content_type: str) -> Iterator[dict[str, Any]]: ...


class FileImportConnector:
    """CSV/JSON file connector that emits mapping-profile-shaped records."""

    capabilities = ConnectorCapabilities(False, False, True, True, None)

    def read_records(self, payload: bytes, content_type: str) -> Iterator[dict[str, Any]]:
        return _records(payload, content_type)


def _path(record: Mapping[str, Any], path: str) -> Any:
    value: Any = record
    for part in path.split("."):
        if isinstance(value, Mapping):
            value = value.get(part)
        elif isinstance(value, list) and part.isdecimal():
            index = int(part)
            value = value[index] if index < len(value) else None
        else:
            return None
    return value


def _mapped(record: Mapping[str, Any], profile: MappingProfile) -> dict[str, Any]:
    result = {target: _path(record, path) for target, path in profile.fields.items()}
    return result


def _mapped_line(record: Mapping[str, Any], profile: MappingProfile) -> dict[str, Any]:
    return {target: _path(record, path) for target, path in profile.line_fields.items()}


def _records(data: bytes, content_type: str) -> Iterator[dict[str, Any]]:
    if content_type == "application/json":
        loaded = json.loads(data, parse_float=Decimal)
        if isinstance(loaded, dict):
            yield loaded
        elif isinstance(loaded, list) and all(isinstance(row, dict) for row in loaded):
            yield from loaded
        else:
            raise ValueError("JSON file must contain an object or an array of objects")
        return
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if not reader.fieldnames:
        raise ValueError("CSV header is required")
    for row in reader:
        yield dict(row)


def _source_datetime(value: Any, timezone: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("source timestamp is required")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(timezone))
    return parsed.astimezone(UTC)


def _decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("invalid decimal amount or quantity") from exc


def _quality(required_missing: list[str], unusable_if_missing: list[str]) -> tuple[str, str]:
    if not required_missing:
        return "COMPLETE", ""
    reason = "Missing or invalid required fields: " + ", ".join(sorted(required_missing))
    return ("UNUSABLE" if set(unusable_if_missing) & set(required_missing) else "PARTIAL", reason)


def import_file(
    session: Session,
    *,
    tenant_id: UUID,
    integration_id: UUID,
    filename: str,
    content_type: str,
    data: bytes,
    source: str = "file",
) -> dict[str, Any]:
    """Land all records before normalization; failures retain their raw rows."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise AppError("UPLOAD_TOO_LARGE", "Upload exceeds the maximum size", 413)
    if content_type not in ALLOWED_TYPES:
        raise AppError("UNSUPPORTED_MEDIA_TYPE", "Only CSV and JSON files are accepted", 415)
    from rada_cloud.db.models import MappingProfileRow, PosIntegration, RawLanding

    integration = session.scalar(
        select(PosIntegration).where(
            PosIntegration.id == integration_id, PosIntegration.tenant_id == tenant_id
        )
    )
    if integration is None:
        raise AppError("NOT_FOUND", "POS integration not found", 404)
    profile_row = session.scalar(
        select(MappingProfileRow)
        .where(
            MappingProfileRow.tenant_id == tenant_id,
            MappingProfileRow.integration_id == integration_id,
        )
        .order_by(MappingProfileRow.version.desc())
    )
    if profile_row is None:
        raise AppError("MAPPING_PROFILE_MISSING", "No mapping profile is configured", 409)
    try:
        profile = MappingProfile.model_validate(profile_row.profile)
    except ValidationError as exc:
        raise AppError("MAPPING_PROFILE_INVALID", "Mapping profile is invalid", 409) from exc

    file_hash = hashlib.sha256(data).hexdigest()
    already = session.scalar(
        select(RawLanding.id)
        .where(
            RawLanding.tenant_id == tenant_id,
            RawLanding.integration_id == integration_id,
            RawLanding.file_hash == file_hash,
        )
        .limit(1)
    )
    if already is not None:
        return {"accepted": 0, "duplicate": 1, "rejected": 0, "outcomes": [{"status": "duplicate"}]}

    file_landing = RawLanding(
        id=uuid4(),
        tenant_id=tenant_id,
        establishment_id=integration.establishment_id,
        integration_id=integration_id,
        mapping_profile_id=profile_row.id,
        file_hash=file_hash,
        content_hash=file_hash,
        record_number=0,
        payload={"raw_text": data.decode("utf-8", "replace")},
        raw_bytes=data,
        provenance={"filename": filename, "content_type": content_type, "kind": source},
        received_at=datetime.now(UTC),
        processing_state="LANDED",
        rejection_reason=None,
    )
    session.add(file_landing)
    session.flush()
    try:
        rows = FileImportConnector().read_records(data, content_type)
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raw = RawLanding(
            id=uuid4(),
            tenant_id=tenant_id,
            establishment_id=integration.establishment_id,
            integration_id=integration_id,
            mapping_profile_id=profile_row.id,
            file_hash=file_hash,
            content_hash=hashlib.sha256(data).hexdigest(),
            record_number=1,
            payload={"raw_text": data.decode("utf-8", "replace")},
            raw_bytes=data,
            provenance={"filename": filename, "content_type": content_type, "parse_stage": "file"},
            received_at=datetime.now(UTC),
            processing_state="REJECTED",
            rejection_reason="Malformed file",
        )
        session.add(raw)
        session.flush()
        file_landing.processing_state = "REJECTED"
        file_landing.rejection_reason = "Malformed file"
        session.add(
            AuditEvent(
                id=uuid4(),
                tenant_id=tenant_id,
                action=f"POS_{source.upper()}_IMPORT",
                metadata_json={"accepted": 0, "duplicate": 0, "rejected": 1},
            )
        )
        return {
            "accepted": 0,
            "duplicate": 0,
            "rejected": 1,
            "outcomes": [{"status": "rejected", "reason": str(exc)}],
        }

    received_at = datetime.now(UTC)
    landings: list[RawLanding] = []
    try:
        for number, row in enumerate(rows, start=1):
            encoded = json.dumps(
                row, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
            ).encode()
            landing = RawLanding(
                id=uuid4(),
                tenant_id=tenant_id,
                establishment_id=integration.establishment_id,
                integration_id=integration_id,
                mapping_profile_id=profile_row.id,
                file_hash=file_hash,
                content_hash=hashlib.sha256(encoded).hexdigest(),
                record_number=number,
                payload=json.loads(encoded),
                raw_bytes=encoded,
                provenance={
                    "filename": filename,
                    "content_type": content_type,
                    "record_number": number,
                },
                received_at=received_at,
                processing_state="LANDED",
                rejection_reason=None,
            )
            session.add(landing)
            session.flush()
            landings.append(landing)
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        file_landing.processing_state = "REJECTED"
        file_landing.rejection_reason = "Malformed file"
        session.add(
            AuditEvent(
                id=uuid4(),
                tenant_id=tenant_id,
                action=f"POS_{source.upper()}_IMPORT",
                metadata_json={"accepted": 0, "duplicate": 0, "rejected": 1},
            )
        )
        return {
            "accepted": 0,
            "duplicate": 0,
            "rejected": 1,
            "outcomes": [{"status": "rejected", "reason": str(exc)}],
        }
    session.flush()
    file_landing.processing_state = "PARSED"

    from rada_cloud.db.models import PosTicket, PosTicketLine

    outcomes: list[dict[str, Any]] = []
    counts = {"accepted": 0, "duplicate": 0, "rejected": 0}
    for landing in landings:
        savepoint = session.begin_nested()
        try:
            raw_record = landing.payload
            ticket = _mapped(raw_record, profile)
            missing = [key for key in profile.required_fields if ticket.get(key) in (None, "")]
            lines = ticket.get("lines")
            if lines is None:
                missing.append("lines")
                lines = []
            elif not isinstance(lines, list):
                raise ValueError("lines must be a list")
            if ticket.get("ticket_id") in (None, "") or ticket.get("created_at") in (None, ""):
                raise ValueError("ticket identity and source creation time are required")
            grade, reason = _quality(missing, profile.unusable_if_missing)
            provider_id = str(ticket["ticket_id"])
            revision = None if ticket.get("revision") in (None, "") else str(ticket["revision"])
            existing = session.scalar(
                select(PosTicket.id).where(
                    PosTicket.tenant_id == tenant_id,
                    PosTicket.integration_id == integration_id,
                    PosTicket.provider_ticket_id == provider_id,
                    PosTicket.provider_revision.is_not_distinct_from(revision),
                )
            )
            if existing:
                landing.processing_state = "DUPLICATE"
                savepoint.commit()
                counts["duplicate"] += 1
                outcomes.append({"record": landing.record_number, "status": "duplicate"})
                continue
            source_created = _source_datetime(ticket.get("created_at"), profile.timezone)
            canonical = PosTicket(
                id=uuid4(),
                tenant_id=tenant_id,
                establishment_id=integration.establishment_id,
                integration_id=integration_id,
                raw_landing_id=landing.id,
                provider_ticket_id=provider_id,
                provider_revision=revision,
                source_created_at=source_created,
                source_updated_at=_source_datetime(ticket["updated_at"], profile.timezone)
                if ticket.get("updated_at")
                else None,
                received_at=received_at,
                currency=ticket.get("currency"),
                status=profile.status_mapping.get(str(ticket.get("status", "")), "UNKNOWN"),
                completeness_grade=grade,
                completeness_reason=reason,
            )
            session.add(canonical)
            session.flush()
            for index, raw_line in enumerate(lines):
                if not isinstance(raw_line, dict):
                    raise ValueError(f"line {index + 1} must be an object")
                line_values = _mapped_line(raw_line, profile)
                line_id = str(line_values.get("line_id") or index + 1)
                line_grade, line_reason = _quality(
                    [
                        key
                        for key in ("quantity", "unit_price")
                        if line_values.get(key) in (None, "")
                    ],
                    [],
                )
                unit_price = _decimal(line_values.get("unit_price"))
                if unit_price is not None and profile.money_representation == "MINOR":
                    unit_price /= Decimal(10) ** profile.currency_decimals
                session.add(
                    PosTicketLine(
                        id=uuid4(),
                        tenant_id=tenant_id,
                        establishment_id=integration.establishment_id,
                        ticket_id=canonical.id,
                        provider_line_id=line_id,
                        product_ref=profile.product_mapping.get(
                            str(line_values.get("product_ref")), line_values.get("product_ref")
                        ),
                        product_name=line_values.get("product_name"),
                        quantity=_decimal(line_values.get("quantity")),
                        unit_price=unit_price,
                        currency=ticket.get("currency"),
                        status=profile.line_status_mapping.get(
                            str(line_values.get("line_status", "")),
                            str(line_values.get("line_status"))
                            if line_values.get("line_status") in LINE_STATUSES
                            else "UNKNOWN",
                        ),
                        source_at=_source_datetime(line_values["source_at"], profile.timezone)
                        if line_values.get("source_at")
                        else None,
                        received_at=received_at,
                        completeness_grade=line_grade,
                        completeness_reason=line_reason,
                    )
                )
            session.flush()
            savepoint.commit()
            landing.processing_state = "ACCEPTED"
            counts["accepted"] += 1
            outcomes.append(
                {
                    "record": landing.record_number,
                    "status": "accepted",
                    "completeness": grade,
                    "reason": reason,
                }
            )
        except (ValueError, TypeError, KeyError, InvalidOperation, IntegrityError) as exc:
            if savepoint.is_active:
                savepoint.rollback()
            landing.processing_state = "REJECTED"
            landing.rejection_reason = str(exc)
            counts["rejected"] += 1
            outcomes.append(
                {"record": landing.record_number, "status": "rejected", "reason": str(exc)}
            )

    session.add(
        AuditEvent(
            id=uuid4(),
            tenant_id=tenant_id,
            action=f"POS_{source.upper()}_IMPORT",
            metadata_json=counts.copy(),
        )
    )
    return {**counts, "outcomes": outcomes}
