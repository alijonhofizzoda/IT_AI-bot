"""Диалоги и история. Запросы всегда ограничены пользователем."""
from database import db


async def active_dialog(user_id):
    async with db.pool.acquire() as connection:
        async with connection.transaction():
            await connection.execute(
                'INSERT INTO users(telegram_id) VALUES($1) ON CONFLICT DO NOTHING', user_id
            )
            await connection.fetchval(
                'SELECT telegram_id FROM users WHERE telegram_id=$1 FOR UPDATE', user_id
            )
            dialog = await connection.fetchval(
                'SELECT id FROM dialogs WHERE user_id=$1 AND active', user_id
            )
            if dialog is None:
                dialog = await connection.fetchval(
                    'INSERT INTO dialogs(user_id) VALUES($1) RETURNING id', user_id
                )
            return dialog


async def load_context(user_id):
    dialog = await active_dialog(user_id)
    rows = await db.pool.fetch(
        'SELECT role, content FROM messages WHERE dialog_id=$1 ORDER BY id DESC LIMIT 12',
        dialog
    )
    return dialog, [dict(row) for row in reversed(rows)]


async def save_exchange(user_id, dialog, question, answer):
    # Ничего не сохраняем, если пользователь сменил/удалил диалог во время ответа.
    async with db.pool.acquire() as connection:
        async with connection.transaction():
            exists = await connection.fetchval(
                'SELECT id FROM dialogs WHERE id=$1 AND user_id=$2 AND active FOR UPDATE',
                dialog, user_id
            )
            if not exists:
                return
            await connection.execute(
                'INSERT INTO messages(dialog_id,role,content) VALUES($1,$2,$3)',
                dialog, 'user', question
            )
            return await connection.fetchval(
                'INSERT INTO messages(dialog_id,role,content) VALUES($1,$2,$3) RETURNING id',
                dialog, 'assistant', answer
            )


async def new_dialog(user_id):
    async with db.pool.acquire() as connection:
        async with connection.transaction():
            await connection.execute(
                'INSERT INTO users(telegram_id) VALUES($1) ON CONFLICT DO NOTHING', user_id
            )
            await connection.fetchval(
                'SELECT telegram_id FROM users WHERE telegram_id=$1 FOR UPDATE', user_id
            )
            await connection.execute(
                'UPDATE dialogs SET active=false WHERE user_id=$1 AND active', user_id
            )
            return await connection.fetchval(
                'INSERT INTO dialogs(user_id) VALUES($1) RETURNING id', user_id
            )


async def list_dialogs(user_id):
    return await db.pool.fetch(
        """SELECT d.id, d.created_at, d.active,
           (SELECT count(*) FROM messages m WHERE m.dialog_id=d.id) AS total
           FROM dialogs d WHERE d.user_id=$1 ORDER BY d.id DESC LIMIT 10""", user_id
    )


async def open_dialog(user_id, dialog_id):
    async with db.pool.acquire() as connection:
        async with connection.transaction():
            await connection.fetchval(
                'SELECT telegram_id FROM users WHERE telegram_id=$1 FOR UPDATE', user_id
            )
            target = await connection.fetchval(
                'SELECT id FROM dialogs WHERE user_id=$1 AND id=$2', user_id, dialog_id
            )
            if not target:
                return False
            await connection.execute(
                'UPDATE dialogs SET active=false WHERE user_id=$1 AND active', user_id
            )
            await connection.execute(
                'UPDATE dialogs SET active=true WHERE user_id=$1 AND id=$2', user_id, dialog_id
            )
            return True


async def recent_messages(user_id, dialog_id):
    rows = await db.pool.fetch(
        """SELECT m.role,m.content FROM messages m JOIN dialogs d ON d.id=m.dialog_id
           WHERE d.user_id=$1 AND d.id=$2 ORDER BY m.id DESC LIMIT 12""",
        user_id, dialog_id
    )
    return list(reversed(rows))
