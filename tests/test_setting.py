import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from services.setting import SettingService
from models.setting import SystemSetting

class TestSettingService(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.mock_session = AsyncMock()
        self.service = SettingService(self.mock_session)

    async def test_get_setting_default(self):
        """Test retrieving a setting falls back to default if not in database."""
        self.mock_session.get.return_value = None
        val = await self.service.get_setting("TEST_KEY", "my_default")
        self.assertEqual(val, "my_default")
        self.mock_session.get.assert_called_once_with(SystemSetting, "TEST_KEY")

    async def test_get_setting_database(self):
        """Test retrieving a setting gets value from database if present."""
        db_setting = SystemSetting(key="TEST_KEY", value="db_value")
        self.mock_session.get.return_value = db_setting
        
        val = await self.service.get_setting("TEST_KEY", "my_default")
        self.assertEqual(val, "db_value")

    async def test_set_setting_new(self):
        """Test creating a new setting key in the database."""
        self.mock_session.get.return_value = None
        
        setting = await self.service.set_setting("NEW_KEY", "val_1")
        self.assertEqual(setting.key, "NEW_KEY")
        self.assertEqual(setting.value, "val_1")
        self.mock_session.add.assert_called_once()
        self.mock_session.commit.assert_called_once()

    async def test_set_setting_update(self):
        """Test updating an existing setting key in the database."""
        existing = SystemSetting(key="NEW_KEY", value="old_val")
        self.mock_session.get.return_value = existing
        
        setting = await self.service.set_setting("NEW_KEY", "new_val")
        self.assertEqual(setting.value, "new_val")
        self.mock_session.add.assert_not_called()
        self.mock_session.commit.assert_called_once()
