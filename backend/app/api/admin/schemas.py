"""
app/api/admin/schemas.py
------------------------
Schemas used by the Admin module.
"""

from pydantic import BaseModel, Field

from app.core.roles import UserRole


class UpdateRoleRequest(BaseModel):
    """
    Request to update a user's role.
    """

    role: UserRole


class CreateTeacherRequest(BaseModel):
    """
    Admin creates a teacher account.
    """

    full_name: str = Field(min_length=2, max_length=255)

    email: str

    phone_number: str | None = None

    password: str = Field(min_length=8)