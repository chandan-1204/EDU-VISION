"""phase52_storage_infrastructure

Revision ID: a1b2c3d4e5f6
Revises: ef56ab78cd90
Create Date: 2026-09-29 00:09:00.000000

Phase 52: Production File & Vector Storage Infrastructure.
Adds storage & integrity fields to documents table, creates document_chunks table for pgvector.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'ef56ab78cd90'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    # 2. Add storage and integrity columns to documents table
    op.add_column(
        'documents',
        sa.Column('storage_backend', sa.String(length=50), nullable=False, server_default='local', comment='Storage backend: local or s3.')
    )
    op.add_column(
        'documents',
        sa.Column('storage_key', sa.Text(), nullable=True, comment='Deterministic multi-tenant object storage key.')
    )
    op.add_column(
        'documents',
        sa.Column('checksum', sa.String(length=64), nullable=True, comment='SHA-256 integrity checksum hex string.')
    )
    op.add_column(
        'documents',
        sa.Column('storage_status', sa.String(length=50), nullable=False, server_default='STORED', comment='Storage lifecycle status.')
    )
    op.add_column(
        'documents',
        sa.Column('processing_status', sa.String(length=50), nullable=False, server_default='READY', comment='Document processing status.')
    )

    op.create_index('ix_documents_storage_key', 'documents', ['storage_key'], unique=False)
    op.create_index('ix_documents_checksum', 'documents', ['checksum'], unique=False)

    # 3. Create document_chunks table for relational pgvector store
    op.create_table(
        'document_chunks',
        sa.Column('id', sa.String(length=64), primary_key=True, comment='Deterministic SHA-256 chunk identifier.'),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False),
        sa.Column('college_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('institutions.id', ondelete='SET NULL'), nullable=True),
        sa.Column('chunk_index', sa.Integer(), nullable=False, server_default='0', comment='Sequential index of the chunk.'),
        sa.Column('content', sa.Text(), nullable=False, comment='Extracted chunk text.'),
        sa.Column('embedding', Vector(384), nullable=False, comment='Dense 384-dimensional vector embedding.'),
        sa.Column('metadata_json', sa.Text(), nullable=True, comment='JSON chunk metadata.'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_document_chunks_document_id', 'document_chunks', ['document_id'], unique=False)
    op.create_index('ix_document_chunks_college_id', 'document_chunks', ['college_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_document_chunks_college_id', table_name='document_chunks')
    op.drop_index('ix_document_chunks_document_id', table_name='document_chunks')
    op.drop_table('document_chunks')

    op.drop_index('ix_documents_checksum', table_name='documents')
    op.drop_index('ix_documents_storage_key', table_name='documents')
    op.drop_column('documents', 'processing_status')
    op.drop_column('documents', 'storage_status')
    op.drop_column('documents', 'checksum')
    op.drop_column('documents', 'storage_key')
    op.drop_column('documents', 'storage_backend')
