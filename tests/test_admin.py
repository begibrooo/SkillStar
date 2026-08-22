import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

import tests
from models.student import Student, UserRole
from models.course import Course
from models.lesson import Lesson
from models.payment import PaymentRequest, PaymentStatus
from models.transaction import BalanceTransaction, TransactionType
from models.enrollment import Enrollment
from models.referral import Referral
from services.admin import AdminService
from bot.handlers.admin import (
    cmd_admin_panel,
    cb_admin_menu,
    cb_admin_students,
    cb_admin_student_view,
    cb_admin_courses,
    cb_admin_course_view,
    cb_admin_course_toggle,
    cb_admin_lessons,
    cb_admin_payments,
    cb_admin_payment_view,
    cb_admin_payment_action,
    cb_admin_stats
)

class TestAdminPanel(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from aiogram import types
        if hasattr(types.InlineKeyboardButton, "reset_mock"):
            types.InlineKeyboardButton.reset_mock()
        if hasattr(types.InlineKeyboardMarkup, "reset_mock"):
            types.InlineKeyboardMarkup.reset_mock()
        self.mock_session = AsyncMock()
        self.mock_session.add = MagicMock()
        self.mock_session.commit = AsyncMock()
        self.mock_session.refresh = AsyncMock()
        self.admin_service = AdminService(self.mock_session)

    async def test_1_student_role_cannot_access_admin_functions(self):
        """Test that a user with STUDENT role is denied admin access."""
        from bot.handlers.admin import verify_admin
        
        student = Student(id=1, telegram_id=123, role=UserRole.STUDENT)
        
        with patch("bot.handlers.admin.AsyncSessionLocal") as mock_db, \
             patch("bot.handlers.admin.StudentRepository") as mock_repo_cls:
            
            mock_session = AsyncMock()
            mock_db.return_value.__aenter__.return_value = mock_session
            
            mock_repo = mock_repo_cls.return_value
            mock_repo.get_by_telegram_id = AsyncMock(return_value=student)
            
            mock_message = AsyncMock()
            mock_message.from_user.id = 123
            if hasattr(mock_message, "message"):
                del mock_message.message
            
            is_allowed = await verify_admin(mock_message)
            self.assertFalse(is_allowed)
            mock_message.answer.assert_called_once_with("❌ Sizda bu amalni bajarish uchun ruxsat yo‘q.")

    async def test_2_admin_role_can_access_admin_functions(self):
        """Test that a user with ADMIN role is allowed admin access."""
        from bot.handlers.admin import verify_admin
        
        student = Student(id=1, telegram_id=999, role=UserRole.ADMIN)
        
        with patch("bot.handlers.admin.AsyncSessionLocal") as mock_db, \
             patch("bot.handlers.admin.StudentRepository") as mock_repo_cls:
            
            mock_session = AsyncMock()
            mock_db.return_value.__aenter__.return_value = mock_session
            
            mock_repo = mock_repo_cls.return_value
            mock_repo.get_by_telegram_id = AsyncMock(return_value=student)
            
            mock_message = AsyncMock()
            mock_message.from_user.id = 999
            if hasattr(mock_message, "message"):
                del mock_message.message
            
            is_allowed = await verify_admin(mock_message)
            self.assertTrue(is_allowed)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.AdminService")
    async def test_3_admin_menu_appears_correctly(self, mock_admin_service_cls, mock_db, mock_verify):
        """Test that the admin panel command displays the correct panel buttons."""
        mock_verify.return_value = True
        mock_service = mock_admin_service_cls.return_value
        mock_service.get_dashboard_stats = AsyncMock(return_value={
            "students": 10,
            "courses": 5,
            "pending_payments": 2,
            "today_deposits_sum": 150000,
            "active_students": 3
        })
        
        mock_message = AsyncMock()
        mock_message.from_user.id = 999
        
        await cmd_admin_panel(mock_message)
        
        mock_message.answer.assert_called_once()
        args, kwargs = mock_message.answer.call_args
        self.assertIn("🛠 Admin panel", args[0])
        self.assertIn("reply_markup", kwargs)
        
        from aiogram import types
        buttons = [call[1].get("text") for call in types.InlineKeyboardButton.call_args_list if call[1] and "text" in call[1]]
        self.assertIn("👥 O‘quvchilar", buttons)
        self.assertIn("📚 Kurslar", buttons)
        self.assertIn("💳 To‘lovlar", buttons)
        self.assertIn("📊 Statistika", buttons)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.AdminService")
    async def test_4_student_listing_works(self, mock_admin_service_cls, mock_db, mock_verify):
        """Test that student list view shows count and lists students."""
        mock_verify.return_value = True
        
        student1 = Student(id=1, telegram_id=123, first_name="Ali", username="ali_dev")
        student2 = Student(id=2, telegram_id=456, first_name="Vali", username=None)
        
        mock_service = mock_admin_service_cls.return_value
        mock_service.list_students = AsyncMock(return_value=[student1, student2])
        mock_service.get_statistics = AsyncMock(return_value={"students": 2})
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.message.edit_text = AsyncMock()
        
        await cb_admin_students(mock_callback)
        
        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("Jami o‘quvchilar soni: 2", args[0])
        
        from aiogram import types
        buttons = [call[1].get("text") for call in types.InlineKeyboardButton.call_args_list if call[1] and "text" in call[1]]
        self.assertIn("[1] Ali (@ali_dev)", buttons)
        self.assertIn("[2] Vali", buttons)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.AdminService")
    async def test_5_student_details_work(self, mock_admin_service_cls, mock_db, mock_verify):
        """Test student detail view displays profile metadata, courses, and referral counts."""
        mock_verify.return_value = True
        
        student = Student(
            id=10, 
            telegram_id=777, 
            first_name="Jasur", 
            last_name="Dev", 
            username="jasur_dev", 
            balance=150000, 
            role=UserRole.STUDENT, 
            status="ACTIVE", 
            created_at=datetime(2026, 8, 22, 10, 0)
        )
        
        mock_service = mock_admin_service_cls.return_value
        mock_service.get_student_detail = AsyncMock(return_value={
            "student": student,
            "courses_count": 3,
            "referrals_count": 5
        })
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.data = "admin_stud_view:10"
        mock_callback.message.edit_text = AsyncMock()
        
        await cb_admin_student_view(mock_callback)
        
        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("ID: 10", args[0])
        self.assertIn("Telegram ID: 777", args[0])
        self.assertIn("Username: @jasur_dev", args[0])
        self.assertIn("Ism: Jasur Dev", args[0])
        self.assertIn("Balans: 150,000 UZS", args[0])
        self.assertIn("Kurslar soni: 3", args[0])
        self.assertIn("Taklif qilinganlar soni: 5", args[0])

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.AdminService")
    async def test_6_course_listing_works(self, mock_admin_service_cls, mock_db, mock_verify):
        """Test that course management list view shows all courses and status."""
        mock_verify.return_value = True
        
        course1 = Course(id=1, title="C++ Basics", is_published=True)
        course2 = Course(id=2, title="Advanced Python", is_published=False)
        
        mock_service = mock_admin_service_cls.return_value
        mock_service.list_courses = AsyncMock(return_value=[course1, course2])
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.message.edit_text = AsyncMock()
        
        await cb_admin_courses(mock_callback)
        
        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        from aiogram import types
        buttons = [call[1].get("text") for call in types.InlineKeyboardButton.call_args_list if call[1] and "text" in call[1]]
        self.assertIn("⚙️ Boshqarish: C++ Basics", buttons)
        self.assertIn("⚙️ Boshqarish: Advanced Python", buttons)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.AdminService")
    async def test_7_course_publish_unpublish_works(self, mock_admin_service_cls, mock_db, mock_verify):
        """Test toggling course publication status."""
        mock_verify.return_value = True
        
        course = Course(id=5, title="Go Basics", price=100000, is_published=False)
        lesson1 = Lesson(id=1, title="Intro to Go", lesson_order=1)
        
        mock_service = mock_admin_service_cls.return_value
        mock_service.get_course_detail = AsyncMock(return_value={"course": course, "lessons": [lesson1]})
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.data = "admin_course_view:5"
        mock_callback.message.edit_text = AsyncMock()
        
        await cb_admin_course_view(mock_callback)
        
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("Holati: Nofaol", args[0])
        from aiogram import types
        buttons = [call[1].get("text") for call in types.InlineKeyboardButton.call_args_list if call[1] and "text" in call[1]]
        self.assertIn("📢 Faollashtirish", buttons)
        
        types.InlineKeyboardButton.reset_mock()
        
        course.is_published = True
        mock_service.toggle_course_status = AsyncMock(return_value=course)
        
        mock_callback.data = "admin_course_toggle:5"
        mock_callback.message.edit_text.reset_mock()
        
        await cb_admin_course_toggle(mock_callback)
        
        mock_service.toggle_course_status.assert_called_once_with(5)
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("Holati: Faol", args[0])
        buttons = [call[1].get("text") for call in types.InlineKeyboardButton.call_args_list if call[1] and "text" in call[1]]
        self.assertIn("🔒 Nofaol qilish", buttons)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.AdminService")
    @patch("bot.handlers.admin.StudentRepository")
    async def test_8_payment_listing_works(self, mock_student_repo_cls, mock_admin_service_cls, mock_db, mock_verify):
        """Test displaying payment request stats and pending payments listing."""
        mock_verify.return_value = True
        
        payment1 = PaymentRequest(id=101, student_id=1, amount=100000, status=PaymentStatus.PENDING)
        student1 = Student(id=1, first_name="Ali", username="ali_dev")
        
        mock_service = mock_admin_service_cls.return_value
        mock_service.get_payment_stats = AsyncMock(return_value={"pending": 1, "confirmed": 10, "rejected": 2})
        mock_service.list_pending_payments = AsyncMock(return_value=[payment1])
        
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student_repo.get_student = AsyncMock(return_value=student1)
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.message.edit_text = AsyncMock()
        
        await cb_admin_payments(mock_callback)
        
        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("⏳ Kutilmoqda: 1", args[0])
        
        from aiogram import types
        buttons = [call[1].get("text") for call in types.InlineKeyboardButton.call_args_list if call[1] and "text" in call[1]]
        self.assertIn("⏳ Kutilayotganlar", buttons)
        self.assertIn("📜 Tarix", buttons)
        
        # Test cb_admin_pay_list_pending
        types.InlineKeyboardButton.reset_mock()
        mock_callback.message.edit_text.reset_mock()
        mock_callback.data = "admin_pay_list_pending:1"
        
        from bot.handlers.admin import cb_admin_pay_list_pending
        await cb_admin_pay_list_pending(mock_callback)
        
        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("100,000 UZS", args[0])
        
        buttons_pending = [call[1].get("text") for call in types.InlineKeyboardButton.call_args_list if call[1] and "text" in call[1]]
        self.assertIn("👁 Ko'rish #101", buttons_pending)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.BalanceRepository")
    async def test_9_payment_details_work(self, mock_balance_repo_cls, mock_db, mock_verify):
        """Test viewing detailed request page for a payment."""
        mock_verify.return_value = True
        
        payment = PaymentRequest(
            id=101, 
            student_id=1, 
            amount=100000, 
            status=PaymentStatus.PENDING, 
            screenshot_ref="ref_abc", 
            created_at=datetime(2026, 8, 22, 11, 0)
        )
        student = Student(id=1, first_name="Ali", username="ali_dev")
        
        mock_repo = mock_balance_repo_cls.return_value
        mock_repo.get_payment_request = AsyncMock(return_value=payment)
        mock_repo.get_student = AsyncMock(return_value=student)
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.data = "admin_pay_view:101"
        mock_callback.message.edit_text = AsyncMock()
        
        await cb_admin_payment_view(mock_callback)
        
        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("To‘lov #101", args[0])
        self.assertIn("O‘quvchi: @ali_dev", args[0])
        self.assertIn("Summa: 100,000 UZS", args[0])
        self.assertIn("Skrinshot/Fayl: ref_abc", args[0])
        
        from aiogram import types
        buttons = [call[1].get("text") for call in types.InlineKeyboardButton.call_args_list if call[1] and "text" in call[1]]
        self.assertIn("✅ Tasdiqlash", buttons)
        self.assertIn("❌ Rad etish", buttons)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.BalanceRepository")
    @patch("bot.handlers.admin.BalanceService")
    async def test_10_existing_payment_confirmation_still_works(self, mock_balance_service_cls, mock_balance_repo_cls, mock_db, mock_verify):
        """Test that the admin panel can confirm a payment via BalanceService."""
        mock_verify.return_value = True
        
        payment = PaymentRequest(id=101, student_id=1, amount=100000, status=PaymentStatus.CONFIRMED, screenshot_ref="ref_abc")
        student = Student(id=1, first_name="Ali", username="ali_dev")
        
        mock_repo = mock_balance_repo_cls.return_value
        mock_repo.get_payment_request = AsyncMock(return_value=payment)
        mock_repo.get_student = AsyncMock(return_value=student)
        
        mock_service = mock_balance_service_cls.return_value
        mock_service.confirm_payment = AsyncMock(return_value=(payment, True, None))
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.data = "admin_pay_action:confirm:101"
        mock_callback.message.edit_text = AsyncMock()
        
        await cb_admin_payment_action(mock_callback)
        
        mock_service.confirm_payment.assert_called_once_with(101, 999)
        from unittest.mock import call
        self.assertIn(call("To‘lov muvaffaqiyatli tasdiqlandi!"), mock_callback.answer.call_args_list)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.BalanceRepository")
    @patch("bot.handlers.admin.BalanceService")
    async def test_11_existing_payment_rejection_still_works(self, mock_balance_service_cls, mock_balance_repo_cls, mock_db, mock_verify):
        """Test that the admin panel can reject a payment via BalanceService."""
        mock_verify.return_value = True
        
        payment = PaymentRequest(id=101, student_id=1, amount=100000, status=PaymentStatus.REJECTED, screenshot_ref="ref_abc")
        student = Student(id=1, first_name="Ali", username="ali_dev")
        
        mock_repo = mock_balance_repo_cls.return_value
        mock_repo.get_payment_request = AsyncMock(return_value=payment)
        mock_repo.get_student = AsyncMock(return_value=student)
        
        mock_service = mock_balance_service_cls.return_value
        mock_service.reject_payment = AsyncMock(return_value=(payment, True))
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.data = "admin_pay_action:reject:101"
        mock_callback.message.edit_text = AsyncMock()
        
        await cb_admin_payment_action(mock_callback)
        
        mock_service.reject_payment.assert_called_once_with(101, 999, "Rejected by administrator.")
        from unittest.mock import call
        self.assertIn(call("To‘lov muvaffaqiyatli rad etildi!"), mock_callback.answer.call_args_list)

    async def test_12_statistics_returns_real_values(self):
        """Test service calculations collect stats from real database queries."""
        mock_res_students = MagicMock()
        mock_res_students.scalar.return_value = 50
        
        mock_res_courses = MagicMock()
        mock_res_courses.scalar.return_value = 8
        
        mock_res_enrollments = MagicMock()
        mock_res_enrollments.scalar.return_value = 120
        
        mock_res_payments = MagicMock()
        mock_res_payments.scalar.return_value = 45
        
        mock_res_deposits = MagicMock()
        mock_res_deposits.scalar.return_value = 4500000
        
        mock_res_purchases = MagicMock()
        mock_res_purchases.scalar.return_value = 35
        
        mock_res_rewards = MagicMock()
        mock_res_rewards.scalar.return_value = 150000

        mock_res_monthly_students = MagicMock()
        mock_res_monthly_students.scalar.return_value = 10

        mock_res_monthly_active = MagicMock()
        mock_res_monthly_active.scalar.return_value = 25
        
        self.mock_session.execute.side_effect = [
            mock_res_students, mock_res_courses, mock_res_enrollments,
            mock_res_monthly_students,
            mock_res_monthly_active,
            mock_res_payments, mock_res_deposits, mock_res_purchases, mock_res_rewards
        ]
        
        stats = await self.admin_service.get_statistics()
        
        self.assertEqual(stats["students"], 50)
        self.assertEqual(stats["monthly_students"], 10)
        self.assertEqual(stats["monthly_active"], 25)
        self.assertEqual(stats["courses"], 8)
        self.assertEqual(stats["enrollments"], 120)
        self.assertEqual(stats["confirmed_payments"], 45)
        self.assertEqual(stats["total_deposits"], 4500000)
        self.assertEqual(stats["course_purchases"], 35)
        self.assertEqual(stats["referral_rewards"], 150000)

    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.StudentRepository")
    async def test_13_unauthorized_callbacks_are_rejected(self, mock_repo_cls, mock_db):
        """Test verify_admin returns False for non-admin callback event."""
        student = Student(id=1, telegram_id=123, role=UserRole.STUDENT)
        
        mock_session = AsyncMock()
        mock_db.return_value.__aenter__.return_value = mock_session
        
        mock_repo = mock_repo_cls.return_value
        mock_repo.get_by_telegram_id = AsyncMock(return_value=student)
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 123
        mock_callback.answer = AsyncMock()
        
        from bot.handlers.admin import verify_admin
        is_allowed = await verify_admin(mock_callback)
        
        self.assertFalse(is_allowed)
        mock_callback.answer.assert_called_once_with("❌ Sizda bu amalni bajarish uchun ruxsat yo‘q.", show_alert=True)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.AdminService")
    async def test_14_missing_resources_are_handled_safely(self, mock_admin_service_cls, mock_db, mock_verify):
        """Test accessing missing student, course or lesson does not crash and answers warning alert."""
        mock_verify.return_value = True
        
        mock_service = mock_admin_service_cls.return_value
        mock_service.get_student_detail = AsyncMock(return_value=None)
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.data = "admin_stud_view:9999"
        mock_callback.answer = AsyncMock()
        
        await cb_admin_student_view(mock_callback)
        
        mock_callback.answer.assert_called_once_with("❌ O‘quvchi topilmadi.", show_alert=True)

    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.AdminService")
    async def test_15_broadcast_flow(self, mock_admin_service_cls, mock_db, mock_verify):
        """Test the full broadcast callback and message flow."""
        mock_verify.return_value = True
        
        # Test callback starts the flow
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.message = AsyncMock()
        mock_callback.answer = AsyncMock()
        
        mock_state = AsyncMock()
        
        from bot.handlers.admin import cb_admin_broadcast, process_admin_broadcast, AdminStates
        
        await cb_admin_broadcast(mock_callback, mock_state)
        
        mock_state.set_state.assert_called_once_with(AdminStates.broadcast_message)
        mock_callback.message.answer.assert_called_once()
        mock_callback.answer.assert_called_once()
        
        # Test cancel message
        mock_message_cancel = AsyncMock()
        mock_message_cancel.text = "❌ Bekor qilish"
        mock_message_cancel.answer = AsyncMock()
        
        mock_state.reset_mock()
        await process_admin_broadcast(mock_message_cancel, mock_state)
        mock_state.clear.assert_called_once()
        self.assertEqual(mock_message_cancel.answer.call_count, 2)
        
        # Test actual broadcast message sending
        mock_service = mock_admin_service_cls.return_value
        mock_service.get_all_student_telegram_ids = AsyncMock(return_value=[111, 222])
        
        mock_message_send = AsyncMock()
        mock_message_send.text = "Hello everyone!"
        mock_message_send.answer = AsyncMock()
        mock_message_send.copy_to = AsyncMock()
        
        mock_state.reset_mock()
        await process_admin_broadcast(mock_message_send, mock_state)
        
        mock_state.clear.assert_called_once()
        self.assertEqual(mock_message_send.copy_to.call_count, 2)
        mock_message_send.copy_to.assert_any_call(chat_id=111)
        mock_message_send.copy_to.assert_any_call(chat_id=222)

