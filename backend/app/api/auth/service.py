"""
app/api/auth/service.py
-----------------------
Authentication service layer.
"""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.auth.otp_service import (
    generate_and_store_otp,
    verify_user_otp,
)
from app.core.jwt import create_access_token
from app.core.roles import AccountStatus, UserRole
from app.core.security import (
    hash_password,
    password_needs_rehash,
    verify_password,
)
from app.core.config import settings
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.teacher_profile import ApprovalStatus, TeacherProfile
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

    Supports public self-registration for:
    - STUDENT: requires USN, creates StudentProfile with status PENDING.
    - TEACHER: requires department, creates TeacherProfile with status PENDING.
    ADMIN and SUPER_ADMIN self-registration is strictly forbidden (403).

    Validates institution affiliation, checks uniqueness, and issues an email verification OTP.
    """
    # Defense-in-depth: block privileged roles BEFORE any DB lookup (prevents probing)
    clean_role_val = payload.role
    if isinstance(clean_role_val, UserRole):
        target_role = clean_role_val
    elif isinstance(clean_role_val, str):
        try:
            target_role = UserRole(clean_role_val.lower().strip())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role for registration.",
            )
    else:
        target_role = UserRole.STUDENT

    if target_role in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-registration is not permitted for administrator roles.",
        )

    existing = get_user_by_email(
        db,
        payload.email,
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered.",
        )

    # Validate college affiliation
    if not payload.college_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Institution/College is required for registration.",
        )

    institution = db.execute(
        select(Institution).where(Institution.id == payload.college_id)
    ).scalar_one_or_none()

    if not institution or not institution.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or inactive college/institution.",
        )

    clean_usn = None
    if target_role == UserRole.STUDENT:
        # Validate USN
        if not payload.usn or not payload.usn.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="USN is required for student registration.",
            )

        clean_usn = payload.usn.strip().upper()
        existing_usn = db.execute(
            select(StudentProfile).where(
                StudentProfile.college_id == payload.college_id,
                func.upper(StudentProfile.usn) == clean_usn,
            )
        ).scalar_one_or_none()

        if existing_usn:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="USN is already registered in this college.",
            )
    elif target_role == UserRole.TEACHER:
        if payload.teacher_id and payload.teacher_id.strip():
            clean_tid = payload.teacher_id.strip()
            existing_tid = db.execute(
                select(TeacherProfile).where(
                    TeacherProfile.college_id == payload.college_id,
                    TeacherProfile.teacher_id == clean_tid,
                )
            ).scalar_one_or_none()
            if existing_tid:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Teacher ID is already registered in this college.",
                )

    user = User(
        id=uuid.uuid4(),
        full_name=payload.full_name,
        email=payload.email.lower().strip(),
        phone_number=payload.phone_number,
        hashed_password=hash_password(
            payload.password
        ),
        role=target_role,
        status=AccountStatus.PENDING,
        college_id=payload.college_id,
        is_active=True,
        is_verified=False,
    )

    try:
        db.add(user)
        db.flush()

        if target_role == UserRole.STUDENT:
            student_profile = StudentProfile(
                user_id=user.id,
                college_id=payload.college_id,
                usn=clean_usn,
                branch=payload.branch or "Computer Science & Engineering",
                semester=payload.semester or 1,
                section=payload.section or "A",
            )
            db.add(student_profile)
            user.student_profile = student_profile
        elif target_role == UserRole.TEACHER:
            dept = payload.department or payload.branch or "Computer Science & Engineering"
            tid = payload.teacher_id.strip() if payload.teacher_id and payload.teacher_id.strip() else f"T-{uuid.uuid4().hex[:6].upper()}"
            teacher_profile = TeacherProfile(
                user_id=user.id,
                college_id=payload.college_id,
                department=dept,
                institution=institution.name,
                teacher_id=tid,
                approval_status=ApprovalStatus.PENDING,
            )
            db.add(teacher_profile)
            user.teacher_profile = teacher_profile

        db.commit()
        db.refresh(user)

        # Generate initial OTP for email verification (dispatches official email automatically)
        generate_and_store_otp(db=db, user=user)

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user.",
        )

    return UserResponse.from_user(user)


# ---------------------------------------------------------------------
# Authenticate
# ---------------------------------------------------------------------


def authenticate_user(
    db: Session,
    login: LoginRequest,
) -> User:
    """
    Authenticate a user using email and password.
    Enforces active account status and rejection of inactive/pending accounts.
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

    if not verify_password(
        login.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled.",
        )

    # Check lifecycle account status
    user_status = user.status
    status_val = user_status.value if hasattr(user_status, "value") else str(user_status)

    if status_val != AccountStatus.ACTIVE.value:
        if status_val in (AccountStatus.PENDING.value, AccountStatus.INVITED.value):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Account pending verification (status: {status_val}). Please verify your OTP or await administrator approval.",
            )
        elif status_val == AccountStatus.OTP_VERIFIED.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account email verified. Awaiting institution administrator approval.",
            )
        elif status_val == AccountStatus.SUSPENDED.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account has been suspended. Please contact your institution administrator.",
            )
        elif status_val == AccountStatus.DEACTIVATED.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account has been deactivated.",
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Account is not active (status: {status_val}).",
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
        user_id=user.id,
        role=user.role,
        college_id=user.college_id,
        status=user.status.value if hasattr(user.status, "value") else str(user.status),
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
    )


# ---------------------------------------------------------------------
# OTP Verification & Resend
# ---------------------------------------------------------------------


def verify_account_otp(
    db: Session,
    payload: VerifyOTPRequest,
) -> OTPResponse:
    """
    Verify OTP for an invited or pending account.
    - If user is INVITED (pre-provisioned by college admin), transitions to ACTIVE.
    - If user is PENDING (self-registered), transitions to OTP_VERIFIED (awaiting admin approval).
    """

    user = get_user_by_email(db, payload.email)
    if not user:
        # Return uniform response to prevent account enumeration
        return OTPResponse(
            success=True,
            message="If an eligible account exists for this email, a verification OTP has been sent.",
            status=None,
            account_status=None,
            is_verified=False,
        )

    try:
        is_valid = verify_user_otp(db, user, payload.otp)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    user_status = user.status
    status_val = user_status.value if hasattr(user_status, "value") else str(user_status)

    if status_val == AccountStatus.INVITED.value:
        # Only admin-provisioned STUDENT/TEACHER invitations activate on OTP verification.
        # ADMIN / SUPER_ADMIN accounts must never be activated by OTP alone.
        if user.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrator accounts cannot be activated via OTP alone.",
            )
        user.status = AccountStatus.ACTIVE
        user.is_verified = True
        db.commit()
        db.refresh(user)
        return OTPResponse(
            success=True,
            message="OTP verified successfully. Your account is now active.",
            status=AccountStatus.ACTIVE.value,
            account_status=AccountStatus.ACTIVE.value,
            is_verified=True,
        )
    elif status_val == AccountStatus.PENDING.value:
        # Self-registered STUDENT and TEACHER accounts BOTH move to OTP_VERIFIED
        # and require authorized institutional administrator approval before login.
        user.status = AccountStatus.OTP_VERIFIED
        user.is_verified = True
        db.commit()
        db.refresh(user)

        role_msg = (
            "Email verified successfully. Your faculty account is awaiting institution administrator approval."
            if user.role == UserRole.TEACHER
            else "Email verified successfully. Your account is verified and awaiting administrator approval."
        )
        return OTPResponse(
            success=True,
            message=role_msg,
            status=AccountStatus.OTP_VERIFIED.value,
            account_status=AccountStatus.OTP_VERIFIED.value,
            is_verified=True,
        )
    elif status_val == AccountStatus.ACTIVE.value:
        return OTPResponse(
            success=True,
            message="Account is already active.",
            status=AccountStatus.ACTIVE.value,
            account_status=AccountStatus.ACTIVE.value,
            is_verified=True,
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Cannot verify OTP for account with status: {status_val}",
        )


def resend_account_otp(
    db: Session,
    payload: ResendOTPRequest,
) -> OTPResponse:
    """
    Resend verification OTP for pending or invited accounts.
    """

    user = get_user_by_email(db, payload.email)
    if not user:
        # Return uniform response to prevent account enumeration
        return OTPResponse(
            success=True,
            message="If an eligible account exists for this email, a verification OTP has been sent.",
            status=None,
            account_status=None,
            is_verified=False,
        )

    user_status = user.status
    status_val = user_status.value if hasattr(user_status, "value") else str(user_status)

    if status_val == AccountStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is already active.",
        )

    if status_val in (AccountStatus.SUSPENDED.value, AccountStatus.DEACTIVATED.value):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot resend OTP for suspended or deactivated account.",
        )

    generate_and_store_otp(db=db, user=user)

    return OTPResponse(
        success=True,
        message="A new verification OTP has been generated and sent.",
        status=status_val,
        account_status=status_val,
        is_verified=bool(getattr(user, "is_verified", False)),
    )