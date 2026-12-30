import asyncio
from io import BytesIO

from aiogram import Bot, Router, F
from aiogram.exceptions import TelegramAPIError
from aiogram.types import Message
from aiogram.utils.chat_action import ChatActionMiddleware

from languages import languages
from services.ai_service import ask_ai
from services.large_files import MAX_TELEGRAM_BYTES, select_part, part_request
from services.user_state import modes
from services.formatting import send_answer

router = Router()
router.message.filter(F.chat.type == 'private')
router.message.middleware(ChatActionMiddleware())

# Ограничиваем число больших загрузок и запросов к локальной модели.
busy = asyncio.Lock()


@router.message(F.document, F.document.file_size > 8000)
async def review_large_file(message: Message, bot: Bot):
    doc = message.document
    name = (doc.file_name or '').lower()
    if not name.endswith(('.py', '.js', '.html', '.css', '.sql')):
        await message.answer('Отправь текстовый файл с кодом.')
        return
    if doc.file_size > MAX_TELEGRAM_BYTES:
        await message.answer('Файл больше 20 МБ. Используй локальный агент.')
        return
    if (message.caption or '').strip() == '/fix':
        await message.answer('Для /fix пока нужен Python-файл до 8 КБ.')
        return
    if busy.locked():
        await message.answer('IT_AI уже проверяет большой файл. Попробуй чуть позже.')
        return

    async with busy:
        try:
            number, question = part_request(message.caption)
            buffer = BytesIO()
            await bot.download(doc, destination=buffer)
            raw = buffer.getvalue()
            if len(raw) > MAX_TELEGRAM_BYTES:
                await message.answer('Файл больше 20 МБ.')
                return
            code = raw.decode('utf-8-sig')
            part, total = select_part(code, number)
        except UnicodeDecodeError:
            await message.answer('Отправь текстовый файл в UTF-8.')
            return
        except (ValueError, TelegramAPIError, OSError, asyncio.TimeoutError):
            await message.answer('Не удалось прочитать файл или выбран неверный номер части. Попробуй /part 1.')
            return

        user_id = message.from_user.id
        mode = modes.get(user_id, 'Developer')
        lang = languages.get(user_id, 'auto')
        await message.answer(
            f'Анализирую часть {number} из {total}. '
            'Это фрагмент, а не весь файл. Для другой части отправь файл с подписью /part N.'
        )
        request = (question + '\nРассматривай только этот фрагмент. '
                   'Не утверждай, что проверен весь файл. '
                   'Фрагмент может начинаться или заканчиваться внутри строки.\n\n' + part)
        answer = await ask_ai(request, mode, user_id, lang, remember=False)
        if answer.strip():
            await send_answer(message, answer)
