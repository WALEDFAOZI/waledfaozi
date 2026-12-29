"""مافيا أونلاين: طابور ثم غرفة خاصة لكل لعبة، كلها في الخاص مع البوت، بلا مجموعة ولا قناة.

محرّك المجموعة والقناة (mafia_game.py) لا يُمسّ. هنا نفس القواعد الأساسية (من mafia.py) مع
عرض يناسب الأونلاين: كل لاعب يتلقى الحالة في الخاص، والنقاش نصّ يصل للجميع باسم المرسل.
الأدوار: قاتل، محقق (من 6)، طبيب (من 7)، عمدة (من 8)، مجنون (من 12)، ومواطن. نفس شروط المجموعة.
"""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field

from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.dispatcher.event.bases import SkipHandler
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message

from . import owner_view, mafia as M
from . import online_notify
from .bot import btn, kb
from . import eventmedia, photoids
from .errors import report
from .html_util import esc_name as esc            # أسماء اللاعبين معزولة الاتجاه داخل الجمل
from .bg import spawn
from .ctx import Ctx
from .texts import t

log = logging.getLogger(__name__)
MIN_PLAYERS = 5
START_AT = 8          # عند اكتمال هذا العدد تبدأ فترة انتظار قصيرة ليلحق بها غيرهم
FILL_SECS = 30        # مدة فترة الانتظار هذه (تنتهي مبكرًا عند MAX_PLAYERS)
MAX_PLAYERS = 15
QUEUE_SECS = 180      # إن لم يكتمل START_AT: يبدأ بعد هذه المدة إن وُجد MIN_PLAYERS
NIGHT_SECS = 60
TALK_SECS = 180
VOTE_SECS = 60
MSG_GAP = 3.0         # ثوانٍ بين رسالتين من اللاعب نفسه
MSG_MAX = 300         # أقصى طول للرسالة
MAX_ROUNDS = 15
ONLINE_SPECIALS = ("detective", "doctor", "mayor", "joker", "sniper")   # أدوار الأونلاين (الباقي في القروب والقناة فقط)
QUIET_LIMIT = 3          # جولات متتالية بلا قتل ولا طرد قبل أن يختار القدر لاعبًا يخرج
OWNER_W: dict = {}                      # rid -> قائمة أدوار المالك الحيّة
ICON = {"killer": "🔪", "citizen": "🧑", "detective": "🔍", "doctor": "🩺", "mayor": "🎖", "joker": "🃏", "sniper": "🎯", "boss": "👔", "silencer": "🤐"}


@dataclass
class Seat:
    uid: int
    name: str
    role: str = "citizen"
    alive: bool = True


@dataclass
class Room:
    rid: int
    seats: dict[int, Seat]
    round: int = 0
    state: str = "night"                       # night | talk | vote | done
    night_picks: dict = field(default_factory=dict)     # قاتل -> هدف
    night_actions: dict = field(default_factory=dict)   # دور -> هدف
    last_protect: int | None = None
    silenced: int | None = None                        # من سكّته المُسكِت: لا كلام ولا تصويت هذا النهار
    last_silenced: int | None = None
    quiet: int = 0                                     # جولات متتالية بلا قتل ولا طرد
    ammo: int = M.SNIPER_AMMO                          # رصاصات القناص المتبقية
    checked: set = field(default_factory=set)   # من حقّقهم المحقق في هذه الدورة: لا يُعاد التحقيق معهم حتى يخلص الجميع
    mayor_revealed: bool = False
    auto_notes: list = field(default_factory=list)      # اختيارات البوت بالنيابة عن المافيا (تُرسل لبقية الفريق)
    joker_pick: int | None = None
    joker_uid: int | None = None      # المجنون الذي طُرد: هو وحده يختار من يسحبه
    votes: dict = field(default_factory=dict)
    last_sent: dict = field(default_factory=dict)       # uid -> وقت آخر رسالة نقاش
    task: asyncio.Task | None = None


queue: list[tuple[int, str]] = []        # (uid, الاسم)
queue_token = [0]                         # يتغيّر كلما فرغ الطابور، فتتوقف مؤقتات قديمة
fill_pending = [False]                    # فترة الانتظار (ملء الغرفة) جارية
rooms: dict[int, Room] = {}
user_room: dict[int, int] = {}
counter = [int(time.time())]               # يبدأ من الوقت: أرقام الألعاب لا تتكرر بعد إعادة التشغيل، فأزرار الرسائل القديمة لا تفتح لعبة غيرها



def build_mafia_online_router(ctx: Ctx) -> Router:
    db, rng = ctx.db, ctx.rng
    photoids.bind(db)
    r = Router(name="mafia_online")
    r.callback_query.filter(F.message.chat.type == "private")
    r.message.filter(F.chat.type == "private")

    def L_(uid: int) -> str:
        return db.get_lang(uid)

    async def say(bot: Bot, uid: int, text: str, markup=None, photo=None) -> bool:
        if photo and L_(uid) == "ar":                                   # صورة الحدث (عربي فقط)، وعند فشلها يصل النص
            return await eventmedia.send(bot, uid, text, photo, markup)
        try:
            await bot.send_message(uid, text, parse_mode="HTML", protect_content=True, reply_markup=markup)
            return True
        except TelegramAPIError:
            return False

    async def broadcast(bot: Bot, room: Room, key: str, alive_only: bool = False, photo=None, **kw) -> None:
        kw.setdefault("alive", len(alive(room)))                                  # عدد الأحياء والمافيا المتبقين (تظهر في رسائل المراحل)
        kw.setdefault("mafia", sum(1 for x in alive(room) if M.is_mafia(x.role)))
        for s in list(room.seats.values()):
            if alive_only and not s.alive:
                continue
            await say(bot, s.uid, t(L_(s.uid), key, **kw), photo=photo)

    def can_kill(room: Room, s: Seat) -> bool:
        """القاتل دائمًا؛ الزعيم بعد موت القتلة؛ المُسكِت إذا مات كل رفاقه."""
        if s.role == "killer":
            return True
        others = ("killer",) if s.role == "boss" else ("killer", "boss")
        return s.role in ("boss", "silencer") and not any(q.alive and q.role in others for q in room.seats.values())

    def alive(room: Room) -> list[Seat]:
        return [s for s in room.seats.values() if s.alive]

    def role_of(room: Room) -> dict[int, str]:
        return {s.uid: s.role for s in room.seats.values()}

    # ── الطابور ──────────────────────────────────────────
    def start_watch(bot: Bot) -> None:
        queue_token[0] += 1
        spawn(_watch(bot, queue_token[0]))

    async def _watch(bot: Bot, token: int) -> None:
        await asyncio.sleep(QUEUE_SECS)
        if token != queue_token[0] or not queue:
            return
        if len(queue) >= MIN_PLAYERS:
            take = queue[:MAX_PLAYERS]
            del queue[:len(take)]
            queue_token[0] += 1
            start_room(bot, take)
        else:
            for uid, _ in queue:
                await say(bot, uid, t(L_(uid), "mo_timeout", min=MIN_PLAYERS))
            queue.clear()
            queue_token[0] += 1

    async def _fill(bot: Bot) -> None:
        """بعد اكتمال 8: ينتظر FILL_SECS ليلحق غيرهم، ثم يبدأ بمن في الطابور (حتى 15)."""
        await asyncio.sleep(FILL_SECS)
        fill_pending[0] = False
        if len(queue) >= MIN_PLAYERS:
            take = queue[:MAX_PLAYERS]
            del queue[:len(take)]
            queue_token[0] += 1
            start_room(bot, take)

    @r.callback_query(F.data == "mo:j")
    async def cb_join(c: CallbackQuery):
        uid, L = c.from_user.id, L_(c.from_user.id)
        db.upsert_user(uid, c.from_user.full_name)
        if uid in user_room:
            await c.answer(t(L, "mo_busy"), show_alert=True)
            return
        if any(u == uid for u, _ in queue):
            await c.answer(t(L, "mo_already"), show_alert=True)
            return
        if M.name_taken([n for _, n in queue], c.from_user.full_name):
            await c.answer(t(L, "name_taken_toast"), show_alert=True)
            try:
                await c.bot.send_message(uid, t(L, "name_taken", name=esc(c.from_user.full_name)), parse_mode="HTML")
            except TelegramAPIError:
                pass
            return
        await c.answer()
        was_empty = not queue
        queue.append((uid, c.from_user.full_name))
        if was_empty:
            start_watch(c.bot)
            spawn(online_notify.announce(
                c.bot, db, uid, "btn_mafia_online", "mo:j",
                lambda x: x in user_room or any(x == y for y, _ in queue), game="mafia"))
        if len(queue) >= MAX_PLAYERS:
            take = queue[:MAX_PLAYERS]
            del queue[:MAX_PLAYERS]
            queue_token[0] += 1
            start_room(c.bot, take)
            return
        if len(queue) >= START_AT and not fill_pending[0]:
            fill_pending[0] = True
            spawn(_fill(c.bot))
        await c.message.answer(t(L, "mo_queued", n=len(queue), s=QUEUE_SECS, min=MIN_PLAYERS), parse_mode="HTML",
                               reply_markup=kb([btn(t(L, "mo_cancel_btn"), "mo:c", style="danger")]))

    @r.message(CommandStart(deep_link=True, magic=F.args == "go"))
    async def on_inline_go(m: Message):
        """من نتيجة الوضع الداخلي: يفتح الطابور بزر انضمام."""
        L = L_(m.from_user.id)
        db.upsert_user(m.from_user.id, m.from_user.full_name)
        await m.answer(t(L, "mo_inline_go"), parse_mode="HTML", reply_markup=kb([btn(t(L, "btn_mafia_online"), "mo:j")]))

    @r.callback_query(F.data == "mo:h")
    async def cb_help(c: CallbackQuery):
        await c.answer()
        await c.message.answer(t(L_(c.from_user.id), "mo_help_long"), parse_mode="HTML")

    @r.callback_query(F.data == "mo:c")
    async def cb_cancel(c: CallbackQuery):
        queue[:] = [x for x in queue if x[0] != c.from_user.id]
        if not queue:
            queue_token[0] += 1
        await c.answer(t(L_(c.from_user.id), "mo_cancelled"))

    # ── بدء الغرفة وتوزيع الأدوار ───────────────────────
    def start_room(bot: Bot, take: list[tuple[int, str]]) -> None:
        counter[0] += 1
        rid = counter[0]
        n = len(take)
        killers, auto_specials = M.auto_config(max(MIN_PLAYERS, n))       # نفس أرقام القروب، بدون أدوار الصحفي/المسحور/18+
        specials = [x for x in auto_specials if x in ONLINE_SPECIALS]
        cfg = M.Config(killers=killers, specials=specials)
        uids = [uid for uid, _ in take]
        roles = M.assign(uids, cfg, rng, boss=True)
        seats = {uid: Seat(uid, name, roles[uid]) for uid, name in take}
        room = Room(rid=rid, seats=seats)
        rooms[rid] = room
        for uid in uids:
            user_room[uid] = rid
        room.task = spawn(run_room(bot, room))

    async def send_roles(bot: Bot, room: Room) -> None:
        mates = [s.name for s in room.seats.values() if M.is_mafia(s.role)]
        for s in room.seats.values():
            L = L_(s.uid)
            text = t(L, "mf_role_dm", icon=ICON[s.role], role=t(L, "mf_r_" + s.role),
                     desc=t(L, "mf_desc_" + s.role), team=t(L, "mf_team_" + M.ROLES[s.role][1]))
            if M.is_mafia(s.role) and len(mates) > 1:
                names = "، ".join(esc(q.name) + (f" ({t(L, 'mf_r_' + q.role)})" if q.role in ("boss", "silencer") else "")
                                  for q in room.seats.values() if M.is_mafia(q.role) and q.uid != s.uid)
                text += "\n" + t(L, "mo_killer_mates", names=names)
            await say(bot, s.uid, text, photo=f"roles/{s.role}.jpg")             # بطاقة الدور
        for s in room.seats.values():                                           # مالك البوت: زر يكشف له الأدوار في رسالة واحدة
            if ctx.is_admin(s.uid):
                Lo = L_(s.uid)
                await say(bot, s.uid, t(Lo, "mf_owner_roles_msg"),
                          kb([btn(t(Lo, "mf_owner_roles_btn"), f"mo:ar:{room.rid}", style="primary")]))

    async def refresh_names(bot: Bot, room: Room) -> None:
        """كل ليلة: اسم كل لاعب الحالي (لو عدّله في تيليجرام)."""
        async def one(s: Seat) -> None:
            try:
                chat = await bot.get_chat(s.uid)
            except (TelegramAPIError, ValueError):
                return
            name = " ".join(x for x in (chat.first_name, chat.last_name) if x).strip()
            if name and name != s.name and not M.name_taken([q.name for q in room.seats.values() if q.uid != s.uid], name):
                s.name = name                                # الاسم المطابق لاسم لاعب آخر يُتجاهل (يبقى القديم)
        await asyncio.gather(*(one(s) for s in list(room.seats.values())), return_exceptions=True)

    # ── الليل ─────────────────────────────────────────────
    async def night(bot: Bot, room: Room) -> None:
        room.state = "night"
        room.night_picks, room.night_actions = {}, {}
        await refresh_names(bot, room)
        ids_alive = alive(room)
        await broadcast(bot, room, "mo_night", alive_only=False, r=room.round, s=NIGHT_SECS, photo="night_start.jpg")
        for s in ids_alive:
            L = L_(s.uid)
            if s.role == "silencer":                          # المُسكِت: اختيار التسكيت (وقد يضرب أيضًا إذا مات رفاقه)
                srows = [[btn(x.name[:24], f"mo:n:{room.rid}:silence:{x.uid}")] for x in ids_alive if x.uid != room.last_silenced]
                await say(bot, s.uid, t(L, "mf_n_silence"), kb(*srows))
            if can_kill(room, s):
                opts = [x for x in ids_alive if not M.is_mafia(x.role)]
                rows = [[btn(x.name[:24], f"mo:n:{room.rid}:killer:{x.uid}")] for x in opts]
                await say(bot, s.uid, t(L, "mo_pick_killer"), kb(*rows))
                continue
            if s.role == "silencer":
                continue
            if s.role == "doctor":
                opts = [x for x in ids_alive if x.uid != room.last_protect]
            elif s.role == "detective":
                cands = [x for x in ids_alive if x.uid != s.uid]
                opts = [x for x in cands if x.uid not in room.checked] or cands
            elif s.role == "sniper" and room.ammo > 0:
                opts = [x for x in ids_alive if x.uid != s.uid]
            else:
                await say(bot, s.uid, t(L, "mo_night_wait"))
                continue
            rows = [[btn(x.name[:24], f"mo:n:{room.rid}:{s.role}:{x.uid}")] for x in opts]
            if s.role == "sniper":
                rows.append([btn(t(L, "mf_sn_skip"), f"mo:n:{room.rid}:sniper:0")])
            await say(bot, s.uid, t(L, "mo_pick_" + s.role), kb(*rows))
        deadline = time.monotonic() + NIGHT_SECS
        while time.monotonic() < deadline:
            if _night_complete(room):
                break
            await asyncio.sleep(0.1)
        # إذا انتهت المهلة الزمنية، اختر تلقائياً لمن لم يختر
        sil_alive = next((x for x in alive(room) if x.role == "silencer"), None)
        if sil_alive and not (isinstance(room.night_actions.get("silence"), int) and room.night_actions["silence"]):
            cands = sorted(x.uid for x in alive(room) if x.uid != room.last_silenced) or sorted(x.uid for x in alive(room))
            room.night_actions["silence"] = rng.choice(cands)        # لم يختر: يختار البوت بالنيابة
            room.auto_notes.append(("silence", sil_alive.uid, room.night_actions["silence"]))
        if not room.night_picks:
            # لا قاتل اختار: اختر هدفًا عشوائياً لأول قاتل حي
            for s in alive(room):
                if can_kill(room, s):
                    pool = [x.uid for x in alive(room) if not M.is_mafia(x.role)]
                    if pool:
                        room.night_picks[s.uid] = rng.choice(pool)
                        room.auto_notes.append(("kill", s.uid, room.night_picks[s.uid]))
                    break
        if "doctor" not in room.night_actions:
            # الطبيب لم يختر: اختر حماية عشوائية
            opts = [x.uid for x in alive(room) if x.uid != room.last_protect]
            if opts:
                room.night_actions["doctor"] = rng.choice(opts)
        if "detective" not in room.night_actions:
            # المحقق لم يختر: اختر فحص عشوائي
            for s in alive(room):
                if s.role == "detective":
                    opts = [x.uid for x in alive(room) if x.uid != s.uid and x.uid not in room.checked]
                    if not opts:
                        opts = [x.uid for x in alive(room) if x.uid != s.uid]
                    if opts:
                        room.night_actions["detective"] = rng.choice(opts)
                        room.checked.add(room.night_actions["detective"])
                    break

    def _night_complete(room: Room) -> bool:
        """أول قاتل اختار ضحيته، والطبيب والمحقق (إن كانا أحياء) اختارا."""
        if any(can_kill(room, s) for s in alive(room)) and not room.night_picks:
            return False                                 # لم يختر أي قاتل بعد
        if any(s.role == "silencer" for s in alive(room)) and "silence" not in room.night_actions:
            return False
        for s in alive(room):
            if s.role in ("doctor", "detective") and s.role not in room.night_actions:
                return False
            if s.role == "sniper" and room.ammo > 0 and "sniper" not in room.night_actions:
                return False
        return True

    def resolve_night(room: Room) -> tuple[M.Result, dict]:
        """الأسبقية: رصاصة القناص أولًا؛ من أصابته لا تُنفَّذ فعلته هذه الليلة (ضربة/تحقيق)، والطبيب يسبق القناص فحمايته تسري."""
        alive_ids = {s.uid for s in alive(room)}
        roles = role_of(room)
        killers_alive = any(can_kill(room, s) for s in alive(room))
        pool = [s.uid for s in alive(room) if not M.is_mafia(s.role)]
        doc = room.night_actions.get("doctor")
        snipe = room.night_actions.get("sniper")
        sniper_uid = next((s.uid for s in alive(room) if s.role == "sniper"), None)
        if not (sniper_uid and room.ammo > 0 and isinstance(snipe, int) and snipe):
            snipe, sniper_uid = None, None
        state = rng.getstate()

        def compute(void: set):
            picks = {k: tgt for k, tgt in room.night_picks.items() if k in alive_ids and k not in void}
            kills = M.strike_targets(picks, alive_ids, rng, killers_alive and any(
                can_kill(room, s) and s.uid not in void for s in alive(room)), pool)
            protect = {}
            if doc in alive_ids and any(s.role == "doctor" and s.alive for s in room.seats.values()):
                protect["doctor"] = doc
            check = room.night_actions.get("detective")
            if any(s.role == "detective" and s.uid in void for s in alive(room)):
                check = None
            return M.resolve_night(roles, alive_ids, M.Night(kills=kills, protect=protect, check=check,
                                                             snipe=snipe, sniper=sniper_uid))

        res = compute(set())
        if res.sniper and res.sniper[2] in ("mafia", "citizen"):
            rng.setstate(state)
            res = compute({res.sniper[1]})
        gone = set(res.victims) | set(res.sniper_dead if res.sniper and res.sniper[2] in ("mafia", "citizen") else [])
        gone.discard(res.sniper[0] if res.sniper else None)
        sil = room.night_actions.get("silence")
        sil_uid = next((s.uid for s in alive(room) if s.role == "silencer"), None)
        room.silenced = sil if (sil_uid and sil_uid not in gone and isinstance(sil, int) and sil in alive_ids) else None
        room.last_silenced = room.silenced
        if res.sniper and res.sniper[2] != "beaten":
            room.ammo -= 1                                  # الرصاصة تُستهلك حتى لو حماها الطبيب
        room.last_protect = doc
        return res, roles

    @r.callback_query(F.data.regexp(r"^mo:n:\d+:(killer|doctor|detective|sniper|silence):\d+$"))
    async def cb_night(c: CallbackQuery):
        _, _, rid, role, tid = c.data.split(":")
        room = rooms.get(int(rid))
        uid, L = c.from_user.id, L_(c.from_user.id)
        if not room or room.state != "night":
            await c.answer(t(L, "mo_late"), show_alert=True)
            return
        me = room.seats.get(uid)
        if not me or not me.alive or not (can_kill(room, me) if role == "killer" else me.role == ("silencer" if role == "silence" else role)):
            await c.answer(t(L, "mo_not_yours"), show_alert=True)
            return
        if role == "silence":
            target = room.seats.get(int(tid))
            if not target or not target.alive or target.uid == room.last_silenced:
                await c.answer(t(L, "mo_bad_target"), show_alert=True)
                return
            room.night_actions["silence"] = target.uid
            await c.answer(t(L, "mo_picked"))
            return
        if role == "sniper":                                 # 0 = لا أطلق هذه الليلة
            target = room.seats.get(int(tid))
            if room.ammo <= 0 or (int(tid) and (not target or not target.alive or target.uid == uid)):
                await c.answer(t(L, "mo_bad_target"), show_alert=True)
                return
            room.night_actions["sniper"] = int(tid)
            await c.answer(t(L, "mo_picked") if int(tid) else t(L, "mf_sn_hold"), show_alert=not int(tid))
            return
        target = room.seats.get(int(tid))
        if not target or not target.alive:
            await c.answer(t(L, "mo_bad_target"), show_alert=True)
            return
        if role == "killer":
            if M.is_mafia(target.role):
                await c.answer(t(L, "mo_bad_target"), show_alert=True)
                return
            if room.night_picks:                        # قاتل سبقه: الأسبقية لأول من اختار
                first_uid, first_t = next(iter(room.night_picks.items()))
                if first_uid == uid:
                    await c.answer(t(L, "mo_picked"))
                else:
                    fa, ft = room.seats.get(first_uid), room.seats.get(first_t)
                    await c.answer(t(L, "mf_mate_picked_alert", name=(fa.name if fa else "?")[:20],
                                     target=(ft.name if ft else "?")[:20]), show_alert=True)
                return
            room.night_picks[uid] = target.uid
            for s2 in alive(room):                      # الباقون من المافيا يعرفون الضحية
                if M.is_mafia(s2.role) and s2.uid != uid:
                    await say(c.bot, s2.uid, t(L_(s2.uid), "mf_mate_picked", name=esc(me.name),
                                               target=esc(target.name)))
        elif role == "doctor":
            if target.uid == room.last_protect:
                await c.answer(t(L, "mf_protect_repeat"), show_alert=True)
                return
            room.night_actions["doctor"] = target.uid
        else:
            if target.uid == uid or target.uid in room.checked:
                await c.answer(t(L, "mo_bad_target") if target.uid == uid else t(L, "mf_check_repeat"), show_alert=True)
                return
            room.night_actions["detective"] = target.uid
            room.checked.add(target.uid)
            others = {x.uid for x in alive(room) if x.uid != uid}
            if others <= room.checked:                 # خلص الجميع: تبدأ الدورة من جديد
                room.checked.clear()
            await c.answer(t(L, "mo_picked"))             # النتيجة تصل في الصباح (لو قُتل المحقق لا تصل)
            return
        await c.answer(t(L, "mo_picked"))

    # ── النقاش ───────────────────────────────────────────
    async def talk(bot: Bot, room: Room) -> None:
        room.state = "talk"
        await broadcast(bot, room, "mo_talk", r=room.round, s=TALK_SECS, photo="discuss.jpg")
        deadline = time.monotonic() + TALK_SECS
        while time.monotonic() < deadline:
            await asyncio.sleep(0.1)

    @r.message(F.text)
    async def on_talk(m: Message):
        text = m.text or ""
        uid = m.from_user.id
        room = rooms.get(user_room.get(uid, -1))
        if text.startswith("/") or not room or room.state not in ("talk", "night", "vote"):
            raise SkipHandler()
        L = L_(uid)
        me = room.seats[uid]
        if room.state != "talk":                          # الليل والتصويت: لا تواصل في الأونلاين (حتى للمافيا)
            raise SkipHandler()
        if not me.alive:
            await m.answer(t(L, "mo_dead_talk"))
            return
        if room.silenced == uid:
            await m.answer(t(L, "mf_silenced_dm"), parse_mode="HTML")
            return
        now = time.monotonic()
        if now - room.last_sent.get(uid, 0) < MSG_GAP:
            await m.answer(t(L, "mo_talk_rate"))
            return
        if len(text) > MSG_MAX:
            await m.answer(t(L, "mo_talk_long", n=MSG_MAX))
            return
        room.last_sent[uid] = now
        for s in list(room.seats.values()):
            await say(m.bot, s.uid, t(L_(s.uid), "mo_say", name=esc(me.name), text=esc(text)))

    # ── التصويت ──────────────────────────────────────────
    async def vote(bot: Bot, room: Room) -> int | None:
        room.state = "vote"
        room.votes = {}
        alive_now = [x for x in alive(room) if x.uid != room.silenced]       # المُسكَّت لا يصوّت (لكن يُصوَّت عليه)
        await broadcast(bot, room, "mo_vote_start", alive_only=True, s=VOTE_SECS, photo="vote.jpg")
        for s in alive_now:
            L = L_(s.uid)
            rows = [[btn(x.name[:22], f"mo:v:{room.rid}:{x.uid}")] for x in alive(room) if x.uid != s.uid]
            rows.append([btn(t(L, "mf_skip"), f"mo:v:{room.rid}:0")])
            if s.role == "mayor" and not room.mayor_revealed:
                rows.insert(0, [btn(t(L, "mo_reveal_btn"), f"mo:rv:{room.rid}")])
            await say(bot, s.uid, t(L, "mo_vote_pick"), kb(*rows))
        deadline = time.monotonic() + VOTE_SECS
        while time.monotonic() < deadline:
            if len(room.votes) >= len(alive_now):
                break
            await asyncio.sleep(0.1)
        ids = {s.uid for s in alive(room)}
        # تأكد من أن الجميع صوّتوا (من لم يصوّت: صوته على نفسه)
        for uid in ids:
            if uid not in room.votes and uid != room.silenced:
                room.votes[uid] = uid
                if M.is_mafia(room.seats[uid].role):
                    room.auto_notes.append(("vote", uid, uid))
        ballots = {v: tgt for v, tgt in room.votes.items() if tgt}
        out = M.vote(ids, ballots, vote_weights(room))
        return out

    def vote_weights(room: Room) -> dict[int, int]:
        """صوت العمدة يُحسب مرتين بعد أن يكشف نفسه (ما دام حيًّا)."""
        m = next((s for s in alive(room) if s.role == "mayor"), None)
        return {m.uid: 2} if (m and room.mayor_revealed) else {}

    @r.callback_query(F.data.regexp(r"^mo:rv:\d+$"))
    async def cb_reveal(c: CallbackQuery):
        rid = int(c.data.split(":")[2])
        room = rooms.get(rid)
        uid, L = c.from_user.id, L_(c.from_user.id)
        if not room or room.state not in ("talk", "vote"):
            await c.answer(t(L, "mo_late"), show_alert=True)
            return
        me = room.seats.get(uid)
        if not me or not me.alive or me.role != "mayor":
            await c.answer(t(L, "mo_not_yours"), show_alert=True)
            return
        if room.mayor_revealed:
            await c.answer(t(L, "mo_already_revealed"), show_alert=True)
            return
        room.mayor_revealed = True
        await c.answer()
        await broadcast(c.bot, room, "mo_mayor_revealed", name=esc(me.name), photo="mayor_reveal.jpg")

    @r.callback_query(F.data.regexp(r"^mo:v:\d+:\d+$"))
    async def cb_vote(c: CallbackQuery):
        _, _, rid, tid = c.data.split(":")
        room = rooms.get(int(rid))
        uid, L = c.from_user.id, L_(c.from_user.id)
        if not room or room.state != "vote":
            await c.answer(t(L, "mo_late"), show_alert=True)
            return
        me = room.seats.get(uid)
        if not me or not me.alive:
            await c.answer(t(L, "mo_not_alive"), show_alert=True)
            return
        if room.silenced == uid:
            await c.answer(t(L, "mf_silenced_vote"), show_alert=True)
            return
        tgt = int(tid)
        if tgt and (tgt not in room.seats or not room.seats[tgt].alive or tgt == uid):
            await c.answer(t(L, "mo_bad_target"), show_alert=True)
            return
        prev_vote = room.votes.get(uid, -1)
        room.votes[uid] = tgt
        await c.answer(t(L, "mf_voted"))
        if M.is_mafia(me.role) and prev_vote != tgt:                  # صوّت مافيا: يصل بقية فريقه الأحياء
            for q in alive(room):
                if q.uid != uid and M.is_mafia(q.role):
                    Lq = L_(q.uid)
                    spawn(say(c.bot, q.uid, t(Lq, "mf_team_vote_changed" if prev_vote != -1 else "mf_team_vote",
                                              voter=esc(me.name), target=esc(room.seats[tgt].name) if tgt else t(Lq, "mf_skip_name"))))

    # ── سير اللعبة ───────────────────────────────────────
    async def flush_auto(bot: Bot, room: Room) -> None:
        """يخبر بقية المافيا الأحياء بأن البوت اختار بالنيابة عن زميلهم."""
        notes, room.auto_notes = room.auto_notes, []
        for kind, actor, tgt in notes:
            a, tp = room.seats.get(actor), room.seats.get(tgt)
            if not a or not tp:
                continue
            for q in alive(room):
                if q.uid != actor and M.is_mafia(q.role):
                    await say(bot, q.uid, t(L_(q.uid), "mf_auto_" + kind, name=esc(a.name), target=esc(tp.name)))

    async def run_room(bot: Bot, room: Room) -> None:
        try:
            await broadcast(bot, room, "mo_started", n=len(room.seats))
            await send_roles(bot, room)
            while True:
                room.round += 1
                await night(bot, room)
                res, _roles = resolve_night(room)
                await flush_auto(bot, room)
                for v in res.sniper_dead:
                    room.seats[v].alive = False
                if res.victims:
                    for v in res.victims:
                        room.seats[v].alive = False
                    if len(res.victims) == 1:
                        await broadcast(bot, room, "mf_morning_dead", name=esc(room.seats[res.victims[0]].name), photo="night_kill.jpg")
                    else:
                        names = "، ".join(esc(room.seats[v].name) for v in res.victims)
                        await broadcast(bot, room, "mf_morning_dead_many", names=names, photo="night_kill.jpg")
                    for v in res.victims:
                        await say(bot, v, t(L_(v), "mf_you_died"), photo="you_died.jpg")
                elif res.saved:
                    await broadcast(bot, room, "mf_morning_saved", photo="night_saved.jpg")
                elif not res.sniper or res.sniper[2] == "beaten":
                    await broadcast(bot, room, "mf_morning_quiet")
                if res.sniper and res.sniper[2] == "beaten":   # المافيا سبقت القناص: رسالة خاصة له فقط
                    await say(bot, res.sniper[0], t(L_(res.sniper[0]), "mf_sniper_beaten", name=esc(room.seats[res.sniper[1]].name)))
                elif res.sniper:                                 # خبر القناص: من أطلق وعلى من وما النتيجة
                    sn, tg, out_ = res.sniper
                    key = {"mafia": "mf_morning_sn_mafia", "citizen": "mf_morning_sn_citizen", "saved": "mf_morning_sn_saved"}[out_]
                    await broadcast(bot, room, key, sniper=esc(room.seats[sn].name), name=esc(room.seats[tg].name),
                                    photo={"citizen": "sniper_citizen.jpg", "mafia": "sniper_mafia.jpg", "saved": "sniper_saved.jpg"}[out_])
                    if out_ == "citizen":                      # إعلان إعدام القناص لقتله مواطنًا
                        await broadcast(bot, room, "mf_sniper_exec", sniper=esc(room.seats[sn].name), photo="sniper_exec.jpg")
                    for v in res.sniper_dead:
                        selfd = v == sn and out_ == "citizen"
                        await say(bot, v, t(L_(v), "mf_sniper_self_died" if selfd else "mf_you_shot"),
                                  photo=None if selfd else "sniper_shot.jpg")
                if res.saved or (res.sniper and res.sniper[2] == "saved"):      # نجحت الحماية: رسالة خاصة للطبيب الحيّ
                    pid = room.night_actions.get("doctor")
                    for s in alive(room):
                        if s.role == "doctor" and pid in room.seats:
                            await say(bot, s.uid, t(L_(s.uid), "mf_doc_success", name=esc(room.seats[pid].name)),
                                      photo="doctor_saved.jpg")
                if res.detective:                              # نتيجة التحقيق تصل في الصباح، وللمحقق الحيّ فقط
                    for s in alive(room):
                        if s.role == "detective":
                            tid, team_key = res.detective
                            await say(bot, s.uid, t(L_(s.uid), "mf_detect_res", name=esc(room.seats[tid].name),
                                                    team=t(L_(s.uid), "mf_team_" + team_key)),
                                      photo="detect_town.jpg" if team_key == M.TOWN else "detect_mafia.jpg")
                if _finished(room):
                    return await finish(bot, room)
                if room.silenced and room.silenced in room.seats and room.seats[room.silenced].alive:
                    await broadcast(bot, room, "mf_silenced_pub", name=esc(room.seats[room.silenced].name), photo="silenced.jpg")
                    await say(bot, room.silenced, t(L_(room.silenced), "mf_silenced_dm"), photo="silenced.jpg")
                else:
                    room.silenced = None
                await talk(bot, room)
                out = await vote(bot, room)
                room.silenced = None
                if out is not None:
                    room.seats[out].alive = False
                    await say(bot, out, t(L_(out), "mf_you_voted"), photo="you_voted.jpg")
                    orole = room.seats[out].role
                    await broadcast(bot, room, "mf_executed", name=esc(room.seats[out].name),
                                    photo=None if orole == "joker" else "exec_citizen.jpg")      # الدور سرّ في الأونلاين: صورة واحدة لا تكشفه
                    if room.seats[out].role == "joker":        # المجنون يكشف دوره ويسحب معه أحدًا
                        await joker_pick(bot, room, out)
                else:
                    await broadcast(bot, room, "mf_no_exec", photo="no_exec.jpg")
                room.quiet = 0 if (res.victims or res.sniper_dead or out is not None) else room.quiet + 1
                if room.quiet >= QUIET_LIMIT and len(alive(room)) >= 3 and not _finished(room):   # القدر يختار لاعبًا يخرج
                    room.quiet = 0
                    fated = rng.choice(alive(room))
                    fated.alive = False
                    await say(bot, fated.uid, t(L_(fated.uid), "mf_you_died"), photo="you_died.jpg")
                    await broadcast(bot, room, "mf_quiet_death", name=esc(fated.name), photo="night_kill.jpg")
                if _finished(room) or room.round >= MAX_ROUNDS:        # سقف الجولات: تعادل بدل لعبة بلا نهاية
                    return await finish(bot, room)
        except Exception as e:  # noqa: BLE001
            log.exception("online mafia room %s failed", room.rid)
            await report(bot, ctx, "مافيا أونلاين", e, f"الغرفة {room.rid}")
        finally:
            for uid in room.seats:
                user_room.pop(uid, None)
            room.state = "done"
            rooms.pop(room.rid, None)

    async def joker_pick(bot: Bot, room: Room, joker_uid: int) -> None:
        """المجنون طُرد: يختار أول من يضغط من الأحياء لسحبه معه خلال 60 ثانية، وإلا يختار البوت."""
        others = [s for s in alive(room) if s.uid != joker_uid]
        if not others:
            return
        room.joker_pick, room.joker_uid = None, joker_uid
        room.state = "joker"
        await broadcast(bot, room, "mo_joker_out", name=esc(room.seats[joker_uid].name), s=60, photo="joker_out.jpg")
        rows = [[btn(x.name[:24], f"mo:jk:{room.rid}:{x.uid}")] for x in others]       # المجنون وحده يختار (مثل المجموعة)
        await say(bot, joker_uid, t(L_(joker_uid), "mo_joker_pick"), kb(*rows))
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            if room.joker_pick is not None:
                break
            await asyncio.sleep(0.1)
        victim = room.joker_pick if room.joker_pick is not None else rng.choice(sorted(s.uid for s in others))
        room.seats[victim].alive = False
        room.joker_pick = victim
        await broadcast(bot, room, "mo_joker_took", name=esc(room.seats[victim].name),
                        photo="joker_took_mafia.jpg" if M.is_mafia(room.seats[victim].role) else "joker_took.jpg")

    @r.callback_query(F.data.regexp(r"^mo:ar:\d+$"))
    async def cb_owner_roles(c: CallbackQuery):
        """مالك البوت فقط: قائمة أدوار اللاعبين في نفس الرسالة (بلا رسائل جديدة)."""
        L = L_(c.from_user.id)
        room = rooms.get(int(c.data.split(":")[2]))
        if not ctx.is_admin(c.from_user.id):
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        if not room:
            await c.answer(t(L, "mo_late"), show_alert=True)
            return
        await c.answer()
        w = OWNER_W.get(room.rid)
        if w is None:
            w = OWNER_W[room.rid] = owner_view.Watch(
                c.bot, lambda room=room: [(s.role, s.name, s.alive) for s in room.seats.values()],
                lambda room=room: room.state == "done", f"mo:ar:{room.rid}")
        text = owner_view.render(L, w.snapshot())
        try:
            await c.message.edit_text(text, parse_mode="HTML", reply_markup=w.markup(L))
        except TelegramAPIError:
            pass
        w.add(c.message.chat.id, c.message.message_id, L, text)

    @r.callback_query(F.data.regexp(r"^mo:jk:\d+:\d+$"))
    async def cb_joker_pick(c: CallbackQuery):
        _, _, rid, tid = c.data.split(":")
        room = rooms.get(int(rid))
        uid, L = c.from_user.id, L_(c.from_user.id)
        if not room or room.state != "joker" or room.joker_pick is not None:
            await c.answer(t(L, "mo_late"), show_alert=True)
            return
        target = room.seats.get(int(tid))
        if uid != room.joker_uid:                      # المجنون (حتى بعد طرده) هو الذي يختار من يسحبه
            await c.answer(t(L, "mo_not_yours"), show_alert=True)
            return
        if not target or not target.alive or target.uid == uid:
            await c.answer(t(L, "mo_bad_target"), show_alert=True)
            return
        room.joker_pick = target.uid
        await c.answer(t(L, "mo_picked"))

    def _finished(room: Room) -> bool:
        return M.winner(role_of(room), {s.uid for s in alive(room)}) is not None

    async def finish(bot: Bot, room: Room) -> None:
        w = M.winner(role_of(room), {s.uid for s in alive(room)})
        for s in room.seats.values():
            team = M.ROLES[s.role][1]
            db.record_outcome(s.uid, "mafia_online", "draw" if not w else ("win" if team == w else "lose"))
        room.state = "done"
        card = {M.TOWN: "win_town.jpg", M.MAFIA: "win_mafia.jpg"}.get(w)      # صورة ثابتة (عربي) والنتيجة كاملة في الرسالة
        me = (await bot.get_me()).username
        for s in room.seats.values():
            L = L_(s.uid)
            key = "mf_end_draw" if w is None else "mo_end_town" if w == M.TOWN else "mo_end_mafia"
            text = t(L, key) + "\n━━━━━━━━━━━━━━━━\n" + owner_view.team_reveal(
                L, [(x.role, x.name, x.alive) for x in room.seats.values()], w)
            again = kb([btn(t(L, "mo_again_btn"), "mo:j", style="success")],                    # «العب مرة أخرى»: زر بعد النهاية فقط
                       [btn(t(L, "mf_card_btn"), url=f"https://t.me/{me}?startgroup=mafia&admin=delete_messages+invite_users")])
            if card and L == "ar" and len(text) <= 1000:
                await say(bot, s.uid, text, again, photo=card)
            else:
                await say(bot, s.uid, text, again)

    # ── قائمة الأونلاين: الزر يُضاف من online.py ────────
    return r
