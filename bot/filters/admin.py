import os
from aiogram.filters import Filter
from aiogram import types

class IsAdminFilter(Filter):
    async def __call__(self, message: types.Message) -> bool:
        admin_id_env = os.getenv("ADMIN_ID")
        if not admin_id_env:
            return False
        # Проверяем совпадение ID отправителя с ID из .env
        return str(message.from_user.id) == str(admin_id_env)
