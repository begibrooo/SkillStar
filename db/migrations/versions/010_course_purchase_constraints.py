"""add unique constraint and check constraint to course_purchases
Revision ID: 010_course_purchase_constraints
Revises: 009_balance_transaction_payment_ref
Create Date: 2026-08-22 20:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '010_course_purchase_constraints'
down_revision: Union[str, None] = '009_balance_transaction_payment_ref'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # Create unique constraint for (student_id, course_id)
    op.create_unique_constraint(
        'uq_course_purchases_student_course',
        'course_purchases',
        ['student_id', 'course_id']
    )
    
    # Create check constraint for course_purchases amount
    op.create_check_constraint(
        'check_purchase_amount_nonnegative',
        'course_purchases',
        'amount >= 0'
    )

def downgrade() -> None:
    op.drop_constraint('check_purchase_amount_nonnegative', 'course_purchases', type_='check')
    op.drop_constraint('uq_course_purchases_student_course', 'course_purchases', type_='unique')
