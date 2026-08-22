"""add check_referrer_not_self constraint to referrals
Revision ID: 012_referral_check_self
Revises: 011_balance_transaction_purchase_ref
Create Date: 2026-08-22 22:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '012_referral_check_self'
down_revision: Union[str, None] = '011_balance_transaction_purchase_ref'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_check_constraint(
        'check_referrer_not_self',
        'referrals',
        'referrer_id != referred_id'
    )

def downgrade() -> None:
    op.drop_constraint('check_referrer_not_self', 'referrals', type_='check')
