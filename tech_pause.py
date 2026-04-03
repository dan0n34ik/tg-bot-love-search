import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from config import *
from settings import CHANNEL_URL

# Настраиваем логирование
logging.basicConfig(level=logging.INFO, stream=sys.stdout)

storage = MemoryStorage()
dp = Dispatcher()


@dp.message()
async def all_messages(message: types.Message):
    """Обработчик всех команд"""

    await message.answer(f"Бот находится временно на техническом перерыве.\nЧтобы узнать подробности можешь перейти в наш канал: {CHANNEL_URL}")

    

# ----- Основная функция запуска -----
async def main():
    # Запускаем опрос серверов Telegram (polling)
    await dp.start_polling(bot)


if __name__ == "__main__":
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    asyncio.run(main())
