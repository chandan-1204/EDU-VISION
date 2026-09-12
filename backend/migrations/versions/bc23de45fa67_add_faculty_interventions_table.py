"""
migrations/versions/bc23de45fa67_add_faculty_interventions_table.py
-------------------------------------------------------------------

Phase 39 — Faculty Intervention Tracking & Student Progress Loop.

Adds the `faculty_interventions` table to persist academic interventions,
lifecycle states (RECOMMENDED, ACKNOWLEDGED, IN_PROGRESS, COMPLETED, DISMISSED),
faculty academic notes, and enable outcome evaluation.

Migration:
  - Additive only (no existing tables or data modified)
  - Reversible (full downgrade cleanly drops table and indexes)
  - PostgreSQL compatible (uses JSONB, UUID, TIMESTAMPTZ)
  - Preserves all existing records and clean migration chain

Revision: bc23de45fa67
Down revision: ab12cd34ef56
"""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# ------------------------------------------------------------------
# Revision identifiers
# ------------------------------------------------------------------

revision = "bc23de45fa67"
down_revision = "ab12cd34ef56"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the faculty_interventions table."""

    op.create_table(
        "faculty_interventions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for this faculty intervention.",
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            comment="Target student for this intervention.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="SET NULL"),
            nullable=True,
            comment="Institution affiliation of the student/intervention.",
        ),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
            comment="Teacher or admin who recorded this intervention.",
        ),
        sa.Column(
            "intervention_type",
            sa.String(50),
            nullable=False,
            comment="Intervention directive type (e.g. CONCEPT_SUPPORT).",
        ),
        sa.Column(
            "severity",
            sa.String(20),
            nullable=False,
            comment="Urgency severity (CRITICAL, HIGH, MODERATE, LOW).",
        ),
        sa.Column(
            "priority",
            sa.Integer(),
            nullable=False,
            server_default="1",
            comment="Priority rank (1 is highest).",
        ),
        sa.Column(
            "topic",
            sa.String(255),
            nullable=True,
            comment="Syllabus topic targeted by this intervention.",
        ),
        sa.Column(
            "reason",
            sa.Text(),
            nullable=False,
            comment="Constructive evidence-based reason for intervention.",
        ),
        sa.Column(
            "evidence",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            comment="Supporting performance and learning gap evidence strings.",
        ),
        sa.Column(
            "recommended_action",
            sa.Text(),
            nullable=False,
            comment="Actionable faculty pedagogical directive.",
        ),
        sa.Column(
            "expected_outcome",
            sa.Text(),
            nullable=False,
            comment="Target measurable academic improvement outcome.",
        ),
        sa.Column(
            "status",
            sa.String(30),
            nullable=False,
            server_default="RECOMMENDED",
            comment="Lifecycle status: RECOMMENDED, ACKNOWLEDGED, IN_PROGRESS, COMPLETED, DISMISSED.",
        ),
        sa.Column(
            "faculty_note",
            sa.Text(),
            nullable=True,
            comment="Concise faculty notes, observations, or check-in logs.",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
            comment="Timestamp when intervention was created/recommended.",
        ),
        sa.Column(
            "acknowledged_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Timestamp when faculty acknowledged the intervention.",
        ),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Timestamp when intervention was marked COMPLETED.",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Timestamp when record was last updated.",
        ),
    )

    # Indexes for fast querying and institution isolation
    op.create_index(
        "ix_faculty_interventions_student_id",
        "faculty_interventions",
        ["student_id"],
    )
    op.create_index(
        "ix_faculty_interventions_college_id",
        "faculty_interventions",
        ["college_id"],
    )
    op.create_index(
        "ix_faculty_interventions_created_by",
        "faculty_interventions",
        ["created_by"],
    )
    op.create_index(
        "ix_faculty_interventions_status",
        "faculty_interventions",
        ["status"],
    )
    op.create_index(
        "ix_faculty_interventions_created_at",
        "faculty_interventions",
        ["created_at"],
    )
    op.create_index(
        "ix_faculty_interventions_intervention_type",
        "faculty_interventions",
        ["intervention_type"],
    )
    op.create_index(
        "ix_faculty_interventions_topic",
        "faculty_interventions",
        ["topic"],
    )


def downgrade() -> None:
    """Remove the faculty_interventions table and all its indexes."""

    op.drop_index("ix_faculty_interventions_topic", table_name="faculty_interventions")
    op.drop_index("ix_faculty_interventions_intervention_type", table_name="faculty_interventions")
    op.drop_index("ix_faculty_interventions_created_at", table_name="faculty_interventions")
    op.drop_index("ix_faculty_interventions_status", table_name="faculty_interventions")
    op.drop_index("ix_faculty_interventions_created_by", table_name="faculty_interventions")
    op.drop_index("ix_faculty_interventions_college_id", table_name="faculty_interventions")
    op.drop_index("ix_faculty_interventions_student_id", table_name="faculty_interventions")
    op.drop_table("faculty_interventions")
