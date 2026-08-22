from aiogram import Router, types
from bot.keyboards import get_main_menu_keyboard

router = Router(name="fallback_handlers")

@router.message()
async def cmd_fallback(message: types.Message):
    """Handle unknown or unmatched messages safely and present the main menu keyboard."""
    text = "Men bu buyruqni tushunmadim. Iltimos, quyidagi menyudan foydalaning."
    await message.answer(text, reply_markup=get_main_menu_keyboard())
