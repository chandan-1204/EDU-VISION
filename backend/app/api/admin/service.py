"""
app/api/admin/service.py
------------------------
Admin service layer.
"""

import logging
import uuid
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.database.models.user import User
from app.database.schemas.admin_management import (
    AcademicOverviewResponse,
    AdminAcademicProfileSummary,
    AdminInstitutionItem,
    AdminInstitutionSummary,
    AdminStudentItem,
    AdminTeacherItem,
    AdminUserDetailResponse,
    AdminUserItem,
    UpdateInstitutionRequest,
    UpdateLifecycleStatusRequest,
)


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
from app.api.auth.password_reset_service import issue_password_token
from app.core.email_service import send_account_approved_email
from app.core.roles import AccountStatus, UserRole
from app.core.security import hash_password, validate_password_strength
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

    if payload.password:
        validate_password_strength(payload.password)
        initial_pwd_hash = hash_password(payload.password)
    else:
        initial_pwd_hash = hash_password(secrets.token_urlsafe(32))

    user = User(
        id=uuid.uuid4(),
        full_name=payload.full_name,
        email=clean_email,
        phone_number=payload.phone_number,
        hashed_password=initial_pwd_hash,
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
        academic_year=payload.academic_year,
    )
    db.add(sp)
    db.commit()
    db.refresh(user)

    generate_and_store_otp(db=db, user=user)
    if not payload.password:
        try:
            issue_password_token(db=db, user=user, purpose="onboarding", send_email=True)
        except Exception as exc:
            logger.warning("Failed issuing onboarding token for student %s: %s", user.id, type(exc).__name__)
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

    if payload.password:
        validate_password_strength(payload.password)
        initial_pwd_hash = hash_password(payload.password)
    else:
        initial_pwd_hash = hash_password(secrets.token_urlsafe(32))

    user = User(
        id=uuid.uuid4(),
        full_name=payload.full_name,
        email=clean_email,
        phone_number=payload.phone_number,
        hashed_password=initial_pwd_hash,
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
        bio=payload.bio,
        approval_status=ApprovalStatus.APPROVED,
    )
    db.add(tp)
    db.commit()
    db.refresh(user)

    generate_and_store_otp(db=db, user=user)
    if not payload.password:
        try:
            issue_password_token(db=db, user=user, purpose="onboarding", send_email=True)
        except Exception as exc:
            logger.warning("Failed issuing onboarding token for teacher %s: %s", user.id, type(exc).__name__)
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

    if payload.password:
        validate_password_strength(payload.password)
        initial_pwd_hash = hash_password(payload.password)
    else:
        initial_pwd_hash = hash_password(secrets.token_urlsafe(32))

    user = User(
        id=uuid.uuid4(),
        full_name=payload.full_name,
        email=clean_email,
        phone_number=payload.phone_number,
        hashed_password=initial_pwd_hash,
        role=UserRole.ADMIN,
        status=AccountStatus.ACTIVE,
        is_active=True,
        is_verified=True,
        college_id=payload.college_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    if not payload.password:
        try:
            issue_password_token(db=db, user=user, purpose="onboarding", send_email=True)
        except Exception as exc:
            logger.warning("Failed issuing onboarding token for admin %s: %s", user.id, type(exc).__name__)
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
        if target_user.id == current_user.id and payload.status in (
            AccountStatus.DEACTIVATED,
            AccountStatus.SUSPENDED,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Administrators cannot suspend or deactivate their own account.",
            )

    prev_status = target_user.status.value if hasattr(target_user.status, "value") else str(target_user.status)
    target_user.status = payload.status
    if payload.status == AccountStatus.ACTIVE:
        target_user.is_active = True
        target_user.is_verified = True
        if target_user.role == UserRole.TEACHER and getattr(target_user, "teacher_profile", None):
            target_user.teacher_profile.approval_status = ApprovalStatus.APPROVED
    elif payload.status in (AccountStatus.DEACTIVATED, AccountStatus.SUSPENDED):
        target_user.is_active = False

    db.commit()
    db.refresh(target_user)

    # Only dispatch approval email on actual transition into ACTIVE
    if payload.status == AccountStatus.ACTIVE and prev_status != AccountStatus.ACTIVE.value:
        try:
            inst_name = target_user.institution.name if target_user.institution else None
            role_title = target_user.role.value if hasattr(target_user.role, "value") else str(target_user.role)
            send_account_approved_email(
                to_email=target_user.email,
                recipient_name=target_user.full_name,
                role=role_title,
                institution_name=inst_name,
            )
        except Exception as ex:
            logger.warning("Failed to dispatch account approved email for user_id=%s: %s", target_user.id, ex)

    return target_user


# ---------------------------------------------------------------------------
# Phase 41: Institution & Academic Administration Functions
# ---------------------------------------------------------------------------

def _institution_counts(db: Session, institution_id: uuid.UUID) -> tuple[int, int]:
    """Return (student_count, teacher_count) for an institution."""
    student_count = db.execute(
        select(func.count(User.id)).where(
            User.college_id == institution_id,
            User.role == UserRole.STUDENT,
        )
    ).scalar() or 0

    teacher_count = db.execute(
        select(func.count(User.id)).where(
            User.college_id == institution_id,
            User.role == UserRole.TEACHER,
        )
    ).scalar() or 0

    return student_count, teacher_count


def get_admin_institutions(
    db: Session,
    current_user: User,
) -> list[AdminInstitutionItem]:
    """
    List institutions.
    SUPER_ADMIN: all institutions.
    COLLEGE_ADMIN: only their affiliated institution.
    """
    if current_user.role == UserRole.SUPER_ADMIN:
        stmt = select(Institution).order_by(Institution.name.asc())
        institutions = list(db.execute(stmt).scalars().all())
    else:
        if current_user.college_id is None:
            return []
        inst = db.get(Institution, current_user.college_id)
        institutions = [inst] if inst else []

    inst_ids = [inst.id for inst in institutions]
    counts_map: dict[uuid.UUID, dict[str, int]] = {iid: {"student": 0, "teacher": 0} for iid in inst_ids}
    if inst_ids:
        rows = db.execute(
            select(User.college_id, User.role, func.count(User.id))
            .where(
                User.college_id.in_(inst_ids),
                User.role.in_([UserRole.STUDENT, UserRole.TEACHER]),
            )
            .group_by(User.college_id, User.role)
        ).all()
        for c_id, role_val, cnt in rows:
            if c_id in counts_map:
                key = "student" if role_val == UserRole.STUDENT else "teacher"
                counts_map[c_id][key] = int(cnt or 0)

    items: list[AdminInstitutionItem] = []
    for inst in institutions:
        s_count = counts_map.get(inst.id, {}).get("student", 0)
        t_count = counts_map.get(inst.id, {}).get("teacher", 0)
        created_str = inst.created_at.isoformat() if hasattr(inst.created_at, "isoformat") else str(inst.created_at)
        items.append(
            AdminInstitutionItem(
                id=inst.id,
                code=inst.code,
                name=inst.name,
                active=inst.is_active,
                created_at=created_str,
                student_count=s_count,
                teacher_count=t_count,
            )
        )
    return items


def get_admin_institution_by_id(
    db: Session,
    current_user: User,
    institution_id: uuid.UUID,
) -> AdminInstitutionItem:
    """
    Get a single institution by ID.
    Enforces that college admins can only view their own institution.
    """
    if current_user.role != UserRole.SUPER_ADMIN:
        if current_user.college_id is None or current_user.college_id != institution_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: institution belongs to another institution.",
            )

    inst = db.get(Institution, institution_id)
    if not inst:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Institution with ID '{institution_id}' not found.",
        )

    s_count, t_count = _institution_counts(db, inst.id)
    created_str = inst.created_at.isoformat() if hasattr(inst.created_at, "isoformat") else str(inst.created_at)
    return AdminInstitutionItem(
        id=inst.id,
        code=inst.code,
        name=inst.name,
        active=inst.is_active,
        created_at=created_str,
        student_count=s_count,
        teacher_count=t_count,
    )


def update_admin_institution(
    db: Session,
    current_user: User,
    institution_id: uuid.UUID,
    payload: UpdateInstitutionRequest,
) -> AdminInstitutionItem:
    """
    Update institution name or active state.
    Enforces that college admins can only modify their own institution.
    """
    if current_user.role != UserRole.SUPER_ADMIN:
        if current_user.college_id is None or current_user.college_id != institution_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: cannot modify another institution.",
            )

    inst = db.get(Institution, institution_id)
    if not inst:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Institution with ID '{institution_id}' not found.",
        )

    if payload.name is not None:
        inst.name = payload.name.strip()
    if payload.active is not None:
        inst.is_active = payload.active

    db.commit()
    db.refresh(inst)

    s_count, t_count = _institution_counts(db, inst.id)
    created_str = inst.created_at.isoformat() if hasattr(inst.created_at, "isoformat") else str(inst.created_at)
    return AdminInstitutionItem(
        id=inst.id,
        code=inst.code,
        name=inst.name,
        active=inst.is_active,
        created_at=created_str,
        student_count=s_count,
        teacher_count=t_count,
    )


def get_admin_users(
    db: Session,
    current_user: User,
    role: Optional[str] = None,
    status_filter: Optional[str] = None,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    section: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[AdminUserItem]:
    """
    Return administrative user listing with filters, strictly institution-scoped.
    """
    safe_limit = min(max(1, limit), 500)
    safe_offset = max(0, offset)

    stmt = (
        select(User)
        .options(
            joinedload(User.student_profile),
            joinedload(User.teacher_profile),
            joinedload(User.institution),
        )
    )

    if current_user.role != UserRole.SUPER_ADMIN:
        if current_user.college_id is None:
            return []
        stmt = stmt.where(User.college_id == current_user.college_id)

    if role:
        stmt = stmt.where(func.lower(User.role) == role.lower().strip())

    if status_filter:
        stmt = stmt.where(func.lower(User.status) == status_filter.lower().strip())

    # Joins for student / teacher profile filtering
    if branch or semester or section or search:
        stmt = stmt.outerjoin(StudentProfile, StudentProfile.user_id == User.id)
        stmt = stmt.outerjoin(TeacherProfile, TeacherProfile.user_id == User.id)

    if branch:
        clean_branch = branch.strip().lower()
        stmt = stmt.where(
            or_(
                func.lower(StudentProfile.branch) == clean_branch,
                func.lower(TeacherProfile.department) == clean_branch,
            )
        )

    if semester is not None:
        stmt = stmt.where(StudentProfile.semester == semester)

    if section:
        stmt = stmt.where(func.lower(StudentProfile.section) == section.strip().lower())

    if search:
        pattern = f"%{search.strip().lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(User.full_name).ilike(pattern),
                func.lower(User.email).ilike(pattern),
                func.lower(StudentProfile.usn).ilike(pattern),
                func.lower(TeacherProfile.teacher_id).ilike(pattern),
            )
        )

    stmt = stmt.order_by(User.created_at.desc()).offset(safe_offset).limit(safe_limit)
    users = list(db.execute(stmt).scalars().unique().all())

    items: list[AdminUserItem] = []
    for u in users:
        sp = getattr(u, "student_profile", None)
        tp = getattr(u, "teacher_profile", None)
        inst = getattr(u, "institution", None)

        user_status = getattr(u, "status", None)
        status_str = user_status.value if hasattr(user_status, "value") else str(user_status or "active")
        role_str = u.role.value if hasattr(u.role, "value") else str(u.role)
        created_str = u.created_at.isoformat() if hasattr(u.created_at, "isoformat") else str(u.created_at)

        items.append(
            AdminUserItem(
                id=u.id,
                name=u.full_name,
                email=u.email,
                phone_number=u.phone_number,
                role=role_str,
                account_status=status_str,
                is_active=u.is_active,
                is_verified=u.is_verified,
                college_id=u.college_id,
                college_name=inst.name if inst else None,
                usn=sp.usn if sp else None,
                branch=sp.branch if sp else None,
                semester=sp.semester if sp else None,
                section=sp.section if sp else None,
                teacher_id=tp.teacher_id if tp else None,
                department=tp.department if tp else None,
                created_at=created_str,
            )
        )
    return items


def get_admin_user_detail(
    db: Session,
    current_user: User,
    user_id: uuid.UUID,
) -> AdminUserDetailResponse:
    """
    Return comprehensive user details.
    Enforces college boundary and zero credential leakage.
    """
    stmt = (
        select(User)
        .options(
            joinedload(User.student_profile),
            joinedload(User.teacher_profile),
            joinedload(User.institution),
        )
        .where(User.id == user_id)
    )
    user = db.execute(stmt).scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID '{user_id}' not found.",
        )

    if current_user.role != UserRole.SUPER_ADMIN:
        if user.college_id != current_user.college_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: user belongs to another institution.",
            )

    inst = getattr(user, "institution", None)
    inst_summary = (
        AdminInstitutionSummary(id=inst.id, code=inst.code, name=inst.name)
        if inst
        else None
    )

    sp = getattr(user, "student_profile", None)
    tp = getattr(user, "teacher_profile", None)
    acad_profile = None
    if sp:
        acad_profile = AdminAcademicProfileSummary(
            usn=sp.usn,
            branch=sp.branch,
            semester=sp.semester,
            section=sp.section,
            academic_year=sp.academic_year,
        )
    elif tp:
        acad_profile = AdminAcademicProfileSummary(
            teacher_id=tp.teacher_id,
            department=tp.department,
            bio=tp.bio,
        )

    user_status = getattr(user, "status", None)
    status_str = user_status.value if hasattr(user_status, "value") else str(user_status or "active")
    role_str = user.role.value if hasattr(user.role, "value") else str(user.role)
    created_str = user.created_at.isoformat() if hasattr(user.created_at, "isoformat") else str(user.created_at)

    return AdminUserDetailResponse(
        id=user.id,
        name=user.full_name,
        email=user.email,
        phone_number=user.phone_number,
        role=role_str,
        account_status=status_str,
        is_active=user.is_active,
        is_verified=user.is_verified,
        institution=inst_summary,
        academic_profile=acad_profile,
        created_at=created_str,
    )


def get_admin_students(
    db: Session,
    current_user: User,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    section: Optional[str] = None,
    academic_year: Optional[str] = None,
    status_filter: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[AdminStudentItem]:
    """
    Return student administrative listing, strictly institution scoped.
    """
    safe_limit = min(max(1, limit), 500)
    safe_offset = max(0, offset)

    stmt = (
        select(User)
        .options(joinedload(User.student_profile))
        .join(StudentProfile, StudentProfile.user_id == User.id)
        .where(User.role == UserRole.STUDENT)
    )

    if current_user.role != UserRole.SUPER_ADMIN:
        if current_user.college_id is None:
            return []
        stmt = stmt.where(User.college_id == current_user.college_id)

    if branch:
        stmt = stmt.where(func.lower(StudentProfile.branch) == branch.strip().lower())

    if semester is not None:
        stmt = stmt.where(StudentProfile.semester == semester)

    if section:
        stmt = stmt.where(func.lower(StudentProfile.section) == section.strip().lower())

    if academic_year:
        stmt = stmt.where(func.lower(StudentProfile.academic_year) == academic_year.strip().lower())

    if status_filter:
        stmt = stmt.where(func.lower(User.status) == status_filter.strip().lower())

    if search:
        pat = f"%{search.strip().lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(User.full_name).ilike(pat),
                func.lower(User.email).ilike(pat),
                func.lower(StudentProfile.usn).ilike(pat),
            )
        )

    stmt = stmt.order_by(StudentProfile.usn.asc()).offset(safe_offset).limit(safe_limit)
    users = list(db.execute(stmt).scalars().unique().all())

    items: list[AdminStudentItem] = []
    for u in users:
        sp = getattr(u, "student_profile", None)
        user_status = getattr(u, "status", None)
        status_str = user_status.value if hasattr(user_status, "value") else str(user_status or "active")
        created_str = u.created_at.isoformat() if hasattr(u.created_at, "isoformat") else str(u.created_at)

        items.append(
            AdminStudentItem(
                id=u.id,
                student_id=u.id,
                name=u.full_name,
                email=u.email,
                usn=sp.usn if sp else "N/A",
                branch=sp.branch if sp else None,
                semester=sp.semester if sp else None,
                section=sp.section if sp else None,
                academic_year=sp.academic_year if sp else None,
                status=status_str,
                is_active=u.is_active,
                created_at=created_str,
            )
        )
    return items


def update_student_status(
    db: Session,
    current_user: User,
    student_id: uuid.UUID,
    payload: UpdateLifecycleStatusRequest,
) -> AdminStudentItem:
    """
    Update student account lifecycle status.
    Enforces college boundary and prevents role alteration.
    """
    stmt = (
        select(User)
        .options(joinedload(User.student_profile))
        .where(User.id == student_id)
    )
    student = db.execute(stmt).scalar_one_or_none()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID '{student_id}' not found.",
        )

    if student.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target user is not a student.",
        )

    if current_user.role != UserRole.SUPER_ADMIN:
        if student.college_id != current_user.college_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: student belongs to another institution.",
            )

    # Validate target status is a valid AccountStatus
    target_status = payload.status
    student.status = target_status
    if target_status == AccountStatus.ACTIVE:
        student.is_active = True
        student.is_verified = True
    elif target_status in (AccountStatus.DEACTIVATED, AccountStatus.SUSPENDED):
        student.is_active = False

    db.commit()
    db.refresh(student)

    sp = getattr(student, "student_profile", None)
    user_status = getattr(student, "status", None)
    status_str = user_status.value if hasattr(user_status, "value") else str(user_status or "active")
    created_str = student.created_at.isoformat() if hasattr(student.created_at, "isoformat") else str(student.created_at)

    return AdminStudentItem(
        id=student.id,
        student_id=student.id,
        name=student.full_name,
        email=student.email,
        usn=sp.usn if sp else "N/A",
        branch=sp.branch if sp else None,
        semester=sp.semester if sp else None,
        section=sp.section if sp else None,
        academic_year=sp.academic_year if sp else None,
        status=status_str,
        is_active=student.is_active,
        created_at=created_str,
    )


def get_admin_teachers(
    db: Session,
    current_user: User,
    status_filter: Optional[str] = None,
    search: Optional[str] = None,
    branch: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[AdminTeacherItem]:
    """
    Return teacher administrative listing, strictly institution scoped.
    """
    safe_limit = min(max(1, limit), 500)
    safe_offset = max(0, offset)

    stmt = (
        select(User)
        .options(joinedload(User.teacher_profile))
        .join(TeacherProfile, TeacherProfile.user_id == User.id)
        .where(User.role == UserRole.TEACHER)
    )

    if current_user.role != UserRole.SUPER_ADMIN:
        if current_user.college_id is None:
            return []
        stmt = stmt.where(User.college_id == current_user.college_id)

    if status_filter:
        stmt = stmt.where(func.lower(User.status) == status_filter.strip().lower())

    if branch:
        stmt = stmt.where(func.lower(TeacherProfile.department) == branch.strip().lower())

    if search:
        pat = f"%{search.strip().lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(User.full_name).ilike(pat),
                func.lower(User.email).ilike(pat),
                func.lower(TeacherProfile.teacher_id).ilike(pat),
            )
        )

    stmt = stmt.order_by(User.full_name.asc()).offset(safe_offset).limit(safe_limit)
    users = list(db.execute(stmt).scalars().unique().all())

    items: list[AdminTeacherItem] = []
    for u in users:
        tp = getattr(u, "teacher_profile", None)
        user_status = getattr(u, "status", None)
        status_str = user_status.value if hasattr(user_status, "value") else str(user_status or "active")
        created_str = u.created_at.isoformat() if hasattr(u.created_at, "isoformat") else str(u.created_at)

        items.append(
            AdminTeacherItem(
                id=u.id,
                teacher_id_str=tp.teacher_id if tp else None,
                name=u.full_name,
                email=u.email,
                department=tp.department if tp else "General",
                status=status_str,
                is_active=u.is_active,
                created_at=created_str,
            )
        )
    return items


def update_teacher_status(
    db: Session,
    current_user: User,
    teacher_id: uuid.UUID,
    payload: UpdateLifecycleStatusRequest,
) -> AdminTeacherItem:
    """
    Update teacher account lifecycle status.
    Prevents college admin from modifying super admin, peer college admins, or cross-institution teachers.
    """
    stmt = (
        select(User)
        .options(joinedload(User.teacher_profile))
        .where(User.id == teacher_id)
    )
    target_user = db.execute(stmt).scalar_one_or_none()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Teacher with ID '{teacher_id}' not found.",
        )

    if current_user.role != UserRole.SUPER_ADMIN:
        if target_user.role == UserRole.SUPER_ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify status of a super administrator.",
            )
        if target_user.role == UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="College admin cannot modify status of other administrators.",
            )
        if target_user.college_id != current_user.college_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: teacher belongs to another institution.",
            )

    if target_user.role != UserRole.TEACHER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target user is not a teacher.",
        )

    target_status = payload.status
    target_user.status = target_status
    if target_status == AccountStatus.ACTIVE:
        target_user.is_active = True
        target_user.is_verified = True
    elif target_status in (AccountStatus.DEACTIVATED, AccountStatus.SUSPENDED):
        target_user.is_active = False

    db.commit()
    db.refresh(target_user)

    tp = getattr(target_user, "teacher_profile", None)
    user_status = getattr(target_user, "status", None)
    status_str = user_status.value if hasattr(user_status, "value") else str(user_status or "active")
    created_str = target_user.created_at.isoformat() if hasattr(target_user.created_at, "isoformat") else str(target_user.created_at)

    return AdminTeacherItem(
        id=target_user.id,
        teacher_id_str=tp.teacher_id if tp else None,
        name=target_user.full_name,
        email=target_user.email,
        department=tp.department if tp else "General",
        status=status_str,
        is_active=target_user.is_active,
        created_at=created_str,
    )


def get_academic_overview(
    db: Session,
    current_user: User,
) -> AcademicOverviewResponse:
    """
    Dynamically derive institution academic structure, counts, and active accounts.
    Strictly institution scoped.
    """
    target_college_id = current_user.college_id
    if current_user.role == UserRole.SUPER_ADMIN and target_college_id is None:
        first_inst = db.execute(select(Institution).order_by(Institution.created_at.asc())).scalars().first()
        target_college_id = first_inst.id if first_inst else None

    if target_college_id is None:
        return AcademicOverviewResponse()

    inst = db.get(Institution, target_college_id)
    inst_name = inst.name if inst else "Institution"

    # Distinct branches from students and teachers
    student_branches = db.execute(
        select(StudentProfile.branch)
        .where(
            StudentProfile.college_id == target_college_id,
            StudentProfile.branch.isnot(None),
        )
        .distinct()
    ).scalars().all()

    teacher_depts = db.execute(
        select(TeacherProfile.department)
        .where(
            TeacherProfile.college_id == target_college_id,
            TeacherProfile.department.isnot(None),
        )
        .distinct()
    ).scalars().all()

    branches = sorted(list(set(b.strip() for b in list(student_branches) + list(teacher_depts) if b and b.strip())))

    # Distinct semesters
    semesters_raw = db.execute(
        select(StudentProfile.semester)
        .where(
            StudentProfile.college_id == target_college_id,
            StudentProfile.semester.isnot(None),
        )
        .distinct()
    ).scalars().all()
    semesters = sorted([int(s) for s in semesters_raw if s is not None])

    # Distinct sections
    sections_raw = db.execute(
        select(StudentProfile.section)
        .where(
            StudentProfile.college_id == target_college_id,
            StudentProfile.section.isnot(None),
        )
        .distinct()
    ).scalars().all()
    sections = sorted(list(set(sec.strip().upper() for sec in sections_raw if sec and sec.strip())))

    # Distinct academic years
    years_raw = db.execute(
        select(StudentProfile.academic_year)
        .where(
            StudentProfile.college_id == target_college_id,
            StudentProfile.academic_year.isnot(None),
        )
        .distinct()
    ).scalars().all()
    academic_years = sorted(list(set(y.strip() for y in years_raw if y and y.strip())))

    # User counts
    total_students = db.execute(
        select(func.count(User.id)).where(
            User.college_id == target_college_id,
            User.role == UserRole.STUDENT,
        )
    ).scalar() or 0

    total_teachers = db.execute(
        select(func.count(User.id)).where(
            User.college_id == target_college_id,
            User.role == UserRole.TEACHER,
        )
    ).scalar() or 0

    total_active_users = db.execute(
        select(func.count(User.id)).where(
            User.college_id == target_college_id,
            User.is_active == True,
            User.status == AccountStatus.ACTIVE,
        )
    ).scalar() or 0

    pending_accounts = db.execute(
        select(func.count(User.id)).where(
            User.college_id == target_college_id,
            or_(
                User.status.in_([AccountStatus.PENDING, AccountStatus.INVITED]),
                User.is_verified == False,
            ),
        )
    ).scalar() or 0

    # Breakdowns
    student_branch_counts: dict[str, int] = {}
    for b in branches:
        cnt = db.execute(
            select(func.count(StudentProfile.id)).where(
                StudentProfile.college_id == target_college_id,
                func.lower(StudentProfile.branch) == b.lower(),
            )
        ).scalar() or 0
        student_branch_counts[b] = cnt

    student_sem_counts: dict[str, int] = {}
    for sm in semesters:
        cnt = db.execute(
            select(func.count(StudentProfile.id)).where(
                StudentProfile.college_id == target_college_id,
                StudentProfile.semester == sm,
            )
        ).scalar() or 0
        student_sem_counts[f"Semester {sm}"] = cnt

    teacher_dept_counts: dict[str, int] = {}
    for d in teacher_depts:
        if not d:
            continue
        cnt = db.execute(
            select(func.count(TeacherProfile.id)).where(
                TeacherProfile.college_id == target_college_id,
                func.lower(TeacherProfile.department) == d.lower(),
            )
        ).scalar() or 0
        teacher_dept_counts[d] = cnt

    return AcademicOverviewResponse(
        institution_id=str(target_college_id),
        institution_name=inst_name,
        branches=branches,
        semesters=semesters,
        sections=sections,
        academic_years=academic_years,
        total_students=total_students,
        total_teachers=total_teachers,
        total_active_users=total_active_users,
        pending_verification_accounts=pending_accounts,
        student_counts={
            "total": total_students,
            "by_branch": student_branch_counts,
            "by_semester": student_sem_counts,
        },
        teacher_counts={
            "total": total_teachers,
            "by_department": teacher_dept_counts,
        },
    )