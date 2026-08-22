from aiogram import Router, F, types, Bot
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from config.database import AsyncSessionLocal
from config.settings import settings
from repositories.student import StudentRepository
from repositories.balance import BalanceRepository
from services.balance import BalanceService, DuplicatePendingPaymentError
from services.student import StudentService
from bot.keyboards import get_back_keyboard
from bot.errors import ERRORS
from bot.utils import format_uzs

router = Router(name="balance_handlers")

class DepositState(StatesGroup):
    awaiting_amount = State()
    awaiting_screenshot = State()

@router.message(F.text.in_({"💰 Balans", "💰 Balance"}))
async def cmd_balance(message: types.Message):
    """Display student balance screen with action choices in Uzbek."""
    tg_user = message.from_user
    if not tg_user:
        return

    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        balance_repo = BalanceRepository(session)
        balance_service = BalanceService(balance_repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            # Auto-register if student does not exist
            student_service = StudentService(student_repo)
            student, _ = await student_service.register_or_get_student(
                telegram_id=tg_user.id,
                first_name=tg_user.first_name,
                last_name=tg_user.last_name,
                username=tg_user.username
            )
            
        balance = student.balance
        pending = await balance_service.get_pending_payment(student.id)

    text = (
        "💰 Balans\n\n"
        "━━━━━━━━━━━━\n\n"
        f"{format_uzs(balance)}\n\n"
        "━━━━━━━━━━━━\n\n"
        "Balansingiz orqali pullik\n"
        "kurslarni sotib olishingiz mumkin."
    )

    keyboard_buttons = [
        [types.InlineKeyboardButton(text="➕ Balansni to'ldirish", callback_data="add_balance")],
        [types.InlineKeyboardButton(text="📜 Tranzaksiyalar", callback_data="tx_history")]
    ]
    if pending:
        keyboard_buttons.append([types.InlineKeyboardButton(text="⏳ Kutilayotgan to'lov", callback_data="pending_payment")])
    keyboard_buttons.append([types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_main_menu_inline")])
        
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    await message.answer(text, reply_markup=keyboard)

@router.callback_query(F.data == "back_to_balance")
async def callback_back_to_balance(callback: types.CallbackQuery, state: FSMContext):
    """Return to balance dashboard via inline navigation in Uzbek."""
    await state.clear()
    tg_user = callback.from_user
    
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        balance_repo = BalanceRepository(session)
        balance_service = BalanceService(balance_repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        balance = student.balance if student else 0
        pending = await balance_service.get_pending_payment(student.id) if student else None

    text = (
        "💰 Balans\n\n"
        "━━━━━━━━━━━━\n\n"
        f"{format_uzs(balance)}\n\n"
        "━━━━━━━━━━━━\n\n"
        "Balansingiz orqali pullik\n"
        "kurslarni sotib olishingiz mumkin."
    )

    keyboard_buttons = [
        [types.InlineKeyboardButton(text="➕ Balansni to'ldirish", callback_data="add_balance")],
        [types.InlineKeyboardButton(text="📜 Tranzaksiyalar", callback_data="tx_history")]
    ]
    if pending:
        keyboard_buttons.append([types.InlineKeyboardButton(text="⏳ Kutilayotgan to'lov", callback_data="pending_payment")])
    keyboard_buttons.append([types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_main_menu_inline")])
        
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data == "add_balance")
async def callback_add_balance(callback: types.CallbackQuery, state: FSMContext):
    """Prompt the user for deposit amount in Uzbek."""
    tg_user = callback.from_user
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        balance_repo = BalanceRepository(session)
        balance_service = BalanceService(balance_repo)
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if student and await balance_service.get_pending_payment(student.id):
            await callback.answer("⏳ Ushbu to'lov allaqachon tekshirilmoqda.\nYangi screenshot yuborishingiz shart emas.", show_alert=True)
            return

    await state.set_state(DepositState.awaiting_amount)
    text = (
        "💳 Balansni to'ldirish\n\n"
        "Qancha summa to'ldirmoqchisiz?\n\n"
        f"Minimal summa:\n{format_uzs(settings.MIN_DEPOSIT_UZS)}"
    )
    
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="❌ Bekor qilish", callback_data="back_to_balance")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.message(DepositState.awaiting_amount)
async def process_amount_input(message: types.Message, state: FSMContext):
    """Validate amount input and show payment details in Uzbek."""
    text_val = (message.text or "").strip()
    if text_val.startswith("-"):
        await message.answer("❌ Summa noto'g'ri.")
        return
        
    clean_val = text_val.replace(",", "").replace(".", "").replace(" ", "").strip()
    if not clean_val.isdigit():
        await message.answer("❌ Summani raqamda kiriting.")
        return
        
    amount = int(clean_val)
    if amount <= 0:
        await message.answer("❌ Summa noto'g'ri.")
        return
        
    from services.setting import SettingService
    async with AsyncSessionLocal() as session:
        setting_service = SettingService(session)
        min_dep = await setting_service.get_min_deposit_uzs()
        payment_instructions = await setting_service.get_payment_instructions()
        
    if amount < min_dep:
        await message.answer(f"❌ Minimal summa {format_uzs(min_dep)}.")
        return

    await state.update_data(amount=amount)
    await state.set_state(DepositState.awaiting_screenshot)
    
    instructions = (
        "💳 To'lov\n\n"
        f"Summa:\n{format_uzs(amount)}\n\n"
        "━━━━━━━━━━━━\n\n"
        "💳 To'lov uchun karta:\n\n"
        f"{payment_instructions}\n\n"
        "━━━━━━━━━━━━\n\n"
        "1️⃣ Yuqoridagi karta orqali to'lov qiling.\n\n"
        "2️⃣ To'lovni amalga oshirgach,\n"
        "chek yoki screenshotni shu botga yuboring.\n\n"
        "⚠️ Balans faqat to'lov tasdiqlangandan\n"
        "keyin to'ldiriladi."
    )
    
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="❌ Bekor qilish", callback_data="back_to_balance")]
    ])
    
    await message.answer(instructions, reply_markup=keyboard)

@router.message(DepositState.awaiting_screenshot)
async def process_screenshot_input(message: types.Message, state: FSMContext, bot: Bot):
    """Capture screenshot proof, submit request, and alert admins in Uzbek."""
    file_id = None
    if message.photo:
        file_id = message.photo[-1].file_id
    elif message.document and message.document.mime_type.startswith("image/"):
        file_id = message.document.file_id
        
    if not file_id:
        text = (
            "📸 To'lov screenshotini yuboring.\n\n"
            "Screenshotda quyidagilar ko'rinishi kerak:\n\n"
            "- to'lov summasi\n"
            "- to'lov holati\n"
            "- kerakli tasdiqlovchi ma'lumotlar\n\n"
            "⚠️ Faqat haqiqiy to'lovdan keyin screenshot yuboring."
        )
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="❌ Bekor qilish", callback_data="back_to_balance")]
        ])
        await message.answer(text, reply_markup=keyboard)
        return

    data = await state.get_data()
    amount = data.get("amount")
    tg_user = message.from_user

    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        balance_repo = BalanceRepository(session)
        balance_service = BalanceService(balance_repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            await message.answer("Tizim sessiyasi tugadi. Iltimos, /start buyrug'ini qayta yuboring.")
            await state.clear()
            return
            
        try:
            payment = await balance_service.request_deposit(student.id, amount, file_id)
        except DuplicatePendingPaymentError:
            await message.answer(
                "⏳ Ushbu to'lov allaqachon\n"
                "tekshirilmoqda.\n\n"
                "Yangi screenshot yuborishingiz shart emas."
            )
            await state.clear()
            return

    await state.clear()
    
    text = (
        "⏳ To'lov tekshirilmoqda\n\n"
        f"Summa:\n{format_uzs(amount)}\n\n"
        "Status:\n⏳ Tekshirilmoqda\n\n"
        "Admin (@xxwhe) to'lovni tekshiradi.\n\n"
        "Tasdiqlangandan keyin balansingiz\n"
        "avtomatik yangilanadi."
    )
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="💰 Balans", callback_data="back_to_balance")]
    ])
    await message.answer(text, reply_markup=keyboard)

    # Dispatch notifications to all admins
    username_text = f"@{tg_user.username}" if tg_user.username else tg_user.first_name
    admin_caption = (
        f"🛠 To'lov #{payment.id}\n\n"
        f"👤 Student:\n{username_text}\n\n"
        f"💰 Summa:\n{format_uzs(amount)}\n\n"
        f"⏳ Status:\nTekshirilmoqda"
    )
    
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"admin_payment_confirm:{payment.id}"),
            types.InlineKeyboardButton(text="❌ Rad etish", callback_data=f"admin_payment_reject:{payment.id}")
        ]
    ])
    
    for admin_id in settings.ADMIN_TELEGRAM_IDS:
        try:
            await bot.send_photo(
                chat_id=admin_id,
                photo=file_id,
                caption=admin_caption,
                reply_markup=keyboard
            )
        except Exception:
            pass

@router.callback_query(F.data == "tx_history")
async def callback_tx_history(callback: types.CallbackQuery):
    """Render recent transactions history list in Uzbek."""
    tg_user = callback.from_user
    
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        balance_repo = BalanceRepository(session)
        balance_service = BalanceService(balance_repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            await callback.message.edit_text("O'quvchi profili topilmadi.", reply_markup=None)
            await callback.answer()
            return
            
        history = await balance_service.list_transactions(student.id)

    if not history:
        text = (
            "📜 Tranzaksiyalar\n\n"
            "Hozircha tranzaksiyalar mavjud emas.\n\n"
            "Balansdan foydalanishni boshlaganingizda\n"
            "operatsiyalar shu yerda ko'rinadi."
        )
    else:
        text = "📜 Tranzaksiyalar\n\n"
        for i, tx in enumerate(history):
            if i > 0:
                text += "\n━━━━━━━━━━━━\n\n"
            sign = "+" if tx.amount > 0 else ""
            emoji = "🟢" if tx.amount > 0 else "🔴"
            created_str = tx.created_at.strftime('%d.%m.%Y') if (hasattr(tx, 'created_at') and tx.created_at) else ''
            
            # Format UZS
            fmt_amt = format_uzs(abs(tx.amount))
            text += (
                f"{emoji} {sign}{fmt_amt}\n"
                f"{tx.description}\n"
                f"{created_str}"
            )
            
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_balance")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data == "pending_payment")
async def callback_pending_payment(callback: types.CallbackQuery):
    """View active pending payment details in Uzbek."""
    tg_user = callback.from_user
    
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        balance_repo = BalanceRepository(session)
        balance_service = BalanceService(balance_repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            await callback.message.edit_text("O'quvchi profili topilmadi.", reply_markup=None)
            await callback.answer()
            return
            
        pending = await balance_service.get_pending_payment(student.id)

    if not pending:
        text = "⏳ Kutilayotgan to'lov\n\nSizda kutilayotgan to'lov so'rovlari mavjud emas."
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_balance")]
        ])
    else:
        text = (
            "⏳ To'lov tekshirilmoqda\n\n"
            f"Summa:\n{format_uzs(pending.amount)}\n\n"
            "Status:\n⏳ Tekshirilmoqda\n\n"
            "Admin to'lovni tekshiradi.\n\n"
            "Tasdiqlangandan keyin balansingiz\n"
            "avtomatik yangilanadi."
        )
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="💰 Balans", callback_data="back_to_balance")]
        ])
        
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

# --- ADMIN ACTIONS WORKFLOW ---
@router.callback_query(F.data.startswith("admin_confirm_"))
@router.callback_query(F.data.startswith("admin_payment_confirm:"))
async def admin_confirm_payment(callback: types.CallbackQuery, bot: Bot):
    """Process admin's confirm action, update balance, and notify student in Uzbek."""
    try:
        if ":" in callback.data:
            payment_id = int(callback.data.split(":")[-1])
        else:
            payment_id = int(callback.data.split("_")[-1])
    except (ValueError, IndexError):
        await callback.answer("⚠️ Noto'g'ri to'lov IDsi.", show_alert=True)
        return
    admin_tg_id = callback.from_user.id

    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        balance_repo = BalanceRepository(session)
        balance_service = BalanceService(balance_repo)
        
        # Verify admin role against database
        admin_student = await student_repo.get_by_telegram_id(admin_tg_id)
        from models.student import UserRole
        if not admin_student or admin_student.role != UserRole.ADMIN:
            await callback.answer("❌ Ruxsat berilmagan amal.", show_alert=True)
            return
        
        payment, updated, referral_info = await balance_service.confirm_payment(payment_id, admin_tg_id)
        if not updated:
            await callback.answer("⚠️ Bu to'lov allaqachon ko'rib chiqilgan.", show_alert=True)
            if payment:
                from models.payment import PaymentStatus
                status_text = "✅ TASDIQLANDI (Avval ko'rilgan)" if payment.status == PaymentStatus.CONFIRMED else "❌ RAD ETILDI (Avval ko'rilgan)"
                current_caption = callback.message.caption or ""
                if "TASDIQLANDI" not in current_caption and "RAD ETILDI" not in current_caption:
                    new_caption = f"{current_caption}\n\n{status_text}"
                else:
                    new_caption = current_caption
                try:
                    await callback.message.edit_caption(caption=new_caption, reply_markup=None)
                except Exception:
                    pass
            else:
                try:
                    await callback.message.edit_reply_markup(reply_markup=None)
                except Exception:
                    pass
            return
            
        student = await balance_repo.get_student(payment.student_id)
        student_tg_id = student.telegram_id if student else None
        new_balance = student.balance if student else 0

    # Notify student
    if student_tg_id:
        try:
            student_text = (
                "✅ To'lov tasdiqlandi!\n\n"
                f"+{format_uzs(payment.amount)}\n\n"
                f"💰 Balans:\n{format_uzs(new_balance)}"
            )
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="💰 Balans", callback_data="back_to_balance")]
            ])
            await bot.send_message(chat_id=student_tg_id, text=student_text, reply_markup=keyboard)
        except Exception:
            pass

    # Notify referrer if reward was granted
    if referral_info:
        try:
            referrer_text = (
                "🎁 Referal mukofoti!\n\n"
                f"+{format_uzs(referral_info['reward_amount'])}\n\n"
                f"💰 Joriy balans:\n{format_uzs(referral_info['referrer_new_balance'])}"
            )
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="💰 Balans", callback_data="back_to_balance")]
            ])
            await bot.send_message(chat_id=referral_info["referrer_tg_id"], text=referrer_text, reply_markup=keyboard)
        except Exception:
            pass

    # Update admin message text
    username_text = f"@{callback.from_user.username}" if callback.from_user.username else callback.from_user.first_name
    await callback.message.edit_caption(
        caption=f"{callback.message.caption}\n\n✅ TASDIQLANDI (Admin: {username_text})",
        reply_markup=None
    )
    await callback.answer("To'lov muvaffaqiyatli tasdiqlandi!")

@router.callback_query(F.data.startswith("admin_reject_"))
@router.callback_query(F.data.startswith("admin_payment_reject:"))
async def admin_reject_payment(callback: types.CallbackQuery, bot: Bot):
    """Process admin's reject action and notify student in Uzbek."""
    try:
        if ":" in callback.data:
            payment_id = int(callback.data.split(":")[-1])
        else:
            payment_id = int(callback.data.split("_")[-1])
    except (ValueError, IndexError):
        await callback.answer("⚠️ Noto'g'ri to'lov IDsi.", show_alert=True)
        return
    admin_tg_id = callback.from_user.id

    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        balance_repo = BalanceRepository(session)
        balance_service = BalanceService(balance_repo)
        
        # Verify admin role against database
        admin_student = await student_repo.get_by_telegram_id(admin_tg_id)
        from models.student import UserRole
        if not admin_student or admin_student.role != UserRole.ADMIN:
            await callback.answer("❌ Ruxsat berilmagan amal.", show_alert=True)
            return
        
        payment, updated = await balance_service.reject_payment(payment_id, admin_tg_id)
        if not updated:
            await callback.answer("⚠️ Bu to'lov allaqachon ko'rib chiqilgan.", show_alert=True)
            if payment:
                from models.payment import PaymentStatus
                status_text = "✅ TASDIQLANDI (Avval ko'rilgan)" if payment.status == PaymentStatus.CONFIRMED else "❌ RAD ETILDI (Avval ko'rilgan)"
                current_caption = callback.message.caption or ""
                if "TASDIQLANDI" not in current_caption and "RAD ETILDI" not in current_caption:
                    new_caption = f"{current_caption}\n\n{status_text}"
                else:
                    new_caption = current_caption
                try:
                    await callback.message.edit_caption(caption=new_caption, reply_markup=None)
                except Exception:
                    pass
            else:
                try:
                    await callback.message.edit_reply_markup(reply_markup=None)
                except Exception:
                    pass
            return
            
        student = await balance_repo.get_student(payment.student_id)
        student_tg_id = student.telegram_id if student else None

    # Notify student
    if student_tg_id:
        try:
            student_text = (
                "❌ To'lov rad etildi.\n\n"
                "Balansingiz o'zgarmadi."
            )
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="💰 Balans", callback_data="back_to_balance")]
            ])
            await bot.send_message(chat_id=student_tg_id, text=student_text, reply_markup=keyboard)
        except Exception:
            pass

    # Update admin message text
    username_text = f"@{callback.from_user.username}" if callback.from_user.username else callback.from_user.first_name
    await callback.message.edit_caption(
        caption=f"{callback.message.caption}\n\n❌ RAD ETILDI (Admin: {username_text})",
        reply_markup=None
    )
    await callback.answer("To'lov rad etildi.")
