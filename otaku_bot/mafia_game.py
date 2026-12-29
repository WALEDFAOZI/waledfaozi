"""لعبة المافيا بطابع أنمي داخل المجموعات والقنوات. المنطق النقي في mafia.py، وهنا التدفق مع تليجرام.

- الرسالة الحيّة الواحدة تُعدَّل (الانتظار ← الليل ← النهار)، فلا تتراكم الرسائل.
- كل دور يتلقى رسالته الخاصة مع أزرار ما يجب فعله. النهار يُحسم بالتصويت في المنشور العام.
- الأدوار سرّية حتى نهاية اللعبة.
"""
from __future__ import annotations

import asyncio
import json
from urllib.parse import quote
import logging
import math
import time
from dataclasses import dataclass, field

from aiogram import Bot, F, Router
from aiogram.dispatcher.event.bases import SkipHandler
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.filters import Command, CommandObject, CommandStart, StateFilter
from aiogram.types import ReactionTypeEmoji, BufferedInputFile, CallbackQuery, ChatPermissions, Message, ReplyParameters

from . import mafia as M
from . import online_notify, owner_view, progress
from . import ui
from .bot import btn, chan_row, kb
from .errors import report
from .html_util import esc_name as esc            # أسماء اللاعبين معزولة الاتجاه داخل الجمل
from . import photoids
from .bg import spawn
from .ctx import Ctx
from pathlib import Path

from . import live
from .links import back_rows, msg_rows, open_private_rows, with_rows
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import re
from .texts import t
from .thread_anchor import anchor_id, reply_anchored
from .expiry import AFTER_GAME_SECS, LOBBY_EXPIRE_SECS, schedule_delete
from . import memory
from . import activegames

log = logging.getLogger(__name__)

LOBBY_SECS = 400
NIGHT_SECS = 60        # قتل المافيا
DISCUSS_SECS = 120    # نقاش الصباح قبل فتح التصويت
DAY_SECS = 60         # التصويت
POISON_FORCE_AT = 7   # المسمّم يلزمه الاختيار حين يبلغ عدد الأحياء 7 أو أقل
JUDGE_SECS = 60       # مهلة القاضي لحسم التعادل
MAX_ROUNDS = 15
JOKER_SECS = 60          # مهلة اختيار المجنون لمن يسحبه معه
QUIET_LIMIT = 3          # جولات متتالية بلا قتل ولا طرد قبل أن يختار القدر لاعبًا يخرج
COOLDOWN_SECS = 60
EDIT_GAP = 3.0
DM_RETRY_SECS = 90      # إن تعذّر إرسال الدور لبعض اللاعبين: يُفتح اللوبي من جديد لهذه المدة
LOBBY_TICK = 10.0          # كم ثانية بين تحديثات عدّاد اللوبي
GROUP_TYPES = {"group", "supergroup"}
SPECIAL_ORDER = ["detective", "doctor", "mayor", "joker", "sniper", "journalist", "cursed", "judge", "poisoner", "shaman"]
# لاعبون مميّزون يختارون فريقهم/دورهم في الخاص عند الانضمام (غير ذلك عشوائي)
ROLE_PICKERS = {6119629231}
OWNER_W: dict = {}                      # gid -> قائمة أدوار المالك الحيّة
ICON = {"killer": "🔪", "citizen": "🧑", "detective": "🔍", "doctor": "🩺", "mayor": "👑", "joker": "🃏", "sniper": "🎯", "journalist": "📰", "judge": "⚖️", "poisoner": "🧪", "cursed": "🔮", "boss": "👔", "silencer": "🤐", "seer": "🧿", "shaman": "🕯"}


@dataclass
class Player:
    uid: int
    name: str
    alive: bool = True
    role: str | None = None
    absent: bool = False             # لم يفتح البوت بالخاص (أو حظره): استُبعد قبل البدء، فلا يدخل الإحصائيات


@dataclass
class Game:
    gid: int
    chat_id: int
    scope: str                       # group | channel
    host_id: int
    host_name: str
    lang: str
    reply_to: int | None = None
    thread: int | None = None
    killers: int = 1
    specials: list = field(default_factory=list)
    players: dict = field(default_factory=dict)
    state: str = "lobby"             # lobby | night | day | done
    live: int | None = None
    round: int = 0
    night_picks: dict = field(default_factory=dict)     # قاتل -> هدف
    night_actions: dict = field(default_factory=dict)   # doctor -> هدف
    acted: set = field(default_factory=set)             # الأدوار غير القاتلة التي تصرّفت هذه الليلة
    votes: dict = field(default_factory=dict)
    task: asyncio.Task | None = None
    dirty: bool = True
    start_now: bool = False
    me: str = ""                    # اسم البوت (لرابط الانضمام)
    cfg_msg: int | None = None       # رسالة إعدادات المضيف في الخاص
    auto: bool = True                # الأدوار تلقائية حسب العدد (تنطفئ عند أي تعديل يدوي)
    times_open: bool = False         # قسم «تخصيص الوقت» ظاهر في إعدادات المضيف
    lobby_secs: int = LOBBY_SECS     # أوقات قابلة للتعديل من الخاص
    night_secs: int = NIGHT_SECS
    day_secs: int = DAY_SECS
    discuss_secs: int = DISCUSS_SECS  # وقت النقاش في النهار قبل التصويت
    voting: bool = False              # التصويت مفتوح (بعد انتهاء النقاش)
    last_protect: int | None = None   # من حماه الطبيب في الليلة الماضية: لا يُحمى مرتين متتاليتين
    checked: set = field(default_factory=set)   # من حقّقهم المحقق في هذه الدورة: لا يُحقَّق معهم مرة ثانية حتى يخلص الجميع
    last_call_sent: bool = False      # أُرسل تنبيه «باقي دقيقة» في التعليقات
    tally_plain: str | None = None    # الحصيلة بلا أسماء المصوّتين (لرسالة التعادل: كي لا يُكشف القاضي)
    tally_text: str | None = None     # حصيلة الأصوات تُدمج مع رسالة الحكم في تعليقات القناة
    force_msg: int = 0                # رقم رسالة «تحديد الأدوار» عند المالك (لتحديث عدد المنضمين)
    force_n: int = 0
    force_sent: bool = False          # رسالة «تحديد الأدوار» للمالك أُرسلت بعد رسالة الإعدادات
    panel: bool = False               # لوحة المضيف بعد البدء (طرد/إلغاء) أُرسلت في رسالة جديدة قبل بطاقات الأدوار
    forced: dict = field(default_factory=dict)      # المالك: uid -> دور يُعيَّن له قبل التوزيع
    role_pref: dict = field(default_factory=dict)   # لاعب مميّز -> رغبة الدور (فريق أو دور) قبل التوزيع
    host_quiet: bool = False          # المضيف أوقف إشعاراته الخاصة (اكتمال العدد/النتيجة/إعادة اللعبة)
    from_rematch: bool = False
    show_votes: bool = False          # يُظهر في حصيلة التصويت من صوّت على من (يضبطه المضيف)
    reveal_death: bool = False        # إظهار دور القتيل/المطرود في الإعلان (افتراضيًا مخفي)
    day_dms: dict = field(default_factory=dict)   # رسائل «بدأ النهار» الخاصة (تتحوّل لرسالة التصويت)
    day_mid: int | None = None        # رسالة التصويت الحالية (تُحدَّث مع كل صوت)
    day_text: str = ""
    news: list = field(default_factory=list)  # القناة: أخبار الجولة (رقم الجولة، النص) تُرسل خاصًّا للمشاركين
    temp_msgs: list = field(default_factory=list)   # رسائل المجموعة المؤقتة (تُحذف بعد ساعة من انتهاء اللعبة)
    temp_discuss: list = field(default_factory=list)  # رسائل تعليقات المنشور المؤقتة: (المجموعة، الرقم)
    killer_msgs: dict = field(default_factory=dict)   # uid القاتل -> (رقم رسالة الليل في الخاص، نصها)
    status_text: str = ""             # القناة: الحالة الحالية (ليل/نهار/نهاية)
    status_markup: object = None
    discuss_line: str = ""            # سطر «النقاش في التعليقات» (القناة)
    discuss_url: str = ""             # رابط تعليقات المنشور: يظهر كزر في رسالة القناة
    mayor_revealed: bool = False      # العمدة كشف نفسه: صوته يُحسب مرتين من تلك اللحظة
    auto_notes: list = field(default_factory=list)   # اختيارات البوت بالنيابة عن المافيا: (النوع، صاحب الدور، الهدف) تُرسل لبقية الفريق
    gone: bool = False                # الرسالة الحيّة حُذفت: تتوقف اللعبة
    joker_pick: int | None = None     # من سحب المجنون معه بعد طرده
    joker_uid: int | None = None      # المجنون الذي طُرد (هو الوحيد الذي يختار من يسحبه)
    last_out: int | None = None       # آخر لاعب طُرد بالتصويت (يُذكر في نهاية اللعبة)
    discuss_post: int | None = None   # رقم المنشور في القناة: نجد نسخته في التعليقات ونرد عليها
    vote_comment: int | None = None   # رسالة التصويت في التعليقات: إليها يودي زر «مكان التصويت»
    cmt_post: int | None = None       # المجموعة = تعليقات منشور: رقم المنشور في القناة
    cmt_chan: int | None = None       # ومعرّف القناة
    cmt_user: str | None = None       # واسم القناة العام إن وُجد
    quiet: int = 0                    # جولات متتالية بلا قتل ولا طرد
    ammo: int = M.SNIPER_AMMO         # رصاصات القناص المتبقية
    journal_used: bool = False        # الصحفي استخدم قدرته (مرة واحدة تنجح)
    skip_won: bool = False            # الحكم انتهى بتخطّي الأغلبية (لا تعادل)
    discuss_group: int | None = None  # مجموعة التعليقات المربوطة بالقناة (احتياط إن لم تصل نسخة المنشور)
    chat_username: str | None = None  # اسم القناة العام (إن وُجد): روابط الرسائل تفتح للجميع
    vote_deadline: float = 0.0        # نهاية التصويت (يمدّدها المضيف بزر في رسالة اللعبة)
    day_markup: object = None
    user_stop: bool = False           # أوقفها المضيف/المالك (وليس إعادة تشغيل البوت): لا تُستأنف
    repeat: int = 0                   # كم مرة تتكرر اللعبة تلقائيًا بعد انتهائها (بعد AUTO_REPEAT_SECS ثانية)
    silenced: int | None = None       # من سكّته المُسكِت: لا كتابة ولا تصويت حتى نهاية هذا النهار
    last_silenced: int | None = None  # من سُكّت الليلة الماضية: لا يُسكَّت مرتين متتاليتين
    resume_phase: str = "night"       # عند إعادة التشغيل: نكمل من بداية الليل أو من بداية النهار
    silence_muted: bool = False       # قيّدنا فعلًا كتابته في المجموعة (يلزم فكّه)
    night_dead: list = field(default_factory=list)    # من قُتل ليلًا (مافيا/قناص/لعنة) ولم يرجع: قائمة الشامان
    shaman_used: bool = False         # الشامان أحيا لاعبًا (مرة واحدة)
    seer_checked: list = field(default_factory=list)  # من كشفهم العرّاف في هذه الدورة
    judge_ev: object = None           # حدث انتظار حكم القاضي (غير محفوظ)
    judge_pick: int | None = None     # من اختاره القاضي (0 = تجاهل)
    void_uids: set = field(default_factory=set)   # من أُلغي فعله هذه الليلة (أصابته رصاصة) — غير محفوظ
    poison_pending: int | None = None  # اسم ضغطه المسمّم ولم يؤكده بعد
    shaman_pending: int | None = None  # اسم ضغطه الشامان ولم يؤكده بعد (يُؤكَّد عنه في آخر ليلة)
    judge_note: str = ""              # نص خاص لنتيجة اليوم حين تدخّل القاضي أو غاب
    poison_used: bool = False         # المسمّم وضع سمّه (مرة واحدة)
    poison: tuple | None = None       # (الضحية، رقم الليلة التي يموت صباحها)
    seer_res: tuple | None = None     # (الهدف، دوره) نتيجة العرّاف لهذه الليلة
    revived: int | None = None        # من أحياه الشامان هذه الليلة


MAX_REPEAT = 15                      # أقصى عدد مرات للتكرار التلقائي
AUTO_REPEAT_SECS = 15
_BG: set = set()                      # مهام التكرار التلقائي (نحتفظ بمراجعها)
games: dict[int, Game] = {}
cooldown: dict[int, float] = {}
MAFIA_COPY: dict[tuple[int, int], tuple[int, int]] = {}      # (المستلم، رقم النسخة عنده) -> (المرسل الأصلي، رقم رسالته)
MAFIA_RELAY: dict[tuple[int, int], tuple[int, list]] = {}   # (المرسل، رقم رسالته) -> (اللعبة، [(المستلم، رقم النسخة)])
counter = [int(time.time())]               # يبدأ من الوقت: أرقام الألعاب لا تتكرر بعد إعادة التشغيل، فأزرار الرسائل القديمة لا تفتح لعبة غيرها


_POST_LINK = re.compile(r"t\.me/(?:c/(\d+)|([A-Za-z0-9_]{4,}))/(\d+)\?comment=(\d+)")


def parse_post_link(text: str) -> tuple[str | None, str | None, int, int] | None:
    """رابط رسالة من داخل تعليقات منشور: (اسم القناة، معرّفها الداخلي لروابط t.me/c، معرّف المنشور، معرّف التعليق)."""
    m = _POST_LINK.search(text)
    if not m:
        return None
    if m.group(1):                                 # رابط خاص: t.me/c/<id>/<post>?comment=<id>
        return None, m.group(1), int(m.group(3)), int(m.group(4))
    return m.group(2), None, int(m.group(3)), int(m.group(4))


def comment_link(username: str | None, channel_id: int, post_id: int, copy_id: int) -> str:
    """رابط تعليقات المنشور: يفتح المنشور على شاشة التعليقات."""
    if username:
        return f"https://t.me/{username}/{post_id}?comment={copy_id}"
    cid = str(channel_id)[4:] if str(channel_id).startswith("-100") else str(channel_id)
    return f"https://t.me/c/{cid}/{post_id}?comment={copy_id}"


ORDINAL_AR = {1: "الأولى", 2: "الثانية", 3: "الثالثة", 4: "الرابعة", 5: "الخامسة",
              6: "السادسة", 7: "السابعة", 8: "الثامنة", 9: "التاسعة", 10: "العاشرة"}
ORDINAL_AR_MASC = {1: "الأول", 2: "الثاني", 3: "الثالث", 4: "الرابع", 5: "الخامس",
                   6: "السادس", 7: "السابع", 8: "الثامن", 9: "التاسع", 10: "العاشر"}


def news_section(g: Game, key: tuple, items: list) -> str:
    """قسم في أخبار الجولة: «أخبار الصباح الأول» أو «أخبار النهار الأول» مع أخباره."""
    r, phase = key
    if g.lang == "en":
        head = (f"🌙 <b>Night {r} news</b>" if phase == "night" else f"☀️ <b>Day {r} news</b>")
    else:
        head = (f"🌙 <b>「 أخبار الليلة {ORDINAL_AR.get(r, str(r))} 」</b>" if phase == "night"
                else f"☀️ <b>「 أخبار النهار {ORDINAL_AR_MASC.get(r, str(r))} 」</b>")
    return head + "\n" + "\n".join(items)


def roles_line(g: Game, L: str) -> str:
    parts = [f"🔪 {t(L, 'mf_killers')}: {g.killers}"] + ([f"{ICON['silencer']} {t(L, 'mf_r_silencer')}"] if g.killers >= M.SILENCER_KILLERS else []) + ([f"{ICON['boss']} {t(L, 'mf_r_boss')}"] if g.killers >= M.BOSS_KILLERS else []) + ([f"{ICON['seer']} {t(L, 'mf_r_seer')}"] if g.killers >= M.SEER_KILLERS else []) \
        + [f"{ICON[r]} {t(L, 'mf_r_' + r)}" for r in g.specials]
    return " · ".join(parts)


def fix_roles(g: Game) -> None:
    """أي لاعب بلا دور بعد البدء (انضم متأخرًا) يُستبعد كغائب: لا يكسر النهاية ولا يُحتسب حيًّا."""
    for q in g.players.values():
        if q.role is None:
            q.role, q.alive, q.absent = "citizen", False, True


def alive_players(g: Game) -> list[Player]:
    return [p for p in g.players.values() if p.alive]


def can_kill(g: Game, p: Player) -> bool:
    """القاتل يقتل دائمًا؛ والزعيم بعد موت كل القتلة؛ والمُسكِت فقط إذا مات كل رفاقه (لا قاتل ولا زعيم حيّ)."""
    if p.role == "killer":
        return True
    if p.role == "boss":
        return not any(q.role == "killer" and q.alive for q in g.players.values())
    if p.role == "silencer":
        return not any(q.role in ("killer", "boss") and q.alive for q in g.players.values())
    return p.role == "seer" and not any(q.role in ("killer", "boss", "silencer") and q.alive for q in g.players.values())


def seer_alive(g: Game) -> bool:
    return any(p.role == "seer" and p.alive for p in g.players.values())


def seer_options(g: Game) -> list[Player]:
    """المواطنون الأحياء الذين لم يكشفهم العرّاف بعد في هذه الدورة (تبدأ من جديد إذا خلصوا)."""
    town = [q for q in alive_players(g) if not M.is_mafia(q.role)]
    fresh = [q for q in town if q.uid not in g.seer_checked]
    return fresh or town


def shaman_options(g: Game) -> list[Player]:
    """الأموات الذين يقدر الشامان إحياءهم: قُتلوا ليلًا فقط، وهو حيّ، ولم يستخدم قدرته، وحتى الليلة 4."""
    if g.shaman_used or g.round > M.SHAMAN_LAST_NIGHT or not any(p.role == "shaman" and p.alive for p in g.players.values()):
        return []
    return [q for u in g.night_dead if (q := g.players.get(u)) and not q.alive and q.role != "cursed"]    # المسحور لا يُعاد


def poison_forced(g: Game) -> bool:
    """بلغ عدد الأحياء 7 أو أقل: لا تخطّي للمسمّم، ويختار البوت عنه إن لم يفعل."""
    return len(alive_players(g)) <= POISON_FORCE_AT


def poison_options(g: Game) -> list[Player]:
    """أهداف المسمّم: أي حيّ غيره، ما دام حيًّا ولم يستخدم سمّه."""
    me = next((p for p in g.players.values() if p.role == "poisoner" and p.alive), None)
    if g.poison_used or not me:
        return []
    return [q for q in alive_players(g) if q.uid != me.uid]


def silencer_alive(g: Game) -> bool:
    return any(p.role == "silencer" and p.alive for p in g.players.values())


def journalist_ready(g: Game) -> bool:
    return not g.journal_used and any(p.role == "journalist" and p.alive for p in g.players.values())


def boss_possible(g: Game) -> bool:
    """يُوضَّح للمحقق والصحفي أن «المواطن» قد يكون زعيمًا متخفيًا: فقط مع 3 قتلة وما دام الزعيم لم يخرج من اللعبة."""
    return g.killers >= M.BOSS_KILLERS and any(p.role == "boss" and p.alive for p in g.players.values())


def mafia_count(g: Game) -> str:
    """عدد المافيا الأحياء، ومعه (زعيم المافيا حي) ما دام الزعيم ظاهرًا في اللعبة ولم يخرج."""
    n = sum(1 for p in g.players.values() if p.alive and M.is_mafia(p.role))
    return f"{n} {t(g.lang, 'mf_boss_alive')}" if boss_possible(g) else str(n)


def sniper_active(g: Game) -> bool:
    """قناص حيّ ما زالت عنده رصاصة."""
    return g.ammo > 0 and any(p.role == "sniper" and p.alive for p in g.players.values())


def night_complete(g: Game) -> bool:
    # المافيا: يكفي أن يختار أول قاتل (الأسبقية له)، والباقون ما يختارون
    if any(can_kill(g, k) for k in alive_players(g)) and not g.night_picks:
        return False
    if journalist_ready(g) and "journalist" not in g.night_actions:      # الصحفي يختار أو يتخطى
        return False
    if silencer_alive(g) and "silence" not in g.night_actions:           # المُسكِت يختار أو يتخطى
        return False
    if seer_alive(g) and "seer" not in g.night_actions:                  # العرّاف يختار
        return False
    if shaman_options(g) and "shaman" not in g.night_actions:            # الشامان يختار أو يتخطى
        return False
    if poison_options(g) and "poisoner" not in g.night_actions:          # المسمّم يختار أو يتخطى
        return False
    # الطبيب والمحقق يجب يختاروا إذا كانوا أحياء
    if "doctor" in {p.role for p in alive_players(g)} and "doctor" not in g.night_actions:
        return False
    if "detective" in {p.role for p in alive_players(g)} and "detective" not in g.night_actions:
        return False
    if sniper_active(g) and "sniper" not in g.night_actions:       # القناص: يطلق أو يختار «لا أطلق»
        return False
    return True


REMATCH: dict[int, dict] = {}   # رقم اللعبة المنتهية -> بياناتها لإعادة لعبة جديدة في نفس الرسالة (لمن بدأها فقط)

def short_name(name: str, count: int) -> str:
    """اسم للعرض في القوائم: مع كثرة اللاعبين نقصّ الاسم، عشان قائمة الأحياء تدخل كاملة في حد تيليجرام (1024 حرفًا)."""
    limit = 40 if count <= 9 else 26 if count <= 12 else 20
    name = name.strip() or "👤"
    return name if len(name) <= limit else name[: limit - 1] + "…"


MUTED: set[tuple[int, int]] = set()   # (رقم اللعبة، المستخدم) الذين أوقفوا إشعارات أحداث اللعبة في الخاص (بعد موتهم)

BOT_ANCHOR: dict[tuple[int, int], tuple[int, int]] = {}   # (القناة، المنشور) -> (مجموعة التعليقات، أول رسالة أرسلها البوت تحت المنشور): ترد عليها التحديثات

POST_ROOT: dict[tuple[int, int], tuple[int, int]] = {}   # (القناة، رقم المنشور) -> (مجموعة التعليقات، نسخة المنشور فيها)


def build_mafia_router(ctx: Ctx) -> Router:
    db, rng = ctx.db, ctx.rng
    photoids.bind(db)                                     # معرّفات الصور المحفوظة تبقى بعد إعادة التشغيل
    root = Router(name="mafia")
    # بعد إعادة التشغيل: نسترجع ربط منشورات القناة بتعليقاتها (خلال يوم)
    for k, v in memory.recall(ctx.db, memory.POST_ROOT_KEY).items():
        POST_ROOT.setdefault(memory.split_key(k), v)
    for k, v in memory.recall(ctx.db, memory.ANCHOR_KEY).items():
        BOT_ANCHOR.setdefault(memory.split_key(k), v)
    msgs = Router(name="mafia_msgs")
    msgs.message.filter(F.chat.type.in_(GROUP_TYPES))

    @msgs.message(F.is_automatic_forward)
    async def on_post_copy(m: Message):
        """نسخة المنشور في مجموعة التعليقات: نحفظ مكانها لنرد عليها (ويبقى محفوظًا بعد إعادة التشغيل)."""
        if m.forward_from_chat and m.forward_from_message_id:
            POST_ROOT[(m.forward_from_chat.id, m.forward_from_message_id)] = (m.chat.id, m.message_id)
            memory.remember(ctx.db, memory.POST_ROOT_KEY, memory.key_of(m.forward_from_chat.id, m.forward_from_message_id),
                            (m.chat.id, m.message_id))
        raise SkipHandler()

    @msgs.message()
    async def guard_silenced(m: Message):
        """من سُكّت: إن خرج وعاد (يسقط التقييد) أو كتب، يُصمَّت من جديد حتى نهاية التصويت. لا حظر أبدًا."""
        try:
            g = next((x for x in games.values() if x.silence_muted and x.silenced and x.state == "day"
                      and m.chat.id == silence_chat(x)), None)
            if g:
                joined = any(u.id == g.silenced for u in (m.new_chat_members or []))
                wrote = m.from_user is not None and m.from_user.id == g.silenced
                if joined or wrote:
                    await m.bot.restrict_chat_member(m.chat.id, g.silenced, permissions=ChatPermissions(can_send_messages=False),
                                                     until_date=int(time.time()) + g.discuss_secs + g.day_secs + 180)
                    if wrote:
                        try:
                            await m.delete()
                        except TelegramAPIError:
                            pass
        except Exception:  # noqa: BLE001  لا نعطّل بقية المعالجات
            pass
        raise SkipHandler()

    cbs = Router(name="mafia_cbs")
    cbs.callback_query.filter(F.message.chat.type.in_(GROUP_TYPES | {"channel"}))
    pm = Router(name="mafia_pm")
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

    # ── الإرسال ───────────────────────────────────────────
    async def send(bot: Bot, g: Game, text: str, markup=None) -> int | None:
        """الرسالة الحيّة الوحيدة للعبة: تبدأ بلافتة وتُعدَّل بعد ذلك."""
        return await live.send(bot, g.chat_id, text, markup, lang=g.lang,
                               reply_to=g.reply_to if g.scope == "group" else None,
                               thread=g.thread if g.scope == "group" else None, kind="mafia")

    EVENT_DIR = Path(__file__).resolve().parent.parent / "assets" / "events"

    def event_photo(name):
        """صورة حدث جاهزة (طرد قاتل/مواطن): المعرّف المحفوظ إن وُجد، وإلا مسار الملف. None إن لم توجد.
        يقبل أيضًا بايتات صورة مولَّدة (بطاقة النهاية)."""
        return photoids.media(name)

    async def deliver(bot: Bot, chat_id: int, text: str, markup=None, photo_name=None, **kw):
        """رسالة نصية، أو صورة بتعليق إن كان للحدث صورة (وعند فشل الصورة تُرسل نصًا). يرجع الرسالة المُرسلة."""
        for _ in range(2):
            photo = event_photo(photo_name)
            if photo is None:
                break
            try:
                sent = await bot.send_photo(chat_id, photo, caption=live.fit(text), parse_mode="HTML", reply_markup=markup, **kw)
                if sent.photo and isinstance(photo_name, str):
                    photoids.put(photo_name, sent.photo[-1].file_id)
                return sent
            except TelegramAPIError:
                if isinstance(photo, str) and isinstance(photo_name, str):
                    photoids.forget(photo_name)             # المعرّف القديم مرفوض: نعيد المحاولة برفع الملف
                    continue
                break
        return await bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup, **kw)


    def channel_body(g: Game) -> str:
        """رسالة القناة: الحالة الحالية فقط (وسطر النقاش)، بلا سجل قديم. أثناء اللعب: عدد المافيا المتبقين."""
        killers = mafia_count(g)
        shown = "المافيا المتبقون" in g.status_text or "Mafia left" in g.status_text      # الحالة نفسها تعرضه (ليل/نقاش/تصويت): لا نكرره
        left = [t(g.lang, "mf_killers_left", n=killers)] if g.state not in ("lobby", "done") and not shown else []
        return "\n\n".join(([g.discuss_line] if g.discuss_line else []) + [g.status_text] + left)

    async def flush_news(bot: Bot, g: Game) -> None:
        """يرسل أخبار كل جولة في رسالة خاصة واحدة لكل مشارك: أخبار الصباح وأخبار النهار منفصلتان."""
        if not g.news:
            return
        sections: list[str] = []
        cur, buf = None, []
        for r, phase, text in g.news:
            if (r, phase) != cur and buf:
                sections.append(news_section(g, cur, buf))
                buf = []
            cur = (r, phase)
            buf.append(text)
        if buf:
            sections.append(news_section(g, cur, buf))
        g.news = []
        text = "\n\n".join(sections)
        sem = asyncio.Semaphore(8)                         # الإرسال لعدة لاعبين بالتوازي: تصل الأخبار أسرع

        async def one(uid: int) -> None:
            async with sem:
                try:
                    await bot.send_message(uid, text, parse_mode="HTML", protect_content=True)
                except TelegramAPIError:
                    pass                                   # لم يبدأ البوت بالخاص
        await asyncio.gather(*(one(u) for u in list(g.players) if (g.gid, u) not in MUTED))   # من أوقف إشعارات الأحداث يُستثنى

    async def show(bot: Bot, g: Game, text: str, markup=None, status: bool = False, photo=None) -> int | None:
        """المجموعات: كل رسالة جديدة. القناة: رسالة واحدة تحمل آخر الإعلانات والحالة الحالية."""
        if g.scope == "channel" and g.live is not None:
            if status:
                await flush_news(bot, g)                   # أخبار الجولة السابقة تصل قبل الحالة الجديدة
                g.status_text, g.status_markup = text, with_discuss(g, markup)
            else:
                g.news.append((g.round, "night" if g.state == "night" else "day", text))   # الأخبار تروح خاصةً
            media = event_photo(photo) if (status and isinstance(photo, (bytes, str))) else None
            ok = await ledit(bot, g, g.live, channel_body(g), g.status_markup, media=media)   # بطاقة النهاية تحلّ محل صورة الرسالة الحيّة
            if not ok and media is not None and not g.gone:                  # رُفضت الصورة: النتيجة تصل نصًا ولا تضيع
                await ledit(bot, g, g.live, channel_body(g), g.status_markup)
            return g.live
        if g.scope == "group" and status and markup is None and g.state != "lobby":
            markup = with_discuss(g, None)                     # المجموعة: زر «نبّهني» تحت رسائل الحالة (بعد بدء اللعبة)
        if photo and event_photo(photo) is not None:           # حدث بصورة (طرد): رسالة جديدة بالصورة في المجموعة
            kw = {}
            if g.reply_to and g.scope == "group":
                kw["reply_parameters"] = ReplyParameters(message_id=g.reply_to, allow_sending_without_reply=True)
            if g.thread and g.scope == "group":
                kw["message_thread_id"] = g.thread
            try:
                mid = (await deliver(bot, g.chat_id, text, markup, photo, **kw)).message_id
            except TelegramAPIError:
                mid = None
        else:
            mid = await send(bot, g, text, markup)
        if g.live is None:
            g.live = mid
        elif mid:
            g.temp_msgs.append(mid)                      # رسائل المراحل في المجموعة: تنحذف بعد ساعة من النهاية
        return mid

    async def joker_pick(bot: Bot, g: Game, joker_uid: int) -> None:
        """المجنون طُرد: يكشف دوره، ويختار أحد الأحياء يسحبه معه خلال 60 ثانية، وإلا يختار البوت."""
        L = g.lang
        others = [p for p in alive_players(g) if p.uid != joker_uid]
        if not others or g.gone:
            return
        g.state, g.joker_pick, g.joker_uid = "joker", None, joker_uid
        rows = [[btn(p.name[:24], f"mf:jk:{g.gid}:{p.uid}")] for p in others]
        jtext = t(L, "mf_joker_out", name=esc(g.players[joker_uid].name), s=JOKER_SECS)
        tally, g.tally_text = g.tally_text, None                  # الحصيلة تُدمج مع رسالة المجنون بدل رسالة منفصلة
        merged = jtext + "\n\n" + tally if tally and len(jtext) + 2 + len(tally) <= 950 else jtext
        await show(bot, g, merged if g.scope != "channel" else jtext, kb(*rows), status=True,
                   photo="joker_out.jpg")
        await post_discuss(bot, g, merged,                          # رسالة منفصلة في التعليقات
                           vote_kb(g, L), photo="joker_out.jpg")
        if tally and merged == jtext:                              # طالت الرسالتان: تُرسل الحصيلة منفصلة
            await post_discuss(bot, g, tally)                                      # + زر «مكان التصويت»: يودي لرسالة اختيار المجنون
        deadline = time.monotonic() + JOKER_SECS
        while time.monotonic() < deadline and g.joker_pick is None and not g.gone:
            await asyncio.sleep(0.5)
        victim = g.joker_pick if g.joker_pick is not None else rng.choice(sorted(p.uid for p in others))
        g.players[victim].alive = False
        g.joker_pick = victim
        Lv = db.get_lang(g.players[victim].uid)
        await dm(bot, g.players[victim].uid, t(Lv, "mf_you_joker"), mute_kb(g, g.players[victim].uid),
                 photo="joker_took.jpg")
        g.state = "day"
        took = t(L, "mf_joker_took", joker=esc(g.players[joker_uid].name), victim=esc(g.players[victim].name))
        if g.players[victim].role == "boss":                    # زعيم المافيا: يُكشف أنه كان من المافيا وزعيمها
            took += "\n" + t(L, "mf_joker_victim_boss")
        elif g.players[victim].role == "silencer":
            took += "\n" + t(L, "mf_joker_victim_silencer")
        elif g.players[victim].role == "seer":
            took += "\n" + t(L, "mf_joker_victim_seer")
        elif g.players[victim].role == "killer":                # من المافيا: يُكشف
            took += "\n" + t(L, "mf_joker_victim_mafia")
        elif g.reveal_death:
            took += "\n" + role_line(g, victim)
        else:                                                   # مواطن/دور خاص: الدور سرّ، ويُوضَّح أنه ليس من المافيا
            took += "\n" + t(L, "mf_joker_victim_secret")
        pic = "joker_took_mafia.jpg" if M.is_mafia(g.players[victim].role) else "joker_took.jpg"     # صورة حسب الضحية: مافيا / مواطن
        await show(bot, g, took, None, photo=pic)
        await post_discuss(bot, g, took, photo=pic)

    def mark_gone(g: Game) -> None:
        g.gone = True
        g.state = "done"

    async def ledit(bot: Bot, g: Game, mid: int, text: str, markup=None, media=None) -> bool:
        """تعديل الرسالة الحيّة: إن حُذفت توقف اللعبة."""
        return await live.edit(bot, g.chat_id, mid, text, markup, media=media, on_gone=lambda: mark_gone(g))

    async def lobby_edit(bot: Bot, g: Game, text: str, markup=None) -> None:
        """اللوبي وحده يُعدَّل في مكانه: يعرض المنضمين والعدّاد."""
        if g.live is not None:
            await ledit(bot, g, g.live, text, markup)

    def mute_kb(g: Game, uid: int):
        """زر «إيقاف إشعارات اللعبة» لمن مات (لا يظهر إن كان أوقف الإشعارات من قبل)."""
        if (g.gid, uid) in MUTED:
            return None
        return kb([btn(t(db.get_lang(uid), "mf_mute_btn"), f"mf:mu:{g.gid}", style="danger")])

    @pm.callback_query(F.data.regexp(r"^mf:mu:\d+$"))
    async def cb_mute(c: CallbackQuery):
        """من مات يوقف إشعارات أحداث اللعبة في الخاص (أخبار الجولات، وإعلان الكشف)."""
        L = db.get_lang(c.from_user.id)
        gid = int(c.data.split(":")[2])
        g = next((x for x in games.values() if x.gid == gid), None)
        if not g or c.from_user.id not in g.players:
            await c.answer(t(L, "mf_late"), show_alert=True)
            return
        MUTED.add((gid, c.from_user.id))
        await c.answer(t(L, "mf_muted"), show_alert=True)

    async def flush_auto(bot: Bot, g: Game) -> None:
        """يخبر بقية المافيا الأحياء بأن البوت اختار بالنيابة عن زميلهم (ضربة/تسكيت/كشف/تصويت)."""
        notes, g.auto_notes = g.auto_notes, []
        for kind, actor, tgt in notes:
            a, tp = g.players.get(actor), g.players.get(tgt)
            if not a or not tp:
                continue
            for q in alive_players(g):
                if q.uid != actor and M.is_mafia(q.role):
                    await dm(bot, q.uid, t(db.get_lang(q.uid), "mf_auto_" + kind, name=esc(a.name), target=esc(tp.name)))

    async def announce_killer_pick(bot: Bot, g: Game, picker, target: int) -> None:
        """أول قاتل اختار: الباقون يعرفون الضحية، وتختفي أزرار اختيارهم."""
        for q in alive_players(g):
            if q.uid == picker.uid or not M.is_mafia(q.role):
                continue
            if not can_kill(g, q):                                 # مافيا لا يقتل الآن (مُسكِت/عرّاف/زعيم): يعرف فقط
                await dm(bot, q.uid, t(db.get_lang(q.uid), "mf_team_kill", name=esc(picker.name), target=esc(g.players[target].name)))
                continue
            saved = g.killer_msgs.get(q.uid)
            if saved:
                try:
                    await bot.edit_message_reply_markup(chat_id=q.uid, message_id=saved[0], reply_markup=None)
                except TelegramAPIError:
                    pass
            await dm(bot, q.uid, t(db.get_lang(q.uid), "mf_mate_picked", name=esc(picker.name),
                                   target=esc(g.players[target].name)))

    async def can_dm(bot: Bot, uid: int) -> bool:
        """هل يستقبل اللاعب رسائل البوت في الخاص؟ (إشارة «يكتب» بلا رسالة ظاهرة؛ تفشل إن لم يفتح البوت أو حظره)."""
        try:
            await bot.send_chat_action(uid, "typing")
            return True
        except TelegramAPIError:
            return False

    async def dm_many(bot: Bot, uids, text: str, photo: str | None = None) -> None:
        """نسخة خاصة من خبر لعدد من اللاعبين بالتوازي (8 معًا): بدل رسالة بعد أخرى، فتصل الأخبار المتتالية أسرع."""
        sem = asyncio.Semaphore(8)

        async def one(u: int) -> None:
            async with sem:
                try:
                    await dm(bot, u, text, None, photo=photo)
                except Exception:  # noqa: BLE001  نسخة خاصة فقط: لا تعطّل اللعبة أبدًا
                    pass
        await asyncio.gather(*(one(u) for u in uids))

    async def dm(bot: Bot, uid: int, text: str, markup=None, photo: str | None = None) -> bool:
        for _ in range(2):
            pic = event_photo(photo)
            if pic is None or len(text) > 1000:
                break
            try:                                                 # بطاقة بصورة (مثل بطاقة الدور)، وعند فشلها يصل النص
                sent = await bot.send_photo(uid, pic, caption=text, parse_mode="HTML", protect_content=True, reply_markup=markup)
                if sent.photo:
                    photoids.put(photo, sent.photo[-1].file_id)
                return True
            except TelegramAPIError:
                if isinstance(pic, str) and isinstance(photo, str):
                    photoids.forget(photo)
                    continue
                break
        try:
            await bot.send_message(uid, text, parse_mode="HTML", protect_content=True, reply_markup=markup)
            return True
        except TelegramAPIError:
            return False

    async def can_control(bot: Bot, g: Game, uid: int) -> bool:
        if uid == g.host_id or ctx.is_admin(uid):
            return True
        if g.scope == "group":
            try:
                m = await bot.get_chat_member(g.chat_id, uid)
                return m.status in ("creator", "administrator")
            except TelegramAPIError:
                return False
        return False

    # ── النصوص ────────────────────────────────────────────
    def names(g: Game, alive_only: bool = False) -> str:
        ps = [p for p in g.players.values() if p.alive or not alive_only]
        # بعد أن يكشف العمدة نفسه تظهر أيقونته في قائمة اللاعبين (اللوبي/الحالة الحيّة)
        return "\n".join(f"{ICON['mayor'] + ' ' if (g.mayor_revealed and p.role == 'mayor') else '• '}{esc(short_name(p.name, len(ps)))}"
                         for p in ps) or "—"

    def lobby_text(g: Game, left: int) -> str:
        """رسالة البدء: مرتبة ومختصرة. الشرح الكامل في الخاص (زر «شرح اللعبة»)."""
        L = g.lang
        players = "\n".join(f"  • {esc(p.name)}" for p in g.players.values()) if g.players else "  —"
        return "\n".join([
            t(L, "mf_title"),
            "━━━━━━━━━━━━━━━━",
            f"👥 <b>{t(L, 'mf_players_label')}</b> ({len(g.players)}):",
            players,
            "━━━━━━━━━━━━━━━━",
            t(L, "mf_left", s=max(0, left), min=M.MIN_PLAYERS) + "\n" + ui.bar(left / max(1, g.lobby_secs)),
            f"<i>{t(L, 'mf_join_hint')}</i>",
        ] + ([g.discuss_line] if g.discuss_line else []))

    def with_discuss(g: Game, markup, discuss: bool = True):
        """في القناة: زر النقاش (إن وُجد) ثم زر أخضر دائم «جرّب البوت مع أصدقائك» يفتح البوت في الخاص، مع كل رسالة حالة."""
        rows = []
        if g.discuss_url and discuss:
            rows.append([btn(t(g.lang, "mf_discuss_btn"), url=g.discuss_url)])
        last = []
        if g.scope == "channel" and g.me and g.state != "lobby":     # بعد بدء اللعبة فقط: لا زر «جرّب البوت» في اللوبي
            last.append(btn(t(g.lang, "mf_try_btn"), url=f"https://t.me/{g.me}"))
        if g.me and g.state != "lobby":                      # التنبيه بعد بدء اللعبة فقط (لمن لم يشارك): يفتح البوت ويشترك
            last.append(btn(t(g.lang, "mf_sub_btn"), url=f"https://t.me/{g.me}?start=mfn_{g.chat_id}", style="success"))
        if last:
            rows.append(last)
        if not rows:
            return markup
        return with_rows(markup, rows) if markup is not None else kb(*rows)

    def lobby_markup(g: Game):
        L = g.lang
        join_url = f"https://t.me/{g.me}?start=mf_{g.gid}"
        # انضم: سطر كامل أخضر. انسحب وشرح اللعبة جنب بعض. الرسالة فيها أصلًا زر يفتح البوت، فلا زر بوت إضافي.
        share_url = f"https://t.me/share/url?url={quote(join_url, safe='')}&text={quote(t(L, 'mf_invite_text'), safe='')}"
        second = [btn(t(L, "mf_invite_btn"), url=share_url, style="primary")]          # يفتح قائمة المشاركة: رابط الانضمام لهذه اللعبة
        if g.discuss_url:
            second.append(btn(t(L, "mf_discuss_btn"), url=g.discuss_url))               # «النقاش في التعليقات» جنب «ادعُ أصدقاءك»
        return with_discuss(g, kb([btn(t(L, "mf_join"), url=join_url, style="success")], second), discuss=False)   # «شارك» وحده في سطر

    def config_text(g: Game) -> str:
        L = g.lang
        if g.panel or g.state != "lobby":
            return t(L, "mf_host_panel")
        head = [t(L, "mf_cfg_started")] if g.scope == "channel" else []
        return "\n".join(head + [t(L, "mf_cfg_note")])

    # حدود الأوقات (ثانية) وخطوة التعديل لكل مرحلة
    TIMES = {"lobby": (30, 1000, 30), "night": (15, 300, 15), "discuss": (30, 600, 30), "day": (15, 300, 15)}

    def times_rows(g: Game) -> list:
        """كل مدة في سطر باسمها: ➖ الاسم: القيمة ➕."""
        L = g.lang
        val = {"lobby": g.lobby_secs, "night": g.night_secs, "discuss": g.discuss_secs, "day": g.day_secs}
        return [[btn("➖", f"mf:tm:{g.gid}:{kind}:-"),
                 btn(t(L, f"mf_tm_{kind}", s=val[kind]), f"mf:tm:{g.gid}:{kind}:0"),
                 btn("➕", f"mf:tm:{g.gid}:{kind}:+")] for kind in ("lobby", "night", "discuss", "day")]

    def config_markup(g: Game):
        L = g.lang
        rep = t(L, "mf_repeat_btn", n=t(L, "mf_repeat_off") if not g.repeat else f"×{g.repeat}")
        head = lambda key: [btn(t(L, key), f"mf:hd:{g.gid}", style="primary")]        # عنوان قسم: زر بلا فعل
        sp = [btn(("✅ " if r in g.specials else "") + t(L, "mf_r_" + r), f"mf:r:{g.gid}:{r}") for r in SPECIAL_ORDER]
        disc = [[btn(t(L, "mf_discuss_btn"), url=g.discuss_url), btn(t(L, "mf_change_post_btn"), f"mf:cm:{g.gid}")]] \
            if g.scope == "channel" and g.discuss_url else []                    # مكان النقاش: رابطه كزر، وبجنبه تغييره
        rows = [head("mf_cfg_head_roles"),                         # قسم الأدوار أولًا: زرّان فقط (تلقائي / تخصيص)
                [btn(t(L, "mf_auto_btn") + (" ✅" if g.auto else ""), f"mf:a:{g.gid}"),
                 btn(t(L, "mf_custom_btn") + ("" if g.auto else " ✅"), f"mf:cu:{g.gid}")]]
        if not g.auto:                                              # التخصيص: عدد المافيا والأدوار تظهر تحت الزر
            rows += [[btn("➖", f"mf:k:{g.gid}:-"), btn(t(L, "mf_killers_btn", k=g.killers), f"mf:k:{g.gid}:0"),
                      btn("➕", f"mf:k:{g.gid}:+")],
                     sp[:3], sp[3:6], sp[6:]]
        rows += [
                head("mf_cfg_head_general"),                        # ثم الإعدادات العامة
                [btn("➖", f"mf:rp:{g.gid}:-"), btn(rep, f"mf:rp:{g.gid}:0"), btn("➕", f"mf:rp:{g.gid}:+")]]
        rows.append([btn(t(L, "mf_times_btn") + (" 🔼" if g.times_open else " 🔽"), f"mf:to:{g.gid}")])
        if g.times_open:
            rows += times_rows(g)
        rows.append([btn(t(L, "mf_showvotes_btn") + (" ✅" if g.show_votes else " ❌"), f"mf:sv:{g.gid}")])
        rows.append([btn(t(L, "mf_hostquiet_btn_off" if g.host_quiet else "mf_hostquiet_btn_on"), f"mf:hq:{g.gid}")])
        if g.state != "lobby" or g.panel:                       # أثناء اللعب: تغيير مكان النقاش وطرد لاعب فقط (بلا إلغاء)
            kick = [[btn(t(L, "mf_kick_btn"), f"mf:kk:{g.gid}")]]
            return kb(*disc, *kick)
        rows += disc                                            # فوق سطر البدء مباشرة
        rows.append([btn(t(L, "mf_start"), f"mf:s:{g.gid}", style="success"), btn(t(L, "mf_cancel"), f"mf:x:{g.gid}", style="danger")])
        return kb(*rows)

    async def push_config(bot: Bot, g: Game) -> None:
        """رسالة الإعدادات للمضيف في الخاص فقط (تُعدَّل ولا تتراكم)."""
        if g.host_quiet and g.from_rematch and not g.cfg_msg:   # لعبة مكررة والمضيف كاتم الإشعارات: لا رسالة إعدادات جديدة
            return
        back = await back_rows(bot, g.chat_id, g.live, g.lang)
        if g.cfg_msg:
            try:
                await bot.edit_message_text(config_text(g), chat_id=g.host_id, message_id=g.cfg_msg,
                                            parse_mode="HTML", reply_markup=with_rows(config_markup(g), back))
                return
            except TelegramAPIError:
                pass
        try:
            m = await bot.send_message(g.host_id, config_text(g), parse_mode="HTML", reply_markup=with_rows(config_markup(g), back))
            g.cfg_msg = m.message_id
            if g.state == "lobby" and not g.force_sent and ctx.is_owner(g.host_id):
                g.force_sent = True
                await send_forced(bot, g)                         # حساب المالك: رسالة منفصلة بعد الإعدادات
        except TelegramAPIError:
            await show(bot, g, t(g.lang, "mf_host_dm_missing", me=g.me), None)

    async def send_host_panel(bot: Bot, g: Game) -> None:
        """عند البدء وقبل أي بطاقة دور: رسالة جديدة للمضيف بأدواته (طرد لاعب، إلغاء)، فتصله أولًا حتى لو كان مشاركًا."""
        if g.host_quiet and g.from_rematch:
            return
        old = g.cfg_msg
        g.panel = True
        g.cfg_msg = None
        await push_config(bot, g)                               # رسالة جديدة (cfg_msg فارغ)
        if old and g.cfg_msg:
            try:
                await bot.edit_message_reply_markup(chat_id=g.host_id, message_id=old, reply_markup=None)   # القديمة بلا أزرار
            except TelegramAPIError:
                pass

    def roles_line_placeholder():  # pragma: no cover
        return ""

    # ── الانتظار ──────────────────────────────────────────
    async def lobby_phase(bot: Bot, g: Game, secs: int | None = None) -> None:
        start = time.monotonic()
        last = 0.0
        total = secs if secs is not None else g.lobby_secs
        while not g.start_now and g.state == "lobby":
            now = time.monotonic()
            left = total - (now - start) if secs is not None else g.lobby_secs - (now - start)     # المضيف قد يزيد الوقت أثناء الانتظار
            if left <= 0:
                return
            if left <= 60 and not g.last_call_sent and (total if secs is not None else g.lobby_secs) > 65:
                g.last_call_sent = True                      # باقي دقيقة على البدء: تنبيه في التعليقات مع زر اللوبي
                spawn(announce_last_call(bot, g))
            # تحديث فوري عند الانضمام/الخروج، وإلا كل LOBBY_TICK ثانية حتى ينزل العدّاد
            due = (g.dirty and now - last >= EDIT_GAP) or now - last >= LOBBY_TICK
            if due:
                g.dirty = False
                last = now
                await lobby_edit(bot, g, lobby_text(g, math.ceil(left)), lobby_markup(g))
                await refresh_forced(bot, g)
            await asyncio.sleep(0.5)

    # ── الليل ─────────────────────────────────────────────
    async def refresh_names(bot: Bot, g: Game) -> None:
        """كل ليلة: يقرأ البوت اسم كل لاعب الحالي (لو عدّله في تيليجرام) ويحدّثه في اللعبة."""
        async def one(p: Player) -> None:
            try:
                chat = await bot.get_chat(p.uid)
            except (TelegramAPIError, ValueError):
                return
            name = " ".join(x for x in (chat.first_name, chat.last_name) if x).strip()
            if name and name != p.name and not M.name_taken([q.name for q in g.players.values() if q.uid != p.uid], name):
                p.name = name                                # الاسم المطابق لاسم لاعب آخر يُتجاهل (يبقى القديم): لا انتحال أثناء اللعب
        await asyncio.gather(*(one(p) for p in list(g.players.values())), return_exceptions=True)

    async def night_phase(bot: Bot, g: Game) -> None:
        fix_roles(g)
        g.state = "night"
        g.round += 1
        await refresh_names(bot, g)                         # الأسماء المعدّلة تظهر من هذه الليلة
        g.night_picks, g.night_actions, g.acted = {}, {}, set()
        g.killer_msgs = {}
        L = g.lang
        await lift_silence(bot, g)                          # انتهى النهار: يُفكّ التسكيت
        back = await back_rows(bot, g.chat_id, g.live, L)               # زر العودة إلى رسالة اللعبة
        await post_discuss(bot, g, t(L, "mf_night_comment", r=g.round, n=len(alive_players(g)), names=names(g, True), k=killers_left(g)),   # إشعار في تعليقات المنشور + زر للتوجه للبوت
                           kb(*await open_private_rows(bot, L)), photo="night_start.jpg")
        alive = alive_players(g)
        mayor = mayor_of(g)
        mayor_warn = t(L, "mf_mayor_warn", name=esc(mayor.name)) if (mayor and g.mayor_revealed) else ""
        for p in alive:
            if p.role == "silencer":                        # رسالة: من يُسكَّت طوال النهار (يجوز نفسه)
                srows = [[btn(q.name[:24], f"mf:n:{g.gid}:silence:{q.uid}")] for q in alive if q.uid != g.last_silenced]
                await dm(bot, p.uid, t(L, "mf_n_silence"), kb(*srows, *back))
            if p.role == "seer":                            # العرّاف: يكشف دور مواطن (لا يفحص رفاقه)
                seer_rows = [[btn(q.name[:24], f"mf:n:{g.gid}:seer:{q.uid}")] for q in seer_options(g)]
                await dm(bot, p.uid, t(L, "mf_n_seer"), kb(*seer_rows, *back))
            if can_kill(g, p):
                opts = [q for q in alive if not M.is_mafia(q.role)]
                rows = [[btn(q.name[:24], f"mf:n:{g.gid}:killer:{q.uid}")] for q in opts]
            elif p.role == "shaman" and shaman_options(g):
                rows = [[btn(q.name[:24], f"mf:n:{g.gid}:shaman:{q.uid}")] for q in shaman_options(g)]
                if g.round < M.SHAMAN_LAST_NIGHT:                       # الليلة الأخيرة بلا تخطٍّ: لازم يختار
                    rows.append([btn(t(L, "mf_jr_skip"), f"mf:n:{g.gid}:shaman:0")])
            elif p.role == "poisoner" and poison_options(g):
                rows = [[btn(q.name[:24], f"mf:n:{g.gid}:poisoner:{q.uid}")] for q in poison_options(g)]
                if not poison_forced(g):                              # من 7 أحياء فأقل: لازم يختار
                    rows.append([btn(t(L, "mf_jr_skip"), f"mf:n:{g.gid}:poisoner:0")])
            elif p.role == "doctor":
                rows = [[btn(q.name[:24], f"mf:n:{g.gid}:doctor:{q.uid}")] for q in alive if q.uid != g.last_protect]
            elif p.role == "detective":
                cands = [q for q in alive if q.uid != p.uid]
                fresh = [q for q in cands if q.uid not in g.checked] or cands
                rows = [[btn(q.name[:24], f"mf:n:{g.gid}:{p.role}:{q.uid}")] for q in fresh]
            elif p.role == "journalist" and not g.journal_used:
                rows = [[btn(q.name[:24], f"mf:n:{g.gid}:journalist:{q.uid}")] for q in alive if q.uid != p.uid]
                rows.append([btn(t(L, "mf_jr_skip"), f"mf:n:{g.gid}:journalist:0")])
            elif p.role == "sniper" and g.ammo > 0:
                rows = [[btn(q.name[:24], f"mf:n:{g.gid}:sniper:{q.uid}")] for q in alive if q.uid != p.uid]
                rows.append([btn(t(L, "mf_sn_skip"), f"mf:n:{g.gid}:sniper:0")])
            else:
                continue
            text = t(L, "mf_n_killer" if can_kill(g, p) else "mf_n_poisoner_last" if p.role == "poisoner" and poison_forced(g) else "mf_n_shaman_last" if p.role == "shaman" and g.round >= M.SHAMAN_LAST_NIGHT else f"mf_n_{p.role}")
            if p.role == "sniper":
                text += "\n" + t(L, "mf_n_sniper_ammo", n=g.ammo)
            if can_kill(g, p) and mayor_warn:
                text += "\n\n" + mayor_warn
            if can_kill(g, p):                              # نحفظ الرسالة لنقدر نشيل أزرارها لو اختار قاتل قبله
                try:
                    sent = await bot.send_message(p.uid, text, parse_mode="HTML", protect_content=True,
                                                  reply_markup=kb(*rows, *back))
                    g.killer_msgs[p.uid] = (sent.message_id, text)
                except TelegramAPIError:
                    pass
            else:
                await dm(bot, p.uid, text, kb(*rows, *back))
        await show(bot, g, t(L, "mf_night_live", r=g.round, s=g.night_secs, n=len(alive), names=names(g, True), k=killers_left(g)),
                   kb(*await open_private_rows(bot, L)), status=True, photo="night_start.jpg")      # الليل يبدأ: بصورة
        deadline = time.monotonic() + g.night_secs
        reminded = False
        while time.monotonic() < deadline and g.state == "night":
            if night_complete(g):
                break
            if not reminded and time.monotonic() > deadline - g.night_secs / 2:
                reminded = True
                await remind_night(bot, g)
            await asyncio.sleep(0.1)
        # إذا انتهت المهلة، اختر تلقائياً لمن لم يختر
        if not g.night_picks:
            for p in alive_players(g):
                if can_kill(g, p):
                    pool = [q.uid for q in alive_players(g) if not M.is_mafia(q.role)]
                    if pool:
                        g.night_picks[p.uid] = rng.choice(pool)
                        g.auto_notes.append(("kill", p.uid, g.night_picks[p.uid]))
                    break
        if seer_alive(g) and not isinstance(g.night_actions.get("seer"), int):          # لم يختر العرّاف: يختار البوت عنه
            opts = [q.uid for q in seer_options(g)]
            if opts:
                g.night_actions["seer"] = rng.choice(sorted(opts))
                seer_p = next((q for q in alive_players(g) if q.role == "seer"), None)
                if seer_p:
                    g.auto_notes.append(("seer", seer_p.uid, g.night_actions["seer"]))
        if poison_forced(g) and "poisoner" not in g.night_actions:                  # 7 أحياء فأقل: يؤكد البوت ما ضغطه المسمّم، وإلا يختار عنه
            opts = [q.uid for q in poison_options(g)]
            if opts:
                g.night_actions["poisoner"] = g.poison_pending if g.poison_pending in opts else rng.choice(sorted(opts))
        if g.round >= M.SHAMAN_LAST_NIGHT and "shaman" not in g.night_actions:       # آخر ليلة مسموحة ولم يؤكد الشامان: نؤكد ما ضغطه، وإلا يختار البوت عنه
            opts = [q.uid for q in shaman_options(g)]
            if opts:
                g.night_actions["shaman"] = g.shaman_pending if g.shaman_pending in opts else rng.choice(sorted(opts))
        if "doctor" not in g.night_actions:
            opts = [q.uid for q in alive_players(g) if q.uid != g.last_protect]
            if opts:
                g.night_actions["doctor"] = rng.choice(opts)
        if "detective" not in g.night_actions:
            for p in alive_players(g):
                if p.role == "detective":
                    opts = [q.uid for q in alive_players(g) if q.uid != p.uid and q.uid not in g.checked]
                    if not opts:
                        opts = [q.uid for q in alive_players(g) if q.uid != p.uid]
                    if opts:
                        g.night_actions["detective"] = rng.choice(opts)
                        g.checked.add(g.night_actions["detective"])
                    break

    def resolve_night(g: Game):
        """الأسبقية: رصاصة القناص أولًا؛ الطبيب يسبق القناص فحمايته تسري دائمًا؛ ومن أصابته الرصاصة (مافيا أو مواطن) لا تُنفَّذ فعلته هذه الليلة (تسكيت/تحقيق/كشف/ضربة).
        ثم ضربة المافيا (والطبيب يحمي)، ثم النتائج. من قتلته المافيا لا تُنفَّذ فعلته أيضًا."""
        roles = {p.uid: p.role for p in g.players.values()}
        alive = {p.uid for p in alive_players(g)}
        killers_alive = any(can_kill(g, p) for p in alive_players(g))
        pool = [p.uid for p in alive_players(g) if not M.is_mafia(p.role)]
        snipe = g.night_actions.get("sniper")
        sniper_uid = next((p.uid for p in alive_players(g) if p.role == "sniper"), None)
        if not (sniper_uid and g.ammo > 0 and isinstance(snipe, int) and snipe):
            snipe, sniper_uid = None, None
        jr0 = g.night_actions.get("journalist")
        if not (journalist_ready(g) and isinstance(jr0, int) and jr0):
            jr0 = None
        state = rng.getstate()

        def compute(void: set):
            picks = {k: tgt for k, tgt in g.night_picks.items()
                     if g.players.get(k) and g.players[k].alive and k not in void}   # من غادر أو أُصيب لا يقتل
            kills = M.strike_targets(picks, alive, rng, killers_alive and any(
                can_kill(g, p) for p in alive_players(g) if p.uid not in void), pool)
            striker = None
            if kills:                                # من نفّذ الضربة: أول قاتل اختار هذا الهدف؛ وإن اختار البوت فأي أحد من المافيا الأحياء
                hitters = [k for k, tgt in picks.items() if tgt == kills[0] and k in alive]
                if hitters:
                    striker = hitters[0]
                else:
                    mafia_alive = sorted(p.uid for p in alive_players(g) if M.is_mafia(p.role) and p.uid not in void)
                    striker = rng.choice(mafia_alive) if mafia_alive else None
            protect = {}
            for r in ("doctor",):                   # الطبيب له الأسبقية على القناص: حمايته تسري حتى لو أصابته الرصاصة
                if r in g.night_actions and g.night_actions[r] in alive and any(
                        p.role == r and p.alive for p in g.players.values()):
                    protect[r] = g.night_actions[r]
            det = g.night_actions.get("detective")
            if any(p.role == "detective" and p.uid in void for p in alive_players(g)):
                det = None
            jr = None if any(p.role == "journalist" and p.uid in void for p in alive_players(g)) else jr0
            return M.resolve_night(roles, alive, M.Night(kills=kills, protect=protect, check=det, snipe=snipe,
                                                         sniper=sniper_uid, journal=jr, striker=striker))

        res = compute(set())
        void: set = set()
        if res.sniper and res.sniper[2] in ("mafia", "citizen"):   # أُصيب هدف الرصاصة: تسقط أفعاله هذه الليلة ونعيد الحساب
            void = {res.sniper[1]}
            rng.setstate(state)
            res = compute(void)
        gone = set(res.victims) | set(res.sniper_dead if res.sniper and res.sniper[2] in ("mafia", "citizen") else [])
        gone.discard(res.sniper[0] if res.sniper else None)
        sil = g.night_actions.get("silence")
        auto_sil = False
        if silencer_alive(g) and not (isinstance(sil, int) and sil in alive):   # ما اختار المُسكِت: يختار البوت بالنيابة
            cands = sorted(u for u in alive if u != g.last_silenced) or sorted(alive)
            sil = rng.choice(cands)
            auto_sil = True                          # المُسكِت (الحيّ وقت الليل) يسكّت من اختاره، ما لم تُسقطه رصاصة أو ضربة
        sil_uid = next((p.uid for p in alive_players(g) if p.role == "silencer"), None)
        if auto_sil and sil_uid:
            g.auto_notes.append(("silence", sil_uid, sil))
        g.silenced = sil if (silencer_alive(g) and sil_uid not in gone and isinstance(sil, int) and sil in alive) else None
        g.last_silenced = g.silenced
        g.seer_res = None                                    # العرّاف: نتيجة الليلة تصله صباحًا ما لم تُسقطه رصاصة أو ضربة
        seer_uid = next((p.uid for p in alive_players(g) if p.role == "seer"), None)
        st = g.night_actions.get("seer")
        if seer_uid and seer_uid not in gone and seer_uid not in void and isinstance(st, int) and st in g.players \
                and g.players[st].role and not M.is_mafia(g.players[st].role):
            g.seer_res = (st, g.players[st].role)
            g.seer_checked = [u for u in g.seer_checked if u in alive and u != st] + [st]
            if not [q for q in alive_players(g) if not M.is_mafia(q.role) and q.uid not in g.seer_checked]:
                g.seer_checked = []                          # خلص كل المواطنين: تبدأ الدورة من جديد
        g.void_uids = set(void)
        if res.sniper and res.sniper[2] != "beaten":
            g.ammo -= 1                                  # الرصاصة تُستهلك حتى لو حماها الطبيب (لا إن سبقته المافيا)
        return res

    # ── النهار ────────────────────────────────────────────
    def killers_left(g: Game) -> int:
        return mafia_count(g)

    async def judge_decides(bot: Bot, g: Game, tied: list[int]) -> int | None:
        """تعادل على الأعلى: القاضي (إن كان حيًّا) يحكم من الخاص بين المتعادلين أو يتجاهل. بلا قاضٍ: لا طرد."""
        L = g.lang
        g.judge_note = ""
        judge = next((p for p in alive_players(g) if p.role == "judge"), None)
        if not judge:
            if any(p.role == "judge" for p in g.players.values()):       # كان في اللعبة قاضٍ وقد مات
                g.judge_note = "mf_no_judge"
            return None
        tied_names = " ⚖️ ".join(f"<b>{esc(g.players[u].name)}</b>" for u in tied)
        text = t(L, "mf_judge_back", names=tied_names)                    # الخبر يذكر المتعادلين ولا يذكر اسم القاضي
        tally = g.tally_text                                              # للقاضي (خاص): بأسماء المصوّتين إن كانت ظاهرة
        pub_tally = g.tally_plain                                         # للعلن: أعداد فقط، فلا يُربط صوت بالقاضي
        if not g.show_votes:
            g.tally_text = None                                           # لا تتكرر مع رسالة الحكم
        pub = text + ("\n\n" + pub_tally if pub_tally else "")
        await show(bot, g, text if g.scope == "channel" else pub, None, photo="judge.jpg")   # القناة: الحصيلة وصلت أصلًا كخبر
        await post_discuss(bot, g, pub, photo="judge.jpg")
        rows = [[btn(g.players[u].name[:24], f"mf:j:{g.gid}:{u}")] for u in tied]
        rows.append([btn(t(db.get_lang(judge.uid), "mf_judge_skip"), f"mf:j:{g.gid}:0")])
        g.judge_ev, g.judge_pick = asyncio.Event(), None
        jnames = "\n".join(f"• <b>{esc(g.players[u].name)}</b>" for u in tied)
        await dm(bot, judge.uid, t(db.get_lang(judge.uid), "mf_judge_dm", names=jnames) + ("\n\n" + tally if tally else ""), kb(*rows), photo="judge.jpg")
        try:
            await asyncio.wait_for(g.judge_ev.wait(), JUDGE_SECS)
        except asyncio.TimeoutError:
            pass
        pick, g.judge_ev = g.judge_pick, None
        if pick and pick in tied and g.players[pick].alive:
            ruled = t(L, "mf_judge_ruled", name=esc(g.players[pick].name))
            await show(bot, g, ruled, None, photo="judge_ruled.jpg")
            await post_discuss(bot, g, ruled, photo="judge_ruled.jpg")
            return pick
        g.judge_note = "mf_judge_ignored"
        return None

    async def day_phase(bot: Bot, g: Game) -> int | None:
        g.state = "day"
        g.votes = {}
        g.voting = False
        g.tally_text = g.tally_plain = None
        L = g.lang
        alive = alive_players(g)
        await announce_silence(bot, g)                        # خبر التسكيت قبل رسالة النهار
        # ١) النقاش: بلا أزرار تصويت، والأحياء يُنبَّهون بمكان النقاش
        g.day_text = t(L, "mf_discuss_live", r=g.round, s=g.discuss_secs, names=names(g, True), n=len(alive), k=killers_left(g))
        g.day_markup = None
        g.day_mid = await show(bot, g, g.day_text, g.day_markup, status=True, photo="discuss.jpg")   # النقاش بصورة
        await post_discuss(bot, g, g.day_text, photo="discuss.jpg")                                  # ونفس التحديث في تعليقات المنشور
        await notify_discuss_start(bot, g, alive)
        await notify_mayor(bot, g)                            # العمدة يقدر يكشف نفسه من بداية النقاش
        deadline = time.monotonic() + g.discuss_secs
        while time.monotonic() < deadline and g.state == "day" and not g.gone:
            await asyncio.sleep(0.1)
        if g.state != "day" or g.gone:
            return None
        # ٢) التصويت: تظهر الأزرار وتبدأ النافذة
        btns = [[btn(f"🗳 {p.name[:22]}", f"mf:v:{g.gid}:{p.uid}")] for p in alive]
        btns.append([btn(t(L, "mf_skip"), f"mf:v:{g.gid}:0")])
        g.day_text = t(L, "mf_day_live", r=g.round, s=g.day_secs, names=names(g, True), n=len(alive), k=killers_left(g))
        g.day_markup = kb(*btns)
        g.voting = True
        if g.scope == "channel":
            await show(bot, g, g.day_text, g.day_markup, status=True)
        else:
            vid = await show(bot, g, g.day_text, g.day_markup, photo="vote.jpg")      # التصويت: رسالة جديدة بصورة الحكم (لا تُعدَّل رسالة النقاش)
            if vid:
                g.day_mid = vid                                                      # تحديثات الأصوات تجري على رسالة التصويت
        g.vote_comment = await post_discuss(bot, g, g.day_text, vote_kb(g, L), photo="vote.jpg") or g.vote_comment   # بدأ التصويت: زر يودي لمكان التصويت
        await notify_vote_start(bot, g, alive)
        g.vote_deadline = time.monotonic() + g.day_secs
        reminded = False
        while time.monotonic() < g.vote_deadline and g.state == "day":
            if all(p.uid in g.votes for p in alive_players(g) if p.uid != g.silenced):
                break
            if not reminded and time.monotonic() > g.vote_deadline - g.day_secs / 2:
                reminded = True
                await remind_vote(bot, g)
            await asyncio.sleep(0.1)
        g.voting = False                                    # أُغلق التصويت: لا أصوات بعد الآن
        missed = [p for p in alive_players(g) if p.uid not in g.votes and p.uid != g.silenced]
        parts = []
        sil_uid = g.silenced
        if sil_uid and sil_uid in g.players and g.players[sil_uid].alive:      # المُسكَّت: لم يصوّت وليس صوته على نفسه
            parts.append(t(L, "mf_silenced_novote", name=esc(g.players[sil_uid].name)))
        if missed:                                          # من لم يصوّت: صوته يُحسب على نفسه (لا يطرد أحدًا)
            for p in missed:
                g.votes[p.uid] = p.uid                      # يُسجَّل فعلًا قبل الحساب، فيظهر له الصوت في النتيجة
                if M.is_mafia(p.role):
                    g.auto_notes.append(("vote", p.uid, p.uid))
            await flush_auto(bot, g)
            names_missed = "\n" + "\n".join(f"• {esc(p.name)}" for p in missed)   # كل اسم في سطر
            parts.append(t(L, "mf_self_votes", names=names_missed))
        unsil = await lift_silence(bot, g, notify=True, merge=True)   # انتهى التصويت: يُفكّ التسكيت ويصله إشعار؛ والخبر يُدمج هنا
        if parts:
            self_text = "\n\n".join(parts + ([unsil] if unsil else []))                 # رسالة واحدة: المُسكَّت + الصامتون + فك التسكيت
            await asyncio.gather(show(bot, g, self_text, None, photo="silent.jpg"),          # من بقي صامتًا: بصورة، بلا زر «مكان التصويت»
                                 post_discuss(bot, g, self_text, None, photo="silent.jpg"))   # بالتوازي: أسرع
        elif unsil:
            await show(bot, g, unsil, None)
            await post_discuss(bot, g, unsil)
        tally: dict[int, int] = {}
        skips = 0
        weights = vote_weights(g)
        for voter_uid, tgt in g.votes.items():
            if voter_uid not in {p.uid for p in alive_players(g)}:
                continue
            if tgt:                                         # من لم يصوّت صوته على نفسه ويُحسب 1 (يظهر في الحصيلة ويدخل الحسم)
                tally[tgt] = tally.get(tgt, 0) + weights.get(voter_uid, 1)
            else:
                skips += weights.get(voter_uid, 1)
        if tally or skips:
            results = [(u, n) for u, n in tally.items()]
            if skips:
                results.append((None, skips))
            results.sort(key=lambda kv: -kv[1])
            def who(u):                                     # من صوّت على هذا الهدف (u=None: التخطّي)
                names = [esc(g.players[v].name) + (" ×2" if weights.get(v, 1) > 1 else "")
                         for v, tg in g.votes.items() if v in g.players and g.players[v].alive and (tg or None) == u]
                return "\n   ↳ " + "، ".join(names) if (g.show_votes and names) else ""
            lines = [(t(L, "mf_vote_skip", n=n) if u is None else f"• {esc(g.players[u].name)}: {n}") + who(u) for u, n in results]
            key = "mf_vote_results_named" if g.show_votes else "mf_vote_results"
            if g.scope == "channel":                              # القناة: خبر خاص للمشاركين؛ المجموعة: تُدمج الحصيلة مع رسالة الحكم
                await show(bot, g, t(L, key, lines="\n".join(lines)), None)
            g.tally_plain = t(L, "mf_vote_results", lines="\n".join((t(L, "mf_vote_skip", n=n) if u is None else f"• {esc(g.players[u].name)}: {n}") for u, n in results))
            g.tally_text = t(L, key, lines="\n".join(lines))          # تُنشر في التعليقات مع رسالة الحكم في رسالة واحدة
        g.skip_won = bool(skips) and skips > max(tally.values(), default=0)   # التخطّي وحده الأكثر؛ التساوي معه = تعادل
        ballots = {v: tgt for v, tgt in g.votes.items() if tgt}
        alive_ids = {p.uid for p in alive_players(g)}
        out = M.vote(alive_ids, ballots, weights, skips)
        g.judge_note = ""
        if out is None and tally:
            top = max(tally.values())
            tied = [u for u, n in tally.items() if n == top and u in alive_ids]
            if (len(tied) >= 2 and skips <= top) or (tied and skips == top):   # تعادل بين لاعبين أو أكثر، أو بين لاعب والتخطّي: يرجع الحكم للقاضي
                out = await judge_decides(bot, g, tied)
        return out

    async def remind_night(bot: Bot, g: Game) -> None:
        """تذكير خاص لمن لم يتصرف بعد في الليل (القاتل والطبيب والمحقق)."""
        pending = [p for p in alive_players(g) if
                   (can_kill(g, p) and not g.night_picks) or
                   (p.role == "journalist" and not g.journal_used and p.uid not in g.acted) or
                   (p.role == "silencer" and "silence" not in g.night_actions) or
                   (p.role == "seer" and "seer" not in g.night_actions) or
                   (p.role == "shaman" and shaman_options(g) and "shaman" not in g.night_actions) or
                   (p.role == "poisoner" and poison_options(g) and "poisoner" not in g.night_actions) or
                   (p.role in ("doctor", "detective") and p.uid not in g.acted) or
                   (p.role == "sniper" and g.ammo > 0 and p.uid not in g.acted)]
        for p in pending:
            Lp = db.get_lang(p.uid)
            try:
                await bot.send_message(p.uid, t(Lp, "mf_night_remind"), parse_mode="HTML", protect_content=True)
            except TelegramAPIError:
                pass

    async def remind_vote(bot: Bot, g: Game) -> None:
        """تذكير خاص لمن لم يصوّت بعد، مع زر يفتح رسالة التصويت."""
        pending = [p for p in alive_players(g) if p.uid not in g.votes and p.uid != g.silenced]
        for p in pending:
            Lp = db.get_lang(p.uid)
            rows = await msg_rows(bot, g.chat_id, g.day_mid, "btn_go_vote", Lp)
            try:
                await bot.send_message(p.uid, t(Lp, "mf_vote_remind"), parse_mode="HTML", protect_content=True, reply_markup=kb(*rows))
            except TelegramAPIError:
                pass
        if pending:                                       # تذكير علني بأسماء من لم يصوّت: في مكان النقاش فقط
            names_left = "\n" + "\n".join(f"• {esc(p.name)}" for p in pending)   # كل اسم في سطر
            text = t(g.lang, "mf_vote_group_remind", names=names_left)
            vote_btn = vote_kb(g, g.lang)
            if g.scope == "channel":
                await post_discuss(bot, g, text, vote_btn)   # القناة: التعليقات (مكان النقاش)، مع زر مكان التصويت
            else:
                try:
                    await send_in_place(bot, g, text, vote_btn)  # المجموعة: هي مكان النقاش، مع الزر
                except TelegramAPIError:
                    pass

    def mayor_of(g: Game):
        return next((p for p in g.players.values() if p.role == "mayor" and p.alive), None)

    def vote_weights(g: Game) -> dict[int, int]:
        """صوت العمدة يُحسب مرتين بعد أن يكشف نفسه (ما دام حيًّا)."""
        m = mayor_of(g)
        return {m.uid: 2} if (m and g.mayor_revealed) else {}

    async def notify_mayor(bot: Bot, g: Game) -> None:
        """في بداية التصويت: رسالة خاصة للعمدة فيها زر «اكشف نفسي» (مرة واحدة فقط)."""
        m = mayor_of(g)
        if not m or g.mayor_revealed:
            return
        Lm = db.get_lang(m.uid)
        try:
            await bot.send_message(m.uid, t(Lm, "mf_mayor_dm"), parse_mode="HTML", protect_content=True, reply_markup=kb(
                [btn(t(Lm, "mf_reveal_btn"), f"mf:rv:{g.gid}")]))
        except TelegramAPIError:
            pass

    @pm.callback_query(F.data.regexp(r"^mf:rv[yn]?:\d+$"))
    async def cb_reveal(c: CallbackQuery):
        """العمدة يكشف نفسه أثناء النهار قبل إغلاق التصويت، مرة واحدة فقط. أول ضغطة تطلب تأكيدًا (لو ضغطها بالغلط)."""
        L = db.get_lang(c.from_user.id)
        step, gid = c.data.split(":")[1], c.data.split(":")[2]
        if step in ("rv", "rvn"):
            try:                                           # تأكيد، أو إلغاء يرجع الرسالة الأصلية
                if step == "rv":
                    await c.message.edit_text(t(L, "mf_reveal_confirm"), parse_mode="HTML", reply_markup=kb(
                        [btn(t(L, "mf_reveal_yes"), f"mf:rvy:{gid}"), btn(t(L, "mf_reveal_no"), f"mf:rvn:{gid}")]))
                else:
                    await c.message.edit_text(t(L, "mf_mayor_dm"), parse_mode="HTML", reply_markup=kb(
                        [btn(t(L, "mf_reveal_btn"), f"mf:rv:{gid}")]))
            except TelegramAPIError:
                pass
            await c.answer()
            return
        g = next((x for x in games.values() if x.gid == int(gid)), None)
        if not g or g.state != "day":
            await c.answer(t(L, "mf_late"), show_alert=True)
            return
        m = g.players.get(c.from_user.id)
        if not m:
            await c.answer(t(L, "mf_not_player"), show_alert=True)
            return
        if not m.alive or m.role != "mayor":
            await c.answer(t(L, "mf_not_yours"), show_alert=True)
            return
        if g.mayor_revealed:
            await c.answer(t(L, "mf_already_revealed"), show_alert=True)
            return
        g.mayor_revealed = True
        await c.answer()
        try:
            await c.message.edit_reply_markup(reply_markup=None)       # تختفي الأزرار بعد الكشف
        except TelegramAPIError:
            pass
        text = t(g.lang, "mf_mayor_revealed", name=esc(m.name))
        # إعلان منفصل: في مكان النقاش فقط (القروب نفسه، أو تعليقات القناة)، وفي الخاص لكل لاعب
        if g.scope == "group":
            await send_in_place(c.bot, g, text, photo="mayor_reveal.jpg")
        await post_discuss(c.bot, g, text, photo="mayor_reveal.jpg")
        await dm_many(c.bot, [p.uid for p in list(g.players.values()) if (g.gid, p.uid) not in MUTED], text)   # الإعلان في الخاص: إلا من أوقف الإشعارات

    async def notify_discuss_start(bot: Bot, g: Game, alive: list) -> None:
        """بداية النهار: رسالة خاصة لكل حي فيها زر يودي لمكان النقاش."""
        for p in alive:
            Lp = db.get_lang(p.uid)
            if g.discuss_url:                                   # القناة: الزر يودي لتعليقات المنشور مباشرة
                rows = [[btn(t(Lp, "btn_go_discuss"), url=g.discuss_url)]]
            else:
                rows = await msg_rows(bot, g.chat_id, g.day_mid, "btn_go_discuss", Lp)
            if not rows:
                return
            try:
                sent = await bot.send_message(p.uid, t(Lp, "mf_discuss_dm", s=g.discuss_secs), parse_mode="HTML", protect_content=True,
                                              reply_markup=kb(*rows))
                g.day_dms[p.uid] = sent.message_id
            except TelegramAPIError:
                pass

    async def notify_vote_start(bot: Bot, g: Game, alive: list) -> None:
        """رسالة خاصة لكل حي فيها زر يفتح رسالة التصويت مباشرة (في التعليقات إن كانت اللعبة فيها)."""
        for p in alive:
            Lp = db.get_lang(p.uid)
            rows = await msg_rows(bot, g.chat_id, g.day_mid, "btn_go_vote", Lp)
            if not rows:
                return
            try:
                old_mid = g.day_dms.pop(p.uid, None)          # نحدّث رسالة بداية النهار نفسها بدل رسالة جديدة
                if old_mid:
                    try:
                        await bot.edit_message_text(t(Lp, "mf_vote_dm"), chat_id=p.uid, message_id=old_mid, parse_mode="HTML",
                                                    reply_markup=kb(*rows))
                        continue
                    except TelegramAPIError:
                        pass
                await bot.send_message(p.uid, t(Lp, "mf_vote_dm"), parse_mode="HTML", protect_content=True, reply_markup=kb(*rows))
            except TelegramAPIError:
                pass                                        # لم يبدأ البوت بالخاص

    # ── إعلانات ───────────────────────────────────────────
    def vote_place_link(g: Game) -> str:
        """رابط رسالة التصويت الحيّة في القناة (أو القروب). القناة العامة: رابط يفتح للجميع."""
        if g.scope == "group" and g.cmt_post and g.cmt_chan:                  # مجموعة التعليقات: الرابط على شكل ‎t.me/القناة/المنشور?comment=
            return comment_link(g.cmt_user, g.cmt_chan, g.cmt_post, g.live or g.day_mid or 1)
        mid = g.live or g.day_mid or 1           # رسالة اللوبي نفسها (الحيّة) التي يصير فيها التصويت
        if g.chat_username:
            return f"https://t.me/{g.chat_username}/{mid}"
        cid = str(g.chat_id)[4:] if str(g.chat_id).startswith("-100") else str(abs(g.chat_id))
        return f"https://t.me/c/{cid}/{mid}"

    def vote_kb(g: Game, L: str):
        """زر رابط يودي لرسالة التصويت."""
        return kb([btn(t(L, "btn_vote_place"), url=vote_place_link(g))])   # بلا لون: يظهر كزر رابط بسهم

    async def send_in_place(bot: Bot, g: Game, text: str, markup=None, photo: str | None = None) -> None:
        """رسالة في مكان النقاش: في المجموعة ترد على اللعبة (نسخة المنشور في التعليقات) إن كانت مرتبطة بمنشور."""
        kw = {}
        if g.reply_to:
            kw["reply_parameters"] = ReplyParameters(message_id=g.reply_to, allow_sending_without_reply=True)
        if g.thread:
            kw["message_thread_id"] = g.thread
        try:
            await deliver(bot, g.chat_id, text, markup, photo, **kw)
        except TelegramAPIError:
            pass

    async def post_discuss(bot: Bot, g: Game, text: str, markup=None, photo: str | None = None) -> int | None:
        """تحديث في تعليقات المنشور نفسه (رد على نسخة المنشور في مجموعة التعليقات، بدون أدوار).
        إن لم يكن البوت رأى نسخة المنشور (مثلًا لم يكن عضوًا وقت نشره) فلا يُرسل شيء."""
        if not g.discuss_post:
            return None
        root = POST_ROOT.get((g.chat_id, g.discuss_post))
        if not root:                                       # ما وصلت نسخة المنشور: نرد على أول رسالة للبوت تحت المنشور
            key = (g.chat_id, g.discuss_post)
            anchor = BOT_ANCHOR.get(key)
            if anchor:
                try:
                    sent = await deliver(bot, anchor[0], text, markup, photo,
                                         reply_parameters=ReplyParameters(message_id=anchor[1], allow_sending_without_reply=False))
                    g.temp_discuss.append((anchor[0], sent.message_id))
                    return sent.message_id
                except TelegramAPIError:
                    pass
            if g.discuss_group:                            # أول رسالة: في مجموعة التعليقات، وتصير نقطة الرد للباقي
                try:
                    sent = await deliver(bot, g.discuss_group, text, markup, photo)
                    BOT_ANCHOR[key] = (g.discuss_group, sent.message_id)
                    memory.remember(ctx.db, memory.ANCHOR_KEY, memory.key_of(*key), BOT_ANCHOR[key])
                    g.temp_discuss.append((g.discuss_group, sent.message_id))
                    return sent.message_id
                except TelegramAPIError:
                    pass
            return None
        chat_id, root_mid = root
        try:
            sent = await deliver(bot, chat_id, text, markup, photo,
                                 reply_parameters=ReplyParameters(message_id=root_mid, allow_sending_without_reply=False))
            g.temp_discuss.append((chat_id, sent.message_id))
            return sent.message_id
        except TelegramAPIError:
            return None

    async def fate_pick(bot: Bot, g: Game) -> None:
        """ثلاث جولات هادئة: يخرج لاعب عشوائي حتى لا تتجمد اللعبة."""
        g.quiet = 0
        pool = alive_players(g)
        if len(pool) < 3:
            return
        v = rng.choice(pool)
        v.alive = False
        text = t(g.lang, "mf_quiet_death", name=esc(v.name))
        if g.reveal_death:
            text += "\n" + role_line(g, v.uid)
        Lv = db.get_lang(v.uid)
        await dm(bot, v.uid, t(Lv, "mf_you_died"), mute_kb(g, v.uid), photo="you_died.jpg")
        await show(bot, g, text, None, photo="night_kill.jpg")
        await post_discuss(bot, g, text, photo="night_kill.jpg")
        await flush_news(bot, g)

    def silence_chat(g: Game) -> int | None:
        """المحادثة التي يُمنع فيها من الكتابة: المجموعة نفسها، أو مجموعة تعليقات القناة."""
        return g.chat_id if g.scope == "group" else g.discuss_group

    async def lift_silence(bot: Bot, g: Game, notify: bool = False, merge: bool = False) -> str:
        """يفكّ تقييد الكتابة عمّن سُكّت (بصلاحيات المجموعة الأصلية)، ويصفّر التسكيت.
        notify: ينتهي وقت التسكيت فيصله إشعار خاص وخبر «تم فك التسكيت»."""
        uid, cid = g.silenced, silence_chat(g)
        was = g.silence_muted
        pub = ""
        g.silenced, g.silence_muted = None, False
        async def _unrestrict() -> None:
            try:
                perms = (await bot.get_chat(cid)).permissions
                if perms is not None:
                    await bot.restrict_chat_member(cid, uid, permissions=perms)
            except Exception:  # noqa: BLE001  لا نكسر اللعبة أبدًا بسبب الصلاحيات
                pass
        if was and uid and cid:
            if merge:
                spawn(_unrestrict())                        # في الخلفية: لا ننتظر طلبات تيليجرام قبل نشر الرسالة التالية
            else:
                await _unrestrict()
        if notify and uid and uid in g.players and g.players[uid].alive:
            text = t(g.lang, "mf_unsilenced_pub", name=esc(g.players[uid].name))
            if merge:
                pub = text                                  # يُدمج الخبر مع رسالة «من بقي صامتًا» بدل رسالة منفصلة
                spawn(dm(bot, uid, t(db.get_lang(uid), "mf_unsilenced_dm")))      # الإشعار الخاص بالخلفية
            else:
                await show(bot, g, text, None)              # في المجموعة رسالة، وفي القناة تدخل أخبار الجولة
                await post_discuss(bot, g, text)
                await dm(bot, uid, t(db.get_lang(uid), "mf_unsilenced_dm"))
        return pub

    async def announce_silence(bot: Bot, g: Game) -> None:
        """بداية النهار: يُقيَّد كتابة المسكَّت (إن سمحت الصلاحيات) ويُعلَن، ويصله إشعار خاص."""
        uid = g.silenced
        if not uid or uid not in g.players or not g.players[uid].alive:
            g.silenced = None
            return
        cid = silence_chat(g)
        if cid:
            try:
                until = int(time.time()) + g.discuss_secs + g.day_secs + 180      # شبكة أمان: يُفكّ تلقائيًا لو تعطل البوت
                await bot.restrict_chat_member(cid, uid, permissions=ChatPermissions(can_send_messages=False), until_date=until)
                g.silence_muted = True
            except Exception:  # noqa: BLE001  (البوت ليس مشرفًا، أو الهدف مشرف): يبقى منع التصويت فقط
                g.silence_muted = False
        L = g.lang
        text = t(L, "mf_silenced_pub", name=esc(g.players[uid].name))
        await show(bot, g, text, None, photo="silenced.jpg")
        await post_discuss(bot, g, text, photo="silenced.jpg")
        await dm(bot, uid, t(db.get_lang(uid), "mf_silenced_dm"), None, photo="silenced.jpg")
        save_state(g)

    async def poison_phase(bot: Bot, g: Game, gone: set) -> bool:
        """صباحًا: (1) من مضى على سمّه ليلتان يموت ويُكشف دوره، (2) المسمّم الحيّ يضع سمّه الجديد (الخبر لا يذكر المسمّم)."""
        L = g.lang
        died = False
        if g.poison and g.round >= g.poison[1]:
            vid = g.poison[0]
            g.poison = None
            v = g.players.get(vid)
            if v and v.alive:
                died = True
                v.alive = False
                text = t(L, "mf_poison_death_mafia" if M.is_mafia(v.role) else "mf_poison_death", name=esc(v.name), role=t(L, "mf_r_" + v.role))
                await show(bot, g, text, None, photo="poison_death.jpg")
                await post_discuss(bot, g, text, photo="poison_death.jpg")
                if g.scope != "channel":
                    await dm_many(bot, [u for u in list(g.players) if (g.gid, u) not in MUTED and u != vid], text, "poison_death.jpg")
                await dm(bot, vid, t(db.get_lang(vid), "mf_you_died"), mute_kb(g, vid), photo="you_died.jpg")
        tgt = g.night_actions.get("poisoner")
        poisoner = next((p for p in alive_players(g) if p.role == "poisoner"), None)
        if g.poison_used or not poisoner or poisoner.uid in gone or not isinstance(tgt, int) or not tgt:
            return died
        v = g.players.get(tgt)
        if not v or not v.alive:
            return died
        g.poison_used = True
        g.poison = (tgt, g.round + 2)
        text = t(L, "mf_poison_put", name=esc(v.name))
        await show(bot, g, text, None, photo="poison.jpg")
        await post_discuss(bot, g, text, photo="poison.jpg")
        if g.scope != "channel":
            await dm_many(bot, [u for u in list(g.players) if (g.gid, u) not in MUTED and u != tgt], text, "poison.jpg")
        await dm(bot, tgt, t(db.get_lang(tgt), "mf_poison_you"), None, photo="poison.jpg")
        await dm(bot, poisoner.uid, t(db.get_lang(poisoner.uid), "mf_poison_done", name=esc(v.name)))
        return died

    async def shaman_revive(bot: Bot, g: Game) -> None:
        """الشامان الحيّ بعد الليل يُحيي من اختاره من القتلى ليلًا: العائد يرجع حيًّا ودوره سرّ، ويُعلن عودته."""
        g.revived = None
        sh = g.night_actions.get("shaman")
        shaman = next((p for p in alive_players(g) if p.role == "shaman"), None)
        if not shaman or g.shaman_used or not isinstance(sh, int) or not sh or sh not in g.night_dead:
            return
        back = g.players.get(sh)
        if not back or back.alive or back.role == "cursed":
            return
        back.alive = True
        g.shaman_used = True
        g.revived = sh
        L = g.lang
        text = t(L, "mf_revived_pub", name=esc(back.name))
        await show(bot, g, text, None, photo="shaman_revive.jpg")
        await post_discuss(bot, g, text, photo="shaman_revive.jpg")
        if g.scope != "channel":
            await dm_many(bot, [u for u in list(g.players) if (g.gid, u) not in MUTED and u != back.uid], text, "shaman_revive.jpg")   # العائد له رسالته الخاصة
        await dm(bot, back.uid, t(db.get_lang(back.uid), "mf_revived_dm"), None, photo="shaman_revive.jpg")
        await dm(bot, shaman.uid, t(db.get_lang(shaman.uid), "mf_shaman_done", name=esc(back.name)), None, photo="shaman_used.jpg")
        save_state(g)

    async def announce_morning(bot: Bot, g: Game, res: M.Result) -> None:
        L = g.lang
        if res.victims:
            if len(res.victims) == 1:
                text = t(L, "mf_morning_dead", name=esc(g.players[res.victims[0]].name))
            else:
                names = "، ".join(esc(g.players[v].name) for v in res.victims)
                text = t(L, "mf_morning_dead_many", names=names)
            if g.reveal_death:
                text += "".join("\n" + role_line(g, v) for v in res.victims)
            for v in res.victims:                           # كل قتيل يتلقى رسالته الدرامية في الخاص
                Lv = db.get_lang(g.players[v].uid)
                await dm(bot, g.players[v].uid, t(Lv, "mf_you_died"), mute_kb(g, g.players[v].uid),
                         photo="you_died.jpg")                          # «تم قتلك»: بصورة
        elif res.saved:
            text = t(L, "mf_morning_saved")
        elif res.sniper and res.sniper[2] != "beaten":
            text = None                                     # ليلة هادئة إلا من رصاصة القناص: رسالة القناص وحدها
        else:
            text = t(L, "mf_morning_quiet")
        if text is not None:                                # رسالة الليل (القتل/الحماية من المافيا/الهدوء)
            pic = "night_kill.jpg" if res.victims else "night_saved.jpg" if res.saved else None
            await show(bot, g, text, None, photo=pic)
            await post_discuss(bot, g, text, photo=pic)
        if res.curse:                                       # لعنة المسحور: القاتل يسقط معه، ويُكشف أنه من المافيا
            cu, ks = res.curse
            ctext = t(L, {"killer": "mf_cursed_killer", "boss": "mf_cursed_boss", "silencer": "mf_cursed_silencer", "seer": "mf_cursed_seer"}.get(g.players[ks].role, "mf_cursed_res"),
                      name=esc(g.players[cu].name), killer=esc(g.players[ks].name))
            if g.reveal_death:
                ctext += "\n" + role_line(g, ks)
            Lk = db.get_lang(g.players[ks].uid)
            await dm(bot, g.players[ks].uid, t(Lk, "mf_you_died"), mute_kb(g, g.players[ks].uid), photo="you_died.jpg")
            await show(bot, g, ctext, None, photo="cursed.jpg")
            await post_discuss(bot, g, ctext, photo="cursed.jpg")
            if g.scope != "channel":                         # في القناة تصل الأخبار خاصةً أصلًا؛ في المجموعة نرسلها خاصةً للجميع
                await dm_many(bot, [u for u in list(g.players) if (g.gid, u) not in MUTED], ctext, "cursed.jpg")
        if res.sniper and res.sniper[2] == "beaten":        # المافيا سبقت القناص: لا شيء علني، رسالة خاصة للقناص فقط
            await dm(bot, g.players[res.sniper[0]].uid, t(db.get_lang(g.players[res.sniper[0]].uid), "mf_sniper_beaten",
                                                          name=esc(g.players[res.sniper[1]].name)))
        elif res.sniper:                                    # رسالة القناص منفصلة بصورتها: من أطلق وعلى من وما النتيجة
            sn, tg, out = res.sniper
            key = {"mafia": "mf_morning_sn_mafia", "citizen": "mf_morning_sn_citizen", "saved": "mf_morning_sn_saved"}[out]
            stext = t(L, key, sniper=esc(g.players[sn].name), name=esc(g.players[tg].name))
            if g.reveal_death and out != "saved":
                stext += "".join("\n" + role_line(g, v) for v in res.sniper_dead if v != sn or out == "citizen")
            for v in res.sniper_dead:
                Lv = db.get_lang(g.players[v].uid)
                dm_key = "mf_sniper_self_died" if v == sn and out == "citizen" else "mf_you_shot"
                await dm(bot, g.players[v].uid, t(Lv, dm_key), mute_kb(g, g.players[v].uid),
                         photo="sniper_shot.jpg" if dm_key == "mf_you_shot" else None)      # من قُتل برصاصة القناص: بصورة
            if out == "mafia":                                    # نوع المافيا (قاتل / مُسكِت / زعيم) يُذكر دائمًا
                stext += "\n" + t(L, {"boss": "mf_sniper_boss", "silencer": "mf_sniper_silencer", "seer": "mf_sniper_seer"}.get(g.players[tg].role, "mf_sniper_killer"))
            spic = {"citizen": "sniper_citizen.jpg", "mafia": "sniper_mafia.jpg", "saved": "sniper_saved.jpg"}[out]
            await show(bot, g, stext, None, photo=spic)
            await post_discuss(bot, g, stext, photo=spic)
        if res.sniper and res.sniper[2] == "citizen":        # إعلان إعدام القناص لقتله مواطنًا
            ex = t(L, "mf_sniper_exec", sniper=esc(g.players[res.sniper[0]].name))
            await show(bot, g, ex, None, photo="sniper_exec.jpg")
            await post_discuss(bot, g, ex, photo="sniper_exec.jpg")

    async def finish(bot: Bot, g: Game, w: str | None) -> None:
        L = g.lang
        fix_roles(g)
        g.state = "done"
        if w == M.TOWN:
            won = {p.uid for p in g.players.values() if not M.is_mafia(p.role)}          # المجنون مع المواطنين إن فازوا
        elif w == M.MAFIA:
            won = {p.uid for p in g.players.values() if M.is_mafia(p.role)}
        elif w == M.SOLO:
            won = {p.uid for p in g.players.values() if p.role == "joker"}
        else:
            won = set()
        for p in list(g.players.values()):                        # إحصائيات المافيا الشخصية
            if p.absent:
                continue
            try:
                db.record_outcome(p.uid, "mafia", "draw" if not w else ("win" if p.uid in won else "lose"))
            except Exception:  # noqa: BLE001  (خطأ إحصائيات لا يمنع إعلان الفائز)
                log.exception("mafia outcome not recorded")
        head = t(L, f"mf_end_{w}") if w else t(L, "mf_end_draw")
        if g.last_out is not None and g.last_out in g.players:     # يوضح آخر طرد بالتصويت ودوره
            voted = g.players[g.last_out]
            if M.is_mafia(voted.role):
                head += "\n" + t(L, "mf_vote_killer", name=esc(voted.name))
            else:
                head += "\n" + t(L, "mf_vote_other", name=esc(voted.name), role=t(L, "mf_r_" + voted.role))
        reveal = owner_view.team_reveal(L, [(p.role, p.name, p.alive and not p.absent) for p in g.players.values()], w)
        for p in list(g.players.values()):
            if db.is_admin(p.uid) or p.absent:
                continue
            try:
                db.add_group_result(g.chat_id, p.uid, 100 if p.uid in won else 30, "mafia", p.uid in won)
                progress.record(db, p.uid, "group", correct=g.round, won=p.uid in won)
            except Exception:  # noqa: BLE001  (خطأ إحصائيات لا يمنع إعلان الفائز)
                log.exception("mafia result not recorded")
        # النتيجة: السطر الأول (العنوان) ثم الأدوار مباشرة
        result = head.split("\n")[0] + "\n\n" + reveal
        if g.repeat > 0 and not g.gone:
            result += "\n\n" + t(L, "mf_repeat_note", n=g.repeat)
        # صورة ثابتة لفوز المواطنين/المافيا (عربي) والنتيجة كاملة في الرسالة: بلا رسم ولا ذاكرة إضافية
        card = {M.TOWN: "win_town.jpg", M.MAFIA: "win_mafia.jpg"}.get(w) if L == "ar" else None
        if card and len(result) > 1000:                         # حد تعليق الصورة: النتيجة الطويلة تصل نصًا كاملة بلا صورة
            card = None
        result_mid = await show(bot, g, result,
                                kb(*chan_row(L, bot_link=True), [btn(t(L, "mf_rematch_btn"), f"mf:re:{g.gid}", style="success")]),
                                status=True, photo=card)                    # النتيجة بصورة النهاية (بطاقة فوز المواطنين/المافيا)
        if result_mid:
            REMATCH[g.gid] = {"chat_id": g.chat_id, "scope": g.scope, "host_id": g.host_id, "host_name": g.host_name,
                              "lang": g.lang, "thread": g.thread, "mid": result_mid, "discuss_url": g.discuss_url,
                              "discuss_post": g.discuss_post, "discuss_group": g.discuss_group,
                              "chat_username": g.chat_username, "discuss_line": g.discuss_line,
                              "players": list(g.players), "repeat": g.repeat,
                              "cfg": {"auto": g.auto, "killers": g.killers,
                                      "lobby_secs": g.lobby_secs, "night_secs": g.night_secs,
                                      "day_secs": g.day_secs, "discuss_secs": g.discuss_secs,
                                      "reveal_death": g.reveal_death, "show_votes": g.show_votes, "host_quiet": g.host_quiet}}
            if g.repeat > 0 and not g.gone:                 # تكرار تلقائي: لعبة جديدة بعد 15 ثانية في نفس الرسالة
                gid0 = g.gid
                task = asyncio.create_task(auto_repeat(bot, gid0))
                _BG.add(task)
                task.add_done_callback(_BG.discard)
        if g.scope != "channel":                            # المجموعة: الأخبار والمراحل تنحذف، والنتيجة تبقى
            schedule_delete(bot, g.chat_id, [m for m in g.temp_msgs if m != result_mid], AFTER_GAME_SECS)
        result_comment = await post_discuss(bot, g, result, photo=card)  # النتيجة كاملة في تعليقات المنشور (تبقى)
        for chat_id, mid in g.temp_discuss:                  # رسائل المراحل في التعليقات: تنحذف بعد ساعة
            if mid != result_comment:
                schedule_delete(bot, chat_id, [mid], AFTER_GAME_SECS)
        recipients = [p.uid for p in g.players.values()
                      if (g.gid, p.uid) not in MUTED and not (g.host_quiet and p.uid == g.host_id)]
        if g.host_id and g.host_id not in g.players and not g.host_quiet:         # من بدأ اللعبة يستلم النتيجة حتى لو ما شارك
            recipients.append(g.host_id)
        play_kb = kb([btn(t(L, "mf_card_btn"), url=f"https://t.me/{g.me}?startgroup=mafia&admin=delete_messages+invite_users",
                          style="success")])
        host_kb = play_kb
        if g.repeat <= 0 and g.gid in REMATCH:               # المضيف بلا تكرار تلقائي: زر «إعادة اللعبة» في نتيجته الخاصة
            host_kb = kb([btn(t(db.get_lang(g.host_id), "mf_rematch_btn"), f"mf:re:{g.gid}", style="success")], *play_kb.inline_keyboard)
        for uid in recipients:                              # كل لاعب (وصاحب اللعبة) يستلمها في الخاص، ومعها بطاقة تُشارَك
            ukb = host_kb if uid == g.host_id else play_kb
            if card and len(result) <= 1000:
                try:
                    await bot.send_photo(uid, event_photo(card), caption=result, parse_mode="HTML",
                                         protect_content=False, reply_markup=ukb)
                    continue
                except TelegramAPIError:
                    pass
            await dm(bot, uid, result, ukb)

    async def finish_safe(bot: Bot, g: Game, w: str | None) -> None:
        """النهاية لا تضيع أبدًا: إن فشلت خطوة في بطاقة/تسليم النتيجة، تُرسَل النتيجة نصًا بسيطًا ويُبلَّغ المالك."""
        try:
            await finish(bot, g, w)
            spawn(notify_subscribers(bot, g))                # انتهت اللعبة: ينبَّه من طلب ذلك
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001
            log.exception("mafia finish failed in %s", g.chat_id)
            await report(bot, ctx, "المافيا", e, f"فشل إعلان النهاية · المحادثة {g.chat_id} · الجولة {g.round}")
            g.state = "done"
            L = g.lang
            fix_roles(g)
            try:
                head = t(L, f"mf_end_{w}") if w else t(L, "mf_end_draw")
                reveal = "\n".join(f"{ICON[p.role]} {t(L, 'mf_r_' + p.role)} — {esc(p.name)}" for p in g.players.values())
                text = head.split("\n")[0] + "\n\n" + reveal
                kw = {"message_thread_id": g.thread} if (g.thread and g.scope == "group") else {}
                await bot.send_message(g.chat_id, text, parse_mode="HTML", **kw)
                await post_discuss(bot, g, text)
            except Exception:  # noqa: BLE001
                log.exception("plain result also failed")

    # ── الحلقة الرئيسية ───────────────────────────────────
    async def end_too_few(bot: Bot, g: Game) -> None:
        """لم يكتمل العدد: تُحذف رسالة اللوبي من القناة/المجموعة، وفي المجموعة يبقى التنبيه ثوانٍ ثم يُحذف."""
        L = g.lang
        lobby = g.live
        g.state = "done"
        g.start_now = True                                  # يوقف أي انتظار متبقٍ
        notice = None
        if g.scope != "channel":
            notice = await show(bot, g, t(L, "mf_too_few", min=M.MIN_PLAYERS), None)

        async def _delete(ids: list) -> None:
            for mid in ids:
                if mid is None:
                    continue
                try:
                    await bot.delete_message(g.chat_id, mid)
                except TelegramAPIError:
                    pass

        if g.scope == "channel":
            await _delete([lobby])                          # القناة: رسالة اللوبي تختفي فورًا
        else:
            schedule_delete(bot, g.chat_id, [lobby], LOBBY_EXPIRE_SECS)   # المجموعة: 10 دقايق
        if notice is not None and notice != lobby:
            async def _later():
                await asyncio.sleep(10)
                await _delete([notice])
            spawn(_later())

    async def show_verdict(bot: Bot, g: Game, text: str, photo=None) -> None:
        """رسالة الحكم في المجموعة ومعها حصيلة الأصوات في رسالة واحدة (وإن طالت تُرسل الحصيلة منفصلة)."""
        tally = g.tally_text                                   # تبقى للتعليقات (post_verdict يستهلكها)
        leftover = None
        if tally:
            if len(text) + 2 + len(tally) <= 950:
                text += "\n\n" + tally
            else:
                leftover = tally
        try:
            await show(bot, g, text, None, photo=photo)
        except TelegramAPIError:
            await show(bot, g, text, None)
        if leftover:
            await show(bot, g, leftover, None)

    async def post_verdict(bot: Bot, g: Game, text: str, photo=None) -> None:
        """رسالة الحكم في التعليقات ومعها حصيلة الأصوات في رسالة واحدة (وإن طالت تُرسل الحصيلة منفصلة)."""
        tally, g.tally_text = g.tally_text, None
        if tally and len(text) + 2 + len(tally) <= 950:
            text, tally = text + "\n\n" + tally, None
        try:
            await post_discuss(bot, g, text, photo=photo)
        except TelegramAPIError:
            await post_discuss(bot, g, text)
        if tally:
            await post_discuss(bot, g, tally)

    async def run(bot: Bot, g: Game, resume: bool = False) -> None:
        L = g.lang
        kept = False
        skip_night = resume and g.resume_phase == "day"
        night_deaths = skip_night                       # أُعيد التشغيل في النهار: لا نعدّ هذه الجولة هادئة
        try:
            if not resume:
                await lobby_phase(bot, g)
                if g.state != "lobby":
                    return
                while True:
                    if g.gone:
                        return
                    if len(g.players) < M.MIN_PLAYERS:
                        await end_too_few(bot, g)
                        return
                    if not g.panel:
                        await send_host_panel(bot, g)                   # قبل أن يصل أي لاعب دوره: يصل المضيف لوحته أولًا
                    # من لم يفتح البوت بالخاص أو حظره: يأخذ دور مواطن ويُستبعد فورًا كأنه مات (لا يعطّل اللعبة)
                    reach = [u for u in list(g.players) if await can_dm(bot, u)]
                    unreachable = [u for u in g.players if u not in reach]
                    if len(reach) < M.MIN_PLAYERS:
                        await end_too_few(bot, g)
                        return
                    if g.auto:
                        g.killers, g.specials = M.auto_config(len(reach))
                    cfg = M.Config(killers=g.killers, specials=list(g.specials))
                    try:
                        roles = M.assign(reach, cfg, rng, boss=True)       # 3 قتلة: أحدهم زعيم المافيا
                    except M.ConfigError as e:
                        await show(bot, g, t(L, "mf_config_err", e=esc(str(e))), None)
                        return
                    M.apply_forced(roles, g.forced, rng)                # المالك: أدوار محددة لاعبين بأعينهم
                    for uid, pref in g.role_pref.items():              # اللاعب المميّز: اختار فريقه/دوره في الخاص
                        if uid in roles:
                            M.apply_pref(roles, uid, pref, rng, locked={u for u in g.role_pref if u != uid} | set(g.forced))
                    for uid in g.role_pref.keys() | ({u for u in ROLE_PICKERS if u in g.players}):   # يُبلَّغ اللاعب المميّز بما سُجّل وما حصل عليه
                        if uid in roles:
                            pref = g.role_pref.get(uid)
                            Lp = db.get_lang(uid)
                            if pref:
                                label = (t(Lp, "mf_pick_any_mafia") if pref == "team:mafia" else t(Lp, "mf_pick_any_town")) \
                                    if pref.startswith("team:") else t(Lp, "mf_r_" + pref)
                                note = t(Lp, "mf_pick_result", want=label, got=t(Lp, "mf_r_" + roles[uid]))
                            else:
                                note = t(Lp, "mf_pick_result_none")
                            await dm(bot, uid, note)
                    if any(u not in g.players for u in roles):          # انسحب لاعب أثناء فحص الخاص/التوزيع: نعيد التوزيع بالأعداد الجديدة
                        continue
                    unreachable = [u for u in unreachable if u in g.players]
                    for uid, role in roles.items():
                        g.players[uid].role = role
                    for uid in unreachable:
                        g.players[uid].role, g.players[uid].alive, g.players[uid].absent = "citizen", False, True
                    if unreachable:
                        await show(bot, g, t(L, "mf_unreachable", names="، ".join(esc(g.players[u].name) for u in unreachable)), None)
                    failed = []
                    killer_count = sum(1 for q in g.players.values() if M.is_mafia(q.role))
                    for p in list(g.players.values()):
                        if p.uid in unreachable:
                            continue                                              # لا يستلم دورًا: استُبعد
                        text = t(L, "mf_role_dm", icon=ICON[p.role], role=t(L, "mf_r_" + p.role),
                                 desc=t(L, "mf_desc_" + p.role), team=t(L, "mf_team_" + M.ROLES[p.role][1]))
                        if M.is_mafia(p.role) and killer_count > 1:            # المافيا (القتلة والزعيم) يعرفون بعض
                            mates = [esc(q.name) + (f" ({t(L, 'mf_r_' + q.role)})" if q.role in ("boss", "silencer", "seer") else "")
                                     for q in g.players.values() if M.is_mafia(q.role) and q.uid != p.uid]
                            text += "\n" + t(L, "mo_killer_mates", names="، ".join(mates)) + "\n" + t(L, "mf_mafia_chat_hint")
                        ok = await dm(bot, p.uid, text, photo=f"roles/{p.role}.jpg" if L == "ar" else None)   # بطاقة الدور (عربي)
                        if not ok:
                            failed.append(p.uid)
                    if not failed:
                        for q in g.players.values():              # انضم أثناء توزيع الأدوار فبقي بلا دور: يُستبعد كغائب (لا يكسر النهاية)
                            if q.role is None:
                                q.role, q.alive, q.absent = "citizen", False, True
                        break
                    names = "، ".join(esc(g.players[u].name) for u in failed)
                    for u in failed:                              # لا يصل إليه دوره: يُستبعد
                        g.players.pop(u, None)
                    g.start_now = False
                    g.dirty = True
                    await show(bot, g, t(L, "mf_dm_removed", names=names, s=DM_RETRY_SECS), None)
                    await lobby_phase(bot, g, DM_RETRY_SECS)      # اللوبي يُفتح من جديد لمدة قصيرة لينضم غيرهم
                    if g.state != "lobby" or g.gone:
                        return
                roles_map = {p.uid: p.role for p in g.players.values()}
                owners = {g.host_id} | {u for u in g.players}
                for uid in [u for u in owners if u and ctx.is_admin(u)]:     # مالك البوت: زر يكشف له الأدوار في الخاص
                    Lo = db.get_lang(uid)
                    await dm(bot, uid, t(Lo, "mf_owner_roles_msg"),                         # رسالة واحدة بزر: يكشف الأدوار فيها نفسها
                             kb([btn(t(Lo, "mf_owner_roles_btn"), f"mf:ar:{g.gid}", style="primary")]))
            while True:
                if skip_night:                                  # أُعيد التشغيل أثناء النهار: نكمل من بداية النهار بدل إعادة الليلة
                    skip_night = False
                else:
                    g.resume_phase = "night"
                    save_state(g)                               # لقطة قبل كل ليلة: إن أُعيد التشغيل نكمل من هنا
                    await night_phase(bot, g)
                    res = resolve_night(g)
                    await flush_auto(bot, g)                       # ما اختاره البوت بالنيابة عن المافيا يصل لبقية فريقهم
                    g.last_protect = g.night_actions.get("doctor")   # الحماية تنتهي إن لم يحمِ الطبيب هذه الليلة
                    for v in [*res.victims, *res.sniper_dead, *([res.curse[1]] if res.curse else [])]:
                        g.players[v].alive = False
                    night_deaths = bool(res.victims or res.sniper_dead or res.curse)
                    new_dead = [*res.victims, *res.sniper_dead, *([res.curse[1]] if res.curse else [])]
                    await announce_morning(bot, g, res)
                    await shaman_revive(bot, g)                    # آخر الليل: الشامان (إن بقي حيًّا) يعيد من اخترته
                    if await poison_phase(bot, g, set(new_dead) | g.void_uids):     # السمّ بعد الإحياء: لا يتعالج بإحياء ولا بطبيب
                        night_deaths = True
                    g.night_dead = [u for u in g.night_dead if u in g.players and not g.players[u].alive] + \
                        [u for u in new_dead if u not in g.night_dead]
                    if res.saved or (res.sniper and res.sniper[2] == "saved"):      # نجحت الحماية: رسالة خاصة للطبيب الحيّ
                        pid = g.night_actions.get("doctor")
                        for p in alive_players(g):
                            if p.role == "doctor" and pid in g.players:
                                Lp = db.get_lang(p.uid)
                                await dm(bot, p.uid, t(Lp, "mf_doc_success", name=esc(g.players[pid].name)),
                                         photo="doctor_saved.jpg")
                    if res.detective:                              # نتيجة التحقيق في الصباح، وللمحقق الحيّ فقط
                        tid, team_key = res.detective
                        for p in alive_players(g):
                            if p.role == "detective":
                                Lp = db.get_lang(p.uid)
                                note = ("\n" + t(Lp, "mf_boss_note")) if (team_key == M.TOWN and boss_possible(g)) else ""
                                await dm(bot, p.uid, t(Lp, "mf_detect_res", name=esc(g.players[tid].name),
                                                       team=t(Lp, "mf_team_" + team_key)) + note,
                                         photo="detect_town.jpg" if team_key == M.TOWN else "detect_mafia.jpg")   # نتيجة التحقيق: بصورة
                    if g.seer_res:                                 # نتيجة العرّاف: خاصة له وحده (ويشاركها مع المافيا بالدردشة)
                        sid, srole = g.seer_res
                        for p in alive_players(g):
                            if p.role == "seer":
                                Lp = db.get_lang(p.uid)
                                await dm(bot, p.uid, t(Lp, "mf_seer_res", name=esc(g.players[sid].name), role=t(Lp, "mf_r_" + srole)),
                                         photo="seer_result.jpg")
                        for q in alive_players(g):                 # إعلان لباقي فريق المافيا في الخاص
                            if M.is_mafia(q.role) and q.role != "seer" and (g.gid, q.uid) not in MUTED:
                                Lq = db.get_lang(q.uid)
                                await dm(bot, q.uid, t(Lq, "mf_seer_team", name=esc(g.players[sid].name), role=t(Lq, "mf_r_" + srole)))
                    if res.journal_beaten and journalist_ready(g):   # المافيا سبقته على هدفه: لا إعلان وتبقى قدرته لليلة قادمة
                        for p in alive_players(g):
                            if p.role == "journalist":
                                await dm(bot, p.uid, t(db.get_lang(p.uid), "mf_jr_beaten", name=esc(g.players[res.journal_beaten].name)))
                    if res.journalist and journalist_ready(g):     # الصحفي (الحيّ) يعلن دور لاعب علنًا، ولا يُستهلك إلا بعد النجاح
                        jid, shown = res.journalist
                        g.journal_used = True
                        jtext = t(L, "mf_journal_res", name=esc(g.players[jid].name), role=t(L, "mf_r_" + shown))
                        if M.is_mafia(shown):                       # دور مافيا (قاتل/زعيم/مُسكِت/عرّاف): نوضح أنه من المافيا
                            jtext += " " + t(L, "mf_journal_mafia")
                        if shown == "citizen" and boss_possible(g):
                            jtext += " " + t(L, "mf_boss_note")
                        await show(bot, g, jtext, None, photo="journalist.jpg")
                        await post_discuss(bot, g, jtext, photo="journalist.jpg")
                        if g.scope != "channel":                   # في القناة تصل الأخبار خاصةً أصلًا؛ في المجموعة نرسله خاصًا للجميع (والصحفي)
                            await dm_many(bot, [u for u in list(g.players) if (g.gid, u) not in MUTED], jtext, "journalist.jpg")
                    current_roles = {p.uid: p.role for p in g.players.values()}
                    w = M.winner(current_roles, {p.uid for p in alive_players(g)})
                    if w:
                        await finish_safe(bot, g, w)
                        return
                    g.resume_phase = "day"
                    save_state(g)                               # لقطة بعد نتيجة الليل: إن أُعيد التشغيل نكمل من النهار (لا يرجع الميت حيًّا)
                out = await day_phase(bot, g)
                last = None
                if out is not None:
                    g.players[out].alive = False
                    Lo = db.get_lang(out)
                    async def _out_dm(out=out, Lo=Lo):
                        try:
                            await dm(bot, out, t(Lo, "mf_you_voted"), mute_kb(g, out), photo="you_voted.jpg")   # «تم إقصاؤك»: بصورة
                        except TelegramAPIError:
                            pass
                    out_dm = asyncio.create_task(_out_dm())       # بالتوازي مع رسالة الحكم: لا تؤخّرها
                    g.last_out = out
                    last = g.players[out].role
                    text = t(L, "mf_executed", name=esc(g.players[out].name))
                    if last not in ("killer", "boss", "silencer", "seer", "joker") and not g.reveal_death:
                        text += "\n" + t(L, "mf_not_mafia")       # الدور سرّ، لكن نوضح أنه ليس من المافيا
                    public = text                                 # بدون دور: التعليقات لا تكشف الأدوار
                    if last == "joker":                           # المجنون طُرد: يُكشف دوره في الأخبار، ويسحب معه أحدًا
                        text = t(L, "mf_executed_joker", name=esc(g.players[out].name))
                    if last in ("killer", "boss", "silencer", "seer"):   # قاتل أو زعيم سقط: كشف درامي في الرسالة الحيّة
                        left_k = mafia_count(g)
                        text = t(L, {"boss": "mf_executed_boss", "silencer": "mf_executed_silencer", "seer": "mf_executed_seer"}.get(last, "mf_executed_killer"), name=esc(g.players[out].name), left=left_k)
                    if g.reveal_death and last != "joker":        # المجنون يُكشف دوره أصلًا
                        text += "\n" + role_line(g, out)
                    pic = "exec_killer.jpg" if M.is_mafia(last) else None if last == "joker" else "exec_citizen.jpg"
                    if last == "joker":
                        pass                                      # رسالة المجنون تحمل الكشف والحصيلة معًا (joker_pick)
                    elif g.scope == "channel":
                        await show(bot, g, text, None)                          # الخبر للمشاركين خاصةً: بنفس كشف التعليقات (قاتل/مجنون)
                        await post_verdict(bot, g, text, pic)                    # الكشف (للقاتل/المجنون) في التعليقات مع الحصيلة، بالصورة
                    else:
                        await asyncio.gather(show_verdict(bot, g, text, pic), post_verdict(bot, g, public, pic))   # الاثنتان معًا
                    await out_dm
                    if last == "joker":                           # يكشف دوره ويسحب معه أحدًا (لا يفوز وحده)
                        await joker_pick(bot, g, out)
                        # بعد المجنون يختار: تحقق من الفائز (قد تموت الضحية وتنهي اللعبة)
                        current_roles = {p.uid: p.role for p in g.players.values()}
                        w = M.winner(current_roles, {p.uid for p in alive_players(g)})
                        if w:
                            await finish_safe(bot, g, w)
                            return
                else:
                    key, pic = ("mf_skip_win", "skip_vote.jpg") if g.skip_won else (g.judge_note or "mf_no_exec", "judge_ignored.jpg" if g.judge_note == "mf_judge_ignored" else "no_exec.jpg")   # تخطّي الأغلبية صورة خاصة، والتعادل صورته
                    if g.scope == "channel":
                        try:
                            await show(bot, g, t(L, key), None, photo=pic)        # بصورة
                        except TelegramAPIError:
                            await show(bot, g, t(L, key), None)
                    else:
                        await asyncio.gather(show_verdict(bot, g, t(L, key), pic), post_verdict(bot, g, t(L, key), pic))
                    if g.scope == "channel":
                        await post_verdict(bot, g, t(L, key), pic)
                await flush_news(bot, g)                       # أخبار التصويت تصل فور انتهائه
                if g.gone:
                    return
                g.quiet = 0 if (night_deaths or out is not None) else g.quiet + 1
                if g.quiet >= QUIET_LIMIT:                     # ثلاث جولات بلا قتل ولا طرد: القدر يختار لاعبًا يخرج
                    await fate_pick(bot, g)
                current_roles = {p.uid: p.role for p in g.players.values()}
                w = M.winner(current_roles, {p.uid for p in alive_players(g)}, last_voted=last)
                if w:
                    await finish_safe(bot, g, w)
                    return
                if g.round >= MAX_ROUNDS:
                    await finish_safe(bot, g, None)
                    return
        except asyncio.CancelledError:
            if g.user_stop or g.round == 0 and g.state == "lobby":
                await show(bot, g, t(L, "mf_stopped"), None)
                spawn(notify_subscribers(bot, g))            # أُوقفت اللعبة: ينبَّه من طلب ذلك
            else:
                kept = True                                   # إعادة تشغيل البوت: اللقطة تبقى لتُستأنف اللعبة
            raise
        except Exception as e:  # noqa: BLE001
            log.exception("mafia crashed in %s", g.chat_id)
            await report(bot, ctx, "المافيا", e, f"المحادثة {g.chat_id} · الجولة {g.round} · الحالة {g.state}")
            try:                                              # الخطأ يظهر في القناة/المجموعة بدل أن تقف اللعبة بصمت
                await show(bot, g, t(L, "mf_crashed"), None)
                await post_discuss(bot, g, t(L, "mf_crashed"))   # وفي تعليقات القناة أيضًا (الأخبار هناك تصل خاصةً فقط)
            except Exception:  # noqa: BLE001
                pass
            try:                                              # رسالة في الخاص للمضيف توضح السبب
                await bot.send_message(g.host_id,
                    f"⚠️ <b>خطأ في لعبة المافيا</b>\n\n"
                    f"<i>السبب:</i> <code>{type(e).__name__}</code>\n"
                    f"<i>التفاصيل:</i> <code>{str(e)[:200]}</code>\n\n"
                    f"<i>الجولة:</i> {g.round}\n"
                    f"<i>الحالة:</i> {g.state}\n\n"
                    f"تم إبلاغ فريق التطوير بهذا الخطأ ✓",
                    parse_mode="HTML")
            except Exception:  # noqa: BLE001
                pass
            try:                                              # تحويل الرسالة إلى لوبي جديد
                new_g = new_game(g.chat_id, g.scope, g.host_id, g.host_name, g.reply_to, g.thread, g.lang)
                new_g.cmt_post, new_g.cmt_chan, new_g.cmt_user = g.cmt_post, g.cmt_chan, g.cmt_user
                new_g.live = g.live                          # استخدم نفس رقم الرسالة
                await open_lobby(bot, new_g)
            except Exception:  # noqa: BLE001
                pass
        finally:
            g.state = "done"
            try:
                await lift_silence(bot, g)                # لا يبقى أحد مكتومًا بعد نهاية اللعبة أو إيقافها
            except Exception:  # noqa: BLE001
                pass
            if g.gone:
                try:
                    await bot.send_message(g.host_id, t(g.lang, "mf_gone_stop"))
                except TelegramAPIError:
                    pass
            try:
                await flush_news(bot, g)                  # أي خبر متبقٍ (مثلًا عند الإلغاء) يصل للمشاركين
            except Exception:  # noqa: BLE001
                pass
            if games.get(g.chat_id) is g:
                games.pop(g.chat_id, None)
            if not kept:
                drop_state(g)
                activegames.clear(db, "mafia", g.chat_id, g.gid)
            cooldown[g.chat_id] = time.monotonic()

    # ── حفظ اللعبة واستئنافها بعد إعادة تشغيل البوت ───────────────
    STATE_KEY = "mafia_state"
    SAVED = ("gid", "chat_id", "scope", "host_id", "host_name", "lang", "reply_to", "thread", "killers", "live", "round",
             "me", "auto", "lobby_secs", "night_secs", "day_secs", "discuss_secs", "last_protect", "reveal_death", "show_votes", "host_quiet",
             "discuss_line", "discuss_url", "mayor_revealed", "last_out", "discuss_post", "discuss_group", "vote_comment", "cmt_post", "cmt_chan", "cmt_user",
             "chat_username", "repeat", "status_text", "specials", "ammo", "quiet", "journal_used", "silenced", "last_silenced", "silence_muted", "resume_phase", "night_dead", "shaman_used", "seer_checked", "poison_used", "poison")

    def _states() -> dict:
        try:
            return json.loads(db.get_setting(STATE_KEY) or "{}")
        except ValueError:
            return {}

    def save_state(g: Game) -> None:
        data = _states()
        d = {k: getattr(g, k) for k in SAVED}
        d["players"] = [[p.uid, p.name, p.alive, p.role, p.absent] for p in g.players.values()]
        d["checked"] = sorted(g.checked)
        data[str(g.chat_id)] = d
        db.set_setting(STATE_KEY, json.dumps(data, ensure_ascii=False))

    def drop_state(g: Game) -> None:
        data = _states()
        if data.get(str(g.chat_id), {}).get("gid") == g.gid:
            data.pop(str(g.chat_id), None)
            db.set_setting(STATE_KEY, json.dumps(data, ensure_ascii=False))

    async def resume_all(bot: Bot) -> set[str]:
        """عند التشغيل: كل لعبة لها لقطة تكمل من بداية ليلتها. يرجع مفاتيح activegames التي استؤنفت (لا تُغلق)."""
        data = _states()
        db.set_setting(STATE_KEY, "{}")
        kept: set[str] = set()
        for d in data.values():
            try:
                g = Game(**{k: d[k] for k in SAVED if k in d})
                g.players = {u: Player(u, n, a, r, ab) for u, n, a, r, ab in d["players"]}
                g.checked = set(d.get("checked", []))
                g.state = "day" if g.resume_phase == "day" else "night"
                counter[0] = max(counter[0], g.gid)
                games[g.chat_id] = g
                activegames.mark(db, "mafia", g.chat_id, g.gid, g.live, g.host_id, g.lang)
                kept.add(f"mafia:{g.chat_id}")
                g.task = asyncio.create_task(run(bot, g, resume=True))
                try:
                    await send(bot, g, t(g.lang, "mf_resumed_day" if g.resume_phase == "day" else "mf_resumed",
                                         r=g.round if g.resume_phase == "day" else g.round + 1))
                except TelegramAPIError:
                    pass
            except Exception:  # noqa: BLE001
                log.exception("could not resume a mafia game")
        return kept

    ctx.mafia_resume = resume_all

    def new_game(chat_id: int, scope: str, host_id: int, host_name: str, reply_to, thread, lang: str) -> Game:
        counter[0] += 1
        return Game(gid=counter[0], chat_id=chat_id, scope=scope, host_id=host_id, host_name=host_name,
                    lang=lang, reply_to=reply_to, thread=thread,
                    lobby_secs=LOBBY_SECS, night_secs=NIGHT_SECS, day_secs=DAY_SECS,
                    discuss_secs=DISCUSS_SECS)

    def tag_comment_thread(g: Game, msg: Message) -> None:
        """اللعبة بدأت داخل تعليقات منشور (الرد على نسخته التلقائية): نحفظ القناة والمنشور لرابط «مكان التصويت»."""
        rt = getattr(msg, "reply_to_message", None)
        origin = getattr(rt, "forward_origin", None) if rt is not None else None
        ch = getattr(origin, "chat", None)
        pid = getattr(origin, "message_id", None)
        if rt is not None and getattr(rt, "is_automatic_forward", False) and ch is not None and pid:
            g.cmt_post, g.cmt_chan, g.cmt_user = pid, ch.id, getattr(ch, "username", None)

    async def open_lobby(bot: Bot, g: Game) -> bool:
        games[g.chat_id] = g
        g.me = (await bot.get_me()).username
        if g.live is not None and await ledit(bot, g, g.live, lobby_text(g, g.lobby_secs), lobby_markup(g),
                                              media=await live.banner_media(g.lang, "mafia")):   # الصورة ترجع للافتة اللوبي
            pass                                             # إعادة اللعبة: الرسالة نفسها تتحول إلى اللوبي
        else:
            g.live = await send(bot, g, lobby_text(g, g.lobby_secs), lobby_markup(g))
        if g.live is None:
            games.pop(g.chat_id, None)
            return False
        activegames.mark(db, "mafia", g.chat_id, g.gid, g.live, g.host_id, g.lang)     # تُغلق بإعلان لو أُعيد تشغيل البوت
        if g.scope == "channel" and not g.from_rematch:
            spawn(online_notify.announce_channel(bot, db, ctx.channel(), g.chat_id, "gpk_mafia", g.live, g.host_id))   # القناة الرئيسية: ينبّه المشتركين
        await push_config(bot, g)
        g.task = asyncio.create_task(run(bot, g))
        return True

    SUB_KEY = "mfsub:{chat}:{uid}"

    async def notify_subscribers(bot: Bot, g: Game) -> None:
        """عند انتهاء اللعبة: يصل خاصًا كل من اشترك بتنبيه هذا المكان «انتهت اللعبة»، مرة واحدة فقط (لا يلزم أن تبدأ لعبة جديدة)."""
        prefix = f"mfsub:{g.chat_id}:"
        for k, v in list(db._settings.items()):
            if not (k.startswith(prefix) and v == "1"):
                continue
            uid = int(k[len(prefix):])
            db.set_setting(k, "0")                           # تنبيه واحد فقط
            if uid in g.players:                             # اللاعبون وصلتهم النتيجة أصلًا
                continue
            Lu = db.get_lang(uid)
            link = f"\n{g.discuss_url}" if g.discuss_url else ""
            try:
                rows = await msg_rows(bot, g.chat_id, g.live, "btn_go_game", Lu)       # زر يفتح رسالة اللعبة (اللوبي) في مكانها
                await bot.send_message(uid, t(Lu, "mf_sub_end") + link, parse_mode="HTML",
                                       reply_markup=kb(*rows) if rows else None)
            except TelegramAPIError:
                pass
            await asyncio.sleep(0.05)

    def busy_or_cool(chat_id: int) -> str | None:
        cur = games.get(chat_id)
        if cur and cur.task is not None and cur.task.done() and cur.state != "done":
            cur.state = "done"                              # مهمة اللعبة انتهت بلا تنظيف (عطل نادر): لا نترك المكان «مشغولًا» للأبد
            games.pop(chat_id, None)
            cur = None
        if cur and cur.state != "done":
            return "busy"
        if time.monotonic() - cooldown.get(chat_id, -1e9) < COOLDOWN_SECS:
            return "cool"
        return None

    def get_game(c: CallbackQuery, gid: int) -> Game | None:
        g = games.get(c.message.chat.id)
        return g if g and g.gid == gid and g.state != "done" else None

    # ── الأوامر ───────────────────────────────────────────
    @msgs.message(Command("mafia"))
    async def cmd_mafia(m: Message):
        await start_from_message(m)

    async def start_from_message(m: Message) -> None:
        L = db.group_lang(m.chat.id)
        if not m.from_user or m.sender_chat is not None:
            return
        db.touch_group(m.chat.id, m.chat.title)
        why = busy_or_cool(m.chat.id)
        if why:
            await reply_anchored(m, t(L, "mf_busy" if why == "busy" else "mf_cool"))
            return
        db.upsert_user(m.from_user.id, m.from_user.full_name)
        thread = m.message_thread_id if getattr(m, "is_topic_message", False) else None
        g = new_game(m.chat.id, "group", m.from_user.id, m.from_user.full_name, anchor_id(m), thread, L)
        tag_comment_thread(g, m)
        await open_lobby(m.bot, g)

    ctx.start_hooks["mafia"] = start_from_message      # رابط «أضف البوت لمجموعتك» من بطاقة النهاية يبدأ لعبة مافيا مباشرة

    @cbs.callback_query(F.data == "mf:new")
    async def cb_new_from_menu(c: CallbackQuery):
        """زر المافيا من قائمة /play في المجموعة."""
        L = db.group_lang(c.message.chat.id)
        why = busy_or_cool(c.message.chat.id)
        if why:
            await c.answer(t(L, "mf_busy" if why == "busy" else "mf_cool"), show_alert=True)
            return
        await c.answer()
        db.upsert_user(c.from_user.id, c.from_user.full_name)
        g = new_game(c.message.chat.id, "group", c.from_user.id, c.from_user.full_name, anchor_id(c.message),
                     c.message.message_thread_id if getattr(c.message, "is_topic_message", False) else None, L)
        tag_comment_thread(g, c.message)
        await open_lobby(c.bot, g)

    # ── أزرار الانتظار والتحكم ────────────────────────────
    @cbs.callback_query(F.data.regexp(r"^mf:l:\d+$"))
    async def cb_leave(c: CallbackQuery):
        L = db.group_lang(c.message.chat.id)
        g = get_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_gone"), show_alert=True)
            return
        uid = c.from_user.id
        if uid not in g.players:
            await c.answer(t(L, "mf_not_in"))
            return
        if g.state == "lobby":
            g.players.pop(uid)
            g.dirty = True
            await c.answer(t(L, "mf_left_toast"))
            return
        await c.answer(t(L, "mf_no_quit"), show_alert=True)      # لا انسحاب أثناء اللعب: البوت يكمل بالنيابة

    # ── الانضمام: رابط يفتح الخاص مع البوت (يثبت أن اللاعب فتح البوت) ──
    @pm.message(CommandStart(deep_link=True, magic=F.args == "mfh"))
    async def on_help_start(m: Message):
        """شرح اللعبة في الخاص: رسالة مفصلة من زر «شرح اللعبة» في رسالة البدء."""
        L = db.get_lang(m.from_user.id)
        db.upsert_user(m.from_user.id, m.from_user.full_name)
        await m.answer(t(L, "mf_help_long"), parse_mode="HTML",
                       reply_markup=kb([btn(t(L, "mf_help_roles_btn"), "mf:hr")]))

    @pm.callback_query(F.data == "mf:hl")
    async def cb_help_long(c: CallbackQuery):
        """«كيف ألعب؟» من رسالة الانضمام في الخاص."""
        L = db.get_lang(c.from_user.id)
        await c.answer()
        await c.message.answer(t(L, "mf_help_long"), parse_mode="HTML",
                               reply_markup=kb([btn(t(L, "mf_help_roles_btn"), "mf:hr")]))

    @pm.callback_query(F.data.regexp(r"^mf:lp:\d+$"))
    async def cb_leave_dm(c: CallbackQuery):
        """الانسحاب من الخاص (زر رسالة الانضمام)."""
        L = db.get_lang(c.from_user.id)
        gid, uid = int(c.data.split(":")[2]), c.from_user.id
        g = next((x for x in games.values() if x.gid == gid and x.state != "done"), None)
        if not g:
            await c.answer(t(L, "mf_gone"), show_alert=True)
            return
        if uid not in g.players:
            await c.answer(t(L, "mf_not_in"))
            return
        if g.state != "lobby":
            await c.answer(t(L, "mf_no_quit"), show_alert=True)  # لا انسحاب أثناء اللعب: البوت يكمل بالنيابة
            return
        await c.answer()
        try:                                                     # تأكيد قبل الانسحاب
            await c.message.edit_reply_markup(reply_markup=kb([btn(t(L, "mf_leave_yes"), f"mf:ly:{gid}", style="danger"),
                                                               btn(t(L, "mf_leave_no"), f"mf:ln:{gid}")]))
        except Exception:  # noqa: BLE001
            pass

    @pm.callback_query(F.data.regexp(r"^mf:ln:\d+$"))
    async def cb_leave_cancel(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = next((x for x in games.values() if x.gid == int(c.data.split(":")[2]) and x.state != "done"), None)
        await c.answer()
        if g:
            try:
                await c.message.edit_reply_markup(reply_markup=kb(*await join_dm_rows(c.bot, g, L)))
            except Exception:  # noqa: BLE001
                pass

    @pm.callback_query(F.data.regexp(r"^mf:ly:\d+$"))
    async def cb_leave_confirmed(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        gid, uid = int(c.data.split(":")[2]), c.from_user.id
        g = next((x for x in games.values() if x.gid == gid and x.state != "done"), None)
        if not g:
            await c.answer(t(L, "mf_gone"), show_alert=True)
            return
        if uid not in g.players:
            await c.answer(t(L, "mf_not_in"))
            return
        if g.state != "lobby":
            await c.answer(t(L, "mf_no_quit"), show_alert=True)
            return
        g.players.pop(uid)
        g.dirty = True
        await c.answer(t(L, "mf_left_toast"))
        try:
            await c.message.edit_reply_markup(reply_markup=None)
        except Exception:  # noqa: BLE001
            pass

    @pm.callback_query(F.data == "mf:hr")
    async def cb_help_roles(c: CallbackQuery):
        await c.answer()
        await c.message.answer(t(db.get_lang(c.from_user.id), "mf_help_roles"), parse_mode="HTML")

    @pm.message(CommandStart(deep_link=True, magic=F.args.startswith("mfn_")))
    async def on_sub_start(m: Message, command: CommandObject):
        L = db.get_lang(m.from_user.id)
        try:
            chat = int(command.args[4:])
        except (TypeError, ValueError):
            return
        db.set_setting(SUB_KEY.format(chat=chat, uid=m.from_user.id), "1")
        try:
            await m.answer(t(L, "mf_sub_ok"), parse_mode="HTML")
        except TelegramForbiddenError:
            db.set_setting(SUB_KEY.format(chat=chat, uid=m.from_user.id), "0")

    @pm.message(CommandStart(deep_link=True, magic=F.args.startswith("mf_")))
    async def on_join_start(m: Message):
        try:
            await _join_from_start(m)
        except TelegramForbiddenError:                      # حظر البوت أثناء الانضمام: لا ردّ ممكن، فلا يبقى لاعبًا لا يصله شيء
            try:
                gid = int((m.text or "").split("mf_", 1)[1].split()[0])
                g = next((x for x in games.values() if x.gid == gid), None)
                if g and g.state == "lobby" and g.players.pop(m.from_user.id, None):
                    g.dirty = True
            except (IndexError, ValueError):
                pass

    async def join_dm_rows(bot: Bot, g: Game, L: str) -> list:
        """أزرار رسالة الانضمام في الخاص: [ادعُ أصدقاءك | انسحب] ثم [كيف ألعب | مكان النقاش]."""
        leave = btn(t(L, "mf_leave"), f"mf:lp:{g.gid}", style="danger")
        first = []
        if g.me:                                             # ادعُ أصدقاءك: يفتح قائمة المشاركة برابط الانضمام لهذه اللعبة
            join_url = f"https://t.me/{g.me}?start=mf_{g.gid}"
            first.append(btn(t(L, "mf_invite_btn"), url=f"https://t.me/share/url?url={quote(join_url, safe='')}&text={quote(t(L, 'mf_invite_text'), safe='')}", style="primary"))
        first.append(leave)
        second = [btn(t(L, "mf_help_btn"), "mf:hl")]
        if g.discuss_url:                                    # القناة: يودي لتعليقات المنشور
            second.append(btn(t(L, "btn_go_discuss"), url=g.discuss_url))
        else:                                                # المجموعة: يودي لرسالة اللعبة في المجموعة
            for row in await msg_rows(bot, g.chat_id, g.live, "btn_go_discuss", L):
                second += list(row)
        return [first, second]

    async def _join_from_start(m: Message):
        L = db.get_lang(m.from_user.id)
        db.upsert_user(m.from_user.id, m.from_user.full_name)
        try:
            gid = int((m.text or "").split("mf_", 1)[1].split()[0])
        except (IndexError, ValueError):
            await m.answer(t(L, "mf_gone"))
            return
        g = next((x for x in games.values() if x.gid == gid), None)
        if not g or g.state != "lobby":
            await m.answer(t(L, "mf_gone"))
            return
        uid = m.from_user.id
        if uid in g.players:
            await m.answer(t(L, "mf_already"))
            return
        if len(g.players) >= M.MAX_PLAYERS:
            await m.answer(t(L, "mf_full"))
            return
        if M.name_taken([p.name for p in g.players.values()], m.from_user.full_name):
            await m.answer(t(L, "name_taken", name=esc(m.from_user.full_name)), parse_mode="HTML")
            return
        g.players[uid] = Player(uid, m.from_user.full_name)
        g.dirty = True
        rows = await join_dm_rows(m.bot, g, L)
        await m.answer(t(L, "mf_joined_dm"), parse_mode="HTML", reply_markup=kb(*rows))
        if uid in ROLE_PICKERS:                              # لاعب مميّز: رسالة خاصة لاختيار الفريق قبل انتهاء الوقت
            await m.answer(t(L, "mf_pick_team"), parse_mode="HTML", reply_markup=pick_team_kb(g, L))
        if len(g.players) == M.MAX_PLAYERS:                 # اكتمل الحد الأقصى: تبدأ اللعبة مباشرة
            g.start_now = True
        elif len(g.players) == M.MIN_PLAYERS:                 # اكتمل الحد الأدنى: المضيف يُبلَّغ مرة واحدة ويقدر يبدأ
            Lh = db.get_lang(g.host_id)
            try:
                if not g.host_quiet:
                    await m.bot.send_message(g.host_id, t(Lh, "mf_ready_host", n=len(g.players)), parse_mode="HTML",
                                             reply_markup=kb([btn(t(Lh, "mf_start"), f"mf:s:{g.gid}", style="success")]))
            except TelegramAPIError:
                pass

    # ── إعدادات المضيف في الخاص ──────────────────────────
    def host_game(c: CallbackQuery, gid: int) -> Game | None:
        g = next((x for x in games.values() if x.gid == gid), None)
        return g if g and g.state == "lobby" and c.from_user.id == g.host_id else None

    @pm.callback_query(F.data.regexp(r"^mf:k:\d+:[-+0]$"))
    async def cb_killers(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, op = c.data.split(":")
        g = host_game(c, int(gid))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        g.auto = False
        if op == "+":
            g.killers = min(g.killers + 1, max(1, min(M.MAX_KILLERS, (len(g.players) - 2) // 2)))
        elif op == "-":
            g.killers = max(1, g.killers - 1)
        g.dirty = True
        await c.answer()
        await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^mf:r:\d+:(detective|doctor|mayor|joker|sniper|journalist|cursed|judge|poisoner|shaman)$"))
    async def cb_roles(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, role = c.data.split(":")
        g = host_game(c, int(gid))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        g.auto = False
        if role in g.specials:
            g.specials.remove(role)
        else:
            g.specials.append(role)
        g.dirty = True
        await c.answer()
        await push_config(c.bot, g)

    def role_line(g: Game, uid: int) -> str:
        L = g.lang
        return t(L, "mf_role_shown", role=t(L, "mf_r_" + g.players[uid].role))

    @pm.callback_query(F.data.regexp(r"^mf:ar:\d+$"))
    async def cb_owner_roles(c: CallbackQuery):
        """مالك البوت فقط: قائمة أدوار اللاعبين الحاليين."""
        L = db.get_lang(c.from_user.id)
        if not ctx.is_admin(c.from_user.id):
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        g = next((x for x in games.values() if x.gid == int(c.data.split(":")[2])), None)
        if not g:
            await c.answer(t(L, "mf_late"), show_alert=True)
            return
        await c.answer()
        w = OWNER_W.get(g.gid)
        if w is None:
            w = OWNER_W[g.gid] = owner_view.Watch(
                c.bot, lambda g=g: [(p.role, p.name, p.alive) for p in g.players.values() if p.role],
                lambda g=g: g.state == "done" or g.gone, f"mf:ar:{g.gid}")
        text = owner_view.render(L, w.snapshot())
        try:                                                # تتحول الرسالة نفسها إلى القائمة، وتتحدث تلقائيًا
            await c.message.edit_text(text, parse_mode="HTML", reply_markup=w.markup(L))
        except TelegramAPIError:
            pass
        w.add(c.message.chat.id, c.message.message_id, L, text)

    def pick_team_kb(g: Game, L: str):
        return kb([btn(t(L, "mf_pick_town"), f"mf:pt:{g.gid}:t"), btn(t(L, "mf_pick_mafia"), f"mf:pt:{g.gid}:m")],
                  [btn(t(L, "mf_pick_random"), f"mf:pt:{g.gid}:r")])

    def picker_game(c: CallbackQuery, gid: int) -> Game | None:
        g = next((x for x in games.values() if x.gid == gid), None)
        return g if g and g.state == "lobby" and c.from_user.id in g.players and c.from_user.id in ROLE_PICKERS else None

    @pm.callback_query(F.data.regexp(r"^mf:pt:\d+:[tmr]$"))
    async def cb_pick_team(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, team = c.data.split(":")
        g = picker_game(c, int(gid))
        if not g:
            await c.answer(t(L, "mf_pick_closed"), show_alert=True)
            return
        if team == "r":
            g.role_pref.pop(c.from_user.id, None)
            await c.answer()
            await c.message.edit_text(t(L, "mf_pick_done_random"), parse_mode="HTML", reply_markup=pick_team_kb(g, L))
            return
        order = M.MAFIA_ORDER if team == "m" else M.TOWN_ORDER
        rows = [[btn(ICON[r] + " " + t(L, "mf_r_" + r), f"mf:pr:{g.gid}:{r}")] for r in order]
        rows.append([btn(t(L, "mf_pick_any"), f"mf:pr:{g.gid}:{'team_m' if team == 'm' else 'team_t'}")])
        rows.append([btn(t(L, "mf_pick_back"), f"mf:pt:{g.gid}:b0")])
        await c.answer()
        await c.message.edit_text(t(L, "mf_pick_role_mafia" if team == "m" else "mf_pick_role_town"), parse_mode="HTML", reply_markup=kb(*rows))

    @pm.callback_query(F.data.regexp(r"^mf:pt:\d+:b0$"))
    async def cb_pick_back(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = picker_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_pick_closed"), show_alert=True)
            return
        await c.answer()
        await c.message.edit_text(t(L, "mf_pick_team"), parse_mode="HTML", reply_markup=pick_team_kb(g, L))

    @pm.callback_query(F.data.regexp(r"^mf:pr:\d+:[a-z_]+$"))
    async def cb_pick_role(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, role = c.data.split(":")
        g = picker_game(c, int(gid))
        if not g:
            await c.answer(t(L, "mf_pick_closed"), show_alert=True)
            return
        if role in ("team_m", "team_t"):
            g.role_pref[c.from_user.id] = "team:mafia" if role == "team_m" else "team:town"
            label = t(L, "mf_pick_any_mafia" if role == "team_m" else "mf_pick_any_town")
        elif role in M.ROLES:
            g.role_pref[c.from_user.id] = role
            label = ICON[role] + " " + t(L, "mf_r_" + role)
        else:
            await c.answer()
            return
        await c.answer()
        await c.message.edit_text(t(L, "mf_pick_done", pick=label), parse_mode="HTML", reply_markup=pick_team_kb(g, L))

    @pm.callback_query(F.data.regexp(r"^mf:hd:\d+$"))
    async def cb_cfg_header(c: CallbackQuery):
        await c.answer()                                      # عنوان قسم في الإعدادات: لا يفعل شيئًا

    @pm.callback_query(F.data.regexp(r"^mf:hq:\d+$"))
    async def cb_hostquiet_cfg(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        g.host_quiet = not g.host_quiet
        g.dirty = True
        await c.answer(t(L, "mf_hostquiet_on" if g.host_quiet else "mf_hostquiet_off"), show_alert=True)
        await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^mf:sv:\d+$"))
    async def cb_showvotes_cfg(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        g.show_votes = not g.show_votes
        g.dirty = True
        await c.answer()
        await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^mf:rd:\d+$"))
    async def cb_reveal_cfg(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        g.reveal_death = not g.reveal_death
        g.dirty = True
        await c.answer()
        await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^mf:to:\d+$"))
    async def cb_times_toggle(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        g.times_open = not g.times_open
        g.dirty = True
        await c.answer()
        await push_config(c.bot, g)

    # ── المالك: تحديد أدوار لاعبين قبل البدء ─────────────────
    def forced_roles_preview(g: Game) -> list[str]:
        """الأدوار المهمة (بلا المواطن) كما ستظهر بعدد اللاعبين الحالي."""
        n = max(M.MIN_PLAYERS, len(g.players))
        k, sp = M.auto_config(n) if g.auto else (g.killers, list(g.specials))
        out = ["killer"]
        if k >= M.SILENCER_KILLERS:
            out.append("silencer")
        if k >= M.BOSS_KILLERS:
            out.append("boss")
        if k >= M.SEER_KILLERS:
            out.append("seer")
        return out + [r for r in SPECIAL_ORDER if r in sp]

    def owner_game(c: CallbackQuery, gid: int) -> Game | None:
        g = host_game(c, gid)
        return g if g and ctx.is_owner(c.from_user.id) else None

    def forced_view(g: Game, L: str):
        roles = forced_roles_preview(g)
        rows = []
        for r in roles:
            who = [g.players[u].name for u, rr in g.forced.items() if rr == r and u in g.players]
            label = f"{ICON.get(r, '')} {t(L, 'mf_r_' + r)}" + (f": {', '.join(who)}" if who else "")
            rows.append([btn(("✅ " if who else "") + label[:60], f"mf:fp:{g.gid}:{r}")])
        return t(L, "mf_force_title", n=len(g.players)), kb(*rows)

    async def send_forced(bot: Bot, g: Game) -> None:
        text, markup = forced_view(g, db.get_lang(g.host_id))
        try:
            m = await bot.send_message(g.host_id, text, parse_mode="HTML", reply_markup=markup)
            g.force_msg, g.force_n = m.message_id, len(g.players)
        except TelegramAPIError:
            pass

    async def refresh_forced(bot: Bot, g: Game) -> None:
        """انضم أو خرج لاعب: تُعدَّل رسالة تحديد الأدوار (العدد والأدوار المتاحة) في مكانها."""
        if not g.force_msg or g.force_n == len(g.players):
            return
        g.force_n = len(g.players)
        text, markup = forced_view(g, db.get_lang(g.host_id))
        try:
            await bot.edit_message_text(text, chat_id=g.host_id, message_id=g.force_msg, parse_mode="HTML", reply_markup=markup)
        except TelegramAPIError:
            pass

    async def show_forced(c: CallbackQuery, g: Game, new: bool = False) -> None:
        L = db.get_lang(c.from_user.id)
        text, markup = forced_view(g, L)
        try:
            if new:                                       # رسالة منفصلة عن رسالة الإعدادات
                await c.message.answer(text, parse_mode="HTML", reply_markup=markup)
            else:
                await c.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
        except TelegramAPIError:
            pass

    @pm.callback_query(F.data.regexp(r"^mf:fr:\d+$"))
    async def cb_force_roles(c: CallbackQuery):
        g = owner_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(db.get_lang(c.from_user.id), "mf_host_only"), show_alert=True)
            return
        await c.answer()
        await show_forced(c, g, new=True)

    @pm.callback_query(F.data.regexp(r"^mf:fv:\d+$"))
    async def cb_force_view(c: CallbackQuery):
        g = owner_game(c, int(c.data.split(":")[2]))
        await c.answer()
        if g:
            await show_forced(c, g)

    @pm.callback_query(F.data.regexp(r"^mf:fp:\d+:[a-z]+$"))
    async def cb_force_pick(c: CallbackQuery):
        _, _, gid, role = c.data.split(":")
        g = owner_game(c, int(gid))
        if not g or role not in M.ROLES or role == "citizen":
            await c.answer(t(db.get_lang(c.from_user.id), "mf_host_only"), show_alert=True)
            return
        L = db.get_lang(c.from_user.id)
        await c.answer()
        ps = [q for q in g.players.values() if g.forced.get(q.uid, role) == role]     # من أخذ دورًا آخر لا يظهر هنا
        rows = [[btn(("✅ " if g.forced.get(q.uid) == role else "") + q.name[:24], f"mf:fs:{g.gid}:{role}:{q.uid}") for q in ps[i:i + 2]]
                for i in range(0, len(ps), 2)]
        rows.append([btn(t(L, "mf_force_clear"), f"mf:fs:{g.gid}:{role}:0"), btn(t(L, "mf_back_cfg"), f"mf:fv:{g.gid}")])
        try:
            await c.message.edit_text(t(L, "mf_force_pick", role=f"{ICON.get(role, '')} {t(L, 'mf_r_' + role)}"), parse_mode="HTML",
                                      reply_markup=kb(*rows))
        except TelegramAPIError:
            pass

    @pm.callback_query(F.data.regexp(r"^mf:fs:\d+:[a-z]+:\d+$"))
    async def cb_force_set(c: CallbackQuery):
        _, _, gid, role, uid = c.data.split(":")
        g = owner_game(c, int(gid))
        if not g or role not in M.ROLES or role == "citizen":
            await c.answer(t(db.get_lang(c.from_user.id), "mf_host_only"), show_alert=True)
            return
        uid = int(uid)
        await c.answer()
        if uid == 0 or role != "killer":
            for u in [u for u, r in g.forced.items() if r == role]:
                g.forced.pop(u, None)                   # لكل دور شخص واحد (القاتل يجوز أكثر من واحد)
        if uid and uid in g.players:
            g.forced[uid] = role                        # واللاعب له دور واحد فقط
        await show_forced(c, g)

    @pm.callback_query(F.data.regexp(r"^mf:fb:\d+$"))
    async def cb_force_back(c: CallbackQuery):
        g = owner_game(c, int(c.data.split(":")[2]))
        await c.answer()
        if g:
            g.force_msg = 0
        try:
            await c.message.delete()
        except TelegramAPIError:
            pass
        if g:
            await push_config(c.bot, g)                   # يحدّث عدد الأدوار المعيّنة في زر الإعدادات

    # ── المضيف: طرد لاعب أثناء اللعبة (غش أو إفساد) ─────────────
    class KickFlow(StatesGroup):
        reason = State()

    def kick_game(c_or_m, gid: int) -> Game | None:
        g = next((x for x in games.values() if x.gid == gid), None)
        uid = c_or_m.from_user.id
        return g if g and g.host_id == uid and (g.state in ("night", "day", "joker") or g.panel) and g.state != "done" and not g.gone else None

    @pm.callback_query(F.data.regexp(r"^mf:kk:\d+$"))
    async def cb_kick_menu(c: CallbackQuery, state: FSMContext):
        L = db.get_lang(c.from_user.id)
        g = kick_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        await c.answer()
        await state.clear()
        g.cfg_msg = c.message.message_id
        cand = [p for p in alive_players(g) if p.uid != g.host_id]
        rows = [[btn(p.name[:24], f"mf:kp:{g.gid}:{p.uid}") for p in cand[i:i + 2]] for i in range(0, len(cand), 2)]
        rows.append([btn(t(L, "mf_back_cfg"), f"mf:kb:{g.gid}")])
        try:
            await c.message.edit_text(t(L, "mf_kick_warn"), parse_mode="HTML", reply_markup=kb(*rows))
        except TelegramAPIError:
            pass

    @pm.callback_query(F.data.regexp(r"^mf:kb:\d+$"))
    async def cb_kick_back(c: CallbackQuery, state: FSMContext):
        await state.clear()
        await c.answer()
        g = next((x for x in games.values() if x.gid == int(c.data.split(":")[2]) and x.host_id == c.from_user.id), None)
        if g:
            await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^mf:kp:\d+:\d+$"))
    async def cb_kick_pick(c: CallbackQuery, state: FSMContext):
        L = db.get_lang(c.from_user.id)
        _, _, gid, uid = c.data.split(":")
        g = kick_game(c, int(gid))
        v = g.players.get(int(uid)) if g else None
        if not g or not v or not v.alive or v.uid == g.host_id:
            await c.answer(t(L, "mf_bad_target"), show_alert=True)
            return
        await c.answer()
        await state.set_state(KickFlow.reason)
        await state.update_data(gid=g.gid, uid=v.uid)
        g.cfg_msg = c.message.message_id
        try:
            await c.message.edit_text(t(L, "mf_kick_ask", name=esc(v.name)), parse_mode="HTML",
                                      reply_markup=kb([btn(t(L, "mf_back_cfg"), f"mf:kb:{g.gid}")]))
        except TelegramAPIError:
            pass

    @pm.message(KickFlow.reason, F.text)
    async def on_kick_reason(m: Message, state: FSMContext):
        L = db.get_lang(m.from_user.id)
        data = await state.get_data()
        g = kick_game(m, int(data.get("gid", 0)))
        v = g.players.get(int(data.get("uid", 0))) if g else None
        reason = (m.text or "").strip()
        if not g or not v or not v.alive:
            await state.clear()
            await m.answer(t(L, "mf_late"))
            return
        if not reason or reason.startswith("/") or len(reason) > 120:
            await m.answer(t(L, "mf_kick_bad_reason"))
            return
        await state.clear()
        v.alive, v.absent = False, True                              # يخرج من اللعبة ولا تُحتسب له نتيجة
        g.votes.pop(v.uid, None)
        g.night_picks.pop(v.uid, None)
        try:
            await m.delete()
        except TelegramAPIError:
            pass
        text = t(g.lang, "mf_kicked", name=esc(v.name), reason=esc(reason))
        await show(m.bot, g, text, None)
        await post_discuss(m.bot, g, text)
        if g.scope == "channel":
            await flush_news(m.bot, g)                               # أخبار الجولة تصل الجميع في الخاص فورًا
        else:
            await asyncio.gather(*(dm(m.bot, q.uid, t(db.get_lang(q.uid), "mf_kicked", name=esc(v.name), reason=esc(reason)))
                                   for q in g.players.values() if (g.gid, q.uid) not in MUTED))
        g.dirty = True
        save_state(g)
        await push_config(m.bot, g)

    @pm.callback_query(F.data.regexp(r"^mf:cu:\d+$"))
    async def cb_custom(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        g.auto = False
        g.dirty = True
        await c.answer()
        await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^mf:a:\d+$"))
    async def cb_auto(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        g.auto = True
        g.killers, g.specials = M.auto_config(max(M.MIN_PLAYERS, len(g.players)))
        g.dirty = True
        await c.answer()
        await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^mf:tm:\d+:(lobby|night|discuss|day):[-+0]$"))
    async def cb_times(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, kind, op = c.data.split(":")
        g = host_game(c, int(gid))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        lo, hi, step = TIMES[kind]
        attr = {"lobby": "lobby_secs", "night": "night_secs", "discuss": "discuss_secs", "day": "day_secs"}[kind]
        if op != "0":
            cur = getattr(g, attr)
            setattr(g, attr, max(lo, min(hi, cur + (step if op == "+" else -step))))
        g.dirty = True
        await c.answer()
        if op != "0":
            await push_config(c.bot, g)

    @pm.callback_query(F.data.regexp(r"^mf:s:\d+$"))
    async def cb_start(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        if len(g.players) < M.MIN_PLAYERS:
            await c.answer(t(L, "mf_too_few", min=M.MIN_PLAYERS), show_alert=True)
            return
        try:
            if g.auto:
                g.killers, g.specials = M.auto_config(len(g.players))
            M.Config(killers=g.killers, specials=list(g.specials)).validate(len(g.players))
        except M.ConfigError as e:
            await c.answer(str(e)[:190], show_alert=True)     # أخطاء الإعداد بالعربي أصلاً وتشرح المطلوب
            return
        g.start_now = True
        await c.answer(t(L, "mf_starting"))

    @pm.callback_query(F.data.regexp(r"^mf:x:\d+$"))             # من الخاص (زر المضيف في رسالته الخاصة)
    @cbs.callback_query(F.data.regexp(r"^mf:x:\d+$"))            # ومن المجموعات والقنوات
    async def cb_cancel(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        g = next((x for x in games.values() if x.gid == int(c.data.split(":")[2])), None)
        if not g or c.from_user.id != g.host_id:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        await c.answer()
        if g.task:
            g.user_stop = True
            g.task.cancel()

    @cbs.callback_query(F.data.regexp(r"^mf:jk:\d+:\d+$"))
    async def cb_joker_pick(c: CallbackQuery):
        L = db.group_lang(c.message.chat.id)
        _, _, gid, tgt = c.data.split(":")
        g = get_game(c, int(gid))
        if not g or g.state != "joker" or g.joker_pick is not None:
            await c.answer(t(L, "mf_late"), show_alert=True)
            return
        presser = g.players.get(c.from_user.id)
        target = int(tgt)
        if not presser:
            await c.answer(t(L, "mf_not_player"), show_alert=True)
            return
        if presser.uid != g.joker_uid:                  # المجنون (حتى بعد طرده) هو الذي يختار من يسحبه
            await c.answer(t(L, "mf_not_yours"), show_alert=True)
            return
        if target == presser.uid or target not in g.players or not g.players[target].alive:
            await c.answer(t(L, "mf_bad_target"), show_alert=True)
            return
        if True:                                                  # تأكيد خاص قبل السحب (لا رجعة فيه)
            Lj = db.get_lang(presser.uid)
            try:
                await c.bot.send_message(presser.uid, t(Lj, "mf_confirm_joker", name=esc(g.players[target].name)), parse_mode="HTML",
                                         protect_content=True, reply_markup=kb([btn(t(Lj, "mf_confirm_yes"), f"mf:jc:{g.gid}:{target}"),
                                                                                btn(t(Lj, "mf_confirm_no"), f"mf:jb:{g.gid}:0")]))
                await c.answer(t(Lj, "mf_confirm_joker_sent"), show_alert=True)
                return
            except TelegramAPIError:
                pass                                              # لا خاص مفتوح: نكمل الاختيار مباشرة
        g.joker_pick = target
        await c.answer()

    @pm.callback_query(F.data.regexp(r"^mf:jb:\d+:0$"))
    async def cb_joker_back(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        try:
            await c.message.edit_text(t(L, "mf_confirm_joker_back"), parse_mode="HTML")
        except TelegramAPIError:
            pass
        await c.answer()

    @pm.callback_query(F.data.regexp(r"^mf:jc:\d+:\d+$"))
    async def cb_joker_confirm(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, tgt = c.data.split(":")
        g = next((x for x in games.values() if x.gid == int(gid)), None)
        target = int(tgt)
        if (not g or g.state != "joker" or g.joker_pick is not None or c.from_user.id != g.joker_uid
                or target not in g.players or not g.players[target].alive):
            await c.answer(t(L, "mf_late"), show_alert=True)
            return
        g.joker_pick = target
        try:
            await c.message.edit_text(t(L, "mf_confirm_joker_done", name=esc(g.players[target].name)), parse_mode="HTML")
        except TelegramAPIError:
            pass
        await c.answer()

    async def announce_start_comments(bot: Bot, g: "Game", L: str) -> None:
        """إشعار بدء لعبة جديدة في تعليقات منشور القناة مع زر يودي للوبي (البدء الأول والإعادة التلقائية/اليدوية)."""
        if not (g.discuss_post or g.discuss_group):
            return
        start_btn = kb([btn("🎮 اللعبة", url=f"https://t.me/{g.me}?start=mf_{g.gid}")]) if g.me else None
        result = await post_discuss(bot, g, t(L, "mf_started_post"), start_btn, photo="mafia_start.jpg")
        if not result and g.discuss_group:                              # تعذّر الرد على المنشور: نرسل في مجموعة التعليقات نفسها (لا في القناة)
            try:
                await bot.send_message(g.discuss_group, t(L, "mf_started_post"), parse_mode="HTML", reply_markup=start_btn)
            except TelegramAPIError:
                pass

    async def announce_last_call(bot: Bot, g: "Game") -> None:
        """«باقي دقيقة ونبدأ»: رسالة في تعليقات منشور القناة مع زر يودي للوبي."""
        if not (g.discuss_post or g.discuss_group) or not g.me:
            return
        L = g.lang
        ps = list(g.players.values())
        shown = "\n".join(f"• {esc(q.name)}" for q in ps[:40]) + (f"\n… +{len(ps) - 40}" if len(ps) > 40 else "")
        text = t(L, "mf_last_call") + ("\n\n" + t(L, "mf_last_list", n=len(ps)) + ("\n" + shown if ps else ""))
        btn_join = kb([btn("🎮 اللعبة", url=f"https://t.me/{g.me}?start=mf_{g.gid}")])
        result = await post_discuss(bot, g, text, btn_join, photo="mafia_start.jpg")
        if not result and g.discuss_group:
            try:
                await bot.send_message(g.discuss_group, text, parse_mode="HTML", reply_markup=btn_join)
            except TelegramAPIError:
                pass

    async def start_rematch(bot: Bot, gid: int) -> bool:
        """لعبة جديدة في نفس رسالة النتيجة (بنفس الإعدادات). تُستعمل من زر «إعادة اللعبة» ومن التكرار التلقائي."""
        info = REMATCH.pop(gid, None)
        if not info:
            return False
        cur = games.get(info["chat_id"])
        if cur and cur.state != "done":
            return False
        g = new_game(info["chat_id"], info["scope"], info["host_id"], info["host_name"], None, info["thread"], info["lang"])
        g.discuss_url, g.discuss_post, g.discuss_group = info["discuss_url"], info["discuss_post"], info["discuss_group"]
        g.chat_username, g.discuss_line = info["chat_username"], info["discuss_line"]
        for k, v in info.get("cfg", {}).items():              # نفس إعدادات اللعبة السابقة
            setattr(g, k, list(v) if isinstance(v, list) else v)
        g.from_rematch = True
        g.repeat = max(0, info.get("repeat", 0) - 1) if info.get("auto_run") else info.get("repeat", 0)
        g.live = info["mid"]                                  # نفس الرسالة تتحول إلى اللوبي
        await open_lobby(bot, g)
        if g.scope == "channel":
            await announce_start_comments(bot, g, g.lang)
        # من شارك في اللعبة السابقة يوصله إشعار خاص فيه زر الانضمام للعبة الجديدة
        join_url = f"https://t.me/{g.me}?start=mf_{g.gid}"
        for uid in info.get("players", []):
            if uid == info["host_id"] and (info.get("by_host") or info.get("cfg", {}).get("host_quiet")):
                continue
            try:
                await bot.send_message(uid, t(db.get_lang(uid), "mf_rematch_notice"), parse_mode="HTML",
                                       reply_markup=kb([btn(t(db.get_lang(uid), "mf_join"), url=join_url, style="success")]))
            except TelegramAPIError:
                pass
        return True

    async def auto_repeat(bot: Bot, gid: int) -> None:
        """بعد انتهاء اللعبة بـ 15 ثانية تبدأ لعبة جديدة تلقائيًا (إن لم يضغط أحد «إعادة اللعبة» قبلها)."""
        await asyncio.sleep(AUTO_REPEAT_SECS)
        info = REMATCH.get(gid)
        if not info:
            return
        info["auto_run"] = True
        if not await start_rematch(bot, gid):
            REMATCH[gid] = info                              # كانت هناك لعبة جارية: يبقى زر الإعادة اليدوي

    @cbs.callback_query(F.data.regexp(r"^mf:re:\d+$"))
    async def cb_rematch(c: CallbackQuery):
        """إعادة اللعبة: من بدأ اللعبة فقط، وتبدأ لعبة جديدة في نفس الرسالة."""
        L = db.group_lang(c.message.chat.id)
        gid = int(c.data.split(":")[2])
        info = REMATCH.get(gid)
        if not info:
            await c.answer(t(L, "mf_late"), show_alert=True)
            return
        if c.from_user.id != info["host_id"]:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        cur = games.get(info["chat_id"])
        if cur and cur.state != "done":
            await c.answer(t(L, "mf_busy"), show_alert=True)
            return
        info["by_host"] = True
        await c.answer()
        await start_rematch(c.bot, gid)

    @pm.callback_query(F.data.regexp(r"^mf:re:\d+$"))
    async def cb_rematch_private(c: CallbackQuery):
        """إعادة اللعبة من نتيجة المضيف في الخاص: نفس لوبي النتيجة في القروب/القناة يتحول للعبة جديدة."""
        L = db.get_lang(c.from_user.id)
        gid = int(c.data.split(":")[2])
        info = REMATCH.get(gid)
        if not info:
            await c.answer(t(L, "mf_late"), show_alert=True)
            return
        if c.from_user.id != info["host_id"]:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        cur = games.get(info["chat_id"])
        if cur and cur.state != "done":
            await c.answer(t(L, "mf_busy"), show_alert=True)
            return
        info["by_host"] = True
        await c.answer(t(L, "mf_rematch_started"), show_alert=True)
        try:                                                # يزول الزر بعد الضغط
            rows = [r for r in (c.message.reply_markup.inline_keyboard if c.message.reply_markup else [])
                    if not any(b.callback_data == c.data for b in r)]
            await c.message.edit_reply_markup(reply_markup=kb(*rows) if rows else None)
        except TelegramAPIError:
            pass
        await start_rematch(c.bot, gid)

    @pm.callback_query(F.data.regexp(r"^mf:rp:\d+(:[-+0])?$"))
    async def cb_repeat(c: CallbackQuery):
        """المضيف: عدد مرات التكرار التلقائي بعد كل لعبة (➖/➕ من 0 «بدون» إلى MAX_REPEAT)."""
        L = db.get_lang(c.from_user.id)
        g = host_game(c, int(c.data.split(":")[2]))
        if not g:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        step = c.data.rsplit(":", 1)[1] if c.data.count(":") >= 3 else "+"
        new = max(0, min(MAX_REPEAT, g.repeat + (1 if step == "+" else -1 if step == "-" else 0)))
        if new == g.repeat:                                     # لا تغيير (الزر الأوسط أو الحد الأدنى/الأقصى): لا نعيد رسم الرسالة
            await c.answer(t(L, "mf_repeat_set", n=t(L, "mf_repeat_off") if not g.repeat else f"×{g.repeat}"))
            return
        g.repeat = new
        await c.answer(t(L, "mf_repeat_set", n=t(L, "mf_repeat_off") if not g.repeat else f"×{g.repeat}"))
        await push_config(c.bot, g)

    @cbs.callback_query(F.data.regexp(r"^mf:v:\d+:\d+$"))
    async def cb_vote(c: CallbackQuery):
        L = db.group_lang(c.message.chat.id)
        _, _, gid, tgt = c.data.split(":")
        g = get_game(c, int(gid))
        if not g or g.state != "day":
            await c.answer(t(L, "mf_late"), show_alert=True)
            return
        if not g.voting:
            await c.answer(t(L, "mf_discuss_wait"), show_alert=True)
            return
        voter = g.players.get(c.from_user.id)
        if not voter:
            await c.answer(t(L, "mf_not_player"), show_alert=True)
            return
        if not voter.alive:
            await c.answer(t(L, "mf_not_alive"), show_alert=True)
            return
        if g.silenced == voter.uid:
            await c.answer(t(L, "mf_silenced_vote"), show_alert=True)
            return
        target = int(tgt)
        if target and (target not in g.players or not g.players[target].alive or target == voter.uid):
            await c.answer(t(L, "mf_bad_target"), show_alert=True)
            return
        # اسمح بتغيير التصويت قبل نهاية الوقت
        if voter.uid in g.votes:
            prev = g.votes[voter.uid]
            who = t(L, "mf_skip_name") if not prev else esc(g.players[prev].name)
            msg = t(L, "mf_vote_changed", old=who, new=esc(g.players[target].name) if target else t(L, "mf_skip_name"))
            await c.answer(msg)
        else:
            await c.answer(t(L, "mf_voted"))
        prev_vote = g.votes.get(voter.uid, -1)
        g.votes[voter.uid] = target
        if M.is_mafia(voter.role) and prev_vote != target:           # صوّت مافيا: يصل بقية فريقه الأحياء في الخاص
            tname_of = lambda lg: esc(g.players[target].name) if target else t(lg, "mf_skip_name")   # noqa: E731
            for q in alive_players(g):
                if q.uid != voter.uid and M.is_mafia(q.role):
                    Lq = db.get_lang(q.uid)
                    key = "mf_team_vote_changed" if prev_vote != -1 else "mf_team_vote"
                    spawn(dm(c.bot, q.uid, t(Lq, key, voter=esc(voter.name), target=tname_of(Lq))))
        if g.day_mid and g.day_text:
            alive = alive_players(g)
            rows = [f"{'✅' if p.uid in g.votes else '⏳'} {esc(short_name(p.name, len(alive)))}" for p in alive]   # الأحياء مع حالة التصويت
            status = t(L, "mf_alive_vote", n=len(alive), names="\n" + "\n".join(rows))
            if all(p.uid in g.votes for p in alive):
                status += "\n" + t(L, "mf_vote_all")
            status += "\n" + t(L, "mf_vote_note")
            base = t(g.lang, "mf_day_live_head", r=g.round, s=g.day_secs, k=killers_left(g))   # القائمة تظهر مرة واحدة في الحالة بالأسفل
            text = base + "\n\n" + status
            if g.scope == "channel":
                g.status_text = text
                await ledit(c.bot, g, g.day_mid, channel_body(g), g.status_markup)
            else:
                await ledit(c.bot, g, g.day_mid, text, g.day_markup)

    @cbs.callback_query(F.data.regexp(r"^mf:i:\d+$"))
    async def cb_info(c: CallbackQuery):
        L = db.group_lang(c.message.chat.id)
        await c.answer(t(L, "mf_info_toast")[:190], show_alert=True)

    # ── الخاص: أفعال الليل ────────────────────────────────
    CONFIRMED: set[tuple[int, int, str, int]] = set()          # (المستخدم، اللعبة، الدور، الهدف) أكّد للتو
    CONFIRM_BACK: dict[tuple[int, int, str], tuple[str, object]] = {}   # (اللعبة، المستخدم، الدور) -> (نص الرسالة الأصلية، أزرارها)

    def night_confirmed(c: CallbackQuery, g: Game, role: str, target: int) -> bool:
        key = (c.from_user.id, g.gid, role, target)
        if key in CONFIRMED:
            CONFIRMED.discard(key)
            return True
        return False

    async def ask_night_confirm(c: CallbackQuery, g: Game, role: str, tp: Player) -> None:
        """أول ضغطة: تتحول الرسالة إلى سؤال تأكيد (نعم / رجوع)، ونحفظ الأصل لنرجعه."""
        L = db.get_lang(c.from_user.id)
        CONFIRM_BACK[(g.gid, c.from_user.id, role)] = (c.message.html_text or c.message.text or ".", c.message.reply_markup)
        if role == "shaman":
            g.shaman_pending = tp.uid
        elif role == "poisoner":
            g.poison_pending = tp.uid
        try:
            await c.message.edit_text(t(L, "mf_confirm_" + role, name=esc(tp.name)), parse_mode="HTML", reply_markup=kb(
                [btn(t(L, "mf_confirm_yes"), f"mf:nc:{g.gid}:{role}:{tp.uid}"), btn(t(L, "mf_confirm_no"), f"mf:nb:{g.gid}:{role}:0")]))
        except TelegramAPIError:
            pass
        await c.answer()

    async def restore_night_message(c: CallbackQuery, g_gid: int, role: str) -> None:
        orig = CONFIRM_BACK.pop((g_gid, c.from_user.id, role), None)
        if orig:
            try:
                await c.message.edit_text(orig[0], parse_mode="HTML", reply_markup=orig[1])
            except TelegramAPIError:
                pass

    @pm.callback_query(F.data.regexp(r"^mf:j:\d+:\d+$"))
    async def cb_judge(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, target = c.data.split(":")
        g = next((x for x in games.values() if x.gid == int(gid)), None)
        ev = g.judge_ev if g else None
        p = g.players.get(c.from_user.id) if g else None
        if not g or ev is None or not p or p.role != "judge" or not p.alive:
            await c.answer(t(L, "mf_judge_late"), show_alert=True)
            return
        g.judge_pick = int(target)
        ev.set()
        try:
            await c.message.edit_reply_markup(reply_markup=None)
        except TelegramAPIError:
            pass
        await c.answer(t(L, "mf_judge_saved"), show_alert=True)

    @pm.callback_query(F.data.regexp(r"^mf:nb:\d+:(sniper|journalist|shaman|poisoner):0$"))
    async def cb_night_back(c: CallbackQuery):
        _, _, gid, role, _ = c.data.split(":")
        if role in ("shaman", "poisoner"):
            gg = next((x for x in games.values() if x.gid == int(gid)), None)
            if gg:
                gg.shaman_pending = None                      # تراجع: لا نؤكد عنه
                gg.poison_pending = None
        await restore_night_message(c, int(gid), role)
        await c.answer()

    @pm.callback_query(F.data.regexp(r"^mf:nc:\d+:(sniper|journalist|shaman|poisoner):\d+$"))
    async def cb_night_confirm(c: CallbackQuery):
        _, _, gid, role, tgt = c.data.split(":")
        CONFIRMED.add((c.from_user.id, int(gid), role, int(tgt)))
        try:
            await cb_night(c.model_copy(update={"data": f"mf:n:{gid}:{role}:{tgt}"}))
        finally:
            CONFIRMED.discard((c.from_user.id, int(gid), role, int(tgt)))
        await restore_night_message(c, int(gid), role)

    @pm.callback_query(F.data.regexp(r"^mf:n:\d+:(killer|doctor|detective|sniper|journalist|silence|seer|shaman|poisoner):\d+$"))
    async def cb_night(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        _, _, gid, role, tgt = c.data.split(":")
        g = next((x for x in games.values() if x.gid == int(gid)), None)     # games مفاتيحها معرّف المجموعة
        if not g or g.state != "night":
            await c.answer(t(L, "mf_late"), show_alert=True)
            return
        p = g.players.get(c.from_user.id)
        if not p:
            await c.answer(t(L, "mf_not_player"), show_alert=True)
            return
        if not p.alive or (role != "silence" and p.role != role and not (role == "killer" and can_kill(g, p))):
            await c.answer(t(L, "mf_not_yours"), show_alert=True)
            return
        target = int(tgt)
        tp = g.players.get(target)
        if role == "silence":                                 # 0 = تخطّي؛ ويجوز تسكيت نفسه، لا نفس اللاعب ليلتين متتاليتين
            if p.role != "silencer":
                await c.answer(t(L, "mf_not_yours"), show_alert=True)
                return
            if target and target == g.last_silenced:
                await c.answer(t(L, "mf_silence_repeat"), show_alert=True)
                return
            if target and (not tp or not tp.alive):
                await c.answer(t(L, "mf_bad_target"), show_alert=True)
                return
            changed = g.night_actions.get("silence") != target
            g.night_actions["silence"] = target
            if target and changed:                            # بقية المافيا يعرفون فورًا
                for q in alive_players(g):
                    if q.uid != p.uid and M.is_mafia(q.role):
                        await dm(c.bot, q.uid, t(db.get_lang(q.uid), "mf_team_silence", name=esc(p.name), target=esc(tp.name)))
            await c.answer(t(L, "mf_jr_hold") if not target else t(L, "mf_pick_saved", name=esc(tp.name)[:20]), show_alert=True)
            return
        if role == "sniper":                                  # 0 = لا أطلق هذه الليلة
            if g.ammo <= 0:
                await c.answer(t(L, "mf_no_ammo"), show_alert=True)
                return
            if target and (not tp or not tp.alive or target == p.uid):
                await c.answer(t(L, "mf_bad_target"), show_alert=True)
                return
            if target and not night_confirmed(c, g, role, target):     # الرصاصة غالية: تأكيد قبل الاختيار
                await ask_night_confirm(c, g, role, tp)
                return
            g.night_actions["sniper"] = target
            g.acted.add(p.uid)
            await c.answer(t(L, "mf_sn_hold") if not target else t(L, "mf_pick_saved", name=esc(tp.name)[:20]), show_alert=True)
            return
        if role == "journalist":                              # 0 = تخطّي: يبقى بإمكانه الاختيار في ليلة قادمة
            if g.journal_used:
                await c.answer(t(L, "mf_jr_used"), show_alert=True)
                return
            if target and (not tp or not tp.alive or target == p.uid):
                await c.answer(t(L, "mf_bad_target"), show_alert=True)
                return
            if target and not night_confirmed(c, g, role, target):     # الكشف علني ومرة واحدة: تأكيد قبل الاختيار
                await ask_night_confirm(c, g, role, tp)
                return
            g.night_actions["journalist"] = target
            g.acted.add(p.uid)
            await c.answer(t(L, "mf_jr_hold") if not target else t(L, "mf_pick_saved", name=esc(tp.name)[:20]), show_alert=True)
            return
        if role == "seer":                                    # يكشف دور مواطن حيّ لم يكشفه بعد (لا يفحص رفاقه)
            if not tp or not tp.alive or M.is_mafia(tp.role) or tp not in seer_options(g):
                await c.answer(t(L, "mf_bad_target"), show_alert=True)
                return
            g.night_actions["seer"] = target
            g.acted.add(p.uid)
            await c.answer(t(L, "mf_pick_saved", name=esc(tp.name)[:20]), show_alert=True)
            return
        if role == "poisoner":                                # 0 = تخطّي؛ سمّ واحد في اللعبة
            if g.poison_used:
                await c.answer(t(L, "mf_po_used"), show_alert=True)
                return
            if not target and poison_forced(g):
                await c.answer(t(L, "mf_po_must"), show_alert=True)
                return
            if target and (not tp or not tp.alive or tp not in poison_options(g)):
                await c.answer(t(L, "mf_bad_target"), show_alert=True)
                return
            if target and not night_confirmed(c, g, role, target):
                await ask_night_confirm(c, g, role, tp)
                return
            g.night_actions["poisoner"] = target
            g.acted.add(p.uid)
            await c.answer(t(L, "mf_jr_hold") if not target else t(L, "mf_pick_saved", name=esc(tp.name)[:20]), show_alert=True)
            return
        if role == "shaman":                                  # 0 = تخطّي؛ والإحياء مرة واحدة فقط وحتى الليلة 4
            if g.shaman_used:
                await c.answer(t(L, "mf_sh_used"), show_alert=True)
                return
            if not target and g.round >= M.SHAMAN_LAST_NIGHT:    # آخر ليلة: لا تخطّي
                await c.answer(t(L, "mf_sh_must"), show_alert=True)
                return
            if target and (not tp or tp.alive or tp not in shaman_options(g)):
                await c.answer(t(L, "mf_bad_target"), show_alert=True)
                return
            if target and not night_confirmed(c, g, role, target):
                await ask_night_confirm(c, g, role, tp)
                return
            g.night_actions["shaman"] = target
            g.acted.add(p.uid)
            await c.answer(t(L, "mf_jr_hold") if not target else t(L, "mf_pick_saved", name=esc(tp.name)[:20]), show_alert=True)
            return
        if role == "doctor" and target == g.last_protect:
            await c.answer(t(L, "mf_protect_repeat"), show_alert=True)
            return
        if role == "detective" and target in g.checked:
            await c.answer(t(L, "mf_check_repeat"), show_alert=True)
            return
        if not tp or not tp.alive or target == p.uid or (role == "killer" and M.is_mafia(tp.role)):
            if not (role == "doctor" and tp and tp.alive and target == p.uid):
                await c.answer(t(L, "mf_bad_target"), show_alert=True)
                return
        if role == "killer":
            if g.night_picks:                               # قاتل سبقه: الأسبقية لأول من اختار
                first_uid, first_t = next(iter(g.night_picks.items()))
                if first_uid == p.uid:
                    await c.answer(t(L, "mf_pick_saved", name=esc(tp.name)[:20]), show_alert=True)
                else:
                    await c.answer(t(L, "mf_mate_picked_alert", name=g.players[first_uid].name[:20],
                                     target=g.players[first_t].name[:20]), show_alert=True)
                return
            g.night_picks[p.uid] = target
            await announce_killer_pick(c.bot, g, p, target)   # الباقون يعرفون، وتختفي أزرارهم
        else:
            g.night_actions[role] = target
            g.acted.add(p.uid)
            if role == "detective":                          # سجل التحقيق: يبدأ من جديد لما يخلص الجميع
                g.checked.add(target)
                others = {q.uid for q in alive_players(g) if q.uid != p.uid}
                if others <= g.checked:
                    g.checked.clear()
        if role == "detective":                              # النتيجة تصل في الصباح (لو قُتل المحقق لا تصل)
            await c.answer(t(L, "mf_pick_saved", name=esc(tp.name)[:20]), show_alert=True)
            return
        await c.answer(t(L, "mf_pick_saved", name=esc(tp.name)[:20]), show_alert=True)

    # ── الخاص: بدء اللعبة في قناة يملكها ───────────────────
    @pm.callback_query(F.data == "mf:cs")
    async def cb_pick_channel(c: CallbackQuery):
        await c.answer()
        L = db.get_lang(c.from_user.id)
        rows = [[btn(f"📢 {title or chat_id}", f"mf:cs:{chat_id}")] for chat_id, title in db.user_channels(c.from_user.id)[:8]]
        if not rows:
            await c.message.answer(t(L, "mf_no_channels"))
            return
        await c.message.answer(t(L, "mf_pick_channel"), reply_markup=kb(*rows))

    class PostPick(StatesGroup):
        link = State()

    @pm.callback_query(F.data.regexp(r"^mf:cs:-?\d+$"))
    async def cb_channel_choice(c: CallbackQuery, state: FSMContext):
        """اختيار مكان النقاش: القناة نفسها، أو تعليقات منشور."""
        L = db.get_lang(c.from_user.id)
        chat_id = int(c.data.split(":")[2])
        if db.channel_owner(chat_id) != c.from_user.id:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        await c.answer()
        await state.set_state(PostPick.link)                   # مباشرة: طلب رابط تعليق داخل المنشور
        await state.update_data(channel=chat_id)
        await c.message.answer(t(L, "mf_post_ask"), parse_mode="HTML")

    @pm.callback_query(F.data.regexp(r"^mf:cp:-?\d+$"))
    async def cb_post_place(c: CallbackQuery, state: FSMContext):
        """النقاش في تعليقات منشور: ينتظر رابط المنشور من المضيف."""
        L = db.get_lang(c.from_user.id)
        chat_id = int(c.data.split(":")[2])
        if db.channel_owner(chat_id) != c.from_user.id:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        await c.answer()
        await state.set_state(PostPick.link)
        await state.update_data(channel=chat_id)
        await c.message.answer(t(L, "mf_post_ask"), parse_mode="HTML")

    class ChangePost(StatesGroup):
        link = State()

    @pm.callback_query(F.data.regexp(r"^mf:cm:\d+$"))
    async def cb_change_post(c: CallbackQuery, state: FSMContext):
        """المضيف يبدّل منشور النقاش (قبل بدء اللعبة) برابط تعليق في منشور آخر من القناة."""
        L = db.get_lang(c.from_user.id)
        gid = int(c.data.split(":")[2])
        g = next((x for x in games.values() if x.gid == gid and x.host_id == c.from_user.id), None)
        if not g or g.scope != "channel" or g.state == "done" or g.gone:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        await c.answer()
        await state.set_state(ChangePost.link)
        await state.update_data(gid=g.gid)
        g.cfg_msg = c.message.message_id
        await ask_post_in_place(c.bot, g, L)

    async def ask_post_in_place(bot: Bot, g: Game, L: str, err: bool = False) -> None:
        """نطلب الرابط داخل رسالة الإعدادات نفسها (تُعدَّل، لا رسالة جديدة)."""
        text = (t(L, "mf_post_bad") + "\n\n" if err else "") + t(L, "mf_post_ask")
        try:
            await bot.edit_message_text(text, chat_id=g.host_id, message_id=g.cfg_msg, parse_mode="HTML",
                                        reply_markup=kb([btn(t(L, "mf_back_cfg"), f"mf:cmx:{g.gid}")]))
        except TelegramAPIError:
            pass

    @pm.callback_query(F.data.regexp(r"^mf:cmx:\d+$"))
    async def cb_change_post_back(c: CallbackQuery, state: FSMContext):
        gid = int(c.data.split(":")[2])
        g = next((x for x in games.values() if x.gid == gid and x.host_id == c.from_user.id), None)
        await state.clear()
        await c.answer()
        if g:
            await push_config(c.bot, g)

    @pm.message(ChangePost.link, F.text)
    async def on_change_post(m: Message, state: FSMContext):
        L = db.get_lang(m.from_user.id)
        data = await state.get_data()
        g = next((x for x in games.values() if x.gid == data.get("gid")), None)
        if not g or g.host_id != m.from_user.id or g.state == "done" or g.scope != "channel":
            await state.clear()
            await m.answer(t(L, "mf_host_only"))
            return
        found = parse_post_link(m.text or "")
        ch = None
        if found:
            try:
                ch = await m.bot.get_chat(g.chat_id)
            except TelegramAPIError:
                ch = None
        username, internal, post_id, comment_id = found or (None, None, 0, 0)
        if not found or ch is None or (username and (ch.username or "").lower() != username.lower()) \
                or (internal is not None and str(g.chat_id) != f"-100{internal}"):
            await ask_post_in_place(m.bot, g, L, err=True) if g.cfg_msg else await m.answer(t(L, "mf_post_bad"), parse_mode="HTML")
            return
        await state.clear()
        linked = getattr(ch, "linked_chat_id", None)
        g.discuss_url = comment_link(ch.username, g.chat_id, post_id, int(f"{comment_id}99"))
        g.discuss_post = post_id
        g.discuss_group = linked
        g.vote_comment = None                                          # رسالة التصويت القديمة في المنشور السابق
        if linked and comment_id and (g.chat_id, post_id) not in POST_ROOT:
            BOT_ANCHOR[(g.chat_id, post_id)] = (linked, comment_id)
            memory.remember(ctx.db, memory.ANCHOR_KEY, memory.key_of(g.chat_id, post_id), (linked, comment_id))
        g.dirty = True
        try:
            await m.delete()                                           # رسالة الرابط تُحذف: كل شيء يبقى في رسالة الإعدادات
        except TelegramAPIError:
            pass
        await push_config(m.bot, g)

    @pm.message(PostPick.link, F.text)
    async def on_post_link(m: Message, state: FSMContext):
        """المضيف أرسل رابط تعليق داخل المنشور: اللعبة تبقى في القناة، والنقاش يكون في التعليقات."""
        L = db.get_lang(m.from_user.id)
        data = await state.get_data()
        chat_id = data.get("channel")
        if not chat_id or db.channel_owner(chat_id) != m.from_user.id:
            await state.clear()
            await m.answer(t(L, "mf_host_only"))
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
        if username and (ch.username or "").lower() != username.lower():
            await m.answer(t(L, "mf_post_bad"), parse_mode="HTML")
            return
        if internal is not None and str(chat_id) != f"-100{internal}":
            await m.answer(t(L, "mf_post_bad"), parse_mode="HTML")
            return
        why = busy_or_cool(chat_id)
        if why:
            await m.answer(t(L, "mf_busy" if why == "busy" else "mf_cool"))
            return
        await state.clear()
        url = comment_link(ch.username, chat_id, post_id, int(f"{comment_id}99"))   # رقمان 99 تفتح التعليقات
        g = new_game(chat_id, "channel", m.from_user.id, ch.title or "القناة", None, None, db.group_lang(chat_id))
        g.discuss_line = t(db.group_lang(chat_id), "mf_discuss_line")
        g.discuss_url = url
        g.discuss_post = post_id                                       # نسخة المنشور في التعليقات تصل تلقائيًا للبوت
        g.discuss_group = getattr(ch, "linked_chat_id", None)
        g.chat_username = ch.username
        linked = getattr(ch, "linked_chat_id", None)
        if linked and comment_id and (chat_id, post_id) not in POST_ROOT:
            # منشور قديم لم يصل البوت نسخته (الذاكرة تحتفظ بيوم فقط): نرد على التعليق الذي أُعطي رابطه، فيقع في خيط المنشور نفسه
            BOT_ANCHOR[(chat_id, post_id)] = (linked, comment_id)
            memory.remember(ctx.db, memory.ANCHOR_KEY, memory.key_of(chat_id, post_id), (linked, comment_id))
        in_discuss = False
        if linked:
            try:
                me = await m.bot.get_me()
                member = await m.bot.get_chat_member(linked, me.id)
                in_discuss = member.status in ("administrator", "creator")   # الأدمن فقط يستقبل نسخ المنشورات التلقائية
            except TelegramAPIError:
                in_discuss = False
        if not in_discuss:                                             # تحذير المضيف في الخاص: التحديثات لن تصل للتعليقات
            try:
                await m.bot.send_message(m.from_user.id, t(L, "mf_no_discuss_warn", ch=esc(ch.title or "")), parse_mode="HTML")
            except TelegramAPIError:
                pass
        if not await open_lobby(m.bot, g):
            await m.answer(t(L, "mf_post_bad"), parse_mode="HTML")
            return
        await announce_start_comments(m.bot, g, L)
        if not g.cfg_msg:                                              # إعدادات المضيف تحمل رابط النقاش؛ إن تعذّر إرسالها نرسل الرابط وحده
            await m.answer(t(L, "mf_post_started", link=url), parse_mode="HTML")

    @pm.callback_query(F.data.regexp(r"^mf:cc:-?\d+$"))
    async def cb_start_in_channel(c: CallbackQuery):
        L = db.get_lang(c.from_user.id)
        chat_id = int(c.data.split(":")[2])
        if db.channel_owner(chat_id) != c.from_user.id:
            await c.answer(t(L, "mf_host_only"), show_alert=True)
            return
        why = busy_or_cool(chat_id)
        if why:
            await c.answer(t(L, "mf_busy" if why == "busy" else "mf_cool"), show_alert=True)
            return
        await c.answer()
        title = next((tt for cid, tt in db.user_channels(c.from_user.id) if cid == chat_id), None)
        g = new_game(chat_id, "channel", c.from_user.id, title or "القناة", None, None, db.group_lang(chat_id))
        if await open_lobby(c.bot, g):
            await c.message.answer(t(L, "mf_channel_started"))

    MAFIA_LAST: dict[int, float] = {}                      # آخر رسالة من كل لاعب مافيا (حد السرعة)

    @pm.message(F.chat.type == "private", F.text, StateFilter(None))
    async def on_mafia_chat(m: Message):
        """لاعب المافيا يكتب في خاص البوت أثناء اللعبة فتصل رسالته لبقية المافيا الأحياء باسمه."""
        text = (m.text or "").strip()
        uid = m.from_user.id if m.from_user else 0
        if not text or text.startswith("/"):
            raise SkipHandler()
        g = next((x for x in games.values() if x.state in ("night", "day", "joker") and not x.gone
                  and uid in x.players and x.players[uid].alive and M.is_mafia(x.players[uid].role)), None)
        if not g:
            raise SkipHandler()
        mates = [q for q in g.players.values() if q.alive and q.uid != uid and M.is_mafia(q.role)]
        if not mates:
            raise SkipHandler()
        L = db.get_lang(uid)
        if text in ("حذف", "احذف", "delete") and m.reply_to_message:        # «حذف» بالرد على رسالتك: تُحذف نسخها عند الزملاء (تيليجرام لا يخبر البوت بحذفك لها بنفسك)
            rec = MAFIA_RELAY.get((uid, m.reply_to_message.message_id))
            if rec and rec[0] == g.gid:
                for quid, mid in rec[1]:
                    try:
                        await m.bot.delete_message(quid, mid)
                    except TelegramAPIError:
                        pass
                MAFIA_RELAY.pop((uid, m.reply_to_message.message_id), None)
                try:
                    await m.bot.delete_message(m.chat.id, m.message_id)            # وأمر «حذف» نفسه
                except TelegramAPIError:
                    pass
                await m.answer(t(L, "mf_del_done"))
                return
        now = time.monotonic()
        if now - MAFIA_LAST.get(uid, 0) < 2:
            await m.answer(t(L, "mo_talk_rate"))
            return
        if len(text) > 300:
            await m.answer(t(L, "mo_talk_long", n=300))
            return
        MAFIA_LAST[uid] = now
        me = g.players[uid]
        origin = None                                        # رد على رسالة: نعرف الرسالة الأصلية لنرد عليها عند كل زميل
        if m.reply_to_message:
            key = (uid, m.reply_to_message.message_id)
            origin = MAFIA_COPY.get(key) or ((uid, key[1]) if key in MAFIA_RELAY else None)
        orig_copies = dict(MAFIA_RELAY[origin][1]) if origin and origin in MAFIA_RELAY else {}
        sent_to: list[tuple[int, int]] = []
        for q in mates:
            reply_id = None
            if origin:
                reply_id = origin[1] if q.uid == origin[0] else orig_copies.get(q.uid)
            try:
                sm = await m.bot.send_message(q.uid, t(db.get_lang(q.uid), "mf_mafia_say", icon=ICON.get(me.role, "🔪"), role=t(db.get_lang(q.uid), "mf_r_" + me.role), name=esc(me.name), text=esc(text)),
                                              parse_mode="HTML", protect_content=True,
                                              reply_parameters=ReplyParameters(message_id=reply_id, allow_sending_without_reply=True) if reply_id else None)
                sent_to.append((q.uid, sm.message_id))
                MAFIA_COPY[(q.uid, sm.message_id)] = (uid, m.message_id)
            except TelegramAPIError:
                pass
        if sent_to:                                          # لو عدّل رسالته لاحقًا نعدّل نسخها عند زملائه
            MAFIA_RELAY[(uid, m.message_id)] = (g.gid, sent_to)
            while len(MAFIA_RELAY) > 2000:
                MAFIA_RELAY.pop(next(iter(MAFIA_RELAY)))
            while len(MAFIA_COPY) > 6000:
                MAFIA_COPY.pop(next(iter(MAFIA_COPY)))
        try:
            await m.react([ReactionTypeEmoji(emoji="👍")])
        except Exception:  # noqa: BLE001
            pass

    @pm.message(F.chat.type == "private", F.voice | F.audio | F.video_note | F.photo | F.sticker | F.video | F.animation, StateFilter(None))
    async def on_mafia_media(m: Message):
        """رسالة صوتية/صورة/ملصق من لاعب مافيا في الخاص: تصل لبقية المافيا الأحياء باسمه (يسبقها سطر يوضح المرسل)."""
        uid = m.from_user.id if m.from_user else 0
        g = next((x for x in games.values() if x.state in ("night", "day", "joker") and not x.gone
                  and uid in x.players and x.players[uid].alive and M.is_mafia(x.players[uid].role)), None)
        if not g:
            raise SkipHandler()
        mates = [q for q in g.players.values() if q.alive and q.uid != uid and M.is_mafia(q.role)]
        if not mates:
            raise SkipHandler()
        L = db.get_lang(uid)
        now = time.monotonic()
        if now - MAFIA_LAST.get(uid, 0) < 2:
            await m.answer(t(L, "mo_talk_rate"))
            return
        MAFIA_LAST[uid] = now
        me = g.players[uid]
        origin = None
        if m.reply_to_message:
            key = (uid, m.reply_to_message.message_id)
            origin = MAFIA_COPY.get(key) or ((uid, key[1]) if key in MAFIA_RELAY else None)
        orig_copies = dict(MAFIA_RELAY[origin][1]) if origin and origin in MAFIA_RELAY else {}
        sent_to: list[tuple[int, int]] = []
        for q in mates:
            Lq = db.get_lang(q.uid)
            reply_id = (origin[1] if q.uid == origin[0] else orig_copies.get(q.uid)) if origin else None
            try:
                await m.bot.send_message(q.uid, t(Lq, "mf_mafia_media", icon=ICON.get(me.role, "🔪"), role=t(Lq, "mf_r_" + me.role), name=esc(me.name)),
                                         parse_mode="HTML", protect_content=True)
                cm = await m.bot.copy_message(q.uid, m.chat.id, m.message_id, protect_content=True,
                                              reply_parameters=ReplyParameters(message_id=reply_id, allow_sending_without_reply=True) if reply_id else None)
                sent_to.append((q.uid, cm.message_id))
                MAFIA_COPY[(q.uid, cm.message_id)] = (uid, m.message_id)
            except TelegramAPIError:
                pass
        if sent_to:
            MAFIA_RELAY[(uid, m.message_id)] = (g.gid, sent_to)
        try:
            await m.react([ReactionTypeEmoji(emoji="👍")])
        except Exception:  # noqa: BLE001
            pass

    @pm.edited_message(F.chat.type == "private", F.text)
    async def on_mafia_edit(m: Message):
        """عدّل لاعب المافيا رسالته في الخاص: تتعدّل نسخها عند بقية المافيا."""
        uid = m.from_user.id if m.from_user else 0
        rec = MAFIA_RELAY.get((uid, m.message_id))
        text = (m.text or "").strip()
        g = next((x for x in games.values() if rec and x.gid == rec[0] and not x.gone and uid in x.players), None)
        if not rec or not g or not text or len(text) > 300:
            return
        me = g.players[uid]
        for quid, mid in rec[1]:
            L = db.get_lang(quid)
            try:
                await m.bot.edit_message_text(t(L, "mf_mafia_say", icon=ICON.get(me.role, "🔪"), role=t(L, "mf_r_" + me.role), name=esc(me.name), text=esc(text)) + " ✏️",
                                              chat_id=quid, message_id=mid, parse_mode="HTML")
            except TelegramAPIError:
                pass

    root.include_router(msgs)
    root.include_router(cbs)
    root.include_router(pm)
    return root
