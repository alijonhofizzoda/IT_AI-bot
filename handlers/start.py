from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

router = Router()
router.message.filter(F.chat.type == 'private')

@router.message(CommandStart())
async def start(message: Message):
    await message.answer('Привет! Я ITAI 🤖\nТвой помощник в программировании!\n/help — команды')

@router.message(Command('help'))
async def help_command(message: Message):
    await message.answer('/dev — разработчик\n/teacher — учитель\n/start — начало')