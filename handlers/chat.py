from services.menu_labels import aliases, label
import ast
from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram import Bot
from io import BytesIO

from languages import languages, ui
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.utils.chat_action import ChatActionMiddleware
from services.ai_service import ask_ai, UNAVAILABLE
from services.user_state import modes, hint_steps, interview_steps, change_mode, change_hint
from services.formatting import send_answer
from services.static_review import ruff_report
from services.privacy import contains_secret
from aiogram.exceptions import TelegramAPIError

router = Router()
router.message.filter(F.chat.type == 'private')
router.message.middleware(ChatActionMiddleware())

@router.message(Command('dev'))
@router.message(F.text.in_(aliases('dev')))
async def dev(message: Message):
    await change_mode(message.from_user.id, 'Developer')
    await message.answer(ui(message.from_user, 'dev'))

@router.message(Command('teacher'))
@router.message(F.text.in_(aliases('teacher')))
async def teacher(message: Message):
    await change_mode(message.from_user.id, 'Teacher')
    await message.answer(ui(message.from_user, 'teacher'))

@router.message(F.text)
async def chat(message: Message):
    mode = modes.get(message.from_user.id, 'Developer')
    lang = languages.get(message.from_user.id, 'auto')
    user_id = message.from_user.id
    step = interview_steps.get(user_id, 1) if mode == 'Interview' else hint_steps.get(user_id, 1)
    async def notify(position):
        await message.answer(f'⏳ Твой запрос в очереди (позиция {position}).')
    record_id = None
    def on_saved(value):
        nonlocal record_id
        record_id = value
    preview_message = None
    async def stream_preview(text):
        nonlocal preview_message
        preview = '💬 IT_AI отвечает…\n' + text[-1500:]
        try:
            if preview_message is None:
                preview_message = await message.answer(preview)
            else:
                await preview_message.edit_text(preview)
        except TelegramAPIError:
            pass
    request = message.text
    if mode == 'Review' and not contains_secret(request) and ('\n' in request or 'print(' in request or '=' in request):
        try:
            ast.parse(request)
            diagnostics = await ruff_report(request)
            await send_answer(message, diagnostics)
            request += '\n\nСтатическая диагностика:\n' + diagnostics
        except SyntaxError:
            pass
    answer = await ask_ai(request, mode, user_id, lang, hint_step=step, notify=notify,
                          on_saved=on_saved, stream_notify=stream_preview)
    await send_answer(message, answer)
    if preview_message:
        try:
            await preview_message.delete()
        except TelegramAPIError:
            pass
    if record_id is not None:
        buttons = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text='👍', callback_data=f'rate:{record_id}:1'),
            InlineKeyboardButton(text='👎', callback_data=f'rate:{record_id}:-1'),
            InlineKeyboardButton(text='⭐ Сохранить', callback_data=f'save:{record_id}')
        ]])
        await message.answer('Оцени или сохрани ответ:', reply_markup=buttons)
    if mode == 'Hint' and answer != UNAVAILABLE and not answer.startswith(('IT_AI занят', 'Похоже, в тексте')):
        await change_hint(user_id, min(step + 1, 4))
        await message.answer(f'Шаг подсказки: {step}/4')
    if mode == 'Interview' and answer != UNAVAILABLE:
        if step >= 5:
            interview_steps.pop(user_id, None)
            await change_mode(user_id, 'Teacher')
        else:
            interview_steps[user_id] = step + 1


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
    if contains_secret(code):
        await message.answer('Удали токены и пароли из файла перед отправкой.')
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
    if name.endswith('.py') and mode == 'Review':
        diagnostics=await ruff_report(code)
        await send_answer(message,diagnostics)
        error += '\n'+diagnostics
    text = question + error + '\n\n' + code
    answer = await ask_ai(text, mode, message.from_user.id, lang, remember=False)
    await send_answer(message, answer)