import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import config
from database.models import init_db
from handlers import user, admin, search
from middlewares.throttling import ThrottlingMiddleware
from middlewares.ban import BanMiddleware
from middlewares.subscription import SubscriptionMiddleware
from utils.logger import logger


async def on_startup(bot: Bot):
    await init_db()
    logger.info("✅ Database tayyor")


async def main():
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher(storage=MemoryStorage())
    
    # Middlewares
    dp.message.middleware(ThrottlingMiddleware(rate_limit=0.5))
    dp.message.middleware(BanMiddleware())
    dp.callback_query.middleware(BanMiddleware())
    dp.message.middleware(SubscriptionMiddleware())
    dp.callback_query.middleware(SubscriptionMiddleware())
    
    # Routers
    dp.include_router(admin.router)
    dp.include_router(search.router)
    dp.include_router(user.router)
    
    await on_startup(bot)
    logger.info("🚀 Bot ishga tushdi")
    
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("⛔️ Bot to'xtatildi")
