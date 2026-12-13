"""ردّ متأخر على زر (query is too old) لا يعني عطلًا: نتجاهله عند الإرسال نفسه، أيًا كان مصدره (معالج أو مهمة خلفية)."""
from __future__ import annotations

from aiogram.client.session.middlewares.base import BaseRequestMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import AnswerCallbackQuery

_KEYS = ("query is too old", "query id is invalid")


class IgnoreStaleAnswer(BaseRequestMiddleware):
    async def __call__(self, make_request, bot, method):
        try:
            return await make_request(bot, method)
        except TelegramBadRequest as e:
            if isinstance(method, AnswerCallbackQuery) and any(k in str(e).lower() for k in _KEYS):
                return False
            raise


def install(bot) -> None:
    bot.session.middleware(IgnoreStaleAnswer())
