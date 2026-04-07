import logging
import asyncio
from aiogram import types
from aiogram import Bot


class MessageLogger:
    def __init__(self):
        self.storage = {}

    async def process_message(self, message: types.Message) -> None:
        self.storage[message.chat.id] = (message.message_id, message.text)
    
    async def delete_last_message(self, bot: Bot, chat_id: int) -> None:
        message_id = self.storage.get(chat_id, (0, ""))[0]
        try:
            await bot.delete_message(chat_id, message_id)
        except Exception as err:
            logging.error(f"Failed to delete message {message_id} from chat {chat_id}: {err}")
    
    async def get_last_message_text(self, chat_id: int) -> None:
        return self.storage.get(chat_id, (0, ""))[1]
