"""
app/core/permissions.py
-----------------------
Role-based access control dependencies.
"""

from fastapi import Depends, HTTPException, status

from app.api.auth.dependencies import get_current_active_user
from app.core.roles import UserRole
from app.database.models.user import User


def require_roles(*allowed_roles: UserRole):
    """
    Allow access only if the authenticated user has one of the allowed roles.
    """

    def role_checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to perform this action.",
            )

        return current_user

    return role_checker