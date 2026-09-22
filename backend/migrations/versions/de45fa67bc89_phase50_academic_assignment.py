"""
migrations/versions/de45fa67bc89_phase50_academic_assignment.py
------------------------------------------------------------
Phase 50 — Normalized Academic Domain & Teacher-Class-Subject Assignment.

Adds normalized academic structure tables:
  - departments
  - academic_years
  - academic_semesters
  - academic_sections
  - academic_subjects
  - class_offerings
  - student_enrollments
  - teacher_assignments

Migration:
  - Additive only (no existing tables or columns dropped)
  - Reversible (full downgrade cleanly drops tables in reverse order)
  - PostgreSQL compatible (uses UUID, TIMESTAMPTZ, Boolean)
  - Preserves all existing records and maintains clean single migration chain

Revision: de45fa67bc89
Down revision: cd34ef56ab78
"""

from __future__ import annotations

import uuid
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# ------------------------------------------------------------------
# Revision identifiers
# ------------------------------------------------------------------

revision = "de45fa67bc89"
down_revision = "cd34ef56ab78"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create normalized academic structure and assignment tables."""

    # 1. departments
    op.create_table(
        "departments",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for department.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="CASCADE"),
            nullable=False,
            comment="Institution to which this department belongs.",
        ),
        sa.Column(
            "code",
            sa.String(50),
            nullable=False,
            comment="Department code (e.g. CSE).",
        ),
        sa.Column(
            "name",
            sa.String(255),
            nullable=False,
            comment="Department name.",
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
            comment="Lifecycle status flag.",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("college_id", "code", name="uq_departments_college_code"),
    )
    op.create_index("ix_departments_college_id", "departments", ["college_id"])
    op.create_index("ix_departments_code", "departments", ["code"])

    # 2. academic_years
    op.create_table(
        "academic_years",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for academic year.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="CASCADE"),
            nullable=False,
            comment="Institution to which this academic year belongs.",
        ),
        sa.Column(
            "name",
            sa.String(50),
            nullable=False,
            comment="Academic year name (e.g. 2025-2026).",
        ),
        sa.Column(
            "start_date",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "end_date",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("college_id", "name", name="uq_academic_years_college_name"),
    )
    op.create_index("ix_academic_years_college_id", "academic_years", ["college_id"])
    op.create_index("ix_academic_years_name", "academic_years", ["name"])

    # 3. academic_semesters
    op.create_table(
        "academic_semesters",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for semester.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="CASCADE"),
            nullable=False,
            comment="Institution to which this semester belongs.",
        ),
        sa.Column(
            "semester_number",
            sa.Integer(),
            nullable=False,
            comment="Semester number (1-8).",
        ),
        sa.Column(
            "name",
            sa.String(50),
            nullable=False,
            comment="Semester display name (e.g. Semester 5).",
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("college_id", "semester_number", name="uq_academic_semesters_college_num"),
    )
    op.create_index("ix_academic_semesters_college_id", "academic_semesters", ["college_id"])

    # 4. academic_sections
    op.create_table(
        "academic_sections",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for section.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="CASCADE"),
            nullable=False,
            comment="Institution to which this section belongs.",
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="CASCADE"),
            nullable=False,
            comment="Department offering this section.",
        ),
        sa.Column(
            "name",
            sa.String(50),
            nullable=False,
            comment="Section designation (e.g. A, B).",
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("college_id", "department_id", "name", name="uq_academic_sections_college_dept_name"),
    )
    op.create_index("ix_academic_sections_college_id", "academic_sections", ["college_id"])
    op.create_index("ix_academic_sections_department_id", "academic_sections", ["department_id"])

    # 5. academic_subjects
    op.create_table(
        "academic_subjects",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for subject.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="CASCADE"),
            nullable=False,
            comment="Institution offering this subject.",
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="SET NULL"),
            nullable=True,
            comment="Department to which subject belongs.",
        ),
        sa.Column(
            "code",
            sa.String(50),
            nullable=False,
            comment="Subject course code (e.g. 21CS51).",
        ),
        sa.Column(
            "name",
            sa.String(255),
            nullable=False,
            comment="Subject title.",
        ),
        sa.Column(
            "semester_number",
            sa.Integer(),
            nullable=True,
            comment="Standard semester (1-8).",
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("college_id", "code", name="uq_academic_subjects_college_code"),
    )
    op.create_index("ix_academic_subjects_college_id", "academic_subjects", ["college_id"])
    op.create_index("ix_academic_subjects_department_id", "academic_subjects", ["department_id"])
    op.create_index("ix_academic_subjects_code", "academic_subjects", ["code"])

    # 6. class_offerings
    op.create_table(
        "class_offerings",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for class offering.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="CASCADE"),
            nullable=False,
            comment="Institution to which this class offering belongs.",
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="CASCADE"),
            nullable=False,
            comment="Department offering this class.",
        ),
        sa.Column(
            "academic_year_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("academic_years.id", ondelete="CASCADE"),
            nullable=False,
            comment="Academic year.",
        ),
        sa.Column(
            "semester_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("academic_semesters.id", ondelete="CASCADE"),
            nullable=False,
            comment="Academic semester.",
        ),
        sa.Column(
            "section_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("academic_sections.id", ondelete="CASCADE"),
            nullable=False,
            comment="Academic section.",
        ),
        sa.Column(
            "subject_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("academic_subjects.id", ondelete="CASCADE"),
            nullable=False,
            comment="Subject taught.",
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "college_id",
            "department_id",
            "academic_year_id",
            "semester_id",
            "section_id",
            "subject_id",
            name="uq_class_offerings_combo",
        ),
    )
    op.create_index("ix_class_offerings_college_id", "class_offerings", ["college_id"])
    op.create_index("ix_class_offerings_department_id", "class_offerings", ["department_id"])
    op.create_index("ix_class_offerings_academic_year_id", "class_offerings", ["academic_year_id"])
    op.create_index("ix_class_offerings_semester_id", "class_offerings", ["semester_id"])
    op.create_index("ix_class_offerings_section_id", "class_offerings", ["section_id"])
    op.create_index("ix_class_offerings_subject_id", "class_offerings", ["subject_id"])
    op.create_index("idx_class_offerings_college_active", "class_offerings", ["college_id", "is_active"])
    op.create_index("idx_class_offerings_dept_subject", "class_offerings", ["department_id", "subject_id"])

    # 7. student_enrollments
    op.create_table(
        "student_enrollments",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for enrollment.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="CASCADE"),
            nullable=False,
            comment="Institution affiliation.",
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            comment="Student user ID.",
        ),
        sa.Column(
            "offering_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("class_offerings.id", ondelete="CASCADE"),
            nullable=False,
            comment="Class offering ID.",
        ),
        sa.Column(
            "enrollment_status",
            sa.String(20),
            server_default="ACTIVE",
            nullable=False,
            comment="Enrollment state: ACTIVE, DROPPED, COMPLETED.",
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "enrolled_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("student_id", "offering_id", name="uq_student_enrollments_student_offering"),
    )
    op.create_index("ix_student_enrollments_college_id", "student_enrollments", ["college_id"])
    op.create_index("ix_student_enrollments_student_id", "student_enrollments", ["student_id"])
    op.create_index("ix_student_enrollments_offering_id", "student_enrollments", ["offering_id"])
    op.create_index("idx_student_enrollments_lookup", "student_enrollments", ["student_id", "is_active"])
    op.create_index("idx_student_enrollments_offering_active", "student_enrollments", ["offering_id", "is_active"])

    # 8. teacher_assignments
    op.create_table(
        "teacher_assignments",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for teacher assignment.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="CASCADE"),
            nullable=False,
            comment="Institution affiliation.",
        ),
        sa.Column(
            "teacher_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            comment="Teacher user ID.",
        ),
        sa.Column(
            "offering_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("class_offerings.id", ondelete="CASCADE"),
            nullable=False,
            comment="Class offering ID.",
        ),
        sa.Column(
            "role_description",
            sa.String(100),
            server_default="Primary Faculty",
            nullable=True,
            comment="Teaching role designation.",
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("teacher_id", "offering_id", name="uq_teacher_assignments_teacher_offering"),
    )
    op.create_index("ix_teacher_assignments_college_id", "teacher_assignments", ["college_id"])
    op.create_index("ix_teacher_assignments_teacher_id", "teacher_assignments", ["teacher_id"])
    op.create_index("ix_teacher_assignments_offering_id", "teacher_assignments", ["offering_id"])
    op.create_index("idx_teacher_assignments_lookup", "teacher_assignments", ["teacher_id", "is_active"])
    op.create_index("idx_teacher_assignments_offering_active", "teacher_assignments", ["offering_id", "is_active"])


def downgrade() -> None:
    """Drop academic structure and assignment tables in reverse order."""
    op.drop_table("teacher_assignments")
    op.drop_table("student_enrollments")
    op.drop_table("class_offerings")
    op.drop_table("academic_subjects")
    op.drop_table("academic_sections")
    op.drop_table("academic_semesters")
    op.drop_table("academic_years")
    op.drop_table("departments")
