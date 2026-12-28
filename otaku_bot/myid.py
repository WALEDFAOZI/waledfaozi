"""كلمة «ايديي»: صورة حساب اللاعب مع بطاقة معلوماته ومعرّفه. لكل شخص مرة كل نصف ساعة."""
from __future__ import annotations

import asyncio
import logging
import time

from aiogram import F, Router
from aiogram.types import BufferedInputFile, Message

from urllib.parse import quote

from . import progress
from .bot import badge_label, btn, invite_badge, kb
from .personality import saved_type
from .texts import cat_label, t
from .ctx import Ctx
from .html_util import esc
from .quiz import title_for

COOLDOWN = 5 * 60
_BG: set = set()
CHALLENGE_SECS = 60                # زر «تحدّني» يعمل دقيقة واحدة فقط
WORDS = {"ايديي", "أيديي", "ايدي", "أيدي", "ايديه", "my id", "myid"}
TXT = {
    "ar": {"wait": "⏳ تقدر تكتب «ايديي» بعد {m} دقيقة.", "none": "لا شيء بعد", "tests": "اختبار", "ach": "إنجاز",
           "streak": "يوم متتالي", "acc": "دقة الإجابات", "week": "الأسبوع", "best": "أقوى في", "team": "العشيرة", "type": "نمطه", "inv": "الدعوات",
           "msgs": "الرسائل", "msgs_here": "هنا", "grp": "ترتيبه هنا", "owner": "مالك المجموعة", "admin": "مشرف", "game": "الأكثر لعبًا", "wins": "فوز", "loses": "خسارة", "draws": "تعادل", "record": "سجل الألعاب", "bestg": "أفضل لعبة",
           "sec_quiz": "الاختبار", "sec_games": "الألعاب", "sec_profile": "الملف", "sec_here": "هنا", "streak_l": "أيام متتالية",
           "share": "📤 شارك", "mafia": "🔪 المافيا", "role": "رتبته", "member": "عضو", "challenge": "⚔️ تحدّني", "channel": "قناة", "group": "مجموعة", "members": "الأعضاء", "kind": "النوع", "desc": "الوصف", "top": "المتصدر هنا", "players": "اللاعبون"},
    "en": {"wait": "⏳ You can use this again in {m} min.", "none": "none yet", "tests": "tests", "ach": "achievements",
           "streak": "day streak", "acc": "Answer accuracy", "week": "Week", "best": "Best at", "team": "Team", "type": "Type", "inv": "Invites",
           "msgs": "Messages", "msgs_here": "here", "grp": "Rank here", "owner": "Group owner", "admin": "Admin", "game": "Most played", "wins": "wins", "loses": "losses", "draws": "draws", "record": "Game record", "bestg": "Best game",
           "sec_quiz": "Quiz", "sec_games": "Games", "sec_profile": "Profile", "sec_here": "Here", "streak_l": "Day streak",
           "share": "📤 Share", "mafia": "🔪 Mafia", "role": "Role", "member": "Member", "challenge": "⚔️ Challenge", "channel": "Channel", "group": "Group", "members": "Members", "kind": "Type", "desc": "About", "top": "Top here", "players": "Players"},
}


def build_myid_router(ctx: Ctx) -> Router:
    db = ctx.db
    r = Router(name="myid")
    last: dict[int, float] = {}

    def group_rank(chat_id: int, uid: int) -> tuple[int, int] | None:
        rows = db.conn.execute(
            """SELECT r.tg_id, SUM(r.points) pts FROM group_results r JOIN users u ON u.tg_id=r.tg_id
               WHERE r.chat_id=? AND r.tg_id NOT IN (SELECT tg_id FROM admins) AND u.lb_hidden=0
               GROUP BY r.tg_id ORDER BY pts DESC""", (chat_id,)).fetchall()
        for i, x in enumerate(rows, 1):
            if x["tg_id"] == uid:
                return i, len(rows)
        return None

    def game_name(key: str, T: dict, L: str) -> str:
        return T["mafia"] if key.startswith("mafia") else t(L, "ar_title_" + key)

    def top_game(uid: int, T: dict, L: str) -> str | None:
        st = db.personal_game_stats(uid)
        if not st:
            return None
        key = max(st, key=lambda k: sum(st[k].values()))
        return f"{game_name(key, T, L)} · {st[key]['win']} {T['wins']}"

    def record_rows(uid: int, T: dict, L: str) -> list[str]:
        """سجل الألعاب الكلي (فوز/خسارة/تعادل) وأفضل لعبة بنسبة الفوز (3 مباريات فأكثر)."""
        st = db.personal_game_stats(uid)
        if not st:
            return []
        w = sum(v["win"] for v in st.values())
        lo = sum(v["lose"] for v in st.values())
        d = sum(v["draw"] for v in st.values())
        out = [f"📊 {T['record']}: {w} {T['wins']} · {lo} {T['loses']} · {d} {T['draws']}"]
        eligible = {k: v for k, v in st.items() if sum(v.values()) >= 3}
        if eligible:
            k = max(eligible, key=lambda x: (eligible[x]["win"] / sum(eligible[x].values()), sum(eligible[x].values())))
            out.append(f"🥇 {T['bestg']}: {game_name(k, T, L)} · {round(100 * eligible[k]['win'] / sum(eligible[k].values()))}%")
        return out

    async def card(m: Message, user, L: str) -> tuple[str, float, str]:
        uid = user.id
        p = db.user_profile(uid) or {}
        u = db.get_user(uid)
        T = TXT[L if L in TXT else "ar"]
        best = p.get("best") or 0
        title = title_for(best, L) if best else T["none"]
        xp = u["xp"] if u else 0
        lv = progress.level_of(xp)
        name = esc(user.full_name)
        handle = f" · @{esc(user.username)}" if user.username else ""
        acc = f"{round(100 * p['correct'] / p['answers'])}%" if p.get("answers") else "—"
        rank = f"#{p['rank']}" if p.get("rank") else "—"
        lo, hi = progress.xp_for(lv), progress.xp_for(lv + 1)
        head = f"🪪 <b>{name}</b>{handle}\n🆔 <code>{uid}</code>"
        D = "—"
        c0 = p["cats"][0] if p.get("cats") else None
        ib = invite_badge(db.invite_count(uid))
        code = saved_type(db, uid)
        tm = db.get_team(u["team_id"]) if u and u["team_id"] else None
        in_group = m.chat.type in ("group", "supergroup")
        gr = group_rank(m.chat.id, uid) if in_group else None
        role = D
        if in_group:
            try:
                mem = await m.bot.get_chat_member(m.chat.id, uid)
                title_ = esc(getattr(mem, "custom_title", None) or "")
                if mem.status == "creator":
                    role = f"👑 {title_ or T['owner']}"
                elif mem.status == "administrator":
                    role = f"🛡 {title_ or T['admin']}"
                else:
                    role = T["member"]
            except Exception:  # noqa: BLE001
                pass
        # أقسام بعناوين: الأهم أولًا (يظهر مع الطيّ)، وكل قسم سطور قصيرة بنفس الصيغة «الاسم: القيمة»
        rows = [head, f"🏆 <b>{best:.1f}</b> · {esc(title)} · 🥇 {rank}",
                f"⭐ Lv.{lv} {progress.bar((xp - lo) / max(1, hi - lo))}",
                "",
                f"<b>📝 {T['sec_quiz']}</b>",
                f"🎯 {T['acc']}: {acc}",
                f"📝 {T['tests']}: {p.get('tests', 0)}",
                f"📚 {T['best']}: {esc(cat_label(L, c0[0])) + ' ' + format(c0[1] * 100, '.0f') + '%' if c0 else D}",
                f"📅 {T['week']}: {('#' + str(p['weekly_rank'])) if p.get('weekly_rank') else D}",
                f"🔥 {T['streak_l']}: {(u['streak'] if u else 0)}",
                f"🎖 {T['ach']}: {len(db.achievements_of(uid))}",
                "",
                f"<b>🎮 {T['sec_games']}</b>",
                f"🕹 {T['game']}: {top_game(uid, T, L) or D}"]
        rows += record_rows(uid, T, L)
        msgs = f"💬 {T['msgs']}: {db.msg_counts(uid, m.chat.id)[1]}"          # عدد رسائله في هذا المكان فقط
        rows += ["",
                 f"<b>👤 {T['sec_profile']}</b>",
                 msgs,
                 f"🧬 {T['type']}: {esc(code) if code else D}",
                 f"👥 {T['team']}: {esc(tm['name']) if tm else D}",
                 f"💎 {T['inv']}: {badge_label(ib, L) if ib else D}"]
        if in_group:
            rows += ["",
                     f"<b>🏁 {T['sec_here']}</b>",
                     f"🏁 {T['grp']}: {f'#{gr[0]}/{gr[1]}' if gr else D}",
                     f"🎖 {T['role']}: {role}"]
        text = "<blockquote expandable>" + "\n".join(rows) + "</blockquote>"
        return text, best, title

    def _target(m: Message):
        """صاحب الطلب، أو صاحب الرسالة التي رُدّ عليها."""
        rt = m.reply_to_message
        if rt and rt.from_user and not rt.from_user.is_bot and not getattr(rt, "is_automatic_forward", False) \
                and rt.sender_chat is None and rt.from_user.id != 777000:
            return rt.from_user
        return m.from_user

    @r.message(F.text, F.text.func(lambda s: bool(s) and s.strip(" !؟?.") in {"رسائلي", "عدد رسائلي", "رسايلي", "my messages"}))
    async def cmd_my_msgs(m: Message):
        if not m.from_user or m.from_user.is_bot or m.sender_chat is not None:
            return
        tg = _target(m)
        L = db.get_lang(m.from_user.id)
        _, here = db.msg_counts(tg.id, m.chat.id)           # العدد في هذه المحادثة فقط
        name = esc(tg.full_name)
        line = f"💬 <b>{name}</b>: {here} " + ("رسالة" if L != "en" else "messages")
        await m.reply(line, parse_mode="HTML")

    @r.message(F.text, F.text.func(lambda s: bool(s) and s.strip(" !؟?.") in {"صورتي", "صورة حسابي", "my photo"}))
    async def cmd_my_photo(m: Message):
        if not m.from_user or m.from_user.is_bot or m.sender_chat is not None:
            return
        tg = _target(m)
        L = db.get_lang(m.from_user.id)
        sent = None
        try:
            chat = await m.bot.get_chat(tg.id)
            if chat.photo:
                buf = await m.bot.download(chat.photo.big_file_id)
                if buf is not None:
                    sent = await m.reply_photo(BufferedInputFile(buf.read(), "photo.jpg"))
        except Exception:  # noqa: BLE001
            sent = None
        if sent is None:
            try:
                photos = await m.bot.get_user_profile_photos(tg.id, limit=1)
                if photos.total_count:
                    sent = await m.reply_photo(photos.photos[0][-1].file_id)
            except Exception:  # noqa: BLE001
                sent = None
        if sent is None:
            await m.reply("ما لقيت صورة لهذا الحساب 🖼" if L != "en" else "No profile photo found 🖼")

    @r.message(F.text, F.text.func(lambda s: bool(s) and s.strip(" !؟?.").lower() in WORDS))
    async def cmd_myid(m: Message):
        if m.sender_chat is not None:                              # باسم قناة أو مجموعة (أو مشرف مخفي)
            await chat_card(m)
            return
        if not m.from_user or m.from_user.is_bot:
            return
        uid = m.from_user.id
        L = db.get_lang(uid)
        now = time.time()
        if m.chat.type != "private":                                   # المهلة في القروبات فقط؛ في الخاص بلا مهلة
            wait = COOLDOWN - (now - last.get(uid, -1e9))
            if wait > 0:
                await m.reply(TXT[L if L in TXT else "ar"]["wait"].format(m=int(wait // 60) + 1))
                return
            last[uid] = now
            if len(last) > 5000:
                for k in [k for k, v in last.items() if now - v > COOLDOWN]:
                    last.pop(k, None)
        db.upsert_user(uid, m.from_user.full_name)
        target = m.from_user                                     # الرد على رسالة شخص: بطاقته هو
        rt = m.reply_to_message
        channel_post = rt is not None and (getattr(rt, "is_automatic_forward", False) or rt.sender_chat is not None)   # رد على منشور قناة: بطاقة الكاتب نفسه
        rep = rt.from_user if (rt and not channel_post) else None
        if rep and not rep.is_bot and rep.id != uid and rep.id != 777000:
            target = rep
        own = target.id == uid
        T = TXT[L if L in TXT else "ar"]
        text, best, title = await card(m, target, L)
        share_btn = None
        challenge = None
        try:
            me = (await m.bot.get_me()).username
            link = f"https://t.me/{me}?start=pf_{target.id}"
            share = t(L, "prof_share", score=f"{best:.1f}", title=title)
            share_btn = btn(T["share"], url=f"https://t.me/share/url?url={quote(link)}&text={quote(share)}")
            if own:                                              # «تحدّني»: رابط يعمل دقيقة واحدة فقط
                from .online import make_challenge
                code = make_challenge(uid, CHALLENGE_SECS)
                challenge = btn(T["challenge"], url=f"https://t.me/{me}?start=oc_{code}", style="success")
        except Exception:  # noqa: BLE001
            pass
        markup = kb([x for x in (challenge, share_btn) if x]) if (challenge or share_btn) else None   # مختصرة وجنب بعض
        sent = None
        try:
            try:                                                 # الصورة الحالية للحساب: معرّف صورة الملف الشخصي لا يصلح للإرسال مباشرة، فننزّلها ونرفعها
                chat = await m.bot.get_chat(target.id)
                if chat.photo:
                    buf = await m.bot.download(chat.photo.big_file_id)
                    if buf is not None:
                        sent = await m.reply_photo(BufferedInputFile(buf.read(), "photo.jpg"), caption=text,
                                                   parse_mode="HTML", reply_markup=markup)
            except Exception:  # noqa: BLE001  (لم يبدأ البوت أو الخصوصية): نرجع لسجل الصور
                sent = None
            if sent is None:
                photos = await m.bot.get_user_profile_photos(target.id, limit=1)
                if photos.total_count:
                    sent = await m.reply_photo(photos.photos[0][-1].file_id, caption=text, parse_mode="HTML", reply_markup=markup)
        except Exception:  # noqa: BLE001  (لا صورة ظاهرة/خصوصية: نرسل النص)
            sent = None
        if sent is None:
            sent = await m.reply(text, parse_mode="HTML", reply_markup=markup)
        if challenge and share_btn:
            task = asyncio.create_task(expire_challenge(m.bot, sent, kb([share_btn])))
            _BG.add(task)                                         # مرجع قوي حتى لا تُجمع المهمة، وتُزال عند انتهائها
            task.add_done_callback(_BG.discard)

    async def chat_card(m: Message) -> None:
        """بطاقة القناة/المجموعة التي أُرسلت الرسالة باسمها. المهلة لكل قناة أو مجموعة."""
        sc = m.sender_chat
        L = db.group_lang(m.chat.id) if m.chat.type in ("group", "supergroup") else "ar"
        now = time.time()
        wait = COOLDOWN - (now - last.get(sc.id, -1e9))
        if wait > 0:
            await m.reply(TXT[L if L in TXT else "ar"]["wait"].format(m=int(wait // 60) + 1))
            return
        last[sc.id] = now
        T = TXT[L if L in TXT else "ar"]
        kind = {"channel": T["channel"], "supergroup": T["group"], "group": T["group"]}.get(sc.type, sc.type)
        handle = f" · @{esc(sc.username)}" if sc.username else ""
        D = "—"
        desc = members = None
        photo = None
        full = None
        for ref in (sc.id, f"@{sc.username}" if sc.username else None):    # قناة البوت ليس فيها: نجرّب بالمعرّف العام
            if ref is None or full is not None:
                continue
            try:
                full = await m.bot.get_chat(ref)
            except Exception:  # noqa: BLE001
                logging.getLogger(__name__).info("myid: get_chat failed for %s", ref)
        if full is not None:
            photo = (full.photo.big_file_id or full.photo.small_file_id) if full.photo else None
            desc = (full.description or "")[:120] or None
            try:
                members = await m.bot.get_chat_member_count(full.id)
            except Exception:  # noqa: BLE001
                pass
        rows = [f"<b>📌 {T['sec_profile']}</b>",
                f"📌 {T['kind']}: {kind}",
                f"📝 {T['desc']}: {esc(desc) if desc else D}",
                f"👥 {T['members']}: {members if members is not None else D}",
                "",
                f"<b>🎮 {T['sec_games']}</b>"]
        try:                                                       # ترتيب هذا المكان من نتائج الألعاب فيه (إن وُجدت)
            top = db.conn.execute(
                """SELECT u.name AS name, SUM(r.points) pts FROM group_results r JOIN users u ON u.tg_id=r.tg_id
                   WHERE r.chat_id=? AND r.tg_id NOT IN (SELECT tg_id FROM admins) AND u.lb_hidden=0
                   GROUP BY r.tg_id ORDER BY pts DESC LIMIT 1""", (sc.id,)).fetchone()
            cnt = db.conn.execute("SELECT COUNT(DISTINCT tg_id) c FROM group_results WHERE chat_id=?", (sc.id,)).fetchone()["c"]
        except Exception:  # noqa: BLE001
            top, cnt = None, 0
        rows += [f"🏆 {T['top']}: {esc(top['name']) if top else D}",
                 f"🕹 {T['players']}: {cnt or D}"]
        text = (f"🪪 <b>{esc(sc.title or '?')}</b>{handle}\n🆔 <code>{sc.id}</code>\n"
                f"<blockquote expandable>" + "\n".join(rows) + "</blockquote>")
        if photo:
            try:
                await m.reply_photo(photo, caption=text, parse_mode="HTML")
                return
            except Exception:  # noqa: BLE001
                pass
        await m.reply(text, parse_mode="HTML")

    async def expire_challenge(bot, sent: Message, markup) -> None:
        await asyncio.sleep(CHALLENGE_SECS)
        try:
            await bot.edit_message_reply_markup(chat_id=sent.chat.id, message_id=sent.message_id, reply_markup=markup)
        except Exception:  # noqa: BLE001
            pass

    return r
