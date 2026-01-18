"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-01-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create spy_cats table
    op.create_table(
        'spy_cats',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('years_of_experience', sa.Integer(), nullable=False),
        sa.Column('breed', sa.String(length=255), nullable=False),
        sa.Column('salary', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.CheckConstraint('years_of_experience >= 0', name='check_positive_experience'),
        sa.CheckConstraint('salary >= 0', name='check_positive_salary'),
        sa.PrimaryKeyConstraint('id')
    )

    # Create missions table
    op.create_table(
        'missions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('cat_id', sa.Integer(), nullable=True),
        sa.Column('is_completed', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['cat_id'], ['spy_cats.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )

    # Create partial unique index for active missions per cat
    op.create_index(
        'ix_unique_active_mission_per_cat',
        'missions',
        ['cat_id'],
        unique=True,
        postgresql_where=sa.text('NOT is_completed')
    )

    # Create targets table
    op.create_table(
        'targets',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('mission_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('country', sa.String(length=255), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('is_completed', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['mission_id'], ['missions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('targets')
    op.drop_index('ix_unique_active_mission_per_cat', table_name='missions')
    op.drop_table('missions')
    op.drop_table('spy_cats')