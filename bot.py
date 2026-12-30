import asyncio
from handlers.large_files import router as large_router
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from handlers.start import router as start_router
from handlers.chat import router as chat_router

from aiogram.exceptions import TelegramNetworkError

async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(start_router)
    dp.include_router(large_router)
    dp.include_router(chat_router)

    while True:
        try:
            await bot.me()
            break
        except TelegramNetworkError:
            print('Нет связи с Telegram. Повтор через 5 сек...')
            await asyncio.sleep(5)

    print('ITAI запущен!')
    await dp.start_polling(bot)
    
if __name__ == '__main__':
    asyncio.run(main())