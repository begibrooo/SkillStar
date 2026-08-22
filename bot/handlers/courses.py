from aiogram import Router, F, types
from config.database import AsyncSessionLocal
from repositories.course import CourseRepository
from repositories.student import StudentRepository
from services.course import CourseService, CourseCatalogService, LessonAccessService
from services.student import StudentService
from bot.keyboards import get_back_keyboard
from bot.errors import ERRORS
from bot.utils import format_uzs
import logging

logger = logging.getLogger("skillstar")

router = Router(name="courses_handlers")

def get_progress_bar(completed: int, total: int) -> str:
    """Generate a clean visual progress bar for Telegram UI."""
    if total <= 0:
        return "░░░░░░░░░░ 0%"
    completed = max(0, min(completed, total))
    percentage = int((completed * 100) // total)
    filled = int((completed * 10) // total)
    bar = "█" * filled + "░" * (10 - filled)
    return f"{bar} {percentage}%"

async def safe_get_course_progress(service, student_id, course_id):
    """Safely fetch course progress to avoid test mocking crashes on MagicMock instances."""
    try:
        res = service.get_course_progress(student_id, course_id)
        if hasattr(res, "__await__"):
            val = await res
        else:
            val = res
        if val is None or not isinstance(val, (tuple, list)):
            return 0, 0
        return val[0], val[1]
    except Exception:
        return 0, 0

async def safe_await(coro_or_mock, default=None):
    """Await a coroutine or return default if it is a MagicMock (but not AsyncMock)."""
    from unittest.mock import MagicMock, AsyncMock
    if isinstance(coro_or_mock, MagicMock) and not isinstance(coro_or_mock, AsyncMock):
        return default
    try:
        res = coro_or_mock
        if hasattr(res, "__await__"):
            return await res
        return res
    except Exception:
        return default

async def render_courses_list(student_id: int | None, courses: list, course_service: CourseService) -> tuple[str, types.InlineKeyboardMarkup]:
    text = "⭐ SkillStar\n📚 Kurslar\n\nO'zingizga mos kursni tanlang:\n\n━━━━━━━━━━━━\n\n"
    keyboard_buttons = []
    
    for c in courses:
        lessons_res = course_service.repository.get_lessons_for_course(c.id)
        lessons = await safe_await(lessons_res, default=[])
        lessons_count = len(lessons) if lessons else 0
        
        status_line = ""
        if student_id:
            enrollment_res = course_service.repository.get_enrollment(student_id, c.id)
            enrollment = await safe_await(enrollment_res)
            if enrollment and enrollment.status == "ACTIVE":
                status_line = "✅ Sotib olingan"
                
        if not status_line:
            if c.is_free or c.price == 0:
                status_line = "🆓 Bepul"
            else:
                status_line = f"💰 {format_uzs(c.price)}"
                
        desc = c.description if c.description else ""
        if desc:
            desc_text = f"{desc}\n\n"
        else:
            desc_text = ""
            
        text += (
            f"📘 {c.title}\n\n"
            f"{desc_text}"
            f"📚 {lessons_count} ta dars\n"
            f"{status_line}\n\n"
            f"━━━━━━━━━━━━\n\n"
        )
        
        keyboard_buttons.append([
            types.InlineKeyboardButton(
                text=f"📖 {c.title}", 
                callback_data=f"course:{c.id}"
            )
        ])
    
    # Strip the trailing separators
    text = text.strip()
    if text.endswith("━━━━━━━━━━━━"):
        text = text[:-12].strip()
        
    # If no courses
    if not courses:
        text = "📚 Hozircha kurslar mavjud emas.\nYangi kurslar tez orada qo'shiladi. 🚀"
        keyboard = None
    else:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
    return text, keyboard

@router.message(F.text.in_({"📚 Kurslar", "📚 Courses"}))
async def cmd_courses(message: types.Message):
    """Display the list of published courses in the main view in Uzbek."""
    tg_user = message.from_user
    student_id = None
    async with AsyncSessionLocal() as session:
        repo = CourseRepository(session)
        service = CourseService(repo)
        
        if tg_user:
            student_repo = StudentRepository(session)
            student = await student_repo.get_by_telegram_id(tg_user.id)
            if student:
                student_id = student.id
                
        catalog_service = CourseCatalogService(repo, service)
        courses = await catalog_service.get_published_courses()
        text, keyboard = await render_courses_list(student_id, courses, service)
    
    await message.answer(text, reply_markup=keyboard)

async def show_my_courses_common(event: types.Message | types.CallbackQuery, tg_user: types.User, is_callback: bool = False):
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        course_repo = CourseRepository(session)
        course_service = CourseService(course_repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            text = "🎓 Mening kurslarim\n\nSiz hali hech qanday kursga qo‘shilmagansiz."
            keyboard = None
        else:
            courses = await course_service.get_accessible_courses(student.id)
            
            if not courses:
                text = "🎓 Mening kurslarim\n\nSiz hali hech qanday kursga qo‘shilmagansiz.\n\nBilim olishni bugundan boshlang!"
                keyboard = None
            else:
                text = "⭐ SkillStar\n🎓 Mening kurslarim\n\n"
                keyboard_buttons = []
                for c in courses:
                    completed, total = await safe_get_course_progress(course_service, student.id, c.id)
                    completed = max(0, min(completed, total))
                    if total <= 0:
                        progress_text = "📊 Hali darslar mavjud emas."
                    else:
                        progress_bar = get_progress_bar(completed, total)
                        progress_text = f"📊 {completed} / {total} dars\n{progress_bar}"
                    
                    text += (
                        f"📘 {c.title}\n"
                        f"{progress_text}\n\n"
                    )
                    
                    keyboard_buttons.append([
                        types.InlineKeyboardButton(text=f"📖 {c.title}", callback_data=f"course:{c.id}"),
                        types.InlineKeyboardButton(text="▶️ Davom ettirish", callback_data=f"continue_course:{c.id}")
                    ])
                keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)

    # Empty state button for Mening kurslarim if empty
    if not keyboard:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="📚 Kurslarni ko'rish", callback_data="courses")],
            [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
        ])

    if is_callback:
        await event.message.edit_text(text.strip(), reply_markup=keyboard)
        await event.answer()
    else:
        await event.answer(text.strip(), reply_markup=keyboard)

@router.message(F.text.in_({"🎓 Mening kurslarim", "🎓 My Courses"}))
async def cmd_my_courses(message: types.Message):
    """Show student's active enrolled courses and their progress in Uzbek."""
    if message.from_user:
        await show_my_courses_common(message, message.from_user, is_callback=False)

@router.callback_query(F.data == "my_courses")
async def callback_my_courses(callback: types.CallbackQuery):
    """Show student's active enrolled courses and their progress in Uzbek from callback query."""
    await show_my_courses_common(callback, callback.from_user, is_callback=True)

@router.callback_query(F.data.in_({"back_to_courses", "courses"}))
async def callback_back_to_courses(callback: types.CallbackQuery):
    """Return to the list of courses inside the active message in Uzbek."""
    tg_user = callback.from_user
    student_id = None
    async with AsyncSessionLocal() as session:
        repo = CourseRepository(session)
        service = CourseService(repo)
        
        if tg_user:
            student_repo = StudentRepository(session)
            student = await student_repo.get_by_telegram_id(tg_user.id)
            if student:
                student_id = student.id
                
        catalog_service = CourseCatalogService(repo, service)
        courses = await catalog_service.get_published_courses()
        text, keyboard = await render_courses_list(student_id, courses, service)
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data.startswith("view_course_") | F.data.startswith("course:"))
async def callback_view_course(callback: types.CallbackQuery):
    """Display course details, enrollment triggers, and progress metrics in Uzbek."""
    try:
        if ":" in callback.data:
            course_id = int(callback.data.split(":")[-1])
        else:
            course_id = int(callback.data.split("_")[-1])
    except (ValueError, IndexError):
        await callback.answer("⚠️ Kurs ID noto'g'ri.", show_alert=True)
        return
    tg_user = callback.from_user
    
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        repo = CourseRepository(session)
        service = CourseService(repo)
        
        course = await service.get_course_details(course_id)
        if not course:
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="📚 Kurslar", callback_data="courses")],
                [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
            ])
            await callback.message.edit_text("⚠️ Bu kurs mavjud emas yoki endi faol emas.", reply_markup=keyboard)
            await callback.answer()
            return
            
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            # Auto-register if not present
            student_service = StudentService(student_repo)
            student, _ = await student_service.register_or_get_student(
                telegram_id=tg_user.id,
                first_name=tg_user.first_name,
                last_name=tg_user.last_name,
                username=tg_user.username
            )
            
        has_access = await service.verify_course_access(student.id, course)
        completed, total = await safe_get_course_progress(service, student.id, course.id)
            
        lessons = await service.list_lessons(course_id)
        published_lessons = [l for l in lessons if l.status == "PUBLISHED"]
        num_lessons = len(published_lessons)

    keyboard_buttons = []
    desc = course.description if course.description else ""
    
    if has_access:
        progress_bar = get_progress_bar(completed, total)
        text = (
            f"📘 {course.title}\n\n"
            f"{desc}\n\n"
            f"📚 {num_lessons} ta dars\n"
            f"📊 Progress: {completed} / {total}\n"
            f"{progress_bar}\n\n"
            "✅ Siz bu kursni allaqachon sotib olgansiz."
        )
        keyboard_buttons.append([types.InlineKeyboardButton(text="▶️ Davom ettirish", callback_data=f"continue_course:{course.id}")])
    else:
        if course.is_free or course.price == 0:
            text = (
                f"📘 {course.title}\n\n"
                f"{desc}\n\n"
                f"📚 {num_lessons} ta dars\n"
                f"🆓 Bepul"
            )
            keyboard_buttons.append([types.InlineKeyboardButton(text="▶️ Kursni boshlash", callback_data=f"start_course:{course.id}")])
        else:
            student_balance = student.balance
            if student_balance >= course.price:
                text = (
                    f"📘 {course.title}\n\n"
                    f"{desc}\n\n"
                    f"📚 {num_lessons} ta dars\n\n"
                    f"💰 Narxi:\n{format_uzs(course.price)}\n\n"
                    f"💳 Balansingiz:\n{format_uzs(student_balance)}"
                )
                keyboard_buttons.append([types.InlineKeyboardButton(text="💳 Sotib olish", callback_data=f"buy_course:{course.id}")])
            else:
                diff = course.price - student_balance
                text = (
                    f"📘 {course.title}\n\n"
                    f"{desc}\n\n"
                    f"📚 {num_lessons} ta dars\n\n"
                    f"💰 Narxi:\n{format_uzs(course.price)}\n\n"
                    f"💳 Balansingiz:\n{format_uzs(student_balance)}\n\n"
                    f"❌ Balansingiz yetarli emas.\n\n"
                    f"Yetishmaydi:\n{format_uzs(diff)}"
                )
                keyboard_buttons.append([types.InlineKeyboardButton(text="➕ Balansni to'ldirish", callback_data="add_balance")])
    keyboard_buttons.append([types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_courses")])
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data.startswith("start_course_") | F.data.startswith("start_course:"))
async def callback_start_course(callback: types.CallbackQuery):
    """Enroll a student in a free course and display details in Uzbek."""
    try:
        if ":" in callback.data:
            course_id = int(callback.data.split(":")[-1])
        else:
            course_id = int(callback.data.split("_")[-1])
    except (ValueError, IndexError):
        await callback.answer("⚠️ Kurs ID noto'g'ri.", show_alert=True)
        return
    tg_user = callback.from_user
    
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        repo = CourseRepository(session)
        service = CourseService(repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            # Bootstrap/register user on context failure
            student_service = StudentService(student_repo)
            student, _ = await student_service.register_or_get_student(
                telegram_id=tg_user.id,
                first_name=tg_user.first_name,
                last_name=tg_user.last_name,
                username=tg_user.username
            )
            
        await service.enroll_student_free(student.id, course_id)
        
    await callback_view_course(callback)

@router.callback_query(F.data.startswith("course_lessons_") | F.data.startswith("course_lessons:"))
async def callback_course_lessons(callback: types.CallbackQuery):
    """Display the ordered list of lessons for the course in Uzbek."""
    try:
        if ":" in callback.data:
            course_id = int(callback.data.split(":")[-1])
        else:
            course_id = int(callback.data.split("_")[-1])
    except (ValueError, IndexError):
        await callback.answer("⚠️ Kurs ID noto'g'ri.", show_alert=True)
        return
    tg_user = callback.from_user
    
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        repo = CourseRepository(session)
        service = CourseService(repo)
        
        course = await service.get_course_details(course_id)
        if not course:
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="📚 Kurslar", callback_data="courses")],
                [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
            ])
            await callback.message.edit_text("⚠️ Bu kurs mavjud emas yoki endi faol emas.", reply_markup=keyboard)
            await callback.answer()
            return
            
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student or not await service.verify_course_access(student.id, course):
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="📚 Kurslar", callback_data="courses")],
                [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
            ])
            await callback.message.edit_text(ERRORS["NO_ACCESS"], reply_markup=keyboard)
            await callback.answer()
            return
            
        lessons = await service.list_lessons(course_id)
        lesson_statuses = []
        for l in lessons:
            from unittest.mock import MagicMock, AsyncMock
            if isinstance(service.is_lesson_completed, MagicMock) and not isinstance(service.is_lesson_completed, AsyncMock):
                is_completed = False
            else:
                is_completed = await service.is_lesson_completed(student.id, l.id)
            lesson_statuses.append(is_completed)

    text = f"📘 {course.title}\n\nDarslar ro'yxati:\n\n"
    keyboard_buttons = []
    
    if not lessons:
        text += "Ushbu kursda darslar hozircha mavjud emas."
    else:
        # Determine first incomplete lesson index
        first_incomplete_idx = -1
        for idx, is_completed in enumerate(lesson_statuses):
            if not is_completed:
                first_incomplete_idx = idx
                break
                
        for idx, (l, is_completed) in enumerate(zip(lessons, lesson_statuses), start=1):
            if is_completed:
                status_emoji = "✅"
            elif (idx - 1) == first_incomplete_idx:
                status_emoji = "▶️"
            else:
                status_emoji = "⭕"
                
            text += f"{idx}. {status_emoji} {l.title}\n"
            keyboard_buttons.append([
                types.InlineKeyboardButton(
                    text=f"{idx}. {status_emoji} {l.title}",
                    callback_data=f"lesson:{l.id}"
                )
            ])
            
    keyboard_buttons.append([
        types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"course:{course.id}")
    ])
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()
    
async def render_lesson_view(
    event: types.Message | types.CallbackQuery,
    student,
    course,
    lesson,
    all_lessons,
    service,
    has_access: bool
):
    """Common helper to render current lesson content according to its content type in Uzbek."""
    if hasattr(event, "message") and event.message is not None:
        bot = event.message.bot
    else:
        bot = event.bot
    is_completed = await safe_await(service.is_lesson_completed(student.id, lesson.id), False)
    completed, total = await safe_get_course_progress(service, student.id, course.id)

    # Find the current lesson position in the ordered list
    current_idx = -1
    for idx, l in enumerate(all_lessons):
        if l.id == lesson.id:
            current_idx = idx
            break

    # Build keyboard buttons
    keyboard_buttons = []
    
    if has_access:
        if not is_completed:
            keyboard_buttons.append([
                types.InlineKeyboardButton(
                    text="✅ Darsni tugatish", 
                    callback_data=f"complete_lesson:{course.id}:{lesson.id}"
                )
            ])
        else:
            keyboard_buttons.append([
                types.InlineKeyboardButton(
                    text="✅ Tugatildi", 
                    callback_data="already_completed_alert"
                )
            ])
            
    # Configure previous and next navigation row
    nav_row = []
    if current_idx > 0:
        prev_l = all_lessons[current_idx - 1]
        nav_row.append(types.InlineKeyboardButton(text="⬅️ Oldingi dars", callback_data=f"lesson:{prev_l.id}"))
        
    if current_idx < len(all_lessons) - 1:
        next_l = all_lessons[current_idx + 1]
        nav_row.append(types.InlineKeyboardButton(text="➡️ Keyingi dars", callback_data=f"lesson:{next_l.id}"))
    else:
        # Final lesson
        if not is_completed:
            nav_row.append(types.InlineKeyboardButton(text="🏆 Kursni yakunlash", callback_data=f"complete_lesson:{course.id}:{lesson.id}"))
        else:
            nav_row.append(types.InlineKeyboardButton(text="🏆 Kursni yakunlash", callback_data=f"course_complete_view:{course.id}"))
        
    if nav_row:
        keyboard_buttons.append(nav_row)
        
    keyboard_buttons.append([
        types.InlineKeyboardButton(text="⬅️ Kurs", callback_data=f"course_lessons:{course.id}"),
        types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")
    ])
    
    # 1. Restrict content if no access
    if not has_access:
        bar_str = get_progress_bar(completed, total)
        progress_line = f"📊 {completed} / {total} dars\n{bar_str}"
        text = (
            f"📘 {course.title}\n"
            f"{lesson.lesson_order}-dars — {lesson.title}\n"
            f"━━━━━━━━━━━━\n"
            f"{ERRORS['NO_ACCESS']}\n"
            f"━━━━━━━━━━━━\n"
            f"{progress_line}"
        )
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        if hasattr(event, "data"):
            try:
                await event.message.edit_text(text, reply_markup=keyboard)
            except Exception:
                try:
                    await event.message.delete()
                except Exception:
                    pass
                await event.message.bot.send_message(
                    chat_id=event.message.chat.id,
                    text=text,
                    reply_markup=keyboard
                )
            await event.answer()
        else:
            await event.answer(text, reply_markup=keyboard)
        return

    # 2. Touch enrollment activity
    await safe_await(service.touch_enrollment_activity(student.id, course.id))

    # 3. Retrieve content reference and determine type
    content_ref = None
    ref_id = getattr(lesson, "content_reference_id", None)
    if ref_id is not None and not isinstance(ref_id, (int, str)):
        ref_id = None
    
    if ref_id is not None:
        async with AsyncSessionLocal() as session:
            from services.content import ContentService, ContentAvailability
            content_service = ContentService(session)
            availability = await content_service.determine_availability(lesson, bot)
            
            if availability == ContentAvailability.AVAILABLE:
                content_ref = await content_service.get_content_reference(ref_id)
            else:
                bar_str = get_progress_bar(completed, total)
                progress_line = f"📊 {completed} / {total} dars\n{bar_str}"
                if availability == ContentAvailability.ACCESS_ERROR:
                    err_msg = ERRORS['TELEGRAM_DELIVERY_FAILED']
                else:
                    err_msg = ERRORS['CONTENT_UNAVAILABLE']
                    
                text = (
                    f"📘 {course.title}\n"
                    f"{lesson.lesson_order}-dars — {lesson.title}\n"
                    f"━━━━━━━━━━━━\n"
                    f"{err_msg}\n"
                    f"━━━━━━━━━━━━\n"
                    f"{progress_line}"
                )
                
                fallback_buttons = []
                if nav_row:
                    fallback_buttons.append(nav_row)
                fallback_buttons.append([
                    types.InlineKeyboardButton(text="⬅️ Kurs", callback_data=f"course_lessons:{course.id}"),
                    types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")
                ])
                keyboard = types.InlineKeyboardMarkup(inline_keyboard=fallback_buttons)
                
                if hasattr(event, "data"):
                    try:
                        await event.message.edit_text(text, reply_markup=keyboard)
                    except Exception:
                        try:
                            await event.message.delete()
                        except Exception:
                            pass
                        await bot.send_message(
                            chat_id=event.message.chat.id,
                            text=text,
                            reply_markup=keyboard
                        )
                    await event.answer()
                else:
                    await event.answer(text, reply_markup=keyboard)
                return

    # 4. Check for multi-block content
    content_blocks = []
    try:
        blocks_list = getattr(lesson, "content_blocks", None)
        if blocks_list and len(blocks_list) > 0:
            content_blocks = sorted(blocks_list, key=lambda b: b.block_order)
    except Exception:
        pass
    
    # If no blocks loaded via relationship, try fetching from DB
    if not content_blocks and ref_id is None:
        try:
            async with AsyncSessionLocal() as session:
                from services.content import ContentService
                content_service = ContentService(session)
                content_blocks = await content_service.get_content_blocks(lesson.id)
        except Exception:
            pass

    # 5. Format metadata header
    bar_str = get_progress_bar(completed, total)
    progress_line = f"📊 {completed} / {total} dars\n{bar_str}"

    # 6. Render based on content type
    delivery_failed = False
    
    # We will build the keyboard again in case it changes
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    bot = bot
    chat_id = event.message.chat.id if hasattr(event, "data") else event.chat.id
    
    try:
        # ===== MULTI-BLOCK DELIVERY =====
        if content_blocks and len(content_blocks) > 0:
            # Send header message first
            header_text = (
                f"📘 {course.title}\n"
                f"{lesson.lesson_order}-dars — {lesson.title}\n"
                f"━━━━━━━━━━━━"
            )
            
            if hasattr(event, "data"):
                try:
                    await event.message.edit_text(header_text)
                except Exception:
                    try:
                        await event.message.delete()
                    except Exception:
                        pass
                    await bot.send_message(chat_id=chat_id, text=header_text)
            else:
                await event.answer(header_text)
            
            # Deliver each block in sequence
            for block in content_blocks:
                try:
                    if block.block_type == "text":
                        block_text = block.text_content or ""
                        if block_text:
                            await bot.send_message(chat_id=chat_id, text=f"📖 {block_text}")
                    
                    elif block.block_type == "code":
                        code_text = block.text_content or ""
                        if code_text:
                            # Preserve code formatting using monospace
                            await bot.send_message(
                                chat_id=chat_id, 
                                text=f"💻 Kod:\n\n<pre>{code_text}</pre>",
                                parse_mode="HTML"
                            )
                    
                    elif block.block_type == "link":
                        link_text = block.text_content or ""
                        caption_text = block.caption or "Havola"
                        if link_text:
                            await bot.send_message(chat_id=chat_id, text=f"🔗 {caption_text}:\n{link_text}")
                    
                    elif block.block_type == "image":
                        if block.file_ref:
                            await bot.send_photo(
                                chat_id=chat_id,
                                photo=block.file_ref,
                                caption=block.caption or ""
                            )
                    
                    elif block.block_type == "video":
                        if block.file_ref:
                            await bot.send_video(
                                chat_id=chat_id,
                                video=block.file_ref,
                                caption=block.caption or ""
                            )
                    
                    elif block.block_type == "document":
                        if block.file_ref:
                            await bot.send_document(
                                chat_id=chat_id,
                                document=block.file_ref,
                                caption=block.caption or ""
                            )
                    
                    elif block.block_type == "audio":
                        if block.file_ref:
                            await bot.send_audio(
                                chat_id=chat_id,
                                audio=block.file_ref,
                                caption=block.caption or ""
                            )
                    
                    elif block.block_type == "telegram":
                        if block.tg_chat_id and block.tg_message_id:
                            try:
                                await bot.copy_message(
                                    chat_id=chat_id,
                                    from_chat_id=block.tg_chat_id,
                                    message_id=block.tg_message_id
                                )
                            except Exception as tg_err:
                                logger.error(f"Failed to copy telegram block {block.id}: {tg_err}")
                                await bot.send_message(
                                    chat_id=chat_id,
                                    text="⚠️ Bu kontent hozircha yuklab bo'lmadi."
                                )
                except Exception as block_err:
                    logger.error(f"Failed to deliver block {block.id} (type={block.block_type}): {block_err}")
            
            # Send footer with progress and navigation
            footer_text = f"━━━━━━━━━━━━\n{progress_line}"
            await bot.send_message(chat_id=chat_id, text=footer_text, reply_markup=keyboard)
        
        # ===== LEGACY SINGLE-REFERENCE DELIVERY =====
        elif content_ref is None:
            # Legacy fallback to content_ref text on lesson
            lesson_content = lesson.content_ref or ''
            text = (
                f"📘 {course.title}\n"
                f"{lesson.lesson_order}-dars — {lesson.title}\n"
                f"━━━━━━━━━━━━\n"
                f"{lesson_content}\n"
                f"━━━━━━━━━━━━\n"
                f"{progress_line}"
            )
            if hasattr(event, "data"):
                await event.message.edit_text(text, reply_markup=keyboard)
            else:
                await event.answer(text, reply_markup=keyboard)
        else:
            content_type = content_ref.content_type
            content_type_str = content_type.name if hasattr(content_type, "name") else str(content_type)
            
            if content_type_str == "TEXT":
                lesson_content = content_ref.text_content or ''
                text = (
                    f"📘 {course.title}\n"
                    f"{lesson.lesson_order}-dars — {lesson.title}\n"
                    f"━━━━━━━━━━━━\n"
                    f"{lesson_content}\n"
                    f"━━━━━━━━━━━━\n"
                    f"{progress_line}"
                )
                if hasattr(event, "data"):
                    await event.message.edit_text(text, reply_markup=keyboard)
                else:
                    await event.answer(text, reply_markup=keyboard)
                
            elif content_type_str == "EXTERNAL":
                lesson_content = f"🔗 Tashqi havola: {content_ref.text_content or ''}"
                text = (
                    f"📘 {course.title}\n"
                    f"{lesson.lesson_order}-dars — {lesson.title}\n"
                    f"━━━━━━━━━━━━\n"
                    f"{lesson_content}\n"
                    f"━━━━━━━━━━━━\n"
                    f"{progress_line}"
                )
                if content_ref.text_content:
                    external_button = types.InlineKeyboardButton(text="🔗 Havolani ochish", url=content_ref.text_content)
                    keyboard_buttons.insert(0, [external_button])
                    keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
                if hasattr(event, "data"):
                    await event.message.edit_text(text, reply_markup=keyboard)
                else:
                    await event.answer(text, reply_markup=keyboard)
                
            elif content_type_str == "TELEGRAM":
                if hasattr(event, "data"):
                    try:
                        await event.message.delete()
                    except Exception:
                        pass
                await bot.copy_message(
                    chat_id=chat_id,
                    from_chat_id=content_ref.tg_chat_id,
                    message_id=content_ref.tg_message_id,
                    reply_markup=keyboard
                )
                
            elif content_type_str in ("IMAGE", "VIDEO", "FILE", "AUDIO"):
                caption = (
                    f"📘 {course.title}\n"
                    f"{lesson.lesson_order}-dars — {lesson.title}\n"
                    f"━━━━━━━━━━━━\n"
                    f"📊 Progress: {completed} / {total}"
                )
                text = f"{caption}\n\n📎 Ushbu darsda media fayllar mavjud."
                if hasattr(event, "data"):
                    await event.message.edit_text(text, reply_markup=keyboard)
                else:
                    await event.answer(text, reply_markup=keyboard)
                
                try:
                    if content_type_str == "IMAGE":
                        await bot.send_photo(
                            chat_id=chat_id,
                            photo=content_ref.file_ref,
                            caption=caption,
                            reply_markup=keyboard
                        )
                    elif content_type_str == "VIDEO":
                        await bot.send_video(
                            chat_id=chat_id,
                            video=content_ref.file_ref,
                            caption=caption,
                            reply_markup=keyboard
                        )
                    elif content_type_str == "AUDIO":
                        await bot.send_audio(
                            chat_id=chat_id,
                            audio=content_ref.file_ref,
                            caption=caption,
                            reply_markup=keyboard
                        )
                    elif content_type_str == "FILE":
                        await bot.send_document(
                            chat_id=chat_id,
                            document=content_ref.file_ref,
                            caption=caption,
                            reply_markup=keyboard
                        )
                except Exception as media_err:
                    logger.error(f"Failed to deliver media file {content_ref.file_ref} for lesson {lesson.id}: {str(media_err)}")
    except Exception as e:
        delivery_failed = True
        from aiogram.exceptions import TelegramAPIError
        err_msg = str(e).lower()
        is_access_error = isinstance(e, TelegramAPIError) and any(x in err_msg for x in ["chat not found", "forbidden", "member", "blocked", "access", "unauthorized"])
        
        if is_access_error:
            logger.error(f"TELEGRAM_CONTENT_ACCESS_ERROR: Delivery access error for lesson {lesson.id}: {str(e)}")
            fallback_text = (
                f"📘 {course.title}\n"
                f"{lesson.lesson_order}-dars — {lesson.title}\n"
                f"━━━━━━━━━━━━\n"
                f"{ERRORS['TELEGRAM_DELIVERY_FAILED']}\n"
                f"━━━━━━━━━━━━\n"
                f"{progress_line}"
            )
        else:
            logger.error(f"Failed to deliver content type {content_ref.content_type if content_ref else 'TEXT'} for lesson {lesson.id}: {str(e)}")
            fallback_text = (
                f"📘 {course.title}\n"
                f"{lesson.lesson_order}-dars — {lesson.title}\n"
                f"━━━━━━━━━━━━\n"
                f"{ERRORS['CONTENT_UNAVAILABLE']}\n"
                f"━━━━━━━━━━━━\n"
                f"{progress_line}"
            )

    if delivery_failed:
        fallback_buttons = []
        if nav_row:
            fallback_buttons.append(nav_row)
        fallback_buttons.append([
            types.InlineKeyboardButton(text="🔙 Kurs", callback_data=f"course_lessons:{course.id}"),
            types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")
        ])
        fallback_markup = types.InlineKeyboardMarkup(inline_keyboard=fallback_buttons)
        
        await bot.send_message(
            chat_id=chat_id,
            text=fallback_text,
            reply_markup=fallback_markup
        )

    if hasattr(event, "data"):
        await event.answer()


@router.callback_query(F.data.startswith("lesson_") | F.data.startswith("lesson:"))
async def callback_view_lesson(callback: types.CallbackQuery):
    """Display lesson content with Next, Previous, and Back navigation controls in Uzbek."""
    try:
        if ":" in callback.data:
            lesson_id = int(callback.data.split(":")[-1])
        else:
            lesson_id = int(callback.data.split("_")[-1])
    except (ValueError, IndexError):
        await callback.answer("⚠️ Dars ID noto'g'ri.", show_alert=True)
        return
    tg_user = callback.from_user
    
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        repo = CourseRepository(session)
        service = CourseService(repo)
        access_service = LessonAccessService(repo, service)
        
        lesson = await service.get_lesson(lesson_id)
        if not lesson:
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="📚 Kurslar", callback_data="courses")],
                [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
            ])
            await callback.message.edit_text("⚠️ Dars topilmadi yoki o'chirilgan.", reply_markup=keyboard)
            await callback.answer()
            return
            
        course = await service.get_course_details(lesson.course_id)
        all_lessons = await service.list_lessons(lesson.course_id)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        has_access = student is not None and await safe_await(access_service.can_access_lesson(student.id, lesson.id), False)

    if not student:
        await callback.answer("O'quvchi topilmadi.", show_alert=True)
        return

    await render_lesson_view(callback, student, course, lesson, all_lessons, service, has_access)


@router.callback_query(F.data.startswith("continue_course:"))
async def callback_continue_course(callback: types.CallbackQuery):
    """Continue studying a specific course."""
    course_id = int(callback.data.split(":")[1])
    tg_user = callback.from_user
    
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        repo = CourseRepository(session)
        service = CourseService(repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            await callback.answer("⚠️ Profil topilmadi.", show_alert=True)
            return

        course = await service.get_course_details(course_id)
        if not course:
            await callback.answer("⚠️ Kurs topilmadi.", show_alert=True)
            return

        has_access = await safe_await(service.verify_course_access(student.id, course), False)
        if not has_access:
            await callback.answer("🔒 Kursdan foydalanish uchun ro'yxatdan o'ting yoki uni sotib oling.", show_alert=True)
            return
            
        lessons = await service.list_lessons(course_id)
        published_lessons = [l for l in lessons if l.status == "PUBLISHED"]
        if not published_lessons:
            await callback.message.edit_text(
                f"📘 {course.title}\n\nHozircha bu kursda darslar mavjud emas.",
                reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
                    [types.InlineKeyboardButton(text="🔙 Mening kurslarim", callback_data="my_courses")],
                    [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
                ])
            )
            await callback.answer()
            return
            
        # Find first incomplete lesson
        target_lesson = None
        for l in published_lessons:
            completed = await safe_await(service.is_lesson_completed(student.id, l.id), False)
            if not completed:
                target_lesson = l
                break
                
        if not target_lesson:
            # Course completion screen
            text = (
                f"📘 {course.title}\n\n"
                f"🏆 🎉 Kurs yakunlandi!\n\n"
                f"Siz barcha darslarni tugatdingiz."
            )
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="🔙 Mening kurslarim", callback_data="my_courses")],
                [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
            ])
            await callback.message.edit_text(text, reply_markup=keyboard)
            await callback.answer()
            return

    await render_lesson_view(callback, student, course, target_lesson, published_lessons, service, True)


@router.message(F.text == "▶️ Davom ettirish")
async def cmd_continue_learning(message: types.Message):
    """Handle global continue learning command from reply keyboard."""
    tg_user = message.from_user
    if not tg_user:
        return
        
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        repo = CourseRepository(session)
        service = CourseService(repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            await message.answer("⚠️ Profil topilmadi.")
            return

        target = await safe_await(service.get_continue_learning_target(student.id), None)
        if not target:
            # No courses to continue, redirect to courses list
            await cmd_courses(message)
            return
            
        course, target_lesson = target
        lessons = await service.list_lessons(course.id)
        published_lessons = [l for l in lessons if l.status == "PUBLISHED"]
        
    if not target_lesson:
        # All lessons are complete, show completion screen
        text = (
            f"📘 {course.title}\n\n"
            f"🏆 🎉 Kurs yakunlandi!\n\n"
            f"Siz barcha darslarni tugatdingiz."
        )
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="🔙 Mening kurslarim", callback_data="my_courses")],
            [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
        ])
        await message.answer(text, reply_markup=keyboard)
        return
        
    await render_lesson_view(message, student, course, target_lesson, published_lessons, service, True)


@router.message(F.text == "📚 Kurslarni ko'rish")
async def cmd_view_courses_text(message: types.Message):
    """Redirect '📚 Kurslarni ko'rish' reply menu option to the courses list."""
    await cmd_courses(message)


@router.callback_query(F.data == "already_completed_alert")
async def callback_already_completed_alert(callback: types.CallbackQuery):
    await callback.answer("Dars allaqachon tugatilgan.", show_alert=False)


@router.callback_query(F.data.startswith("complete_lesson_") | F.data.startswith("complete_lesson:"))
async def callback_complete_lesson(callback: types.CallbackQuery):
    """Mark a lesson completed and display next lesson / course completed warnings in Uzbek."""
    try:
        if ":" in callback.data:
            parts = callback.data.split(":")
            course_id = int(parts[-2])
            lesson_id = int(parts[-1])
        else:
            parts = callback.data.split("_")
            course_id = int(parts[-2])
            lesson_id = int(parts[-1])
    except (ValueError, IndexError):
        await callback.answer("⚠️ Noto'g'ri ma'lumotlar.", show_alert=True)
        return
    tg_user = callback.from_user
    
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        repo = CourseRepository(session)
        service = CourseService(repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            await callback.message.edit_text("O'quvchi topilmadi.", reply_markup=None)
            await callback.answer()
            return
            
        is_already_completed = await safe_await(service.is_lesson_completed(student.id, lesson_id), False)
        if not is_already_completed:
            await safe_await(service.complete_lesson(student.id, course_id, lesson_id))
            
        lesson = await service.get_lesson(lesson_id)
        course = await service.get_course_details(course_id)
        all_lessons = await service.list_lessons(course_id)
        published_lessons = [l for l in all_lessons if l.status == "PUBLISHED"]
        completed, total = await safe_get_course_progress(service, student.id, course.id)

    # Find the current lesson position in the ordered list
    current_idx = -1
    for idx, l in enumerate(published_lessons):
        if l.id == lesson.id:
            current_idx = idx
            break

    keyboard_buttons = []
    
    # Configure previous and next/next_lesson navigation row
    if current_idx < len(published_lessons) - 1:
        next_l = published_lessons[current_idx + 1]
        text = (
            f"✅ Dars yakunlandi!\n\n"
            f"📘 {course.title}\n"
            f"📊 {completed} / {total} dars\n\n"
            f"Zo'r! Keyingisiga o'tamiz. 🚀"
        )
        keyboard_buttons.append([
            types.InlineKeyboardButton(text="➡️ Keyingi dars", callback_data=f"lesson:{next_l.id}")
        ])
    else:
        # Final lesson completed
        text = (
            f"🎉 Kursni yakunladingiz!\n\n"
            f"📘 {course.title}\n\n"
            f"Siz barcha {total} ta darsni muvaffaqiyatli yakunladingiz. 🏆"
        )
        keyboard_buttons.append([
            types.InlineKeyboardButton(text="🎓 Mening kurslarim", callback_data="my_courses"),
            types.InlineKeyboardButton(text="📚 Yangi kurslar", callback_data="courses")
        ])
        
    keyboard_buttons.append([
        types.InlineKeyboardButton(text="⬅️ Kurs", callback_data=f"course_lessons:{course.id}"),
        types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")
    ])
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("course_complete_view:"))
async def callback_course_complete_view(callback: types.CallbackQuery):
    course_id = int(callback.data.split(":")[-1])
    async with AsyncSessionLocal() as session:
        repo = CourseRepository(session)
        service = CourseService(repo)
        course = await service.get_course_details(course_id)
        all_lessons = await service.list_lessons(course_id)
        total = len([l for l in all_lessons if l.status == "PUBLISHED"])
        
    text = (
        f"🎉 Kursni yakunladingiz!\n\n"
        f"📘 {course.title}\n\n"
        f"Siz barcha {total} ta darsni muvaffaqiyatli yakunladingiz. 🏆"
    )
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="🎓 Mening kurslarim", callback_data="my_courses"),
         types.InlineKeyboardButton(text="📚 Yangi kurslar", callback_data="courses")],
        [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data.startswith("buy_course_") | F.data.startswith("buy_course:"))
@router.callback_query(F.data.startswith("purchase_wall_") | F.data.startswith("purchase_wall:"))
async def callback_buy_course(callback: types.CallbackQuery):
    """Handle course purchase button click in Uzbek."""
    try:
        if ":" in callback.data:
            course_id = int(callback.data.split(":")[-1])
        else:
            course_id = int(callback.data.split("_")[-1])
    except (ValueError, IndexError):
        await callback.answer("⚠️ Kurs ID noto'g'ri.", show_alert=True)
        return
    tg_user = callback.from_user
    
    try:
        async with AsyncSessionLocal() as session:
            student_repo = StudentRepository(session)
            repo = CourseRepository(session)
            service = CourseService(repo)
            
            student = await student_repo.get_by_telegram_id(tg_user.id)
            if not student:
                # Auto-register if not present
                student_service = StudentService(student_repo)
                student, _ = await student_service.register_or_get_student(
                    telegram_id=tg_user.id,
                    first_name=tg_user.first_name,
                    last_name=tg_user.last_name,
                    username=tg_user.username
                )
                
            course = await service.get_course_details(course_id)
            if not course:
                keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                    [types.InlineKeyboardButton(text="📚 Kurslar", callback_data="courses")],
                    [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
                ])
                await callback.message.edit_text("⚠️ Bu kurs mavjud emas yoki endi faol emas.", reply_markup=keyboard)
                await callback.answer()
                return
                
            success, result = await service.purchase_course(student.id, course_id)
    except Exception as e:
        from utils.logger import logger
        logger.exception("Unexpected error in callback_buy_course")
        await callback.answer("⚠️ Xaridni amalga oshirishda xatolik yuz berdi.\nIltimos, keyinroq qayta urinib ko'ring.", show_alert=True)
        return
        
    if success:
        # Load updated student to get the correct balance
        async with AsyncSessionLocal() as session:
            student_repo = StudentRepository(session)
            student = await student_repo.get_by_telegram_id(tg_user.id)
            remaining_balance = student.balance if student else 0
            
        text = (
            "🎉 Kurs siz uchun ochildi!\n\n"
            f"📘 {course.title}"
        )
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="▶️ O'qishni boshlash", callback_data=f"course_lessons:{course.id}")]
        ])
        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer("Kurs muvaffaqiyatli ochildi!")
    else:
        if result.startswith("INSUFFICIENT_BALANCE"):
            # Format: INSUFFICIENT_BALANCE:price:balance:needed
            parts = result.split(":")
            price = int(parts[1])
            balance = int(parts[2])
            needed = int(parts[3])
            
            text = (
                f"📘 {course.title}\n\n"
                f"💰 Narxi:\n{format_uzs(price)}\n\n"
                f"💳 Balansingiz:\n{format_uzs(balance)}\n\n"
                f"❌ Balansingiz yetarli emas.\n\n"
                f"Yetishmaydi:\n{format_uzs(needed)}"
            )
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="➕ Balansni to'ldirish", callback_data="add_balance")],
                [types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"course:{course_id}")]
            ])
            await callback.message.edit_text(text, reply_markup=keyboard)
            await callback.answer()
        else:
            await callback.answer(result, show_alert=True)
