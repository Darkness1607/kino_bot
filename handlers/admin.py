import asyncio
from datetime import datetime, timedelta
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, FSInputFile, ReplyKeyboardRemove, CallbackQuery
from aiogram.fsm.context import FSMContext

from config import config
from database.queries import UserDB, MovieDB, ChannelDB
from keyboards.admin_kb import (
    admin_main_kb, cancel_kb, skip_cancel_kb,
    channels_menu_kb, stats_menu_kb, confirm_kb,
    edit_movie_kb, confirm_delete_inline,
    users_list_inline_kb, user_search_results_kb
)
from keyboards.user_kb import main_menu
from states.states import (
    AdminPanel, AddMovie, DeleteMovie, EditMovie, FindMovie,
    Broadcast, AddChannel, RemoveChannel, BanUser, UnbanUser,
    UserInfo, ChannelsMenu, StatsMenu, ImportMovie
)
from utils.backup import create_backup
from utils.scraper import scrape_asilmedia
from utils.logger import logger

router = Router()


def is_admin(user_id):
    return user_id in config.ADMINS


# ════════════════════════════════════════════
# 🚀 ADMIN PANELGA KIRISH
# ════════════════════════════════════════════
@router.message(Command("admin"))
async def admin_start(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return await message.answer("❌ Siz admin emassiz!")
    
    await state.clear()
    await state.set_state(AdminPanel.main)
    await message.answer(
        "👑 <b>Admin panelga xush kelibsiz!</b>\n\n"
        "Pastdagi tugmalardan foydalaning 👇",
        reply_markup=admin_main_kb()
    )


# ════════════════════════════════════════════
# 🚪 ADMINLIKDAN CHIQISH
# ════════════════════════════════════════════
@router.message(F.text == "🚪 Adminlikdan chiqish")
async def admin_exit(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    user = await UserDB.get(message.from_user.id)
    lang = user["language"] if user else "uz"
    await message.answer(
        "✅ Admin paneldan chiqdingiz.",
        reply_markup=main_menu(lang)
    )


# ════════════════════════════════════════════
# ❌ UMUMIY BEKOR QILISH (har qanday holatda)
# ════════════════════════════════════════════
@router.message(F.text == "❌ Bekor qilish")
async def cancel_action(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    await state.set_state(AdminPanel.main)
    await message.answer(
        "✅ Bekor qilindi.",
        reply_markup=admin_main_kb()
    )


# ════════════════════════════════════════════
# 🔙 ORQAGA QAYTISH
# ════════════════════════════════════════════
@router.message(F.text == "🔙 Orqaga")
async def back_to_main(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    await state.set_state(AdminPanel.main)
    await message.answer(
        "👑 <b>Admin panel</b>",
        reply_markup=admin_main_kb()
    )


# ════════════════════════════════════════════
# ➕ KINO QO'SHISH
# ════════════════════════════════════════════
@router.message(F.text == "➕ Kino qo'shish", AdminPanel.main)
async def add_movie_start(message: Message, state: FSMContext):
    await message.answer(
        "🔢 Kino kodini kiriting (raqam):",
        reply_markup=cancel_kb()
    )
    await state.set_state(AddMovie.code)


@router.message(AddMovie.code)
async def add_movie_code(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("❌ Faqat raqam kiriting!")
    
    code = int(message.text)
    existing = await MovieDB.get(code)
    if existing:
        return await message.answer(
            f"⚠️ Bu kod allaqachon band:\n<b>{existing['title']}</b>\n\n"
            "Boshqa kod kiriting:"
        )
    
    await state.update_data(code=code)
    await message.answer("📝 Kino nomini kiriting:")
    await state.set_state(AddMovie.title)


@router.message(AddMovie.title)
async def add_movie_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer(
        "📄 Tavsifini kiriting:",
        reply_markup=skip_cancel_kb()
    )
    await state.set_state(AddMovie.description)


@router.message(AddMovie.description)
async def add_movie_description(message: Message, state: FSMContext):
    desc = None if message.text == "⏭ O'tkazib yuborish" else message.text
    await state.update_data(description=desc)
    await message.answer("🎭 Janrini kiriting (masalan: Jangari):")
    await state.set_state(AddMovie.genre)


@router.message(AddMovie.genre)
async def add_movie_genre(message: Message, state: FSMContext):
    if message.text == "⏭ O'tkazib yuborish":
        await state.update_data(genre=None)
    else:
        await state.update_data(genre=message.text)
    await message.answer("📅 Yilini kiriting (masalan: 2024):")
    await state.set_state(AddMovie.year)


@router.message(AddMovie.year)
async def add_movie_year(message: Message, state: FSMContext):
    if message.text == "⏭ O'tkazib yuborish":
        await state.update_data(year=None)
    elif not message.text.isdigit():
        return await message.answer("❌ Faqat raqam kiriting!")
    else:
        await state.update_data(year=int(message.text))
    await message.answer("🌍 Davlatini kiriting:")
    await state.set_state(AddMovie.country)


@router.message(AddMovie.country)
async def add_movie_country(message: Message, state: FSMContext):
    if message.text == "⏭ O'tkazib yuborish":
        await state.update_data(country=None)
    else:
        await state.update_data(country=message.text)
    await message.answer(
        "🎥 Endi videoni yuboring:",
        reply_markup=cancel_kb()
    )
    await state.set_state(AddMovie.video)


@router.message(AddMovie.video, F.video)
async def add_movie_video(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    
    msg_id = None
    if config.PRIVATE_CHANNEL_ID:
        try:
            sent = await bot.send_video(
                config.PRIVATE_CHANNEL_ID,
                video=message.video.file_id,
                caption=f"#{data['code']} | {data['title']}"
            )
            msg_id = sent.message_id
        except Exception as e:
            logger.error(f"Channel send error: {e}")
    
    await MovieDB.add(
        data["code"], data["title"], data["description"],
        data["genre"], data["year"], data["country"],
        message.video.file_id, msg_id
    )
    
    await message.answer(
        f"✅ <b>Kino muvaffaqiyatli qo'shildi!</b>\n\n"
        f"📥 Kod: <code>{data['code']}</code>\n"
        f"🎬 Nomi: <b>{data['title']}</b>\n"
        f"🎭 Janr: {data['genre'] or '—'}\n"
        f"📅 Yil: {data['year'] or '—'}",
        reply_markup=admin_main_kb()
    )
    await state.clear()
    await state.set_state(AdminPanel.main)


@router.message(AddMovie.video)
async def add_movie_video_invalid(message: Message):
    await message.answer("❌ Iltimos, video yuboring!")


# ════════════════════════════════════════════
# 🗑 KINO O'CHIRISH
# ════════════════════════════════════════════
@router.message(F.text == "🗑 Kino o'chirish", AdminPanel.main)
async def delete_movie_start(message: Message, state: FSMContext):
    await message.answer(
        "🗑 O'chirmoqchi bo'lgan kino kodini kiriting:",
        reply_markup=cancel_kb()
    )
    await state.set_state(DeleteMovie.code)


@router.message(DeleteMovie.code)
async def delete_movie_confirm(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("❌ Faqat raqam!")
    
    code = int(message.text)
    movie = await MovieDB.get(code)
    if not movie:
        await message.answer(
            "❌ Bunday kodli kino topilmadi.",
            reply_markup=admin_main_kb()
        )
        await state.clear()
        await state.set_state(AdminPanel.main)
        return
    
    await message.answer(
        f"⚠️ <b>O'chirishni tasdiqlang:</b>\n\n"
        f"🎬 <b>{movie['title']}</b>\n"
        f"📥 Kod: <code>{movie['code']}</code>\n"
        f"👁 Ko'rishlar: {movie['views']}",
        reply_markup=confirm_delete_inline(code)
    )


@router.callback_query(F.data.startswith("confirm_del:"))
async def confirm_delete(call: CallbackQuery, state: FSMContext):
    code = int(call.data.split(":")[1])
    movie = await MovieDB.get(code)
    if movie:
        await MovieDB.delete(code)
        await call.message.edit_text(f"✅ <b>{movie['title']}</b> o'chirildi.")
    else:
        await call.message.edit_text("❌ Topilmadi.")
    
    await call.message.answer("👑 Admin panel:", reply_markup=admin_main_kb())
    await state.clear()
    await state.set_state(AdminPanel.main)


@router.callback_query(F.data == "cancel_del")
async def cancel_delete(call: CallbackQuery, state: FSMContext):
    await call.message.edit_text("❌ Bekor qilindi.")
    await call.message.answer("👑 Admin panel:", reply_markup=admin_main_kb())
    await state.clear()
    await state.set_state(AdminPanel.main)


# ════════════════════════════════════════════
# ✏️ KINO TAHRIRLASH
# ════════════════════════════════════════════
@router.message(F.text == "✏️ Kinoni tahrirlash", AdminPanel.main)
async def edit_movie_start(message: Message, state: FSMContext):
    await message.answer(
        "✏️ Tahrirlash uchun kino kodini kiriting:",
        reply_markup=cancel_kb()
    )
    await state.set_state(EditMovie.code)


@router.message(EditMovie.code)
async def edit_movie_code(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("❌ Faqat raqam!")
    
    code = int(message.text)
    movie = await MovieDB.get(code)
    if not movie:
        await message.answer(
            "❌ Topilmadi.",
            reply_markup=admin_main_kb()
        )
        await state.clear()
        await state.set_state(AdminPanel.main)
        return
    
    await state.update_data(code=code)
    await message.answer(
        f"🎬 <b>{movie['title']}</b>\n\n"
        f"📝 <b>Tavsif:</b>\n<blockquote expandable>{movie['description'] or '—'}</blockquote>\n"
        f"🎭 Janr: {movie['genre'] or '—'}\n"
        f"📅 Yil: {movie['year'] or '—'}\n"
        f"🌍 Davlat: {movie['country'] or '—'}\n\n"
        f"<b>Nimani tahrirlamoqchisiz?</b>",
        reply_markup=edit_movie_kb()
    )
    await state.set_state(EditMovie.field)


@router.message(EditMovie.field)
async def edit_movie_field(message: Message, state: FSMContext):
    field_map = {
        "📝 Nomini": "title",
        "📄 Tavsifini": "description",
        "🎭 Janrini": "genre",
        "📅 Yilini": "year",
        "🌍 Davlatini": "country",
        "🎥 Videoni": "file_id",
    }
    
    if message.text not in field_map:
        return await message.answer("❌ Tugmalardan tanlang!")
    
    field = field_map[message.text]
    await state.update_data(field=field)
    
    if field == "file_id":
        await message.answer("🎥 Yangi videoni yuboring:", reply_markup=cancel_kb())
    else:
        await message.answer(f"✏️ Yangi qiymatni kiriting:", reply_markup=cancel_kb())
    
    await state.set_state(EditMovie.value)


@router.message(EditMovie.value, F.video)
async def edit_movie_video(message: Message, state: FSMContext):
    data = await state.get_data()
    if data["field"] != "file_id":
        return
    
    import aiosqlite
    async with aiosqlite.connect(config.DB_NAME) as db:
        await db.execute(
            "UPDATE movies SET file_id=? WHERE code=?",
            (message.video.file_id, data["code"])
        )
        await db.commit()
    
    await message.answer(
        "✅ Video yangilandi!",
        reply_markup=admin_main_kb()
    )
    await state.clear()
    await state.set_state(AdminPanel.main)


@router.message(EditMovie.value)
async def edit_movie_value(message: Message, state: FSMContext):
    data = await state.get_data()
    if data["field"] == "file_id":
        return await message.answer("❌ Video yuboring!")
    
    # SQL Injection himoyasi — faqat ruxsat berilgan ustunlar
    ALLOWED_FIELDS = {"title", "description", "genre", "year", "country"}
    if data["field"] not in ALLOWED_FIELDS:
        await message.answer("❌ Xato!", reply_markup=admin_main_kb())
        await state.clear()
        await state.set_state(AdminPanel.main)
        return
    
    value = message.text
    if data["field"] == "year":
        if not value.isdigit():
            return await message.answer("❌ Faqat raqam!")
        value = int(value)
    
    import aiosqlite
    async with aiosqlite.connect(config.DB_NAME) as db:
        await db.execute(
            f"UPDATE movies SET {data['field']}=? WHERE code=?",
            (value, data["code"])
        )
        await db.commit()
    
    await message.answer(
        "✅ Muvaffaqiyatli yangilandi!",
        reply_markup=admin_main_kb()
    )
    await state.clear()
    await state.set_state(AdminPanel.main)


# ════════════════════════════════════════════
# 📥 IMPORT (ASILMEDIA)
# ════════════════════════════════════════════
@router.message(F.text == "📥 Import (AsilMedia)", AdminPanel.main)
async def import_movie_start(message: Message, state: FSMContext):
    await message.answer(
        "🌐 <b>AsilMedia dan import</b>\n\n"
        "Kino sahifasining havolasini yuboring:\n\n"
        "<i>Misol: https://asilmedia.org/18277-olov-qamali-...html</i>",
        reply_markup=cancel_kb()
    )
    await state.set_state(ImportMovie.url)


@router.message(ImportMovie.url)
async def import_movie_url(message: Message, state: FSMContext):
    url = (message.text or "").strip()
    
    # URL tekshirish
    if "asilmedia" not in url:
        return await message.answer(
            "❌ Faqat asilmedia.org yoki asilmedia.net havolasi!\n"
            "Qayta yuboring:"
        )
    
    # Kutish xabari
    wait_msg = await message.answer("⏳ Ma'lumotlar olinmoqda...")
    
    # Scrape
    data = await scrape_asilmedia(url)
    
    if not data or not data.get("title"):
        await wait_msg.delete()
        return await message.answer(
            "❌ Ma'lumotlarni olishda xatolik!\n"
            "Havolani tekshiring va qayta yuboring:"
        )
    
    # Ma'lumotlarni state ga saqlash
    await state.update_data(
        title=data["title"],
        description=data.get("description") or "",
        genre=data.get("genre") or "",
        year=data.get("year"),
        country=data.get("country") or "",
        source_url=url
    )
    
    await wait_msg.delete()
    await message.answer(
        f"✅ <b>Ma'lumotlar olindi!</b>\n\n"
        f"🎬 <b>Nomi:</b> {data['title']}\n"
        f"📅 <b>Yil:</b> {data.get('year') or '—'}\n"
        f"🎭 <b>Janr:</b> {data.get('genre') or '—'}\n"
        f"🌍 <b>Davlat:</b> {data.get('country') or '—'}\n"
        f"📝 <b>Tavsif:</b>\n<blockquote expandable>{data.get('description') or '—'}</blockquote>\n\n"
        f"📥 Endi kino <b>kodini</b> kiriting:",
        reply_markup=cancel_kb()
    )
    await state.set_state(ImportMovie.code)


@router.message(ImportMovie.code)
async def import_movie_code(message: Message, state: FSMContext):
    if not message.text or not message.text.strip().isdigit():
        return await message.answer("❌ Faqat raqam kiriting!")
    
    code = int(message.text.strip())
    
    # Mavjudligini tekshirish
    existing = await MovieDB.get(code)
    if existing:
        return await message.answer(
            f"❌ Bu kod band! ({existing['title']})\n"
            f"Boshqa kod kiriting:"
        )
    
    await state.update_data(code=code)
    await message.answer(
        f"✅ Kod: <code>{code}</code>\n\n"
        f"🎬 Endi <b>video faylni</b> yuboring:",
        reply_markup=cancel_kb()
    )
    await state.set_state(ImportMovie.video)


@router.message(ImportMovie.video, F.video)
async def import_movie_video(message: Message, state: FSMContext):
    data = await state.get_data()
    
    import aiosqlite
    async with aiosqlite.connect(config.DB_NAME) as db:
        await db.execute(
            "INSERT INTO movies (code, title, file_id, description, genre, year, country) VALUES (?,?,?,?,?,?,?)",
            (data["code"], data["title"], message.video.file_id,
             data.get("description", ""), data.get("genre", ""),
             data.get("year"), data.get("country", ""))
        )
        await db.commit()
    
    await message.answer(
        f"✅ <b>Kino muvaffaqiyatli qo'shildi!</b>\n\n"
        f"🎬 {data['title']}\n"
        f"📥 Kod: <code>{data['code']}</code>\n"
        f"📅 Yil: {data.get('year') or '—'}\n"
        f"🎭 Janr: {data.get('genre') or '—'}\n"
        f"🌍 Davlat: {data.get('country') or '—'}",
        reply_markup=admin_main_kb()
    )
    await state.clear()
    await state.set_state(AdminPanel.main)


@router.message(ImportMovie.video)
async def import_movie_video_invalid(message: Message):
    await message.answer("❌ Video fayl yuboring!")


# ════════════════════════════════════════════
# 🔍 KINONI TOPISH (KOD YOKI NOM BILAN)
# ════════════════════════════════════════════
@router.message(F.text == "🔍 Kinoni topish", AdminPanel.main)
async def find_movie_start(message: Message, state: FSMContext):
    await message.answer(
        "📥 Kino <b>kodini</b> (raqam) yoki <b>nomini</b> kiriting: ",
        reply_markup=cancel_kb()
    )
    await state.set_state(FindMovie.code)


@router.message(FindMovie.code)
async def find_movie(message: Message, state: FSMContext):
    query = message.text.strip()
    
    # Raqam kiritilsa — kod bo'yicha qidirish
    if query.isdigit():
        movie = await MovieDB.get(int(query))
        if not movie:
            await message.answer("❌ Bu kodli kino topilmadi.", reply_markup=admin_main_kb())
        else:
            await message.answer_video(
                video=movie["file_id"],
                caption=(
                    f"🎬 <b>{movie['title']}</b>\n\n"
                    f"📥 Kod: <code>{movie['code']}</code>\n"
                    f"📝 <b>Tavsif:</b>\n<blockquote expandable>{movie['description'] or '—'}</blockquote>\n"
                    f"🎭 Janr: {movie['genre'] or '—'}\n"
                    f"📅 Yil: {movie['year'] or '—'}\n"
                    f"🌍 Davlat: {movie['country'] or '—'}\n"
                    f"👁 Ko'rishlar: {movie['views']}\n"
                    f"⭐️ Reyting: {movie['rating']}/10 ({movie['votes']} ovoz)"
                ),
                reply_markup=admin_main_kb()
            )
        await state.clear()
        await state.set_state(AdminPanel.main)
        return
    
    # Matn kiritilsa — nom bo'yicha qidirish
    movies = await MovieDB.search(query, limit=5)
    
    if not movies:
        await message.answer(
            f"❌ \"{query}\" bo'yicha hech narsa topilmadi.",
            reply_markup=admin_main_kb()
        )
        await state.clear()
        await state.set_state(AdminPanel.main)
        return
    
    for movie in movies:
        await message.answer_video(
            video=movie["file_id"],
            caption=(
                f"🎬 <b>{movie['title']}</b>\n\n"
                f"📥 Kod: <code>{movie['code']}</code>\n"
                f"📝 <b>Tavsif:</b>\n<blockquote expandable>{movie['description'] or '—'}</blockquote>\n"
                f"🎭 Janr: {movie['genre'] or '—'}\n"
                f"📅 Yil: {movie['year'] or '—'}\n"
                f"🌍 Davlat: {movie['country'] or '—'}\n"
                f"👁 Ko'rishlar: {movie['views']}\n"
                f"⭐️ Reyting: {movie['rating']}/10 ({movie['votes']} ovoz)"
            ),
            reply_markup=admin_main_kb()
        )

    await state.clear()
    await state.set_state(AdminPanel.main)


# ════════════════════════════════════════════
# 📊 STATISTIKA MENYUSI
# ════════════════════════════════════════════
@router.message(F.text == "📊 Statistika", AdminPanel.main)
async def stats_menu(message: Message, state: FSMContext):
    await message.answer(
        "📊 <b>Statistika bo'limlari:</b>",
        reply_markup=stats_menu_kb()
    )
    await state.set_state(StatsMenu.main)


@router.message(F.text == "📊 Umumiy statistika", StatsMenu.main)
async def stats_total(message: Message):
    users = await UserDB.count()
    movies = await MovieDB.count()
    views = await MovieDB.total_views()
    
    await message.answer(
        f"📊 <b>Umumiy statistika</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{users}</b>\n"
        f"🎬 Kinolar: <b>{movies}</b>\n"
        f"👁 Jami ko'rishlar: <b>{views}</b>"
    )


@router.message(F.text == "📅 Bugungi", StatsMenu.main)
async def stats_today(message: Message):
    today = await UserDB.stats_today()
    await message.answer(f"📅 <b>Bugungi yangi foydalanuvchilar:</b> {today}")


@router.message(F.text == "📆 Haftalik", StatsMenu.main)
async def stats_week(message: Message):
    import aiosqlite
    async with aiosqlite.connect(config.DB_NAME) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM users WHERE joined_at >= datetime('now', '-7 days')"
        ) as cur:
            count = (await cur.fetchone())[0]
    await message.answer(f"📆 <b>Haftalik:</b> {count} ta yangi foydalanuvchi")


@router.message(F.text == "🗓 Oylik", StatsMenu.main)
async def stats_month(message: Message):
    import aiosqlite
    async with aiosqlite.connect(config.DB_NAME) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM users WHERE joined_at >= datetime('now', '-30 days')"
        ) as cur:
            count = (await cur.fetchone())[0]
    await message.answer(f"🗓 <b>Oylik:</b> {count} ta yangi foydalanuvchi")


@router.message(F.text == "🔥 TOP kinolar", StatsMenu.main)
async def stats_top_movies(message: Message):
    movies = await MovieDB.top(10)
    if not movies:
        return await message.answer("❌ Kinolar yo'q.")
    text = "🔥 <b>TOP 10 kinolar:</b>\n\n"
    for i, m in enumerate(movies, 1):
        text += f"{i}. <b>{m['title']}</b> — 👁 {m['views']}\n"
    await message.answer(text)


@router.message(F.text == "👥 TOP foydalanuvchilar", StatsMenu.main)
async def stats_top_users(message: Message):
    import aiosqlite
    async with aiosqlite.connect(config.DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users ORDER BY referrals_count DESC LIMIT 10"
        ) as cur:
            users = await cur.fetchall()
    
    text = "👥 <b>TOP referallar:</b>\n\n"
    for i, u in enumerate(users, 1):
        text += f"{i}. {u['full_name']} — {u['referrals_count']} ta\n"
    await message.answer(text)


# ════════════════════════════════════════════
# 📈 GRAFIK
# ════════════════════════════════════════════
@router.message(F.text == "📈 Grafik", AdminPanel.main)
async def chart_handler(message: Message):
    await message.answer("📈 Grafik tayyorlanmoqda...")
    
    try:
        import matplotlib.pyplot as plt
        plt.rcParams['font.family'] = 'DejaVu Sans'
        
        movies = await MovieDB.top(10)
        if not movies:
            return await message.answer("❌ Ma'lumot yo'q.")
        
        titles = [m['title'][:20] for m in movies]
        views = [m['views'] for m in movies]
        
        plt.figure(figsize=(12, 7))
        bars = plt.barh(titles, views, color='#3498db')
        plt.xlabel("Ko'rishlar soni", fontsize=12)
        plt.title("🔥 TOP 10 KINOLAR", fontsize=14, fontweight='bold')
        plt.gca().invert_yaxis()
        
        for bar, v in zip(bars, views):
            plt.text(v, bar.get_y() + bar.get_height()/2,
                    f' {v}', va='center', fontsize=10)
        
        plt.tight_layout()
        plt.savefig("chart.png", dpi=100)
        plt.close()
        
        await message.answer_photo(
            FSInputFile("chart.png"),
            caption="📈 <b>TOP 10 kinolar grafigi</b>"
        )
    except Exception as e:
        logger.error(f"Chart error: {e}")
        await message.answer(f"❌ Xato: {e}")


# ════════════════════════════════════════════
# 📨 REKLAMA (BROADCAST)
# ════════════════════════════════════════════
@router.message(F.text == "📨 Reklama", AdminPanel.main)
async def broadcast_start(message: Message, state: FSMContext):
    await message.answer(
        "📨 Reklama xabarini yuboring (matn/rasm/video):",
        reply_markup=cancel_kb()
    )
    await state.set_state(Broadcast.message)


@router.message(Broadcast.message)
async def broadcast_preview(message: Message, state: FSMContext):
    await state.update_data(
        chat_id=message.chat.id,
        message_id=message.message_id
    )
    users_count = await UserDB.count()
    await message.answer(
        f"📊 <b>{users_count}</b> ta foydalanuvchiga yuboriladi.\n\n"
        f"Tasdiqlaysizmi?",
        reply_markup=confirm_kb()
    )
    await state.set_state(Broadcast.confirm)


@router.message(F.text == "✅ Tasdiqlash", Broadcast.confirm)
async def broadcast_send(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    users = await UserDB.all_ids()
    
    status = await message.answer(
        f"📤 Yuborilmoqda... 0/{len(users)}",
        reply_markup=ReplyKeyboardRemove()
    )
    
    success, failed = 0, 0
    for i, uid in enumerate(users, 1):
        try:
            await bot.copy_message(uid, data["chat_id"], data["message_id"])
            success += 1
        except:
            failed += 1
        
        if i % 25 == 0:
            try:
                await status.edit_text(f"📤 Yuborilmoqda... {i}/{len(users)}")
            except:
                pass
            await asyncio.sleep(1)
        await asyncio.sleep(0.05)
    
    await message.answer(
        f"✅ <b>Reklama yuborildi!</b>\n\n"
        f"✅ Muvaffaqiyatli: <b>{success}</b>\n"
        f"❌ Xato: <b>{failed}</b>\n"
        f"👥 Jami: <b>{len(users)}</b>",
        reply_markup=admin_main_kb()
    )
    await state.clear()
    await state.set_state(AdminPanel.main)


# ════════════════════════════════════════════
# 📢 KANALLAR BOSHQARUVI
# ════════════════════════════════════════════
@router.message(F.text == "📢 Kanallar", AdminPanel.main)
async def channels_menu(message: Message, state: FSMContext):
    await message.answer(
        "📢 <b>Kanallar boshqaruvi</b>",
        reply_markup=channels_menu_kb()
    )
    await state.set_state(ChannelsMenu.main)


@router.message(F.text == "📋 Kanallar ro'yxati", ChannelsMenu.main)
async def channels_list(message: Message):
    channels = await ChannelDB.all()
    if not channels:
        return await message.answer("❌ Kanallar yo'q.")
    
    text = "📢 <b>Kanallar:</b>\n\n"
    for ch in channels:
        title = ch["title"] or ""
        username = ch["channel_id"] or ""
        title_norm = title.lstrip("@").strip().lower()
        username_norm = username.lstrip("@").strip().lower()
        if title_norm == username_norm or not username_norm:
            text += f"• <b>{title}</b>\n\n"
        else:
            text += f"• <b>{title}</b>\n  <code>{username}</code>\n\n"
    await message.answer(text)


@router.message(F.text == "➕ Kanal qo'shish", ChannelsMenu.main)
async def add_channel_start(message: Message, state: FSMContext):
    await message.answer(
        "📢 Kanal usernameni yuboring (@kanal yoki kanal):",
        reply_markup=cancel_kb()
    )
    await state.set_state(AddChannel.channel_id)


@router.message(AddChannel.channel_id)
async def add_channel_id(message: Message, state: FSMContext, bot: Bot):
    raw = (message.text or "").strip()
    if not raw:
        return await message.answer("❌ Kanal usernameni kiriting!")

    channel_id = raw
    if raw.startswith("https://t.me/"):
        username = raw.split("/")[-1].strip()
        channel_id = f"@{username}" if username else raw
    elif not (raw.startswith("@") or raw.lstrip("-").isdigit()):
        channel_id = f"@{raw}"

    title = channel_id
    url = ""
    try:
        chat = await bot.get_chat(channel_id)
        title = chat.title or chat.username or channel_id
        url = f"https://t.me/{chat.username}" if chat.username else ""
    except Exception:
        if channel_id.startswith("@"):
            url = f"https://t.me/{channel_id[1:]}"

    await ChannelDB.add(channel_id, title, url)
    await message.answer(
        "✅ Kanal qo'shildi!",
        reply_markup=channels_menu_kb()
    )
    await state.set_state(ChannelsMenu.main)




@router.message(F.text == "❌ Kanal o'chirish", ChannelsMenu.main)
async def remove_channel_start(message: Message, state: FSMContext):
    channels = await ChannelDB.all()
    if not channels:
        return await message.answer("❌ Kanallar yo'q.")
    
    text = "📋 <b>Kanallar ro'yxati:</b>\n\n"
    for ch in channels:
        title = ch["title"] or ""
        username = ch["channel_id"] or ""
        title_norm = title.lstrip("@").strip().lower()
        username_norm = username.lstrip("@").strip().lower()
        if title_norm == username_norm or not username_norm:
            text += f"• {title}\n"
        else:
            text += f"• {title} — <code>{username}</code>\n"
    text += "\n❌ O'chirish uchun kanal usernameni yuboring:"
    
    await message.answer(text, reply_markup=cancel_kb())
    await state.set_state(RemoveChannel.channel_id)


@router.message(RemoveChannel.channel_id)
async def remove_channel(message: Message, state: FSMContext):
    raw = (message.text or "").strip()
    if not raw:
        return await message.answer("❌ Kanal usernameni kiriting!")

    channel_id = raw
    if raw.startswith("https://t.me/"):
        username = raw.split("/")[-1].strip()
        channel_id = f"@{username}" if username else raw
    elif not (raw.startswith("@") or raw.lstrip("-").isdigit()):
        channel_id = f"@{raw}"

    await ChannelDB.remove(channel_id)
    await message.answer(
        "✅ Kanal o'chirildi!",
        reply_markup=channels_menu_kb()
    )
    await state.set_state(ChannelsMenu.main)


# ════════════════════════════════════════════
# 🚫 BLOKLASH
# ════════════════════════════════════════════
@router.message(F.text == "🚫 Bloklash", AdminPanel.main)
async def ban_start(message: Message, state: FSMContext):
    await message.answer(
        "🚫 Bloklash uchun foydalanuvchi ID yuboring:",
        reply_markup=cancel_kb()
    )
    await state.set_state(BanUser.user_id)


@router.message(BanUser.user_id)
async def ban_user(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("❌ Faqat raqam!")
    
    uid = int(message.text)
    user = await UserDB.get(uid)
    if not user:
        await message.answer("❌ Bunday foydalanuvchi yo'q.", reply_markup=admin_main_kb())
    else:
        await UserDB.ban(uid)
        await message.answer(
            f"🚫 <b>{user['full_name']}</b> bloklandi!",
            reply_markup=admin_main_kb()
        )
    await state.clear()
    await state.set_state(AdminPanel.main)


# ════════════════════════════════════════════
# ✅ BLOKDAN OCHISH
# ════════════════════════════════════════════
@router.message(F.text == "✅ Blokdan ochish", AdminPanel.main)
async def unban_start(message: Message, state: FSMContext):
    await message.answer(
        "✅ Blokdan ochish uchun ID yuboring:",
        reply_markup=cancel_kb()
    )
    await state.set_state(UnbanUser.user_id)


@router.message(UnbanUser.user_id)
async def unban_user(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("❌ Faqat raqam!")
    
    uid = int(message.text)
    await UserDB.unban(uid)
    await message.answer(
        f"✅ {uid} blokdan ochildi.",
        reply_markup=admin_main_kb()
    )
    await state.clear()
    await state.set_state(AdminPanel.main)


# ════════════════════════════════════════════
# 👤 FOYDALANUVCHI HAQIDA (OPTIMALLASHTIRILGAN)
# ════════════════════════════════════════════
@router.message(F.text == "👤 Foydalanuvchi haqida", AdminPanel.main)
async def user_info_start(message: Message, state: FSMContext):
    users = await UserDB.get_users_paginated(offset=0, limit=8)
    total = await UserDB.count()
    
    if not users:
        return await message.answer(
            "❌ Foydalanuvchilar yo'q.",
            reply_markup=admin_main_kb()
        )
    
    await message.answer(
        f"👥 <b>Foydalanuvchilar ro'yxati</b>\n"
        f"📊 Jami: <b>{total}</b> ta\n\n"
        f"Foydalanuvchini tanlang yoki 🔍 Qidirish tugmasini bosing:",
        reply_markup=users_list_inline_kb(users, page=0)
    )
    await state.set_state(UserInfo.user_id)


# Sahifalash (pagination)
@router.callback_query(F.data.startswith("upage:"), UserInfo.user_id)
async def user_page_navigate(call: CallbackQuery, state: FSMContext):
    page = int(call.data.split(":")[1])
    if page < 0:
        return await call.answer("⛔️ Boshqa sahifa yo'q!", show_alert=False)
    
    per_page = 8
    users = await UserDB.get_users_paginated(offset=page * per_page, limit=per_page)
    total = await UserDB.count()
    
    if not users:
        return await call.answer("⛔️ Boshqa sahifa yo'q!", show_alert=False)
    
    try:
        await call.message.edit_text(
            f"👥 <b>Foydalanuvchilar ro'yxati</b>\n"
            f"📊 Jami: <b>{total}</b> ta\n\n"
            f"Foydalanuvchini tanlang yoki 🔍 Qidirish tugmasini bosing:",
            reply_markup=users_list_inline_kb(users, page=page)
        )
    except Exception:
        pass
    await call.answer()


# Joriy sahifa tugmasi (hech narsa qilmaydi)
@router.callback_query(F.data == "upage_current", UserInfo.user_id)
async def user_page_current(call: CallbackQuery):
    await call.answer()


# Foydalanuvchini tanlash
@router.callback_query(F.data.startswith("uinfo:"), UserInfo.user_id)
async def user_info_selected(call: CallbackQuery, state: FSMContext):
    uid = int(call.data.split(":")[1])
    user = await UserDB.get(uid)
    
    if not user:
        return await call.answer("❌ Foydalanuvchi topilmadi!", show_alert=True)
    
    status = "🚫 Bloklangan" if user["is_banned"] else "✅ Faol"
    username_display = f"@{user['username']}" if user['username'] else "—"
    
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    back_kb = InlineKeyboardBuilder()
    back_kb.row(InlineKeyboardButton(text="📋 Ro'yxatga qaytish", callback_data="upage:0"))
    back_kb.row(InlineKeyboardButton(text="🔙 Admin panel", callback_data="uback"))
    
    try:
        await call.message.edit_text(
            f"👤 <b>Foydalanuvchi ma'lumotlari</b>\n\n"
            f"🆔 ID: <code>{user['user_id']}</code>\n"
            f"👤 Ism: <b>{user['full_name']}</b>\n"
            f"📛 Username: {username_display}\n"
            f"🌐 Til: {user['language']}\n"
            f"👥 Referallar: <b>{user['referrals_count']}</b>\n"
            f"📅 Qo'shilgan: {user['joined_at']}\n"
            f"📊 Holati: {status}",
            reply_markup=back_kb.as_markup()
        )
    except Exception:
        pass
    await call.answer()


# Qidirish boshlash
@router.callback_query(F.data == "usearch", UserInfo.user_id)
async def user_search_start(call: CallbackQuery, state: FSMContext):
    await call.message.answer(
        "🔍 Foydalanuvchi ismini yoki username ni kiriting:",
        reply_markup=cancel_kb()
    )
    await state.set_state(UserInfo.search_query)
    await call.answer()


# Qidiruv natijalarini ko'rsatish
@router.message(UserInfo.search_query)
async def user_search_results(message: Message, state: FSMContext):
    query = message.text.strip()
    
    if query == "❌ Bekor qilish":
        # Ro'yxatga qaytish
        users = await UserDB.get_users_paginated(offset=0, limit=8)
        total = await UserDB.count()
        await message.answer(
            f"👥 <b>Foydalanuvchilar ro'yxati</b>\n"
            f"📊 Jami: <b>{total}</b> ta\n\n"
            f"Foydalanuvchini tanlang yoki 🔍 Qidirish tugmasini bosing:",
            reply_markup=users_list_inline_kb(users, page=0)
        )
        await state.set_state(UserInfo.user_id)
        return
    
    # Agar raqam kiritilsa — to'g'ridan-to'g'ri ID bo'yicha qidirish
    if query.isdigit():
        user = await UserDB.get(int(query))
        if user:
            status = "🚫 Bloklangan" if user["is_banned"] else "✅ Faol"
            username_display = f"@{user['username']}" if user['username'] else "—"
            
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            from aiogram.types import InlineKeyboardButton
            back_kb = InlineKeyboardBuilder()
            back_kb.row(InlineKeyboardButton(text="📋 Ro'yxatga qaytish", callback_data="upage:0"))
            back_kb.row(InlineKeyboardButton(text="🔙 Admin panel", callback_data="uback"))
            
            await message.answer(
                f"👤 <b>Foydalanuvchi ma'lumotlari</b>\n\n"
                f"🆔 ID: <code>{user['user_id']}</code>\n"
                f"👤 Ism: <b>{user['full_name']}</b>\n"
                f"📛 Username: {username_display}\n"
                f"🌐 Til: {user['language']}\n"
                f"👥 Referallar: <b>{user['referrals_count']}</b>\n"
                f"📅 Qo'shilgan: {user['joined_at']}\n"
                f"📊 Holati: {status}",
                reply_markup=back_kb.as_markup()
            )
            await state.set_state(UserInfo.user_id)
            return
    
    # Ism/username bo'yicha qidirish
    users = await UserDB.search_users(query)
    
    await message.answer(
        f"🔍 <b>Qidiruv natijalari:</b> \"{query}\"\n"
        f"📊 Topildi: <b>{len(users)}</b> ta",
        reply_markup=user_search_results_kb(users)
    )
    await state.set_state(UserInfo.user_id)


# Qidiruv natijalari bo'sh callback
@router.callback_query(F.data == "usearch_empty", UserInfo.user_id)
async def user_search_empty(call: CallbackQuery):
    await call.answer("❌ Hech narsa topilmadi", show_alert=False)


# Foydalanuvchini tanlash — qidiruv natijalaridan
@router.callback_query(F.data.startswith("uinfo:"), UserInfo.search_query)
async def user_info_from_search(call: CallbackQuery, state: FSMContext):
    uid = int(call.data.split(":")[1])
    user = await UserDB.get(uid)
    
    if not user:
        return await call.answer("❌ Topilmadi!", show_alert=True)
    
    status = "🚫 Bloklangan" if user["is_banned"] else "✅ Faol"
    username_display = f"@{user['username']}" if user['username'] else "—"
    
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    back_kb = InlineKeyboardBuilder()
    back_kb.row(InlineKeyboardButton(text="📋 Ro'yxatga qaytish", callback_data="upage:0"))
    back_kb.row(InlineKeyboardButton(text="🔙 Admin panel", callback_data="uback"))
    
    try:
        await call.message.edit_text(
            f"👤 <b>Foydalanuvchi ma'lumotlari</b>\n\n"
            f"🆔 ID: <code>{user['user_id']}</code>\n"
            f"👤 Ism: <b>{user['full_name']}</b>\n"
            f"📛 Username: {username_display}\n"
            f"🌐 Til: {user['language']}\n"
            f"👥 Referallar: <b>{user['referrals_count']}</b>\n"
            f"📅 Qo'shilgan: {user['joined_at']}\n"
            f"📊 Holati: {status}",
            reply_markup=back_kb.as_markup()
        )
    except Exception:
        pass
    await state.set_state(UserInfo.user_id)
    await call.answer()


# Orqaga — admin panelga
@router.callback_query(F.data == "uback")
async def user_back_to_admin(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(AdminPanel.main)
    try:
        await call.message.edit_text("👑 <b>Admin panel</b>")
    except Exception:
        pass
    await call.message.answer(
        "👑 <b>Admin panelga qaytdingiz!</b>",
        reply_markup=admin_main_kb()
    )
    await call.answer()


# ════════════════════════════════════════════
# 🎬 BARCHA KINOLAR
# ════════════════════════════════════════════
@router.message(F.text == "🎬 Barcha kinolar", AdminPanel.main)
async def all_movies(message: Message):
    import aiosqlite
    async with aiosqlite.connect(config.DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM movies ORDER BY code DESC LIMIT 50"
        ) as cur:
            movies = await cur.fetchall()
    
    if not movies:
        return await message.answer("❌ Kinolar yo'q.")
    
    text = f"🎬 <b>Oxirgi 50 ta kino:</b>\n\n"
    for m in movies:
        text += f"<code>{m['code']}</code> — {m['title']} (👁 {m['views']})\n"
    
    if len(text) > 4000:
        # Bo'lib yuborish
        chunks = [text[i:i+4000] for i in range(0, len(text), 4000)]
        for chunk in chunks:
            await message.answer(chunk)
    else:
        await message.answer(text)


# ════════════════════════════════════════════
# 💾 BACKUP
# ════════════════════════════════════════════
@router.message(F.text == "💾 Backup", AdminPanel.main)
async def backup_handler(message: Message):
    await message.answer("💾 Backup tayyorlanmoqda...")
    try:
        path = await create_backup()
        await message.answer_document(
            FSInputFile(path),
            caption=f"💾 <b>Database backup</b>\n📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
    except Exception as e:
        await message.answer(f"❌ Xato: {e}")


# ════════════════════════════════════════════
# 📋 LOGLAR
# ════════════════════════════════════════════
@router.message(F.text == "📋 Loglar", AdminPanel.main)
async def logs_handler(message: Message):
    try:
        await message.answer_document(
            FSInputFile("bot.log"),
            caption="📋 Bot loglari"
        )
    except Exception as e:
        await message.answer(f"❌ Log fayli yo'q: {e}")