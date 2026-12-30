"""Operator CLI to onboard a POS: integration, mapping profile, webhook, poll source.

Uses the runtime database URL with an explicit tenant. Secrets are never accepted on the
command line: pass a reference such as `env:RADA_SECRET_ACME` and set that variable on the
service that needs it.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import text

from rada_cloud.config import Settings
from rada_cloud.db.session import make_engine, tenant_session
from rada_cloud.pos import MappingProfile
from rada_cloud.pos_inbound import run_poller

REF = re.compile(r"^env:RADA_SECRET_[A-Z0-9_]+$")


def _ref(value: str) -> str:
    if not REF.fullmatch(value):
        raise argparse.ArgumentTypeError("secret reference must look like env:RADA_SECRET_NAME")
    return value


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="rada_cloud.pos_admin")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create-integration")
    create.add_argument("--tenant", type=UUID, required=True)
    create.add_argument("--establishment", type=UUID, required=True)
    create.add_argument("--provider", required=True)
    create.add_argument("--profile", type=Path, required=True, help="mapping profile JSON file")
    create.add_argument("--capabilities", type=Path, help="capabilities JSON file")
    webhook = sub.add_parser("add-webhook")
    webhook.add_argument("--tenant", type=UUID, required=True)
    webhook.add_argument("--integration", type=UUID, required=True)
    webhook.add_argument("--secret-ref", type=_ref, required=True)
    webhook.add_argument("--items-path")
    poll = sub.add_parser("add-poll")
    poll.add_argument("--tenant", type=UUID, required=True)
    poll.add_argument("--integration", type=UUID, required=True)
    poll.add_argument("--url", required=True)
    poll.add_argument("--secret-ref", type=_ref)
    poll.add_argument("--items-path")
    poll.add_argument("--cursor-param")
    poll.add_argument("--cursor-path")
    poll.add_argument("--interval", type=int, default=60)
    run = sub.add_parser("run-poller")
    run.add_argument("--loop", action="store_true")
    args = parser.parse_args(argv)

    settings = Settings()
    engine = make_engine(settings)
    try:
        if args.command == "run-poller":
            run_poller(engine, allow_insecure=settings.environment != "production", loop=args.loop)
            return
        with tenant_session(engine, args.tenant) as db:
            if args.command == "create-integration":
                profile = json.loads(args.profile.read_text())
                MappingProfile.model_validate(profile)  # reject an invalid profile up front
                capabilities = (
                    json.loads(args.capabilities.read_text()) if args.capabilities else {}
                )
                integration_id = uuid4()
                db.execute(
                    text(
                        "INSERT INTO source.integration (id, tenant_id, establishment_id, "
                        "provider_code, capabilities) VALUES (:id, :t, :e, :p, CAST(:c AS jsonb))"
                    ),
                    {
                        "id": integration_id,
                        "t": args.tenant,
                        "e": args.establishment,
                        "p": args.provider,
                        "c": json.dumps(capabilities),
                    },
                )
                db.execute(
                    text(
                        "INSERT INTO source.mapping_profile (id, tenant_id, integration_id, "
                        "version, profile) VALUES (:id, :t, :i, 1, CAST(:p AS jsonb))"
                    ),
                    {
                        "id": uuid4(),
                        "t": args.tenant,
                        "i": integration_id,
                        "p": json.dumps(profile),
                    },
                )
                print(json.dumps({"integration_id": str(integration_id)}))
            else:
                establishment = db.scalar(
                    text("SELECT establishment_id FROM source.integration WHERE id = :i"),
                    {"i": args.integration},
                )
                if establishment is None:
                    raise SystemExit("integration not found for this tenant")
                if args.command == "add-webhook":
                    db.execute(
                        text(
                            "INSERT INTO source.webhook_endpoint (id, tenant_id, "
                            "establishment_id, integration_id, secret_ref, items_path) "
                            "VALUES (:id, :t, :e, :i, :s, :p)"
                        ),
                        {
                            "id": uuid4(),
                            "t": args.tenant,
                            "e": establishment,
                            "i": args.integration,
                            "s": args.secret_ref,
                            "p": args.items_path,
                        },
                    )
                    print(json.dumps({"webhook_path": f"/api/v1/pos/webhooks/{args.integration}"}))
                else:
                    db.execute(
                        text(
                            "INSERT INTO source.poll_source (id, tenant_id, establishment_id, "
                            "integration_id, url, auth_secret_ref, items_path, cursor_param, "
                            "cursor_path, interval_seconds) VALUES (:id, :t, :e, :i, :u, :s, "
                            ":p, :cp, :cpath, :n)"
                        ),
                        {
                            "id": uuid4(),
                            "t": args.tenant,
                            "e": establishment,
                            "i": args.integration,
                            "u": args.url,
                            "s": args.secret_ref,
                            "p": args.items_path,
                            "cp": args.cursor_param,
                            "cpath": args.cursor_path,
                            "n": args.interval,
                        },
                    )
                    print(json.dumps({"poll_source": "created"}))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
