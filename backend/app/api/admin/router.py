"""
app/api/admin/router.py
-----------------------
Admin API routes.
"""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.admin.service import (
    get_all_users,
    get_user_by_uuid,
    provision_admin_user,
    provision_student_user,
    provision_teacher_user,
    update_user_status,
)
from app.api.auth.dependencies import require_admin, require_super_admin
from app.core.roles import UserRole
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.provisioning import (
    AdminProvisionRequest,
    StudentProvisionRequest,
    TeacherProvisionRequest,
    UpdateUserStatusRequest,
)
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
    Return registered users within the admin's college scope.
    Super Admins can see all users.
    """

    college_id = None if current_user.role == UserRole.SUPER_ADMIN else current_user.college_id
    users = get_all_users(db, college_id=college_id)
    return [UserResponse.from_user(u) for u in users]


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
    Return a single user within the admin's college scope.
    """

    college_id = None if current_user.role == UserRole.SUPER_ADMIN else current_user.college_id
    user = get_user_by_uuid(
        db,
        user_id=user_id,
        college_id=college_id,
    )
    return UserResponse.from_user(user)


@router.post(
    "/provision/student",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Provision student account",
)
def provision_student(
    payload: StudentProvisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Provision a student account with INVITED status within the administrator's college.
    """
    user = provision_student_user(
        db=db,
        current_user=current_user,
        payload=payload,
    )
    return UserResponse.from_user(user)


@router.post(
    "/provision/teacher",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Provision teacher account",
)
def provision_teacher(
    payload: TeacherProvisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Provision a teacher account with INVITED status within the administrator's college.
    """
    user = provision_teacher_user(
        db=db,
        current_user=current_user,
        payload=payload,
    )
    return UserResponse.from_user(user)


@router.post(
    "/provision/admin",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Provision college admin (Super Admin only)",
)
def provision_admin(
    payload: AdminProvisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    """
    Provision an administrator for a college. Restricted to Super Admin.
    """
    user = provision_admin_user(
        db=db,
        current_user=current_user,
        payload=payload,
    )
    return UserResponse.from_user(user)


@router.patch(
    "/users/{user_id}/status",
    response_model=UserResponse,
    summary="Update user lifecycle status",
)
def update_status(
    user_id: uuid.UUID,
    payload: UpdateUserStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Update a user's account lifecycle status (ACTIVE, SUSPENDED, DEACTIVATED, etc.).
    """
    user = update_user_status(
        db=db,
        current_user=current_user,
        user_id=user_id,
        payload=payload,
    )
    return UserResponse.from_user(user)