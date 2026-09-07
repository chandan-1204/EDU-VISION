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


class AccessScope(str, enum.Enum):
    PUBLIC = "public"            # Globally accessible reference material
    INSTITUTION = "institution"  # Accessible to all users within the institution
    BRANCH = "branch"            # Accessible to users in the same branch within the institution
    SEMESTER = "semester"        # Accessible to users in the same semester (+ branch if set)
    SUBJECT = "subject"          # Accessible to users enrolled in the subject
    MODULE = "module"            # Accessible to users enrolled in the subject/module
    PRIVATE = "private"          # Accessible only to uploader / owner