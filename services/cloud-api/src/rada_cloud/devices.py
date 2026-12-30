"""Provision and revoke Edge boxes (operator CLI; no HTTP surface yet).

Run with the runtime database URL: `python -m rada_cloud.devices provision-box ...`.
The device token is printed once and only its SHA-256 digest is stored.
"""

from __future__ import annotations

import argparse
import json
import secrets
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from rada_cloud.config import Settings
from rada_cloud.db.session import make_engine, tenant_session
from rada_cloud.edge import digest_token

INITIAL_BOX_STATUS = "ACTIVE"  # PROVISIONAL: status vocabulary is undefined in the spec
CAMERA_STATUS = "ACTIVE"  # PROVISIONAL


def provision_box(
    db: Session, tenant_id: UUID, establishment_id: UUID, camera_names: list[str]
) -> dict[str, object]:
    """Create a box, its cameras and one credential inside a tenant-scoped transaction."""
    box_id, credential_id = uuid4(), uuid4()
    token = "rdc_" + secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    db.execute(
        text(
            "INSERT INTO device.edge_box (id, tenant_id, establishment_id, status, paired_at) "
            "VALUES (:id, :tenant_id, :establishment_id, :status, :now)"
        ),
        {
            "id": box_id,
            "tenant_id": tenant_id,
            "establishment_id": establishment_id,
            "status": INITIAL_BOX_STATUS,
            "now": now,
        },
    )
    db.execute(
        text(
            "INSERT INTO device.credential (id, tenant_id, establishment_id, box_id, secret_ref) "
            "VALUES (:id, :tenant_id, :establishment_id, :box_id, :secret_ref)"
        ),
        {
            "id": credential_id,
            "tenant_id": tenant_id,
            "establishment_id": establishment_id,
            "box_id": box_id,
            "secret_ref": digest_token(token),
        },
    )
    cameras: dict[str, str] = {}
    for name in camera_names:
        camera_id = uuid4()
        db.execute(
            text(
                "INSERT INTO device.camera (id, tenant_id, establishment_id, box_id, name, "
                "endpoint_secret_ref, status) VALUES (:id, :tenant_id, :establishment_id, "
                ":box_id, :name, :ref, :status)"
            ),
            {
                "id": camera_id,
                "tenant_id": tenant_id,
                "establishment_id": establishment_id,
                "box_id": box_id,
                "name": name,
                # The RTSP endpoint and its credentials stay on the Edge box (R16.2).
                "ref": f"edge-local:{camera_id}",
                "status": CAMERA_STATUS,
            },
        )
        cameras[name] = str(camera_id)
    return {"box_id": str(box_id), "cameras": cameras, "device_token": token}


def revoke_box(db: Session, tenant_id: UUID, box_id: UUID) -> bool:
    """Revoke a box and all of its credentials. Returns False when the box is unknown."""
    now = datetime.now(UTC)
    updated = db.execute(
        text(
            "UPDATE device.edge_box SET revoked_at = :now, status = 'REVOKED' "
            "WHERE id = :box_id AND tenant_id = :tenant_id AND revoked_at IS NULL"
        ),
        {"now": now, "box_id": box_id, "tenant_id": tenant_id},
    ).rowcount
    db.execute(
        text(
            "UPDATE device.credential SET revoked_at = :now "
            "WHERE box_id = :box_id AND tenant_id = :tenant_id AND revoked_at IS NULL"
        ),
        {"now": now, "box_id": box_id, "tenant_id": tenant_id},
    )
    return bool(updated)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="rada_cloud.devices")
    sub = parser.add_subparsers(dest="command", required=True)
    provision = sub.add_parser("provision-box")
    provision.add_argument("--tenant", type=UUID, required=True)
    provision.add_argument("--establishment", type=UUID, required=True)
    provision.add_argument("--camera", action="append", default=[], dest="cameras")
    revoke = sub.add_parser("revoke-box")
    revoke.add_argument("--tenant", type=UUID, required=True)
    revoke.add_argument("--box", type=UUID, required=True)
    args = parser.parse_args(argv)
    engine = make_engine(Settings())
    try:
        with tenant_session(engine, args.tenant) as db:
            if args.command == "provision-box":
                result = provision_box(db, args.tenant, args.establishment, args.cameras)
                print(json.dumps(result, indent=2))
            else:
                revoked = revoke_box(db, args.tenant, args.box)
                print(json.dumps({"revoked": revoked}))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
