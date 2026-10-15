from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from database.queries import MovieDB, UserDB
from states.states import Search
from utils.texts import get_text

router = Router()

@router.message(Command("search"))
@router.message(F.text.in_(["🔍 Qidirish", "🔍 Поиск", "🔍 Search"]))
async def search_start(message: Message, state: FSMContext):
    user = await UserDB.get(message.from_user.id)
    await message.answer(get_text("search_prompt", user["language"]))
    await state.set_state(Search.query)


@router.message(Search.query)
async def search_query(message: Message, state: FSMContext):
    user = await UserDB.get(message.from_user.id)
    lang = user["language"]
    
    results = await MovieDB.search(message.text, limit=15)
    if not results:
        await message.answer(get_text("no_results", lang))
    else:
        text = f"🔍 <b>Topildi ({len(results)}):</b>\n\n"
        for m in results:
            text += f"🎬 <b>{m['title']}</b> ({m['year']})\n   📥 Kod: <code>{m['code']}</code>\n\n"
        await message.answer(text)
    
    await state.clear()
