import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

# Импортируем токен из config.py
from config import BOT_TOKEN

# Настраиваем логирование
logging.basicConfig(level=logging.INFO, stream=sys.stdout)

# Создаем диспетчер
dp = Dispatcher()

# ----- Хэндлеры (обработчики команд) -----

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    """Обработчик команды /start"""
    user_name = message.from_user.full_name
    await message.answer(
        f"Привет, <b>{user_name}</b>! Я бот на aiogram[citation:10].\n"
        "Напиши /help для списка команд."
    )

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """Обработчик команды /help"""
    help_text = (
        "Доступные команды:\n"
        "/start - начать работу\n"
        "/help - эта справка\n"
        "/echo текст - эхо-ответ"
    )
    await message.answer(help_text)

@dp.message(Command("echo"))
async def cmd_echo(message: types.Message):
    """Обработчик команды /echo. Отвечает вашим текстом."""
    # Получаем аргументы после команды /echo
    user_text = message.text[6:].strip()  # Обрезаем "/echo "
    if user_text:
        await message.answer(f"Эхо: {user_text}")
    else:
        await message.answer("Напиши текст после команды /echo")

@dp.message()
async def handle_other_messages(message: types.Message):
    """Обработчик для любых других текстовых сообщений."""
    # Простой пример обработки
    if "привет" in message.text.lower():
        await message.answer("И тебе привет! 😊")

# ----- Основная функция запуска -----
async def main():
    # Создаем объект бота с настройками по умолчанию
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    # Запускаем опрос серверов Telegram (polling)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
