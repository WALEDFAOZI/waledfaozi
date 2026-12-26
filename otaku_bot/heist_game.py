"""من سارق الجوهرة؟ لعبة جماعية قصيرة داخل المجموعات (5 إلى 10 لاعبين، جولة واحدة).

كل لاعب يستلم في الخاص رقم ترتيبه العشوائي ويختار «أسرق» أو «لا» خلال 30 ثانية.
السارق هو أول من اختار السرقة حسب الترتيب، ومن اختارها بعده يُقال له «سُرقت قبلك» (محاولة فاشلة).
من اختار «لا» لا يعرف شيئًا. وإن لم يسرق أحد، فالسارق هو البوت (وإعلان السرقة نفسه في الحالتين).
بعدها تحقيق حرّ في المجموعة 5 دقائق، ثم تصويت بالأزرار على الرسالة الحيّة (والبوت أحد الخيارات).
"""
from __future__ import annotations

import asyncio
import logging
import math
import random
import time
from dataclasses import dataclass, field
from urllib.parse import quote

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramNetworkError
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, Message, ReplyParameters

from . import live, progress
from .bot import btn, chan_row, kb
from .ctx import Ctx
from .errors import report
from .expiry import LOBBY_EXPIRE_SECS, schedule_delete
from .html_util import esc_name as esc            # أسماء اللاعبين معزولة الاتجاه داخل الجمل
from .links import back_rows, msg_url, open_private_rows, with_rows
from .mafia import name_taken
from .mafia_game import BOT_ANCHOR, POST_ROOT, comment_link, parse_post_link
from .texts import t
from .thread_anchor import anchor_id, reply_anchored

log = logging.getLogger(__name__)

MIN_PLAYERS, MAX_PLAYERS = 5, 15
LOBBY_SECS = 300
CHOOSE_SECS = 30
INVESTIGATE_SECS = 300
VOTE_SECS = 60
COOLDOWN_SECS = 60
REPEAT_GAP = 45           # بين نتيجة اللعبة وبدء اللعبة التالية في التكرار التلقائي
MAX_REPEAT = 15
# حدود مدد المضيف: (أدنى، أعلى، خطوة) بالثواني
TIMES = {"lobby": (60, 900, 60), "choose": (15, 90, 15), "discuss": (60, 900, 60), "vote": (30, 180, 15)}
EDIT_GAP = 3.0
PTS_THIEF = 300           # السارق نجا من التصويت
PTS_FIND = 100            # من صوّت على السارق الحقيقي
PTS_FIND_BOT = 200        # من صوّت «البوت» والسارق هو البوت فعلًا (أصعب)
BOT_ID = 0                # معرّف خيار «البوت» في التصويت


@dataclass
class Player:
    uid: int
    name: str
    order: int = 0
    steal: bool = False


@dataclass
class Game:
    gid: int
    chat_id: int
    host_id: int
    host_name: str
    lang: str
    reply_to: int | None
    thread: int | None = None
    scope: str = "group"                 # group | channel
    discuss_post: int | None = None      # رقم منشور القناة الذي يكون النقاش في تعليقاته
    discuss_group: int | None = None
    discuss_url: str = ""
    chat_username: str | None = None
    me: str = ""                                     # اسم مستخدم البوت (لروابط الانضمام والشرح)
    repeat: int = 0                                  # عدد مرات التكرار التلقائي المتبقية
    host_quiet: bool = False                         # المضيف أوقف إشعاراته الخاصة
    cfg_msg: int | None = None                       # رسالة إعدادات المضيف في الخاص
    lobby_secs: int = field(default_factory=lambda: LOBBY_SECS)
    choose_secs: int = field(default_factory=lambda: CHOOSE_SECS)
    discuss_secs: int = field(default_factory=lambda: INVESTIGATE_SECS)
    vote_secs: int = field(default_factory=lambda: VOTE_SECS)
    players: dict = field(default_factory=dict)
    state: str = "lobby"                 # lobby | choose | investigate | vote | done
    live: int | None = None
    choices: dict = field(default_factory=dict)      # uid -> هل اختار السرقة
    votes: dict = field(default_factory=dict)        # uid -> uid مُصوَّت عليه (BOT_ID = البوت)
    thief: int | None = None                         # uid السارق، أو BOT_ID إن لم يسرق أحد
    bot_num: int = 0                                 # رقم البوت بين أرقام الدخول
    thief_num: int = 0                               # الرقم المُعلَن في الخبر: رقم السارق، أو رقم عشوائي لو كان البوت
    dirty: bool = True
    start_now: bool = False
    user_stop: bool = False
    task: asyncio.Task | None = None


games: dict[int, Game] = {}
cooldown: dict[int, float] = {}
counter = [0]


def decide_thief(order_of: dict[int, int], stealers: set[int]) -> int:
    """السارق = صاحب أصغر رقم بين من اختار السرقة؛ وإن لم يسرق أحد فالبوت (BOT_ID)."""
    if not stealers:
        return BOT_ID
    return min(stealers, key=lambda u: order_of[u])


def winners_of_vote(votes: dict[int, int]) -> int | None:
    """المتهم بالأغلبية المطلقة النسبية: الأكثر أصواتًا بلا تعادل، وإلا None."""
    counts: dict[int, int] = {}
    for target in votes.values():
        counts[target] = counts.get(target, 0) + 1
    if not counts:
        return None
    top = max(counts.values())
    leaders = [u for u, c in counts.items() if c == top]
    return leaders[0] if len(leaders) == 1 else None


def build_heist_router(ctx: Ctx) -> Router:
    db, rng = ctx.db, ctx.rng
    root = Router(name="heist")
    msgs = Router(name="heist_msgs")
    msgs.message.filter(F.chat.type.in_({"group", "supergroup"}))
    cbs = Router(name="heist_cbs")
    cbs.callback_query.filter(F.message.chat.type.in_({"group", "supergroup", "channel"}))
    pm = Router(name="heist_pm")
    pm.callback_query.filter(F.message.chat.type == "private")

    async def stop_hook(bot, chat_id: int, uid: int):
        """/stop: إيقاف اللعبة الجارية في هذه المجموعة (المضيف أو أدمن البوت)."""
        g = games.get(chat_id)
        if not g or g.task is None or g.task.done():
            return None
        if uid != g.host_id and not ctx.is_admin(uid):
            return "forbidden"
        g.user_stop = True
        g.task.cancel()
        return "stopped"
    ctx.stop_hooks.append(stop_hook)

    # ── إرسال ───────────────────────────────────────────────
    async def send(bot: Bot, g: Game, text: str, markup=None) -> int | None:
        return await live.send(bot, g.chat_id, text, markup, lang=g.lang, reply_to=g.reply_to, thread=g.thread, kind="heist")

    def with_discuss(g: Game, markup):
        """في القناة: زر النقاش يظهر مع كل حالة للمنشور الحي (دون تكراره)."""
        if g.scope != "channel" or not g.discuss_url:
            return markup
        if markup is not None and any(b.url == g.discuss_url for row in markup.inline_keyboard for b in row):
            return markup
        row = [btn(t(g.lang, "hs_discuss_btn"), url=g.discuss_url)]
        return with_rows(markup, [row]) if markup is not None else kb(row)

    async def show(bot: Bot, g: Game, text: str, markup=None) -> None:
        markup = with_discuss(g, markup)
        if g.live is None:
            g.live = await send(bot, g, text, markup)
            return
        await live.edit(bot, g.chat_id, g.live, text, markup)

    async def post(bot: Bot, g: Game, text: str, markup=None) -> int | None:
        """مرحلة جديدة = رسالة جديدة (تصل كإشعار)، والسابقة تُزال أزرارها. في القناة: المنشور الحي نفسه يتعدل."""
        if g.scope == "channel":
            await show(bot, g, text, markup)
            return g.live
        if g.live is not None:
            try:
                await bot.edit_message_reply_markup(chat_id=g.chat_id, message_id=g.live, reply_markup=None)
            except TelegramAPIError:
                pass
        kw = {"reply_markup": markup}
        if g.reply_to:
            kw["reply_parameters"] = ReplyParameters(message_id=g.reply_to, allow_sending_without_reply=True)
        if g.thread:
            kw["message_thread_id"] = g.thread
        try:
            sent = await bot.send_message(g.chat_id, text, parse_mode="HTML", **kw)
            g.live = sent.message_id
            return sent.message_id
        except TelegramAPIError:
            return None

    async def dm(bot: Bot, uid: int, text: str, markup=None) -> bool:
        try:
            await bot.send_message(uid, text, parse_mode="HTML", protect_content=True, reply_markup=markup)
            return True
        except TelegramAPIError:
            return False

    async def back_safe(bot: Bot, g: Game, L: str) -> list:
        try:
            return await back_rows(bot, g.chat_id, g.live, L)
        except TelegramAPIError:                              # انقطاع شبكة عابر لا يوقف اللعبة: نكمل بلا زر «العودة»
            return []

    async def open_safe(bot: Bot, L: str) -> list:
        try:
            return await open_private_rows(bot, L)
        except TelegramAPIError:
            return []

    async def cmt(bot: Bot, g: Game, text: str, markup=None, photo: bool = False) -> None:
        """القناة: تحديث في تعليقات المنشور (رد على نسخته في مجموعة التعليقات)، وبصورة اللعبة إن طُلب. لا شيء إن لم تتوفر النسخة."""
        if g.scope != "channel" or not g.discuss_post:
            return
        key = (g.chat_id, g.discuss_post)
        root = POST_ROOT.get(key) or BOT_ANCHOR.get(key)
        chat = root[0] if root else g.discuss_group
        if not chat:
            return
        kw = {"reply_markup": markup}
        if root:
            kw["reply_parameters"] = ReplyParameters(message_id=root[1], allow_sending_without_reply=False)
        sent = None
        try:
            if photo:
                try:
                    pic = live._BANNER_ID.get((g.lang, "heist")) or BufferedInputFile(await live.banner(g.lang, "heist"), "banner.jpg")
                    sent = await bot.send_photo(chat, pic, caption=live.fit(text), parse_mode="HTML", **kw)
                except TelegramAPIError:
                    sent = None
            if sent is None:
                sent = await bot.send_message(chat, text, parse_mode="HTML", **kw)
            if not root:
                BOT_ANCHOR[key] = (chat, sent.message_id)
        except TelegramAPIError:
            pass

    async def announce_start(bot: Bot, g: Game) -> None:
        """إشعار بدء اللعبة في التعليقات: صورة وزر «اللعبة» (يفتح الخاص للانضمام) بدل الروابط."""
        L = g.lang
        await cmt(bot, g, t(L, "hs_started_post"), kb([btn(t(L, "hs_join_btn"), url=f"https://t.me/{g.me}?start=hs_{g.gid}")]), photo=True)

    async def can_dm(bot: Bot, uid: int) -> bool:
        try:
            await bot.send_chat_action(uid, "typing")
            return True
        except TelegramAPIError:
            return False

    async def is_admin(bot: Bot, g: Game, uid: int) -> bool:
        if uid == g.host_id or ctx.is_admin(uid):
            return True
        try:
            m = await bot.get_chat_member(g.chat_id, uid)
            return m.status in ("creator", "administrator")
        except TelegramAPIError:
            return False

    def find_game(gid: int) -> Game | None:
        return next((x for x in games.values() if x.gid == gid), None)

    # ── اللوبي ──────────────────────────────────────────────
    def names(g: Game) -> str:
        rows = [f"• {esc(p.name)}" for p in g.players.values()]
        return "\n" + "\n".join(rows) if rows else "—"

    def lobby_text(g: Game, left: int) -> str:
        L = g.lang
        return "\n".join([t(L, "hs_title"), "", t(L, "hs_players", n=len(g.players), names=names(g)),
                          t(L, "hs_countdown", s=max(0, left), min=MIN_PLAYERS, max=MAX_PLAYERS), "", t(L, "hs_lobby_hint")])

    def lobby_markup(g: Game):
        L = g.lang
        join_url = f"https://t.me/{g.me}?start=hs_{g.gid}"          # الانضمام من الخاص: يثبت أن اللاعب فتح البوت
        help_url = f"https://t.me/{g.me}?start=hsh"
        share_url = f"https://t.me/share/url?url={quote(join_url, safe='')}&text={quote(t(L, 'hs_invite_text'), safe='')}"
        invite = btn(t(L, "hs_invite_btn"), url=share_url)
        last = [invite, btn(t(L, "hs_discuss_btn"), url=g.discuss_url)] if g.discuss_url else [invite]   # القناة: «ادعُ صديقًا» جنب زر النقاش
        return kb([btn(t(L, "hs_join"), url=join_url, style="success")],
                  [btn(t(L, "hs_leave"), f"hs:l:{g.gid}", style="danger"), btn(t(L, "hs_help_btn"), url=help_url)], last)

    async def lobby_phase(bot: Bot, g: Game) -> None:
        end = time.monotonic() + g.lobby_secs
        last = 0.0
        while not g.start_now and g.state == "lobby":
            left = end - time.monotonic()
            if left <= 0:
                return
            now = time.monotonic()
            if (g.dirty and now - last >= EDIT_GAP) or now - last >= 10:
                g.dirty, last = False, now
                await show(bot, g, lobby_text(g, math.ceil(left)), lobby_markup(g))
            await asyncio.sleep(0.5)

    # ── الجلسة ──────────────────────────────────────────────
    async def repeat_game(bot: Bot, g: Game) -> None:
        g2 = new_game(g.chat_id, g.host_id, g.host_name, g.reply_to, g.thread, g.lang)
        for k in ("scope", "discuss_post", "discuss_group", "discuss_url", "chat_username", "me", "cfg_msg",
                  "lobby_secs", "choose_secs", "discuss_secs", "vote_secs", "host_quiet"):
            setattr(g2, k, getattr(g, k))
        g2.repeat = g.repeat - 1
        if g.scope == "channel":                               # القناة: المنشور الحي نفسه يتحول إلى لوبي جديد
            g2.live = g.live
        await open_lobby(bot, g2)

    async def run(bot: Bot, g: Game) -> None:
        L = g.lang
        try:
            await lobby_phase(bot, g)
            if g.state != "lobby":
                return
            if len(g.players) < MIN_PLAYERS:
                await show(bot, g, t(L, "hs_too_few", min=MIN_PLAYERS), None)
                schedule_delete(bot, g.chat_id, [g.live], LOBBY_EXPIRE_SECS)
                return
            for phase in (choose_phase, investigate_phase, vote_phase, finish):   # اللعبة لا تتوقف: خطأ في مرحلة يُبلَّغ عنه وتكمل التي بعدها
                try:
                    await phase(bot, g)
                except asyncio.CancelledError:
                    raise
                except TelegramNetworkError:                  # مهلة شبكة عابرة: تُسجَّل فقط ولا تُزعج المالك
                    log.warning("heist phase %s: telegram network error in %s", phase.__name__, g.chat_id)
                except Exception as e:  # noqa: BLE001
                    log.exception("heist phase %s failed in %s", phase.__name__, g.chat_id)
                    await report(bot, ctx, "سارق الجوهرة", e, f"المحادثة {g.chat_id} · {phase.__name__}")
            if g.repeat > 0:                                   # التكرار التلقائي: لعبة جديدة بنفس الإعدادات بعد مهلة قصيرة
                await asyncio.sleep(REPEAT_GAP)
                await repeat_game(bot, g)
        except asyncio.CancelledError:
            if g.state != "done":                              # الإلغاء بعد النتيجة لا يمحو رسالة النتيجة
                await show(bot, g, t(L, "hs_stopped"), None)
            raise
        except Exception as e:  # noqa: BLE001
            log.exception("heist crashed in %s", g.chat_id)
            await report(bot, ctx, "سارق الجوهرة", e, f"المحادثة {g.chat_id}")
            try:
                await show(bot, g, t(L, "hs_crashed"), None)
            except Exception:  # noqa: BLE001
                pass
        finally:
            g.state = "done"
            if games.get(g.chat_id) is g:
                games.pop(g.chat_id, None)
            cooldown[g.chat_id] = time.monotonic()

    async def choose_phase(bot: Bot, g: Game) -> None:
        """رقم عشوائي لكل لاعب في الخاص، واختيار «أسرق/لا» خلال 30 ثانية (من لم يختر = لا)."""
        L = g.lang
        g.state = "choose"
        slots = list(range(1, len(g.players) + 2))             # أرقام 1..n+1: للبوت رقم واحد منها أيضًا
        rng.shuffle(slots)
        g.bot_num = slots.pop()
        for uid, num in zip(g.players, slots):
            g.players[uid].order = num
        back = await back_safe(bot, g, L)
        n = len(g.players) + 1
        for p in g.players.values():
            Lp = db.get_lang(p.uid)
            markup = kb([btn(t(Lp, "hs_btn_steal"), f"hs:c:{g.gid}:1", style="danger"),
                         btn(t(Lp, "hs_btn_pass"), f"hs:c:{g.gid}:0")], *back)
            await dm(bot, p.uid, t(Lp, "hs_choose_dm", order=p.order, n=n, s=g.choose_secs), markup)   # من لم يصله الخاص يُحسب «لا» ولا يُذكر اسمه
        await post(bot, g, t(L, "hs_choose_live", s=g.choose_secs), kb(*await open_safe(bot, L)))
        end = time.monotonic() + g.choose_secs
        while time.monotonic() < end and len(g.choices) < len(g.players):
            await asyncio.sleep(0.3)
        for p in g.players.values():
            p.steal = bool(g.choices.get(p.uid, False))
        order_of = {p.uid: p.order for p in g.players.values()}
        g.thief = decide_thief(order_of, {p.uid for p in g.players.values() if p.steal})
        # الخبر العلني يذكر رقم السارق؛ والبوت يأخذ رقمًا عشوائيًا من أرقام اللاعبين فيبدو كأن لاعبًا سرق
        g.thief_num = g.bot_num if g.thief == BOT_ID else g.players[g.thief].order
        for p in g.players.values():                           # كل لاعب (حتى من لم يختر) يصله رقم السارق في الخاص
            await dm(bot, p.uid, t(db.get_lang(p.uid), "hs_news_dm", num=g.thief_num))
        for p in g.players.values():                           # معلومات خاصة: السارق نفسه، والمحاولون بعده
            Lp = db.get_lang(p.uid)
            if g.thief == p.uid:
                await dm(bot, p.uid, t(Lp, "hs_you_thief"))
            elif p.steal and g.thief not in (BOT_ID, None) and p.order > g.players[g.thief].order:
                await dm(bot, p.uid, t(Lp, "hs_stolen_before"))

    async def investigate_phase(bot: Bot, g: Game) -> None:
        L = g.lang
        g.state = "investigate"
        text = t(L, "hs_stolen", s=max(1, round(g.discuss_secs / 60)), num=g.thief_num or "?")
        await post(bot, g, text)
        await cmt(bot, g, text)
        await asyncio.sleep(g.discuss_secs)

    def vote_markup(g: Game):
        L = g.lang
        btns = [btn(f"🗳 {p.name[:20]}", f"hs:v:{g.gid}:{p.uid}") for p in g.players.values()]
        btns.append(btn(t(L, "hs_vote_bot"), f"hs:v:{g.gid}:{BOT_ID}"))
        return kb(*[btns[i:i + 2] for i in range(0, len(btns), 2)])

    def vote_text(g: Game, left: int) -> str:
        L = g.lang
        rows = [f"{'✅' if p.uid in g.votes else '⏳'} {esc(p.name)}" for p in g.players.values()]
        return "\n".join([t(L, "hs_vote_live", s=max(0, left)), "", *rows, "", t(L, "hs_vote_note")])

    async def vote_phase(bot: Bot, g: Game) -> None:
        """التصويت بأزرار على الرسالة الحيّة نفسها (في القناة يتعدل المنشور): يظهر من صوّت فقط لا لمن."""
        L = g.lang
        g.state = "vote"
        g.votes = {}
        end = time.monotonic() + g.vote_secs
        await post(bot, g, vote_text(g, g.vote_secs), vote_markup(g))
        if g.live:
            await cmt(bot, g, t(L, "hs_vote_cmt"), kb([btn(t(L, "hs_vote_btn"), url=msg_url(g.chat_id, g.chat_username, g.live))]), photo=True)   # صورة + زر، بلا رابط في النص
        if g.live:                                             # رسالة خاصة لكل لاعب فيها زر يودي لرسالة التصويت
            link = msg_url(g.chat_id, g.chat_username, g.live)
            for p in g.players.values():
                Lp = db.get_lang(p.uid)
                await dm(bot, p.uid, t(Lp, "hs_vote_dm", s=g.vote_secs), kb([btn(t(Lp, "hs_vote_btn"), url=link)]))
        g.dirty, last = False, time.monotonic()
        while time.monotonic() < end and len(g.votes) < len(g.players):
            now = time.monotonic()
            if g.dirty and now - last >= EDIT_GAP:
                g.dirty, last = False, now
                await show(bot, g, vote_text(g, math.ceil(end - now)), vote_markup(g))
            await asyncio.sleep(0.3)
        for p in g.players.values():                           # من لم يصوّت كأنه صوّت على نفسه (مثل المافيا)
            g.votes.setdefault(p.uid, p.uid)

    def counts_line(g: Game) -> str:
        counts: dict[int, int] = {}
        for target in g.votes.values():
            counts[target] = counts.get(target, 0) + 1
        L = g.lang
        parts = []
        for target, c in sorted(counts.items(), key=lambda kv: -kv[1]):
            who = t(L, "hs_bot_name") if target == BOT_ID else esc(g.players[target].name)
            parts.append(f"{who} ({c})")
        return "، ".join(parts) or t(L, "hs_no_votes")

    async def finish(bot: Bot, g: Game) -> None:
        L = g.lang
        g.state = "done"
        if g.thief is None:                                    # مرحلة الاختيار تعطّلت: البوت هو السارق
            g.thief = BOT_ID
        accused = winners_of_vote(g.votes)
        caught = accused is not None and accused == g.thief
        pts: dict[int, int] = {}
        won: dict[int, bool] = {}
        for p in g.players.values():
            if p.uid == g.thief:
                won[p.uid] = not caught
                pts[p.uid] = 0 if caught else PTS_THIEF
            else:
                right = g.votes.get(p.uid) == g.thief
                won[p.uid] = right
                pts[p.uid] = (PTS_FIND_BOT if g.thief == BOT_ID else PTS_FIND) if right else 0
        rows = []
        table = [(p.order, f"{esc(p.name)} " + ("🦹" if p.uid == g.thief else "🏃" if p.steal else "🙅")
                  + (f" +{pts[p.uid]}" if pts[p.uid] else "")) for p in g.players.values()]
        table.append((g.bot_num, f"🤖 {t(L, 'hs_bot_name')}" + (" 🦹" if g.thief == BOT_ID else "")))   # للبوت رقم في الجدول أيضًا
        rows = [f"{num}) {label}" for num, label in sorted(table)]
        thief_line = t(L, "hs_thief_bot") if g.thief == BOT_ID else t(L, "hs_thief_is", name=esc(g.players[g.thief].name))
        verdict = t(L, "hs_caught" if caught else "hs_escaped")
        text = "\n".join([t(L, "hs_end_title"), thief_line, verdict, "", t(L, "hs_votes_line", v=counts_line(g)), "",
                          t(L, "hs_table_head"), *rows])
        if g.scope == "channel":                      # المنشور الحي يتعدل ليعرض النتيجة، وتُنشر أيضًا في التعليقات
            await show(bot, g, text, kb(*chan_row(L, bot_link=True)))
            await cmt(bot, g, text)
        else:
            kb_end = kb([btn(t(L, "hs_again_btn"), "hs:new")], *chan_row(L, bot_link=True))
            mid = await post(bot, g, text, kb_end)
            if mid:
                schedule_delete(bot, g.chat_id, [m for m in (g.live,) if m and m != mid], 3600)
        for p in g.players.values():
            if db.is_admin(p.uid):
                continue
            try:
                db.record_outcome(p.uid, "heist", "win" if won[p.uid] else "lose")
                db.add_group_result(g.chat_id, p.uid, pts[p.uid], "heist", won[p.uid])
                progress.record(db, p.uid, "group", correct=1 if won[p.uid] else 0, won=won[p.uid])
            except Exception:  # noqa: BLE001  (خطأ إحصائيات لا يمنع إعلان النتيجة)
                log.exception("heist result not recorded")

    # ── البدء ───────────────────────────────────────────────
    def new_game(chat_id: int, host_id: int, host_name: str, reply_to, thread, lang: str) -> Game:
        counter[0] += 1
        return Game(gid=counter[0], chat_id=chat_id, host_id=host_id, host_name=host_name, lang=lang,
                    reply_to=reply_to, thread=thread)

    def busy_or_cool(chat_id: int) -> str | None:
        cur = games.get(chat_id)
        if cur and (cur.state != "done" or cur.repeat > 0):
            return "busy"
        if time.monotonic() - cooldown.get(chat_id, -1e9) < COOLDOWN_SECS:
            return "cool"
        return None

    def get_game(c: CallbackQuery, gid: int) -> Game | None:
        g = games.get(c.message.chat.id)
        return g if g and g.gid == gid and g.state != "done" else None

    # ── إعدادات المضيف (في الخاص): التكرار والمدد ─────────────
    def config_text(g: Game) -> str:
        L = g.lang
        head = [t(L, "hs_cfg_title"), ""]
        rep = t(L, "hs_repeat_off") if not g.repeat else f"×{g.repeat}"
        return "\n".join(head + [
            t(L, "hs_cfg_line", rep=rep, lobby=g.lobby_secs // 60, choose=g.choose_secs, discuss=g.discuss_secs // 60, vote=g.vote_secs),
            "", t(L, "hs_cfg_hint")])

    def fmt_time(kind: str, secs: int, L: str) -> str:
        return f"{secs // 60} {t(L, 'hs_min')}" if kind in ("lobby", "discuss") else f"{secs} {t(L, 'hs_sec')}"

    def config_markup(g: Game):
        L = g.lang
        val = {"lobby": g.lobby_secs, "choose": g.choose_secs, "discuss": g.discuss_secs, "vote": g.vote_secs}
        rep = t(L, "hs_repeat_btn", n=t(L, "hs_repeat_off") if not g.repeat else f"×{g.repeat}")
        rows = [[btn("➖", f"hs:rp:{g.gid}:-"), btn(rep, f"hs:rp:{g.gid}:0"), btn("➕", f"hs:rp:{g.gid}:+")]]
        for kind in ("lobby", "choose", "discuss", "vote"):
            rows.append([btn("➖", f"hs:tm:{g.gid}:{kind}:-"), btn(f"{t(L, 'hs_t_' + kind)}: {fmt_time(kind, val[kind], L)}", f"hs:tm:{g.gid}:{kind}:0"),
                         btn("➕", f"hs:tm:{g.gid}:{kind}:+")])
        rows.append([btn(t("ar" if L == "ar" else "en", "mf_hostquiet_btn_off" if g.host_quiet else "mf_hostquiet_btn_on"), f"hs:hq:{g.gid}")])
        if g.state != "lobby":
            return kb([btn(t(L, "hs_cancel"), f"hs:x:{g.gid}", style="danger")])
        rows.append([btn(t(L, "hs_start"), f"hs:s:{g.gid}"), btn(t(L, "hs_cancel"), f"hs:x:{g.gid}", style="danger")])
        return kb(*rows)

    async def push_config(bot: Bot, g: Game) -> None:
        """رسالة الإعدادات للمضيف في الخاص فقط (تُعدَّل ولا تتراكم)."""
        back = await back_safe(bot, g, g.lang)
        markup = with_rows(config_markup(g), back) if back else config_markup(g)
        if g.cfg_msg:
            try:
                await bot.edit_message_text(config_text(g), chat_id=g.host_id, message_id=g.cfg_msg, parse_mode="HTML", reply_markup=markup)
                return
            except TelegramAPIError:
                pass
        try:
            m = await bot.send_message(g.host_id, config_text(g), parse_mode="HTML", reply_markup=markup)
            g.cfg_msg = m.message_id
        except TelegramAPIError:
            pass                                               # المضيف لم يفتح البوت: تبقى الإعدادات الافتراضية

    async def open_lobby(bot: Bot, g: Game, announce: bool = True) -> bool:
        """يفتح اللوبي: رسالة حيّة جديدة، أو يحوّل الرسالة الحيّة الحالية (التكرار في القناة)."""
        if g.scope == "group" and g.host_id not in g.players:
            g.players[g.host_id] = Player(g.host_id, g.host_name)
        if not g.me:
            g.me = (await bot.get_me()).username or ""
        games[g.chat_id] = g
        if g.live is not None:
            await show(bot, g, lobby_text(g, g.lobby_secs), lobby_markup(g))
        else:
            g.live = await send(bot, g, lobby_text(g, g.lobby_secs), lobby_markup(g))
        if g.live is None:
            games.pop(g.chat_id, None)
            return False
        if announce:
            await announce_start(bot, g)
            if g.scope == "channel":
                from . import online_notify
                from .bg import spawn
                spawn(online_notify.announce_channel(bot, db, ctx.channel(), g.chat_id, "gpk_heist", g.live, g.host_id))
        await push_config(bot, g)
        g.task = asyncio.create_task(run(bot, g))
        return True

    async def start_in_group(bot: Bot, chat_id: int, user, reply_to, thread, L: str) -> bool:
        db.upsert_user(user.id, user.full_name)
        g = new_game(chat_id, user.id, user.full_name, reply_to, thread, L)
        return await open_lobby(bot, g)

    @cbs.callback_query(F.data == "hs:new")
    async def cb_new(c: CallbackQuery):
        L = db.group_lang(c.message.chat.id)
        why = busy_or_cool(c.message.chat.id)
        if why:
            await c.answer(t(L, "hs_busy" if why == "busy" else "hs_cool"), show_alert=True)
            return
        await c.answer()
        await start_in_group(c.bot, c.message.chat.id, c.from_user, anchor_id(c.message),
                             c.message.message_thread_id if getattr(c.message, "is_topic_message", False) else None, L)

    @msgs.message(Command("thief"))
    async def cmd_thief(m: Message):
        L = db.group_lang(m.chat.id)
        if not m.from_user or m.sender_chat is not None:
            return
        db.touch_group(m.chat.id, m.chat.title)
        why = busy_or_cool(m.chat.id)
        if why:
            await reply_anchored(m, t(L, "hs_busy" if why == "busy" else "hs_cool"))
            return
        await start_in_group(m.bot, m.chat.id, m.from_user, anchor_id(m),
                             m.message_thread_id if getattr(m, "is_topic_message", False) else None, L)

    @cbs.callback_query(F.data.regexp(r"^hs:l:\d+$"))
    async def cb_leave(c: CallbackQuery):
        L = db.group_lang(c.message.chat.id)
        g = get_game(c, int(c.data.split(":")[2]))
        if not g or g.state != "lobby" or c.from_user.id not in g.players:
            await c.answer(t(L, "hs_gone"), show_alert=True)
            return
        g.players.pop(c.from_user.id)
        g.dirty = True
        await c.answer(t(L, "hs_left"))

    # ── الخاص: شرح اللعبة والانضمام (رابط يفتح البوت) ────────
    @root.message(CommandStart(deep_link=True, magic=F.args == "hsh"), F.chat.type == "private")
    async def on_help_start(m: Message):
        L = db.get_lang(m.from_user.id)
        db.upsert_user(m.from_user.id, m.from_user.full_name)
        await m.answer(t(L, "hs_help_long"), parse_mode="HTML")

    @root.message(CommandStart(deep_link=True, magic=F.args.startswith("hs_")), F.chat.type == "private")
    async def on_join_start(m: Message):
        L = db.get_lang(m.from_user.id)
        db.upsert_user(m.from_user.id, m.from_user.full_name)
        try:
            gid = int((m.text or "").split("hs_", 1)[1].split()[0])
        except (IndexError, ValueError):
            await m.answer(t(L, "hs_gone"))
            return
        g = find_game(gid)
        if not g or g.state != "lobby":
            await m.answer(t(L, "hs_gone"))
            return
        uid = m.from_user.id
        if uid in g.players:
            await m.answer(t(L, "hs_already"))
            return
        if len(g.players) >= MAX_PLAYERS:
            await m.answer(t(L, "hs_full"))
            return
        if name_taken([p.name for p in g.players.values()], m.from_user.full_name):
            await m.answer(t(L, "name_taken", name=esc(m.from_user.full_name)), parse_mode="HTML")
            return
        g.players[uid] = Player(uid, m.from_user.full_name)
        g.dirty = True
        await m.answer(t(L, "hs_joined_dm"), parse_mode="HTML")
        if len(g.players) >= MAX_PLAYERS:                      # اكتمل العدد: تبدأ اللعبة مباشرة
            g.start_now = True
        elif len(g.players) == MIN_PLAYERS:                    # اكتمل الحد الأدنى: المضيف يُبلَّغ ويقدر يبدأ
            Lh = db.get_lang(g.host_id)
            try:
                if not g.host_quiet:
                    await m.bot.send_message(g.host_id, t(Lh, "hs_ready_host", n=len(g.players)), parse_mode="HTML",
                                             reply_markup=kb([btn(t(Lh, "hs_start"), f"hs:s:{g.gid}")]))
            except TelegramAPIError:
                pass

    # ── الخاص: تحكم المضيف ──────────────────────────────────
    def host_game(c: CallbackQuery, gid: int, lobby_only: bool = True) -> Game | None:
        g = find_game(gid)
        if not g or c.from_user.id != g.host_id or (lobby_only and g.state != "lobby"):
            return None
        return g

    @pm.callback_query(F.data.regexp(r"^hs:hq:\d+$"))
    async def cb_hostquiet(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]), lobby_only=False)
        if not g:
            await c.answer(t(L, "hs_gone"), show_alert=True)
            return
        g.host_quiet = not g.host_quiet
        await c.answer(t(L, "mf_hostquiet_on" if g.host_quiet else "mf_hostquiet_off"), show_alert=True)
        await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^hs:rp:\d+:[-+0]$"))
    async def cb_repeat(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, op = c.data.split(":")
        g = host_game(c, int(gid), lobby_only=False)
        if not g:
            await c.answer(t(L, "hs_gone"), show_alert=True)
            return
        if op == "+":
            g.repeat = min(MAX_REPEAT, g.repeat + 1)
        elif op == "-":
            g.repeat = max(0, g.repeat - 1)
        await c.answer()
        await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^hs:tm:\d+:(lobby|choose|discuss|vote):[-+0]$"))
    async def cb_time(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, kind, op = c.data.split(":")
        g = host_game(c, int(gid))
        if not g:
            await c.answer(t(L, "hs_gone"), show_alert=True)
            return
        lo, hi, step = TIMES[kind]
        attr = {"lobby": "lobby_secs", "choose": "choose_secs", "discuss": "discuss_secs", "vote": "vote_secs"}[kind]
        cur = getattr(g, attr)
        if op == "+":
            setattr(g, attr, min(hi, cur + step))
        elif op == "-":
            setattr(g, attr, max(lo, cur - step))
        await c.answer()
        await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^hs:s:\d+$"))
    async def cb_start(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "hs_gone"), show_alert=True)
            return
        if len(g.players) < MIN_PLAYERS:
            await c.answer(t(L, "hs_too_few", min=MIN_PLAYERS), show_alert=True)
            return
        g.start_now = True
        await c.answer()

    @pm.callback_query(F.data.regexp(r"^hs:x:\d+$"))
    async def cb_cancel(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]), lobby_only=False)
        if not g:
            await c.answer(t(L, "hs_gone"), show_alert=True)
            return
        await c.answer()
        g.repeat = 0
        if g.task:
            g.user_stop = True
            g.task.cancel()

    # ── الخاص: الاختيار والتصويت ────────────────────────────
    @pm.callback_query(F.data.regexp(r"^hs:c:\d+:[01]$"))
    async def cb_choice(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, val = c.data.split(":")
        g = find_game(int(gid))
        if not g or g.state != "choose" or c.from_user.id not in g.players:
            await c.answer(t(L, "hs_gone"), show_alert=True)
            return
        if c.from_user.id in g.choices:
            await c.answer(t(L, "hs_choice_locked"), show_alert=True)
            return
        g.choices[c.from_user.id] = val == "1"
        await c.answer(t(L, "hs_chose_steal" if val == "1" else "hs_chose_pass"), show_alert=True)
        try:
            await c.message.edit_reply_markup(reply_markup=None)
        except TelegramAPIError:
            pass

    @cbs.callback_query(F.data.regexp(r"^hs:v:\d+:\d+$"))
    async def cb_vote(c: CallbackQuery):
        L = db.group_lang(c.message.chat.id)
        _, _, gid, tgt = c.data.split(":")
        g = get_game(c, int(gid))
        if not g or g.state != "vote":
            await c.answer(t(L, "hs_gone"), show_alert=True)
            return
        if c.from_user.id not in g.players:
            await c.answer(t(L, "hs_not_player"), show_alert=True)
            return
        target = int(tgt)
        if target == c.from_user.id or (target != BOT_ID and target not in g.players):
            await c.answer(t(L, "hs_bad_vote"), show_alert=True)
            return
        g.votes[c.from_user.id] = target                    # يسمح بتغيير الصوت قبل انتهاء الوقت
        g.dirty = True
        who = t(L, "hs_bot_name") if target == BOT_ID else esc(g.players[target].name)[:20]
        await c.answer(t(L, "hs_voted", name=who))

    # ── البدء في قناة يملكها المستخدم (من الخاص) ─────────────
    class HeistPick(StatesGroup):
        link = State()

    @pm.callback_query(F.data.regexp(r"^hs:cs:-?\d+$"))
    async def cb_channel_pick(c: CallbackQuery, state: FSMContext):
        L = db.get_lang(c.from_user.id)
        chat_id = int(c.data.split(":")[2])
        if db.channel_owner(chat_id) != c.from_user.id:
            await c.answer(t(L, "hs_host_only"), show_alert=True)
            return
        await c.answer()
        await state.set_state(HeistPick.link)
        await state.update_data(channel=chat_id)
        await c.message.answer(t(L, "mf_post_ask"), parse_mode="HTML")

    @root.message(HeistPick.link, F.text, F.chat.type == "private")
    async def on_post_link(m: Message, state: FSMContext):
        L = db.get_lang(m.from_user.id)
        chat_id = (await state.get_data()).get("channel")
        if not chat_id or db.channel_owner(chat_id) != m.from_user.id:
            await state.clear()
            await m.answer(t(L, "hs_host_only"))
            return
        found = parse_post_link(m.text or "")
        if not found:
            await m.answer(t(L, "mf_post_bad"), parse_mode="HTML")
            return
        username, internal, post_id, comment_id = found
        try:
            ch = await m.bot.get_chat(chat_id)
        except TelegramAPIError:
            await m.answer(t(L, "mf_post_bad"), parse_mode="HTML")
            return
        if (username and (ch.username or "").lower() != username.lower()) \
                or (internal is not None and str(chat_id) != f"-100{internal}"):
            await m.answer(t(L, "mf_post_bad"), parse_mode="HTML")
            return
        why = busy_or_cool(chat_id)
        if why:
            await m.answer(t(L, "hs_busy" if why == "busy" else "hs_cool"))
            return
        await state.clear()
        CL = db.group_lang(chat_id)
        g = new_game(chat_id, m.from_user.id, ch.title or "القناة", None, None, CL)
        g.scope, g.discuss_post, g.chat_username = "channel", post_id, ch.username
        g.discuss_group = getattr(ch, "linked_chat_id", None)
        g.discuss_url = comment_link(ch.username, chat_id, post_id, int(f"{comment_id}99"))
        db.upsert_user(m.from_user.id, m.from_user.full_name)
        if not await open_lobby(m.bot, g):
            await m.answer(t(L, "mf_post_bad"), parse_mode="HTML")

    root.include_router(msgs)
    root.include_router(cbs)
    root.include_router(pm)
    return root
