"""add last_accessed_at and completed_at columns to enrollments
Revision ID: 008_enrollment_activity
Revises: 007_course_lesson_status
Create Date: 2026-08-22 18:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '008_enrollment_activity'
down_revision: Union[str, None] = '007_course_lesson_status'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column('enrollments', sa.Column('last_accessed_at', sa.DateTime(), nullable=True))
    op.add_column('enrollments', sa.Column('completed_at', sa.DateTime(), nullable=True))

def downgrade() -> None:
    op.drop_column('enrollments', 'last_accessed_at')
    op.drop_column('enrollments', 'completed_at')
