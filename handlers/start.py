from services.menu_labels import aliases, label
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from languages import languages, ui
from services.user_state import change_language
from database import db
from services.cloud_backend import cloud_enabled, consented

router = Router()
router.message.filter(F.chat.type == 'private')


def keyboard(rows):
    buttons = []
    for row in rows:
        buttons.append([KeyboardButton(text=text) for text in row])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


menu = keyboard([
    ['💻 Developer', '👨‍🏫 Teacher'],
    ['🐞 Моя ошибка', '🔍 Проверить код'],
    ['💡 Подсказки', '➕ Новый диалог'],
    ['🎯 Задачи', '📝 Мини-тест'],
    ['📈 Прогресс', '⭐ Сохранённое'],
    ['👤 Профиль'],
    ['📚 История', '⚙️ Настройки'],
    ['/files', '/fix'], ['/help', '🌐 Language']
])

def user_menu(user):
    keys=[['dev','teacher'],['error','review'],['hint','new'],['tasks','quiz'],['progress','saved'],['profile'],['history','settings']]
    return keyboard([[label(key,user) for key in row] for row in keys]+[['/files','/fix'],['/help','🌐 Language']])


choices = {
    '🇷🇺 Русский': 'ru',
    '🇹🇯 Тоҷикӣ': 'tg',
    '🇬🇧 English': 'en',
    '🌐 Auto': 'auto'
}

language_menu = keyboard([
    ['🇷🇺 Русский', '🇹🇯 Тоҷикӣ'],
    ['🇬🇧 English', '🌐 Auto']
])


@router.message(CommandStart())
async def start(message: Message):
    await message.answer(ui(message.from_user, 'start'), reply_markup=user_menu(message.from_user))
    if not db.pool:
        await message.answer('История пока хранится в памяти. Для постоянной истории нужна PostgreSQL.')
    if cloud_enabled():
        await cloud_info(message)


@router.message(Command('help'))
async def help_command(message: Message):
    await message.answer(ui(message.from_user, 'help'), reply_markup=user_menu(message.from_user))


@router.message(F.text, Command('files'))
async def files_help(message: Message):
    await message.answer(ui(message.from_user, 'files'), reply_markup=user_menu(message.from_user))


# Только текстовая команда, чтобы не перехватить файл с подписью /fix.
@router.message(F.text, Command('fix'))
async def fix_help(message: Message):
    await message.answer(ui(message.from_user, 'fix'), reply_markup=user_menu(message.from_user))


@router.message(F.text, Command('language'))
@router.message(F.text == '🌐 Language')
async def choose_language(message: Message):
    await message.answer('Выбери язык / Забон / Language', reply_markup=language_menu)


@router.message(F.text.in_(list(choices)))
async def set_language_handler(message: Message):
    await change_language(message.from_user.id, choices[message.text])
    await message.answer(ui(message.from_user, 'changed'), reply_markup=user_menu(message.from_user))


@router.message(F.text.in_(aliases('settings')))
async def settings(message: Message):
    await message.answer('⚙️ Настройки и дополнительные функции. Выбери команду или вернись через /start.', reply_markup=keyboard([['/language','/delete_data'],['/groups','/course'],['/plan','/interview'],['/quiz_ai','/task_ai'],['/start']]))

@router.message(Command('cloud_info'))
async def cloud_info(message: Message):
    if cloud_enabled():
        await message.answer('ИИ работает через Cloudflare. Текущий вопрос (включая присланный код) и инструкция режима отправляются провайдеру. Старые диалоги и профиль не передаются. Не присылай секреты. /cloud_accept — согласиться; /cloud_off — отказаться.')
    else:
        await message.answer('Бот использует локальную модель.')


@router.message(Command('cloud_accept'))
async def cloud_accept(message: Message):
    if cloud_enabled():
        consented.add(message.from_user.id)
        await message.answer('Облачный режим разрешён до перезапуска. /cloud_off — отмена.')
    else:
        await message.answer('Бот использует локальную модель.')


@router.message(Command('cloud_off'))
async def cloud_off(message: Message):
    consented.discard(message.from_user.id)
    await message.answer('Согласие на облачную обработку отозвано.')
