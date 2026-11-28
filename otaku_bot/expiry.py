"""حذف رسائل الألعاب بعد مدة (في المجموعات). الفشل يمر بصمت: الرسالة قد تكون حُذفت من قبل."""
from __future__ import annotations

import asyncio

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

LOBBY_EXPIRE_SECS = 600      # لوبي ما اكتمل: 10 دقايق
AFTER_GAME_SECS = 3600       # أخبار وجولات بعد انتهاء اللعبة: ساعة

_TASKS: set = set()


def schedule_delete(bot: Bot, chat_id: int, mids, secs: float) -> None:
    """يحذف الرسائل بعد secs ثانية (تُحذف كل رسالة مرة واحدة)."""
    ids = [m for m in (mids or []) if m]
    if not ids:
        return

    async def later():
        await asyncio.sleep(secs)
        for mid in ids:
            try:
                await bot.delete_message(chat_id, mid)
            except TelegramAPIError:
                pass
    task = asyncio.create_task(later())
    _TASKS.add(task)                       # نحتفظ بالمرجع حتى ينتهي
    task.add_done_callback(_TASKS.discard)
