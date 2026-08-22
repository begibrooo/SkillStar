"""add unique constraint uq_course_lesson_order to lessons table
Revision ID: 014_uq_course_lesson_order
Revises: 013_admin_audit_logs
Create Date: 2026-08-22 23:30:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '014_uq_course_lesson_order'
down_revision: Union[str, None] = '013_admin_audit_logs'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    with op.batch_alter_table('lessons') as batch_op:
        batch_op.create_unique_constraint('uq_course_lesson_order', ['course_id', 'lesson_order'])

def downgrade() -> None:
    with op.batch_alter_table('lessons') as batch_op:
        batch_op.drop_constraint('uq_course_lesson_order', type_='unique')
