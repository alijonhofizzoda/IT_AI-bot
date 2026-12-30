"""Длинные ответы и копируемые блоки кода Telegram."""
import re
from html import escape
from aiogram.types import BufferedInputFile

LIMIT = 3800


def text_parts(text, limit=LIMIT):
    part = ''
    units = 0
    for char in text:
        size = 2 if ord(char) > 65535 else 1
        if units + size > limit:
            yield part
            part = ''
            units = 0
        part += char
        units += size
    if part:
        yield part


async def send_answer(message, answer):
    # Все символы остаются: текст не обрезается до 4096.
    for i, part in enumerate(re.split(r'```([^\n`]*?)\n(.*?)```', answer, flags=re.S)):
        if i % 3 == 0 and part.strip():
            for chunk in text_parts(part):
                await message.answer(chunk)
        elif i % 3 == 1:
            language = part.strip().lower()
        elif i % 3 == 2:
            if len(part.encode('utf-16-le')) // 2 > LIMIT:
                name = 'code.py' if language in ('py', 'python') else 'code.txt'
                await message.answer_document(BufferedInputFile(part.encode('utf-8'), filename=name),
                                              caption='Проверь код перед использованием.')
            elif part:
                await message.answer('<pre>'+escape(part)+'</pre>', parse_mode='HTML')
