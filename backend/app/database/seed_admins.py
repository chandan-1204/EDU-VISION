"""
backend/app/database/seed_admins.py
-----------------------------------
Seeds or updates default Administrator and Super Administrator accounts.
"""

import uuid
from sqlalchemy import text
from app.database.database import engine, SessionLocal
from app.database.models.user import User
from app.database.models.institution import Institution
from app.core.roles import UserRole, AccountStatus
from app.core.security import hash_password, verify_password


def seed_default_admins():
    # 1. Ensure 'super_admin' exists in Postgres enum type
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        try:
            conn.execute(text("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'super_admin';"))
            print("Postgres enum user_role verified for 'super_admin'.")
        except Exception as e:
            print(f"Enum update notice: {e}")

    with SessionLocal() as db:
        # 2. Seed / Update College Admin (SZ - Sampoorna Institute)
        sz_inst = db.query(Institution).filter(Institution.code == "SZ").first()
        admin_sz = db.query(User).filter(User.email == "admin.sz@sampoorna.edu").first()
        if not admin_sz:
            admin_sz = User(
                id=uuid.uuid4(),
                full_name="Dr. Ramesh (Dean Academics)",
                email="admin.sz@sampoorna.edu",
                role=UserRole.ADMIN,
                status=AccountStatus.ACTIVE,
                is_active=True,
                is_verified=True,
                college_id=sz_inst.id if sz_inst else None,
            )
            db.add(admin_sz)

        admin_sz.hashed_password = hash_password("AdminPassword123!")
        admin_sz.role = UserRole.ADMIN
        admin_sz.status = AccountStatus.ACTIVE
        admin_sz.is_active = True
        admin_sz.is_verified = True
        if sz_inst:
            admin_sz.college_id = sz_inst.id

        # 3. Seed / Update Super Admin
        super_admin = db.query(User).filter(User.email == "superadmin@eduvision.ai").first()
        if not super_admin:
            super_admin = User(
                id=uuid.uuid4(),
                full_name="EDU-VISION Super Administrator",
                email="superadmin@eduvision.ai",
                role=UserRole.SUPER_ADMIN,
                status=AccountStatus.ACTIVE,
                is_active=True,
                is_verified=True,
                college_id=None,
            )
            db.add(super_admin)

        super_admin.hashed_password = hash_password("SuperAdminPassword123!")
        super_admin.role = UserRole.SUPER_ADMIN
        super_admin.status = AccountStatus.ACTIVE
        super_admin.is_active = True
        super_admin.is_verified = True

        db.commit()
        db.refresh(admin_sz)
        db.refresh(super_admin)

        print("\n" + "=" * 60)
        print("DEFAULT ADMINISTRATOR CREDENTIALS SEEDED SUCCESSFULLY")
        print("=" * 60)
        print(f"1. Institution Administrator (College Admin):")
        print(f"   - Email:    {admin_sz.email}")
        print(f"   - Password: AdminPassword123!")
        print(f"   - Role:     {admin_sz.role.value}")
        print(f"   - College:  Sampoorna Institute of Technology and Research (SZ)")
        admin_status = admin_sz.status.value if hasattr(admin_sz.status, "value") else str(admin_sz.status)
        super_status = super_admin.status.value if hasattr(super_admin.status, "value") else str(super_admin.status)
        print(f"   - Status:   {admin_status} (Active)")
        print("-" * 60)
        print(f"2. Super Administrator (Platform Admin):")
        print(f"   - Email:    {super_admin.email}")
        print(f"   - Password: SuperAdminPassword123!")
        print(f"   - Role:     {super_admin.role.value if hasattr(super_admin.role, 'value') else str(super_admin.role)}")
        print(f"   - Scope:    Global (Multi-Institution)")
        print(f"   - Status:   {super_status} (Active)")
        print("=" * 60 + "\n")


if __name__ == "__main__":
    seed_default_admins()
