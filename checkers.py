import asyncio
from aiogram.fsm.context import FSMContext


async def check_set_love_username(love_username: str, username: str) -> str | None:
    """Возвращает None, если может существовать пользователь с таким love_username.
       Иначе возвращает строку-сообщение для пользователя"""

    love_username = love_username.strip()
    if not love_username.startswith("@"):
        return "Имя пользователя должно начинаться с @. Напиши имя пользователя заново"
    love_username = love_username[1:]
    if len(love_username) < 5:
        return "Имя пользователя не может быть таким маленьким. Напиши имя пользователя заново"
    if len(love_username) > 32:
        return "Имя пользователя не может быть таким большим. Напиши имя пользователя заново"
    if love_username == username:
        return "Нельзя указывать самого себя. Напиши имя пользователя заново"
    flag = False
    for ch in love_username:
        if not ch.isalnum() and ch != "_":
            flag = True
            break
    if flag:
        return "Имя пользователя может состоять только из букв латинского алфавита, цифр и нижнего подчеркивания. Напиши имя пользователя заново"
