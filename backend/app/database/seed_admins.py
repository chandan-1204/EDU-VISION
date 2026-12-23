"""
backend/app/database/seed_admins.py
-----------------------------------
Opt-in development seeding for initial Administrator and Super Administrator accounts.

SECURITY:
  - Never uses hardcoded passwords.
  - Never overwrites passwords, roles, or active status of existing accounts.
  - Never reactivates suspended/deactivated administrators.
  - Never prints credentials to stdout or logs.
  - Only runs automatically when ENVIRONMENT=development AND AUTO_SEED=true.
"""

from __future__ import annotations

import logging
import os
import uuid

from sqlalchemy import text

from app.core.config import settings
from app.core.roles import AccountStatus, UserRole
from app.core.security import hash_password
from app.database.database import SessionLocal, engine
from app.database.models.institution import Institution
from app.database.models.user import User

logger = logging.getLogger(__name__)


def _validate_seed_password(env_name: str, value: str | None) -> str | None:
    if not value or not value.strip():
        return None
    pw = value.strip()
    if len(pw.encode("utf-8")) > 72 or len(pw) < 12:
        logger.warning(
            "Skipping seed account creation: %s must be between 12 and 72 UTF-8 bytes.",
            env_name,
        )
        return None
    return pw


def seed_default_admins(force_dev_cli: bool = False) -> None:
    """
    Create initial development administrator accounts ONLY if they do not already exist
    and explicit secure passwords are supplied via environment variables:
      - SEED_ADMIN_PASSWORD
      - SEED_SUPER_ADMIN_PASSWORD
    """
    if not force_dev_cli and not (settings.is_development and settings.AUTO_SEED):
        logger.info("Skipping admin auto-seed (requires ENVIRONMENT=development and AUTO_SEED=true).")
        return

    if settings.is_production:
        raise RuntimeError("Automatic admin seeding is forbidden in production/staging environments.")

    admin_password = _validate_seed_password(
        "SEED_ADMIN_PASSWORD",
        settings.SEED_ADMIN_PASSWORD or os.getenv("SEED_ADMIN_PASSWORD"),
    )
    super_admin_password = _validate_seed_password(
        "SEED_SUPER_ADMIN_PASSWORD",
        settings.SEED_SUPER_ADMIN_PASSWORD or os.getenv("SEED_SUPER_ADMIN_PASSWORD"),
    )

    if not admin_password and not super_admin_password:
        logger.info(
            "No SEED_ADMIN_PASSWORD or SEED_SUPER_ADMIN_PASSWORD configured; skipping admin seed."
        )
        return

    # Ensure 'super_admin' exists in Postgres enum type (best-effort)
    try:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.execute(text("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'super_admin';"))
    except Exception as exc:
        logger.debug("Enum check notice during seed: %s", exc)

    with SessionLocal() as db:
        created_count = 0

        if admin_password:
            sz_inst = db.query(Institution).filter(Institution.code == "SZ").first()
            existing_admin = db.query(User).filter(User.email == "admin.sz@sampoorna.edu").first()
            if existing_admin is None:
                admin_sz = User(
                    id=uuid.uuid4(),
                    full_name="Institution Administrator",
                    email="admin.sz@sampoorna.edu",
                    hashed_password=hash_password(admin_password),
                    role=UserRole.ADMIN,
                    status=AccountStatus.ACTIVE,
                    is_active=True,
                    is_verified=True,
                    college_id=sz_inst.id if sz_inst else None,
                )
                db.add(admin_sz)
                created_count += 1
                logger.info("Created initial development college admin account (email=%s).", admin_sz.email)
            else:
                logger.info(
                    "Development college admin already exists (%s); leaving password and status untouched.",
                    existing_admin.email,
                )

        if super_admin_password:
            existing_super = db.query(User).filter(User.email == "superadmin@eduvision.ai").first()
            if existing_super is None:
                super_admin = User(
                    id=uuid.uuid4(),
                    full_name="EDU-VISION Super Administrator",
                    email="superadmin@eduvision.ai",
                    hashed_password=hash_password(super_admin_password),
                    role=UserRole.SUPER_ADMIN,
                    status=AccountStatus.ACTIVE,
                    is_active=True,
                    is_verified=True,
                    college_id=None,
                )
                db.add(super_admin)
                created_count += 1
                logger.info("Created initial development super admin account (email=%s).", super_admin.email)
            else:
                logger.info(
                    "Development super admin already exists (%s); leaving password and status untouched.",
                    existing_super.email,
                )

        if created_count > 0:
            db.commit()


if __name__ == "__main__":
    seed_default_admins(force_dev_cli=True)
