from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from languages import languages, ui

router = Router()
router.message.filter(F.chat.type == 'private')

def keyboard(rows):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=x) for x in row] for row in rows],
        resize_keyboard=True
    )

menu = keyboard([['/dev', '/teacher'], ['/help', '/start'], ['🌐 Language']])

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
    await message.answer(ui(message.from_user, 'start'), reply_markup=menu)

@router.message(Command('help'))
async def help_command(message: Message):
    await message.answer(ui(message.from_user, 'help'), reply_markup=menu)

@router.message(F.text == '🌐 Language')
async def choose_language(message: Message):
    await message.answer('Выбери язык / Забон / Language', reply_markup=language_menu)

@router.message(F.text.in_(list(choices)))
async def change_language(message: Message):
    languages[message.from_user.id] = choices[message.text]
    await message.answer(ui(message.from_user, 'changed'), reply_markup=menu)