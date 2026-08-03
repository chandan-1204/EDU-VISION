"""
app/database/schemas/auth.py
----------------------------
Authentication request and response schemas.
"""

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