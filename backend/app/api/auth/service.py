"""
app/api/auth/service.py
-----------------------
Authentication service layer.
"""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.jwt import create_access_token
from app.core.roles import UserRole
from app.core.security import (
    hash_password,
    password_needs_rehash,
    verify_password,
)
from app.database.models.user import User
from app.database.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from app.database.schemas.user import UserResponse


# ---------------------------------------------------------------------
# Get User
# ---------------------------------------------------------------------


def get_user_by_email(
    db: Session,
    email: str,
) -> User | None:
    """
    Return a user by email.
    """

    stmt = select(User).where(
        User.email == email.lower().strip()
    )

    return db.execute(stmt).scalar_one_or_none()


def get_user_by_id(
    db: Session,
    user_id: uuid.UUID,
) -> User | None:
    """
    Return a user by ID.
    """

    stmt = select(User).where(
        User.id == user_id
    )

    return db.execute(stmt).scalar_one_or_none()


# ---------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------


def register_user(
    db: Session,
    payload: RegisterRequest,
) -> UserResponse:
    """
    Register a new user.

    Every public registration is created as STUDENT.
    """

    existing = get_user_by_email(
        db,
        payload.email,
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email.lower().strip(),
        phone_number=payload.phone_number,
        hashed_password=hash_password(
            payload.password
        ),
        role=UserRole.STUDENT,
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user.",
        )

    return UserResponse.model_validate(user)


# ---------------------------------------------------------------------
# Authenticate
# ---------------------------------------------------------------------


def authenticate_user(
    db: Session,
    login: LoginRequest,
) -> User:
    """
    Authenticate a user using email and password.
    """

    user = get_user_by_email(
        db,
        login.email,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled.",
        )

    if not verify_password(
        login.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    # Upgrade password hash if algorithm changes
    if password_needs_rehash(
        user.hashed_password
    ):
        user.hashed_password = hash_password(
            login.password
        )

        db.commit()
        db.refresh(user)

    return user


# ---------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------


def login_user(
    db: Session,
    login: LoginRequest,
) -> TokenResponse:
    """
    Authenticate the user and return a JWT access token.
    """

    user = authenticate_user(
        db,
        login,
    )

    access_token = create_access_token(
        user.id,
        user.role,
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
    )