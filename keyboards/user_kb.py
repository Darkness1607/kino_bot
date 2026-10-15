from aiogram.types import InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from utils.texts import get_text

def main_menu(lang="uz"):
    kb = ReplyKeyboardBuilder()
    kb.row(KeyboardButton(text=get_text("btn_search", lang)),
           KeyboardButton(text=get_text("btn_top", lang)))
    kb.row(KeyboardButton(text=get_text("btn_new", lang)),
           KeyboardButton(text=get_text("btn_genres", lang)))
    kb.row(KeyboardButton(text=get_text("btn_favorites", lang)),
           KeyboardButton(text=get_text("btn_history", lang)))
    kb.row(KeyboardButton(text=get_text("btn_referral", lang)),
           KeyboardButton(text=get_text("btn_settings", lang)))
    return kb.as_markup(resize_keyboard=True)

async def subscription_kb(channels):
    kb = InlineKeyboardBuilder()
    for ch in channels:
        kb.row(InlineKeyboardButton(text="📢 Obuna bo'ling", url=ch["url"]))
    kb.row(InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_sub"))
    return kb.as_markup()

def movie_actions(code, is_favorite=False):
    kb = InlineKeyboardBuilder()
    fav_text = "💔 O'chirish" if is_favorite else "❤️ Sevimli"
    kb.row(
        InlineKeyboardButton(text=fav_text, callback_data=f"fav:{code}"),
        InlineKeyboardButton(text="⭐️ Baholash", callback_data=f"rate:{code}")
    )
    kb.row(InlineKeyboardButton(text="🔗 Ulashish", switch_inline_query=str(code)))
    return kb.as_markup()

def rating_kb(code):
    kb = InlineKeyboardBuilder()
    for i in range(1, 6):
        kb.add(InlineKeyboardButton(text=f"{i}⭐️", callback_data=f"setrate:{code}:{i}"))
    kb.adjust(5)
    kb.row(InlineKeyboardButton(text=f"6⭐️", callback_data=f"setrate:{code}:6"),
           InlineKeyboardButton(text=f"7⭐️", callback_data=f"setrate:{code}:7"),
           InlineKeyboardButton(text=f"8⭐️", callback_data=f"setrate:{code}:8"),
           InlineKeyboardButton(text=f"9⭐️", callback_data=f"setrate:{code}:9"),
           InlineKeyboardButton(text=f"🔟", callback_data=f"setrate:{code}:10"))
    return kb.as_markup()

def language_kb():
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="🇺🇿 O'zbek", callback_data="lang:uz"),
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
        InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en")
    )
    return kb.as_markup()

def genres_kb():
    genres = ["Jangari", "Komediya", "Drama", "Fantastika", "Qo'rqinchli", 
              "Detektiv", "Romantik", "Multfilm", "Triller", "Tarixiy"]
    kb = InlineKeyboardBuilder()
    for g in genres:
        kb.add(InlineKeyboardButton(text=g, callback_data=f"genre:{g}"))
    kb.adjust(2)
    return kb.as_markup()

def pagination_kb(current_page, total_pages, prefix):
    kb = InlineKeyboardBuilder()
    buttons = []
    if current_page > 1:
        buttons.append(InlineKeyboardButton(text="⬅️", callback_data=f"{prefix}:{current_page-1}"))
    buttons.append(InlineKeyboardButton(text=f"{current_page}/{total_pages}", callback_data="ignore"))
    if current_page < total_pages:
        buttons.append(InlineKeyboardButton(text="➡️", callback_data=f"{prefix}:{current_page+1}"))
    kb.row(*buttons)
    return kb.as_markup()
