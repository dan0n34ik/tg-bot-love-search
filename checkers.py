import asyncio
from aiogram.fsm.context import FSMContext


async def check_set_love_username(username: str, state: FSMContext) -> str | None:
    """Возвращает None, если может существовать пользователь с таким username.
       Иначе возвращает строку-сообщение для пользователя"""

    username = username.strip()
    if username.lower() in ("отмена", "cancel"):
        await state.clear()
        return "Заполнение отменено"
    if not username.startswith("@"):
        return "Имя пользователя должно начинаться с @. Напиши имя пользователя заново"
    username = username[1:]
    if len(username) < 5:
        return "Имя пользователя не может быть таким маленьким. Напиши имя пользователя заново"
    if len(username) > 32:
        return "Имя пользователя не может быть таким большим. Напиши имя пользователя заново"
    flag = False
    for ch in username:
        if not ch.isalnum() and ch != "_":
            flag = True
            break
    if flag:
        return "Имя пользователя может состоять только из букв латинского алфавита, цифр и нижнего подчеркивания. Напиши имя пользователя заново"


async def check_confirmation(text: str, state: FSMContext) -> str | None:
    text = text.strip()
    if text.lower() in ("нет", "отмена"):
        await state.clear()
        return "Заполнение отменено"
    if text.lower() != "да":
        return "Пожалуйста, введи только да или нет"
