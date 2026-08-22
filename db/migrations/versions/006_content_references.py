"""create content_references table and link to lessons

Revision ID: 006_content_references
Revises: 005_referrals
Create Date: 2026-08-22 16:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '006_content_references'
down_revision: Union[str, None] = '005_referrals'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create content_references table
    op.create_table(
        'content_references',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('content_type', sa.String(length=50), nullable=False),
        sa.Column('text_content', sa.Text(), nullable=True),
        sa.Column('tg_chat_id', sa.String(length=100), nullable=True),
        sa.Column('tg_message_id', sa.BigInteger(), nullable=True),
        sa.Column('file_ref', sa.Text(), nullable=True),
        sa.Column('caption', sa.String(length=200), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )

    # 2. Add content_reference_id to lessons
    op.add_column('lessons', sa.Column('content_reference_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        'fk_lessons_content_reference',
        'lessons', 'content_references',
        ['content_reference_id'], ['id'],
        ondelete='SET NULL'
    )
    op.create_index(op.f('ix_lessons_content_reference_id'), 'lessons', ['content_reference_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_lessons_content_reference_id'), table_name='lessons')
    op.drop_constraint('fk_lessons_content_reference', 'lessons', type_='foreignkey')
    op.drop_column('lessons', 'content_reference_id')
    op.drop_table('content_references')
