"""
app/database/schemas/auth.py
----------------------------
Authentication request and response schemas.
"""

import uuid

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)

from app.core.roles import UserRole


# ---------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------


class RegisterRequest(BaseModel):
    """Schema for user registration."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
    )

    full_name: str = Field(
        ...,
        min_length=2,
        max_length=255,
    )

    email: EmailStr

    phone_number: str | None = None

    password: str = Field(
        ...,
        min_length=8,
    )

    confirm_password: str = Field(
        ...,
        min_length=8,
    )

    role: UserRole | str = UserRole.STUDENT
    college_id: uuid.UUID | None = None
    usn: str | None = None
    branch: str | None = None
    semester: int | None = None
    section: str | None = None
    department: str | None = None
    teacher_id: str | None = None
    designation: str | None = None

    @model_validator(mode="after")
    def validate_password(self):
        """Validate password strength."""

        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")

        password = self.password

        if not any(c.isupper() for c in password):
            raise ValueError(
                "Password must contain at least one uppercase letter."
            )

        if not any(c.islower() for c in password):
            raise ValueError(
                "Password must contain at least one lowercase letter."
            )

        if not any(c.isdigit() for c in password):
            raise ValueError(
                "Password must contain at least one number."
            )

        special = "!@#$%^&*()_-+=<>?/[]{}"

        if not any(c in special for c in password):
            raise ValueError(
                "Password must contain at least one special character."
            )

        return self


# ---------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------


class LoginRequest(BaseModel):
    """Schema for user login."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
    )

    email: EmailStr

    password: str


# ---------------------------------------------------------------------
# Token
# ---------------------------------------------------------------------


class TokenResponse(BaseModel):
    """JWT token response."""

    access_token: str

    token_type: str = "bearer"


# ---------------------------------------------------------------------
# JWT Payload
# ---------------------------------------------------------------------


class TokenPayload(BaseModel):
    """JWT payload."""

    sub: str
    role: UserRole
    exp: int
    college_id: str | None = None
    status: str | None = None


# ---------------------------------------------------------------------
# OTP Schemas
# ---------------------------------------------------------------------


class VerifyOTPRequest(BaseModel):
    """Schema for email OTP verification."""
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6, description="6-digit verification code")


class ResendOTPRequest(BaseModel):
    """Schema for requesting a new OTP."""
    email: EmailStr


class OTPResponse(BaseModel):
    """Response returned after OTP operations."""
    success: bool
    message: str
    status: str | None = None
    account_status: str | None = None
    is_verified: bool = False


# ---------------------------------------------------------------------
# Change Password
# ---------------------------------------------------------------------


class ChangePasswordRequest(BaseModel):
    """Schema for changing password."""

    old_password: str

    new_password: str = Field(
        ...,
        min_length=8,
    )

    confirm_password: str = Field(
        ...,
        min_length=8,
    )

    @model_validator(mode="after")
    def validate_password(self):

        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match.")

        return self


# ---------------------------------------------------------------------
# Forgot Password
# ---------------------------------------------------------------------


class ForgotPasswordRequest(BaseModel):
    """Forgot password request."""

    email: EmailStr


# ---------------------------------------------------------------------
# Reset Password
# ---------------------------------------------------------------------


class ResetPasswordRequest(BaseModel):
    """Reset password request."""

    token: str

    password: str = Field(
        ...,
        min_length=8,
    )

    confirm_password: str = Field(
        ...,
        min_length=8,
    )

    @model_validator(mode="after")
    def validate_password(self):

        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")

        return self