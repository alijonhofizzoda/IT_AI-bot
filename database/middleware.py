from aiogram import BaseMiddleware
from database import db
from services.user_state import load_state, loaded


class UserMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        if event.from_user and event.chat.type == 'private' and db.pool:
            user_id = event.from_user.id
            first = user_id not in loaded
            await load_state(user_id)
            if first:
                await event.answer('История сохраняется в локальной базе. /new — новый диалог; /delete_data — удалить свои данные. Не присылай секреты.')
        return await handler(event, data)
