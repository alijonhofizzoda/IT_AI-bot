"""Настройки и профиль одного пользователя."""
from database import db


async def get_user(user_id):
    await db.pool.execute(
        'INSERT INTO users(telegram_id) VALUES($1) ON CONFLICT DO NOTHING', user_id
    )
    return await db.pool.fetchrow(
        'SELECT * FROM users WHERE telegram_id=$1', user_id
    )


async def set_language(user_id, language):
    await get_user(user_id)
    await db.pool.execute('UPDATE users SET language=$2 WHERE telegram_id=$1',
                          user_id, language)


async def set_mode(user_id, mode):
    await get_user(user_id)
    await db.pool.execute('UPDATE users SET mode=$2 WHERE telegram_id=$1',
                          user_id, mode)


async def set_hint_step(user_id, step):
    await get_user(user_id)
    await db.pool.execute('UPDATE users SET hint_step=$2 WHERE telegram_id=$1',
                          user_id, step)


async def delete_user(user_id):
    await db.pool.execute('DELETE FROM users WHERE telegram_id=$1', user_id)
