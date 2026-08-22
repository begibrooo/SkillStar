"""add content_blocks table and source tracking columns

Revision ID: 015_content_blocks
Revises: 014_uq_course_lesson_order
Create Date: 2026-08-22 16:20:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '015_content_blocks'
down_revision: Union[str, None] = '014_uq_course_lesson_order'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create content_blocks table for multi-block lesson content
    op.create_table(
        'content_blocks',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('lesson_id', sa.BigInteger(), nullable=False),
        sa.Column('block_order', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('block_type', sa.String(length=50), nullable=False, server_default='text'),
        sa.Column('text_content', sa.Text(), nullable=True),
        sa.Column('file_ref', sa.Text(), nullable=True),
        sa.Column('tg_chat_id', sa.String(length=100), nullable=True),
        sa.Column('tg_message_id', sa.BigInteger(), nullable=True),
        sa.Column('caption', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['lesson_id'], ['lessons.id'], ondelete='CASCADE')
    )
    op.create_index(op.f('ix_content_blocks_lesson_id'), 'content_blocks', ['lesson_id'], unique=False)

    # 2. Add source column to content_references table
    op.add_column('content_references', sa.Column('source', sa.String(length=50), nullable=True, server_default='MANUAL'))

    # 3. Add content_source column to lessons table
    op.add_column('lessons', sa.Column('content_source', sa.String(length=50), nullable=True, server_default='MANUAL'))


def downgrade() -> None:
    op.drop_column('lessons', 'content_source')
    op.drop_column('content_references', 'source')
    op.drop_index(op.f('ix_content_blocks_lesson_id'), table_name='content_blocks')
    op.drop_table('content_blocks')
