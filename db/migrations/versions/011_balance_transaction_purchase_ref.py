"""add purchase_id column to balance_transactions
Revision ID: 011_balance_transaction_purchase_ref
Revises: 010_course_purchase_constraints
Create Date: 2026-08-22 21:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '011_balance_transaction_purchase_ref'
down_revision: Union[str, None] = '010_course_purchase_constraints'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # Add purchase_id column to balance_transactions
    op.add_column('balance_transactions', sa.Column('purchase_id', sa.BigInteger(), nullable=True))
    
    # Create unique constraint and foreign key
    op.create_unique_constraint('uq_balance_transactions_purchase_id', 'balance_transactions', ['purchase_id'])
    op.create_foreign_key(
        'fk_balance_transactions_purchase_id',
        'balance_transactions',
        'course_purchases',
        ['purchase_id'],
        ['id'],
        ondelete='SET NULL'
    )

def downgrade() -> None:
    op.drop_constraint('fk_balance_transactions_purchase_id', 'balance_transactions', type_='foreignkey')
    op.drop_constraint('uq_balance_transactions_purchase_id', 'balance_transactions', type_='unique')
    op.drop_column('balance_transactions', 'purchase_id')
