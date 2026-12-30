"""Очередь: одна генерация для Telegram-бота за раз."""
import asyncio
from contextlib import asynccontextmanager

lock = asyncio.Lock()
waiting = 0
MAX_REQUESTS = 12


class QueueFull(Exception):
    pass


@asynccontextmanager
async def slot(notify=None):
    global waiting
    if waiting >= MAX_REQUESTS:
        raise QueueFull()
    waiting += 1
    try:
        if waiting > 1 and notify:
            await notify(waiting)
        async with lock:
            yield
    finally:
        waiting -= 1
