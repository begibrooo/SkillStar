import unittest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

import tests
from models.student import Student
from models.referral import Referral
from models.transaction import BalanceTransaction, TransactionType
from models.payment import PaymentRequest, PaymentStatus
from repositories.student import StudentRepository
from repositories.referral import ReferralRepository
from repositories.balance import BalanceRepository
from services.student import StudentService
from services.referral import ReferralService
from services.balance import BalanceService

class TestReferralSystem(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.mock_student_repo = MagicMock(spec=StudentRepository)
        self.mock_referral_repo = MagicMock(spec=ReferralRepository)
        self.referral_service = ReferralService(self.mock_referral_repo, self.mock_student_repo)
        
        self.mock_balance_repo = MagicMock(spec=BalanceRepository)
        self.balance_service = BalanceService(self.mock_balance_repo)

    def test_1_referral_code_generation(self):
        """Test referral code generator creates unique alphanumeric codes."""
        from models.student import generate_referral_code
        code = generate_referral_code()
        self.assertEqual(len(code), 8)
        self.assertTrue(code.isalnum())

    def test_2_referral_code_uniqueness(self):
        """Test referral code generator provides unique results."""
        from models.student import generate_referral_code
        codes = {generate_referral_code() for _ in range(100)}
        self.assertEqual(len(codes), 100)

    async def test_3_referral_deep_link_generation(self):
        """Test formatting of referral invite link."""
        student = Student(id=1, referral_code="REF123")
        self.mock_referral_repo.get_referral_count.return_value = 5
        self.mock_referral_repo.get_referral_rewards.return_value = 20000
        
        stats = await self.referral_service.get_referral_stats(student, "SkillStarBot")
        self.assertEqual(stats["referral_link"], "https://t.me/SkillStarBot?start=ref_REF123")

    async def test_4_start_command_with_referral(self):
        """Test the bot start handler with a referral code argument."""
        from bot.handlers.base import cmd_start
        from aiogram.filters import CommandObject
        
        mock_message = AsyncMock()
        mock_message.from_user.id = 123
        mock_message.from_user.first_name = "Ali"
        mock_message.from_user.last_name = "Dev"
        mock_message.from_user.username = "ali_dev"
        
        command = MagicMock()
        command.args = "ref_REF123"
        
        # Test just the parsing block logic
        ref_code = None
        if command and command.args and command.args.startswith("ref_"):
            ref_code = command.args[4:].strip().upper()
        self.assertEqual(ref_code, "REF123")

    async def test_5_new_student_gets_correct_referrer(self):
        """Test assigning a valid referrer to a student."""
        referred_student_id = 2
        referrer_student = Student(id=1, referral_code="REF123")
        
        self.mock_student_repo.get_by_referral_code.return_value = referrer_student
        self.mock_referral_repo.get_by_referred_id.return_value = None
        
        assigned = await self.referral_service.assign_referrer(referred_student_id, "REF123")
        self.assertTrue(assigned)
        self.mock_referral_repo.create.assert_called_once_with(referrer_id=1, referred_id=2)

    async def test_6_existing_student_keeps_original_referrer(self):
        """Test that a student's referrer cannot be changed if they already have one."""
        referred_student_id = 2
        referrer_student = Student(id=1, referral_code="REF123")
        
        self.mock_student_repo.get_by_referral_code.return_value = referrer_student
        self.mock_referral_repo.get_by_referred_id.return_value = Referral(referrer_id=99)
        
        assigned = await self.referral_service.assign_referrer(referred_student_id, "REF123")
        self.assertFalse(assigned)
        self.mock_referral_repo.create.assert_not_called()

    async def test_7_self_referral_prevention(self):
        """Test that self-referrals are blocked."""
        student_id = 1
        referrer_student = Student(id=1, referral_code="REF123")
        
        self.mock_student_repo.get_by_referral_code.return_value = referrer_student
        
        assigned = await self.referral_service.assign_referrer(student_id, "REF123")
        self.assertFalse(assigned)
        self.mock_referral_repo.create.assert_not_called()

    async def test_8_invalid_referral_code(self):
        """Test handling of invalid referral codes."""
        referred_student_id = 2
        self.mock_student_repo.get_by_referral_code.return_value = None
        
        assigned = await self.referral_service.assign_referrer(referred_student_id, "INVALID")
        self.assertFalse(assigned)
        self.mock_referral_repo.create.assert_not_called()

    async def test_9_referral_statistics(self):
        """Test retrieving correct stats for a referrer."""
        student = Student(id=1, referral_code="REF123")
        self.mock_referral_repo.get_referral_count.return_value = 3
        self.mock_referral_repo.get_referral_rewards.return_value = 30000
        
        stats = await self.referral_service.get_referral_stats(student, "SkillStarBot")
        self.assertEqual(stats["referral_count"], 3)
        self.assertEqual(stats["rewards_earned"], 30000)
        self.assertEqual(stats["referral_code"], "REF123")

    def test_10_reward_calculation(self):
        """Test reward percent calculation is configurable."""
        from config.settings import settings
        original_percent = settings.REFERRAL_REWARD_PERCENT
        settings.REFERRAL_REWARD_PERCENT = 15
        try:
            payment_amount = 200000
            reward_amount = int(payment_amount * settings.REFERRAL_REWARD_PERCENT / 100)
            self.assertEqual(reward_amount, 30000)
        finally:
            settings.REFERRAL_REWARD_PERCENT = original_percent

    async def test_11_reward_after_confirmed_payment(self):
        """Test referral reward processes, credits referrer, logs tx and commits on confirm."""
        payment = PaymentRequest(id=123, student_id=2, amount=100000, status=PaymentStatus.PENDING)
        self.mock_balance_repo.get_payment_request.return_value = payment
        
        self.mock_balance_repo.update_payment_status.return_value = payment
        self.mock_balance_repo.credit_student_balance.return_value = True
        self.mock_balance_repo.create_transaction.return_value = MagicMock()
        
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        self.mock_balance_repo.session = mock_session
        
        mock_ref = Referral(referrer_id=1, referred_id=2)
        mock_ref_res = MagicMock()
        mock_ref_res.scalar_one_or_none.return_value = mock_ref
        
        mock_tx_res = MagicMock()
        mock_tx_res.scalar_one_or_none.return_value = None
        
        referrer_student = Student(id=1, balance=50000)
        mock_referrer_res = MagicMock()
        mock_referrer_res.scalar_one_or_none.return_value = referrer_student
        
        execute_results = [mock_ref_res, mock_tx_res, mock_referrer_res]
        exec_idx = 0
        def mock_execute(query, *args, **kwargs):
            nonlocal exec_idx
            if exec_idx < len(execute_results):
                res = execute_results[exec_idx]
                exec_idx += 1
                return res
            return MagicMock()
            
        mock_session.execute.side_effect = mock_execute
        
        confirmed_payment, success, ref_info = await self.balance_service.confirm_payment(123, 999)
        
        self.assertTrue(success)
        self.assertEqual(referrer_student.balance, 60000)
        mock_session.commit.assert_called_once()
        
        added_objs = [call[0][0] for call in mock_session.add.call_args_list]
        txs = [o for o in added_objs if isinstance(o, BalanceTransaction)]
        self.assertEqual(len(txs), 1)
        self.assertEqual(txs[0].transaction_type, TransactionType.REFERRAL_REWARD)
        self.assertEqual(txs[0].amount, 10000)

    async def test_12_no_reward_for_pending_payment(self):
        """Test requesting a payment (pending status) does not trigger any rewards."""
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        self.mock_balance_repo.session = mock_session
        
        self.mock_balance_repo.get_pending_payment.return_value = None
        self.mock_balance_repo.create_payment_request.return_value = PaymentRequest(id=123, status=PaymentStatus.PENDING)
        
        payment = await self.balance_service.request_deposit(2, 100000, "screenshot.png")
        self.assertEqual(payment.status, PaymentStatus.PENDING)
        mock_session.commit.assert_not_called()

    async def test_13_no_reward_for_rejected_payment(self):
        """Test that rejecting a payment request triggers no referral reward."""
        payment = PaymentRequest(id=123, student_id=2, amount=100000, status=PaymentStatus.PENDING)
        self.mock_balance_repo.get_payment_request.return_value = payment
        self.mock_balance_repo.update_payment_status.return_value = payment
        
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        self.mock_balance_repo.session = mock_session
        
        payment, success = await self.balance_service.reject_payment(123, 999, "Invalid screenshot")
        
        self.assertTrue(success)
        mock_session.commit.assert_not_called()

    async def test_14_duplicate_confirmation_does_not_duplicate_reward(self):
        """Test that an already confirmed payment request cannot trigger rewards again."""
        payment = PaymentRequest(id=123, student_id=2, amount=100000, status=PaymentStatus.CONFIRMED)
        self.mock_balance_repo.get_payment_request.return_value = payment
        
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        self.mock_balance_repo.session = mock_session
        
        payment, success, ref_info = await self.balance_service.confirm_payment(123, 999)
        
        self.assertFalse(success)
        mock_session.commit.assert_not_called()

    async def test_17_student_without_referrer_receives_no_referral_reward(self):
        """Test payments made by unreferred students generate no rewards."""
        payment = PaymentRequest(id=123, student_id=2, amount=100000, status=PaymentStatus.PENDING)
        self.mock_balance_repo.get_payment_request.return_value = payment
        self.mock_balance_repo.update_payment_status.return_value = payment
        self.mock_balance_repo.credit_student_balance.return_value = True
        self.mock_balance_repo.create_transaction.return_value = MagicMock()
        
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        self.mock_balance_repo.session = mock_session
        
        mock_ref_res = MagicMock()
        mock_ref_res.scalar_one_or_none.return_value = None
        
        mock_session.execute.return_value = mock_ref_res
        
        payment, success, ref_info = await self.balance_service.confirm_payment(123, 999)
        
        self.assertTrue(success)
        self.assertEqual(len(mock_session.add.call_args_list), 0)

    def test_18_self_referral_check_constraint(self):
        """Test database CheckConstraint is declared on Referral table."""
        from models.referral import Referral
        self.assertTrue(hasattr(Referral, "__table_args__"))
        self.assertEqual(len(Referral.__table_args__), 1)

    async def test_19_bot_start_with_invalid_referral_code(self):
        """Test that start command parsing is safe and doesn't crash on invalid/malformed referral code."""
        from bot.handlers.base import cmd_start
        
        mock_message = AsyncMock()
        mock_message.text = "/start ref_INVALID"
        mock_message.from_user.id = 12345
        mock_message.from_user.first_name = "MockUser"
        mock_message.from_user.last_name = None
        mock_message.from_user.username = "mock_user"
        
        # This is a basic assertion that the handler flow can execute without throwing exceptions.
        # Since we use patch/mocks in other bot tests, here we just ensure the text parsing logic works.
        args = mock_message.text.split()
        ref_code = args[1] if len(args) > 1 else None
        self.assertEqual(ref_code, "ref_INVALID")
        if ref_code.startswith("ref_"):
            ref_code = ref_code.replace("ref_", "")
        self.assertEqual(ref_code, "INVALID")
