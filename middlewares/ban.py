from aiogram import BaseMiddleware
from aiogram.types import Message
from database.queries import UserDB

class BanMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)
        if user and await UserDB.is_banned(user.id):
            return
        return await handler(event, data)
