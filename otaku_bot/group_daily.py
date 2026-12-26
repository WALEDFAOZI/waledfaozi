"""سؤال اليوم في المجموعات (للمجموعات فقط، لا القنوات): يعمل تلقائيًا في كل مجموعة، ومشرفها يوقفه (ويعيده) بـ /gdaily.
كل يوم بعد الساعة 13:00 بتوقيت مكة يُنشر سؤال واحد بأزرار. من يجب صح يأخذ نقاطًا، وأول من يصيب يحصل على مكافأة."""
from __future__ import annotations

import asyncio
import logging
import random

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.filters import Command
from aiogram.dispatcher.event.bases import SkipHandler
from aiogram.types import CallbackQuery, Message, ReplyParameters

from . import board, progress
from .bot import btn, kb
from .ctx import Ctx
from .html_util import esc
from .timeutil import _local

log = logging.getLogger(__name__)
POST_HOUR = 13
PTS_RIGHT, PTS_FIRST = 10, 10
KEY = "gdaily:{chat}"
SENT = "gdaily_sent:{chat}"
FIRST = "gdaily_first:{chat}:{day}"
TXT = {
    "ar": {"title": "❓ <b>سؤال اليوم</b>", "first": "🏆 الأسرع: {name} (+{pts})", "right": "✅ صح! +{pts} نقطة",
           "first_right": "✅ صح وأنت الأسرع! +{pts} نقطة", "wrong": "❌ إجابتك غلط. حاول غدًا!", "again": "أجبت على سؤال اليوم من قبل",
           "old": "⏳ هذا السؤال انتهى", "on": "✅ عاد سؤال اليوم: ينزل كل يوم بعد الساعة 1 ظهرًا (توقيت مكة).",
           "off": "⏹ أُوقف سؤال اليوم.", "admin_only": "هذا الأمر للمشرفين فقط.", "groups_only": "هذا الأمر للمجموعات فقط.",
           "post_ok": "📌 سجّلتُ منشور القناة، وسيكون سؤال اليوم ردًّا عليه.",
           "post_none": "⚠️ لم يصلني أي منشور من القناة في هذه المجموعة، فسينزل السؤال بدون ردّ. حلّان: اجعلوا البوت مشرفًا في المجموعة، أو ردّوا على نسخة المنشور في التعليقات بالأمر /gpost.",
           "gpost_ok": "✅ تم. سؤال اليوم القادم سيكون ردًّا على هذا المنشور.",
           "gpost_help": "↩️ ردّ بهذا الأمر على نسخة منشور القناة في التعليقات، ليكون سؤال اليوم ردًّا عليه."},
    "en": {"title": "❓ <b>Question of the day</b>", "first": "🏆 Fastest: {name} (+{pts})", "right": "✅ Correct! +{pts} points",
           "first_right": "✅ Correct and fastest! +{pts} points", "wrong": "❌ Wrong. Try again tomorrow!", "again": "You already answered today's question",
           "old": "⏳ This question has ended", "on": "✅ Daily question is back: posted every day after 1 PM (Mecca time).",
           "off": "⏹ Daily question disabled.", "admin_only": "Admins only.", "groups_only": "Groups only.",
           "post_ok": "📌 Channel post recorded; the daily question will reply to it.",
           "post_none": "⚠️ I haven't received any channel post in this group, so the question will post without a reply. Fix: make the bot an admin of the group, or reply to the post copy in the comments with /gpost.",
           "gpost_ok": "✅ Done. The next daily question will reply to this post.",
           "gpost_help": "↩️ Reply with this command to the channel post copy in the comments, so the daily question replies to it."},
}


def pick(db, chat_id: int, day: int, L: str):
    """سؤال المجموعة لليوم: ثابت لليوم نفسه (بذرة = المجموعة واليوم) فلا نحتاج حفظ الجواب."""
    pool = sorted((q for q in db.all_questions() if q.image is None and q.active and (L == "ar" or q.q_en)), key=lambda q: q.id)
    return random.Random(f"{chat_id}:{day}").choice(pool) if pool else None


def is_on(db, chat_id: int) -> bool:
    """يعمل تلقائيًا في كل مجموعة؛ المشرف يوقفه بـ /gdaily."""
    return db.get_setting(KEY.format(chat=chat_id)) != "0"


def enabled_chats(db) -> list[int]:
    """مجموعات البوت (بلا القنوات) التي لم يوقف مشرفها السؤال."""
    rows = db.conn.execute("SELECT chat_id FROM group_chats WHERE chat_id NOT IN (SELECT chat_id FROM channel_links)").fetchall()
    return [r["chat_id"] for r in rows if is_on(db, r["chat_id"])]


LASTPOST = "gdlast:{chat}"      # آخر نسخة منشور قناة في مجموعة التعليقات


def _last_from_memory(db, chat: int) -> str | None:
    """احتياطي: آخر نسخة منشور وصلت هذه المجموعة وبقيت في ذاكرة المافيا (يومًا واحدًا)."""
    try:
        from . import memory
        ids = [int(v[1]) for v in memory.recall(db, memory.POST_ROOT_KEY).values() if v and int(v[0]) == chat]
        return str(max(ids)) if ids else None
    except Exception:  # noqa: BLE001
        return None


def question_message(db, chat_id: int, day: int, L: str) -> tuple[str, object] | None:
    q = pick(db, chat_id, day, L)
    if not q:
        return None
    opts = q.opts(L)
    text = TXT[L]["title"] + "\n\n" + esc(q.text(L)) + "\n\n" + "\n".join(f"<b>{'ABCD'[i]})</b> {esc(o)}" for i, o in enumerate(opts))
    rows = [[btn("ABCD"[i], f"gdq:{day}:{i}") for i in range(len(opts))]]
    try:
        from .bot import chan_row                         # زر «قناتنا» أسفل السؤال (رابط فقط، لا يغيّر السؤال)
        rows += chan_row(L)
    except Exception:  # noqa: BLE001
        pass
    return text, kb(*rows)


async def post_due(bot: Bot, db, now: float | None = None) -> int:
    import time
    now = time.time() if now is None else now
    if db.get_setting("gdaily_all", "1") != "1":          # مفتاح عام من لوحة المالك
        return 0
    if _local(now).hour < POST_HOUR:
        return 0
    day = int((now + 3 * 3600) // 86400)
    sent = 0
    for chat in enabled_chats(db):
        if db.get_setting(SENT.format(chat=chat)) == str(day):
            continue
        db.set_setting(SENT.format(chat=chat), str(day))     # أولًا: لا يتكرر لو تعثّر الإرسال
        L = db.group_lang(chat)
        msg = question_message(db, chat, day, L)
        if not msg:
            continue
        try:
            last = db.get_setting(LASTPOST.format(chat=chat)) or _last_from_memory(db, chat)
            if not last:
                log.warning("group daily: no channel post recorded for chat %s (bot must be admin, or use /gpost)", chat)
            rp = ReplyParameters(message_id=int(last), allow_sending_without_reply=True) if last else None
            await bot.send_message(chat, msg[0], parse_mode="HTML", reply_markup=msg[1], reply_parameters=rp)
            sent += 1
        except TelegramForbiddenError:
            db.set_setting(KEY.format(chat=chat), "0")        # أُخرج البوت: نوقفها
        except TelegramAPIError:
            pass
        await asyncio.sleep(0.1)
    return sent


async def daily_loop(bot: Bot, ctx: Ctx) -> None:
    while True:
        try:
            await post_due(bot, ctx.db)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            log.exception("group daily failed")
        await asyncio.sleep(600)


def is_anon_admin(m) -> bool:
    """مشرف مخفي (يكتب باسم المجموعة): تيليجرام يرسل الرسالة باسم المجموعة نفسها، ولا يُرسلها إلا مشرف."""
    sc = getattr(m, "sender_chat", None)
    return bool(sc is not None and sc.id == m.chat.id)


def build_group_daily_router(ctx: Ctx) -> Router:
    db = ctx.db
    r = Router(name="group_daily")
    answered: dict[tuple[int, int], set[int]] = {}

    def T(chat_id: int) -> dict:
        return TXT.get(db.group_lang(chat_id), TXT["ar"])

    @r.message(F.is_automatic_forward)
    async def on_channel_post(m: Message):
        """مجموعة مرتبطة بقناة: نحفظ آخر منشور لنرد عليه بسؤال اليوم."""
        db.set_setting(LASTPOST.format(chat=m.chat.id), str(m.message_id))
        raise SkipHandler()

    @r.message(Command("gdaily"))
    async def cmd_gdaily(m: Message):
        if m.chat.type not in ("group", "supergroup"):
            await m.reply(TXT["ar"]["groups_only"])
            return
        T_ = T(m.chat.id)
        ok = bool(m.from_user and ctx.is_admin(m.from_user.id)) or is_anon_admin(m)
        if not ok and m.from_user:
            try:
                ok = (await m.bot.get_chat_member(m.chat.id, m.from_user.id)).status in ("creator", "administrator")
            except TelegramAPIError:
                ok = False
        if not ok:
            await m.reply(T_["admin_only"])
            return
        db.touch_group(m.chat.id, m.chat.title)
        key = KEY.format(chat=m.chat.id)
        on = not is_on(db, m.chat.id)
        db.set_setting(key, "1" if on else "0")
        note = ""
        if on:
            has = db.get_setting(LASTPOST.format(chat=m.chat.id)) or _last_from_memory(db, m.chat.id)
            note = "\n" + T_["post_ok" if has else "post_none"]
        await m.reply(T_["on" if on else "off"] + note)

    @r.message(Command("gpost"))
    async def cmd_gpost(m: Message):
        """مشرف يردّ بهذا الأمر على نسخة منشور القناة في التعليقات: سؤال اليوم القادم يكون ردًّا عليها (حتى لو المنشور قديم)."""
        if m.chat.type not in ("group", "supergroup"):
            await m.reply(TXT["ar"]["groups_only"])
            return
        T_ = T(m.chat.id)
        ok = bool(m.from_user and ctx.is_admin(m.from_user.id)) or is_anon_admin(m)
        if not ok and m.from_user:
            try:
                ok = (await m.bot.get_chat_member(m.chat.id, m.from_user.id)).status in ("creator", "administrator")
            except TelegramAPIError:
                ok = False
        if not ok:
            await m.reply(T_["admin_only"])
            return
        if not m.reply_to_message:
            await m.reply(T_["gpost_help"])
            return
        db.set_setting(LASTPOST.format(chat=m.chat.id), str(m.reply_to_message.message_id))
        await m.reply(T_["gpost_ok"])

    @r.callback_query(F.data.regexp(r"^gdq:\d+:\d$"))
    async def cb_answer(c: CallbackQuery):
        chat = c.message.chat.id
        if c.message.chat.type not in ("group", "supergroup"):
            await c.answer()
            return
        _, day_s, i_s = c.data.split(":")
        day, i, uid = int(day_s), int(i_s), c.from_user.id
        T_, L = T(chat), db.group_lang(chat)
        if day != db.today():
            await c.answer(T_["old"], show_alert=True)
            return
        seen = answered.setdefault((chat, day), set())
        if uid in seen:
            await c.answer(T_["again"], show_alert=True)
            return
        q = pick(db, chat, day, L)
        if not q:
            await c.answer()
            return
        seen.add(uid)
        for k in [k for k in answered if k[1] < day]:
            answered.pop(k, None)
        db.upsert_user(uid, c.from_user.full_name)
        if i != q.answer:
            await c.answer(T_["wrong"], show_alert=True)
            return
        fkey = FIRST.format(chat=chat, day=day)
        first = not db.get_setting(fkey)
        pts = PTS_RIGHT + (PTS_FIRST if first else 0)
        if first:
            db.set_setting(fkey, str(uid))
        if not db.is_admin(uid):
            db.add_group_result(chat, uid, pts, "daily", first)
            progress.record(db, uid, "group", correct=1, won=first)
        await c.answer(T_["first_right" if first else "right"].format(pts=pts), show_alert=True)
        if first:
            try:
                base = c.message.html_text if c.message.html_text else c.message.text
                await c.message.edit_text(base + "\n\n" + T_["first"].format(name=board.name_html(c.from_user.full_name), pts=pts),
                                          parse_mode="HTML", reply_markup=c.message.reply_markup)
            except TelegramAPIError:
                pass

    return r
