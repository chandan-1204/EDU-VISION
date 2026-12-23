"""
app/database/schemas/institution.py
-----------------------------------

Pydantic schemas for Institution / College models.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field


class InstitutionBase(BaseModel):
    """Shared fields for an institution."""

    code: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Unique college code / ID (e.g. 'SZ').",
        examples=["SZ"],
    )
    name: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="Full official name of the institution.",
        examples=["Sampoorna Group of Institutions"],
    )
    is_active: bool = Field(
        default=True,
        description="Active status of the institution.",
    )


class InstitutionCreate(InstitutionBase):
    """Schema for creating a new institution."""

    pass


class InstitutionResponse(InstitutionBase):
    """Schema for returning institution information via API."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
