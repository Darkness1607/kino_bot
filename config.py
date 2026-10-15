import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN")
    ADMINS: list = list(map(int, os.getenv("ADMINS", "").split(",")))
    CHANNELS: list = os.getenv("CHANNELS", "").split(",")
    PRIVATE_CHANNEL_ID: int = int(os.getenv("PRIVATE_CHANNEL_ID", 0))
    DB_NAME: str = os.getenv("DB_NAME", "kino.db")
    LOG_CHANNEL: int = int(os.getenv("LOG_CHANNEL", 0))

config = Config()
