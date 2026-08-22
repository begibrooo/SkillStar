import unittest
from unittest.mock import AsyncMock, MagicMock
import sys

# Load mocked dependencies first
import tests
from api.routes.health import health_check

class TestAPIHandlers(unittest.IsolatedAsyncioTestCase):
    async def test_health_check_success(self):
        """Test API health check when DB connection succeeds."""
        mock_db = AsyncMock()
        mock_db.execute = AsyncMock()

        # Run health check route logic
        response = await health_check(db=mock_db)

        # Assertions
        self.assertEqual(response["status"], "ok")
        self.assertEqual(response["database"], "connected")
        self.assertIn("SkillStar API is running", response["service"])
        mock_db.execute.assert_called_once()

    async def test_health_check_db_failure(self):
        """Test API health check when DB connection fails."""
        mock_db = AsyncMock()
        mock_db.execute = AsyncMock(side_effect=Exception("Connection timed out"))

        # Run health check route logic
        response = await health_check(db=mock_db)

        # Assertions
        self.assertEqual(response["status"], "degraded")
        self.assertIn("unhealthy", response["database"])
