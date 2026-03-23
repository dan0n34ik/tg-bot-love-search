import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from database import DataBase
from config import BOT_TOKEN
from forms import *
from checkers import *
from settings import *
import keyboards

# Настраиваем логирование
logging.basicConfig(level=logging.INFO, stream=sys.stdout)

storage = MemoryStorage()
dp = Dispatcher()

prev_msg = None

# Инициализируем базу данных
db = DataBase("db.sqlite")

# ----- Хэндлеры (обработчики команд) -----


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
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
async def cmd_help(message: types.Message):
    """Обработчик команды /help"""

    help_text = (
        "Доступные команды:\n"
        "/start - начать работу\n"
        "/help - эта справка\n"
        "/set_love - зафиксировать нравящегося человека"
    )
    await message.answer(help_text)


@dp.message(Command("set_love"))
async def cmd_set_love(message: types.Message, state: FSMContext):
    """Обработчик команды /set_love\n
       Начинает цепочку действий"""
    
    global prev_msg

    td = db.get_last_set_love(message.from_user.id)
    if td is None or td.days >= SET_LOVE_TD:
        await state.set_state(SetLoveForm().waiting_for_username)
        prev_msg = await message.answer("Отлично! Напиши имя пользователя, который тебе нравится (например, @username)", reply_markup=keyboards.keyboard_cancel)
    else:
        await message.answer(f"Еще не прошел месяц с твоей прошлой попытки, нужно подождать еще {SET_LOVE_TD - td.days} дней")


@dp.message(StateFilter(SetLoveForm.waiting_for_username))
async def process_set_love_usernames(message: types.Message, state: FSMContext):
    """Обработчик username в цепочке set_love"""

    global prev_msg

    username = message.text
    err_message = await check_set_love_username(username, state)
    if err_message is not None:
        await bot.delete_message(message.chat.id, prev_msg.message_id)
        prev_msg = await message.answer(err_message, reply_markup=keyboards.keyboard_cancel)
        await message.delete()
        return

    await state.update_data(love_usernames=username[1:])

    await state.set_state(SetLoveForm.waiting_for_confirm)
    await bot.delete_message(message.chat.id, prev_msg.message_id)
    prev_msg = await message.answer("Ты уверен, что хочешь зафиксировать свой выбор? Помни, что изменить его можно будет только через месяц", reply_markup=keyboards.keyboard_confirm)


@dp.callback_query(F.data == "btn_cancel")
async def process_callback_cancel(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Заполнение отменено")
    await callback.message.delete()
    await callback.answer()


@dp.callback_query(F.data == "btn_yes", StateFilter(SetLoveForm.waiting_for_confirm))
async def process_callback_set_love_yes(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    username = callback.from_user.username
    data = await state.get_data()
    love_usernames = data["love_usernames"]
    db.set_love(user_id, love_usernames)

    await state.clear()
    await callback.answer()
    await callback.message.answer("Твой выбор сохранен")
    await callback.message.delete()

    for love_username, love_state in db.check_love(user_id).items():
        if love_state is None:
            await callback.message.answer(f"Пользователь @{love_username} еще не пользуется ботом или не выбрал нравящегося человека. Посоветуй ему бота и сможешь узнать о взаимности своих чувств")
        elif love_state == False:
            await callback.message.answer(f"К сожалению, твои чувства к @{love_username} не взаимны")
        else:
            await callback.message.answer(f"Поздравляю! Твои чувства к @{love_username} взаимны")
            await send_message(love_username, f"Поздравляю! Твои чувства к @{username} оказались взаимны")
    
    for loving_username in db.get_loving(username):
        if loving_username not in love_usernames.split(";"):
            await send_message(loving_username, f"К сожалению, твои чувства к @{username} не взаимны")


@dp.message(StateFilter(SetLoveForm.waiting_for_confirm))
async def process_set_love_confirm(message: types.Message, state: FSMContext):
    """Обработка подтверждения в цепочке set_love"""

    global prev_msg

    await bot.delete_message(message.chat.id, prev_msg.message_id)
    prev_msg = await message.answer("Ты уверен, что хочешь зафиксировать свой выбор? Помни, что изменить его можно будет только через месяц", reply_markup=keyboards.keyboard_confirm)
    await message.delete()


@dp.message(Command("del_love"))
async def cmd_del_love(message: types.Message, state: FSMContext):
    """Обработчик команды /del_love\n
       Начинает цепочку действий"""

    global prev_msg

    td = db.get_last_set_love(message.from_user.id)
    if td is None:
        await message.answer("Ты еще не говорил, кто тебе нравится")
    elif td.days >= DEL_LOVE_TD:
        await state.set_state(DelLoveForm().waiting_for_confirm)
        prev_msg = await message.answer("Ты уверен, что хочешь удалить данные о твоих чувтсвах? Помни, что измениить свой выбор можно будет только спустя месяц с прошлого раза", reply_markup=keyboards.keyboard_confirm)
    else:
        await message.answer(f"Еще не прошло 2 недели с твоей прошлой попытки, нужно подождать еще {DEL_LOVE_TD - td.days} дней")


@dp.callback_query(F.data == "btn_yes", StateFilter(DelLoveForm.waiting_for_confirm))
async def process_callback_del_love_yes(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    db.del_love(user_id)
    await state.clear()
    await callback.answer()
    await callback.message.answer("Данные о твоих чувствах удалены")
    await callback.message.delete()

@dp.message(StateFilter(DelLoveForm.waiting_for_confirm))
async def process_del_love_confirm(message: types.Message, state: FSMContext):
    """Обработка подтверждения в цепочке del_love"""

    global prev_msg

    await bot.delete_message(message.chat.id, prev_msg.message_id)
    prev_msg = await message.answer("Ты уверен, что хочешь удалить данные о твоих чувтсвах? Помни, что измениить свой выбор можно будет только спустя месяц с прошлого раза", reply_markup=keyboards.keyboard_confirm)
    await message.delete()


async def send_message(username: str, text: str):
    user_id = db.get_user_id_by_username(username)
    try:
        await bot.send_message(user_id, text)
    except Exception as err:
        logging.error(f"Failed to send to {username}({user_id}): {err}")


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
