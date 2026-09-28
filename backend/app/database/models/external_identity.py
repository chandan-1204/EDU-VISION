"""
app/database/models/external_identity.py
-----------------------------------------

Phase 51 — Enterprise Authentication & SSO: External Identity Mapping.

Normalised database model linking external OpenID Connect (OIDC) / OAuth 2.0
identities to local EDU-VISION users.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base

if TYPE_CHECKING:
    from app.database.models.user import User


__all__ = ["ExternalIdentity"]


class ExternalIdentity(Base):
    """
    Normalised external identity linkage table.

    Maps (provider, subject) and (issuer, subject) pairs to a local EDU-VISION user.
    Guarantees:
    - Unique constraint on (issuer, subject)
    - Cascade deletion when user is deleted
    - Zero plaintext secrets / tokens stored in database
    """

    __tablename__ = "external_identities"

    __table_args__ = (
        UniqueConstraint(
            "issuer",
            "subject",
            name="uq_external_identities_issuer_subject",
        ),
        UniqueConstraint(
            "provider",
            "subject",
            name="uq_external_identities_provider_subject",
        ),
        Index("ix_external_identities_user_id", "user_id"),
        Index("ix_external_identities_issuer_subject", "issuer", "subject"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for the external identity record.",
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        comment="Foreign key referencing local EDU-VISION user.",
    )

    provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Provider identifier (e.g., google, microsoft, oidc, mock).",
    )

    issuer: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Cryptographically validated OIDC issuer URL (iss claim).",
    )

    subject: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Stable external subject identifier (sub claim).",
    )

    email_at_link_time: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Email address supplied by the external provider at time of linking.",
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    last_login_at: Mapped[DateTime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of most recent successful SSO login using this identity.",
    )

    # -----------------------------------------------------------------
    # Relationships
    # -----------------------------------------------------------------

    user: Mapped["User"] = relationship(
        "User",
        back_populates="external_identities",
    )

    def __repr__(self) -> str:
        return (
            f"<ExternalIdentity(provider='{self.provider}', "
            f"issuer='{self.issuer}', subject='{self.subject}', user_id='{self.user_id}')>"
        )
