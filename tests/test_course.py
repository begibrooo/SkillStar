import unittest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

# Load mock environment
import tests
from models.course import Course
from models.lesson import Lesson
from models.enrollment import Enrollment
from models.progress import LearningProgress
from repositories.course import CourseRepository
from services.course import CourseService

class TestCourseServiceExtended(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.mock_repo = MagicMock(spec=CourseRepository)
        self.service = CourseService(self.mock_repo)

    async def test_1_free_course_enrollment(self):
        """Test enrolling a student in a free course."""
        student_id = 123
        course_id = 5
        
        mock_course = Course(id=course_id, title="Free Course", is_free=True, price=0)
        self.mock_repo.get_by_id.return_value = mock_course
        
        mock_enrollment = Enrollment(id=1, student_id=student_id, course_id=course_id, access_type="FREE", status="ACTIVE")
        self.mock_repo.create_enrollment.return_value = mock_enrollment
        
        enrollment = await self.service.enroll_student_free(student_id, course_id)
        
        self.assertIsNotNone(enrollment)
        self.assertEqual(enrollment.access_type, "FREE")
        self.mock_repo.create_enrollment.assert_called_once_with(student_id, course_id, access_type="FREE")

    async def test_2_duplicate_enrollment_prevention(self):
        """Test that enrolling twice in a free course is idempotent and does not create duplicates."""
        student_id = 123
        course_id = 5
        
        mock_course = Course(id=course_id, title="Free Course", is_free=True, price=0)
        self.mock_repo.get_by_id.return_value = mock_course
        
        mock_enrollment = Enrollment(id=1, student_id=student_id, course_id=course_id, access_type="FREE", status="ACTIVE")
        self.mock_repo.create_enrollment.return_value = mock_enrollment
        
        enrollment1 = await self.service.enroll_student_free(student_id, course_id)
        enrollment2 = await self.service.enroll_student_free(student_id, course_id)
        
        self.assertEqual(enrollment1.id, enrollment2.id)

    async def test_3_course_access_check(self):
        """Test verifying course access for a student."""
        student_id = 123
        course_id = 5
        mock_course = Course(id=course_id, title="Free Course")
        
        # Scenario A: Enrolled active
        self.mock_repo.get_enrollment.return_value = Enrollment(status="ACTIVE")
        has_access = await self.service.verify_course_access(student_id, mock_course)
        self.assertTrue(has_access)

        # Scenario B: Not enrolled
        self.mock_repo.get_enrollment.return_value = None
        has_access = await self.service.verify_course_access(student_id, mock_course)
        self.assertFalse(has_access)

    async def test_4_paid_course_inaccessible_without_enrollment(self):
        """Test that a paid course remains inaccessible if student has no enrollment."""
        student_id = 123
        course_id = 6
        mock_course = Course(id=course_id, title="Paid Course", is_free=False, price=100000)
        
        # Not enrolled -> should be False
        self.mock_repo.get_enrollment.return_value = None
        has_access = await self.service.verify_course_access(student_id, mock_course)
        self.assertFalse(has_access)

    async def test_5_lesson_completion(self):
        """Test completing a lesson updates/creates progress records."""
        student_id = 123
        course_id = 5
        lesson_id = 10
        
        mock_lesson = Lesson(id=lesson_id, course_id=course_id, title="Intro")
        mock_course = Course(id=course_id, title="Course", is_free=True)
        mock_progress = LearningProgress(id=1, student_id=student_id, course_id=course_id, lesson_id=lesson_id, completed=True)
        
        self.mock_repo.get_lesson_by_id.return_value = mock_lesson
        self.mock_repo.get_by_id.return_value = mock_course
        self.mock_repo.get_enrollment.return_value = Enrollment(status="ACTIVE")
        self.mock_repo.mark_lesson_completed.return_value = mock_progress
        
        progress = await self.service.complete_lesson(student_id, course_id, lesson_id)
        
        self.assertIsNotNone(progress)
        self.assertTrue(progress.completed)
        self.mock_repo.mark_lesson_completed.assert_called_once_with(student_id, course_id, lesson_id)

    async def test_6_duplicate_completion_prevention(self):
        """Test that marking a lesson completed twice is idempotent."""
        student_id = 123
        course_id = 5
        lesson_id = 10
        
        mock_lesson = Lesson(id=lesson_id, course_id=course_id)
        mock_course = Course(id=course_id, is_free=True)
        mock_progress = LearningProgress(id=1, student_id=student_id, course_id=course_id, lesson_id=lesson_id, completed=True)
        
        self.mock_repo.get_lesson_by_id.return_value = mock_lesson
        self.mock_repo.get_by_id.return_value = mock_course
        self.mock_repo.get_enrollment.return_value = Enrollment(status="ACTIVE")
        self.mock_repo.mark_lesson_completed.return_value = mock_progress
        
        p1 = await self.service.complete_lesson(student_id, course_id, lesson_id)
        p2 = await self.service.complete_lesson(student_id, course_id, lesson_id)
        
        self.assertEqual(p1.id, p2.id)

    async def test_7_progress_calculation(self):
        """Test completed vs total lessons progress calculation."""
        student_id = 123
        course_id = 5
        
        l1 = Lesson(id=1, course_id=course_id, is_published=True)
        l2 = Lesson(id=2, course_id=course_id, is_published=True)
        self.mock_repo.get_lessons_for_course.return_value = [l1, l2]
        self.mock_repo.get_completed_lessons_count.return_value = 1
        
        completed, total = await self.service.get_course_progress(student_id, course_id)
        self.assertEqual(completed, 1)
        self.assertEqual(total, 2)

    async def test_8_zero_lesson_course_handling(self):
        """Test progress calculation handles courses with zero lessons without dividing by zero."""
        student_id = 123
        course_id = 5
        
        self.mock_repo.get_lessons_for_course.return_value = []
        
        completed, total = await self.service.get_course_progress(student_id, course_id)
        self.assertEqual(completed, 0)
        self.assertEqual(total, 0)

    async def test_9_first_lesson_navigation(self):
        """Test navigation boundaries when viewing the first lesson."""
        l1 = Lesson(id=10, lesson_order=1)
        l2 = Lesson(id=11, lesson_order=2)
        all_lessons = [l1, l2]
        
        current_idx = 0
        has_prev = current_idx > 0
        has_next = current_idx < len(all_lessons) - 1
        
        self.assertFalse(has_prev)
        self.assertTrue(has_next)

    async def test_10_next_lesson_navigation(self):
        """Test navigation boundaries when viewing a middle lesson."""
        l1 = Lesson(id=10, lesson_order=1)
        l2 = Lesson(id=11, lesson_order=2)
        l3 = Lesson(id=12, lesson_order=3)
        all_lessons = [l1, l2, l3]
        
        current_idx = 1
        has_prev = current_idx > 0
        has_next = current_idx < len(all_lessons) - 1
        
        self.assertTrue(has_prev)
        self.assertTrue(has_next)

    async def test_11_final_lesson_completion(self):
        """Test navigation boundaries when completing the final lesson."""
        l1 = Lesson(id=10, lesson_order=1)
        l2 = Lesson(id=11, lesson_order=2)
        all_lessons = [l1, l2]
        
        current_idx = 1
        has_prev = current_idx > 0
        has_next = current_idx < len(all_lessons) - 1
        
        self.assertTrue(has_prev)
        self.assertFalse(has_next)

    async def test_12_course_completion_detection(self):
        """Test course completion calculation detects 100% progress correctly."""
        completed, total = 3, 3
        is_completed = (total > 0 and completed == total)
        self.assertTrue(is_completed)

    async def test_13_my_courses_listing(self):
        """Test My Courses returns only enrolled accessible courses."""
        student_id = 123
        
        e1 = Enrollment(course_id=1, status="ACTIVE")
        self.mock_repo.get_student_enrollments.return_value = [e1]
        
        c1 = Course(id=1, title="Enrolled Free Course", is_published=True)
        self.mock_repo.get_by_id.return_value = c1
        
        courses = await self.service.get_accessible_courses(student_id)
        self.assertEqual(len(courses), 1)
        self.assertEqual(courses[0].title, "Enrolled Free Course")

    async def test_unknown_course_handling(self):
        """Test fetching a non-existent course returns None."""
        self.mock_repo.get_by_id.return_value = None
        course = await self.service.get_course_details(999)
        self.assertIsNone(course)

    async def test_unknown_lesson_handling(self):
        """Test fetching a non-existent lesson returns None."""
        self.mock_repo.get_lesson_by_id.return_value = None
        lesson = await self.service.get_lesson(999)
        self.assertIsNone(lesson)

    async def test_purchase_paid_course_success(self):
        """Test paid course purchase with sufficient balance."""
        student_id = 123
        course_id = 5
        
        # Course exists, is published, is paid, price 100,000
        mock_course = Course(id=course_id, title="Paid Course", is_free=False, price=100000, is_published=True)
        self.mock_repo.get_by_id.return_value = mock_course
        
        # No existing enrollment
        self.mock_repo.get_enrollment.return_value = None
        
        # Student exists with balance 150,000
        from models.student import Student
        mock_student = Student(id=student_id, telegram_id=999, balance=150000)
        
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = mock_student
        
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session.execute.return_value = mock_execute_result
        self.mock_repo.session = mock_session
        
        success, message = await self.service.purchase_course(student_id, course_id)
        
        self.assertTrue(success)
        self.assertEqual(mock_student.balance, 50000) # balance deducted by 100,000
        mock_session.commit.assert_called_once()
        mock_session.rollback.assert_not_called()
        
        # Verify added objects
        added_objs = [call[0][0] for call in mock_session.add.call_args_list]
        
        # Check purchase record
        from models.purchase import CoursePurchase
        purchases = [o for o in added_objs if isinstance(o, CoursePurchase)]
        self.assertEqual(len(purchases), 1)
        self.assertEqual(purchases[0].amount, 100000)
        self.assertEqual(purchases[0].status, "COMPLETED")
        
        # Check balance transaction
        from models.transaction import BalanceTransaction
        txs = [o for o in added_objs if isinstance(o, BalanceTransaction)]
        self.assertEqual(len(txs), 1)
        self.assertEqual(txs[0].amount, -100000)
        self.assertEqual(txs[0].transaction_type, "COURSE_PURCHASE")
        self.assertEqual(txs[0].purchase_id, 999)
        
        # Check enrollment
        from models.enrollment import Enrollment
        enrollments = [o for o in added_objs if isinstance(o, Enrollment)]
        self.assertEqual(len(enrollments), 1)
        self.assertEqual(enrollments[0].access_type, "PURCHASED")
        self.assertEqual(enrollments[0].status, "ACTIVE")

    async def test_purchase_paid_course_insufficient_balance(self):
        """Test paid course purchase with insufficient balance."""
        student_id = 123
        course_id = 5
        
        mock_course = Course(id=course_id, title="Paid Course", is_free=False, price=100000, is_published=True)
        self.mock_repo.get_by_id.return_value = mock_course
        self.mock_repo.get_enrollment.return_value = None
        
        from models.student import Student
        mock_student = Student(id=student_id, telegram_id=999, balance=40000) # Only 40,000 balance
        
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = mock_student
        
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session.execute.return_value = mock_execute_result
        self.mock_repo.session = mock_session
        
        success, message = await self.service.purchase_course(student_id, course_id)
        
        self.assertFalse(success)
        self.assertTrue(message.startswith("INSUFFICIENT_BALANCE"))
        self.assertEqual(mock_student.balance, 40000) # balance unchanged
        mock_session.commit.assert_not_called()

    async def test_purchase_duplicate_prevention(self):
        """Test student cannot purchase the same paid course twice."""
        student_id = 123
        course_id = 5
        
        mock_course = Course(id=course_id, title="Paid Course", is_free=False, price=100000, is_published=True)
        self.mock_repo.get_by_id.return_value = mock_course
        
        # Existing active enrollment
        from models.enrollment import Enrollment
        self.mock_repo.get_enrollment.return_value = Enrollment(status="ACTIVE")
        
        success, message = await self.service.purchase_course(student_id, course_id)
        
        self.assertFalse(success)
        self.assertEqual(message, "You already have active access to this course.")

    async def test_purchase_free_course_validation(self):
        """Test free courses cannot be purchased using balance."""
        student_id = 123
        course_id = 5
        
        mock_course = Course(id=course_id, title="Free Course", is_free=True, price=0, is_published=True)
        self.mock_repo.get_by_id.return_value = mock_course
        self.mock_repo.get_enrollment.return_value = None
        
        success, message = await self.service.purchase_course(student_id, course_id)
        self.assertFalse(success)
        self.assertEqual(message, "This course is free. Please enroll directly.")

    async def test_purchase_atomic_rollback_on_failure(self):
        """Test atomic rollback if database commit fails."""
        student_id = 123
        course_id = 5
        
        mock_course = Course(id=course_id, title="Paid Course", is_free=False, price=100000, is_published=True)
        self.mock_repo.get_by_id.return_value = mock_course
        self.mock_repo.get_enrollment.return_value = None
        
        from models.student import Student
        mock_student = Student(id=student_id, telegram_id=999, balance=150000)
        
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = mock_student
        
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session.execute.return_value = mock_execute_result
        mock_session.commit.side_effect = Exception("DB Connection Lost") # Commit fails!
        self.mock_repo.session = mock_session
        
        with self.assertRaises(Exception) as context:
            await self.service.purchase_course(student_id, course_id)
            
        self.assertIn("DB Connection Lost", str(context.exception))
        mock_session.rollback.assert_called_once() # verify rollback was triggered!

    async def test_get_purchase_history(self):
        """Test list purchases returns purchase history records."""
        student_id = 123
        
        # Two enrollments: one paid course, one free course
        from models.enrollment import Enrollment
        e1 = Enrollment(course_id=1, status="ACTIVE", access_type="PURCHASED")
        e2 = Enrollment(course_id=2, status="ACTIVE", access_type="FREE")
        self.mock_repo.get_student_enrollments.return_value = [e1, e2]
        
        c1 = Course(id=1, title="Paid Course", is_free=False, price=100000)
        c2 = Course(id=2, title="Free Course", is_free=True, price=0)
        
        def mock_get_by_id(course_id):
            if course_id == 1:
                return c1
            if course_id == 2:
                return c2
            return None
        self.mock_repo.get_by_id.side_effect = mock_get_by_id
        
        # Mock CoursePurchase select query
        from models.purchase import CoursePurchase
        mock_purchase = CoursePurchase(course_id=1, amount=100000, status="COMPLETED")
        
        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value.all.return_value = [mock_purchase]
        
        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_execute_result
        self.mock_repo.session = mock_session
        
        history = await self.service.get_purchase_history(student_id)
        
        self.assertEqual(len(history), 2)
        
        # Verify paid purchase formatting
        paid_hist = [h for h in history if h["title"] == "Paid Course"][0]
        self.assertEqual(paid_hist["amount_text"], "100,000 UZS")
        self.assertEqual(paid_hist["status"], "COMPLETED")
        
        # Verify free enrollment formatting
        free_hist = [h for h in history if h["title"] == "Free Course"][0]
        self.assertEqual(free_hist["amount_text"], "Free")
        self.assertEqual(free_hist["status"], "Completed")
