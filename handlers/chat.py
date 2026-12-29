import ast
from aiogram.types import BufferedInputFile
from aiogram import Bot
from io import BytesIO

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


@router.message(F.document)
async def review_file(message: Message, bot: Bot):
    doc = message.document
    name = (doc.file_name or '').lower()

    if not name.endswith(('.py', '.js', '.html', '.css', '.sql')):
        await message.answer('Отправь файл с программным кодом.')
        return

    if doc.file_size is None or doc.file_size > 8000:
        await message.answer('Файл слишком большой. Максимум 8 КБ.')
        return

    file = BytesIO()
    await bot.download(doc, destination=file)

    try:
        code = file.getvalue().decode('utf-8-sig')
    except UnicodeDecodeError:
        await message.answer('Не удалось прочитать файл.')
        return
    if message.caption == '/fix':
        if not name.endswith('.py'):
            await message.answer('Пока исправляю только Python-файлы.')
            return
        request = 'Исправь ошибки. Верни только полный Python-код без объяснений и разметки Markdown.'
        fixed = await ask_ai(request + '\n' + code, 'Developer', message.from_user.id, 'auto', remember=False)
        fixed = fixed.strip()
        if fixed.startswith('```') and fixed.endswith('```'):
            fixed = '\n'.join(fixed.splitlines()[1:-1])
        if not fixed.strip():
            await message.answer('ИИ не вернул код. Файл не создан.')
            return
        try:
            ast.parse(fixed)
        except SyntaxError:
            await message.answer('ИИ предложил код с ошибкой. Файл не создан.')
            return
        result = BufferedInputFile(fixed.encode('utf-8'), filename='fixed_' + name)
        await message.answer_document(result, caption='✅ Синтаксис проверен. Проверь логику перед запуском.')
        return
    
    mode = modes.get(message.from_user.id, 'Developer')
    lang = languages.get(message.from_user.id, 'auto')
    question = message.caption or 'Проверь этот код и объясни ошибки.'
    error = ''
    if name.endswith('.py'):
        try:
            ast.parse(code)
        except SyntaxError as e:
            await message.answer(f'Python: строка {e.lineno}: {e.msg}\nОтправь файл с подписью /fix для исправления.')
            return
    text = question + error + '\n\n' + code
    answer = await ask_ai(text, mode, message.from_user.id, lang, remember=False)
    await message.answer(answer[:4096])