"""add account status lifecycle and teacher uniqueness

Revision ID: 8f21bc91a452
Revises: fa821c4b7901
Create Date: 2026-09-06 00:52:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8f21bc91a452'
down_revision: Union[str, None] = 'fa821c4b7901'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add status column to users table with server default 'active'
    op.add_column(
        'users',
        sa.Column('status', sa.String(length=20), server_default='active', nullable=False),
    )
    op.create_index(op.f('ix_users_status'), 'users', ['status'], unique=False)

    # 2. Add unique constraint on teacher_profiles for (college_id, teacher_id)
    op.create_unique_constraint(
        'uq_teacher_profiles_college_teacher_id',
        'teacher_profiles',
        ['college_id', 'teacher_id'],
    )


def downgrade() -> None:
    op.drop_constraint('uq_teacher_profiles_college_teacher_id', 'teacher_profiles', type_='unique')
    op.drop_index(op.f('ix_users_status'), table_name='users')
    op.drop_column('users', 'status')
