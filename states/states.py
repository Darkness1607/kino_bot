from aiogram.fsm.state import State, StatesGroup


class AdminPanel(StatesGroup):
    main = State()  # admin asosiy menyuda


class AddMovie(StatesGroup):
    code = State()
    title = State()
    description = State()
    genre = State()
    year = State()
    country = State()
    video = State()


class DeleteMovie(StatesGroup):
    code = State()


class EditMovie(StatesGroup):
    code = State()
    field = State()
    value = State()


class FindMovie(StatesGroup):
    code = State()


class Search(StatesGroup):
    query = State()


class Broadcast(StatesGroup):
    message = State()
    confirm = State()


class AddChannel(StatesGroup):
    channel_id = State()
    title = State()
    url = State()


class RemoveChannel(StatesGroup):
    channel_id = State()


class BanUser(StatesGroup):
    user_id = State()
    reason = State()


class UnbanUser(StatesGroup):
    user_id = State()


class UserInfo(StatesGroup):
    user_id = State()
    search_query = State()  # qidirish uchun


class ChannelsMenu(StatesGroup):
    main = State()


class StatsMenu(StatesGroup):
    main = State()


class ImportMovie(StatesGroup):
    url = State()        # asilmedia URL
    code = State()       # kino kodi
    video = State()      # video fayl