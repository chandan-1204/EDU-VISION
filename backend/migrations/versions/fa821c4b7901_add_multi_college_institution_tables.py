"""add multi college institution tables

Revision ID: fa821c4b7901
Revises: da7789d14113
Create Date: 2026-09-06 00:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fa821c4b7901'
down_revision: Union[str, None] = 'da7789d14113'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create institutions table
    op.create_table(
        'institutions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('code', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_institutions')),
        sa.UniqueConstraint('code', name=op.f('uq_institutions_code')),
    )
    op.create_index(op.f('ix_institutions_code'), 'institutions', ['code'], unique=True)

    # 2. Add college_id to users
    op.add_column('users', sa.Column('college_id', sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f('fk_users_college_id_institutions'),
        'users',
        'institutions',
        ['college_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_index(op.f('ix_users_college_id'), 'users', ['college_id'], unique=False)

    # 3. Create student_profiles table
    op.create_table(
        'student_profiles',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('college_id', sa.UUID(), nullable=False),
        sa.Column('usn', sa.String(length=50), nullable=False),
        sa.Column('branch', sa.String(length=100), nullable=True),
        sa.Column('semester', sa.Integer(), nullable=True),
        sa.Column('section', sa.String(length=10), nullable=True),
        sa.Column('academic_year', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_student_profiles_user_id_users'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['college_id'], ['institutions.id'], name=op.f('fk_student_profiles_college_id_institutions'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_student_profiles')),
        sa.UniqueConstraint('user_id', name=op.f('uq_student_profiles_user_id')),
        sa.UniqueConstraint('college_id', 'usn', name='uq_student_profiles_college_usn'),
    )
    op.create_index(op.f('ix_student_profiles_college_id'), 'student_profiles', ['college_id'], unique=False)
    op.create_index(op.f('ix_student_profiles_usn'), 'student_profiles', ['usn'], unique=False)

    # 4. Add college_id and teacher_id to teacher_profiles
    op.add_column('teacher_profiles', sa.Column('college_id', sa.UUID(), nullable=True))
    op.add_column('teacher_profiles', sa.Column('teacher_id', sa.String(length=50), nullable=True))
    op.create_foreign_key(
        op.f('fk_teacher_profiles_college_id_institutions'),
        'teacher_profiles',
        'institutions',
        ['college_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_index(op.f('ix_teacher_profiles_college_id'), 'teacher_profiles', ['college_id'], unique=False)
    op.create_index(op.f('ix_teacher_profiles_teacher_id'), 'teacher_profiles', ['teacher_id'], unique=False)

    # 5. Add college_id to documents
    op.add_column('documents', sa.Column('college_id', sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f('fk_documents_college_id_institutions'),
        'documents',
        'institutions',
        ['college_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_index(op.f('ix_documents_college_id'), 'documents', ['college_id'], unique=False)


def downgrade() -> None:
    # 5. Remove college_id from documents
    op.drop_constraint(op.f('fk_documents_college_id_institutions'), 'documents', type_='foreignkey')
    op.drop_index(op.f('ix_documents_college_id'), table_name='documents')
    op.drop_column('documents', 'college_id')

    # 4. Remove college_id and teacher_id from teacher_profiles
    op.drop_constraint(op.f('fk_teacher_profiles_college_id_institutions'), 'teacher_profiles', type_='foreignkey')
    op.drop_index(op.f('ix_teacher_profiles_teacher_id'), table_name='teacher_profiles')
    op.drop_index(op.f('ix_teacher_profiles_college_id'), table_name='teacher_profiles')
    op.drop_column('teacher_profiles', 'teacher_id')
    op.drop_column('teacher_profiles', 'college_id')

    # 3. Drop student_profiles table
    op.drop_index(op.f('ix_student_profiles_usn'), table_name='student_profiles')
    op.drop_index(op.f('ix_student_profiles_college_id'), table_name='student_profiles')
    op.drop_table('student_profiles')

    # 2. Remove college_id from users
    op.drop_constraint(op.f('fk_users_college_id_institutions'), 'users', type_='foreignkey')
    op.drop_index(op.f('ix_users_college_id'), table_name='users')
    op.drop_column('users', 'college_id')

    # 1. Drop institutions table
    op.drop_index(op.f('ix_institutions_code'), table_name='institutions')
    op.drop_table('institutions')
