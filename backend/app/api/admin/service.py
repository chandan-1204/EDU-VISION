"""
app/api/admin/service.py
------------------------
Admin service layer.
"""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models.user import User


# ---------------------------------------------------------------------
# Get All Users
# ---------------------------------------------------------------------

def get_all_users(
    db: Session,
    college_id: uuid.UUID | None = None,
) -> list[User]:
    """
    Return users. If college_id is specified, restricts strictly to that institution.
    """

    stmt = select(User)
    if college_id is not None:
        stmt = stmt.where(User.college_id == college_id)
    stmt = stmt.order_by(User.created_at.desc())

    return list(db.execute(stmt).scalars().all())


# ---------------------------------------------------------------------
# Get User By UUID
# ---------------------------------------------------------------------

def get_user_by_uuid(
    db: Session,
    user_id: uuid.UUID,
    college_id: uuid.UUID | None = None,
) -> User:
    """
    Return a user by UUID, enforcing institution isolation when college_id is specified.
    """

    stmt = select(User).where(User.id == user_id)

    user = db.execute(stmt).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if college_id is not None and user.college_id != college_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: user belongs to another institution.",
        )

    return user


# ---------------------------------------------------------------------
# Provisioning & Lifecycle Management
# ---------------------------------------------------------------------

import secrets
from app.api.auth.otp_service import generate_and_store_otp
from app.core.roles import AccountStatus, UserRole
from app.core.security import hash_password
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.teacher_profile import ApprovalStatus, TeacherProfile
from app.database.schemas.provisioning import (
    AdminProvisionRequest,
    StudentProvisionRequest,
    TeacherProvisionRequest,
    UpdateUserStatusRequest,
)


def provision_student_user(
    db: Session,
    current_user: User,
    payload: StudentProvisionRequest,
) -> User:
    """
    Provision a student account within the administrator's college.
    Sets status=INVITED and issues a verification OTP.
    """

    if current_user.role == UserRole.SUPER_ADMIN:
        target_college_id = payload.college_id or current_user.college_id
        if not target_college_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="college_id is required for super admin provisioning.",
            )
    else:
        target_college_id = current_user.college_id
        if not target_college_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin is not affiliated with any college.",
            )

    institution = db.execute(
        select(Institution).where(Institution.id == target_college_id)
    ).scalar_one_or_none()
    if not institution or not institution.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or inactive college/institution.",
        )

    clean_email = payload.email.lower().strip()
    existing = db.execute(
        select(User).where(User.email == clean_email)
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered.",
        )

    clean_usn = payload.usn.strip().upper()
    existing_usn = db.execute(
        select(StudentProfile).where(
            StudentProfile.college_id == target_college_id,
            func.upper(StudentProfile.usn) == clean_usn,
        )
    ).scalar_one_or_none()
    if existing_usn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="USN is already registered in this college.",
        )

    temp_pwd = secrets.token_urlsafe(16)
    user = User(
        id=uuid.uuid4(),
        full_name=payload.full_name,
        email=clean_email,
        phone_number=payload.phone_number,
        hashed_password=hash_password(temp_pwd),
        role=UserRole.STUDENT,
        status=AccountStatus.INVITED,
        is_active=True,
        is_verified=False,
        college_id=target_college_id,
    )
    db.add(user)
    db.flush()

    sp = StudentProfile(
        id=uuid.uuid4(),
        user_id=user.id,
        college_id=target_college_id,
        usn=clean_usn,
        branch=payload.branch,
        semester=payload.semester,
        section=payload.section,
    )
    db.add(sp)
    db.commit()
    db.refresh(user)

    generate_and_store_otp(db=db, user=user)
    return user


def provision_teacher_user(
    db: Session,
    current_user: User,
    payload: TeacherProvisionRequest,
) -> User:
    """
    Provision a teacher account within the administrator's college.
    Sets status=INVITED and issues a verification OTP.
    """

    if current_user.role == UserRole.SUPER_ADMIN:
        target_college_id = payload.college_id or current_user.college_id
        if not target_college_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="college_id is required for super admin provisioning.",
            )
    else:
        target_college_id = current_user.college_id
        if not target_college_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin is not affiliated with any college.",
            )

    institution = db.execute(
        select(Institution).where(Institution.id == target_college_id)
    ).scalar_one_or_none()
    if not institution or not institution.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or inactive college/institution.",
        )

    clean_email = payload.email.lower().strip()
    existing = db.execute(
        select(User).where(User.email == clean_email)
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered.",
        )

    clean_teacher_id = payload.teacher_id.strip()
    existing_teacher = db.execute(
        select(TeacherProfile).where(
            TeacherProfile.college_id == target_college_id,
            TeacherProfile.teacher_id == clean_teacher_id,
        )
    ).scalar_one_or_none()
    if existing_teacher:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Teacher ID is already registered in this college.",
        )

    temp_pwd = secrets.token_urlsafe(16)
    user = User(
        id=uuid.uuid4(),
        full_name=payload.full_name,
        email=clean_email,
        phone_number=payload.phone_number,
        hashed_password=hash_password(temp_pwd),
        role=UserRole.TEACHER,
        status=AccountStatus.INVITED,
        is_active=True,
        is_verified=False,
        college_id=target_college_id,
    )
    db.add(user)
    db.flush()

    tp = TeacherProfile(
        id=uuid.uuid4(),
        user_id=user.id,
        college_id=target_college_id,
        teacher_id=clean_teacher_id,
        department=payload.department or "General",
        institution=institution.name,
        approval_status=ApprovalStatus.APPROVED,
    )
    db.add(tp)
    db.commit()
    db.refresh(user)

    generate_and_store_otp(db=db, user=user)
    return user


def provision_admin_user(
    db: Session,
    current_user: User,
    payload: AdminProvisionRequest,
) -> User:
    """
    Provision an administrator for a college. Restricted to SUPER_ADMIN.
    """

    if current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only super administrators can provision institution admins.",
        )

    institution = db.execute(
        select(Institution).where(Institution.id == payload.college_id)
    ).scalar_one_or_none()
    if not institution or not institution.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or inactive college/institution.",
        )

    clean_email = payload.email.lower().strip()
    existing = db.execute(
        select(User).where(User.email == clean_email)
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered.",
        )

    temp_pwd = secrets.token_urlsafe(16)
    user = User(
        id=uuid.uuid4(),
        full_name=payload.full_name,
        email=clean_email,
        phone_number=payload.phone_number,
        hashed_password=hash_password(temp_pwd),
        role=UserRole.ADMIN,
        status=AccountStatus.ACTIVE,
        is_active=True,
        is_verified=True,
        college_id=payload.college_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    generate_and_store_otp(db=db, user=user)
    return user


def update_user_status(
    db: Session,
    current_user: User,
    user_id: uuid.UUID,
    payload: UpdateUserStatusRequest,
) -> User:
    """
    Update a user's account lifecycle status.
    Enforces college boundary and prevents college admin from modifying super admin or peers.
    """

    target_user = db.execute(
        select(User).where(User.id == user_id)
    ).scalar_one_or_none()

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if current_user.role != UserRole.SUPER_ADMIN:
        if target_user.role == UserRole.SUPER_ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify status of a super administrator.",
            )
        if target_user.college_id != current_user.college_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: user belongs to another institution.",
            )
        if target_user.role == UserRole.ADMIN and target_user.id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="College admin cannot modify status of other administrators.",
            )

    target_user.status = payload.status
    if payload.status == AccountStatus.ACTIVE:
        target_user.is_active = True
        target_user.is_verified = True
    elif payload.status in (AccountStatus.DEACTIVATED, AccountStatus.SUSPENDED):
        target_user.is_active = False

    db.commit()
    db.refresh(target_user)
    return target_user