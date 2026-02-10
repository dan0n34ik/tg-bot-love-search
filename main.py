import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from database import DataBase
from config import BOT_TOKEN
from forms import SetLoveForm

# Настраиваем логирование
logging.basicConfig(level=logging.INFO, stream=sys.stdout)

storage = MemoryStorage()
dp = Dispatcher()

# Инициализируем базу данных
db = DataBase("db.sqlite")

# ----- Хэндлеры (обработчики команд) -----


@dp.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    """Обработчик команды /start"""

    user_id = message.from_user.id
    username = message.from_user.username
    db.add_user(user_id, username)

    name = message.from_user.first_name
    start_text = (
        f"Привет, <b>{name}</b>!\n"
        "Этот бот сможет дать тебе ответ на вечный вопрос: \"Любит или не любит\"\n"
        "Напиши /set_love, чтобы зафиксировать нравящегося тебе человека\n"
        "<b>ВНИМАНИЕ!!!</b> Менять этого человека можно только раз в месяц"
    )
    await message.answer(start_text)


@dp.message(Command("help"))
async def cmd_help(message: types.Message, state: FSMContext):
    """Обработчик команды /help"""

    help_text = (
        "Доступные команды:\n"
        "/start - начать работу\n"
        "/help - эта справка\n"
        "/set_love; - зафиксировать нравящегося человека"
    )
    await message.answer(help_text)


@dp.message(Command("set_love"))
async def cmd_set_love(message: types.Message, state: FSMContext):
    """Обработчик команды /set_love\n
       Начинает цепочку действий"""

    await state.set_state(SetLoveForm().waiting_for_username)
    await message.answer("Отлично! Напиши имя пользователя, который тебе нравится (например, @username)")


@dp.message(StateFilter(SetLoveForm.waiting_for_username))
async def process_set_love_usernames(message: types.Message, state: FSMContext):
    """Обработчик username в цепочке set_love"""

    username = message.text.strip()

    if "отмена" in username.lower() or "cancel" in username.lower():
        await state.clear()
        await message("Заполнение отменено")
        return
    if not username.startswith("@"):
        await message.answer("Имя пользователя должно начинаться с @. Напиши имя пользователя заново")
        return
    if len(username) < 5:
        await message.answer("Имя пользователя не может быть таким маленьким. Напиши имя пользователя заново")
        return

    await state.update_data(love_usernames=username[1:])

    await state.set_state(SetLoveForm.waiting_for_confirm)
    await message.answer("Ты уверен, что хочешь зафиксировать свой выбор? Помни, что изменить его можно будет только через месяц")


@dp.message(StateFilter(SetLoveForm.waiting_for_confirm))
async def process_set_love_confirm(message: types.Message, state: FSMContext):
    """Обработка подтверждения в цепочке set_love"""

    text = message.text.strip()
    if "нет" in text.lower() or "отмена" in text.lower():
        await state.clear()
        await message.answer("Заполнение отменено")
        return
    if "да" not in text.lower():
        await message.answer("Пожалуйста, введи только да или нет")
        return

    user_id = message.from_user.id
    data = await state.get_data()
    love_usernames = data["love_usernames"]
    db.set_love(user_id, love_usernames)

    await state.clear()
    await message.answer("Твой выбор сохранен")

    for love_username, love_state in db.check_love(user_id).items():
        if love_state is None:
            await message.answer(f"Пользователь @{love_username} еще не пользуется ботом или не выбрал нравящегося человека. Посоветуй ему бота и сможешь узнать о взаимности своих чувств")
        elif love_state == False:
            await message.answer(f"К сожалению, твои чувства к @{love_username} не взаимны")
        else:
            await message.answer(f"Похдравляю! Твои чувства к @{love_username} взаимны")
            await send_message(f"Поздравляю! Твои чувства к @{db.get_username_by_user_id(user_id)} оказались взаимны")


async def send_message(username: str, text: str):
    user_id = db.get_user_id_by_username(username)
    try:
        await bot.send_message(user_id, text)
    except Exception as err:
        logging.error(f"Failed to send to {user_id}: {err}")


@dp.message()
async def handle_other_messages(message: types.Message):
    """Обработчик для любых других текстовых сообщений."""

    # Простой пример обработки
    if "привет" in message.text.lower():
        await message.answer("И тебе привет! 😊")


# ----- Основная функция запуска -----
async def main():
    # Запускаем опрос серверов Telegram (polling)
    await dp.start_polling(bot)


if __name__ == "__main__":
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    asyncio.run(main())
