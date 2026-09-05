"""
app/api/auth/dependencies.py
-----------------------------

Authentication and authorization dependencies.
"""

from __future__ import annotations

import uuid
from typing import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.api.auth.service import get_user_by_id
from app.core.jwt import (
    InvalidTokenError,
    TokenExpiredError,
    decode_access_token,
)
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.user import User


# ---------------------------------------------------------------------
# OAuth2 Scheme
# ---------------------------------------------------------------------

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/token"
)


# ---------------------------------------------------------------------
# Current User
# ---------------------------------------------------------------------

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Return the authenticated user.
    """

    try:
        payload = decode_access_token(token)

    except TokenExpiredError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = uuid.UUID(payload.sub)

    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = get_user_by_id(
        db,
        user_id,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


# ---------------------------------------------------------------------
# Active User
# ---------------------------------------------------------------------

def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Return an active authenticated user.
    Enforces that the user is enabled and has ACTIVE account lifecycle status.
    """

    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled.",
        )

    user_status = current_user.status
    status_val = user_status.value if hasattr(user_status, "value") else str(user_status)
    if status_val != AccountStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is not active (status: {status_val}).",
        )

    return current_user


# ---------------------------------------------------------------------
# Role Authorization
# ---------------------------------------------------------------------

def require_roles(
    *roles: UserRole,
) -> Callable:
    """
    Require one or more roles.
    """

    def role_checker(
        current_user: User = Depends(
            get_current_active_user
        ),
    ) -> User:

        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied.",
            )

        return current_user

    return role_checker


# ---------------------------------------------------------------------
# Individual Role Dependencies
# ---------------------------------------------------------------------

def require_super_admin(
    current_user: User = Depends(
        require_roles(
            UserRole.SUPER_ADMIN,
        )
    ),
) -> User:
    """
    Allow access only to Super Admin users.
    """

    return current_user


def require_admin(
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.SUPER_ADMIN,
        )
    ),
) -> User:
    """
    Allow access only to Admin and Super Admin users.
    """

    return current_user


def require_teacher(
    current_user: User = Depends(
        require_roles(
            UserRole.TEACHER,
            UserRole.ADMIN,
            UserRole.SUPER_ADMIN,
        )
    ),
) -> User:
    """
    Allow access to Teacher, Admin and Super Admin users.
    """

    return current_user


def require_student(
    current_user: User = Depends(
        require_roles(
            UserRole.STUDENT,
        )
    ),
) -> User:
    """
    Allow access only to Student users.
    """

    return current_user


# ---------------------------------------------------------------------
# Institution & IDOR Authorization Helpers
# ---------------------------------------------------------------------

def require_college_affiliation(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """
    Ensure the authenticated user belongs to an institution/college.
    Super Admins are exempt from mandatory college assignment.
    """

    if current_user.role != UserRole.SUPER_ADMIN and current_user.college_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not affiliated with any college/institution.",
        )

    return current_user


def verify_institution_access(
    current_user: User,
    target_college_id: uuid.UUID | None,
) -> None:
    """
    Enforce institution boundary.
    Super Admin has cross-college visibility.
    All other users can only access their own institution's scope.
    """

    if current_user.role == UserRole.SUPER_ADMIN:
        return

    if target_college_id is None or current_user.college_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-institution access is forbidden.",
        )

    if current_user.college_id != target_college_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: resource belongs to another institution.",
        )


def verify_student_access(
    current_user: User,
    target_student_user_id: uuid.UUID,
    target_student_college_id: uuid.UUID | None,
) -> None:
    """
    Enforce student data access and prevent IDOR:
    1. A student can only access their own data.
    2. A teacher/admin can access students only within their own institution.
    3. Super admin can access any student.
    """

    # Super Admin can access all students
    if current_user.role == UserRole.SUPER_ADMIN:
        return

    # User accessing their own student profile/data
    if current_user.id == target_student_user_id:
        return

    # Student cannot access another student's data (same or different college)
    if current_user.role == UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: students cannot access other students' private records.",
        )

    # Teachers and Admins must belong to the same college as the student
    if current_user.role in (UserRole.TEACHER, UserRole.ADMIN):
        verify_institution_access(current_user, target_student_college_id)
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You don't have permission to access this student's records.",
    )