"""
app/api/auth/router.py
----------------------
Authentication API routes.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.auth.dependencies import get_current_active_user
from app.api.auth.service import (
    login_user,
    register_user,
    resend_account_otp,
    verify_account_otp,
)
from app.core.rate_limit import (
    auth_rate_limiter,
    otp_rate_limiter,
    register_rate_limiter,
    resend_otp_rate_limiter,
)
from app.core.security import hash_password, verify_password
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.auth import (
    LoginRequest,
    OTPResponse,
    RegisterRequest,
    ResendOTPRequest,
    TokenResponse,
    VerifyOTPRequest,
)
from app.database.schemas.user import (
    ChangePasswordRequest,
    UpdateProfileRequest,
    UserResponse,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

# ---------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(register_rate_limiter)],
)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
):
    """
    Register a new user.
    """

    return register_user(
        db,
        payload,
    )


# ---------------------------------------------------------------------
# OTP Verification & Resend
# ---------------------------------------------------------------------


@router.post(
    "/verify-otp",
    response_model=OTPResponse,
    summary="Verify registration / invitation OTP",
    dependencies=[Depends(otp_rate_limiter)],
)
def verify_otp(
    payload: VerifyOTPRequest,
    db: Session = Depends(get_db),
):
    """
    Verify OTP code for an invited or pending account.
    """

    return verify_account_otp(
        db,
        payload,
    )


@router.post(
    "/resend-otp",
    response_model=OTPResponse,
    summary="Resend verification OTP",
    dependencies=[Depends(resend_otp_rate_limiter)],
)
def resend_otp(
    payload: ResendOTPRequest,
    db: Session = Depends(get_db),
):
    """
    Resend verification OTP code to the user's email.
    """

    return resend_account_otp(
        db,
        payload,
    )


# ---------------------------------------------------------------------
# Login (JSON)
# ---------------------------------------------------------------------


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(auth_rate_limiter)],
)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    """
    Login using JSON request.
    """

    return login_user(
        db,
        payload,
    )


# ---------------------------------------------------------------------
# Login (Swagger OAuth2)
# ---------------------------------------------------------------------


@router.post(
    "/token",
    response_model=TokenResponse,
    include_in_schema=False,
    dependencies=[Depends(auth_rate_limiter)],
)
def login_for_swagger(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    OAuth2 login for Swagger UI.
    """

    payload = LoginRequest(
        email=form_data.username,
        password=form_data.password,
    )

    return login_user(
        db,
        payload,
    )


# ---------------------------------------------------------------------
# Current User
# ---------------------------------------------------------------------


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_current_profile(
    current_user: User = Depends(
        get_current_active_user
    ),
):
    """
    Return the authenticated user's profile.
    """

    return UserResponse.from_user(
        current_user
    )


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update authenticated user profile",
)
def update_current_profile(
    payload: UpdateProfileRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Update profile details for the authenticated user.
    Permits updating full_name, phone_number, and student metadata (semester, section, branch).
    """
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone_number is not None:
        current_user.phone_number = payload.phone_number.strip() or None

    # If student, update student_profile attributes if supplied
    if current_user.student_profile is not None:
        sp = current_user.student_profile
        if payload.semester is not None:
            sp.semester = payload.semester
        if payload.section is not None:
            sp.section = payload.section.strip().upper() or None
        if payload.branch is not None:
            sp.branch = payload.branch.strip() or None

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return UserResponse.from_user(current_user)


@router.post(
    "/change-password",
    status_code=status.HTTP_200_OK,
    summary="Change account password",
)
def change_account_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Change password for the authenticated user.
    Requires validating current password before storing new bcrypt hash.
    """
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    current_user.hashed_password = hash_password(payload.new_password)
    db.add(current_user)
    db.commit()
    return {"message": "Password changed successfully."}


# ---------------------------------------------------------------------
# Phase 51: Enterprise SSO Sub-Router (/auth/sso/...)
# ---------------------------------------------------------------------
from app.api.auth.sso.router import router as sso_router  # noqa: E402

router.include_router(sso_router)
