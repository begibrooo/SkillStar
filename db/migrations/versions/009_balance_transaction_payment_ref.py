"""add payment_id column and check constraints to balance_transactions and payment_requests
Revision ID: 009_balance_transaction_payment_ref
Revises: 008_enrollment_activity
Create Date: 2026-08-22 19:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '009_balance_transaction_payment_ref'
down_revision: Union[str, None] = '008_enrollment_activity'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # Add payment_id column to balance_transactions
    op.add_column('balance_transactions', sa.Column('payment_id', sa.BigInteger(), nullable=True))
    
    # Create unique constraint and foreign key
    op.create_unique_constraint('uq_balance_transactions_payment_id', 'balance_transactions', ['payment_id'])
    op.create_foreign_key(
        'fk_balance_transactions_payment_id',
        'balance_transactions',
        'payment_requests',
        ['payment_id'],
        ['id'],
        ondelete='SET NULL'
    )
    
    # Create check constraint for payment_requests amount
    op.create_check_constraint(
        'check_payment_amount_positive',
        'payment_requests',
        'amount > 0'
    )
    
    # Create check constraint for balance_transactions amount
    op.create_check_constraint(
        'check_transaction_amount_nonzero',
        'balance_transactions',
        'amount != 0'
    )

def downgrade() -> None:
    op.drop_constraint('check_transaction_amount_nonzero', 'balance_transactions', type_='check')
    op.drop_constraint('check_payment_amount_positive', 'payment_requests', type_='check')
    op.drop_constraint('fk_balance_transactions_payment_id', 'balance_transactions', type_='foreignkey')
    op.drop_constraint('uq_balance_transactions_payment_id', 'balance_transactions', type_='unique')
    op.drop_column('balance_transactions', 'payment_id')
