"""create balance and payments tables

Revision ID: 003_balance_and_payments
Revises: 002_enrollment_progress
Create Date: 2026-08-22 14:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '003_balance_and_payments'
down_revision: Union[str, None] = '002_enrollment_progress'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add balance column to students table
    op.add_column('students', sa.Column('balance', sa.BigInteger(), nullable=False, server_default='0'))

    # 2. Create balance_transactions table
    op.create_table(
        'balance_transactions',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('student_id', sa.BigInteger(), nullable=False),
        sa.Column('amount', sa.BigInteger(), nullable=False),
        sa.Column('transaction_type', sa.String(length=50), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['student_id'], ['students.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_balance_transactions_student_id'), 'balance_transactions', ['student_id'], unique=False)

    # 3. Create payment_requests table
    op.create_table(
        'payment_requests',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('student_id', sa.BigInteger(), nullable=False),
        sa.Column('amount', sa.BigInteger(), nullable=False),
        sa.Column('screenshot_ref', sa.String(length=300), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='PENDING'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('reviewed_at', sa.DateTime(), nullable=True),
        sa.Column('reviewed_by', sa.BigInteger(), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['student_id'], ['students.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_payment_requests_student_id'), 'payment_requests', ['student_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_payment_requests_student_id'), table_name='payment_requests')
    op.drop_table('payment_requests')
    op.drop_index(op.f('ix_balance_transactions_student_id'), table_name='balance_transactions')
    op.drop_table('balance_transactions')
    op.drop_column('students', 'balance')
