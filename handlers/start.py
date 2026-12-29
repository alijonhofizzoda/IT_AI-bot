from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

router = Router()
router.message.filter(F.chat.type == 'private')

menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='/dev'), KeyboardButton(text='/teacher')],
        [KeyboardButton(text='/help'), KeyboardButton(text='/start')]
    ],
    resize_keyboard=True
)

@router.message(CommandStart())
async def start(message: Message):
    await message.answer(
        '🤖 <b>Добро пожаловать в IT_AI!</b>\n\n'
        '💻 Developer — пишем код\n'
        '📚 Teacher — учимся программировать\n\n'
        'Выбери режим ниже 🚀',
        parse_mode='HTML',
        reply_markup=menu
    )

@router.message(Command('help'))
async def help_command(message: Message):
    await message.answer('/dev — разработчик\n/teacher — учитель\n/start — начало', reply_markup=menu)