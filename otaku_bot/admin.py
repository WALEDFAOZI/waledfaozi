"""لوحة تحكم المالك داخل تليجرام: كل شيء من /admin بدون الرجوع للكود.

كيف يعرف البوت أنك المالك؟
  1) عند أول تشغيل بلا مشرفين يطبع البوت في السجل (Console) «كود تفعيل» لمرة واحدة؛ أرسله له: /claim الكود
  2) أو ضع رقمك في ADMIN_IDS في ملف .env (تعرف رقمك من /myid).
المالك وحده يضيف/يحذف المشرفين.
"""
from __future__ import annotations

import asyncio
import logging
import tempfile
import time
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError, TelegramRetryAfter
from aiogram import BaseMiddleware
from aiogram.filters import BaseFilter, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, FSInputFile, Message, MessageEntity

from . import anilist
from .backup import chat_status_text, enabled as backup_enabled, last_backup_text, make_zip, send_chat_backup
from .growth import growth_text, refresh_count
from . import absence, gate_link, group_daily


def arcade_remind_text(db) -> str:
    v = db.get_setting("arcade_remind_secs")
    v = "90" if v is None else v
    return "بدون" if v == "0" else f"{v} ثانية"
from .bot import btn, esc, kb
from urllib.parse import quote

from .config import CATEGORY_LABELS, ROOT
from .ctx import Ctx
from . import ui
from .content import ANIME_HELP, TF_HELP, parse_anime, parse_tf
from .games import item_key, load_games
from .recommend import hkey, load_anime
from .texts import t

log = logging.getLogger(__name__)
BROADCAST_GAP = 300          # أقل مدة بين رسالتين جماعيتين (ثواني) لتفادي الإرسال بالخطأ


class Flow(StatesGroup):
    wait = State()          # ننتظر رسالة نصية/صورة من المشرف؛ نوع المطلوب في data["act"]


class IsAdmin(BaseFilter):
    def __init__(self, ctx: Ctx):
        self.ctx = ctx

    async def __call__(self, event) -> bool:
        u = getattr(event, "from_user", None)
        return bool(u and self.ctx.is_admin(u.id))


async def nav(c: CallbackQuery, text: str, markup, parse_mode: str | None = "HTML") -> None:
    """يحدّث رسالة اللوحة مكانها (أسرع وبلا ازدحام)؛ وإن تعذّر (مثلًا الرسالة صورة) يرسل جديدة."""
    try:
        await c.message.edit_text(text, parse_mode=parse_mode, reply_markup=markup)
    except TelegramAPIError as e:
        if "not modified" in str(e).lower():
            return
        await c.message.answer(text, parse_mode=parse_mode, reply_markup=markup)


GAME_PREFIXES = {  # الأزرار التي تبدأ لعبة أو تكمّلها، والمفتاح الذي يوقفها
    "online_quiz": ("on:j:", "on:a:", "on:q:"),
    "mafia_online": ("mo:",),
    "arcade": ("ar:",),
    "chess": ("chs:",),
    "mafia": ("mf:cs", "mf:cp", "mf:cc", "mf:l:", "mf:s:", "mf:n:", "mf:v:"),
    "spy": ("sp:",),
    "heist": ("hs:",),
}
GAME_COMMANDS = {"/mafia": "mafia", "/spy": "spy", "/thief": "heist", "/xo": "arcade", "/rps": "arcade", "/c4": "arcade", "/chess": "chess"}


class GameGate(BaseMiddleware):
    """يمنع الألعاب المعطّلة من الأدمن، ويمنع من حظره الأدمن من الألعاب. المشرفون يتجاوزون المنع."""

    def __init__(self, ctx):
        self.ctx = ctx

    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if u is None or self.ctx.is_admin(u.id):
            return await handler(event, data)
        key = None
        if isinstance(event, CallbackQuery):
            d = event.data or ""
            for k, prefixes in GAME_PREFIXES.items():
                if d.startswith(prefixes):
                    key = k
                    break
        elif isinstance(event, Message) and event.text:
            word = event.text.split()[0].split("@")[0].lower()
            key = GAME_COMMANDS.get(word)
        if key is None:
            return await handler(event, data)
        db = self.ctx.db
        if db.game_banned(u.id):
            text = "⛔ أنت ممنوع من الألعاب حاليًا."
        elif not db.game_on(key):
            text = "🔧 هذه اللعبة متوقفة مؤقتًا."
        else:
            return await handler(event, data)
        if isinstance(event, CallbackQuery):
            try:
                await event.answer(text, show_alert=True)
            except Exception:  # noqa: BLE001
                pass
        elif isinstance(event, Message):
            try:
                await event.answer(text)
            except Exception:  # noqa: BLE001
                pass
        return None


class ClearPending(BaseMiddleware):
    """أي زر في اللوحة (عدا خطوات المعالج نفسه) يُلغي الإدخال المعلّق، حتى لا يُفسَّر كلامك العادي بالغلط."""
    KEEP = ("ad:aa:", "ad:ad:", "ad:ac:", "ad:ae:", "ad:bs:", "ad:bg", "ad:bt:", "ad:bi")

    async def __call__(self, handler, event, data):
        d = getattr(event, "data", None) or ""
        state = data.get("state")
        if state is not None and d.startswith("ad:") and not d.startswith(self.KEEP):
            await state.clear()
        return await handler(event, data)


def home_kb(reports: int = 0, feedback: int = 0, suggestions: int = 0):
    def n(label: str, k: int) -> str:
        return f"{label} ({k})" if k else label
    return kb(
        [btn("📡 الحالة المباشرة", "ad:status"), btn("📊 الإحصائيات", "ad:stats")],
        [btn(n("🚩 البلاغات", reports), "ad:rep"), btn(n("💬 الاقتراحات والملاحظات", feedback + suggestions), "ad:fb")],
        [btn("👤 المستخدمون", "ad:us"), btn("👥 المجموعات", "ad:grs")],
        [btn("➕ سؤال جديد", "ad:add"), btn("🔎 بحث/تعديل سؤال", "ad:find")],
        [btn("📣 رسالة جماعية", "ad:bc"), btn("🎮 الألعاب", "ad:gm")],
        [btn("📚 المحتوى", "ad:ct"), btn("🛡 العشائر", "ad:tm")],
        [btn("🖼 جلب أسئلة صور", "ad:img"), btn("💾 نسخة احتياطية", "ad:bak")],
        [btn("⚙️ الإعدادات", "ad:set"), btn("👑 المشرفون", "ad:adm")],
    )


BACK = [btn("🏠 لوحة التحكم", "ad:home")]


def fmt_q(q, src: str, reports: int = 0) -> str:
    opts = "\n".join(f"{'✅' if i == q.answer else '▫️'} {i + 1}) {esc(o)}" for i, o in enumerate(q.options))
    en = f"\n🇬🇧 {esc(q.q_en)}\n" + " | ".join(esc(o) for o in q.options_en) if q.q_en and q.options_en else ""
    pct = f"{100 * q.correct / q.asked:.0f}% من {q.asked}" if q.asked else "لا إجابات بعد"
    return (f"<b>#{q.id}</b> {'🟢 مفعّل' if q.active else '🔴 معطّل'} · {src}\n"
            f"📂 {CATEGORY_LABELS.get(q.category, q.category)} · صعوبة أساسية {q.base_difficulty:g} "
            f"(فعلية {q.difficulty:.1f})\n📈 نسبة النجاح: {pct}"
            + (f"\n🖼 بصورة" if q.image else "") + (f"\n🚩 بلاغات مفتوحة: {reports}" if reports else "")
            + f"\n\n<b>{esc(q.q)}</b>\n{opts}{en}")


def q_actions(qid: int, active: bool, deletable: bool):
    rows = [
        [btn("✏️ النص", f"ad:e:{qid}:q"), btn("📝 الخيارات", f"ad:e:{qid}:o")],
        [btn("✅ الجواب", f"ad:e:{qid}:a"), btn("🎚 الصعوبة", f"ad:e:{qid}:d")],
        [btn("📂 التصنيف", f"ad:e:{qid}:c"), btn("🖼 الصورة", f"ad:e:{qid}:i")],
        [btn("🇬🇧 الإنجليزي", f"ad:e:{qid}:en"),
         btn("🚫 تعطيل" if active else "✅ تفعيل", f"ad:t:{qid}")],
    ]
    if deletable:
        rows.append([btn("🗑 حذف نهائي", f"ad:x:{qid}")])
    rows.append(BACK)
    return kb(*rows)


def parse_en(text: str):
    """سطر السؤال ثم 4 خيارات (5 أسطر)."""
    lines = [x.strip() for x in text.strip().splitlines() if x.strip()]
    return (lines[0], lines[1:5]) if len(lines) == 5 else None


def build_admin_router(ctx: Ctx) -> Router:
    r = Router()
    db = ctx.db
    r.message.filter(F.chat.type == "private")                    # لوحة الأدمن في الخاص فقط
    r.callback_query.filter(F.message.chat.type == "private")
    r.message.filter(IsAdmin(ctx))
    r.callback_query.filter(IsAdmin(ctx))
    r.callback_query.outer_middleware(ClearPending())

    async def show_q(target: Message, qid: int, edit: bool = False):
        q = db.get_question(qid)
        if not q:
            await target.answer("السؤال غير موجود.")
            return
        src = db.question_source(qid)
        text = fmt_q(q, src, db.open_report_count(qid))
        markup = q_actions(qid, q.active, src != "file")
        if edit:
            try:
                await target.edit_text(text, parse_mode="HTML", reply_markup=markup)
                return
            except TelegramAPIError:
                pass
        if q.image:
            photo = q.image[3:] if q.image.startswith("tg:") else q.image
            try:
                await target.answer_photo(photo, caption=text[:1000], parse_mode="HTML", reply_markup=markup)
                return
            except TelegramAPIError:
                text += "\n⚠️ تعذّر عرض الصورة" + ("" if q.image.startswith("tg:") else f"\n🔗 {esc(q.image)}")
        await target.answer(text, parse_mode="HTML", reply_markup=markup)

    def home_parts() -> tuple[str, object]:
        """لوحة التحكم: لمحة حيّة في الأعلى، والأزرار مجمّعة بحسب العمل."""
        from . import VERSION, runguard
        try:
            s_, a_ = db.admin_stats(), db.activity_stats()
            c_ = db.chat_counts()
            text = ("🛠 <b>لوحة التحكم</b>\n━━━━━━━━━━━━━━━━\n"
                    f"👥 <b>{ui.fmt(s_['users'])}</b> مستخدم · 🟢 نشطون اليوم <b>{a_['act_day']}</b> · جدد اليوم {s_['new_today']}\n"
                    f"🏘 {c_['groups']} مجموعة · 📢 {c_['channels']} قناة · 🎮 جارٍ الآن: {running_games()}\n"
                    f"🚩 بلاغات مفتوحة: {s_['open_reports']} · 💬 ملاحظات: {sum(db.feedback_counts().values())} · "
                    f"📥 اقتراحات: {db.pending_count()}\n"
                    f"💾 {runguard.rss_mb()}MB · 🏷 <code>{VERSION}</code>")
        except Exception:  # noqa: BLE001  (لمحة فاشلة لا تعطّل اللوحة)
            log.exception("admin home summary failed")
            text = "🛠 <b>لوحة التحكم</b>"
        return text, home_kb(db.admin_stats()["open_reports"],
                             sum(db.feedback_counts().values()), db.pending_count())

    def running_games() -> int:
        from . import activegames
        return len(activegames._load(db))

    @r.message(Command("admin"))
    async def cmd_admin(m: Message, state: FSMContext):
        await state.clear()
        text, markup = home_parts()
        await m.answer(text, parse_mode="HTML", reply_markup=markup)

    def status_text() -> str:
        """حالة التشغيل: النسخة، الذاكرة، مدة التشغيل، الألعاب الجارية، وآخر نسخة احتياطية."""
        from . import VERSION, activegames, runguard
        up = int(time.time() - runguard.STARTED)
        d, rem = divmod(up, 86400)
        h, rem = divmod(rem, 3600)
        mem = runguard.rss_mb()
        limit = ""
        for f in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
            try:
                v = int(Path(f).read_text().strip())
                if 0 < v < 1 << 40:
                    limit = f" / {v >> 20}MB"
                break
            except (OSError, ValueError):
                continue
        games: dict[str, int] = {}
        for rec in activegames._load(db).values():
            games[rec.get("kind", "?")] = games.get(rec.get("kind", "?"), 0) + 1
        glines = "\n".join(f"• {k}: {n}" for k, n in sorted(games.items())) or "—"
        return (f"📡 <b>حالة البوت</b>\n🏷 النسخة: <code>{VERSION}</code>\n⏱ يعمل منذ: {d}ي {h}س {rem // 60}د\n"
                f"💾 الذاكرة: <b>{mem}MB</b>{limit}\n💽 آخر نسخة احتياطية: {last_backup_text(ctx)}\n"
                f"🎮 الألعاب الجارية:\n{glines}")

    @r.message(Command("status"))
    async def cmd_status(m: Message):
        await m.answer(status_text(), parse_mode="HTML")

    @r.message(Command("richtest"))
    async def cmd_richtest(m: Message):
        """تجربة «الرسالة الغنية» (أزرار داخل نص الرسالة) في الخاص للمالك فقط. تُرسل كاملةً أو يُعاد خطأ تيليجرام كما هو."""
        if not ctx.is_owner(m.from_user.id):
            return
        from aiogram.methods import TelegramMethod

        class SendRichRaw(TelegramMethod[Message]):
            __returning__ = Message
            __api_method__ = "sendRichMessage"
            chat_id: int
            rich_message: dict

        me = (await m.bot.get_me()).username
        link = f"https://t.me/{me}"
        share = f"https://t.me/share/url?url={quote(link)}&text={quote('جرّب بوت الأوتاكو!')}"
        try:
            tmp = await m.answer_photo(FSInputFile(ROOT / "assets" / "events" / "mafia_start.jpg"))
            fid = tmp.photo[-1].file_id
            await tmp.delete()
            blocks = [
                {"type": "photo", "photo": {"type": "photo", "media": fid}},
                {"type": "paragraph", "text": "🔪 تجربة رسالة غنية: الأزرار داخل الرسالة نفسها."},
                {"type": "buttons", "buttons": [{"text": "📤 شارك", "url": share, "style": "primary"},
                                                {"text": "🎮 جرّب البوت", "url": link, "style": "success"}]},
            ]
            await m.bot(SendRichRaw(chat_id=m.chat.id, rich_message={"blocks": blocks}))
        except Exception as e:  # noqa: BLE001
            await m.answer(f"❌ رفضها تيليجرام أو لم تُدعم:\n<code>{esc(str(e))[:900]}</code>", parse_mode="HTML")
        try:                                                     # التجربة الثانية: رسالة غنية بلا أزرار أولًا، ثم نضيف صف الأزرار بالتعديل (editMessageText)
            class EditRichRaw(TelegramMethod[Message]):
                __returning__ = Message
                __api_method__ = "editMessageText"
                chat_id: int
                message_id: int
                rich_message: dict

            base = blocks[:2]
            sent = await m.bot(SendRichRaw(chat_id=m.chat.id, rich_message={"blocks": base[:1] + [
                {"type": "paragraph", "text": "🖼 تجربة 2: أُرسلت بلا أزرار، ثم يُضاف صف الأزرار بالتعديل."}]}))
            await asyncio.sleep(2)
            await m.bot(EditRichRaw(chat_id=m.chat.id, message_id=sent.message_id, rich_message={"blocks": [
                blocks[0],
                {"type": "paragraph", "text": "🖼 تجربة 2: أُرسلت بلا أزرار، ثم أُضيف صف الأزرار بالتعديل ✅"},
                blocks[2]]}))
        except Exception as e:  # noqa: BLE001
            await m.answer(f"❌ التجربة 2 فشلت:\n<code>{esc(str(e))[:900]}</code>", parse_mode="HTML")

    @r.callback_query(F.data == "ad:status")
    async def cb_status(c: CallbackQuery):
        await c.answer()
        await nav(c, status_text(), kb([btn("🔄 تحديث", "ad:status"), btn("📊 الإحصائيات", "ad:sx:now")], BACK))

    @r.callback_query(F.data == "ad:home")
    async def cb_home(c: CallbackQuery, state: FSMContext):
        await state.clear()
        await c.answer()
        text, markup = home_parts()
        await nav(c, text, markup)

    # ── المجموعات: عرض وإدارة ───────────────────────────────
    GPAGE = 8

    def ago(ts: float) -> str:
        if not ts:
            return "لم تلعب"
        d = int((time.time() - ts) // 86400)
        return "اليوم" if d <= 0 else f"قبل {d} يوم"

    @r.callback_query(F.data.regexp(r"^ad:grs(:\d+)?$"))
    async def cb_groups(c: CallbackQuery):
        await c.answer()
        page = int(c.data.split(":")[2]) if c.data.count(":") == 2 else 0
        rows, total = db.groups_overview(GPAGE, page * GPAGE)
        btns = [[btn(f"{'🔔' if group_daily.is_on(db, x['chat_id']) else '🔕'} {(x['title'] or str(x['chat_id']))[:26]} · 🎮{x['games']} · {ago(x['last'])}",
                     f"ad:gr:{x['chat_id']}")] for x in rows]
        nav_row = []
        if page > 0:
            nav_row.append(btn("◀️", f"ad:grs:{page - 1}"))
        if (page + 1) * GPAGE < total:
            nav_row.append(btn("▶️", f"ad:grs:{page + 1}"))
        await nav(c, f"👥 <b>المجموعات</b> ({total})\n🔔 سؤال اليوم شغّال · 🔕 موقوف\nالأنشط أولًا. اضغط مجموعة لإدارتها:",
                  kb(*btns, *([nav_row] if nav_row else []),
                     [btn("🔔 سؤال اليوم للكل: " + ("✅ يعمل" if db.get_setting("gdaily_all", "1") == "1" else "⛔ موقوف"), "ad:gda")], BACK))

    @r.callback_query(F.data == "ad:gda")
    async def cb_gdaily_all(c: CallbackQuery):
        on = db.get_setting("gdaily_all", "1") == "1"
        db.set_setting("gdaily_all", "0" if on else "1")
        await c.answer("⛔ أُوقف سؤال اليوم في كل المجموعات" if on else "✅ عاد سؤال اليوم", show_alert=True)
        c.data = "ad:grs"
        await cb_groups(c)

    def group_view(chat_id: int):
        row = db.conn.execute("SELECT title, lang, created_at FROM group_chats WHERE chat_id=?", (chat_id,)).fetchone()
        if not row:
            return None
        st = db.conn.execute("SELECT COUNT(*) n, COUNT(DISTINCT tg_id) p, COALESCE(MAX(at),0) last FROM group_results WHERE chat_id=?",
                             (chat_id,)).fetchone()
        text = (f"👥 <b>{esc(row['title'] or '?')}</b>\n🆔 <code>{chat_id}</code> · 🌐 {row['lang']}\n"
                f"🎮 {st['n']} نتيجة · 🙋 {st['p']} لاعب · آخر لعب: {ago(st['last'])}\n"
                f"🔔 سؤال اليوم: <b>{'يعمل' if group_daily.is_on(db, chat_id) else 'موقوف'}</b>")
        on = group_daily.is_on(db, chat_id)
        markup = kb([btn("🔕 أوقف سؤال اليوم" if on else "🔔 شغّل سؤال اليوم", f"ad:grd:{chat_id}")],
                    [btn("📣 أرسل رسالة", f"ad:grm:{chat_id}"), btn("⛔ أوقف اللعبة الجارية", f"ad:grx:{chat_id}")],
                    [btn("🚪 اخرج من المجموعة", f"ad:grl:{chat_id}")],
                    [btn("◀️ المجموعات", "ad:grs")], BACK)
        return text, markup

    @r.callback_query(F.data.regexp(r"^ad:gr:-?\d+$"))
    async def cb_group(c: CallbackQuery):
        await c.answer()
        v = group_view(int(c.data.split(":")[2]))
        if not v:
            await nav(c, "المجموعة غير موجودة.", kb([btn("◀️ المجموعات", "ad:grs")], BACK))
            return
        await nav(c, *v)

    @r.callback_query(F.data.regexp(r"^ad:grd:-?\d+$"))
    async def cb_group_daily(c: CallbackQuery):
        chat = int(c.data.split(":")[2])
        db.set_setting(group_daily.KEY.format(chat=chat), "0" if group_daily.is_on(db, chat) else "1")
        await c.answer("✅ تم")
        v = group_view(chat)
        if v:
            await nav(c, *v)

    @r.callback_query(F.data.regexp(r"^ad:grx:-?\d+$"))
    async def cb_group_stop(c: CallbackQuery):
        chat = int(c.data.split(":")[2])
        res = None
        for hook in ctx.stop_hooks:
            res = await hook(c.bot, chat, c.from_user.id) or res
        await c.answer("⛔ أُوقفت اللعبة الجارية" if res == "stopped" else "لا توجد لعبة جارية هناك", show_alert=True)

    @r.callback_query(F.data.regexp(r"^ad:grm:-?\d+$"))
    async def cb_group_msg(c: CallbackQuery, state: FSMContext):
        await c.answer()
        await state.set_state(Flow.wait)
        await state.update_data(act="grmsg", chat=int(c.data.split(":")[2]))
        await c.message.answer("أرسل نص الرسالة التي تُنشر في المجموعة (أو اضغط إلغاء):",
                               reply_markup=kb([btn("إلغاء", f"ad:gr:{c.data.split(':')[2]}")]))

    @r.callback_query(F.data.regexp(r"^ad:grl:-?\d+$"))
    async def cb_group_leave(c: CallbackQuery):
        await c.answer()
        chat = c.data.split(":")[2]
        await nav(c, "🚪 متأكد تبي البوت يخرج من هذه المجموعة؟ تُحذف من السجلات.",
                  kb([btn("✅ نعم، اخرج", f"ad:grL:{chat}"), btn("إلغاء", f"ad:gr:{chat}")]))

    @r.callback_query(F.data.regexp(r"^ad:grL:-?\d+$"))
    async def cb_group_leave_yes(c: CallbackQuery):
        chat = int(c.data.split(":")[2])
        try:
            await c.bot.leave_chat(chat)
        except TelegramAPIError:
            pass
        db.forget_chat(chat)
        await c.answer("🚪 خرج البوت", show_alert=True)
        c.data = "ad:grs"
        await cb_groups(c)

    @r.message(Command("flagged"))
    async def cmd_flagged(m: Message):
        rows = db.suspicious_questions()
        await m.answer("لا توجد أسئلة مشبوهة ✅" if not rows else "⚠️ نسبة نجاحها ≤ 27%:\n\n" + "\n".join(
            f"#{x['id']} ({x['pct']}% من {x['asked']}) {x['q']}" for x in rows[:20]))

    # ── الإحصائيات ──────────────────────────────────────────
    STATS_SECTIONS = [("now", "⚡ الآن"), ("period", "📅 الفترات"), ("users", "👥 المستخدمون"),
                      ("tests", "✅ الاختبارات"), ("games", "🎮 الألعاب"), ("health", "🎯 الصحة والأسئلة"),
                      ("bank", "📚 البنك والمراجعات"), ("growth", "📈 النمو")]

    def stats_menu_kb():
        rows = [[btn(label, f"ad:sx:{key}") for key, label in STATS_SECTIONS[i:i + 2]] for i in range(0, len(STATS_SECTIONS), 2)]
        return kb(*rows, BACK)

    def stats_section(ctx_, key: str, s: dict, a: dict) -> str:
        """نص قسم واحد من الإحصائيات. كل قسم رسالة قصيرة تُفتح عند الطلب."""
        from . import mafia_game, online, spy_game
        feedback_counts = db.feedback_counts
        now_h = time.strftime('%H:%M', time.gmtime(time.time() + 3 * 3600))
        pct = lambda x, y: f"{100 * x / y:.0f}%" if y else "—"  # noqa: E731
        head = f"📊 <b>إحصائيات البوت</b> · <i>توقيت مكة {now_h}</i>\n━━━━━━━━━━━━━━━━\n"
        if key == "now":
            live_mafia = sum(1 for g in mafia_game.games.values() if g.state != "done")
            live_spy = sum(1 for g in spy_game.games.values() if g.state != "done")
            queues = " · ".join(f"{k}: {len(v)}" for k, v in online.queue.items()) or "—"
            return head + (
                "⚡ <b>التفاعل الآن</b>\n"
                f"• متفاعلون آخر ساعة: <b>{a['act_hour']}</b>\n"
                f"  ↳ أجابوا أسئلة: {a['hour_quiz']} · ألعاب: {a['hour_games']} · مجموعات: {a['hour_groups']}\n"
                f"• إجابات آخر ساعة: {a['hour_answers']} · اختبارات مكتملة: {a['hour_tests_done']}\n"
                f"• يختبرون الآن: <b>{a['in_test_now']}</b>\n\n"
                "🎲 <b>الجلسات الجارية</b>\n"
                f"• المافيا: {live_mafia} · برا السالفة: {live_spy}\n"
                f"• طوابير أونلاين: {queues}\n"
                f"• مباريات أونلاين جارية: {len(online.matches)}")
        if key == "period":
            return head + (
                "📅 <b>التفاعل حسب الفترة</b>\n"
                f"• آخر 24 ساعة: <b>{a['act_day']}</b>\n"
                f"• آخر 7 أيام: <b>{a['act_week']}</b>\n"
                f"• الاحتفاظ اليومي (يوم بعد التسجيل): {a['d1_retention']} من {a['d1_base']} "
                f"({pct(a['d1_retention'], a['d1_base'])})")
        if key == "users":
            c = db.chat_counts()
            return head + (
                "👥 <b>المستخدمون</b>\n"
                f"• الإجمالي: <b>{ui.fmt(s['users'])}</b>\n"
                f"• جدد: آخر ساعة {a['new_hour']} · اليوم {s['new_today']} · آخر 7 أيام {s['new_7d']}\n"
                f"• عادوا لاختبارين فأكثر: {s['returning']}\n"
                f"• حظروا البوت: {a['blocked']}\n\n"
                "🏘 <b>الأماكن التي فيها البوت</b>\n"
                f"• القنوات: <b>{ui.fmt(c['channels'])}</b>\n"
                f"• المجموعات: <b>{ui.fmt(c['groups'])}</b>\n"
                f"• مجموعات لعبت خلال 7 أيام: {a['groups_week']} من {c['groups']}")
        if key == "tests":
            done = f"{100 * s['finished_7d'] / s['started_7d']:.0f}%" if s["started_7d"] else "—"
            avg = f"{s['avg_score']:.1f}" if s["avg_score"] is not None else "—"
            modes = "\n".join(f"  • {k}: {v}" for k, v in s["modes"].items()) or "  —"
            return head + (
                "✅ <b>الاختبارات</b>\n"
                f"• منتهية: <b>{s['finished_total']}</b>\n"
                f"• اليوم: {s['finished_today']} · آخر 7 أيام: {a['tests_7d']}\n"
                f"• نسبة الإكمال (7 أيام): {done}\n"
                f"• متوسط التقييم (7 أيام): {pct(a['avg_full_7d'] or 0, 10) if a['avg_full_7d'] else '—'} "
                f"({avg} من 10 لكل الأوقات)\n\n"
                f"🧭 <b>الأوضاع</b>\n{modes}")
        if key == "games":
            kinds = "\n".join(f"  • {k}: {v}" for k, v in a["game_kinds_week"].items()) or "  —"
            return head + (
                "🎮 <b>الألعاب آخر 7 أيام</b>\n"
                f"{kinds}\n\n"
                f"• مجموعات نشطة: {a['groups_week']}\n"
                f"• قنوات مربوطة: {a['channels_linked']}")
        if key == "health":
            cats = "\n".join(f"  • {CATEGORY_LABELS.get(k, k)}: {100 * x:.0f}% ({n})" for k, x, n in s["cat_acc"]) or "  —"
            hard = "\n".join(f"  #{i} {esc(q[:40])} — {p:.0f}% ({n})" for i, q, p, n in s["hardest"]) or "  —"
            easy = "\n".join(f"  #{i} {esc(q[:40])} — {p:.0f}% ({n})" for i, q, p, n in s["easiest"]) or "  —"
            return head + (f"🎯 <b>نسبة الصحة حسب التصنيف</b>\n{cats}\n\n"
                           f"🧗 <b>أصعب الأسئلة</b>\n{hard}\n\n🌱 <b>أسهل الأسئلة</b>\n{easy}")
        if key == "bank":
            return head + (
                "📚 <b>البنك</b>\n"
                f"• {s['bank_active']} مفعّل · {s['bank_disabled']} معطّل\n"
                f"• 🇬🇧 {s['bank_en']} إنجليزي · 🖼 {s['bank_img']} بصورة\n\n"
                "🚩 <b>المراجعات</b>\n"
                f"• بلاغات أسئلة/ألعاب مفتوحة: {s['open_reports']}\n"
                f"• اقتراحات أسئلة بانتظار: {s['pending_suggestions']}\n"
                f"• ملاحظات واقتراحات بانتظار: {sum(feedback_counts().values())}")
        return head + growth_text(ctx_)

    @r.callback_query(F.data == "ad:stats")
    async def cb_stats(c: CallbackQuery):
        await c.answer()
        await refresh_count(c.bot, ctx, max_age=3600)          # قياس عدد مشتركي القناة (مرة كل ساعة كحد أقصى)
        await nav(c, "📊 <b>إحصائيات البوت</b>\nاختر القسم:", stats_menu_kb())

    @r.callback_query(F.data.regexp(r"^ad:sx:(now|period|users|tests|games|health|bank|growth)$"))
    async def cb_stats_section(c: CallbackQuery):
        await c.answer()
        key = c.data.split(":")[2]
        s, a = db.admin_stats(), db.activity_stats()
        markup = kb([btn("🔙 الإحصائيات", "ad:stats")], BACK)
        await nav(c, stats_section(ctx, key, s, a), markup)

    # ── البلاغات ────────────────────────────────────────────
    @r.callback_query(F.data == "ad:rep")
    async def cb_reports(c: CallbackQuery):
        await c.answer()
        rows, games = db.open_reports_grouped(), db.game_reports_grouped()
        if not rows and not games:
            await nav(c, "لا توجد بلاغات مفتوحة 🎉", kb(BACK), None)
            return
        thr = ctx.report_threshold()
        btns = [[btn(f"{'🔴' if x['n'] >= thr else '🟡'} #{x['qid']} ({x['n']}) {x['q'][:30]}", f"ad:rv:{x['qid']}")]
                for x in rows]
        btns += [[btn(f"{'🔴' if x['n'] >= thr else '🟡'} 🎮 ({x['n']}) {x['label'][:34]}", f"ad:gv:{x['kind']}:{x['key']}")]
                 for x in games]
        await nav(c, f"🚩 البلاغات المفتوحة (🔴 = وصلت العتبة {thr}):", kb(*btns, BACK), None)

    # بلاغات عناصر الألعاب: التعديل الدائم في data/games.json، لكن يمكنك هنا إخفاء العنصر فورًا من اللعبة
    @r.callback_query(F.data.regexp(r"^ad:gv:(tf|ord|char|quote|anime):[0-9a-f]{12}$"))
    async def cb_game_review(c: CallbackQuery):
        await c.answer()
        _, _, kind, key = c.data.split(":")
        info = db.game_report_info(kind, key)
        if not info:
            await c.message.answer("هذا البلاغ تمّت مراجعته.", reply_markup=kb(BACK))
            return
        reasons = "\n".join(f"  • {k}: {v}" for k, v in info["reasons"].items())
        rows = [[btn("🙈 تجاهل البلاغات", f"ad:gd:{kind}:{key}")]]
        if kind != "ord":
            rows.insert(0, [btn("🚫 أخفِه من اللعبة", f"ad:gh:{kind}:{key}")])
        await c.message.answer(f"🎮 <b>بلاغ على عنصر لعبة</b> ({info['n']})\n{esc(info['label'])}\n\nالأسباب:\n{esc(reasons)}",
                               parse_mode="HTML", reply_markup=kb(*rows, BACK))

    @r.callback_query(F.data.regexp(r"^ad:gh:(tf|char|quote|anime):[0-9a-f]{12}$"))
    async def cb_game_hide(c: CallbackQuery):
        _, _, kind, key = c.data.split(":")
        db.hide_game_item(key)
        db.close_game_reports(kind, key, "resolved")
        await c.answer("🚫 أُخفي من اللعبة", show_alert=True)

    @r.callback_query(F.data.regexp(r"^ad:gd:(tf|ord|char|quote|anime):[0-9a-f]{12}$"))
    async def cb_game_dismiss(c: CallbackQuery):
        _, _, kind, key = c.data.split(":")
        db.close_game_reports(kind, key, "dismissed")
        await c.answer("🙈 تم تجاهل البلاغات", show_alert=True)

    @r.callback_query(F.data.startswith("ad:rv:"))
    async def cb_review(c: CallbackQuery):
        await c.answer()
        qid = int(c.data.split(":")[2])
        reasons = "\n".join(f"  • {k}: {v}" for k, v in db.report_reasons(qid).items()) or "  —"
        await c.message.answer(f"🚩 أسباب البلاغات على #{qid}:\n{reasons}")
        await show_q(c.message, qid)
        await c.message.answer("بعد المراجعة:", reply_markup=kb(
            [btn("🙈 تجاهل البلاغات", f"ad:dm:{qid}")], BACK))

    @r.callback_query(F.data.startswith("ad:dm:"))
    async def cb_dismiss(c: CallbackQuery):
        db.close_reports(int(c.data.split(":")[2]), "dismissed")
        await c.answer("تم تجاهل البلاغات", show_alert=True)

    # ── عرض/تعديل سؤال ──────────────────────────────────────
    # ── المحتوى: عبارات صح/غلط وأنمي من اللوحة (تُحفظ في القاعدة فتشملها النسخ الاحتياطية) ──
    @r.callback_query(F.data == "ad:ct")
    async def cb_content(c: CallbackQuery):
        await c.answer()
        await nav(c, "📚 <b>إدارة المحتوى</b>\nما تضيفه هنا يظهر فورًا في البوت ولا يحتاج إعادة رفع.",
                  kb([btn("➕ عبارة صح/غلط", "ad:ctf"), btn("➕ أنمي", "ad:can")],
                     [btn(f"🙈 المخفيّات ({len(db.game_hidden())})", "ad:hid")], BACK))

    @r.callback_query(F.data.in_({"ad:ctf", "ad:can"}))
    async def cb_content_add(c: CallbackQuery, state: FSMContext):
        await c.answer()
        act = "ctf" if c.data == "ad:ctf" else "can"
        await state.set_state(Flow.wait)
        await state.update_data(act=act)
        await c.message.answer(TF_HELP if act == "ctf" else ANIME_HELP, parse_mode="HTML",
                               reply_markup=kb([btn("إلغاء", "ad:ct")]))

    def hidden_labels() -> dict[str, str]:
        labels = {item_key(x[0]): "✅❌ " + x[0] for x in load_games()["tf"]}
        labels.update({item_key(row[0]): "✅❌ " + row[0] for _, row in db.extras("tf")})
        labels.update({hkey(a): "🎬 " + a["ar"] for a in load_anime() + [a for _, a in db.extras("anime")]})
        return labels

    @r.callback_query(F.data == "ad:hid")
    async def cb_hidden(c: CallbackQuery):
        await c.answer()
        labels = hidden_labels()
        hid = sorted(db.game_hidden())[:25]
        if not hid:
            await nav(c, "لا يوجد شيء مخفي ✅", kb([btn("⬅️ المحتوى", "ad:ct")]))
            return
        await nav(c, "🙈 المخفيّات (اضغط لإعادة الإظهار):",
                  kb(*[[btn(("↩️ " + labels.get(k, "عنصر لعبة " + k))[:50], f"ad:uh:{k}")] for k in hid],
                     [btn("⬅️ المحتوى", "ad:ct")]))

    @r.callback_query(F.data.regexp(r"^ad:uh:[0-9a-f]{12}$"))
    async def cb_unhide(c: CallbackQuery):
        db.unhide_game_item(c.data.split(":")[2])
        await c.answer("↩️ أُعيد", show_alert=True)

    # ── بحث عن مستخدم وإدارته ──────────────────────────────
    @r.callback_query(F.data == "ad:us")
    async def cb_user_search(c: CallbackQuery, state: FSMContext):
        await c.answer()
        await state.set_state(Flow.wait)
        await state.update_data(act="user")
        await c.message.answer("أرسل رقم المستخدم (ID) أو جزءًا من اسمه:")

    @r.callback_query(F.data.regexp(r"^ad:uv:\d+$"))
    async def cb_user_view(c: CallbackQuery):
        await c.answer()
        uid = int(c.data.split(":")[2])
        u = db.get_user(uid)
        if not u:
            await nav(c, "هذا المستخدم غير موجود.", kb(BACK))
            return
        games_n = db.conn.execute("SELECT COUNT(*) n FROM game_sessions WHERE tg_id=?", (uid,)).fetchone()["n"]
        banned = db.game_banned(uid)
        text = (f"👤 <b>{esc(u['name'] or '?')}</b>\n"
                f"🆔 <code>{uid}</code> · 🌐 {db.get_lang(uid)}\n"
                f"📝 اختبارات: {u['tests_taken']} · أفضل تقييم: {u['best_score'] or 0:.1f}\n"
                f"🎮 جلسات ألعاب: {games_n}\n"
                f"📅 انضم: {time.strftime('%Y-%m-%d', time.gmtime(u['created_at'] + 3 * 3600))}\n"
                f"🎲 الألعاب: {'⛔ ممنوع منها' if banned else '✅ مسموح'}")
        rows = [[btn("✅ رفع المنع من الألعاب" if banned else "🚫 منعه من الألعاب",
                     f"ad:ub:{uid}:{0 if banned else 1}")],
                [btn("✉️ إرسال رسالة خاصة", f"ad:um:{uid}")]]
        await nav(c, text, kb(*rows, [btn("🔎 بحث آخر", "ad:us")], BACK))

    @r.callback_query(F.data.regexp(r"^ad:ub:\d+:[01]$"))
    async def cb_user_ban(c: CallbackQuery):
        _, _, uid, flag = c.data.split(":")
        db.set_game_banned(int(uid), flag == "1")
        await c.answer("تم")
        await cb_user_view(c)

    @r.callback_query(F.data.regexp(r"^ad:um:\d+$"))
    async def cb_user_dm(c: CallbackQuery, state: FSMContext):
        await c.answer()
        await state.set_state(Flow.wait)
        await state.update_data(act="udm", target=int(c.data.split(":")[2]))
        await c.message.answer("أرسل نص الرسالة وسيصل للمستخدم في الخاص:")

    # ── تشغيل وإيقاف الألعاب ────────────────────────────────
    GAME_SWITCHES = [("online_quiz", "🌐 أونلاين (أسئلة)"), ("mafia_online", "🎩 مافيا أونلاين"),
                     ("arcade", "🎲 ألعاب ثنائية"), ("mafia", "🎩 مافيا (مجموعات/قنوات)"), ("spy", "🕵️ برا السالفة"),
                     ("heist", "💎 سارق الجوهرة")]

    def games_view():
        rows = [[btn(f"{'✅' if db.game_on(k) else '⛔'} {label}", f"ad:gt:{k}")] for k, label in GAME_SWITCHES]
        return ("🎮 <b>الألعاب المتاحة</b>\nاضغط اللعبة لتشغيلها أو إيقافها. المعطّلة تُغلق في كل الأماكن فورًا.",
                kb(*rows, BACK))

    @r.callback_query(F.data == "ad:gm")
    async def cb_games(c: CallbackQuery):
        await c.answer()
        text, markup = games_view()
        await nav(c, text, markup)

    @r.callback_query(F.data.regexp(r"^ad:gt:(online_quiz|mafia_online|arcade|mafia|spy|heist)$"))
    async def cb_game_toggle(c: CallbackQuery):
        key = c.data.split(":")[2]
        db.set_game_on(key, not db.game_on(key))
        await c.answer("تم")
        text, markup = games_view()
        await nav(c, text, markup)

    @r.callback_query(F.data == "ad:find")
    async def cb_find(c: CallbackQuery, state: FSMContext):
        await c.answer()
        await state.set_state(Flow.wait)
        await state.update_data(act="find")
        await c.message.answer("أرسل رقم السؤال أو جزءًا من نصه (عربي/English):")

    @r.callback_query(F.data.regexp(r"^ad:q:\d+$"))
    async def cb_open_q(c: CallbackQuery):
        await c.answer()
        await show_q(c.message, int(c.data.split(":")[2]))

    @r.callback_query(F.data.startswith("ad:t:"))
    async def cb_toggle(c: CallbackQuery):
        qid = int(c.data.split(":")[2])
        q = db.get_question(qid)
        db.set_question_active(qid, not q.active)
        if q.active:                          # التعطيل يُغلق البلاغات المفتوحة عليه
            db.close_reports(qid, "resolved")
        await c.answer("تم التعطيل" if q.active else "تم التفعيل")
        await show_q(c.message, qid, edit=True)

    @r.callback_query(F.data.startswith("ad:x:"))
    async def cb_delete(c: CallbackQuery):
        qid = int(c.data.split(":")[2])
        ok = db.delete_question(qid)
        await c.answer("🗑 حُذف" if ok else "أسئلة الملف لا تُحذف (عطّلها بدل ذلك)", show_alert=True)

    PROMPTS = {
        "q": "أرسل نص السؤال الجديد:",
        "o": "أرسل 4 خيارات، كل خيار في سطر:",
        "i": "أرسل الصورة الجديدة (كصورة)، أو أرسل كلمة «حذف» لإزالتها:",
        "en": "أرسل النسخة الإنجليزية (5 أسطر: السؤال ثم 4 خيارات بنفس ترتيب العربي)، أو «حذف» لإزالتها:",
    }

    @r.callback_query(F.data.regexp(r"^ad:e:\d+:(q|o|i|en|a|d|c)$"))
    async def cb_edit(c: CallbackQuery, state: FSMContext):
        await c.answer()
        _, _, qid, field = c.data.split(":")
        qid = int(qid)
        q = db.get_question(qid)
        if field in PROMPTS:
            await state.set_state(Flow.wait)
            await state.update_data(act="edit", qid=qid, field=field)
            await c.message.answer(PROMPTS[field])
        elif field == "a":
            await c.message.answer("اختر الجواب الصحيح:", reply_markup=kb(
                [btn(str(i + 1), f"ad:sa:{qid}:{i}") for i in range(len(q.options))]))
        elif field == "d":
            await c.message.answer("اختر الصعوبة الأساسية:", reply_markup=kb(
                [btn(str(i), f"ad:sd:{qid}:{i}") for i in range(1, 6)],
                [btn(str(i), f"ad:sd:{qid}:{i}") for i in range(6, 11)]))
        else:
            await c.message.answer("اختر التصنيف:", reply_markup=kb(
                *[[btn(lbl, f"ad:sc:{qid}:{k}")] for k, lbl in CATEGORY_LABELS.items()]))

    @r.callback_query(F.data.regexp(r"^ad:s[adc]:\d+:"))
    async def cb_set_simple(c: CallbackQuery):
        _, kind, qid, val = c.data.split(":")
        qid = int(qid)
        if kind == "sa":
            db.update_question(qid, answer=int(val))
        elif kind == "sd":
            db.update_question(qid, base_difficulty=float(val))
        else:
            db.update_question(qid, category=val)
        await c.answer("✅ تم الحفظ")
        await show_q(c.message, qid)

    # ── إضافة سؤال جديد (معالج خطوة بخطوة) ─────────────────
    @r.callback_query(F.data == "ad:add")
    async def cb_add(c: CallbackQuery, state: FSMContext):
        await c.answer()
        await state.set_state(Flow.wait)
        await state.update_data(act="add", step="text", draft={})
        await c.message.answer("➕ <b>سؤال جديد</b>\nأرسل نص السؤال.\n"
                               "💡 لسؤال <b>بصورة</b>: أرسل الصورة ومعها النص كتعليق.",
                               parse_mode="HTML", reply_markup=kb([btn("إلغاء", "ad:home")]))

    async def add_next(m: Message, state: FSMContext, step: str, draft: dict):
        await state.update_data(step=step, draft=draft)
        if step == "options":
            await m.answer("أرسل 4 خيارات، كل خيار في سطر:")
        elif step == "answer":
            await m.answer("اختر الجواب الصحيح:", reply_markup=kb(
                [btn(str(i + 1), f"ad:aa:{i}") for i in range(4)]))
        elif step == "diff":
            await m.answer("اختر الصعوبة (1 سهل جدًا … 10 صعب جدًا):", reply_markup=kb(
                [btn(str(i), f"ad:ad:{i}") for i in range(1, 6)], [btn(str(i), f"ad:ad:{i}") for i in range(6, 11)]))
        elif step == "cat":
            await m.answer("اختر التصنيف:", reply_markup=kb(
                *[[btn(lbl, f"ad:ac:{k}")] for k, lbl in CATEGORY_LABELS.items()]))
        elif step == "en":
            await m.answer("🇬🇧 أرسل النسخة الإنجليزية (5 أسطر: السؤال ثم 4 خيارات بنفس الترتيب)، أو تخطَّ:",
                           reply_markup=kb([btn("تخطّي ⏭", "ad:ae:skip")]))

    async def save_new(m: Message, state: FSMContext, draft: dict):
        qid = db.add_question(draft["text"], draft["options"], draft["answer"], draft["cat"], draft["diff"],
                              image=draft.get("image"), q_en=draft.get("q_en"), options_en=draft.get("options_en"))
        await state.clear()
        await m.answer(f"✅ تمت الإضافة برقم #{qid}")
        await show_q(m, qid)

    async def pick(c: CallbackQuery, state: FSMContext, key: str, value, nxt: str):
        data = await state.get_data()
        if data.get("act") != "add":
            await c.answer("انتهت الجلسة، ابدأ من جديد")
            return
        await c.answer()
        draft = data["draft"]
        draft[key] = value
        await add_next(c.message, state, nxt, draft)

    @r.callback_query(F.data.regexp(r"^ad:aa:\d$"))
    async def cb_aa(c: CallbackQuery, state: FSMContext):
        await pick(c, state, "answer", int(c.data.split(":")[2]), "diff")

    @r.callback_query(F.data.regexp(r"^ad:ad:\d+$"))
    async def cb_ad(c: CallbackQuery, state: FSMContext):
        await pick(c, state, "diff", int(c.data.split(":")[2]), "cat")

    @r.callback_query(F.data.startswith("ad:ac:"))
    async def cb_ac(c: CallbackQuery, state: FSMContext):
        await pick(c, state, "cat", c.data.split(":")[2], "en")

    @r.callback_query(F.data == "ad:ae:skip")
    async def cb_ae(c: CallbackQuery, state: FSMContext):
        data = await state.get_data()
        if data.get("act") != "add":
            await c.answer("انتهت الجلسة")
            return
        await c.answer()
        await save_new(c.message, state, data["draft"])

    # ── استقبال رسائل المشرف حسب الحالة ────────────────────
    @r.message(Flow.wait, ~F.text.startswith("/"))
    async def on_input(m: Message, state: FSMContext):
        data = await state.get_data()
        act = data.get("act")
        text = (m.text or m.caption or "").strip()
        photo = f"tg:{m.photo[-1].file_id}" if m.photo else None

        if act == "freply":
            fb = db.get_feedback(data["fid"])
            await state.clear()
            if not fb:
                await m.answer("الرسالة غير موجودة.", reply_markup=kb(BACK))
                return
            try:
                await m.bot.send_message(fb["tg_id"], t(db.get_lang(fb["tg_id"]), "fb_reply", text=esc(text)), parse_mode="HTML")
                db.set_feedback_status(fb["id"], "answered")
                await m.answer("✅ وصل الرد.", reply_markup=kb([btn("◀️ الأنواع", "ad:fb")]))
            except TelegramAPIError:
                await m.answer("❌ تعذّر الإرسال (ربما حظر البوت).", reply_markup=kb([btn("◀️ الأنواع", "ad:fb")]))
            return

        if act in ("ctf", "can"):
            if act == "ctf":
                row, err = parse_tf(text)
            else:
                known = {a["key"] for a in load_anime()} | {a["key"] for _, a in db.extras("anime")}
                row, err = parse_anime(text, known)
            if err:
                await m.answer(f"❌ {err}\nصحّح وأرسل ثانية، أو اضغط إلغاء.", reply_markup=kb([btn("إلغاء", "ad:ct")]))
                return
            await state.clear()
            db.add_extra("tf" if act == "ctf" else "anime", row)
            await m.answer("✅ أُضيف ويظهر في البوت فورًا.", reply_markup=kb([btn("➕ إضافة أخرى", f"ad:{act}")],
                                                                              [btn("⬅️ المحتوى", "ad:ct")]))
            return

        if act == "user":
            await state.clear()
            rows = db.search_users(text)
            if not rows:
                await m.answer("ما لقيت مستخدمًا بهذا الاسم أو الرقم.", reply_markup=kb([btn("🔎 بحث آخر", "ad:us")], BACK))
                return
            await m.answer("النتائج:", reply_markup=kb(
                *[[btn(f"👤 {(x['name'] or '?')[:30]} · {x['tg_id']}", f"ad:uv:{x['tg_id']}")] for x in rows], BACK))
            return

        if act == "udm":
            await state.clear()
            target = data["target"]
            try:
                await m.bot.send_message(target, f"📩 رسالة من إدارة البوت:\n\n{esc(text)}", parse_mode="HTML")
                await m.answer("✅ وصلت الرسالة.", reply_markup=kb([btn("👤 المستخدم", f"ad:uv:{target}")], BACK))
            except TelegramAPIError:
                await m.answer("❌ تعذّر الإرسال (ربما حظر البوت).", reply_markup=kb([btn("👤 المستخدم", f"ad:uv:{target}")], BACK))
            return

        if act == "find":
            await state.clear()
            if text.isdigit():
                await show_q(m, int(text))
                return
            rows = db.search_questions(text)
            if not rows:
                await m.answer("ما لقيت شيئًا.", reply_markup=kb(BACK))
                return
            await m.answer("النتائج:", reply_markup=kb(
                *[[btn(f"{'🔴' if x['flagged'] else '🟢'} #{x['id']} {x['q'][:40]}", f"ad:q:{x['id']}")] for x in rows], BACK))

        elif act == "add":
            draft, step = data["draft"], data["step"]
            if step == "text":
                if photo:
                    draft["image"] = photo
                if not text:
                    await state.update_data(draft=draft)
                    await m.answer("✅ استلمت الصورة. الآن أرسل نص السؤال:" if photo else "أرسل نصًا للسؤال.")
                    return
                draft["text"] = text
                await add_next(m, state, "options", draft)
            elif step == "options":
                opts = [x.strip() for x in text.splitlines() if x.strip()]
                if len(opts) != 4 or len(set(opts)) != 4:
                    await m.answer("لازم 4 خيارات مختلفة، كل واحد في سطر. أعد المحاولة:")
                    return
                draft["options"] = opts
                await add_next(m, state, "answer", draft)
            elif step == "en":
                parsed = parse_en(text)
                if not parsed:
                    await m.answer("لازم 5 أسطر بالضبط (السؤال + 4 خيارات)، أو اضغط تخطّي:")
                    return
                draft["q_en"], draft["options_en"] = parsed
                await save_new(m, state, draft)

        elif act == "edit":
            qid, field = data["qid"], data["field"]
            q = db.get_question(qid)
            if field == "q" and text:
                db.update_question(qid, q=text)
            elif field == "o":
                opts = [x.strip() for x in text.splitlines() if x.strip()]
                if len(opts) != 4 or len(set(opts)) != 4:
                    await m.answer("لازم 4 خيارات مختلفة. أعد المحاولة:")
                    return
                db.update_question(qid, options=opts)
            elif field == "i":
                if photo:
                    db.update_question(qid, image=photo)
                elif text == "حذف":
                    db.update_question(qid, image=None)
                elif text.startswith("https://"):
                    db.update_question(qid, image=text)
                else:
                    await m.answer("أرسل صورة، أو رابط https، أو «حذف».")
                    return
            elif field == "en":
                if text == "حذف":
                    db.update_question(qid, q_en=None, options_en=None)
                else:
                    parsed = parse_en(text)
                    if not parsed:
                        await m.answer("لازم 5 أسطر بالضبط. أعد المحاولة:")
                        return
                    db.update_question(qid, q_en=parsed[0], options_en=parsed[1])
            else:
                await m.answer("لم أفهم، أعد المحاولة:")
                return
            await state.clear()
            await m.answer("✅ تم الحفظ")
            await show_q(m, qid)

        elif act == "bcast":
            if not text and not photo:
                await m.answer("أرسل نصًا أو صورة.")
                return
            if len(text) > 1000 and photo or len(text) > 4000:
                await m.answer("النص طويل جدًا (الحد 4000 حرف، أو 1000 مع صورة).")
                return
            ents = bc_entities(m, (m.text or m.caption or ""), text)
            await state.update_data(act="bcast_ready", bc_text=text, bc_photo=(photo[3:] if photo else None), bc_ents=ents)
            await send_one(m.bot, m.chat.id, text, photo[3:] if photo else None, ents)         # معاينة (بنفس التنسيق)
            await state.update_data(bc_sel=[], bc_idle=0)
            await m.answer("👆 هذه معاينة رسالتك. اختر الوجهات بالضغط عليها (✅ = تُرسل)، ثم أرسل:",
                           reply_markup=await bc_keyboard([], m.bot))

        elif act == "channel":
            await state.clear()
            val = "" if text.lower() in ("off", "تعطيل") else text if text.startswith("@") else f"@{text}"
            db.set_setting("required_channel", val)
            await m.answer(f"✅ القناة الآن: {val or 'معطّلة'}")

        elif act == "grmsg":
            chat = data.get("chat")
            await state.clear()
            try:
                await m.bot.send_message(chat, text)
                await m.answer("✅ نُشرت في المجموعة.", reply_markup=kb([btn("◀️ المجموعة", f"ad:gr:{chat}")], BACK))
            except TelegramAPIError as e:
                await m.answer(f"❌ تعذّر الإرسال: {e}", reply_markup=kb([btn("◀️ المجموعة", f"ad:gr:{chat}")], BACK))

        elif act == "absent_msg":
            await state.clear()
            if text in ("افتراضي", "default"):
                db.set_setting("absent_msg", "")
                await m.answer("✅ رجعت الرسالة الافتراضية")
            else:
                db.set_setting("absent_msg", text)
                await m.answer("✅ حُفظت. هكذا تظهر:\n\n" + absence.message(db, "ar", m.from_user.full_name, absence.days(db)),
                               parse_mode="HTML")

        elif act == "addadmin":
            await state.clear()
            if not ctx.is_owner(m.from_user.id):
                return
            if not text.lstrip("-").isdigit():
                await m.answer("أرسل رقم المستخدم (يعرفه من /myid).")
                return
            db.add_admin(int(text))
            await m.answer(f"✅ أضفت المشرف {text}")

    # ── الإعدادات ───────────────────────────────────────────
    def onoff(v: bool) -> str:
        return "✅ يعمل" if v else "⛔ موقوف"

    SET_PAGES = {"q": "⏱ الاختبارات", "r": "🚩 البلاغات", "a": "🤖 الأتمتة", "g": "👥 المجموعات", "c": "📢 القناة والنسخ"}

    def settings_view(page: str = "main"):
        """الإعدادات صفحات: رئيسية بملخص القيم الحالية، ثم صفحة لكل باب."""
        ch = ctx.channel() or "معطّل"
        back = [btn("◀️ الإعدادات", "ad:set")]
        if page == "q":
            return ("⏱ <b>إعدادات الاختبارات</b>\n\n"
                    f"مؤقت السؤال: <b>{ctx.timer() or 'بدون'}</b> ثانية\n"
                    f"الانتظار بين الاختبارات الكاملة: <b>{ctx.cooldown()}</b> دقيقة\n"
                    f"تذكير الدور في الألعاب الثنائية: <b>{arcade_remind_text(db)}</b>",
                    kb([btn(("✅ " if str(ctx.timer()) == str(v) else "") + "⏱ " + (str(v) if v else "بدون"), f"ad:st:{v}") for v in (0, 15, 20, 30, 45, 60)],
                       [btn(("✅ " if str(ctx.cooldown()) == str(v) else "") + f"⏳ {v}", f"ad:cd:{v}") for v in (0, 10, 30, 60, 120)],
                       [btn(f"🔔 {v}ث" if v else "🔔 بدون", f"ad:ar:{v}") for v in (0, 60, 90, 180)], back, BACK))
        if page == "r":
            return ("🚩 <b>إعدادات البلاغات</b>\n\n"
                    f"عتبة إشعار البلاغات: <b>{ctx.report_threshold()}</b> بلاغات مستقلة\n"
                    f"حد المستخدم اليومي: <b>{ctx.reports_per_day()}</b>",
                    kb([btn(("✅ " if ctx.report_threshold() == v else "") + f"🚩 عتبة {v}", f"ad:rt:{v}") for v in (1, 2, 3, 5)],
                       [btn(("✅ " if ctx.reports_per_day() == v else "") + f"🚩 يوميًا {v}", f"ad:rd:{v}") for v in (1, 3, 5, 10)], back, BACK))
        if page == "a":
            return ("🤖 <b>الأتمتة</b>\n\n"
                    f"👋 رسالة من يغادر القناة: <b>{onoff(db.get_setting('leave_nudge', '1') == '1')}</b>\n"
                    f"💤 تنبيه الغائبين: <b>{onoff(db.get_setting('absent_on', '0') == '1')}</b> · بعد <b>{absence.days(db)}</b> يوم\n"
                    f"🔔 سؤال اليوم في المجموعات: <b>{onoff(db.get_setting('gdaily_all', '1') == '1')}</b>\n"
                    f"💾 النسخة اليومية: <b>{onoff(backup_enabled(ctx))}</b> (آخر نسخة: {last_backup_text(ctx)})",
                    kb([btn("👋 رسالة المغادرة: " + onoff(db.get_setting("leave_nudge", "1") == "1"), "ad:ln")],
                       [btn("💤 تنبيه الغائبين: " + onoff(db.get_setting("absent_on", "0") == "1"), "ad:ag")],
                       [btn(("✅ " if absence.days(db) == v else "") + f"💤 {v} يوم", f"ad:agd:{v}") for v in (7, 15, 30, 60)],
                       [btn("✏️ تعديل رسالة الغياب", "ad:agm")],
                       [btn("🔔 سؤال اليوم للمجموعات: " + onoff(db.get_setting("gdaily_all", "1") == "1"), "ad:gda2")],
                       [btn("💾 النسخ اليومي: " + onoff(backup_enabled(ctx)), "ad:ab:" + ("0" if backup_enabled(ctx) else "1"))], back, BACK))
        if page == "g":
            return ("👥 <b>إعدادات المجموعات</b>\n\n"
                    f"ألعاب المجموعات: <b>{onoff(db.get_setting('grp_enabled', '1') == '1')}</b>\n"
                    f"سؤال اليوم للجميع: <b>{onoff(db.get_setting('gdaily_all', '1') == '1')}</b>",
                    kb([btn("👥 ألعاب المجموعات: " + onoff(db.get_setting("grp_enabled", "1") == "1"), "ad:grp")],
                       [btn("🔔 سؤال اليوم للكل: " + onoff(db.get_setting("gdaily_all", "1") == "1"), "ad:gda2")],
                       [btn("👥 إدارة المجموعات", "ad:grs")], back, BACK))
        if page == "c":
            return ("📢 <b>القناة والنسخ</b>\n\n"
                    f"📢 قناة الاشتراك الإجباري: <b>{esc(ch)}</b>\n"
                    f"🔗 رابط دعوة القناة الخاص: {esc(gate_link.saved_url(db) or 'يُنشأ عند أول طلب اشتراك (أو من /diag)')}\n"
                    f"💾 النسخة اليومية: <b>{onoff(backup_enabled(ctx))}</b> (آخر نسخة: {last_backup_text(ctx)})\n{chat_status_text(ctx)}",
                    kb([btn("📢 تغيير/تعطيل القناة", "ad:ch")], [btn("🛟 أرسل نسخة لقناة النسخ الآن", "ad:cb")],
                       [btn("💾 نسخة احتياطية الآن", "ad:bak")], back, BACK))
        text = ("⚙️ <b>الإعدادات</b>\n━━━━━━━━━━━━━━━━\n"
                f"⏱ مؤقت السؤال: <b>{ctx.timer() or 'بدون'}</b>ث · ⏳ انتظار الاختبارات: <b>{ctx.cooldown()}</b>د\n"
                f"🚩 عتبة البلاغات: <b>{ctx.report_threshold()}</b> · يوميًا: <b>{ctx.reports_per_day()}</b>\n"
                f"👥 ألعاب المجموعات: {onoff(db.get_setting('grp_enabled', '1') == '1')} · 🔔 سؤال اليوم: {onoff(db.get_setting('gdaily_all', '1') == '1')}\n"
                f"👋 رسالة المغادرة: {onoff(db.get_setting('leave_nudge', '1') == '1')} · 💤 الغائبون: {onoff(db.get_setting('absent_on', '0') == '1')}\n"
                f"📢 القناة: <b>{esc(ch)}</b> · 💾 نسخة يومية: {onoff(backup_enabled(ctx))}\n\nاختر بابًا:")
        keys = list(SET_PAGES.items())
        return text, kb(*[[btn(label, f"ad:set:{k}") for k, label in keys[i:i + 2]] for i in range(0, len(keys), 2)], BACK)

    @r.callback_query(F.data == "ad:ag")
    async def cb_absent_toggle(c: CallbackQuery):
        on = db.get_setting("absent_on", "0") == "1"
        db.set_setting("absent_on", "0" if on else "1")
        await c.answer("💤 أُوقف تنبيه الغائبين" if on else f"💤 فُعّل: من يغيب {absence.days(db)} يومًا يصله تنبيه", show_alert=True)
        text, markup = settings_view("a")
        await nav(c, text, markup)

    @r.callback_query(F.data.regexp(r"^ad:agd:\d+$"))
    async def cb_absent_days(c: CallbackQuery):
        db.set_setting("absent_days", c.data.split(":")[2])
        await c.answer(f"💤 المدة {c.data.split(':')[2]} يوم")
        text, markup = settings_view("a")
        await nav(c, text, markup)

    @r.callback_query(F.data == "ad:agm")
    async def cb_absent_msg(c: CallbackQuery, state: FSMContext):
        await c.answer()
        cur = db.get_setting("absent_msg", "") or t("ar", "absent_nudge")
        await state.set_state(Flow.wait)
        await state.update_data(act="absent_msg")
        await c.message.answer("الرسالة الحالية:\n\n" + esc(cur) + "\n\nأرسل النص الجديد. استعمل {name} لاسم الشخص و{days} لعدد الأيام.\nأو أرسل «افتراضي» للعودة للرسالة الأصلية:")

    @r.callback_query(F.data == "ad:ln")
    async def cb_leave_nudge_toggle(c: CallbackQuery):
        on = db.get_setting("leave_nudge", "1") == "1"
        db.set_setting("leave_nudge", "0" if on else "1")
        await c.answer("👋 أُوقفت رسالة المغادرة" if on else "👋 عادت رسالة المغادرة", show_alert=True)
        text, markup = settings_view("a")
        await nav(c, text, markup)

    @r.callback_query(F.data == "ad:grp")
    async def cb_groups_toggle(c: CallbackQuery):
        on = db.get_setting("grp_enabled", "1") == "1"
        db.set_setting("grp_enabled", "0" if on else "1")
        await c.answer("👥 أُوقفت ألعاب المجموعات" if on else "👥 عادت ألعاب المجموعات", show_alert=True)
        text, markup = settings_view("g")
        await nav(c, text, markup)

    @r.callback_query(F.data.regexp(r"^ad:set(:[qragc])?$"))
    async def cb_settings(c: CallbackQuery):
        await c.answer()
        text, markup = settings_view(c.data.split(":")[2] if c.data.count(":") == 2 else "main")
        await nav(c, text, markup)

    @r.callback_query(F.data == "ad:gda2")
    async def cb_gdaily_all_settings(c: CallbackQuery):
        on = db.get_setting("gdaily_all", "1") == "1"
        db.set_setting("gdaily_all", "0" if on else "1")
        await c.answer("⛔ أُوقف سؤال اليوم في كل المجموعات" if on else "✅ عاد سؤال اليوم", show_alert=True)
        text, markup = settings_view("a")
        await nav(c, text, markup)

    @r.callback_query(F.data.regexp(r"^ad:(st|cd|rt|rd|ar):\d+$"))
    async def cb_set_value(c: CallbackQuery):
        _, kind, v = c.data.split(":")
        key = {"st": "timer_seconds", "cd": "cooldown_minutes", "rt": "report_threshold", "rd": "reports_per_day",
               "ar": "arcade_remind_secs"}[kind]
        db.set_setting(key, v)
        await c.answer("✅ تم الحفظ")
        text, markup = settings_view({"st": "q", "cd": "q", "ar": "q", "rt": "r", "rd": "r"}[kind])
        try:
            await c.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
        except TelegramAPIError:
            pass

    @r.callback_query(F.data.regexp(r"^ad:ab:[01]$"))
    async def cb_auto_backup(c: CallbackQuery):
        db.set_setting("auto_backup", c.data.split(":")[2])
        await c.answer("✅ تم الحفظ")
        text, markup = settings_view("a")
        await nav(c, text, markup)

    @r.callback_query(F.data == "ad:cb")
    async def cb_chat_backup(c: CallbackQuery):
        await c.answer("⏳ أرسل النسخة…")
        ok, msg = await send_chat_backup(c.bot, ctx)
        await c.message.answer(("✅ " if ok else "❌ ") + msg)

    @r.callback_query(F.data == "ad:ch")
    async def cb_channel(c: CallbackQuery, state: FSMContext):
        await c.answer()
        await state.set_state(Flow.wait)
        await state.update_data(act="channel")
        await c.message.answer("أرسل معرّف القناة مثل @Anime1Galaxy (والبوت لازم يكون أدمن فيها)، أو أرسل «تعطيل»:")

    # ── المشرفون (للمالك فقط) ───────────────────────────────
    @r.callback_query(F.data == "ad:adm")
    async def cb_admins(c: CallbackQuery):
        await c.answer()
        if not ctx.is_owner(c.from_user.id):
            await c.message.answer("هذا القسم للمالك فقط.")
            return
        ids = ctx.admin_ids()
        rows = [[btn(f"🗑 {i}", f"ad:rm:{i}")] for i in ids if i != c.from_user.id and not ctx.is_owner(i)]
        await nav(c, "👥 المشرفون الحاليون:\n" + "\n".join(
            f"• {i}{' 👑' if ctx.is_owner(i) else ''}" for i in ids),
            kb(*rows, [btn("➕ إضافة مشرف", "ad:addadm")], BACK), None)

    @r.callback_query(F.data == "ad:addadm")
    async def cb_add_admin(c: CallbackQuery, state: FSMContext):
        await c.answer()
        if not ctx.is_owner(c.from_user.id):
            return
        await state.set_state(Flow.wait)
        await state.update_data(act="addadmin")
        await c.message.answer("أرسل رقم تليجرام للمشرف الجديد (يعرفه بإرسال /myid للبوت):")

    @r.callback_query(F.data.startswith("ad:rm:"))
    async def cb_rm_admin(c: CallbackQuery):
        if not ctx.is_owner(c.from_user.id):
            await c.answer()
            return
        ok = db.remove_admin(int(c.data.split(":")[2]))
        await c.answer("✅ أُزيل" if ok else "لا يمكن إزالة هذا الحساب", show_alert=True)

    # ── جلب أسئلة الصور ─────────────────────────────────────
    @r.callback_query(F.data == "ad:img")
    async def cb_img(c: CallbackQuery):
        await c.answer()
        await nav(c,
            "🖼 <b>أسئلة «من هذه الشخصية؟»</b>\nأجلب حتى ~3000 شخصية من AniList (وJikan كبديل). الاسم والصورة يأتيان "
            "من سجل واحد في المصدر فلا يختلفان، والأشهر = الأسهل.\n\n"
            "💡 تقدر أيضًا إضافة صورك الخاصة من «➕ سؤال جديد».",
            kb([btn("▶️ ابدأ الجلب", "ad:img:go")], BACK))

    @r.callback_query(F.data == "ad:img:go")
    async def cb_img_go(c: CallbackQuery):
        await c.answer("بدأ الجلب… سأردّ عليك خلال 6 دقائق كحد أقصى")
        note = await c.message.answer("⏳ أتصل بـ AniList ثم Jikan (لن أنتظر أكثر من ~6 دقائق)…")
        try:
            qs, src = await anilist.fetch_image_questions(post=fetch_post, get=fetch_get)
        except Exception as e:  # noqa: BLE001
            await note.edit_text(f"❌ فشل الجلب: {e or 'انتهت المهلة'}\nغالبًا الاستضافة تحجب هذه المواقع. "
                                 "استخدم «➕ سؤال جديد» وأرسل صورك بنفسك.", reply_markup=kb(BACK))
            return
        n = db.upsert_questions(qs)
        await note.edit_text(f"✅ أضفت/حدّثت {n} سؤال صورة من {src}.\nراجع عيّنة من «🔎 بحث» وعطّل أي سؤال تراه غلطًا.",
                             reply_markup=kb(BACK))

    # ── الاقتراحات والملاحظات ───────────────────────────────
    FB_NAMES = {"feat": "🛠 تطوير البوت", "anime": "🎬 أنمي", "bug": "🐞 مشاكل", "note": "💭 ملاحظات"}

    @r.callback_query(F.data == "ad:tm")
    async def cb_teams_admin(c: CallbackQuery):
        await c.answer()
        board = db.team_board(None, 15)
        if not board:
            await nav(c, "لا توجد عشائر بعد.", kb(BACK), None)
            return
        btns = [[btn(f"🚫 {x['name'][:24]} · 👥{x['members']} · ⭐{x['pts']}", f"ad:tmh:{x['id']}")] for x in board]
        await nav(c, "🛡 العشائر (اضغط لإخفاء عشيرة غير مناسبة وفكّ أعضائها):", kb(*btns, BACK), None)

    @r.callback_query(F.data.regexp(r"^ad:tmh:\d+$"))
    async def cb_team_hide(c: CallbackQuery):
        db.hide_team(int(c.data.split(":")[2]))
        await c.answer("🚫 أُخفيت العشيرة وأُخرج أعضاؤها", show_alert=True)

    @r.callback_query(F.data == "ad:fb")
    async def cb_feedback_hub(c: CallbackQuery):
        await c.answer()
        cnt = db.feedback_counts()
        rows = [[btn(f"💡 أسئلة مقترحة ({db.pending_count()})", "ad:sg")]]
        rows += [[btn(f"{name} ({cnt.get(k, 0)})", f"ad:fk:{k}")] for k, name in FB_NAMES.items()]
        await nav(c, "💬 <b>الاقتراحات والملاحظات</b>\nاختر النوع:", kb(*rows, BACK))

    @r.callback_query(F.data.regexp(r"^ad:fk:(feat|anime|bug|note)$"))
    async def cb_feedback_list(c: CallbackQuery):
        await c.answer()
        kind = c.data.split(":")[2]
        rows = db.feedback_list(kind, 10)
        if not rows:
            await nav(c, f"{FB_NAMES[kind]}: لا شيء ينتظر المراجعة 🎉", kb([btn("◀️ الأنواع", "ad:fb")]), None)
            return
        btns = [[btn(f"#{x['id']} {x['text'][:40]}", f"ad:fv:{x['id']}")] for x in rows]
        await nav(c, f"{FB_NAMES[kind]} ({len(rows)}):", kb(*btns, [btn("◀️ الأنواع", "ad:fb")]), None)

    @r.callback_query(F.data.regexp(r"^ad:fv:\d+$"))
    async def cb_feedback_view(c: CallbackQuery):
        await c.answer()
        fb = db.get_feedback(int(c.data.split(":")[2]))
        if not fb or fb["status"] != "pending":
            await c.message.answer("تمت مراجعة هذه الرسالة.", reply_markup=kb([btn("◀️ الأنواع", "ad:fb")]))
            return
        await c.message.answer(
            f"{FB_NAMES.get(fb['kind'], fb['kind'])} · #{fb['id']} من <code>{fb['tg_id']}</code>\n\n{esc(fb['text'])}",
            parse_mode="HTML", reply_markup=kb(
                [btn("💬 رد", f"ad:fr:{fb['id']}"), btn("✅ تمت", f"ad:fd:{fb['id']}")],
                [btn("◀️ " + FB_NAMES.get(fb["kind"], ""), f"ad:fk:{fb['kind']}")]))

    @r.callback_query(F.data.regexp(r"^ad:fd:\d+$"))
    async def cb_feedback_done(c: CallbackQuery):
        fb = db.get_feedback(int(c.data.split(":")[2]))
        if fb:
            db.set_feedback_status(fb["id"], "done")
        await c.answer("✅ تم", show_alert=True)

    @r.callback_query(F.data.regexp(r"^ad:fr:\d+$"))
    async def cb_feedback_reply(c: CallbackQuery, state: FSMContext):
        await c.answer()
        await state.set_state(Flow.wait)
        await state.update_data(act="freply", fid=int(c.data.split(":")[2]))
        await c.message.answer("اكتب ردك (يصل للاعب باسم «الإدارة» دون اسمك):", reply_markup=kb([btn("إلغاء", "ad:fb")]))

    # ── اقتراحات اللاعبين (الأسئلة) ─────────────────────────
    @r.callback_query(F.data == "ad:sg")
    async def cb_suggestions(c: CallbackQuery):
        await c.answer()
        rows = db.pending_suggestions(10)
        if not rows:
            await nav(c, "لا توجد اقتراحات تنتظر المراجعة 🎉", kb(BACK), None)
            return
        btns = [[btn(f"#{x['id']} {x['q'][:40]}", f"ad:sv:{x['id']}")] for x in rows]
        await nav(c, f"💡 اقتراحات تنتظر المراجعة ({db.pending_count()}):", kb(*btns, BACK), None)

    def sg_card(sg: dict) -> str:
        opts = "\n".join(f"{'✅' if i == 0 else '▫️'} {esc(o)}" for i, o in enumerate(sg["options"]))
        return f"💡 <b>اقتراح #{sg['id']}</b> من {sg['tg_id']}\n\n<b>{esc(sg['q'])}</b>\n{opts}"

    @r.callback_query(F.data.regexp(r"^ad:sv:\d+$"))
    async def cb_sg_view(c: CallbackQuery):
        await c.answer()
        sg = db.get_suggestion(int(c.data.split(":")[2]))
        if not sg or sg["status"] != "pending":
            await c.message.answer("هذا الاقتراح تمّت مراجعته.", reply_markup=kb(BACK))
            return
        await c.message.answer(sg_card(sg), parse_mode="HTML", reply_markup=kb(
            [btn("✅ قبول", f"ad:sga:{sg['id']}"), btn("❌ رفض", f"ad:sgr:{sg['id']}")], [btn("◀️ الاقتراحات", "ad:sg")]))

    @r.callback_query(F.data.regexp(r"^ad:sga:\d+$"))
    async def cb_sg_accept(c: CallbackQuery):
        await c.answer()
        sid = int(c.data.split(":")[2])
        await c.message.answer("اختر التصنيف:", reply_markup=kb(
            *[[btn(lbl, f"ad:sgc:{sid}:{k}")] for k, lbl in CATEGORY_LABELS.items()]))

    @r.callback_query(F.data.regexp(r"^ad:sgc:\d+:\w+$"))
    async def cb_sg_cat(c: CallbackQuery):
        await c.answer()
        _, _, sid, cat = c.data.split(":")
        await c.message.answer("اختر الصعوبة (1 سهل … 10 صعب):", reply_markup=kb(
            [btn(str(i), f"ad:sgd:{sid}:{cat}:{i}") for i in range(1, 6)],
            [btn(str(i), f"ad:sgd:{sid}:{cat}:{i}") for i in range(6, 11)]))

    @r.callback_query(F.data.regexp(r"^ad:sgd:\d+:\w+:\d+$"))
    async def cb_sg_done(c: CallbackQuery):
        _, _, sid, cat, diff = c.data.split(":")
        sg = db.get_suggestion(int(sid))
        if not sg or sg["status"] != "pending" or cat not in CATEGORY_LABELS:
            await c.answer("تمّت مراجعته أو غير صالح", show_alert=True)
            return
        order = [0, 1, 2, 3]
        ctx.rng.shuffle(order)
        qid = db.add_question(sg["q"], [sg["options"][i] for i in order], order.index(0), cat, int(diff), source="user")
        db.set_suggestion_status(sg["id"], "approved", qid)
        await c.answer("✅ أُضيف للبنك")
        try:
            L = db.get_lang(sg["tg_id"])
            await c.bot.send_message(sg["tg_id"], t(L, "sg_accepted", q=esc(sg["q"])), parse_mode="HTML")
        except TelegramAPIError:
            pass
        await show_q(c.message, qid)

    @r.callback_query(F.data.regexp(r"^ad:sgr:\d+$"))
    async def cb_sg_reject(c: CallbackQuery):
        db.set_suggestion_status(int(c.data.split(":")[2]), "rejected")
        await c.answer("❌ رُفض", show_alert=True)

    # ── رسالة جماعية ────────────────────────────────────────
    def bc_entities(m: Message, raw: str, text: str) -> list[dict]:
        """تنسيق رسالة المالك (عريض، مائل، اقتباس، رابط مخفي، كود، إخفاء…) كما كتبه: نحفظه ليُرسل كما هو.
        النص يُقصّ من الأطراف، فنزيح مواضع التنسيق بمقدار ما قُصّ من البداية ونقصّ ما خرج عن النص."""
        ents = (m.entities if m.text else m.caption_entities) or []
        lead = len(raw) - len(raw.lstrip())
        size = len(text.encode("utf-16-le")) // 2
        out = []
        for e in ents:
            off = e.offset - lead
            ln = e.length + min(0, off)
            off = max(0, off)
            ln = min(ln, size - off)
            if ln > 0:
                d = e.model_dump(mode="json", exclude_none=True)
                d["offset"], d["length"] = off, ln
                out.append(d)
        return out

    async def send_one(bot: Bot, chat_id: int, text: str, photo: str | None, entities: list[dict] | None = None) -> None:
        ents = [MessageEntity(**d) for d in entities] if entities else None
        if photo:
            await bot.send_photo(chat_id, photo, caption=text or None, caption_entities=ents, parse_mode=None)
        else:
            await bot.send_message(chat_id, text, entities=ents, parse_mode=None)

    @r.callback_query(F.data == "ad:bc")
    async def cb_broadcast(c: CallbackQuery, state: FSMContext):
        await c.answer()
        await state.set_state(Flow.wait)
        await state.update_data(act="bcast")
        await c.message.answer("📣 <b>رسالة جماعية</b>\nأرسل الرسالة (نصًا، أو صورة ومعها النص كتعليق).\n"
                               "سأعرض لك معاينة، ثم تختار الجمهور وتؤكد قبل الإرسال.\nللإلغاء: /cancel", parse_mode="HTML")

    BC_KEYS = [
        ("users", "👤 مستخدمين الخاص"),
        ("channels", "📢 القنوات"),
        ("groups", "👥 المجموعات"),
    ]

    async def own_channel_id(bot: Bot) -> int | None:
        """معرّف قناتك الإلزامية، لاستبعادها من الرسالة الجماعية نهائيًا."""
        ch = ctx.channel()
        if not ch:
            return None
        try:
            return (await bot.get_chat(ch)).id
        except TelegramAPIError:
            return None

    IDLE_STEPS = [0, 7, 15, 30]

    def idle_label(d: int) -> str:
        return "الكل" if not d else f"من غاب {d} يومًا أو أكثر"

    async def bc_targets(sel: list[str], bot: Bot, idle: int = 0) -> list[tuple[Bot, int, str, object]]:
        """قائمة (البوت، المعرّف، النوع، قاعدة البيانات) لكل الوجهات المحددة، بلا قناتك."""
        out: list[tuple[Bot, int, str, object]] = []
        own = await own_channel_id(bot)
        for kind in sel:
            ids = db.broadcast_targets(None, idle) if kind == "users" else db.broadcast_chats(kind)
            if kind == "channels" and own is not None:
                ids = [i for i in ids if i != own]
            out += [(bot, i, kind, db) for i in ids]
        return out

    async def bc_counts(bot: Bot, idle: int = 0) -> dict[str, int]:
        own = await own_channel_id(bot)
        channels = [i for i in db.broadcast_chats("channels") if i != own]
        return {"users": len(db.broadcast_targets(None, idle)), "channels": len(channels),
                "groups": len(db.broadcast_chats("groups"))}

    async def bc_keyboard(sel: list[str], bot: Bot, idle: int = 0):
        counts = await bc_counts(bot, idle)
        rows = [[btn(("✅ " if k in sel else "⬜ ") + f"{label} ({counts[k]})", f"ad:bt:{k}")] for k, label in BC_KEYS]
        rows.append([btn(f"⏱ مستخدمو الخاص: {idle_label(idle)}", "ad:bi")])
        total = sum(counts[k] for k in sel)
        rows.append([btn(f"📤 أرسل إلى المحدد ({total})", "ad:bgo")])
        rows.append([btn("🧪 أرسلها لي فقط (تجربة)", "ad:bs:me")])
        rows.append([btn("❌ إلغاء", "ad:home")])
        return kb(*rows)

    @r.callback_query(F.data.regexp(r"^ad:bt:(users|channels|groups)$"))
    async def cb_bc_toggle(c: CallbackQuery, state: FSMContext):
        data = await state.get_data()
        if data.get("act") != "bcast_ready":
            await c.answer("انتهت الجلسة. ابدأ من «📣 رسالة جماعية».", show_alert=True)
            return
        key = c.data.split(":")[2]
        sel = list(data.get("bc_sel", []))
        sel = [x for x in sel if x != key] if key in sel else sel + [key]
        await state.update_data(bc_sel=sel)
        await c.answer()
        try:
            await c.message.edit_reply_markup(reply_markup=await bc_keyboard(sel, c.bot, int(data.get("bc_idle", 0))))
        except TelegramAPIError:
            pass

    @r.callback_query(F.data == "ad:bi")
    async def cb_bc_idle(c: CallbackQuery, state: FSMContext):
        data = await state.get_data()
        if data.get("act") != "bcast_ready":
            await c.answer("انتهت الجلسة. ابدأ من «📣 رسالة جماعية».", show_alert=True)
            return
        cur = int(data.get("bc_idle", 0))
        nxt = IDLE_STEPS[(IDLE_STEPS.index(cur) + 1) % len(IDLE_STEPS)] if cur in IDLE_STEPS else 0
        await state.update_data(bc_idle=nxt)
        await c.answer(idle_label(nxt))
        try:
            await c.message.edit_reply_markup(reply_markup=await bc_keyboard(list(data.get("bc_sel", [])), c.bot, nxt))
        except TelegramAPIError:
            pass

    @r.callback_query(F.data.regexp(r"^ad:bs:me$"))
    async def cb_bc_test(c: CallbackQuery, state: FSMContext):
        await c.answer()
        data = await state.get_data()
        if data.get("act") != "bcast_ready":
            await c.message.answer("انتهت الجلسة. ابدأ من «📣 رسالة جماعية».", reply_markup=kb(BACK))
            return
        await send_one(c.bot, c.message.chat.id, data["bc_text"], data["bc_photo"], data.get("bc_ents"))
        await c.message.answer("🧪 هذه تجربة وصلتك أنت فقط.")

    @r.callback_query(F.data == "ad:bgo")
    async def cb_bc_confirm(c: CallbackQuery, state: FSMContext):
        data = await state.get_data()
        if data.get("act") != "bcast_ready":
            await c.answer("انتهت الجلسة", show_alert=True)
            return
        sel = list(data.get("bc_sel", []))
        if not sel:
            await c.answer("اختر وجهة واحدة على الأقل", show_alert=True)
            return
        wait = float(db.get_setting("last_broadcast", "0") or 0) + BROADCAST_GAP - time.time()
        if wait > 0:
            await c.answer(f"انتظر {int(wait // 60) + 1} دقيقة قبل رسالة جماعية أخرى", show_alert=True)
            return
        await c.answer()
        n = len(await bc_targets(sel, c.bot, int(data.get("bc_idle", 0))))
        await c.message.answer(f"⚠️ سيُرسَل هذا إلى <b>{n}</b> وجهة. متأكد؟", parse_mode="HTML", reply_markup=kb(
            [btn("✅ نعم، أرسل", "ad:bg")], [btn("❌ إلغاء", "ad:home")]))

    async def run_broadcast(bot: Bot, admin_chat: int, targets: list, text: str, photo: str | None, ents: list[dict] | None = None) -> dict:
        totals: dict[str, dict[str, int]] = {}
        note = await bot.send_message(admin_chat, f"📣 بدأ الإرسال إلى {len(targets)} وجهة…")
        for i, (tbot, chat_id, kind, d) in enumerate(targets, 1):
            row = totals.setdefault(kind, {"sent": 0, "blocked": 0, "failed": 0})
            try:
                try:
                    await send_one(tbot, chat_id, text, photo, ents)
                except TelegramRetryAfter as e:           # تليجرام يطلب التمهّل
                    await asyncio.sleep(e.retry_after)
                    await send_one(tbot, chat_id, text, photo, ents)
                row["sent"] += 1
            except TelegramForbiddenError:                # حظر البوت أو خروجه: نتوقف عن مراسلته
                if kind == "users":
                    d.mark_blocked(chat_id)
                else:
                    db.forget_chat(chat_id)
                row["blocked"] += 1
            except TelegramAPIError:
                row["failed"] += 1
            await asyncio.sleep(0.04)                     # ~25 رسالة/ثانية (حد تليجرام 30)
            if i % 100 == 0:
                try:
                    await note.edit_text(f"📣 {i}/{len(targets)} …")
                except TelegramAPIError:
                    pass
        names = {"users": "مستخدمين الخاص", "channels": "القنوات", "groups": "المجموعات"}
        lines = [f"• {names[k]}: وصلت {v['sent']} · حظروا/خرجوا {v['blocked']} · فشلت {v['failed']}" for k, v in totals.items()]
        await bot.send_message(admin_chat, "✅ انتهى الإرسال\n" + ("\n".join(lines) or "لا وجهات"))
        return totals

    @r.callback_query(F.data == "ad:bg")
    async def cb_bc_go(c: CallbackQuery, state: FSMContext):
        data = await state.get_data()
        if data.get("act") != "bcast_ready" or not data.get("bc_sel"):
            await c.answer("انتهت الجلسة", show_alert=True)
            return
        wait = float(db.get_setting("last_broadcast", "0") or 0) + BROADCAST_GAP - time.time()
        if wait > 0:
            await c.answer("انتظر قليلًا قبل رسالة جماعية أخرى", show_alert=True)
            return
        targets = await bc_targets(list(data["bc_sel"]), c.bot, int(data.get("bc_idle", 0)))
        db.set_setting("last_broadcast", str(time.time()))
        await state.clear()
        await c.answer("بدأ الإرسال في الخلفية ✅")
        ctx.tasks.append(asyncio.create_task(
            run_broadcast(c.bot, c.message.chat.id, targets, data["bc_text"], data["bc_photo"], data.get("bc_ents"))))

    # ── النسخة الاحتياطية ───────────────────────────────────
    @r.callback_query(F.data == "ad:bak")
    async def cb_backup(c: CallbackQuery):
        await c.answer("⏳ أجهّز النسخة…")
        with tempfile.TemporaryDirectory() as d:
            path = make_zip(ctx, Path(d))                       # مضغوطة فتُرفع أسرع
            await c.message.answer_document(FSInputFile(path), caption="💾 نسخة كاملة من قاعدة البيانات (أسئلة، لاعبون، نتائج). "
                                            "للاستعادة: فك الضغط وضع otaku.db مكان القاعدة ثم أعد التشغيل.")
        await c.message.answer("تم ✅ احتفظ بها في مكان آمن.", reply_markup=kb(BACK))

    return r


# تُستبدل في الاختبارات
fetch_post = anilist.default_post
fetch_get = anilist.default_get
