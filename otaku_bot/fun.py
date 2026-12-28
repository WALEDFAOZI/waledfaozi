"""«شخصيتي» (نمط الشخص من اختبار النمط) و«تخيل» (سيناريوهات): كلمة واحدة وردّ فوري، في الخاص والمجموعات."""
from __future__ import annotations

import re
import time

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message

from . import imagine, personality as P
from .bot import btn, esc, kb
from .myid import COOLDOWN
from . import timeutil as TU
from .names import loc
from .texts import t

ACTIVITY_TRIGGER = re.compile(r"^\s*(التفاعل|تفاعل القروب|تفاعل المجموعة|ترتيب الرسائل|ترتيب التفاعل|top chatters)\s*$", re.IGNORECASE)
PAIR_TRIGGER = re.compile(r"^\s*(توافق|توافقنا|توافقي|compatibility|match)\s*$", re.IGNORECASE)
GROUP_TYPES_TRIGGER = re.compile(r"^\s*(أنماط القروب|انماط القروب|أنماط المجموعة|انماط المجموعة|group types)\s*$", re.IGNORECASE)
PERSONA_TRIGGER = re.compile(r"^\s*(شخصيتي|نمطي|persona|my type)\s*$", re.IGNORECASE)
IMAGINE_TRIGGER = re.compile(r"^\s*(تخيل|imagine)\s*$", re.IGNORECASE)


def build_fun_router(ctx) -> Router:
    db, rng = ctx.db, ctx.rng
    r = Router(name="fun")
    last_use: dict[int, float] = {}                                     # آخر «نمطي» لكل شخص (مهلة مثل ايديي)

    async def test_url(bot) -> str:
        me = (await bot.get_me()).username
        return f"https://t.me/{me}?start=ps"

    def card(uid: int, name: str, L: str, code: str | None) -> str:
        if not code:
            return t(L, "fn_no_type", name=esc(name))
        lines = [t(L, "fn_type_head", name=esc(name), code=code)]
        raw = db.get_setting(P.PCT_KEY.format(uid=uid))
        try:
            pcts = [int(x) for x in raw.split(",")] if raw else []
        except ValueError:
            pcts = []
        if len(pcts) == len(P.AXES):                                    # النسب محفوظة فقط لمن أنهى الاختبار بعد إضافتها
            lines.append("")
            for (_a, _b, ar_a, ar_b, en_a, en_b), pa in zip(P.AXES, pcts):
                na, nb = (ar_a, ar_b) if L == "ar" else (en_a, en_b)
                lines.append(P.axis_row(na, nb, pa, L))
        names = P.anime_by_type().get(code, [])[:5]
        if names:
            lines += ["", t(L, "pf_persona_same")]
            for item in names:
                shown = loc(item[0], L) if L == "ar" else item[0]
                lines.append(f"• {shown} <i>({item[1]})</i>")
        desc = P.desc_lines(code, L)
        if desc:                                                        # وصف مفصّل للنمط: يحب/يكره/قوة/ضعف...
            lines += ["", "\n\n".join(desc)]
        return "<blockquote expandable>" + "\n".join(lines) + "</blockquote>"          # كله داخل اقتباس منطوي (مثل ايديي)

    gt_last: dict[int, float] = {}
    pair_last: dict[int, float] = {}

    @r.message(F.text.regexp(PAIR_TRIGGER))
    async def on_pair(m: Message):
        """«توافق» بالرد على شخص: نسبة توافق نمطيكما ونصائح."""
        if not m.from_user or m.from_user.is_bot:
            return
        L = db.get_lang(m.from_user.id)
        rt = m.reply_to_message
        other = rt.from_user if (rt and rt.from_user and not rt.from_user.is_bot and rt.sender_chat is None
                                 and not getattr(rt, "is_automatic_forward", False) and rt.from_user.id != 777000) else None
        if other is None or other.id == m.from_user.id:
            await m.reply(t(L, "fn_pair_how"))
            return
        now = time.time()
        if m.chat.type != "private" and now - pair_last.get(m.from_user.id, -1e9) < 60:
            await m.reply(t(L, "fn_pair_wait"))
            return
        a, b = P.saved_type(db, m.from_user.id), P.saved_type(db, other.id)
        if not a or not b:
            who = m.from_user.full_name if not a else other.full_name
            await m.reply(t(L, "fn_pair_missing", name=esc(who)), parse_mode="HTML",
                          reply_markup=kb([btn(t(L, "fn_test_btn"), url=await test_url(m.bot))]))
            return
        pair_last[m.from_user.id] = now
        lines = P.pair_lines(a, b, esc(m.from_user.full_name), esc(other.full_name), L)
        await m.reply("<blockquote expandable>" + "\n".join(lines) + "</blockquote>", parse_mode="HTML")
    act_last: dict[int, float] = {}
    MEDALS = ["🥇", "🥈", "🥉"]

    def activity_text(chat_id: int, period: str, L: str) -> str:
        """أكثر الأعضاء كتابة: الكلي / هذا الأسبوع / هذا الشهر / الشهر الماضي (ميلادي، بتوقيت مكة)."""
        if period == "t":
            rows, title = db.msg_top(chat_id), t(L, "ga_t")
        elif period == "w":
            rows, title = db.msg_top(chat_id, TU.week_first_day()), t(L, "ga_w")
        elif period == "m":
            a, b = TU.month_range(0)
            rows, title = db.msg_top(chat_id, a, b), t(L, "ga_m", a=a[:7])
        else:
            a, b = TU.month_range(1)
            rows, title = db.msg_top(chat_id, a, b), t(L, "ga_l", a=a[:7])
        head = t(L, "ga_head", title=title)
        if not rows:
            return head + "\n" + t(L, "ga_none")
        lines = []
        for i, (uid, n) in enumerate(rows, 1):
            u = db.get_user(uid)
            name = esc((u["name"] if u and u["name"] else str(uid))[:24])
            lines.append(f"{MEDALS[i - 1] if i <= 3 else str(i) + '.'} {name} — <b>{n}</b>")
        return head + "\n<blockquote expandable>" + "\n".join(lines) + "</blockquote>"

    def activity_markup(period: str, L: str):
        def b(p: str, key: str):
            return btn(("• " if p == period else "") + t(L, key), f"ga:{p}")
        return kb([b("t", "ga_b_t"), b("w", "ga_b_w")], [b("m", "ga_b_m"), b("l", "ga_b_l")])

    @r.message(F.text.regexp(ACTIVITY_TRIGGER), F.chat.type.in_({"group", "supergroup"}))
    async def on_activity(m: Message):
        L = db.group_lang(m.chat.id)
        now = time.time()
        if now - act_last.get(m.chat.id, -1e9) < 20:
            return
        act_last[m.chat.id] = now
        await m.reply(activity_text(m.chat.id, "w", L), parse_mode="HTML", reply_markup=activity_markup("w", L))

    @r.callback_query(F.data.regexp(r"^ga:[twml]$"))
    async def cb_activity(c: CallbackQuery):
        if c.message is None or c.message.chat.type not in ("group", "supergroup"):
            await c.answer()
            return
        L = db.group_lang(c.message.chat.id)
        period = c.data.split(":")[1]
        await c.answer()
        try:
            await c.message.edit_text(activity_text(c.message.chat.id, period, L), parse_mode="HTML", reply_markup=activity_markup(period, L))
        except Exception:  # noqa: BLE001  (نفس الصفحة أو رسالة قديمة)
            pass

    @r.message(F.text.regexp(GROUP_TYPES_TRIGGER), F.chat.type.in_({"group", "supergroup"}))
    async def on_group_types(m: Message):
        """توزيع أنماط الشخصية بين من كتبوا في هذا القروب وأجروا الاختبار."""
        L = db.group_lang(m.chat.id)
        now = time.time()
        if now - gt_last.get(m.chat.id, -1e9) < 60:
            return
        gt_last[m.chat.id] = now
        db.flush_msgs()
        uids = [r_[0] for r_ in db.conn.execute("SELECT tg_id FROM msg_counts WHERE chat_id=?", (m.chat.id,))]
        counts: dict[str, int] = {}
        for u in uids:
            code = P.saved_type(db, u)
            if code:
                counts[code] = counts.get(code, 0) + 1
        total = sum(counts.values())
        if not total:
            await m.reply(t(L, "fn_gt_none"))
            return
        top = sorted(counts.items(), key=lambda x: (-x[1], x[0]))
        rows = [t(L, "fn_gt_head", n=total)]
        for code, n in top[:16]:
            pct = round(100 * n / total)
            rows.append(f"<b>{esc(P.type_label(code, L))}</b>: {n} · {pct}٪\n{P.bar(pct)}")
        rows += ["", t(L, "fn_gt_top", code=P.type_label(top[0][0], L))]
        me = (await m.bot.get_me()).username
        markup = kb([btn(t(L, "fn_test_btn"), url=f"https://t.me/{me}?start=ps")])
        await m.reply("<blockquote expandable>" + "\n".join(rows) + "</blockquote>", parse_mode="HTML", reply_markup=markup)

    @r.message(F.text.regexp(PERSONA_TRIGGER))
    async def on_persona(m: Message):
        L = db.get_lang(m.from_user.id)
        target = m.from_user                                            # الرد على رسالة شخص: نمطه هو
        rt = m.reply_to_message
        if rt and rt.from_user and not rt.from_user.is_bot and rt.sender_chat is None \
                and not getattr(rt, "is_automatic_forward", False) and rt.from_user.id != 777000:
            target = rt.from_user                                       # الرد على منشور القناة/رسالة تيليجرام: يبقى نمطك أنت
        now = time.time()
        if m.chat.type != "private":                                    # نفس مهلة «ايديي» في القروبات فقط؛ في الخاص بلا مهلة
            wait = COOLDOWN - (now - last_use.get(m.from_user.id, -1e9))
            if wait > 0:
                await m.reply(t(L, "fn_persona_wait", m=int(wait // 60) + 1))
                return
            last_use[m.from_user.id] = now
            if len(last_use) > 5000:
                for k in [k for k, v in last_use.items() if now - v > COOLDOWN]:
                    last_use.pop(k, None)
        code = P.saved_type(db, target.id)
        text = card(target.id, target.full_name, L, code)
        label = t(L, "fn_retest_btn" if code and target.id == m.from_user.id else "fn_test_btn")
        markup = kb([btn(label, url=await test_url(m.bot))])
        await m.reply(text, parse_mode="HTML", reply_markup=markup)

    @r.message(CommandStart(deep_link=True, magic=F.args == "ps"))
    async def on_test_link(m: Message):
        """من زر «اختبر نمطك»: يدخل الاختبار مباشرة بأول سؤال."""
        L = db.get_lang(m.from_user.id)
        seed = rng.randrange(10)
        await m.answer(t(L, "ps_intro", n=P.N), parse_mode="HTML")
        await m.answer(P.question_text(0, L, seed, ""), parse_mode="HTML", reply_markup=P.question_markup(seed, "", L))

    def scenario(L: str) -> str:
        return f"{t(L, 'im_title')}\n{esc(imagine.make(rng, L))}"

    @r.message(F.text.regexp(IMAGINE_TRIGGER))
    async def on_imagine(m: Message):
        L = db.get_lang(m.from_user.id)
        await m.reply(scenario(L), parse_mode="HTML", reply_markup=kb([btn(t(L, "im_next"), "im:n")]))

    @r.callback_query(F.data == "im:n")
    async def on_next(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        await c.answer()
        try:
            await c.message.edit_text(scenario(L), parse_mode="HTML", reply_markup=kb([btn(t(L, "im_next"), "im:n")]))
        except Exception:  # noqa: BLE001
            await c.message.answer(scenario(L), parse_mode="HTML", reply_markup=kb([btn(t(L, "im_next"), "im:n")]))

    return r
