import asyncio
from handlers.large_files import router as large_router
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from handlers.start import router as start_router
from handlers.chat import router as chat_router
from handlers.mentor import router as mentor_router
from handlers.learning import router as learning_router
from handlers.advanced import router as advanced_router
from handlers.course import router as course_router
from handlers.screenshot import router as screenshot_router
from database.db import init_db, close_db
from database.middleware import UserMiddleware

from aiogram.exceptions import TelegramNetworkError

async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.message.outer_middleware(UserMiddleware())
    dp.include_router(start_router)
    dp.include_router(mentor_router)
    dp.include_router(learning_router)
    dp.include_router(advanced_router)
    dp.include_router(course_router)
    dp.include_router(screenshot_router)
    dp.include_router(large_router)
    dp.include_router(chat_router)

    while True:
        try:
            await bot.me()
            break
        except TelegramNetworkError:
            print('Нет связи с Telegram. Повтор через 5 сек...')
            await asyncio.sleep(5)

    await init_db()
    print('ITAI запущен!')
    try:
        await dp.start_polling(bot)
    finally:
        await close_db()
    
if __name__ == '__main__':
    asyncio.run(main())