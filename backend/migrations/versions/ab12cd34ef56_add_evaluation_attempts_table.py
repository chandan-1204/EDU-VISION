"""
migrations/versions/ab12cd34ef56_add_evaluation_attempts_table.py
-------------------------------------------------------------------

Phase 33 — Student Performance Intelligence Profile.

Adds the `evaluation_attempts` table, which stores individual evaluated
answers for each student. This is the persistent foundation for the
StudentPerformanceProfile aggregation service.

Migration:
  - Additive only (no existing tables modified)
  - Reversible (full downgrade removes the table)
  - PostgreSQL compatible (uses JSONB, UUID, TIMESTAMPTZ)
  - Safe for all existing 9 users and records

Revision:  ab12cd34ef56
Down revision: 9a1b2c3d4e5f
"""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# ------------------------------------------------------------------
# Revision identifiers
# ------------------------------------------------------------------

revision = "ab12cd34ef56"
down_revision = "9a1b2c3d4e5f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the evaluation_attempts table."""

    op.create_table(
        "evaluation_attempts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for this evaluation attempt.",
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            comment="Student who submitted this answer.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="SET NULL"),
            nullable=True,
            comment="Institution the student belongs to at time of attempt.",
        ),
        sa.Column(
            "question",
            sa.Text(),
            nullable=False,
            comment="The VTU question text that was answered.",
        ),
        sa.Column(
            "maximum_marks",
            sa.Integer(),
            nullable=False,
            server_default="10",
            comment="Maximum marks for this question.",
        ),
        sa.Column(
            "estimated_marks",
            sa.Integer(),
            nullable=False,
            server_default="0",
            comment="Marks awarded by the evaluation engine.",
        ),
        sa.Column(
            "score_percentage",
            sa.Float(),
            nullable=False,
            server_default="0.0",
            comment="Score as a percentage (0–100).",
        ),
        sa.Column(
            "subject",
            sa.String(255),
            nullable=True,
            comment="Identified academic subject.",
        ),
        sa.Column(
            "module",
            sa.String(50),
            nullable=True,
            comment="Identified module (e.g. 'Module 5').",
        ),
        sa.Column(
            "topic",
            sa.String(255),
            nullable=True,
            comment="Identified topic extracted from the question.",
        ),
        sa.Column(
            "question_type",
            sa.String(50),
            nullable=True,
            comment="Classified question type (e.g. 'explanation', 'architecture').",
        ),
        sa.Column(
            "evaluation",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            comment="Full evaluation dict from MockAnswerEvaluator (Phase 24).",
        ),
        sa.Column(
            "feedback",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            comment="Full feedback dict from MockAnswerEvaluator (Phase 24).",
        ),
        sa.Column(
            "attempt_source",
            sa.String(30),
            nullable=False,
            server_default="mock_single",
            comment="Origin of this attempt: mock_single or mock_full.",
        ),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
            comment="When the student submitted this answer.",
        ),
    )

    # Indexes for common query patterns
    op.create_index(
        "ix_evaluation_attempts_student_id",
        "evaluation_attempts",
        ["student_id"],
    )
    op.create_index(
        "ix_evaluation_attempts_college_id",
        "evaluation_attempts",
        ["college_id"],
    )
    op.create_index(
        "ix_evaluation_attempts_submitted_at",
        "evaluation_attempts",
        ["submitted_at"],
    )
    op.create_index(
        "ix_evaluation_attempts_subject",
        "evaluation_attempts",
        ["subject"],
    )
    op.create_index(
        "ix_evaluation_attempts_module",
        "evaluation_attempts",
        ["module"],
    )


def downgrade() -> None:
    """Remove the evaluation_attempts table and all its indexes."""

    op.drop_index("ix_evaluation_attempts_module", table_name="evaluation_attempts")
    op.drop_index("ix_evaluation_attempts_subject", table_name="evaluation_attempts")
    op.drop_index("ix_evaluation_attempts_submitted_at", table_name="evaluation_attempts")
    op.drop_index("ix_evaluation_attempts_college_id", table_name="evaluation_attempts")
    op.drop_index("ix_evaluation_attempts_student_id", table_name="evaluation_attempts")
    op.drop_table("evaluation_attempts")
