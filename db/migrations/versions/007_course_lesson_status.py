"""add status column to courses and lessons and drop is_published

Revision ID: 007_course_lesson_status
Revises: 006_content_references
Create Date: 2026-08-22 17:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '007_course_lesson_status'
down_revision: Union[str, None] = '006_content_references'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add status to courses
    op.add_column('courses', sa.Column('status', sa.String(length=50), nullable=False, server_default='DRAFT'))
    # Populate status from is_published
    op.execute("UPDATE courses SET status = 'PUBLISHED' WHERE is_published = true")
    op.execute("UPDATE courses SET status = 'DRAFT' WHERE is_published = false")
    # Drop is_published from courses
    op.drop_column('courses', 'is_published')

    # 2. Add status to lessons
    op.add_column('lessons', sa.Column('status', sa.String(length=50), nullable=False, server_default='PUBLISHED'))
    # Populate status from is_published
    op.execute("UPDATE lessons SET status = 'PUBLISHED' WHERE is_published = true")
    op.execute("UPDATE lessons SET status = 'DRAFT' WHERE is_published = false")
    # Drop is_published from lessons
    op.drop_column('lessons', 'is_published')


def downgrade() -> None:
    # 1. Add is_published to courses
    op.add_column('courses', sa.Column('is_published', sa.Boolean(), nullable=False, server_default='false'))
    op.execute("UPDATE courses SET is_published = true WHERE status = 'PUBLISHED'")
    op.execute("UPDATE courses SET is_published = false WHERE status != 'PUBLISHED'")
    op.drop_column('courses', 'status')

    # 2. Add is_published to lessons
    op.add_column('lessons', sa.Column('is_published', sa.Boolean(), nullable=False, server_default='true'))
    op.execute("UPDATE lessons SET is_published = true WHERE status = 'PUBLISHED'")
    op.execute("UPDATE lessons SET is_published = false WHERE status != 'PUBLISHED'")
    op.drop_column('lessons', 'status')
