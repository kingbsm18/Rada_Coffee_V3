"""Create the first Control operator without a built-in credential."""

from __future__ import annotations

import getpass
import os
from uuid import uuid4

from argon2 import PasswordHasher
from sqlalchemy import select
from sqlalchemy.orm import Session

from rada_cloud.config import Settings
from rada_cloud.db.models import PasswordCredential, PlatformUser
from rada_cloud.db.session import make_engine


def main() -> None:
    """Prompt for missing bootstrap values and create one platform operator."""
    settings = Settings()
    email = (
        os.environ.get("RADA_BOOTSTRAP_EMAIL")
        or input("Platform operator email: ").strip().casefold()
    )
    password = os.environ.get("RADA_BOOTSTRAP_PASSWORD") or getpass.getpass("Initial password: ")
    if len(password) < 12:
        raise SystemExit("Initial password must contain at least 12 characters")
    engine = make_engine(settings)
    try:
        with Session(engine) as db, db.begin():
            if db.scalar(select(PlatformUser.id).where(PlatformUser.email == email)):
                raise SystemExit("A platform user with that email already exists")
            user_id = uuid4()
            db.add(PlatformUser(id=user_id, email=email, display_name=email))
            db.add(
                PasswordCredential(
                    id=uuid4(),
                    platform_user_id=user_id,
                    password_hash=PasswordHasher().hash(password),
                )
            )
    finally:
        engine.dispose()
    print("Platform operator created")


if __name__ == "__main__":
    main()
