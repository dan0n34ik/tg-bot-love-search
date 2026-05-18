import asyncio
import logging
import sys
import datetime as dt
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile
from database import DataBase
from config import *
from forms import *
from checkers import *
from settings import *
from last_message_logger import MessageLogger
import keyboards

# Настраиваем логирование
logging.basicConfig(level=logging.INFO, stream=sys.stdout)

storage = MemoryStorage()
dp = Dispatcher()

# Инициализируем базу данных
db = DataBase(DB_PATH)

msg_logger = MessageLogger()


async def on_startup():
    await db.connect()
    await db.init_db()


async def on_shutdown():
    await db.close()


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    """Обработчик команды /start"""

    user_id = message.from_user.id
    username = message.from_user.username
    if not await db.check_user(user_id):
        await db.add_user(user_id, username)

    ref_link = await db.get_ref_link(user_id)
    start_text = (
        "🤫 Тссс... Этот бот знает <b>ответ</b> на твой <b>главный вопрос</b>.\n\n"

        "Хочешь узнать, <b>нравишься ли</b> ты кому-то? 💘\n"
        "Всё просто:\n\n"

        "1. Укажи @username того, либо же той, кто занимает твои мысли.\n"
        "2. Если его/её сердце уже отмечено здесь — ты получишь уведомление о взаимности.\n\n"

        "👉 Никто не узнает о твоем выборе, если ответа не последует.\n\n"

        "/set_love — Выбрать того самого человека\n\n"

        f"💡 <b>Важно:</b> Сердцу не прикажешь, но передумать можно только раз в {SET_LOVE_TD} дней. Пиши с умом!\n\n"

        "📖 /help — подсказки и ответы на вопросы\n\n"

        "Если вдруг захочешь позвать сюда кого-то, вот твоя пригласительная ссылка (пока что это просто ссылка ☺️):\n"
        f"{ref_link}\n\n"
    )

    args = message.text.split()
    ref_code = args[1] if len(args) > 1 else None
    if ref_code is not None:
        ref_id = await db.check_ref_code(ref_code)
        if ref_id is None:
            start_text += "Ты попробовал зайти по недействительной пригласительной ссылке"
        elif user_id == ref_id:
            start_text += "Ты попробовал зайти по своей же пригласительной ссылке"
        elif await db.check_was_invited(user_id):
            start_text += "Ты уже использовал чью-то пригласительную ссылку"
        else:
            await db.add_invited(user_id, ref_id)
            start_text += "Ты успешно зашел по пригласительной ссылке"

    await msg_logger.process_message(await message.answer(start_text))


@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """Обработчик команды /help"""

    await db.set_last_cmd(message.from_user.id, message.from_user.username)

    help_text = (
        "Доступные команды:\n"
        "/start - начать работу\n"
        "/help - эта справка\n"
        "/link - узнать твою пригласительную ссылку и статистику по приглашениям\n"
        "/set_love - зафиксировать нравящегося человека\n"
        "/del_love - удалить данные о чувствах\n"
        "/suggest - написать обращение к разработчикам\n"
    )
    if message.from_user.username in ADMIN_USERNAMES:
        help_text += (
            "Админ комманды:\n"
            "/get_db - получить текущую базу данных с сервера\n"
            "/send_msg - отправить сообщение для всех пользователей\n"
            "/get_stats_day - получить статистику за последний день\n"
            "/get_stats_week - получить статистику за последнюю неделю\n"
            "/get_stats_month - получить статистику за последний месяц\n"
            "/get_stats_all - получить статистику за все время\n"
            "/reset_love - сбросить даные о чувствах для пользователя\n"
            "/check_love - посмотреть, кто указал определенного пользователя\n"
        )
    await message.answer(help_text)


@dp.message(Command("link"))
async def cmd_link(message: types.Message):
    user_id = message.from_user.id
    ref_link = await db.get_ref_link(user_id)
    cnt_ref = await db.get_ref_cnt(user_id)
    link_text = (
        "Вот твоя пригласительная ссылка:\n"
        f"{ref_link}\n\n"

        f"По твоей ссылке зашло {cnt_ref} новых пользователей"
    )
    await message.answer(link_text)


@dp.message(Command("set_love"))
async def cmd_set_love(message: types.Message, state: FSMContext):
    """Обработчик команды /set_love\n
       Начинает цепочку действий"""

    await db.set_last_cmd(message.from_user.id, message.from_user.username)

    td = await db.get_last_set_love(message.from_user.id)
    if td is None or td.days >= SET_LOVE_TD:
        await state.set_state(SetLoveForm().waiting_for_username)
        await msg_logger.process_message(await message.answer("💫 <b>Отлично!</b> Теперь введи <b>@username</b> человека, ради которого ты здесь.", reply_markup=keyboards.keyboard_cancel))
    else:
        await message.answer(f"⏳ <b>Не так быстро!</b> Ты уже менял(а) свою симпатию меньше месяца назад.\nОсталось подождать <b>{SET_LOVE_TD - td.days} дней</b>, и бот снова примет твой выбор.")


@dp.message(StateFilter(SetLoveForm.waiting_for_username))
async def process_set_love_usernames(message: types.Message, state: FSMContext):
    """Обработчик username в цепочке set_love"""

    username = message.text
    err_message = await check_set_love_username(username, state)
    if err_message is not None:
        await msg_logger.delete_last_message(bot, message.chat.id)
        await msg_logger.process_message(await message.answer(err_message, reply_markup=keyboards.keyboard_cancel))
        await message.delete()
        return

    await state.update_data(love_usernames=username[1:])

    await state.set_state(SetLoveForm.waiting_for_confirm)
    await msg_logger.delete_last_message(bot, message.chat.id)
    await msg_logger.process_message(await message.answer(f"🤔 <b>Ты уверен(а)?</b>\n\nЗафиксировать выбор {username}? Помни: изменить решение можно будет только через <b>{SET_LOVE_TD} дней.</b>\n\n💡 В крайнем случае ты сможешь удалить свой выбор с помощью /del_love (но и после этого следующий раз зафиксировать нового человека можно только через месяц)", reply_markup=keyboards.keyboard_confirm))
    await message.delete()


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
    await db.set_love(user_id, love_usernames)

    await state.clear()
    await callback.answer()
    await callback.message.delete()

    for love_username, love_state in (await db.check_love(user_id)).items():
        if love_state is None:
            await callback.message.answer(f"😕 Пока ничего...\n\n@{love_username} еще не зарегистрировался в боте или не выбрал человека.\n\n👉 Намекни ему о нас — и возможно, вскоре вы узнаете о взаимности ✨\nВот твоя пригласительная ссылка (в будущем у нее будут реферальные бонусы): {await db.get_ref_link(user_id)}\n\n💕 Заходи в наш канал и узнавай новости о боте: {CHANNEL_URL}")
        elif love_state == False:
            await callback.message.answer(f"🎭 Увы...\n\nСимпатия оказалась неразделенной. В сердце @{love_username} не ты💔\n\n📦 Тайна осталась с тобой. Не грусти ✨\n\nЗаходи в наш канал и узнавай новости о боте: {CHANNEL_URL}")
        else:
            await callback.message.answer(f"💘 Это судьба!\n\nТвои чувства к @{love_username} нашли отклик. Вы нравитесь друг другу 🌸\n\n👀 Может, пора написать?\n\nЗаходи в наш канал и узнавай новости о боте: {CHANNEL_URL}")
            await send_message_by_username(love_username, f"💘 Это судьба!\n\nТвои чувства к @{username} нашли отклик. Вы нравитесь друг другу 🌸\n\n👀 Может, пора написать?")

    loving_users = await db.get_loving(username)
    for loving_username in loving_users:
        if loving_username not in love_usernames.split(";"):
            await send_message_by_username(loving_username, f"🎭 Увы...\n\nСимпатия оказалась неразделенной. @{username} отметил(а) не тебя в своем сердце.\n\n📦 Тайна осталась с тобой. Не грусти ✨")


@dp.message(StateFilter(SetLoveForm.waiting_for_confirm))
async def process_set_love_confirm(message: types.Message, state: FSMContext):
    """Обработка подтверждения в цепочке set_love"""

    await msg_logger.delete_last_message(bot, message.chat.id)
    await msg_logger.process_message(await message.answer(await msg_logger.get_last_message_text(message.chat.id), reply_markup=keyboards.keyboard_confirm))
    await message.delete()


@dp.message(Command("del_love"))
async def cmd_del_love(message: types.Message, state: FSMContext):
    """Обработчик команды /del_love\n
       Начинает цепочку действий"""

    await db.set_last_cmd(message.from_user.id, message.from_user.username)

    td = await db.get_last_set_love(message.from_user.id)
    if td is None:
        await message.answer("🌸 Я пока ничего не знаю о твоей симпатии.\n\nНажми /set_love и расскажи о ней")
    else:
        await state.set_state(DelLoveForm().waiting_for_confirm)
        await msg_logger.process_message(await message.answer("⚠️ Важный момент\n\nПосле удаления следующий раз ты сможешь выбрать человека только через месяц с прошлого выбора.", reply_markup=keyboards.keyboard_confirm))


@dp.callback_query(F.data == "btn_yes", StateFilter(DelLoveForm.waiting_for_confirm))
async def process_callback_del_love_yes(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await db.del_love(user_id)
    await state.clear()
    await callback.answer()
    await callback.message.answer("🌿 <b>Готово!</b>.\n\nТвои чувства больше не хранятся в боте. Иногда это правильное решение 💫\n\nВернуться с новым выбором можно будет через 30 дней")
    await callback.message.delete()

@dp.message(StateFilter(DelLoveForm.waiting_for_confirm))
async def process_del_love_confirm(message: types.Message, state: FSMContext):
    """Обработка подтверждения в цепочке del_love"""

    await msg_logger.delete_last_message(bot, message.chat.id)
    await msg_logger.process_message(await message.answer(await msg_logger.get_last_message_text(message.chat.id), reply_markup=keyboards.keyboard_confirm))
    await message.delete()


@dp.message(Command("suggest"))
async def cmd_suggest(message: types.Message, state: FSMContext):
    """Обработчик команды /suggest"""

    await db.set_last_cmd(message.from_user.id, message.from_user.username)

    await state.set_state(SuggestForm.waiting_for_text)
    await msg_logger.process_message(await message.answer("Напиши текст своего обращения", reply_markup=keyboards.keyboard_cancel))


@dp.message(StateFilter(SuggestForm.waiting_for_text))
async def process_suggest_text(message: types.Message, state: FSMContext):
    await msg_logger.delete_last_message(bot, message.chat.id)
    await state.clear()
    await db.add_suggestion(message.text, message.from_user.id)
    await message.answer("Твое обращение записано")


@dp.message(Command("get_db"))
async def cmd_get_db(message: types.Message):
    """Админ команда для получения базы данных"""

    if message.from_user.username not in ADMIN_USERNAMES:
        await message.answer(ADMIN_CMD_TEXT)
        return
    await db.close()
    await db.connect()
    await send_document(message.chat.id, DB_PATH)


@dp.message(Command("send_msg"))
async def cmd_send_msg(message: types.Message, state: FSMContext):
    """Админ команда для отправки глобального сообщения"""

    if message.from_user.username not in ADMIN_USERNAMES:
        await message.answer(ADMIN_CMD_TEXT)
        return
    
    await state.set_state(SendMsgForm.waiting_for_msg)
    await msg_logger.process_message(await message.answer("Введи свое сообщение", reply_markup=keyboards.keyboard_cancel))


@dp.message(StateFilter(SendMsgForm.waiting_for_msg))
async def process_send_msg_text(message: types.Message, state: FSMContext):
    await state.update_data(text=message.text)
    await state.set_state(SendMsgForm.waiting_for_confirm)
    await msg_logger.delete_last_message(bot, message.chat.id)
    await msg_logger.process_message(await message.answer("Бро, ты уверен, что хочешь отправить это сообщение всем:\n" + message.text, reply_markup=keyboards.keyboard_confirm))
    await message.delete()


@dp.callback_query(F.data == "btn_yes", StateFilter(SendMsgForm.waiting_for_confirm))
async def process_callback_send_msg_yes(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    text = data["text"]
    await state.clear()
    await callback.answer()
    await callback.message.answer("Сообщение отправлено")
    await callback.message.delete()
    all_users = await db.get_all_users_id()
    for user_id in all_users:
        await send_message_by_user_id(user_id, text)


@dp.message(StateFilter(SendMsgForm.waiting_for_confirm))
async def process_send_msg_confirm(message: types.Message, state: FSMContext):
    """Обработка подтверждения в цепочке send_msg"""

    await msg_logger.delete_last_message(bot, message.chat.id)
    await msg_logger.process_message(await message.answer(await msg_logger.get_last_message_text(message.chat.id), reply_markup=keyboards.keyboard_confirm))
    await message.delete()


@dp.message(Command("get_stats_day"))
async def cmd_get_stats_day(message: types.Message):
    """Админ команда для получения статистики за последний день"""

    if message.from_user.username not in ADMIN_USERNAMES:
        await message.answer(ADMIN_CMD_TEXT)
        return

    stats = await db.get_stats(1)
    text = "\n".join(f"{key} - {val}" for key, val in stats.items())
    await message.answer(text)


@dp.message(Command("get_stats_week"))
async def cmd_get_stats_week(message: types.Message):
    """Админ команда для получения статистики за последнюю неделю"""

    if message.from_user.username not in ADMIN_USERNAMES:
        await message.answer(ADMIN_CMD_TEXT)
        return

    stats = await db.get_stats(7)
    text = "\n".join(f"{key} - {val}" for key, val in stats.items())
    await message.answer(text)


@dp.message(Command("get_stats_month"))
async def cmd_get_stats_month(message: types.Message):
    """Админ команда для получения статистики за последний месяц"""

    if message.from_user.username not in ADMIN_USERNAMES:
        await message.answer(ADMIN_CMD_TEXT)
        return

    stats = await db.get_stats(30)
    text = "\n".join(f"{key} - {val}" for key, val in stats.items())
    await message.answer(text)


@dp.message(Command("get_stats_all"))
async def cmd_get_stats_all(message: types.Message):
    """Админ команда для получения статистики за все время"""

    if message.from_user.username not in ADMIN_USERNAMES:
        await message.answer(ADMIN_CMD_TEXT)
        return

    stats = await db.get_stats(10000)
    text = "\n".join(f"{key} - {val}" for key, val in stats.items())
    await message.answer(text)


@dp.message(Command("reset_love"))
async def cmd_reset_love(message: types.Message, state: FSMContext):
    """Админ команда для сброса love_usernames и last_set_love"""

    if message.from_user.username not in ADMIN_USERNAMES:
        await message.answer(ADMIN_CMD_TEXT)
        return
    
    await state.set_state(ResetLoveForm.waiting_for_username)
    await msg_logger.process_message(await message.answer("Введи имя пользователя, для которого ты хочешь сбросить данные о чувтсвах", reply_markup=keyboards.keyboard_cancel))


@dp.message(StateFilter(ResetLoveForm.waiting_for_username))
async def process_reset_love_username(message: types.Message, state: FSMContext):
    await state.update_data(username=message.text[1:])
    await state.set_state(ResetLoveForm.waiting_for_confirm)
    await msg_logger.delete_last_message(bot, message.chat.id)
    await msg_logger.process_message(await message.answer("Бро, ты уверен, что хочешь сбросить данные для пользователя:\n" + message.text, reply_markup=keyboards.keyboard_confirm))
    await message.delete()


@dp.callback_query(F.data == "btn_yes", StateFilter(ResetLoveForm.waiting_for_confirm))
async def process_callback_reset_love_yes(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    username = data["username"]
    await state.clear()
    await callback.answer()
    await callback.message.answer("Данные о чувствах сброшены")
    await callback.message.delete()
    await db.reset_love(username)


@dp.message(StateFilter(ResetLoveForm.waiting_for_confirm))
async def process_reset_love_confirm(message: types.Message, state: FSMContext):
    await msg_logger.delete_last_message(bot, message.chat.id)
    await msg_logger.process_message(await message.answer(await msg_logger.get_last_message_text(message.chat.id), reply_markup=keyboards.keyboard_confirm))
    await message.delete()


@dp.message(Command("check_love"))
async def cmd_check_love(message: types.Message, state: FSMContext):
    """Админ команда для просмотра всех, кому нравится определенный пользователь"""

    if message.from_user.username not in ADMIN_USERNAMES:
        await message.answer(ADMIN_CMD_TEXT)
        return
    
    await state.set_state(CheckLoveForm.waiting_for_username)
    await msg_logger.process_message(await message.answer("Введи имя пользователя, для которого ты хочешь узнать данные о том, кто его выбрал", reply_markup=keyboards.keyboard_cancel))


@dp.message(StateFilter(CheckLoveForm.waiting_for_username))
async def process_check_love_username(message: types.Message, state: FSMContext):
    await msg_logger.delete_last_message(bot, message.chat.id)
    res = await db.get_loving(message.text[1:])
    if res:
        await message.answer("\n".join(map(lambda us: "@" + us, res)))
    else:
        await message.answer("Этого пользователя пока что никто не указал")
    await state.clear()
    await message.delete()


async def send_document(chat_id: str, path: str):
    try:
        document = FSInputFile(path) 
        await bot.send_document(chat_id, document)
    except Exception as err:
        logging.error(f"Failed to send to {chat_id}: {err}")


async def send_message_by_user_id(user_id: int, text: str):
    try:
        await bot.send_message(user_id, text)
    except Exception as err:
        logging.error(f"Failed to send to {user_id}: {err}")


async def send_message_by_username(username: str, text: str):
    user_id = await db.get_user_id_by_username(username)
    try:
        await bot.send_message(user_id, text)
    except Exception as err:
        logging.error(f"Failed to send to {username}({user_id}): {err}")


@dp.message()
async def handle_other_messages(message: types.Message):
    """Обработчик для любых других текстовых сообщений."""

    await msg_logger.delete_last_message(bot, message.chat.id)
    await cmd_start(message)
    await message.delete()


async def send_all_messages():
    all_users = await db.get_all_users_id()
    for user_id in all_users:
        td = await db.get_last_set_love(user_id)
        was_messaged = await db.get_was_messaged(user_id)
        if td is not None and td.days >= SET_LOVE_TD and not was_messaged:
            await send_message_by_user_id(user_id, f"🕐 {SET_LOVE_TD} дней позади. \n\nТы можешь изменить свой выбор, если хочешь. Команда /set_love доступна 👇")
            await db.set_was_messaged(user_id, True)


async def scheduler():
    """Планировщик, запускающий задачу раз в день"""
    while True:
        await send_all_messages()
        await asyncio.sleep(60 * 60 * 24)


# ----- Основная функция запуска -----
async def main():
    # Запускаем опрос серверов Telegram (polling)
    await on_startup()
    dp.shutdown.register(on_shutdown)
    asyncio.create_task(scheduler())
    await dp.start_polling(bot)


if __name__ == "__main__":
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    asyncio.run(main())
