"""
app/api/admin/router.py
-----------------------
Admin API routes.
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.admin.service import (
    get_all_users,
    get_user_by_uuid,
)
from app.api.auth.dependencies import require_admin
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.user import UserResponse


router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
)


@router.get(
    "/users",
    response_model=list[UserResponse],
    summary="Get all users",
)
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Return all registered users.
    Accessible only by ADMIN and SUPER_ADMIN.
    """

    return get_all_users(db)


@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID",
)
def get_user(
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Return a single user.
    """

    return get_user_by_uuid(
        db,
        user_id,
    )