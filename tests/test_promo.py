import unittest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta
import sys

# Load mocked dependencies first
import tests

# Import core modules
from services.promo import PromoService
from models.promo import PromoCode, PromoCodeUsage, PromoType
from models.student import Student
from models.course import Course
from models.enrollment import Enrollment, AccessType, EnrollmentStatus
from models.transaction import BalanceTransaction, TransactionType

class TestPromoService(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Mock Session
        self.mock_session = AsyncMock()
        self.service = PromoService(self.mock_session)

    async def test_create_promo_code(self):
        """Test that a promo code is successfully created and uppercase converted."""
        promo = await self.service.create_promo_code(
            code="testcode123",
            promo_type="BALANCE",
            value=10000,
            max_uses=5,
            expires_at=None
        )

        self.assertEqual(promo.code, "TESTCODE123")
        self.assertEqual(promo.promo_type, PromoType.BALANCE)
        self.assertEqual(promo.value, 10000)
        self.assertEqual(promo.max_uses, 5)
        self.assertTrue(promo.is_active)
        self.mock_session.add.assert_called_once()
        self.mock_session.commit.assert_called_once()

    async def test_check_promo_code_not_found(self):
        """Test checking a promo code that does not exist."""
        # Mock execute returning empty results
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        self.mock_session.execute.return_value = mock_result

        is_valid, msg, promo = await self.service.check_promo_code("INVALID", student_id=1)
        self.assertFalse(is_valid)
        self.assertEqual(msg, "❌ Promo-kod topilmadi.")
        self.assertIsNone(promo)

    async def test_check_promo_code_inactive(self):
        """Test checking an inactive promo code."""
        promo_obj = PromoCode(
            code="TEST", 
            promo_type=PromoType.BALANCE, 
            value=10000, 
            is_active=False,
            max_uses=None,
            uses_count=0,
            expires_at=None
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = promo_obj
        self.mock_session.execute.return_value = mock_result

        is_valid, msg, promo = await self.service.check_promo_code("TEST", student_id=1)
        self.assertFalse(is_valid)
        self.assertEqual(msg, "❌ Ushbu promo-kod faol emas.")

    async def test_check_promo_code_expired(self):
        """Test checking an expired promo code."""
        promo_obj = PromoCode(
            code="TEST", 
            promo_type=PromoType.BALANCE, 
            value=10000, 
            is_active=True,
            max_uses=None,
            uses_count=0,
            expires_at=datetime.utcnow() - timedelta(days=1)
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = promo_obj
        self.mock_session.execute.return_value = mock_result

        is_valid, msg, promo = await self.service.check_promo_code("TEST", student_id=1)
        self.assertFalse(is_valid)
        self.assertEqual(msg, "❌ Promo-kod muddati tugagan.")

    async def test_check_promo_code_usage_limit(self):
        """Test checking a promo code that reached its usage limit."""
        promo_obj = PromoCode(
            code="TEST", 
            promo_type=PromoType.BALANCE, 
            value=10000, 
            is_active=True,
            max_uses=2,
            uses_count=2,
            expires_at=None
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = promo_obj
        self.mock_session.execute.return_value = mock_result

        is_valid, msg, promo = await self.service.check_promo_code("TEST", student_id=1)
        self.assertFalse(is_valid)
        self.assertEqual(msg, "❌ Ushbu promo-kodning foydalanish soni tugagan.")

    async def test_check_promo_code_already_used(self):
        """Test checking a promo code already used by the student."""
        promo_obj = PromoCode(
            code="TEST", 
            promo_type=PromoType.BALANCE, 
            value=10000, 
            is_active=True,
            max_uses=None,
            uses_count=0,
            expires_at=None
        )
        
        mock_res_promo = MagicMock()
        mock_res_promo.scalar_one_or_none.return_value = promo_obj

        mock_res_usage = MagicMock()
        mock_res_usage.scalar_one_or_none.return_value = PromoCodeUsage(student_id=1, promo_code_id=10)

        self.mock_session.execute.side_effect = [mock_res_promo, mock_res_usage]

        is_valid, msg, promo = await self.service.check_promo_code("TEST", student_id=1)
        self.assertFalse(is_valid)
        self.assertEqual(msg, "❌ Siz ushbu promo-koddan allaqachon foydalangansiz.")

    async def test_apply_balance_promo(self):
        """Test applying a balance promo code to a student."""
        promo_obj = PromoCode(
            id=10,
            code="CASHFREE",
            promo_type=PromoType.BALANCE,
            value=50000,
            is_active=True,
            max_uses=None,
            uses_count=0,
            expires_at=None
        )
        student_obj = Student(id=1, telegram_id=123, first_name="Ali", balance=0)

        # Mock database calls
        mock_res_promo = MagicMock()
        mock_res_promo.scalar_one_or_none.return_value = promo_obj

        mock_res_usage = MagicMock()
        mock_res_usage.scalar_one_or_none.return_value = None

        self.mock_session.execute.side_effect = [mock_res_promo, mock_res_usage]
        self.mock_session.get.side_effect = [student_obj]

        success, msg = await self.service.apply_promo_code("CASHFREE", student_id=1)

        self.assertTrue(success)
        self.assertEqual(student_obj.balance, 50000)
        self.assertEqual(promo_obj.uses_count, 1)
        self.assertIn("50000 so'm qo'shildi", msg)
        self.mock_session.commit.assert_called_once()
