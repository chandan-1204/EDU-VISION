"""
app/database/schemas/auth.py
----------------------------
Authentication request and response schemas.
"""

from __future__ import annotations

import uuid

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.core.roles import UserRole
from app.core.security import validate_password_strength

ALLOWED_SELF_REGISTER_ROLES = {UserRole.STUDENT, UserRole.TEACHER}


# ---------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------


class RegisterRequest(BaseModel):
    """Schema for public user registration (STUDENT or PENDING TEACHER only)."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
    )

    full_name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    phone_number: str | None = Field(default=None, max_length=20)
    password: str = Field(..., min_length=8, max_length=72)
    confirm_password: str = Field(..., min_length=8, max_length=72)

    role: UserRole = UserRole.STUDENT
    college_id: uuid.UUID | None = None
    usn: str | None = Field(default=None, max_length=50)
    branch: str | None = Field(default=None, max_length=100)
    semester: int | None = Field(default=None, ge=1, le=8)
    section: str | None = Field(default=None, max_length=10)
    department: str | None = Field(default=None, max_length=100)
    teacher_id: str | None = Field(default=None, max_length=50)
    designation: str | None = Field(default=None, max_length=100)

    @field_validator("role", mode="before")
    @classmethod
    def validate_self_register_role(cls, v):
        """Public registration must NEVER allow ADMIN or SUPER_ADMIN creation."""
        if v is None:
            return UserRole.STUDENT
        raw = v.value if isinstance(v, UserRole) else str(v).lower().strip()
        try:
            role_enum = UserRole(raw)
        except ValueError as exc:
            raise ValueError("Invalid role for public registration.") from exc
        if role_enum not in ALLOWED_SELF_REGISTER_ROLES:
            raise ValueError(
                "Self-registration is permitted only for student or teacher accounts. "
                "Administrator accounts must be provisioned by an authorized administrator."
            )
        return role_enum

    @model_validator(mode="after")
    def validate_password(self):
        """Validate password confirmation, strength, and bcrypt byte ceiling."""
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        validate_password_strength(self.password)
        return self


# ---------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------


class LoginRequest(BaseModel):
    """Schema for user login."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    password: str = Field(..., max_length=72)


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
    jti: str | None = None
    typ: str | None = None
    iss: str | None = None


# ---------------------------------------------------------------------
# OTP Schemas
# ---------------------------------------------------------------------


class VerifyOTPRequest(BaseModel):
    """Schema for email OTP verification."""

    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6, description="6-digit verification code")

    @field_validator("otp")
    @classmethod
    def validate_digits(cls, v: str) -> str:
        clean = v.strip()
        if not clean.isdigit() or len(clean) != 6:
            raise ValueError("OTP must be a 6-digit numeric code.")
        return clean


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
# Change / Forgot / Reset / Set Password
# ---------------------------------------------------------------------


class ChangePasswordRequest(BaseModel):
    """Schema for changing password."""

    old_password: str
    new_password: str = Field(..., min_length=8, max_length=72)
    confirm_password: str = Field(..., min_length=8, max_length=72)

    @model_validator(mode="after")
    def validate_password(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        validate_password_strength(self.new_password)
        return self


class ForgotPasswordRequest(BaseModel):
    """Forgot password request."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Reset or onboarding set-password request using a single-use token."""

    token: str = Field(..., min_length=16, max_length=256)
    password: str = Field(..., min_length=8, max_length=72)
    confirm_password: str = Field(..., min_length=8, max_length=72)

    @model_validator(mode="after")
    def validate_password(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        validate_password_strength(self.password)
        return self


class MessageResponse(BaseModel):
    """Generic safe confirmation message response."""

    message: str
