"""أسبوعيات المجموعات: بعد بداية كل أسبوع (الأحد) يُنشر تلقائيًا ترتيب الأسبوع الماضي في كل مجموعة لعبت فيه."""
from __future__ import annotations

import asyncio
import logging
import time

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from . import board
from .ctx import Ctx
from .texts import t
from .timeutil import _local, week_start

log = logging.getLogger(__name__)

POST_HOUR = 10          # بتوقيت مكة: لا ننشر قبل هذه الساعة
MIN_PLAYERS = 2         # أقل عدد لاعبين ليستحق الترتيب النشر
WEEK = 7 * 86400


def weekly_text(db, chat_id: int, since: float, until: float) -> str | None:
    L = db.group_lang(chat_id)
    rows = db.group_top(chat_id, since, 10, until)
    if len(rows) < MIN_PLAYERS:
        return None
    pairs = [(x["name"], f"⭐{x['pts']} · 🏆{x['wins']}") for x in rows]
    body = board.render(t(L, "wk_title"), pairs, t(L, "lb_empty"))
    return body + "\n\n" + t(L, "wk_crown", name=board.name_html(rows[0]["name"])) + "\n" + t(L, "wk_foot")


async def post_due(bot: Bot, db, now: float | None = None) -> int:
    """ينشر أسبوعية الأسبوع الماضي للمجموعات التي لم تُنشر لها بعد. يرجع عدد ما نُشر."""
    now = time.time() if now is None else now
    if _local(now).hour < POST_HOUR:
        return 0
    ws = week_start(now)
    sent = 0
    for chat_id in db.groups_played_between(ws - WEEK, ws):
        key = f"wk_sent:{chat_id}"
        if float(db.get_setting(key, "0") or 0) >= ws:
            continue
        db.set_setting(key, str(ws))                       # أولًا: حتى لا يتكرر لو تعثّر الإرسال
        await board.refresh_names(bot, db, chat_id, [x["tg_id"] for x in db.group_top(chat_id, ws - WEEK, 10, ws)])
        text = weekly_text(db, chat_id, ws - WEEK, ws)
        if not text:
            continue
        try:
            await bot.send_message(chat_id, text, parse_mode="HTML")
            sent += 1
        except TelegramAPIError:
            pass                                           # البوت أُخرج من المجموعة أو لا صلاحية
        await asyncio.sleep(0.1)
    return sent


async def weekly_loop(bot: Bot, ctx: Ctx) -> None:
    while True:
        try:
            await post_due(bot, ctx.db)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            log.exception("weekly post failed")
        await asyncio.sleep(1800)
