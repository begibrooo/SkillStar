from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def get_main_menu_keyboard(is_admin: bool = False, has_active_courses: bool = False, has_any_courses: bool = None) -> ReplyKeyboardMarkup:
    """Returns the persistent main menu reply keyboard in Uzbek."""
    keyboard = [
        [KeyboardButton(text="📚 Kurslar"), KeyboardButton(text="🎓 Mening kurslarim")],
        [KeyboardButton(text="💰 Balans"), KeyboardButton(text="🎁 Referal")],
        [KeyboardButton(text="👤 Profil"), KeyboardButton(text="❓ Yordam")]
    ]
    if is_admin:
        keyboard.append([KeyboardButton(text="🛠 Admin panel")])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_back_keyboard() -> ReplyKeyboardMarkup:
    """Returns a simple keyboard containing a back button to return to the main menu in Uzbek."""
    keyboard = [
        [KeyboardButton(text="🏠 Bosh menyu")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Returns a reply keyboard with a cancel button in Uzbek."""
    keyboard = [
        [KeyboardButton(text="❌ Bekor qilish")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)
