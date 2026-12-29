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
    await message.answer('Режим Developer включён 💻')

@router.message(Command('teacher'))
async def teacher(message: Message):
    modes[message.from_user.id] = 'Teacher'
    await message.answer('Режим Teacher включён 📚')

@router.message(F.text)
async def chat(message: Message):
    mode = modes.get(message.from_user.id, 'Developer')
    answer = await ask_ai(message.text, mode, message.from_user.id)
    await message.answer(answer[:4096])