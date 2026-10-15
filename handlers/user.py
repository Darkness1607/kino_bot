from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import Message, CallbackQuery
from database.queries import UserDB, MovieDB, FavoriteDB, HistoryDB, RatingDB
from handlers.subscription import check_subscription, get_unsub_channels
from keyboards.user_kb import (
    main_menu, subscription_kb, movie_actions, 
    rating_kb, language_kb, genres_kb
)
from utils.texts import get_text

router = Router()

@router.message(CommandStart(deep_link=True))
async def start_with_ref(message: Message, command: CommandObject, bot: Bot):
    referrer_id = None
    if command.args and command.args.isdigit():
        referrer_id = int(command.args)
        if referrer_id == message.from_user.id:
            referrer_id = None
    
    is_new = await UserDB.add(
        message.from_user.id,
        message.from_user.full_name,
        message.from_user.username,
        referrer_id
    )
    
    if is_new and referrer_id:
        try:
            await bot.send_message(
                referrer_id,
                f"🎉 Yangi taklif! {message.from_user.full_name} sizning havolangiz orqali kirdi."
            )
        except:
            pass
    
    await _show_start(message, bot)


@router.message(CommandStart())
async def start(message: Message, bot: Bot):
    await UserDB.add(
        message.from_user.id,
        message.from_user.full_name,
        message.from_user.username
    )
    await _show_start(message, bot)


async def _show_start(message: Message, bot: Bot):
    user = await UserDB.get(message.from_user.id)
    lang = user["language"] if user else "uz"
    
    unsubbed = await get_unsub_channels(bot, message.from_user.id)
    if unsubbed:
        return await message.answer(
            get_text("subscribe", lang),
            reply_markup=await subscription_kb(unsubbed)
        )
    
    await message.answer(
        get_text("start", lang, name=message.from_user.first_name),
        reply_markup=main_menu(lang)
    )


@router.callback_query(F.data == "check_sub")
async def check_sub(call: CallbackQuery, bot: Bot):
    user = await UserDB.get(call.from_user.id)
    lang = user["language"]
    
    unsubbed = await get_unsub_channels(bot, call.from_user.id)
    if not unsubbed:
        await call.message.delete()
        await call.message.answer(
            get_text("subscribed", lang),
            reply_markup=main_menu(lang)
        )
    else:
        await call.answer(get_text("not_subscribed", lang), show_alert=True)


@router.message(F.text.regexp(r"^\d+$"))
async def get_movie_handler(message: Message, bot: Bot):
    user = await UserDB.get(message.from_user.id)
    lang = user["language"]
    
    unsubbed = await get_unsub_channels(bot, message.from_user.id)
    if unsubbed:
        return await message.answer(
            get_text("subscribe", lang),
            reply_markup=await subscription_kb(unsubbed)
        )
    
    code = int(message.text)
    movie = await MovieDB.get(code)
    
    if not movie:
        return await message.answer(get_text("movie_not_found", lang))
    
    await MovieDB.increment_views(code)
    await HistoryDB.add(message.from_user.id, code)
    
    is_fav = await FavoriteDB.is_favorite(message.from_user.id, code)
    
    caption = get_text(
        "movie_caption", lang,
        title=movie["title"],
        description=movie["description"] or "—",
        genre=movie["genre"] or "—",
        year=movie["year"] or "—",
        country=movie["country"] or "—",
        views=movie["views"] + 1,
        rating=movie["rating"],
        votes=movie["votes"]
    )
    
    await message.answer_video(
        video=movie["file_id"],
        caption=caption,
        reply_markup=movie_actions(code, is_fav)
    )


@router.callback_query(F.data.startswith("fav:"))
async def toggle_favorite(call: CallbackQuery):
    code = int(call.data.split(":")[1])
    user = await UserDB.get(call.from_user.id)
    lang = user["language"]
    
    if await FavoriteDB.is_favorite(call.from_user.id, code):
        await FavoriteDB.remove(call.from_user.id, code)
        await call.answer(get_text("removed_from_favorites", lang))
        await call.message.edit_reply_markup(reply_markup=movie_actions(code, False))
    else:
        await FavoriteDB.add(call.from_user.id, code)
        await call.answer(get_text("added_to_favorites", lang))
        await call.message.edit_reply_markup(reply_markup=movie_actions(code, True))


@router.callback_query(F.data.startswith("rate:"))
async def rate_movie(call: CallbackQuery):
    code = int(call.data.split(":")[1])
    user = await UserDB.get(call.from_user.id)
    lang = user["language"]
    await call.message.answer(get_text("rate_prompt", lang), reply_markup=rating_kb(code))
    await call.answer()


@router.callback_query(F.data.startswith("setrate:"))
async def set_rating(call: CallbackQuery):
    _, code, rating = call.data.split(":")
    await RatingDB.rate(call.from_user.id, int(code), int(rating))
    user = await UserDB.get(call.from_user.id)
    await call.message.delete()
    await call.answer(get_text("rated", user["language"]), show_alert=True)


# Tepa kinolar
@router.message(F.text.in_(["🔥 TOP kinolar", "🔥 ТОП фильмов", "🔥 TOP movies"]))
async def top_movies(message: Message):
    movies = await MovieDB.top(10)
    if not movies:
        return await message.answer("❌ Hozircha kino yo'q.")
    
    text = "🔥 <b>TOP 10 kinolar:</b>\n\n"
    for i, m in enumerate(movies, 1):
        text += f"{i}. <b>{m['title']}</b> — 👁 {m['views']} | ⭐️ {m['rating']}\n   📥 Kod: <code>{m['code']}</code>\n\n"
    await message.answer(text)


# Yangi kinolar
@router.message(F.text.in_(["🆕 Yangi kinolar", "🆕 Новые фильмы", "🆕 New movies"]))
async def new_movies(message: Message):
    movies = await MovieDB.newest(10)
    if not movies:
        return await message.answer("❌ Hozircha kino yo'q.")
    
    text = "🆕 <b>Yangi kinolar:</b>\n\n"
    for m in movies:
        text += f"🎬 <b>{m['title']}</b> ({m['year']})\n   📥 Kod: <code>{m['code']}</code>\n\n"
    await message.answer(text)


# Janrlar
@router.message(F.text.in_(["🎭 Janrlar", "🎭 Жанры", "🎭 Genres"]))
async def show_genres(message: Message):
    await message.answer("🎭 Janrni tanlang:", reply_markup=genres_kb())


@router.callback_query(F.data.startswith("genre:"))
async def genre_movies(call: CallbackQuery):
    genre = call.data.split(":", 1)[1]
    movies = await MovieDB.by_genre(genre)
    if not movies:
        return await call.answer(f"❌ {genre} janrida kino yo'q", show_alert=True)
    
    text = f"🎭 <b>{genre}</b> janridagi kinolar:\n\n"
    for m in movies[:15]:
        text += f"🎬 <b>{m['title']}</b> — 📥 <code>{m['code']}</code>\n"
    await call.message.answer(text)
    await call.answer()


# Sevimlilar
@router.message(F.text.in_(["❤️ Sevimlilar", "❤️ Избранное", "❤️ Favorites"]))
async def my_favorites(message: Message):
    user = await UserDB.get(message.from_user.id)
    lang = user["language"]
    favs = await FavoriteDB.get_user_favorites(message.from_user.id)
    if not favs:
        return await message.answer(get_text("favorites_empty", lang))
    
    text = "❤️ <b>Sevimli kinolaringiz:</b>\n\n"
    for m in favs:
        text += f"🎬 <b>{m['title']}</b> — 📥 <code>{m['code']}</code>\n"
    await message.answer(text)


# Tarix
@router.message(F.text.in_(["🕐 Tarix", "🕐 История", "🕐 History"]))
async def my_history(message: Message):
    history = await HistoryDB.get_user_history(message.from_user.id)
    if not history:
        return await message.answer("📭 Tarix bo'sh.")
    
    text = "🕐 <b>Oxirgi ko'rilgan kinolar:</b>\n\n"
    for m in history:
        text += f"🎬 <b>{m['title']}</b> — 📥 <code>{m['code']}</code>\n"
    await message.answer(text)


# Referal
@router.message(F.text.in_(["👥 Do'st taklif qilish", "👥 Пригласить друга", "👥 Invite friend"]))
async def referral(message: Message, bot: Bot):
    user = await UserDB.get(message.from_user.id)
    bot_info = await bot.get_me()
    link = f"https://t.me/{bot_info.username}?start={message.from_user.id}"
    
    await message.answer(get_text(
        "referral_text", user["language"],
        link=link,
        count=user["referrals_count"]
    ))


# Tilni o'zgartirish
@router.message(F.text.in_(["⚙️ Sozlamalar", "⚙️ Настройки", "⚙️ Settings"]))
async def settings(message: Message):
    await message.answer("🌐 Tilni tanlang / Choose language:", reply_markup=language_kb())


@router.callback_query(F.data.startswith("lang:"))
async def set_lang(call: CallbackQuery):
    lang = call.data.split(":")[1]
    await UserDB.set_language(call.from_user.id, lang)
    await call.message.delete()
    await call.message.answer(
        get_text("start", lang, name=call.from_user.first_name),
        reply_markup=main_menu(lang)
    )
    await call.answer("✅")
