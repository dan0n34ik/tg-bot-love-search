from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


btn_yes = InlineKeyboardButton(text="Да", callback_data="btn_yes")
btn_cancel = InlineKeyboardButton(text="Отмена", callback_data="btn_cancel")
keyboard_cancel = InlineKeyboardMarkup(inline_keyboard=[[btn_cancel]])
keyboard_confirm = InlineKeyboardMarkup(inline_keyboard=[[btn_yes, btn_cancel]])
