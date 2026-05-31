import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from os import getenv

from db.engine import init_db, async_session
from bot.utils.s3_store import S3Storage

from bot.handlers.user import router as user_router
from bot.handlers.admin import router as admin_router
from bot.middlewares.db import DbSessionMiddleware


logging.basicConfig(level=logging.INFO, stream=sys.stdout)

async def main():
    await init_db()

    storage = S3Storage()
    await storage.init_bucket()
    
    token = getenv("BOT_TOKEN")
    if not token:
        logging.error("BOT_TOKEN не найден в переменных окружения!")
        return

    bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    dp.update.middleware(DbSessionMiddleware(session_maker=async_session))
    
    dp.include_router(admin_router)
    dp.include_router(user_router)
    
    logging.info("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен")
