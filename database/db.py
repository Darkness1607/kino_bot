import aiosqlite
from config import config

async def get_db():
    return await aiosqlite.connect(config.DB_NAME)
