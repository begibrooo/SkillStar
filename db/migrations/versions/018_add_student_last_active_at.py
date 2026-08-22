"""add student last_active_at

Revision ID: 018_add_student_last_active_at
Revises: 017_add_system_settings
Create Date: 2026-08-22 22:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '018_add_student_last_active_at'
down_revision: Union[str, None] = '017_add_system_settings'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('students', sa.Column('last_active_at', sa.DateTime(), nullable=True))
    op.execute("UPDATE students SET last_active_at = created_at WHERE last_active_at IS NULL")


def downgrade() -> None:
    op.drop_column('students', 'last_active_at')
