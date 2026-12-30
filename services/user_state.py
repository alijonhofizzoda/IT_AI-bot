"""Текущие настройки пользователя в памяти процесса."""
from languages import languages
from database import db, users_repo

modes = {}
hint_steps = {}
interview_steps = {}
loaded = set()


async def load_state(user_id):
    if db.pool is None:
        return
    if user_id not in loaded:
        row = await users_repo.get_user(user_id)
        languages[user_id] = row['language']
        modes[user_id] = row['mode']
        hint_steps[user_id] = row['hint_step']
        loaded.add(user_id)


async def change_mode(user_id, mode):
    modes[user_id] = mode
    if db.pool:
        await users_repo.set_mode(user_id, mode)


async def change_language(user_id, lang):
    languages[user_id] = lang
    if db.pool:
        await users_repo.set_language(user_id, lang)


async def change_hint(user_id, step):
    hint_steps[user_id] = step
    if db.pool:
        await users_repo.set_hint_step(user_id, step)
