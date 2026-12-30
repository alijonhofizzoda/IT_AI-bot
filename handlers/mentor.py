from services.menu_labels import aliases, label
"""Новые режимы, диалоги и управление собственной историей."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database import db, messages_repo, users_repo
from services.user_state import change_mode, change_hint, modes, hint_steps, loaded
from services.ai_service import histories
from handlers.learning import clear_learning
from handlers.advanced import clear_advanced
from handlers.screenshot import clear_ocr
from languages import languages
from services.formatting import send_answer

router = Router()
router.message.filter(F.chat.type == 'private')
pending_delete = set()


@router.message(Command('error'))
@router.message(F.text.in_(aliases('error')))
async def error_mode(message: Message):
    await change_mode(message.from_user.id, 'Error')
    await message.answer('🐞 Пришли текст ошибки и код. Объясню причину, исправление и как избежать ошибки.')


@router.message(Command('review'))
@router.message(F.text.in_(aliases('review')))
async def review_mode(message: Message):
    await change_mode(message.from_user.id, 'Review')
    await message.answer('🔍 Пришли код или файл. Проверю логику, имена и предложу улучшения.')


@router.message(Command('hint'))
@router.message(F.text.in_(aliases('hint')))
async def hint_mode(message: Message):
    await change_mode(message.from_user.id, 'Hint')
    await change_hint(message.from_user.id, 1)
    await message.answer('💡 Пришли задачу. Начну с наводящего вопроса; попроси следующую подсказку, когда готов.')


@router.message(Command('new'))
@router.message(F.text.in_(aliases('new')))
async def new_dialog(message: Message):
    user_id = message.from_user.id
    if db.pool:
        await messages_repo.new_dialog(user_id)
    histories.pop(user_id, None)
    await change_mode(user_id, 'Developer')
    await change_hint(user_id, 1)
    await message.answer('✅ Новый диалог. Предыдущий контекст не используется.')


@router.message(Command('history'))
@router.message(F.text.in_(aliases('history')))
async def history(message: Message):
    if not db.pool:
        await message.answer('Постоянная история пока недоступна. Подключи PostgreSQL.')
        return
    rows = await messages_repo.list_dialogs(message.from_user.id)
    if not rows:
        await message.answer('Диалогов пока нет.')
        return
    text = '📚 Твои последние диалоги\n'
    for row in rows:
        mark = ' (текущий)' if row['active'] else ''
        text += f"\n/dialog {row['id']} — {row['total']} сообщений{mark}"
    await message.answer(text)


@router.message(Command('dialog'))
async def dialog(message: Message):
    parts = message.text.split()
    if not db.pool or len(parts) != 2 or not parts[1].isdigit():
        await message.answer('Сначала /history, затем /dialog НОМЕР.')
        return
    dialog_id = int(parts[1])
    if dialog_id > 9223372036854775807:
        await message.answer('Неверный номер.')
        return
    user_id = message.from_user.id
    if not await messages_repo.open_dialog(user_id, dialog_id):
        await message.answer('Диалог не найден.')
        return
    await message.answer('Диалог открыт. Последние сообщения:')
    for row in await messages_repo.recent_messages(user_id, dialog_id):
        role = 'Ты' if row['role'] == 'user' else 'IT_AI'
        await send_answer(message, role+': '+row['content'])


@router.message(Command('delete_data'))
async def delete_data(message: Message):
    pending_delete.add(message.from_user.id)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text='Удалить мои данные', callback_data='itai_delete_yes'),
        InlineKeyboardButton(text='Отмена', callback_data='itai_delete_no')
    ]])
    await message.answer('Удалить всю твою историю и настройки? Если ты владелец группы, она также будет удалена. Это нельзя отменить.', reply_markup=keyboard)


@router.callback_query(F.data.in_(['itai_delete_yes','itai_delete_no']))
async def confirm_delete(callback: CallbackQuery):
    await callback.answer()
    user_id = callback.from_user.id
    if user_id not in pending_delete:
        return
    pending_delete.discard(user_id)
    if callback.data == 'itai_delete_no':
        await callback.message.answer('Отменено.')
        return
    if db.pool:
        await users_repo.delete_user(user_id)
    else:
        import os
        if os.getenv('DATABASE_URL'):
            await callback.message.answer('База сейчас недоступна. Повтори удаление после подключения.')
            return
    histories.pop(user_id, None)
    modes.pop(user_id, None)
    hint_steps.pop(user_id, None)
    languages.pop(user_id, None)
    loaded.discard(user_id)
    clear_learning(user_id)
    clear_advanced(user_id)
    clear_ocr(user_id)
    await callback.message.answer('✅ Твои данные в IT_AI удалены. Историю сообщений в Telegram можно очистить отдельно.')
