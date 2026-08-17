"""add diagrams table

Revision ID: da7789d14113
Revises: dbc346d5eb48
Create Date: 2026-08-15 14:24:00.000000

Phase 14: Adds the diagrams table for storing textbook figure metadata.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'da7789d14113'
down_revision: Union[str, None] = 'dbc346d5eb48'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'diagrams',
        sa.Column(
            'id',
            sa.UUID(),
            nullable=False,
            comment='Unique identifier for the diagram.',
        ),
        sa.Column(
            'document_id',
            sa.UUID(),
            nullable=False,
            comment='Document this diagram was extracted from.',
        ),
        sa.Column(
            'page',
            sa.Integer(),
            nullable=False,
            comment='Page number (1-based) where the diagram appears.',
        ),
        sa.Column(
            'image_index',
            sa.Integer(),
            nullable=False,
            server_default='0',
            comment='Index of this image on the page.',
        ),
        sa.Column(
            'image_path',
            sa.Text(),
            nullable=False,
            comment='Relative path to image file from uploads root.',
        ),
        sa.Column(
            'source_filename',
            sa.String(length=255),
            nullable=False,
            comment='Original PDF filename this diagram was extracted from.',
        ),
        sa.Column(
            'caption',
            sa.Text(),
            nullable=True,
            comment='Figure caption if detected near the image.',
        ),
        sa.Column(
            'context_text',
            sa.Text(),
            nullable=True,
            comment='Nearby text surrounding the image on the page.',
        ),
        sa.Column(
            'topic',
            sa.String(length=255),
            nullable=True,
            comment='Detected or inferred topic for this diagram.',
        ),
        sa.Column(
            'is_full_page',
            sa.Boolean(),
            nullable=False,
            server_default='false',
            comment='True if this is a full-page render (fallback).',
        ),
        sa.Column(
            'width',
            sa.Integer(),
            nullable=True,
            comment='Image width in pixels.',
        ),
        sa.Column(
            'height',
            sa.Integer(),
            nullable=True,
            comment='Image height in pixels.',
        ),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ['document_id'],
            ['documents.id'],
            name=op.f('fk_diagrams_document_id_documents'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_diagrams')),
    )
    op.create_index(
        op.f('ix_diagrams_document_id'),
        'diagrams',
        ['document_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_diagrams_topic'),
        'diagrams',
        ['topic'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_diagrams_topic'), table_name='diagrams')
    op.drop_index(op.f('ix_diagrams_document_id'), table_name='diagrams')
    op.drop_table('diagrams')
