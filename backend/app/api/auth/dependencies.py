"""
app/api/auth/dependencies.py
----------------------------
Authentication and authorization dependencies.
"""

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
from app.database.database import get_db
from app.database.models.user import User
from app.core.roles import UserRole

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

    except ValueError:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID.",
        )

    user = get_user_by_id(
        db,
        user_id,
    )

    if user is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    return user


# ---------------------------------------------------------------------
# Active User
# ---------------------------------------------------------------------


def get_current_active_user(
    current_user: User = Depends(
        get_current_user
    ),
) -> User:
    """
    Return an active authenticated user.
    """

    if not current_user.is_active:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled.",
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
def require_admin(

    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.SUPER_ADMIN,
        )
    ),
):
    return current_user

def require_teacher(
    current_user: User = Depends(
        require_roles(
            UserRole.TEACHER,
            UserRole.ADMIN,
            UserRole.SUPER_ADMIN,
        )
    ),
):
    return current_user

def require_student(
    current_user: User = Depends(
        require_roles(UserRole.STUDENT)
    ),
):
    return current_user
# ---------------------------------------------------------------------
# Role Convenience Dependencies
# ---------------------------------------------------------------------

def require_admin():
    """
    Allow access only to Admin users.
    """
    return require_roles(UserRole.ADMIN)


def require_teacher():
    """
    Allow access only to Teacher users.
    """
    return require_roles(UserRole.TEACHER)


def require_student():
    """
    Allow access only to Student users.
    """
    return require_roles(UserRole.STUDENT)