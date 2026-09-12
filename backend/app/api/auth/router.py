"""
app/api/auth/router.py
----------------------
Authentication API routes.
"""

from fastapi import APIRouter, Depends, status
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
from app.database.schemas.user import UserResponse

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