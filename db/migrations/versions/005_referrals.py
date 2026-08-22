"""create referrals table and add referral_code to students

Revision ID: 005_referrals
Revises: 004_course_purchases
Create Date: 2026-08-22 15:30:00.000000

"""
from typing import Sequence, Union
import uuid

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '005_referrals'
down_revision: Union[str, None] = '004_course_purchases'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add referral_code column as nullable first
    op.add_column('students', sa.Column('referral_code', sa.String(length=50), nullable=True))
    
    # 2. Populate referral_code for any existing students
    bind = op.get_bind()
    result = bind.execute(sa.text("SELECT id FROM students WHERE referral_code IS NULL"))
    for row in result.fetchall():
        ref_code = uuid.uuid4().hex[:8].upper()
        bind.execute(
            sa.text("UPDATE students SET referral_code = :code WHERE id = :id"),
            {"code": ref_code, "id": row[0]}
        )
    
    # 3. Alter column to be NOT NULL and unique
    op.alter_column('students', 'referral_code', nullable=False)
    op.create_index(op.f('ix_students_referral_code'), 'students', ['referral_code'], unique=True)

    # 4. Create referrals table
    op.create_table(
        'referrals',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('referrer_id', sa.BigInteger(), nullable=False),
        sa.Column('referred_id', sa.BigInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['referrer_id'], ['students.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['referred_id'], ['students.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('referred_id')
    )
    op.create_index(op.f('ix_referrals_referrer_id'), 'referrals', ['referrer_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_referrals_referrer_id'), table_name='referrals')
    op.drop_table('referrals')
    op.drop_index(op.f('ix_students_referral_code'), table_name='students')
    op.drop_column('students', 'referral_code')
