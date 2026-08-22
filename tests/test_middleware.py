import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from aiogram.types import Message, CallbackQuery, User
from bot.middlewares import BlockCheckMiddleware
from models.student import Student, UserStatus

class TestBlockCheckMiddleware(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.middleware = BlockCheckMiddleware()
        self.mock_handler = AsyncMock()
        self.mock_event = MagicMock()
        self.mock_user = MagicMock()
        self.mock_user.id = 12345
        self.mock_user.first_name = "Original"
        self.mock_user.last_name = "Name"
        self.mock_user.username = "orig_username"
        self.mock_event.from_user = self.mock_user
        self.mock_event.answer = AsyncMock()
        self.data = {}

    @patch("bot.middlewares.AsyncSessionLocal")
    @patch("bot.middlewares.StudentRepository")
    async def test_active_user_propagates(self, mock_repo_cls, mock_session_cls):
        """Test that active user successfully propagates through middleware."""
        mock_repo = mock_repo_cls.return_value
        student = Student()
        student.status = UserStatus.ACTIVE
        student.first_name = "Original"
        student.last_name = "Name"
        student.username = "orig_username"
        mock_repo.get_by_telegram_id = AsyncMock(return_value=student)

        await self.middleware(self.mock_handler, self.mock_event, self.data)

        self.mock_handler.assert_called_once_with(self.mock_event, self.data)
        self.mock_event.answer.assert_not_called()

    @patch("bot.middlewares.AsyncSessionLocal")
    @patch("bot.middlewares.StudentRepository")
    async def test_blocked_user_terminated(self, mock_repo_cls, mock_session_cls):
        """Test that blocked user is intercepted and doesn't reach handler."""
        mock_repo = mock_repo_cls.return_value
        student = Student()
        student.status = UserStatus.BANNED
        mock_repo.get_by_telegram_id = AsyncMock(return_value=student)

        await self.middleware(self.mock_handler, self.mock_event, self.data)

        self.mock_handler.assert_not_called()
        self.mock_event.answer.assert_called_once_with("❌ Sizning akkauntingiz vaqtincha bloklangan.")

    @patch("bot.middlewares.AsyncSessionLocal")
    @patch("bot.middlewares.StudentRepository")
    async def test_unregistered_user_propagates(self, mock_repo_cls, mock_session_cls):
        """Test that a new/unregistered user propagates to handler (for registration)."""
        mock_repo = mock_repo_cls.return_value
        mock_repo.get_by_telegram_id = AsyncMock(return_value=None)

        await self.middleware(self.mock_handler, self.mock_event, self.data)

        self.mock_handler.assert_called_once_with(self.mock_event, self.data)
        self.mock_event.answer.assert_not_called()

    @patch("bot.middlewares.AsyncSessionLocal")
    @patch("bot.middlewares.StudentRepository")
    async def test_profile_sync_on_changed_fields(self, mock_repo_cls, mock_session_cls):
        """Test profile fields are synchronized and updated when they differ from TG data."""
        mock_repo = mock_repo_cls.return_value
        student = Student()
        student.status = UserStatus.ACTIVE
        student.first_name = "OldName"
        student.last_name = "OldLastName"
        student.username = "old_uname"
        mock_repo.get_by_telegram_id = AsyncMock(return_value=student)
        mock_repo.update = AsyncMock()

        await self.middleware(self.mock_handler, self.mock_event, self.data)

        self.assertEqual(student.first_name, "Original")
        self.assertEqual(student.last_name, "Name")
        self.assertEqual(student.username, "orig_username")
        mock_repo.update.assert_called_once_with(student, {})
        self.mock_handler.assert_called_once_with(self.mock_event, self.data)


class TestSubscriptionCheckMiddleware(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from bot.middlewares import SubscriptionCheckMiddleware
        self.middleware = SubscriptionCheckMiddleware()
        self.mock_handler = AsyncMock()
        self.mock_event = MagicMock()
        self.mock_user = MagicMock()
        self.mock_user.id = 12345
        self.mock_event.from_user = self.mock_user
        self.mock_event.answer = AsyncMock()
        self.mock_bot = AsyncMock()
        self.data = {"bot": self.mock_bot}

    @patch("config.database.AsyncSessionLocal")
    @patch("services.setting.SettingService")
    @patch("config.settings.settings")
    async def test_no_channel_configured_propagates(self, mock_settings, mock_setting_service_cls, mock_session):
        """Test that middleware immediately propagates if no channel is configured."""
        mock_settings.REQUIRED_CHANNEL_ID = ""
        mock_settings.ADMIN_TELEGRAM_IDS = []
        mock_service = mock_setting_service_cls.return_value
        mock_service.get_required_channel_id = AsyncMock(return_value="")
        mock_service.get_required_channel_link = AsyncMock(return_value="")

        await self.middleware(self.mock_handler, self.mock_event, self.data)
        self.mock_handler.assert_called_once_with(self.mock_event, self.data)

    @patch("config.database.AsyncSessionLocal")
    @patch("services.setting.SettingService")
    @patch("config.settings.settings")
    async def test_admin_user_exempt_propagates(self, mock_settings, mock_setting_service_cls, mock_session):
        """Test that admin users bypass the channel subscription check."""
        mock_settings.REQUIRED_CHANNEL_ID = "-1002271810486"
        mock_settings.ADMIN_TELEGRAM_IDS = [12345]
        mock_service = mock_setting_service_cls.return_value
        mock_service.get_required_channel_id = AsyncMock(return_value="-1002271810486")
        mock_service.get_required_channel_link = AsyncMock(return_value="https://t.me/test")
        
        await self.middleware(self.mock_handler, self.mock_event, self.data)
        self.mock_handler.assert_called_once_with(self.mock_event, self.data)

    @patch("config.database.AsyncSessionLocal")
    @patch("services.setting.SettingService")
    @patch("config.settings.settings")
    async def test_subscribed_user_propagates(self, mock_settings, mock_setting_service_cls, mock_session):
        """Test that subscribed user successfully propagates through middleware."""
        mock_settings.REQUIRED_CHANNEL_ID = "-1002271810486"
        mock_settings.ADMIN_TELEGRAM_IDS = []
        mock_service = mock_setting_service_cls.return_value
        mock_service.get_required_channel_id = AsyncMock(return_value="-1002271810486")
        mock_service.get_required_channel_link = AsyncMock(return_value="https://t.me/test")
        
        # Mock bot get_chat_member response
        mock_member = MagicMock()
        mock_member.status = "member"
        self.mock_bot.get_chat_member.return_value = mock_member

        await self.middleware(self.mock_handler, self.mock_event, self.data)
        
        self.mock_handler.assert_called_once_with(self.mock_event, self.data)
        self.mock_event.answer.assert_not_called()

    @patch("config.database.AsyncSessionLocal")
    @patch("services.setting.SettingService")
    @patch("config.settings.settings")
    async def test_unsubscribed_user_is_blocked(self, mock_settings, mock_setting_service_cls, mock_session):
        """Test that unsubscribed user gets blocked and prompted to subscribe."""
        mock_settings.REQUIRED_CHANNEL_ID = "-1002271810486"
        mock_settings.REQUIRED_CHANNEL_LINK = "https://t.me/test"
        mock_settings.ADMIN_TELEGRAM_IDS = []
        mock_service = mock_setting_service_cls.return_value
        mock_service.get_required_channel_id = AsyncMock(return_value="-1002271810486")
        mock_service.get_required_channel_link = AsyncMock(return_value="https://t.me/test")
        
        # Mock bot get_chat_member returns left status
        mock_member = MagicMock()
        mock_member.status = "left"
        self.mock_bot.get_chat_member.return_value = mock_member

        await self.middleware(self.mock_handler, self.mock_event, self.data)
        
        self.mock_handler.assert_not_called()
        self.mock_event.answer.assert_called_once()
        
    @patch("config.database.AsyncSessionLocal")
    @patch("services.setting.SettingService")
    @patch("config.settings.settings")
    async def test_failsafe_allows_usage_on_bot_access_errors(self, mock_settings, mock_setting_service_cls, mock_session):
        """Test that bot triggers failsafe mode and allows access if channel isn't found/configured correctly on TG side."""
        mock_settings.REQUIRED_CHANNEL_ID = "-1002271810486"
        mock_settings.ADMIN_TELEGRAM_IDS = []
        mock_service = mock_setting_service_cls.return_value
        mock_service.get_required_channel_id = AsyncMock(return_value="-1002271810486")
        mock_service.get_required_channel_link = AsyncMock(return_value="https://t.me/test")
        
        # Mock bot get_chat_member raising an exception (e.g. Chat not found)
        self.mock_bot.get_chat_member.side_effect = Exception("Forbidden: bot is not a member of the channel chat")

        await self.middleware(self.mock_handler, self.mock_event, self.data)
        
        self.mock_handler.assert_called_once_with(self.mock_event, self.data)


