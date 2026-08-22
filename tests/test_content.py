import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest

import sys
# Ensure mocked aiogram/sqlalchemy is imported via test runner setup
import tests
from models.student import Student, UserRole
from models.course import Course
from models.lesson import Lesson
from models.content import ContentReference, ContentType
from services.content import ContentService, ContentAvailability
from bot.handlers.courses import callback_view_lesson, callback_complete_lesson
from bot.handlers.admin import cb_admin_lessons, cb_admin_lesson_view

class TestContentSystem(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.mock_session = AsyncMock()
        self.content_service = ContentService(self.mock_session)

    # 1. Text lesson content & 2. Telegram content reference creation
    async def test_1_create_content_references(self):
        """Test creating and retrieving content references of different types."""
        # A. Text content
        text_data = {
            "content_type": "TEXT",
            "text_content": "This is a text lesson content."
        }
        self.mock_session.refresh = AsyncMock()
        
        # Test creation service
        with patch.object(self.mock_session, "add") as mock_add:
            content = await self.content_service.create_content_reference(text_data)
            self.assertEqual(content.content_type, ContentType.TEXT)
            self.assertEqual(content.text_content, "This is a text lesson content.")
            mock_add.assert_called_once()

        # B. Telegram content reference
        tg_data = {
            "content_type": "TELEGRAM",
            "tg_chat_id": "-100123456789",
            "tg_message_id": 99,
            "caption": "Optional title"
        }
        with patch.object(self.mock_session, "add") as mock_add:
            content = await self.content_service.create_content_reference(tg_data)
            self.assertEqual(content.content_type, ContentType.TELEGRAM)
            self.assertEqual(content.tg_chat_id, "-100123456789")
            self.assertEqual(content.tg_message_id, 99)
            self.assertEqual(content.caption, "Optional title")

    # 3. Content type validation
    def test_2_content_types_exist(self):
        """Verify the allowed ContentType enum values."""
        self.assertIn("TEXT", ContentType.__members__)
        self.assertIn("TELEGRAM", ContentType.__members__)
        self.assertIn("FILE", ContentType.__members__)
        self.assertIn("VIDEO", ContentType.__members__)
        self.assertIn("IMAGE", ContentType.__members__)
        self.assertIn("EXTERNAL", ContentType.__members__)

    # 4. Content availability check & 5. Missing content handling
    async def test_3_determine_availability_states(self):
        """Test determine_availability for missing, text, external and media references."""
        # Scenario A: No content reference ID on lesson -> NOT_CONFIGURED
        lesson = Lesson(id=1, course_id=1, title="No ref", content_reference_id=None)
        mock_bot = MagicMock()
        
        status = await self.content_service.determine_availability(lesson, mock_bot)
        self.assertEqual(status, ContentAvailability.NOT_CONFIGURED)

        # Scenario B: Content reference ID points to non-existing ContentReference -> NOT_CONFIGURED
        lesson_missing_ref = Lesson(id=2, course_id=1, title="Missing ref", content_reference_id=999)
        self.mock_session.get = AsyncMock(return_value=None)
        
        status = await self.content_service.determine_availability(lesson_missing_ref, mock_bot)
        self.assertEqual(status, ContentAvailability.NOT_CONFIGURED)

        # Scenario C: Text reference with valid text -> AVAILABLE
        text_ref = ContentReference(id=10, content_type=ContentType.TEXT, text_content="Hello")
        lesson_text = Lesson(id=3, course_id=1, title="Text Lesson", content_reference_id=10)
        self.mock_session.get = AsyncMock(return_value=text_ref)
        
        status = await self.content_service.determine_availability(lesson_text, mock_bot)
        self.assertEqual(status, ContentAvailability.AVAILABLE)

        # Scenario D: Text reference with empty text -> NOT_CONFIGURED
        text_empty_ref = ContentReference(id=11, content_type=ContentType.TEXT, text_content=None)
        lesson_text_empty = Lesson(id=4, course_id=1, title="Empty Text", content_reference_id=11)
        self.mock_session.get = AsyncMock(return_value=text_empty_ref)
        
        status = await self.content_service.determine_availability(lesson_text_empty, mock_bot)
        self.assertEqual(status, ContentAvailability.NOT_CONFIGURED)

    # 6. Invalid Telegram reference handling
    async def test_4_invalid_telegram_reference_handling(self):
        """Test that if the bot cannot access the chat or message, it returns UNAVAILABLE."""
        tg_ref = ContentReference(id=20, content_type=ContentType.TELEGRAM, tg_chat_id="-999", tg_message_id=123)
        lesson = Lesson(id=5, course_id=1, title="TG Lesson", content_reference_id=20)
        
        self.mock_session.get = AsyncMock(return_value=tg_ref)
        
        # Mock bot get_chat throwing TelegramAPIError
        mock_bot = AsyncMock()
        
        # Create a mock exception with args to prevent TypeError in standard mock traceback
        class MockTelegramAPIError(TelegramAPIError):
            def __init__(self, *args, **kwargs):
                pass

        mock_bot.get_chat.side_effect = MockTelegramAPIError()
        
        status = await self.content_service.determine_availability(lesson, mock_bot)
        self.assertEqual(status, ContentAvailability.UNAVAILABLE)

    # 7. Unauthorized content access handling
    @patch("bot.handlers.courses.AsyncSessionLocal")
    @patch("bot.handlers.courses.CourseRepository")
    @patch("bot.handlers.courses.StudentRepository")
    @patch("bot.handlers.courses.CourseService")
    async def test_5_unauthorized_content_access_handling(self, mock_course_service_cls, mock_student_repo_cls, mock_course_repo_cls, mock_db):
        """Test that unauthorized students see a purchase warning instead of educational content."""
        mock_session = AsyncMock()
        mock_db.return_value.__aenter__.return_value = mock_session
        
        course = Course(id=1, title="Paid Course", is_free=False, price=150000)
        lesson = Lesson(id=10, course_id=1, title="Lesson 1", content_ref="Original Content Text", content_reference_id=None, lesson_order=1)
        
        mock_service = mock_course_service_cls.return_value
        mock_service.get_lesson = AsyncMock(return_value=lesson)
        mock_service.get_course_details = AsyncMock(return_value=course)
        mock_service.list_lessons = AsyncMock(return_value=[lesson])
        mock_service.verify_course_access = AsyncMock(return_value=False) # Unauthorized!
        mock_service.is_lesson_completed = AsyncMock(return_value=False)
        
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=Student(id=5, telegram_id=123))
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 123
        mock_callback.data = "lesson_10"
        mock_callback.message.edit_text = AsyncMock()
        
        await callback_view_lesson(mock_callback)
        
        # Verify message text displays the purchase restriction
        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("🔒 Ushbu darsdan foydalanish uchun kursni sotib olishingiz kerak.", args[0])

    # 8. Lesson viewer behavior for different content types & 10. Student does not see internal Telegram IDs
    @patch("bot.handlers.courses.AsyncSessionLocal")
    @patch("bot.handlers.courses.CourseRepository")
    @patch("bot.handlers.courses.StudentRepository")
    @patch("bot.handlers.courses.CourseService")
    @patch("services.content.ContentService")
    async def test_6_lesson_viewer_media_placeholders_and_telegram(self, mock_content_service_cls, mock_course_service_cls, mock_student_repo_cls, mock_course_repo_cls, mock_db):
        """Test that students see placeholders for media types and get direct copy_messages for Telegram content without seeing raw chat/message IDs."""
        mock_session = AsyncMock()
        mock_db.return_value.__aenter__.return_value = mock_session
        
        course = Course(id=1, title="Free Course", is_free=True, price=0)
        lesson_video = Lesson(id=11, course_id=1, title="Video Lesson", content_reference_id=101, lesson_order=1)
        lesson_tg = Lesson(id=12, course_id=1, title="TG Lesson", content_reference_id=102, lesson_order=2)
        
        mock_student_repo = mock_student_repo_cls.return_value
        mock_student_repo.get_by_telegram_id = AsyncMock(return_value=Student(id=5, telegram_id=123))
        
        mock_service = mock_course_service_cls.return_value
        mock_service.get_course_details = AsyncMock(return_value=course)
        mock_service.verify_course_access = AsyncMock(return_value=True)
        mock_service.is_lesson_completed = AsyncMock(return_value=False)
        
        mock_content_service = mock_content_service_cls.return_value
        
        # Scenario A: Video Content Type
        mock_service.get_lesson = AsyncMock(return_value=lesson_video)
        mock_service.list_lessons = AsyncMock(return_value=[lesson_video, lesson_tg])
        
        video_ref = ContentReference(id=101, content_type=ContentType.VIDEO, file_ref="file_123")
        mock_content_service.determine_availability = AsyncMock(return_value=ContentAvailability.AVAILABLE)
        mock_content_service.get_content_reference = AsyncMock(return_value=video_ref)
        
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 123
        mock_callback.data = "lesson_11"
        mock_callback.message.edit_text = AsyncMock()
        
        await callback_view_lesson(mock_callback)
        
        # Asserts placeholder text is displayed
        mock_callback.message.edit_text.assert_called_once()
        args, kwargs = mock_callback.message.edit_text.call_args
        self.assertIn("📎 Ushbu darsda media fayllar mavjud.", args[0])
        
        # Scenario B: Telegram Content Type (Ensure copy_message is called, deleting old message, and internal IDs are hidden)
        mock_service.get_lesson = AsyncMock(return_value=lesson_tg)
        
        tg_ref = ContentReference(id=102, content_type=ContentType.TELEGRAM, tg_chat_id="-100999999", tg_message_id=888)
        mock_content_service.get_content_reference = AsyncMock(return_value=tg_ref)
        
        mock_callback_tg = AsyncMock()
        mock_callback_tg.from_user.id = 123
        mock_callback_tg.data = "lesson_12"
        mock_callback_tg.message.delete = AsyncMock()
        mock_callback_tg.message.bot.copy_message = AsyncMock()
        
        await callback_view_lesson(mock_callback_tg)
        
        # Verify previous message was deleted
        mock_callback_tg.message.delete.assert_called_once()
        # Verify copy_message was called with hidden reference info
        mock_callback_tg.message.bot.copy_message.assert_called_once()
        _, tg_kwargs = mock_callback_tg.message.bot.copy_message.call_args
        self.assertEqual(tg_kwargs["from_chat_id"], "-100999999")
        self.assertEqual(tg_kwargs["message_id"], 888)
        
        # Verify edit_text was NOT called (which would have shown raw texts)
        mock_callback_tg.message.edit_text.assert_not_called()

    # 9. Admin content-reference navigation
    @patch("bot.handlers.admin.verify_admin", new_callable=AsyncMock)
    @patch("bot.handlers.admin.AsyncSessionLocal")
    @patch("bot.handlers.admin.AdminService")
    @patch("services.course.CourseService")
    @patch("services.content.ContentService")
    async def test_7_admin_navigation_to_lesson_content(self, mock_content_service_cls, mock_course_service_cls, mock_admin_service_cls, mock_db, mock_verify):
        """Test that administrators can view lessons list with lesson buttons and navigate to single lesson content preview."""
        mock_verify.return_value = True
        
        course = Course(id=1, title="Go Language")
        lesson1 = Lesson(id=50, course_id=1, title="Goroutines", lesson_order=1)
        lesson2 = Lesson(id=51, course_id=1, title="Channels", lesson_order=2)
        
        mock_admin_service = mock_admin_service_cls.return_value
        mock_admin_service.get_course_detail = AsyncMock(return_value={
            "course": course,
            "lessons": [lesson1, lesson2]
        })
        
        # Admin requests lessons list
        mock_callback = AsyncMock()
        mock_callback.from_user.id = 999
        mock_callback.data = "admin_lessons:1"
        mock_callback.message.edit_text = AsyncMock()
        
        await cb_admin_lessons(mock_callback)
        
        # Check that individual lesson selection buttons exist
        from aiogram import types
        buttons = [call[1].get("text") for call in types.InlineKeyboardButton.call_args_list if call[1] and "text" in call[1]]
        self.assertIn("1. 📝 Goroutines", buttons)
        self.assertIn("2. 📝 Channels", buttons)
        
        # Reset button mock registry
        types.InlineKeyboardButton.reset_mock()
        
        # Admin views single lesson detail (Goroutines)
        mock_course_service = mock_course_service_cls.return_value
        mock_course_service.get_lesson = AsyncMock(return_value=lesson1)
        mock_course_service.get_course_details = AsyncMock(return_value=course)
        
        mock_content_service = mock_content_service_cls.return_value
        mock_content_service.determine_availability = AsyncMock(return_value=ContentAvailability.AVAILABLE)
        
        tg_ref = ContentReference(id=202, content_type=ContentType.TELEGRAM, tg_chat_id="-1001", tg_message_id=5, caption="Promo message")
        mock_content_service.get_content_reference = AsyncMock(return_value=tg_ref)
        lesson1.content_reference_id = 202
        
        mock_callback_view = AsyncMock()
        mock_callback_view.from_user.id = 999
        mock_callback_view.data = "admin_lesson_view:50"
        mock_callback_view.message.edit_text = AsyncMock()
        
        await cb_admin_lesson_view(mock_callback_view)
        
        # Check that the configuration is printed to the administrator
        mock_callback_view.message.edit_text.assert_called_once()
        args, _ = mock_callback_view.message.edit_text.call_args
        self.assertIn("Type: TELEGRAM", args[0])
        self.assertIn("Delivery Status: AVAILABLE", args[0])
        self.assertIn("Telegram Chat: -1001", args[0])
        self.assertIn("Telegram Message ID: 5", args[0])
        self.assertIn("Caption: Promo message", args[0])

    # 10. Multi-block content and Telegram validation tests
    async def test_8_multi_block_content_management(self):
        """Test adding, deleting, and fetching multi-block content for lessons."""
        # Mock session execute returning empty list
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        self.mock_session.execute = AsyncMock(return_value=mock_result)

        # Test add_content_block
        block = await self.content_service.add_content_block(
            lesson_id=10,
            block_type="text",
            text_content="Explain concurrency"
        )
        self.assertEqual(block.block_type, "text")
        self.assertEqual(block.text_content, "Explain concurrency")
        self.assertEqual(block.block_order, 1)

        # Test delete_content_block
        self.mock_session.get = AsyncMock(return_value=block)
        deleted = await self.content_service.delete_content_block(block_id=block.id)
        self.assertTrue(deleted)

    async def test_9_telegram_access_validation(self):
        """Test validate_telegram_access method in ContentService."""
        mock_bot = AsyncMock()
        
        # Scenario A: Valid access
        mock_bot.get_chat.return_value = MagicMock()
        success, err = await self.content_service.validate_telegram_access(mock_bot, "-1001234", 999)
        self.assertTrue(success)
        self.assertEqual(err, "")

        # Scenario B: Chat not found
        class MockForbidden(TelegramAPIError):
            def __init__(self, *args, **kwargs):
                pass
        mock_bot.get_chat.side_effect = MockForbidden("Forbidden: bot is not a member of the channel chat")
        success, err = await self.content_service.validate_telegram_access(mock_bot, "-1001234", 999)
        self.assertFalse(success)
        self.assertIn("❌ Kontentga kirish imkoni yo'q", err)

