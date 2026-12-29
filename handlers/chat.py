from languages import languages, ui
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.utils.chat_action import ChatActionMiddleware
from services.ai_service import ask_ai

router = Router()
router.message.filter(F.chat.type == 'private')
router.message.middleware(ChatActionMiddleware())
modes = {}

@router.message(Command('dev'))
async def dev(message: Message):
    modes[message.from_user.id] = 'Developer'
    await message.answer(ui(message.from_user, 'dev'))

@router.message(Command('teacher'))
async def teacher(message: Message):
    modes[message.from_user.id] = 'Teacher'
    await message.answer(ui(message.from_user, 'teacher'))

@router.message(F.text)
async def chat(message: Message):
    mode = modes.get(message.from_user.id, 'Developer')
    lang = languages.get(message.from_user.id, 'auto')
    answer = await ask_ai(message.text, mode, message.from_user.id, lang)
    await message.answer(answer[:4096])