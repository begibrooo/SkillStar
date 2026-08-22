import unittest
from unittest.mock import AsyncMock, MagicMock, patch
import sys

# Load mocked dependencies first
import tests
from bot.handlers.base import cmd_start, cmd_back_to_main
from bot.handlers.courses import (
    cmd_courses, 
    cmd_my_courses,
    callback_back_to_courses,
    callback_view_course,
    callback_start_course,
    callback_course_lessons,
    callback_view_lesson,
    callback_complete_lesson
)
from bot.handlers.balance import (
    cmd_balance,
    callback_back_to_balance,
    callback_tx_history
)
from bot.handlers.referral import cmd_referral
from bot.handlers.profile import cmd_profile
from bot.handlers.fallback import cmd_fallback

class TestBotHandlers(unittest.IsolatedAsyncioTestCase):
    @patch('bot.handlers.base.AsyncSessionLocal')
    @patch('bot.handlers.base.StudentRepository')
    @patch('bot.handlers.base.StudentService')
    async def test_cmd_start_keyboard(self, mock_service_cls, mock_repo_cls, mock_db_session_cls):
        """Test that `/start` command returns the main menu keyboard."""
        mock_service = mock_service_cls.return_value
        mock_student = MagicMock()
        mock_student.first_name = "Ali"
        mock_service.register_or_get_student = AsyncMock(return_value=(mock_student, True))

        mock_message = MagicMock()
        mock_message.from_user.id = 12345
        mock_message.from_user.first_name = "Ali"
        mock_message.from_user.last_name = None
        mock_message.from_user.username = None
        mock_message.answer = AsyncMock()

        await cmd_start(mock_message)

        # Check that welcome text was sent and reply_markup is specified
        mock_message.answer.assert_called_once()
        args, kwargs = mock_message.answer.call_args
        self.assertIn("Xush kelibsiz", args[0])
        self.assertIn("reply_markup", kwargs)

    @patch('bot.handlers.courses.AsyncSessionLocal')
    @patch('bot.handlers.courses.StudentRepository')
    @patch('bot.handlers.courses.CourseRepository')
    @patch('bot.handlers.courses.CourseService')
    async def test_cmd_courses(self, mock_service_cls, mock_course_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test courses command returns courses list inline keyboard."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_course = MagicMock()
        mock_course.id = 1
        mock_course.title = "C++ Basics"
        mock_course.is_free = True
        mock_course.price = 0
        mock_service.list_published_courses = AsyncMock(return_value=[mock_course])

        mock_message = MagicMock()
        mock_message.from_user.id = 12345
        mock_message.answer = AsyncMock()

        await cmd_courses(mock_message)

        mock_message.answer.assert_called_once()
        args, kwargs = mock_message.answer.call_args
        self.assertIn("C++ Basics", args[0])
        self.assertIn("reply_markup", kwargs)

    @patch('bot.handlers.courses.AsyncSessionLocal')
    @patch('bot.handlers.courses.StudentRepository')
    @patch('bot.handlers.courses.CourseRepository')
    @patch('bot.handlers.courses.CourseService')
    async def test_cmd_my_courses(self, mock_service_cls, mock_course_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test my courses command displays enrolled courses list."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_course = MagicMock()
        mock_course.id = 1
        mock_course.title = "C++ Basics"
        mock_course.is_published = True
        mock_service.get_accessible_courses = AsyncMock(return_value=[mock_course])
        mock_service.get_course_progress = AsyncMock(return_value=(1, 3))

        mock_message = MagicMock()
        mock_message.from_user.id = 12345
        mock_message.answer = AsyncMock()

        await cmd_my_courses(mock_message)

        mock_message.answer.assert_called_once()
        args, kwargs = mock_message.answer.call_args
        self.assertIn("C++ Basics", args[0])
        self.assertIn("1 / 3", args[0])

    @patch('bot.handlers.balance.AsyncSessionLocal')
    @patch('bot.handlers.balance.StudentRepository')
    @patch('bot.handlers.balance.BalanceRepository')
    @patch('bot.handlers.balance.BalanceService')
    async def test_cmd_balance(self, mock_service_cls, mock_balance_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test balance command displays current balance."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student.balance = 50000
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_service.get_pending_payment = AsyncMock(return_value=None)

        mock_message = MagicMock()
        mock_message.from_user.id = 12345
        mock_message.answer = AsyncMock()

        await cmd_balance(mock_message)

        mock_message.answer.assert_called_once()
        args, kwargs = mock_message.answer.call_args
        self.assertIn("50,000 UZS", args[0])
        self.assertIn("reply_markup", kwargs)

    @patch('bot.handlers.balance.AsyncSessionLocal')
    @patch('bot.handlers.balance.StudentRepository')
    @patch('bot.handlers.balance.BalanceRepository')
    @patch('bot.handlers.balance.BalanceService')
    async def test_callback_back_to_balance(self, mock_service_cls, mock_balance_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test returning to balance dashboard via callback."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.balance = 50000
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_service.get_pending_payment = AsyncMock(return_value=None)

        mock_callback = MagicMock()
        mock_callback.from_user.id = 12345
        mock_callback.message.edit_text = AsyncMock()
        mock_callback.answer = AsyncMock()
        mock_state = AsyncMock()

        await callback_back_to_balance(mock_callback, mock_state)

        mock_state.clear.assert_called_once()
        mock_callback.message.edit_text.assert_called_once()
        args = mock_callback.message.edit_text.call_args[0]
        self.assertIn("50,000 UZS", args[0])
        mock_callback.answer.assert_called_once()

    @patch('bot.handlers.balance.AsyncSessionLocal')
    @patch('bot.handlers.balance.StudentRepository')
    @patch('bot.handlers.balance.BalanceRepository')
    @patch('bot.handlers.balance.BalanceService')
    async def test_callback_tx_history(self, mock_service_cls, mock_balance_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test transaction history viewer via callback."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_tx = MagicMock()
        mock_tx.amount = 100000
        mock_tx.description = "Payment #1 confirmed"
        mock_service.list_transactions = AsyncMock(return_value=[mock_tx])

        mock_callback = MagicMock()
        mock_callback.from_user.id = 12345
        mock_callback.message.edit_text = AsyncMock()
        mock_callback.answer = AsyncMock()

        await callback_tx_history(mock_callback)

        mock_callback.message.edit_text.assert_called_once()
        args = mock_callback.message.edit_text.call_args[0]
        self.assertIn("100,000 UZS", args[0])
        self.assertIn("Payment #1 confirmed", args[0])
        mock_callback.answer.assert_called_once()

    @patch('bot.handlers.referral.AsyncSessionLocal')
    @patch('bot.handlers.referral.StudentRepository')
    @patch('bot.handlers.referral.ReferralRepository')
    @patch('bot.handlers.referral.ReferralService')
    async def test_cmd_referral(self, mock_service_cls, mock_ref_repo_cls, mock_student_repo_cls, mock_db_cls):
        """Test referral command shows referral statistics and link."""
        mock_student = MagicMock()
        mock_student.id = 1
        mock_student.referral_code = "REF123"
        mock_student.first_name = "Ali"
        
        mock_student_repo_cls.return_value.get_by_telegram_id = AsyncMock(return_value=mock_student)
        
        mock_service_cls.return_value.get_referral_stats = AsyncMock(return_value={
            "referral_count": 5,
            "rewards_earned": 20000,
            "referral_code": "REF123",
            "referral_link": "https://t.me/SkillStarBot?start=ref_REF123"
        })
        
        mock_message = MagicMock()
        mock_message.from_user.id = 12345
        mock_message.answer = AsyncMock()
        
        mock_bot = AsyncMock()
        mock_bot.get_me = AsyncMock(return_value=MagicMock(username="SkillStarBot"))
        mock_message.bot = mock_bot
        
        await cmd_referral(mock_message)
        
        mock_message.answer.assert_called_once()
        args, kwargs = mock_message.answer.call_args
        self.assertIn("🎁 Referal", args[0])
        self.assertIn("https://t.me/SkillStarBot?start=ref_REF123", args[0])
        self.assertIn("Taklif qilinganlar:\n5", args[0])
        self.assertIn("Topilgan mukofot:\n20,000 UZS", args[0])


    @patch('bot.handlers.profile.AsyncSessionLocal')
    @patch('bot.handlers.profile.StudentRepository')
    async def test_cmd_profile_with_username(self, mock_repo_cls, mock_db_session_cls):
        """Test profile display when student has a username."""
        mock_repo = mock_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 777
        mock_student.first_name = "Ali"
        mock_student.username = "ali_dev"
        mock_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_message = MagicMock()
        mock_message.from_user.id = 12345
        mock_message.from_user.first_name = "Ali"
        mock_message.answer = AsyncMock()

        await cmd_profile(mock_message)

        mock_message.answer.assert_called_once()
        args = mock_message.answer.call_args[0]
        self.assertIn("SkillStar ID: 777", args[0])
        self.assertIn("Username: @ali_dev", args[0])

    @patch('bot.handlers.profile.AsyncSessionLocal')
    @patch('bot.handlers.profile.StudentRepository')
    async def test_cmd_profile_missing_username(self, mock_repo_cls, mock_db_session_cls):
        """Test profile display handles missing username gracefully without error."""
        mock_repo = mock_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 777
        mock_student.first_name = "Ali"
        mock_student.username = None  # Missing username
        mock_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_message = MagicMock()
        mock_message.from_user.id = 12345
        mock_message.from_user.first_name = "Ali"
        mock_message.answer = AsyncMock()

        await cmd_profile(mock_message)

        mock_message.answer.assert_called_once()
        args = mock_message.answer.call_args[0]
        self.assertIn("SkillStar ID: 777", args[0])
        self.assertIn("Username: Not set", args[0])

    async def test_cmd_fallback(self):
        """Test fallback handler responds to unknown inputs safely."""
        mock_message = MagicMock()
        mock_message.answer = AsyncMock()

        await cmd_fallback(mock_message)

        mock_message.answer.assert_called_once()
        args, kwargs = mock_message.answer.call_args
        self.assertIn("Men bu buyruqni tushunmadim", args[0])
        self.assertIn("reply_markup", kwargs)

    @patch('bot.handlers.base.AsyncSessionLocal')
    @patch('bot.handlers.base.StudentRepository')
    @patch('bot.handlers.base.CourseRepository')
    @patch('bot.handlers.base.CourseService')
    async def test_cmd_back_to_main(self, mock_service_cls, mock_course_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test back navigation shows main menu."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student.first_name = "Ali"
        mock_student.telegram_id = 12345
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_service.repository.get_student_enrollments = AsyncMock(return_value=[])
        mock_service.get_continue_learning_target = AsyncMock(return_value=None)

        mock_message = MagicMock()
        mock_message.from_user.id = 12345
        mock_message.answer = AsyncMock()

        await cmd_back_to_main(mock_message)

        mock_message.answer.assert_called_once()
        args, kwargs = mock_message.answer.call_args
        self.assertIn("SkillStar", args[0])
        self.assertIn("reply_markup", kwargs)

    @patch('bot.handlers.courses.AsyncSessionLocal')
    @patch('bot.handlers.courses.StudentRepository')
    @patch('bot.handlers.courses.CourseRepository')
    @patch('bot.handlers.courses.CourseService')
    async def test_callback_back_to_courses(self, mock_service_cls, mock_course_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test returning to courses list via callback."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_course = MagicMock()
        mock_course.id = 1
        mock_course.title = "C++ Basics"
        mock_course.is_free = True
        mock_course.price = 0
        mock_service.list_published_courses = AsyncMock(return_value=[mock_course])

        mock_callback = MagicMock()
        mock_callback.from_user.id = 12345
        mock_callback.message.edit_text = AsyncMock()
        mock_callback.answer = AsyncMock()

        await callback_back_to_courses(mock_callback)

        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("C++ Basics", args[0])
        mock_callback.answer.assert_called_once()

    @patch('bot.handlers.courses.AsyncSessionLocal')
    @patch('bot.handlers.courses.StudentRepository')
    @patch('bot.handlers.courses.CourseRepository')
    @patch('bot.handlers.courses.CourseService')
    async def test_callback_view_course(self, mock_service_cls, mock_course_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test viewing course details via callback."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_course = MagicMock()
        mock_course.id = 1
        mock_course.title = "C++ Basics"
        mock_course.description = "Learn C++"
        mock_course.is_free = True
        mock_course.price = 0
        mock_service.get_course_details = AsyncMock(return_value=mock_course)
        mock_service.list_lessons = AsyncMock(return_value=[])
        mock_service.verify_course_access = AsyncMock(return_value=True)
        mock_service.get_course_progress = AsyncMock(return_value=(0, 0))

        mock_callback = MagicMock()
        mock_callback.data = "view_course_1"
        mock_callback.from_user.id = 12345
        mock_callback.message.edit_text = AsyncMock()
        mock_callback.answer = AsyncMock()

        await callback_view_course(mock_callback)

        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("C++ Basics", args[0])
        self.assertIn("Learn C++", args[0])
        mock_callback.answer.assert_called_once()

    @patch('bot.handlers.courses.AsyncSessionLocal')
    @patch('bot.handlers.courses.StudentRepository')
    @patch('bot.handlers.courses.CourseRepository')
    @patch('bot.handlers.courses.CourseService')
    async def test_callback_start_course(self, mock_service_cls, mock_course_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test self-enrolling in free course via callback."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_course = MagicMock()
        mock_course.id = 1
        mock_course.title = "C++ Basics"
        mock_course.description = "Learn C++"
        mock_course.is_free = True
        mock_course.price = 0
        mock_service.get_course_details = AsyncMock(return_value=mock_course)
        mock_service.enroll_student_free = AsyncMock()
        mock_service.verify_course_access = AsyncMock(return_value=True)
        mock_service.get_course_progress = AsyncMock(return_value=(0, 0))
        mock_service.list_lessons = AsyncMock(return_value=[])

        mock_callback = MagicMock()
        mock_callback.data = "start_course_1"
        mock_callback.from_user.id = 12345
        mock_callback.message.edit_text = AsyncMock()
        mock_callback.answer = AsyncMock()

        await callback_start_course(mock_callback)

        mock_service.enroll_student_free.assert_called_once_with(123, 1)
        mock_callback.answer.assert_called_once()

    @patch('bot.handlers.courses.AsyncSessionLocal')
    @patch('bot.handlers.courses.StudentRepository')
    @patch('bot.handlers.courses.CourseRepository')
    @patch('bot.handlers.courses.CourseService')
    async def test_callback_course_lessons(self, mock_service_cls, mock_course_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test viewing course lessons list via callback."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_course = MagicMock()
        mock_course.id = 1
        mock_course.title = "C++ Basics"
        mock_service.get_course_details = AsyncMock(return_value=mock_course)
        mock_service.verify_course_access = AsyncMock(return_value=True)
        
        mock_lesson = MagicMock()
        mock_lesson.id = 10
        mock_lesson.title = "Intro"
        mock_service.list_lessons = AsyncMock(return_value=[mock_lesson])

        mock_callback = MagicMock()
        mock_callback.data = "course_lessons_1"
        mock_callback.from_user.id = 12345
        mock_callback.message.edit_text = AsyncMock()
        mock_callback.answer = AsyncMock()

        await callback_course_lessons(mock_callback)

        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("Intro", args[0])
        mock_callback.answer.assert_called_once()

    @patch('bot.handlers.courses.AsyncSessionLocal')
    @patch('bot.handlers.courses.StudentRepository')
    @patch('bot.handlers.courses.CourseRepository')
    @patch('bot.handlers.courses.CourseService')
    async def test_callback_view_lesson(self, mock_service_cls, mock_course_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test viewing lesson details via callback."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_lesson = MagicMock()
        mock_lesson.id = 10
        mock_lesson.course_id = 1
        mock_lesson.title = "Intro"
        mock_lesson.lesson_order = 1
        mock_lesson.content_ref = "Welcome to C++"
        mock_service.get_lesson = AsyncMock(return_value=mock_lesson)
        
        mock_course = MagicMock()
        mock_course.id = 1
        mock_course.is_free = True
        mock_service.get_course_details = AsyncMock(return_value=mock_course)
        mock_service.list_lessons = AsyncMock(return_value=[mock_lesson])
        mock_service.verify_course_access = AsyncMock(return_value=True)
        mock_service.is_lesson_completed = AsyncMock(return_value=False)

        mock_callback = MagicMock()
        mock_callback.data = "lesson_10"
        mock_callback.from_user.id = 12345
        mock_callback.message.edit_text = AsyncMock()
        mock_callback.answer = AsyncMock()

        await callback_view_lesson(mock_callback)

        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("Welcome to C++", args[0])
        mock_callback.answer.assert_called_once()

    @patch('bot.handlers.courses.AsyncSessionLocal')
    @patch('bot.handlers.courses.StudentRepository')
    @patch('bot.handlers.courses.CourseRepository')
    @patch('bot.handlers.courses.CourseService')
    async def test_callback_complete_lesson(self, mock_service_cls, mock_course_repo_cls, mock_student_repo_cls, mock_db_session_cls):
        """Test marking a lesson as completed via callback."""
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student = MagicMock()
        mock_student.id = 123
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=mock_student)

        mock_service = mock_service_cls.return_value
        mock_lesson = MagicMock()
        mock_lesson.id = 10
        mock_lesson.course_id = 1
        mock_lesson.title = "Intro"
        mock_lesson.lesson_order = 1
        mock_lesson.content_ref = "Welcome to C++"
        mock_service.get_lesson = AsyncMock(return_value=mock_lesson)
        
        mock_course = MagicMock()
        mock_course.id = 1
        mock_service.get_course_details = AsyncMock(return_value=mock_course)
        mock_service.list_lessons = AsyncMock(return_value=[mock_lesson])
        mock_service.get_course_progress = AsyncMock(return_value=(1, 1)) # All completed
        mock_service.complete_lesson = AsyncMock()

        mock_callback = MagicMock()
        mock_callback.data = "complete_lesson_1_10"
        mock_callback.from_user.id = 12345
        mock_callback.message.edit_text = AsyncMock()
        mock_callback.answer = AsyncMock()

        await callback_complete_lesson(mock_callback)

        mock_service.complete_lesson.assert_called_once_with(123, 1, 10)
        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("🎉 Kursni yakunladingiz!", args[0])
        mock_callback.answer.assert_called_once()
