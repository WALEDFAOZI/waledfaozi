"""حذف رسائل الألعاب بعد مدة (في المجموعات). الحذف المؤجل يُحفظ، فيكمل بعد إعادة تشغيل البوت.

الفشل يمر بصمت: الرسالة قد تكون حُذفت من قبل.
"""
from __future__ import annotations

import asyncio
import time

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

LOBBY_EXPIRE_SECS = 600      # لوبي ما اكتمل: 10 دقايق
AFTER_GAME_SECS = 3600       # أخبار وجولات بعد انتهاء اللعبة: ساعة

_TASKS: set = set()
_DB = {"db": None}
PENDING_KEY = "mem:pending_deletes"


def bind(db) -> None:
    """يربط الحذف المؤجل بقاعدة البيانات لكي يُحفظ."""
    _DB["db"] = db


def _pending(db) -> dict:
    import json
    try:
        return json.loads(db.get_setting(PENDING_KEY) or "{}")
    except ValueError:
        return {}


def _store(db, data: dict) -> None:
    import json
    db.set_setting(PENDING_KEY, json.dumps(data))


def _job(bot: Bot, chat_id: int, mid: int, due: float) -> None:
    async def later():
        await asyncio.sleep(max(0.0, due - time.time()))
        try:
            await bot.delete_message(chat_id, mid)
        except TelegramAPIError:
            pass
        db = _DB["db"]
        if db is not None:
            data = _pending(db)
            data.pop(f"{chat_id}|{mid}", None)
            _store(db, data)
    task = asyncio.create_task(later())
    _TASKS.add(task)                       # نحتفظ بالمرجع حتى ينتهي
    task.add_done_callback(_TASKS.discard)


def schedule_delete(bot: Bot, chat_id: int, mids, secs: float) -> None:
    """يحذف الرسائل بعد secs ثانية، ويحفظ الموعد لكي لا يضيع لو أُعيد تشغيل البوت."""
    ids = [m for m in (mids or []) if m]
    if not ids:
        return
    due = time.time() + secs
    db = _DB["db"]
    for mid in ids:
        if db is not None:
            data = _pending(db)
            data[f"{chat_id}|{mid}"] = [chat_id, mid, due]
            _store(db, data)
        _job(bot, chat_id, mid, due)


async def restore(bot: Bot) -> int:
    """بعد التشغيل: يكمل الحذف المؤجل اللي كان قبل إعادة التشغيل. يرجع عدد الرسائل."""
    db = _DB["db"]
    if db is None:
        return 0
    n = 0
    for entry in _pending(db).values():
        chat_id, mid, due = entry
        _job(bot, int(chat_id), int(mid), float(due))
        n += 1
    return n
