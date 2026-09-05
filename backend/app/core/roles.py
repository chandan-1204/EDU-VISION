"""
app/core/roles.py
-----------------
Application role definitions.
"""

import enum


class UserRole(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"


class AccountStatus(str, enum.Enum):
    PENDING = "pending"
    INVITED = "invited"
    OTP_VERIFIED = "otp_verified"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"