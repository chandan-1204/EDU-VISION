"""
app/api/institution/router.py
-----------------------------

Institution API endpoints.
"""

from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models.institution import Institution
from app.database.schemas.institution import InstitutionResponse

router = APIRouter(
    prefix="/institutions",
    tags=["Institutions"],
)


@router.get(
    "",
    response_model=List[InstitutionResponse],
    summary="List all active institutions",
)
def list_institutions(
    db: Session = Depends(get_db),
) -> List[InstitutionResponse]:
    """
    List all registered active colleges/institutions.
    """
    stmt = (
        select(Institution)
        .where(Institution.is_active == True)
        .order_by(Institution.name.asc())
    )
    institutions = db.execute(stmt).scalars().all()
    return [InstitutionResponse.model_validate(i) for i in institutions]


@router.get(
    "/{institution_id}",
    response_model=InstitutionResponse,
    summary="Get institution by ID or code",
)
def get_institution(
    institution_id: str,
    db: Session = Depends(get_db),
) -> InstitutionResponse:
    """
    Get a single institution by UUID or college code (e.g. 'SZ').
    """
    try:
        u_id = uuid.UUID(institution_id)
        stmt = select(Institution).where(Institution.id == u_id)
    except ValueError:
        stmt = select(Institution).where(Institution.code == institution_id.upper().strip())

    inst = db.execute(stmt).scalar_one_or_none()
    if inst is None or not inst.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Institution not found.",
        )
    return InstitutionResponse.model_validate(inst)
