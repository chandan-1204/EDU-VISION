"""add_document_resource_access_control

Revision ID: 9a1b2c3d4e5f
Revises: 8f21bc91a452
Create Date: 2026-09-06 01:21:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9a1b2c3d4e5f"
down_revision: Union[str, None] = "8f21bc91a452"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add academic and access scope columns to documents table
    op.add_column("documents", sa.Column("branch", sa.String(length=100), nullable=True))
    op.add_column("documents", sa.Column("module", sa.Integer(), nullable=True))
    op.add_column("documents", sa.Column("academic_year", sa.String(length=20), nullable=True))
    op.add_column(
        "documents",
        sa.Column(
            "access_scope",
            sa.String(length=50),
            nullable=False,
            server_default="institution",
        ),
    )

    op.create_index(op.f("ix_documents_branch"), "documents", ["branch"], unique=False)
    op.create_index(op.f("ix_documents_module"), "documents", ["module"], unique=False)
    op.create_index(op.f("ix_documents_academic_year"), "documents", ["academic_year"], unique=False)
    op.create_index(op.f("ix_documents_access_scope"), "documents", ["access_scope"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_documents_access_scope"), table_name="documents")
    op.drop_index(op.f("ix_documents_academic_year"), table_name="documents")
    op.drop_index(op.f("ix_documents_module"), table_name="documents")
    op.drop_index(op.f("ix_documents_branch"), table_name="documents")

    op.drop_column("documents", "access_scope")
    op.drop_column("documents", "academic_year")
    op.drop_column("documents", "module")
    op.drop_column("documents", "branch")
