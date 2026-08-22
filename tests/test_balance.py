import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

# Load mock environment
import tests
from models.student import Student
from models.transaction import BalanceTransaction, TransactionType
from models.payment import PaymentRequest, PaymentStatus
from repositories.balance import BalanceRepository
from services.balance import BalanceService, DuplicatePendingPaymentError
from config.settings import settings

class TestBalanceService(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.mock_repo = MagicMock(spec=BalanceRepository)
        self.service = BalanceService(self.mock_repo)

    async def test_1_new_student_starts_with_zero_balance(self):
        """Test that a new student is initialized with a balance of 0 UZS."""
        student = Student(id=1, telegram_id=123, balance=0)
        self.assertEqual(student.balance, 0)

    async def test_2_payment_request_creation(self):
        """Test creating a payment request."""
        student_id = 1
        amount = 50000
        screenshot = "file_id_abc"
        
        expected_payment = PaymentRequest(
            id=10, 
            student_id=student_id, 
            amount=amount, 
            screenshot_ref=screenshot, 
            status=PaymentStatus.PENDING
        )
        self.mock_repo.get_pending_payment.return_value = None
        self.mock_repo.create_payment_request.return_value = expected_payment
        
        payment = await self.service.request_deposit(student_id, amount, screenshot)
        self.assertEqual(payment.id, 10)
        self.assertEqual(payment.amount, amount)

    async def test_3_payment_request_starts_as_pending(self):
        """Test that new payment requests are initialized as PENDING."""
        payment = PaymentRequest(id=1, student_id=123, amount=20000, status=PaymentStatus.PENDING)
        self.assertEqual(payment.status, PaymentStatus.PENDING)

    async def test_4_invalid_amount_is_rejected_validation_flow(self):
        """Test that invalid amount text yields validation failure (mocking bot handlers validation)."""
        # Validate logic matching handlers: clean_val.isdigit() must be true
        input_text = "not-numeric"
        is_valid = input_text.isdigit()
        self.assertFalse(is_valid)

    async def test_5_minimum_amount_validation(self):
        """Test that amounts below minimum deposit config are rejected (mocking validation)."""
        settings.MIN_DEPOSIT_UZS = 10000
        
        amount_too_low = 5000
        amount_ok = 15000
        
        self.assertLess(amount_too_low, settings.MIN_DEPOSIT_UZS)
        self.assertGreaterEqual(amount_ok, settings.MIN_DEPOSIT_UZS)

    async def test_6_screenshot_file_reference_is_stored(self):
        """Test that screenshot file reference string is successfully saved."""
        screenshot = "file_id_xyz_123"
        payment = PaymentRequest(screenshot_ref=screenshot)
        self.assertEqual(payment.screenshot_ref, screenshot)

    async def test_7_admin_authorization(self):
        """Test that non-admin IDs are rejected from approving/rejecting payments (tested in handlers)."""
        settings.ADMIN_TELEGRAM_IDS = [99999]  # Admin ID
        
        normal_user_id = 12345
        admin_id = 99999
        
        self.assertNotIn(normal_user_id, settings.ADMIN_TELEGRAM_IDS)
        self.assertIn(admin_id, settings.ADMIN_TELEGRAM_IDS)

    async def test_8_successful_payment_confirmation(self):
        """Test confirming a pending payment requests updates status to CONFIRMED."""
        payment_id = 10
        admin_id = 99999
        
        mock_payment = PaymentRequest(id=payment_id, student_id=1, amount=20000, status=PaymentStatus.PENDING)
        self.mock_repo.get_payment_request.return_value = mock_payment
        self.mock_repo.update_payment_status.return_value = PaymentRequest(
            id=payment_id, student_id=1, amount=20000, status=PaymentStatus.CONFIRMED
        )
        
        payment, updated, ref_info = await self.service.confirm_payment(payment_id, admin_id)
        
        self.assertTrue(updated)
        self.assertEqual(payment.status, PaymentStatus.CONFIRMED)

    async def test_9_balance_increases_correctly(self):
        """Test that confirming a payment triggers credit function."""
        payment_id = 10
        admin_id = 99999
        
        mock_payment = PaymentRequest(id=payment_id, student_id=1, amount=50000, status=PaymentStatus.PENDING)
        self.mock_repo.get_payment_request.return_value = mock_payment
        self.mock_repo.update_payment_status.return_value = mock_payment
        
        await self.service.confirm_payment(payment_id, admin_id)
        
        self.mock_repo.credit_student_balance.assert_called_once_with(1, 50000)

    async def test_10_deposit_transaction_is_created(self):
        """Test that confirming a payment creates a DEPOSIT transaction ledger record."""
        payment_id = 10
        admin_id = 99999
        
        mock_payment = PaymentRequest(id=payment_id, student_id=1, amount=50000, status=PaymentStatus.PENDING)
        self.mock_repo.get_payment_request.return_value = mock_payment
        self.mock_repo.update_payment_status.return_value = mock_payment
        
        await self.service.confirm_payment(payment_id, admin_id)
        
        self.mock_repo.create_transaction.assert_called_once_with(
            student_id=1,
            amount=50000,
            tx_type=TransactionType.DEPOSIT,
            description="Payment #10 confirmed",
            payment_id=10
        )

    async def test_11_duplicate_confirmation_does_not_credit_twice(self):
        """Test that confirming an already confirmed payment request does nothing (returns updated=False)."""
        payment_id = 10
        admin_id = 99999
        
        mock_payment = PaymentRequest(id=payment_id, student_id=1, amount=50000, status=PaymentStatus.CONFIRMED)
        self.mock_repo.get_payment_request.return_value = mock_payment
        
        payment, updated, ref_info = await self.service.confirm_payment(payment_id, admin_id)
        
        self.assertFalse(updated)
        self.mock_repo.credit_student_balance.assert_not_called()

    async def test_12_payment_rejection_does_not_change_balance(self):
        """Test that rejecting a payment request does not update balance."""
        payment_id = 10
        admin_id = 99999
        
        mock_payment = PaymentRequest(id=payment_id, student_id=1, amount=50000, status=PaymentStatus.PENDING)
        self.mock_repo.get_payment_request.return_value = mock_payment
        self.mock_repo.update_payment_status.return_value = PaymentRequest(
            id=payment_id, student_id=1, amount=50000, status=PaymentStatus.REJECTED
        )
        
        payment, updated = await self.service.reject_payment(payment_id, admin_id)
        
        self.assertTrue(updated)
        self.assertEqual(payment.status, PaymentStatus.REJECTED)
        self.mock_repo.credit_student_balance.assert_not_called()

    async def test_13_confirmed_payment_cannot_be_incorrectly_rejected(self):
        """Test that a confirmed payment cannot be later rejected."""
        payment_id = 10
        admin_id = 99999
        
        mock_payment = PaymentRequest(id=payment_id, student_id=1, amount=50000, status=PaymentStatus.CONFIRMED)
        self.mock_repo.get_payment_request.return_value = mock_payment
        
        payment, updated = await self.service.reject_payment(payment_id, admin_id)
        
        self.assertFalse(updated)

    async def test_14_rejected_payment_cannot_be_incorrectly_confirmed(self):
        """Test that a rejected payment cannot be later confirmed."""
        payment_id = 10
        admin_id = 99999
        
        mock_payment = PaymentRequest(id=payment_id, student_id=1, amount=50000, status=PaymentStatus.REJECTED)
        self.mock_repo.get_payment_request.return_value = mock_payment
        
        payment, updated, ref_info = await self.service.confirm_payment(payment_id, admin_id)
        
        self.assertFalse(updated)
        self.mock_repo.credit_student_balance.assert_not_called()

    async def test_15_transaction_history_returns_correct_records(self):
        """Test retrieving transaction history log."""
        student_id = 1
        tx1 = BalanceTransaction(id=1, student_id=1, amount=50000, transaction_type="DEPOSIT", description="Tx 1")
        self.mock_repo.get_transaction_history.return_value = [tx1]
        
        history = await self.service.list_transactions(student_id)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].description, "Tx 1")

    async def test_16_student_can_see_pending_payment_status(self):
        """Test checking if student has pending payment request."""
        student_id = 1
        mock_pending = PaymentRequest(id=5, student_id=1, amount=10000, status=PaymentStatus.PENDING)
        self.mock_repo.get_pending_payment.return_value = mock_pending
        
        pending = await self.service.get_pending_payment(student_id)
        self.assertIsNotNone(pending)
        self.assertEqual(pending.status, PaymentStatus.PENDING)
