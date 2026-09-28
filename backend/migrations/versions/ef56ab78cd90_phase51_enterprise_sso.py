"""
migrations/versions/ef56ab78cd90_phase51_enterprise_sso.py
-----------------------------------------------------------
Phase 51 — Enterprise Authentication & SSO: External Identity Mapping.

Adds the normalised `external_identities` table to support OpenID Connect (OIDC)
and OAuth 2.0 enterprise identity provider linkages (Google Workspace, Microsoft Entra ID, etc.).

Migration:
  - Additive only (no existing tables or columns dropped)
  - Reversible (full downgrade cleanly drops indexes, constraints, and table)
  - PostgreSQL compatible (uses UUID, TIMESTAMPTZ)
  - Preserves all existing users, roles, credentials, and institutional scoping
  - Maintains clean single migration chain

Revision: ef56ab78cd90
Down revision: de45fa67bc89
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision = "ef56ab78cd90"
down_revision = "de45fa67bc89"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # -------------------------------------------------------------------------
    # 1. Create external_identities table
    # -------------------------------------------------------------------------
    op.create_table(
        "external_identities",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
            comment="Unique identifier for the external identity record.",
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            comment="Foreign key referencing local EDU-VISION user.",
        ),
        sa.Column(
            "provider",
            sa.String(50),
            nullable=False,
            comment="Provider identifier (e.g., google, microsoft, oidc, mock).",
        ),
        sa.Column(
            "issuer",
            sa.String(255),
            nullable=False,
            comment="Cryptographically validated OIDC issuer URL (iss claim).",
        ),
        sa.Column(
            "subject",
            sa.String(255),
            nullable=False,
            comment="Stable external subject identifier (sub claim).",
        ),
        sa.Column(
            "email_at_link_time",
            sa.String(255),
            nullable=True,
            comment="Email address supplied by the external provider at time of linking.",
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
            nullable=False,
        ),
        sa.Column(
            "last_login_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Timestamp of most recent successful SSO login using this identity.",
        ),
        sa.UniqueConstraint(
            "issuer",
            "subject",
            name="uq_external_identities_issuer_subject",
        ),
        sa.UniqueConstraint(
            "provider",
            "subject",
            name="uq_external_identities_provider_subject",
        ),
    )

    # -------------------------------------------------------------------------
    # 2. Create indexes for fast identity resolution
    # -------------------------------------------------------------------------
    op.create_index(
        "ix_external_identities_user_id",
        "external_identities",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_external_identities_issuer_subject",
        "external_identities",
        ["issuer", "subject"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_external_identities_issuer_subject", table_name="external_identities")
    op.drop_index("ix_external_identities_user_id", table_name="external_identities")
    op.drop_table("external_identities")
