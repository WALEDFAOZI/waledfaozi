"""تنبيه الغائبين: من غاب عن البوت أيامًا (الافتراضي 15) يصله تنبيه واحد في الخاص لكل غياب.
يفعّله المالك من الإعدادات (الافتراضي مغلق)، ويحدد المدة، ويعدّل الرسالة. {name} و{days} تُستبدلان في النص."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError

from .bot import btn, kb
from .ctx import Ctx
from .html_util import esc
from .texts import t

log = logging.getLogger(__name__)
DEFAULT_DAYS = 15
BATCH = 30                  # أقصى عدد رسائل في كل دورة (نصف ساعة): الإرسال يتوزع ولا يغرق تليجرام


def enabled(db) -> bool:
    return db.get_setting("absent_on", "0") == "1"


def days(db) -> int:
    v = db.get_setting("absent_days", str(DEFAULT_DAYS)) or ""
    return int(v) if v.isdigit() and int(v) > 0 else DEFAULT_DAYS


def message(db, L: str, name: str, n: int) -> str:
    custom = (db.get_setting("absent_msg", "") or "").strip()
    text = esc(custom) if custom else t(L, "absent_nudge")
    return text.replace("{name}", esc(name or "")).replace("{days}", str(n))


async def sweep(bot: Bot, db, now: float | None = None) -> int:
    """يرسل دفعة تنبيهات للغائبين. يرجع عدد ما أُرسل."""
    if not enabled(db):
        return 0
    n, sent = days(db), 0
    for u in db.absent_targets(n, BATCH, now):
        db.mark_nudged(u["tg_id"], now)                    # أولًا: لا يتكرر لو تعثّر الإرسال
        L = u["lang"] or "ar"
        try:
            await bot.send_message(u["tg_id"], message(db, L, u["name"], n), parse_mode="HTML",
                                   reply_markup=kb([btn(t(L, "absent_open_btn"), "menu")]))
            sent += 1
        except TelegramForbiddenError:
            db.mark_blocked(u["tg_id"])
        except TelegramAPIError:
            pass
        await asyncio.sleep(0.1)
    return sent


async def absence_loop(bot: Bot, ctx: Ctx) -> None:
    ctx.db.init_last_seen()
    while True:
        try:
            await sweep(bot, ctx.db)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            log.exception("absence sweep failed")
        await asyncio.sleep(1800)
