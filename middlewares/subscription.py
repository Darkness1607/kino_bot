from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

from config import config
from database.queries import UserDB
from handlers.subscription import get_unsub_channels
from keyboards.user_kb import subscription_kb
from utils.texts import get_text


class SubscriptionMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        if not hasattr(event, "from_user") or not event.from_user:
            return await handler(event, data)

        user_id = event.from_user.id
        if user_id in config.ADMINS:
            return await handler(event, data)

        if isinstance(event, CallbackQuery) and event.data == "check_sub":
            return await handler(event, data)

        if isinstance(event, Message) and event.text and event.text.startswith("/start"):
            return await handler(event, data)

        bot = data.get("bot") or getattr(event, "bot", None)
        if not bot:
            return await handler(event, data)

        user = await UserDB.get(user_id)
        lang = user["language"] if user else "uz"
        unsubbed = await get_unsub_channels(bot, user_id)
        if unsubbed:
            if isinstance(event, CallbackQuery):
                try:
                    await event.answer()
                except Exception:
                    pass
                await event.message.answer(
                    get_text("subscribe", lang),
                    reply_markup=await subscription_kb(unsubbed)
                )
            else:
                await event.answer(
                    get_text("subscribe", lang),
                    reply_markup=await subscription_kb(unsubbed)
                )
            return

        return await handler(event, data)
