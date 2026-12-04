"""كلمة «ايديي»: صورة حساب اللاعب مع بطاقة معلوماته ومعرّفه. لكل شخص مرة كل نصف ساعة."""
from __future__ import annotations

import time

from aiogram import F, Router
from aiogram.types import Message

from . import progress
from .ctx import Ctx
from .html_util import esc
from .quiz import title_for

COOLDOWN = 30 * 60
WORDS = {"ايديي", "أيديي", "ايدي", "أيدي", "ايديه", "my id", "myid"}
TXT = {
    "ar": {"wait": "⏳ تقدر تكتب «ايديي» بعد {m} دقيقة.", "none": "لا شيء بعد", "tests": "اختبار", "ach": "إنجاز"},
    "en": {"wait": "⏳ You can use this again in {m} min.", "none": "none yet", "tests": "tests", "ach": "achievements"},
}


def build_myid_router(ctx: Ctx) -> Router:
    db = ctx.db
    r = Router(name="myid")
    last: dict[int, float] = {}

    def card(uid: int, user, L: str) -> str:
        p = db.user_profile(uid) or {}
        u = db.get_user(uid)
        T = TXT[L if L in TXT else "ar"]
        best = p.get("best") or 0
        lv = progress.level_of(u["xp"]) if u else 1
        name = esc(user.full_name)
        handle = f" · @{esc(user.username)}" if user.username else ""
        acc = f"{round(100 * p['correct'] / p['answers'])}%" if p.get("answers") else "—"
        rank = f"#{p['rank']}" if p.get("rank") else "—"
        ach = len(db.achievements_of(uid))
        return (f"🪪 <b>{name}</b>{handle}\n"
                f"🆔 <code>{uid}</code>\n"
                f"━━━━━━━━━━━━━━\n"
                f"🏆 <b>{best:.1f}</b> · {esc(title_for(best, L)) if best else T['none']}\n"
                f"🥇 {rank} · ⭐ Lv.{lv} · 🎯 {acc}\n"
                f"📝 {p.get('tests', 0)} {T['tests']} · 🎖 {ach} {T['ach']}")

    @r.message(F.text.func(lambda s: s.strip(" !؟?.").lower() in WORDS))
    async def cmd_myid(m: Message):
        if not m.from_user or m.from_user.is_bot or m.sender_chat is not None:
            return
        uid = m.from_user.id
        L = db.get_lang(uid)
        now = time.time()
        wait = COOLDOWN - (now - last.get(uid, -1e9))
        if wait > 0:
            await m.reply(TXT[L if L in TXT else "ar"]["wait"].format(m=int(wait // 60) + 1))
            return
        last[uid] = now
        if len(last) > 5000:
            for k in [k for k, v in last.items() if now - v > COOLDOWN]:
                last.pop(k, None)
        db.upsert_user(uid, m.from_user.full_name)
        text = card(uid, m.from_user, L)
        try:
            photos = await m.bot.get_user_profile_photos(uid, limit=1)
            if photos.total_count:
                await m.reply_photo(photos.photos[0][-1].file_id, caption=text, parse_mode="HTML")
                return
        except Exception:  # noqa: BLE001  (لا صورة ظاهرة/خصوصية: نرسل النص)
            pass
        await m.reply(text, parse_mode="HTML")

    return r
