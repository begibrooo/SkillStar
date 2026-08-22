"""create course purchases table

Revision ID: 004_course_purchases
Revises: 003_balance_and_payments
Create Date: 2026-08-22 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '004_course_purchases'
down_revision: Union[str, None] = '003_balance_and_payments'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create course_purchases table
    op.create_table(
        'course_purchases',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('student_id', sa.BigInteger(), nullable=False),
        sa.Column('course_id', sa.BigInteger(), nullable=False),
        sa.Column('amount', sa.BigInteger(), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='PENDING'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['student_id'], ['students.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['course_id'], ['courses.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_course_purchases_student_id'), 'course_purchases', ['student_id'], unique=False)
    op.create_index(op.f('ix_course_purchases_course_id'), 'course_purchases', ['course_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_course_purchases_course_id'), table_name='course_purchases')
    op.drop_index(op.f('ix_course_purchases_student_id'), table_name='course_purchases')
    op.drop_table('course_purchases')
