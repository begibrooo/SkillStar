import unittest
from unittest.mock import AsyncMock, MagicMock
import sys

# Load mocked dependencies first
import tests

# Import core modules
from services.student import StudentService
from repositories.student import StudentRepository
from models.student import Student, UserRole

class TestStudentService(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Setup repository mock
        self.mock_repo = MagicMock(spec=StudentRepository)
        self.service = StudentService(self.mock_repo)

    async def test_register_new_student(self):
        """Test registering a student for the first time."""
        # 1. Mock DB returning None (user does not exist)
        self.mock_repo.get_by_telegram_id.return_value = None
        
        # 2. Mock returned student object from database creation
        expected_student = Student()
        expected_student.telegram_id = 12345
        expected_student.first_name = "Ali"
        expected_student.role = UserRole.STUDENT
        
        self.mock_repo.create.return_value = expected_student

        # Run service call
        student, created = await self.service.register_or_get_student(
            telegram_id=12345,
            first_name="Ali",
            username="ali_dev"
        )

        # Assertions
        self.assertTrue(created)
        self.assertEqual(student.telegram_id, 12345)
        self.assertEqual(student.first_name, "Ali")
        self.assertEqual(student.role, UserRole.STUDENT)
        self.mock_repo.get_by_telegram_id.assert_called_once_with(12345)
        self.mock_repo.create.assert_called_once()

    async def test_register_existing_student_reuses_record(self):
        """Test that registering an existing user returns it and does not duplicate."""
        existing_student = Student()
        existing_student.telegram_id = 12345
        existing_student.first_name = "Ali"
        existing_student.role = UserRole.STUDENT
        
        # Mock DB returning the existing record
        self.mock_repo.get_by_telegram_id.return_value = existing_student

        # Run service call
        student, created = await self.service.register_or_get_student(
            telegram_id=12345,
            first_name="Ali"
        )

        # Assertions
        self.assertFalse(created)
        self.assertEqual(student.telegram_id, 12345)
        self.mock_repo.get_by_telegram_id.assert_called_once_with(12345)
        self.mock_repo.create.assert_not_called()  # Verify create wasn't called (no duplicates)

    async def test_admin_role_bootstrap(self):
        """Test that users whose Telegram ID is in settings are created as Admins."""
        from config.settings import settings
        
        # Temporarily mock the admin IDs setting
        original_admins = settings.ADMIN_TELEGRAM_IDS
        # Inject custom ID
        settings.ADMIN_TELEGRAM_IDS = [99999]
        
        try:
            self.mock_repo.get_by_telegram_id.return_value = None
            
            expected_admin = Student()
            expected_admin.telegram_id = 99999
            expected_admin.first_name = "Boss"
            expected_admin.role = UserRole.ADMIN
            
            self.mock_repo.create.return_value = expected_admin

            # Run service call
            student, created = await self.service.register_or_get_student(
                telegram_id=99999,
                first_name="Boss"
            )

            # Assertions
            self.assertTrue(created)
            self.assertEqual(student.role, UserRole.ADMIN)
        finally:
            # Restore settings
            settings.ADMIN_TELEGRAM_IDS = original_admins

    async def test_block_student(self):
        """Test blocking a student updates status to BANNED."""
        from models.student import UserStatus
        student = Student()
        student.id = 1
        student.status = UserStatus.ACTIVE
        self.mock_repo.get_by_id.return_value = student
        
        success = await self.service.block_student(1)
        self.assertTrue(success)
        self.assertEqual(student.status, UserStatus.BANNED)

    async def test_unblock_student(self):
        """Test unblocking a student updates status to ACTIVE."""
        from models.student import UserStatus
        student = Student()
        student.id = 1
        student.status = UserStatus.BANNED
        self.mock_repo.get_by_id.return_value = student
        
        success = await self.service.unblock_student(1)
        self.assertTrue(success)
        self.assertEqual(student.status, UserStatus.ACTIVE)

    async def test_register_existing_student_updates_profile_fields(self):
        """Test that registering an existing user with changed name/username updates them."""
        existing_student = Student()
        existing_student.telegram_id = 12345
        existing_student.first_name = "Ali"
        existing_student.last_name = None
        existing_student.username = None
        existing_student.role = UserRole.STUDENT
        
        # Mock DB returning the existing record
        self.mock_repo.get_by_telegram_id.return_value = existing_student

        # Run service call with updated names/username
        student, created = await self.service.register_or_get_student(
            telegram_id=12345,
            first_name="Alisher",
            last_name="Valiev",
            username="alisher_v"
        )

        # Assertions
        self.assertFalse(created)
        self.assertEqual(student.first_name, "Alisher")
        self.assertEqual(student.last_name, "Valiev")
        self.assertEqual(student.username, "alisher_v")
        self.mock_repo.update.assert_called_once()
