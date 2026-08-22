from aiogram import Router, F, types
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from config.database import AsyncSessionLocal
from config.settings import settings
from repositories.student import StudentRepository
from services.student import StudentService
from services.referral import ReferralService
from repositories.referral import ReferralRepository
from repositories.course import CourseRepository
from services.course import CourseService
from bot.keyboards import get_main_menu_keyboard, get_cancel_keyboard

class SupportStates(StatesGroup):
    awaiting_message = State()

router = Router(name="base_handlers")

@router.message(CommandStart())
async def cmd_start(message: types.Message):
    """Handle /start command. Enforce language preference, dynamic admin options and invite codes."""
    tg_user = message.from_user
    if not tg_user:
        return

    # Extract referral code if present
    args = message.text.split()
    ref_code = args[1] if len(args) > 1 else None

    welcome_text = ""
    ref_message = ""
    is_admin = False
    
    async with AsyncSessionLocal() as session:
        repository = StudentRepository(session)
        student_service = StudentService(repository)
        ref_repo = ReferralRepository(session)
        referral_service = ReferralService(ref_repo, repository)

        # Register or get student using the service method
        res_stud = student_service.register_or_get_student(
            telegram_id=tg_user.id,
            first_name=tg_user.first_name,
            last_name=tg_user.last_name,
            username=tg_user.username
        )
        student, created = await res_stud if hasattr(res_stud, "__await__") else res_stud

        # Determine admin status safely
        try:
            res_admin = student_service.is_admin(tg_user.id)
            val_admin = await res_admin if hasattr(res_admin, "__await__") else res_admin
            if val_admin is True:
                is_admin = True
        except Exception:
            is_admin = False

        # Handle referral invitation logic if newly created and ref_code provided
        if created and ref_code:
            try:
                # Prevent self-referrals or invalid assignments
                if ref_code.startswith("ref_"):
                    ref_code = ref_code.replace("ref_", "")
                
                ref_code = ref_code.strip()
                if ref_code:
                    assigned = await referral_service.assign_referrer(student.id, ref_code)
                    if assigned:
                        ref_message = "\n\n🎁 Taklif havolasi orqali kirdingiz."
                    else:
                        referrer_student = await repository.get_by_referral_code(ref_code)
                        if referrer_student and referrer_student.id == student.id:
                            ref_message = "\n\n⚠️ O'zingizning taklif havolangizdan foydalana olmaysiz."
                        elif not referrer_student:
                            ref_message = "\n\n⚠️ Kiritilgan taklif kodi haqiqiy emas."
            except Exception:
                from utils.logger import logger
                logger.exception("Error processing referral in /start handler")

        # Check if student has active courses
        has_active_courses = False
        has_any_courses = False
        if student:
            course_repo = CourseRepository(session)
            course_service = CourseService(course_repo)
            enrollments = await course_service.repository.get_student_enrollments(student.id)
            has_active_courses = len([e for e in enrollments if e.status == "ACTIVE"]) > 0
            has_any_courses = len(enrollments) > 0
            
            name = student.first_name if student.first_name else "Foydalanuvchi"
            
            if created:
                welcome_text = (
                    "⭐ SkillStar\n\n"
                    "Assalomu alaykum! Xush kelibsiz! 👋\n\n"
                    "SkillStar — bilim olish, kurslarni o'rganish va yangi ko'nikmalarni rivojlantirish uchun Telegramdagi ta'lim platformasi.\n\n"
                    "🚀 O'rganishni boshlashga tayyormisiz?"
                )
                if ref_message:
                    welcome_text += ref_message
                
                keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                    [types.InlineKeyboardButton(text="🚀 Boshlash", callback_data="back_to_main_menu_inline")]
                ])
                await message.answer(welcome_text, reply_markup=keyboard)
                return
            else:
                target = await course_service.get_continue_learning_target(student.id)
                if target:
                    course, next_lesson = target
                    completed, total = await course_service.get_course_progress(student.id, course.id)
                    welcome_text = (
                        f"⭐ SkillStar\n\n"
                        f"Assalomu alaykum, {name}! 👋\n\n"
                        f"Bugun o'rganishga tayyormisiz?\n\n"
                        f"🎯 Davom etayotgan kurs:\n"
                        f"📘 {course.title}\n"
                        f"📊 {completed} / {total} dars"
                    )
                else:
                    welcome_text = (
                        f"⭐ SkillStar\n\n"
                        f"Assalomu alaykum, {name}! 👋\n\n"
                        f"Bugun yangi bilim olish uchun ajoyib kun."
                    )
        else:
            welcome_text = "⭐ SkillStar\n\nAssalomu alaykum! 👋"
     
    if ref_message:
        welcome_text += ref_message

    await message.answer(
        welcome_text, 
        reply_markup=get_main_menu_keyboard(
            is_admin=is_admin, 
            has_active_courses=has_active_courses, 
            has_any_courses=has_any_courses
        )
    )
 
@router.message(F.text.in_({"🏠 Bosh menyu", "🔙 Back to Main Menu"}))
async def cmd_back_to_main(message: types.Message):
    """Handle returning back to the main menu keyboard."""
    tg_user = message.from_user
    if not tg_user:
        return
        
    async with AsyncSessionLocal() as session:
        repository = StudentRepository(session)
        student_service = StudentService(repository)
        course_repo = CourseRepository(session)
        course_service = CourseService(course_repo)
        
        student = await repository.get_by_telegram_id(tg_user.id)
        if not student:
            await message.answer("Siz ro'yxatdan o'tmagansiz. Iltimos, /start buyrug'ini bosing.")
            return
            
        is_admin = False
        try:
            res_admin = student_service.is_admin(tg_user.id)
            val_admin = await res_admin if hasattr(res_admin, "__await__") else res_admin
            if val_admin is True:
                is_admin = True
        except Exception:
            pass
            
        enrollments = await course_service.repository.get_student_enrollments(student.id)
        has_active_courses = len([e for e in enrollments if e.status == "ACTIVE"]) > 0
        has_any_courses = len(enrollments) > 0
        
        name = student.first_name if student.first_name else "Foydalanuvchi"
        target = await course_service.get_continue_learning_target(student.id)
        if target:
            course, next_lesson = target
            completed, total = await course_service.get_course_progress(student.id, course.id)
            menu_text = (
                f"⭐ SkillStar\n\n"
                f"Assalomu alaykum, {name}! 👋\n\n"
                f"Bugun o'rganishga tayyormisiz?\n\n"
                f"🎯 Davom etayotgan kurs:\n"
                f"📘 {course.title}\n"
                f"📊 {completed} / {total} dars"
            )
        else:
            menu_text = (
                f"⭐ SkillStar\n\n"
                f"Assalomu alaykum, {name}! 👋\n\n"
                f"Bugun yangi bilim olish uchun ajoyib kun."
            )
            
        await message.answer(
            menu_text, 
            reply_markup=get_main_menu_keyboard(
                is_admin=is_admin, 
                has_active_courses=has_active_courses, 
                has_any_courses=has_any_courses
            )
        )

@router.message(Command("cancel"))
@router.message(F.text.in_({"❌ Bekor qilish", "/cancel"}))
async def cmd_cancel_global(message: types.Message, state: FSMContext = None):
    """Global text/command cancel handler that clears FSM state and redirects to main menu in Uzbek."""
    if state:
        await state.clear()
    
    tg_user = message.from_user
    if not tg_user:
        return
        
    async with AsyncSessionLocal() as session:
        repository = StudentRepository(session)
        student_service = StudentService(repository)
        course_repo = CourseRepository(session)
        course_service = CourseService(course_repo)
        
        student = await repository.get_by_telegram_id(tg_user.id)
        if not student:
            await message.answer("Siz ro'yxatdan o'tmagansiz. Iltimos, /start buyrug'ini bosing.")
            return
            
        is_admin = False
        try:
            res_admin = student_service.is_admin(tg_user.id)
            val_admin = await res_admin if hasattr(res_admin, "__await__") else res_admin
            if val_admin is True:
                is_admin = True
        except Exception:
            pass
            
        enrollments = await course_service.repository.get_student_enrollments(student.id)
        has_active_courses = len([e for e in enrollments if e.status == "ACTIVE"]) > 0
        has_any_courses = len(enrollments) > 0
        
        await message.answer(
            "Amal bekor qilindi.", 
            reply_markup=get_main_menu_keyboard(
                is_admin=is_admin, 
                has_active_courses=has_active_courses, 
                has_any_courses=has_any_courses
            )
        )

@router.callback_query(F.data == "back_to_main_menu_inline")
async def callback_back_to_main(callback: types.CallbackQuery, state: FSMContext = None):
    """Handle inline back to main menu by updating the message with the dynamic main menu text."""
    if state:
        await state.clear()
    tg_user = callback.from_user
    if not tg_user:
        return
        
    async with AsyncSessionLocal() as session:
        repository = StudentRepository(session)
        student_service = StudentService(repository)
        course_repo = CourseRepository(session)
        course_service = CourseService(course_repo)
        
        student = await repository.get_by_telegram_id(tg_user.id)
        if not student:
            await callback.message.edit_text("Siz ro'yxatdan o'tmagansiz. Iltimos, /start buyrug'ini bosing.")
            await callback.answer()
            return
            
        is_admin = False
        try:
            res_admin = student_service.is_admin(tg_user.id)
            val_admin = await res_admin if hasattr(res_admin, "__await__") else res_admin
            if val_admin is True:
                is_admin = True
        except Exception:
            pass
            
        enrollments = await course_service.repository.get_student_enrollments(student.id)
        has_active_courses = len([e for e in enrollments if e.status == "ACTIVE"]) > 0
        has_any_courses = len(enrollments) > 0
        
        name = student.first_name if student.first_name else "Foydalanuvchi"
        target = await course_service.get_continue_learning_target(student.id)
        if target:
            course, next_lesson = target
            completed, total = await course_service.get_course_progress(student.id, course.id)
            menu_text = (
                f"⭐ SkillStar\n\n"
                f"Assalomu alaykum, {name}! 👋\n\n"
                f"Bugun o'rganishga tayyormisiz?\n\n"
                f"🎯 Davom etayotgan kurs:\n"
                f"📘 {course.title}\n"
                f"📊 {completed} / {total} dars"
            )
        else:
            menu_text = (
                f"⭐ SkillStar\n\n"
                f"Assalomu alaykum, {name}! 👋\n\n"
                f"Bugun yangi bilim olish uchun ajoyib kun."
            )
            
    menu_text += "\n\nKerakli bo'limni tanlash uchun quyidagi menyudan foydalaning 👇"
    
    try:
        await callback.message.delete()
    except Exception:
        pass
    
    await callback.message.answer(
        menu_text,
        reply_markup=get_main_menu_keyboard(
            is_admin=is_admin,
            has_active_courses=has_active_courses,
            has_any_courses=has_any_courses
        )
    )
    await callback.answer()

# --- Help Section ---

def get_help_keyboard() -> types.InlineKeyboardMarkup:
    keyboard = [
        [
            types.InlineKeyboardButton(text="📚 Kurslar haqida", callback_data="help_courses"),
            types.InlineKeyboardButton(text="💰 To'lov haqida", callback_data="help_payments")
        ],
        [
            types.InlineKeyboardButton(text="🎁 Referal haqida", callback_data="help_referral"),
            types.InlineKeyboardButton(text="📖 Darslar haqida", callback_data="help_lessons")
        ],
        [types.InlineKeyboardButton(text="👨💻 Admin bilan bog'lanish", callback_data="help_admin")],
        [types.InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_to_main_menu_inline")]
    ]
    return types.InlineKeyboardMarkup(inline_keyboard=keyboard)

@router.message(F.text == "❓ Yordam")
async def cmd_help(message: types.Message):
    """Show help navigation board in Uzbek."""
    text = (
        "⭐ SkillStar Yordam\n\n"
        "Kerakli bo'limni tanlang:"
    )
    await message.answer(text, reply_markup=get_help_keyboard())

@router.callback_query(F.data == "back_to_help")
async def callback_back_to_help(callback: types.CallbackQuery):
    """Return to help menu dashboard."""
    text = (
        "⭐ SkillStar Yordam\n\n"
        "Kerakli bo'limni tanlang:"
    )
    await callback.message.edit_text(text, reply_markup=get_help_keyboard())
    await callback.answer()

@router.callback_query(F.data == "help_courses")
async def callback_help_courses(callback: types.CallbackQuery):
    text = (
        "📚 Kursni qanday boshlayman?\n\n"
        "Bepul kursni to'g'ridan-to'g'ri boshlashingiz mumkin.\n\n"
        "Pullik kurs uchun avval balansni to'ldirib, kursni sotib olishingiz kerak."
    )
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_help")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data == "help_payments")
async def callback_help_payments(callback: types.CallbackQuery):
    text = (
        "💰 To'lov qanday ishlaydi?\n\n"
        "1. Balansni to'ldirishni tanlang.\n"
        "2. Karta orqali to'lov qiling.\n"
        "3. Screenshotni yuboring.\n"
        "4. Admin (@xxwhe) to'lovni tekshiradi.\n"
        "5. Tasdiqlangandan so'ng balansingiz yangilanadi."
    )
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_help")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data == "help_referral")
async def callback_help_referral(callback: types.CallbackQuery):
    text = (
        "🎁 Referal qanday ishlaydi?\n\n"
        "1. Shaxsiy havolangizni oling.\n"
        "2. Do'stingizga yuboring.\n"
        "3. Do'stingiz shu havola orqali SkillStar'ga kirsin.\n"
        "4. Mavjud referral shartlari bajarilganda mukofot beriladi."
    )
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_help")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data == "help_lessons")
async def callback_help_lessons(callback: types.CallbackQuery):
    text = (
        "📖 Darslar haqida\n\n"
        "Darslar matn, media va amaliy topshiriqlardan iborat bo'lib, ketma-ketlikda taqdim etiladi. Har bir darsni tamomlaganingizdan so'ng, keyingi darsni boshlash imkoniyati ochiladi."
    )
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_help")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

# --- Support Ticket System ---

@router.callback_query(F.data == "help_admin")
async def callback_help_admin(callback: types.CallbackQuery, state: FSMContext):
    """Initiate support message flow."""
    await state.set_state(SupportStates.awaiting_message)
    await callback.message.answer(
        "👨💻 Admin bilan bog'lanish\n\n"
        "Muammoingizni yozib yuboring.\n"
        "Admin imkon qadar tezroq ko'rib chiqadi.",
        reply_markup=get_cancel_keyboard()
    )
    await callback.answer()

@router.message(SupportStates.awaiting_message)
async def process_support_message(message: types.Message, state: FSMContext):
    """Forward user support request message to admins and clean up state."""
    text_content = message.text.strip() if message.text else ""
    if not text_content:
        await message.answer("Iltimos, muammoingizni matn ko'rinishida yozing:")
        return

    tg_user = message.from_user
    name = tg_user.first_name if tg_user else "Noma'lum"
    username = f"@{tg_user.username}" if tg_user and tg_user.username else "mavjud emas"
    tg_id = tg_user.id if tg_user else "N/A"

    admin_notification = (
        "📨 YANGI MUROJAAT!\n\n"
        f"👤 Kimdan: {name}\n"
        f"🔗 Username: {username}\n"
        f"🆔 Telegram ID: {tg_id}\n"
        f"━━━━━━━━━━━━\n\n"
        f"📝 Xabar:\n{text_content}"
    )

    bot = message.bot
    sent_count = 0
    # Loop over admin ids and forward the ticket defensively
    for admin_id in settings.ADMIN_TELEGRAM_IDS:
        try:
            await bot.send_message(chat_id=admin_id, text=admin_notification)
            sent_count += 1
        except Exception:
            pass

    await state.clear()
    
    async with AsyncSessionLocal() as session:
        repository = StudentRepository(session)
        student_service = StudentService(repository)
        course_repo = CourseRepository(session)
        course_service = CourseService(course_repo)
        
        student = await repository.get_by_telegram_id(tg_user.id)
        is_admin = False
        if student:
            try:
                res_admin = student_service.is_admin(tg_user.id)
                val_admin = await res_admin if hasattr(res_admin, "__await__") else res_admin
                if val_admin is True:
                    is_admin = True
            except Exception:
                pass
        
        enrollments = await course_service.repository.get_student_enrollments(student.id) if student else []
        has_active_courses = len([e for e in enrollments if e.status == "ACTIVE"]) > 0
        has_any_courses = len(enrollments) > 0

    await message.answer(
        "✅ Muammoingiz adminlarga yuborildi. Tez orada javob olasiz!",
        reply_markup=get_main_menu_keyboard(
            is_admin=is_admin,
            has_active_courses=has_active_courses,
            has_any_courses=has_any_courses
        )
    )
