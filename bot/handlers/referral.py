from aiogram import Router, F, types
from config.database import AsyncSessionLocal
from config.settings import settings
from repositories.student import StudentRepository
from repositories.referral import ReferralRepository
from services.referral import ReferralService
from bot.utils import format_uzs

router = Router(name="referral_handlers")

async def show_referral_common(event, tg_user, is_callback=False):
    async with AsyncSessionLocal() as session:
        student_repo = StudentRepository(session)
        referral_repo = ReferralRepository(session)
        referral_service = ReferralService(referral_repo, student_repo)
        
        student = await student_repo.get_by_telegram_id(tg_user.id)
        if not student:
            # Fallback registration
            from services.student import StudentService
            student_service = StudentService(student_repo)
            student, _ = await student_service.register_or_get_student(
                telegram_id=tg_user.id,
                first_name=tg_user.first_name,
                last_name=tg_user.last_name,
                username=tg_user.username
            )

        bot_username = "SkillStarBot"
        if event.bot:
            try:
                bot_user = await event.bot.get_me()
                bot_username = bot_user.username
            except Exception:
                pass
        stats = await referral_service.get_referral_stats(student, bot_username)

    rewards_formatted = format_uzs(stats['rewards_earned'])
    
    text = (
        "🎁 Referal\n\n"
        "Do'stingizni SkillStar'ga taklif qiling\n"
        f"va uning har bir hisob to'ldirishidan {settings.REFERRAL_REWARD_PERCENT}%\n"
        "miqdorida mukofot oling.\n\n"
        "━━━━━━━━━━━━\n\n"
        f"👥 Taklif qilinganlar:\n{stats['referral_count']}\n\n"
        f"💰 Topilgan mukofot:\n{rewards_formatted}\n\n"
        "━━━━━━━━━━━━\n\n"
        "🔗 Sizning havolangiz:\n\n"
        f"`{stats['referral_link']}`\n\n"
        "💡 Qanday ishlaydi?\n\n"
        "1️⃣ Havolangizni do'stingizga yuboring.\n\n"
        "2️⃣ Do'stingiz SkillStar'ga shu havola orqali kiradi.\n\n"
        f"3️⃣ U balansini to'ldirganda, siz uning to'ldirgan\n"
        f"summasidan {settings.REFERRAL_REWARD_PERCENT}% miqdorida mukofot olasiz."
    )
    
    share_url = f"https://t.me/share/url?url={stats['referral_link']}&text=SkillStar'da zamonaviy kasblarni birgalikda o'rganamiz!"
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="📤 Do'stga yuborish", url=share_url)],
        [types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_main_menu_inline")]
    ])
    
    if is_callback:
        await event.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
        await event.answer()
    else:
        await event.answer(text, reply_markup=keyboard, parse_mode="Markdown")

@router.message(F.text.in_({"🎁 Referal", "🎁 Referral"}))
async def cmd_referral(message: types.Message):
    """Show student referral program stats and invite link."""
    tg_user = message.from_user
    if not tg_user:
        return
    await show_referral_common(message, tg_user, is_callback=False)

@router.callback_query(F.data == "referral")
async def callback_referral(callback: types.CallbackQuery):
    """Show student referral program stats and invite link via callback."""
    tg_user = callback.from_user
    if not tg_user:
        return
    await show_referral_common(callback, tg_user, is_callback=True)
