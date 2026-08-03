"""
app/api/admin/service.py
------------------------
Admin service layer.
"""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.user import User


# ---------------------------------------------------------------------
# Get All Users
# ---------------------------------------------------------------------

def get_all_users(
    db: Session,
) -> list[User]:
    """
    Return all users.
    """

    stmt = select(User).order_by(User.created_at.desc())

    return db.execute(stmt).scalars().all()


# ---------------------------------------------------------------------
# Get User By UUID
# ---------------------------------------------------------------------

def get_user_by_uuid(
    db: Session,
    user_id: uuid.UUID,
) -> User:
    """
    Return a user by UUID.
    """

    stmt = select(User).where(User.id == user_id)

    user = db.execute(stmt).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return user