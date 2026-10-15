from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton


# === ASOSIY ADMIN MENYU ===
def admin_main_kb():
    kb = ReplyKeyboardBuilder()
    kb.row(
        KeyboardButton(text="➕ Kino qo'shish"),
        KeyboardButton(text="📥 Import (AsilMedia)")
    )
    kb.row(
        KeyboardButton(text="🗑 Kino o'chirish")
    )
    kb.row(
        KeyboardButton(text="✏️ Kinoni tahrirlash"),
        KeyboardButton(text="🔍 Kinoni topish")
    )
    kb.row(
        KeyboardButton(text="📊 Statistika"),
        KeyboardButton(text="📈 Grafik")
    )
    kb.row(
        KeyboardButton(text="📨 Reklama"),
        KeyboardButton(text="📢 Kanallar")
    )
    kb.row(
        KeyboardButton(text="🚫 Bloklash"),
        KeyboardButton(text="✅ Blokdan ochish")
    )
    kb.row(
        KeyboardButton(text="💾 Backup"),
        KeyboardButton(text="📋 Loglar")
    )
    kb.row(
        KeyboardButton(text="👤 Foydalanuvchi haqida"),
        KeyboardButton(text="🎬 Barcha kinolar")
    )
    kb.row(
        KeyboardButton(text="🚪 Adminlikdan chiqish")
    )
    return kb.as_markup(resize_keyboard=True, input_field_placeholder="Buyruqni tanlang...")


# === BEKOR QILISH TUGMASI ===
def cancel_kb():
    kb = ReplyKeyboardBuilder()
    kb.row(KeyboardButton(text="❌ Bekor qilish"))
    return kb.as_markup(resize_keyboard=True)


# === KINO QO'SHISHDA O'TKAZIB YUBORISH (skip) ===
def skip_cancel_kb():
    kb = ReplyKeyboardBuilder()
    kb.row(
        KeyboardButton(text="⏭ O'tkazib yuborish"),
        KeyboardButton(text="❌ Bekor qilish")
    )
    return kb.as_markup(resize_keyboard=True)


# === KANALLAR BOSHQARUVI MENYUSI ===
def channels_menu_kb():
    kb = ReplyKeyboardBuilder()
    kb.row(
        KeyboardButton(text="➕ Kanal qo'shish"),
        KeyboardButton(text="❌ Kanal o'chirish")
    )
    kb.row(KeyboardButton(text="📋 Kanallar ro'yxati"))
    kb.row(KeyboardButton(text="🔙 Orqaga"))
    return kb.as_markup(resize_keyboard=True)


# === STATISTIKA MENYUSI ===
def stats_menu_kb():
    kb = ReplyKeyboardBuilder()
    kb.row(
        KeyboardButton(text="📊 Umumiy statistika"),
        KeyboardButton(text="📅 Bugungi"),
    )
    kb.row(
        KeyboardButton(text="📆 Haftalik"),
        KeyboardButton(text="🗓 Oylik")
    )
    kb.row(
        KeyboardButton(text="🔥 TOP kinolar"),
        KeyboardButton(text="👥 TOP foydalanuvchilar")
    )
    kb.row(KeyboardButton(text="🔙 Orqaga"))
    return kb.as_markup(resize_keyboard=True)


# === REKLAMA TASDIQLASH ===
def confirm_kb():
    kb = ReplyKeyboardBuilder()
    kb.row(
        KeyboardButton(text="✅ Tasdiqlash"),
        KeyboardButton(text="❌ Bekor qilish")
    )
    return kb.as_markup(resize_keyboard=True)


# === KINO TAHRIRLASH MENYUSI ===
def edit_movie_kb():
    kb = ReplyKeyboardBuilder()
    kb.row(
        KeyboardButton(text="📝 Nomini"),
        KeyboardButton(text="📄 Tavsifini")
    )
    kb.row(
        KeyboardButton(text="🎭 Janrini"),
        KeyboardButton(text="📅 Yilini")
    )
    kb.row(
        KeyboardButton(text="🌍 Davlatini"),
        KeyboardButton(text="🎥 Videoni")
    )
    kb.row(KeyboardButton(text="❌ Bekor qilish"))
    return kb.as_markup(resize_keyboard=True)


# === O'CHIRISH TASDIQLASH (HALI INLINE) ===
def confirm_delete_inline(code):
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="✅ Ha, o'chirilsin", callback_data=f"confirm_del:{code}"),
        InlineKeyboardButton(text="❌ Yo'q", callback_data="cancel_del")
    )
    return kb.as_markup()


# === FOYDALANUVCHILAR RO'YXATI (INLINE) ===
def users_list_inline_kb(users, page=0, per_page=8):
    kb = InlineKeyboardBuilder()
    for u in users:
        name = u['full_name'] or "Nomsiz"
        username = f"@{u['username']}" if u['username'] else ""
        status = "🚫" if u['is_banned'] else ""
        label = f"{status}{name}"
        if username:
            label += f" ({username})"
        # Truncate if too long
        if len(label) > 40:
            label = label[:37] + "..."
        kb.row(InlineKeyboardButton(
            text=label,
            callback_data=f"uinfo:{u['user_id']}"
        ))
    
    # Sahifalash tugmalari — faqat kerak bo'lganda ko'rsatish
    has_prev = page > 0
    has_next = len(users) == per_page  # sahifa to'liq bo'lsa keyingi bor
    
    if has_prev or has_next:
        nav_buttons = []
        if has_prev:
            nav_buttons.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"upage:{page-1}"))
        nav_buttons.append(InlineKeyboardButton(text=f"• {page+1} •", callback_data="upage_current"))
        if has_next:
            nav_buttons.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"upage:{page+1}"))
        kb.row(*nav_buttons)
    
    # Qidirish tugmasi
    kb.row(InlineKeyboardButton(text="🔍 Qidirish", callback_data="usearch"))
    kb.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data="uback"))
    
    return kb.as_markup()


# === QIDIRUV NATIJALARI (INLINE) ===
def user_search_results_kb(users):
    kb = InlineKeyboardBuilder()
    if not users:
        kb.row(InlineKeyboardButton(text="❌ Topilmadi", callback_data="usearch_empty"))
    else:
        for u in users:
            name = u['full_name'] or "Nomsiz"
            username = f"@{u['username']}" if u['username'] else ""
            label = f"{name}"
            if username:
                label += f" ({username})"
            if len(label) > 40:
                label = label[:37] + "..."
            kb.row(InlineKeyboardButton(
                text=label,
                callback_data=f"uinfo:{u['user_id']}"
            ))
    kb.row(InlineKeyboardButton(text="📋 Ro'yxatga qaytish", callback_data="upage:0"))
    kb.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data="uback"))
    return kb.as_markup()