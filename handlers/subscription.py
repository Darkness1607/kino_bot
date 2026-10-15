from aiogram import Bot
from database.queries import ChannelDB

async def get_unsub_channels(bot: Bot, user_id: int):
    channels = await ChannelDB.all()
    if not channels:
        return []
    
    unsubbed = []
    for ch in channels:
        try:
            member = await bot.get_chat_member(ch["channel_id"], user_id)
            if member.status in ("left", "kicked"):
                unsubbed.append(dict(ch))
        except:
            unsubbed.append(dict(ch))
    return unsubbed


async def check_subscription(bot: Bot, user_id: int) -> bool:
    return len(await get_unsub_channels(bot, user_id)) == 0
