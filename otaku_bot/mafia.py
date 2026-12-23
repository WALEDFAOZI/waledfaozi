"""منطق لعبة المافيا (بطابع أنمي): توزيع الأدوار، الليل، التصويت، وشروط الفوز.

هذا الجزء نقي (بلا تليجرام) لتسهيل اختباره؛ الرسائل الخاصة والأزرار تأتي فوقه لاحقًا.
القواعد:
• المضيف يحدد عدد القتلة (≥1). المواطنون العاديون (غير القتلة والأدوار الخاصة) ≥ 3.
• الأدوار الخاصة (محقق، طبيب، مجنون) فريدة: لا يحملها لاعبان. القاتل وحده يتكرر.
• البداية: القتلة أقل من غيرهم، حتى لا يفوز القتلة من أول لحظة.
• الليل: القتلة يختارون ضحية واحدة. الطبيب يحمي، والمحقق يكشف فريقًا.
• النهار: يُطرد صاحب الأصوات الأكثر. التعادل على الأعلى = لا طرد.
• الفوز: المواطنون إن لم يبق قاتل. القتلة إن تساووا مع غيرهم أو تفوّقوا. المجنون يفوز وحده إذا طُرد بالتصويت.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

TOWN = "town"
MAFIA = "mafia"
SOLO = "solo"

# الدور: (المفتاح, الاسم العربي, الفريق)
ROLES = {
    "citizen": ("مواطن", TOWN),
    "killer": ("القاتل", MAFIA),
    "detective": ("المحقق", TOWN),
    "doctor": ("الطبيب", TOWN),
    "joker": ("المجنون", TOWN),
    "mayor": ("العمدة", TOWN),
    "sniper": ("القناص", TOWN),
    "journalist": ("الصحفي", TOWN),
    "poisoner": ("المسمّم", TOWN),             # يضع سمًّا يقتل بعد ليلتين
    "judge": ("القاضي", TOWN),                 # يحسم تعادل التصويت
    "cursed": ("المسحور", TOWN),                # إن قتلته المافيا ليلًا يسحب القاتل معه
    "silencer": ("المُسكِت", MAFIA),            # من المافيا: يقتل مع القتلة، ويسكّت لاعبًا (يمنعه من الكتابة والتصويت) طوال النهار
    "shaman": ("الشامان", TOWN),                # مرة واحدة حتى الليلة 4: يعيد لاعبًا قُتل ليلًا إلى الحياة
    "seer": ("العرّاف", MAFIA),                 # من المافيا: يكشف كل ليلة دور مواطن واحد، ولا يقتل إلا بعد موت بقية المافيا
    "boss": ("زعيم المافيا", MAFIA),            # من المافيا لكن يبدو مواطنًا للمحقق والصحفي، ولا يقتل إلا بعد موت كل القتلة
}
SPECIAL = ("detective", "doctor", "mayor", "joker", "sniper", "journalist", "cursed", "judge", "poisoner", "shaman")   # فريدة: لا يتكرر أي منها
MAFIA_ROLES = ("killer", "boss", "silencer", "seer")
SILENCER_KILLERS = 2     # المُسكِت يظهر من مافيا اثنين فأكثر
SEER_KILLERS = 4         # العرّاف يظهر من 4 مافيا فأكثر
# متى يظهر كل دور خاص في الإعداد التلقائي (بهذا الترتيب). النتيجة: 5 مواطنين عاديين على الأقل من 6 لاعبين وما فوق
ROLE_FROM = (("detective", 7), ("doctor", 8), ("mayor", 10), ("joker", 11), ("sniper", 12), ("journalist", 14),
             ("cursed", 15), ("judge", 16), ("poisoner", 18), ("shaman", 19))
SHAMAN_LAST_NIGHT = 4    # آخر ليلة يقدر فيها الشامان الإحياء
BOSS_KILLERS = 3         # الزعيم يظهر فقط عند 3 قتلة، ويكون واحدًا منهم


def is_mafia(role: str | None) -> bool:
    return role in MAFIA_ROLES


def seen_role(role: str | None) -> str | None:
    """الدور كما يراه المحقق والصحفي: زعيم المافيا يبدو مواطنًا."""
    return "citizen" if role == "boss" else role


def seen_team(role: str) -> str:
    return TOWN if role == "boss" else ROLES[role][1]
SNIPER_MIN = 12          # القناص يظهر من 12 لاعبًا
SNIPER_AMMO = 2          # رصاصتان في اللعبة كلها
MIN_CITIZENS = 3
MIN_PLAYERS = 5
MAX_PLAYERS = 20
MAX_KILLERS = 4          # أقصى عدد قتلة مهما كان عدد اللاعبين


class ConfigError(ValueError):
    pass


@dataclass
class Config:
    killers: int
    specials: list[str] = field(default_factory=list)

    def validate(self, n_players: int) -> None:
        if not MIN_PLAYERS <= n_players <= MAX_PLAYERS:
            raise ConfigError(f"عدد اللاعبين لازم يكون بين {MIN_PLAYERS} و{MAX_PLAYERS}")
        if self.killers < 1:
            raise ConfigError("لازم مافيا واحد على الأقل")
        if self.killers > MAX_KILLERS:
            raise ConfigError(f"أقصى عدد للمافيا {MAX_KILLERS}")
        for r in self.specials:
            if r not in SPECIAL:
                raise ConfigError(f"دور غير معروف: {r}")
        if len(set(self.specials)) != len(self.specials):
            raise ConfigError("ما ينفع يكون في اثنين عندهم نفس الدور الخاص")
        if "sniper" in self.specials and n_players < SNIPER_MIN:
            raise ConfigError(f"القناص يحتاج {SNIPER_MIN} لاعبين على الأقل")
        citizens = n_players - self.killers - len(self.specials)
        if citizens < MIN_CITIZENS:
            raise ConfigError(f"لازم يكون في {MIN_CITIZENS} مواطنين على الأقل (الآن {max(citizens, 0)})")
        if 2 * self.killers + 1 >= n_players:      # بعد أول ضربة ليلية يتساوى القتلة مع الباقين فيفوزون قبل أي تصويت
            raise ConfigError("عدد المافيا كبير على هذا العدد: ستفوز المافيا بعد أول ليلة. قلّل المافيا أو زد اللاعبين")


def auto_config(n_players: int) -> tuple[int, list[str]]:
    """إعداد تلقائي حسب عدد اللاعبين: عدد القتلة والأدوار الخاصة، ويمرّ دائمًا من التحقق."""
    n = max(MIN_PLAYERS, min(MAX_PLAYERS, n_players))
    killers = min(MAX_KILLERS, 1 if n <= 8 else 2 if n <= 12 else 3 if n <= 17 else 4)   # 5-8: واحد؛ 9-12: اثنان؛ 13-17: ثلاثة؛ 18+: أربعة (والعرّاف)
    specials = [r for r, lo in ROLE_FROM if n >= lo]            # كل دور يظهر من عدد لاعبين محدد (يبقى 5 مواطنين عاديين على الأقل)
    Config(killers=killers, specials=specials).validate(n)
    return killers, specials


def assign(player_ids: list[int], cfg: Config, rng: random.Random, boss: bool = False) -> dict[int, str]:
    """يوزّع الأدوار عشوائيًا. يرجع {uid: role_key}. boss=True: عند 3 قتلة يكون أحدهم زعيم المافيا."""
    cfg.validate(len(player_ids))
    ids = list(player_ids)
    rng.shuffle(ids)
    roles: dict[int, str] = {}
    for uid in ids[: cfg.killers]:
        roles[uid] = "killer"
    if boss and cfg.killers >= SILENCER_KILLERS:  # مافيا اثنان: قاتل + مُسكِت؛ ثلاثة: + زعيم؛ أربعة: + عرّاف
        if cfg.killers >= BOSS_KILLERS:
            roles[ids[cfg.killers - 1]] = "boss"
        if cfg.killers >= SEER_KILLERS:
            roles[ids[2]] = "seer"
        roles[ids[1]] = "silencer"
    rest = ids[cfg.killers:]
    for uid, role in zip(rest, cfg.specials):
        roles[uid] = role
    for uid in rest[len(cfg.specials):]:
        roles[uid] = "citizen"
    return roles


@dataclass
class Night:
    """أفعال الليل: كل قيمة هي uid الهدف، أو None إن لم يتصرف صاحب الدور."""
    kill: int | None = None           # ضربة واحدة (للتوافق مع الكود القديم)
    kills: list = field(default_factory=list)   # ضربات الليلة: كل قاتل يضرب هدفه (يُحسب كل هدف مرة)
    protect: dict[str, int] = field(default_factory=dict)   # {"doctor": uid}
    check: int | None = None          # المحقق يكشف فريق هذا الهدف
    snipe: int | None = None          # هدف رصاصة القناص (None = لم يطلق)
    sniper: int | None = None         # القناص نفسه
    journal: int | None = None        # هدف الصحفي (يُعلَن دوره علنًا)
    striker: int | None = None        # القاتل الذي نفّذ ضربة الليلة (لتُطبَّق لعنة المسحور عليه)


@dataclass
class Result:
    victim: int | None                 # أول ضحية (None = لا أحد)
    victims: list = field(default_factory=list)  # كل من مات في الليل
    saved: bool = False                # هل أنقذه الطبيب
    detective: tuple[int, str] | None = None   # (الهدف، الفريق) لو كشف المحقق
    sniper: tuple[int, int, str] | None = None  # (القناص، الهدف، النتيجة: mafia | citizen | saved | beaten) إن أطلق
    sniper_dead: list = field(default_factory=list)   # من مات برصاصة القناص (الهدف، وربما القناص نفسه)
    journalist: tuple[int, str] | None = None  # (الهدف، دوره كما يظهر علنًا: الزعيم يظهر مواطنًا)
    journal_beaten: int | None = None          # الصحفي اختار من قتلته المافيا نفس الليلة: لا إعلان وتبقى قدرته
    curse: tuple[int, int] | None = None       # (المسحور، القاتل الذي سُحب معه) إن قتلت المافيا المسحور


def resolve_night(roles: dict[int, str], alive: set[int], night: Night) -> Result:
    """كل ضربة تقع على هدف حيّ. الحماية (الطبيب) تلغي ضربة واحدة: الضربة على الهدف المحمي فقط.
    ضربتان على هدف واحد = ضربة واحدة. الضربة على الهدف غير المحمي تقتله."""
    kills = list(night.kills) if night.kills else ([night.kill] if night.kill is not None else [])
    seen: list[int] = []
    for k in kills:
        if k not in seen:
            seen.append(k)
    protected = {night.protect.get(r) for r in ("doctor",)} - {None}
    victims: list[int] = []
    saved = False
    for k in seen:
        if k not in alive:
            continue
        if k in protected:
            saved = True
        else:
            victims.append(k)
    det = None
    if night.check in alive and roles.get(night.check) is not None:
        det = (night.check, seen_team(roles[night.check]))
    shot = None
    sniper_dead: list[int] = []
    if night.snipe is not None and night.sniper is not None and night.snipe in alive and night.sniper not in victims:   # قُتل القناص هذه الليلة: لا رصاصة
        tgt = night.snipe
        if tgt in protected:                                  # الطبيب يحمي من الرصاصة أيضًا: الرصاصة تضيع
            shot = (night.sniper, tgt, "saved")
        elif tgt in victims:                                  # المافيا سبقته على نفس الهدف: لا خبر علني ولا تُستهلك الرصاصة
            shot = (night.sniper, tgt, "beaten")
        elif is_mafia(roles.get(tgt)):                        # أصاب مافيا: يموت وهو يكمل
            shot = (night.sniper, tgt, "mafia")
            sniper_dead.append(tgt)
        else:                                                 # أصاب مواطنًا: يموت الاثنان
            shot = (night.sniper, tgt, "citizen")
            sniper_dead += [tgt, night.sniper]
        sniper_dead = [u for u in dict.fromkeys(sniper_dead) if u not in victims]
    jr = None
    beaten = None
    if night.journal in alive and roles.get(night.journal) is not None:
        if night.journal in victims:                          # قتلته المافيا قبل أن يُعلن دوره
            beaten = night.journal
        else:
            jr = (night.journal, seen_role(roles[night.journal]))
    curse = None
    st = night.striker
    if st in alive and is_mafia(roles.get(st)) and st not in victims and st not in sniper_dead:
        cu = next((v for v in victims if roles.get(v) == "cursed"), None)
        if cu is not None:
            curse = (cu, st)
    return Result(victim=victims[0] if victims else None, victims=victims, saved=saved, detective=det,
                  sniper=shot, sniper_dead=sniper_dead, journalist=jr, curse=curse, journal_beaten=beaten)


def strike_targets(picks: dict[int, int], alive: set[int], rng: random.Random, killers_alive: bool,
                   pool: list[int] | None = None) -> list[int]:
    """أهداف ضربات الليلة من اختيارات القتلة (من كان حيًّا فقط).
    القاعدة: ضربة واحدة فقط في الليلة مهما كان عدد القتلة (لا يُقتل اثنان).
    - لا اختيار صالح وفيه قاتل حيّ: يختار البوت هدفًا واحدًا من الـpool.
    - الهدف الأكثر اختيارًا من القتلة، والتعادل عشوائي."""
    valid = {k: t for k, t in picks.items() if k in alive and t in alive}
    if not valid:
        if killers_alive and pool:
            return [rng.choice(sorted(pool))]
        return []
    counts: dict[int, int] = {}
    for t in valid.values():
        counts[t] = counts.get(t, 0) + 1
    top = max(counts.values())
    return [rng.choice(sorted(u for u, c in counts.items() if c == top))]


def vote(alive: set[int], ballots: dict[int, int], weights: dict[int, int] | None = None, skips: int = 0) -> int | None:
    """ballots = {voter: target}. weights = أصوات إضافية للصوت (مثل العمدة بعد الكشف).
    يُطرد صاحب الأصوات الأكثر (أغلبية نسبية)، وصوت من لم يصوّت يُحسب على نفسه. إن تعادل اثنان أو أكثر على الأعلى فلا طرد.
    إذا كانت أصوات التخطي الأكثر، لا يطرد أحد."""
    counts: dict[int, int] = {}
    for voter, target in ballots.items():
        if voter in alive and target in alive:                  # صوت من لم يصوّت يُحسب على نفسه (1)
            counts[target] = counts.get(target, 0) + (weights or {}).get(voter, 1)
    if not counts:
        return None
    top = max(counts.values())
    if skips >= top:
        return None
    leaders = [t for t, v in counts.items() if v == top]
    return leaders[0] if len(leaders) == 1 else None


def winner(roles: dict[int, str], alive: set[int], last_voted: str | None = None) -> str | None:
    """يرجع الفريق الفائز أو None لاستمرار اللعبة.
    last_voted: مفتاح دور الطرد الأخير (إن كان المجنون فيفوز وحده)."""
    killers = [u for u in alive if is_mafia(roles.get(u))]            # الزعيم من المافيا
    others = [u for u in alive if not is_mafia(roles.get(u))]         # المجنون من المواطنين
    if not killers:
        return TOWN
    if len(killers) >= len(others):
        return MAFIA
    return None


def name_taken(names, name: str) -> bool:
    """هل الاسم مطابق لاسم أحد المشتركين مسبقًا؟ (تجاهل المسافات وحالة الأحرف)"""
    key = " ".join((name or "").split()).casefold()
    return any(" ".join((n or "").split()).casefold() == key for n in names)


TOWN_ORDER = ("citizen", "detective", "doctor", "mayor", "joker", "sniper", "journalist", "cursed", "judge", "poisoner", "shaman")   # ترتيب ظهورها حسب عدد اللاعبين
MAFIA_ORDER = ("killer", "silencer", "boss", "seer")


def apply_forced(roles: dict[int, str], forced: dict[int, str], rng: random.Random) -> None:
    """المالك حدّد أدوارًا للاعبين: تُعطى لهم مباشرة (إن كان الدور موجودًا في اللعبة)،
    والأدوار المتبقية تُوزَّع عشوائيًا على بقية اللاعبين (نفس مجموعة الأدوار، بلا زيادة ولا نقص)."""
    pool = list(roles.values())
    fixed: dict[int, str] = {}
    for uid, role in forced.items():
        if uid in roles and role in pool:
            pool.remove(role)
            fixed[uid] = role
    rest = [u for u in roles if u not in fixed]
    rng.shuffle(pool)
    for u, r in zip(rest, pool):
        roles[u] = r
    roles.update(fixed)


def apply_pref(roles: dict[int, str], uid: int, pref: str, rng: random.Random, locked=()) -> None:
    """يبدّل دور اللاعب برغبته بعد التوزيع (يحفظ توازن اللعبة: تبديل لا إضافة).
    pref: "team:mafia" / "team:town" (أي دور من الفريق، عشوائيًا) أو مفتاح دور محدد.
    إن لم يكن الدور المطلوب موجودًا في اللعبة يؤخذ أقرب دور متاح في نفس الفريق."""
    if uid not in roles or not pref:
        return
    if pref.startswith("team:"):
        team = MAFIA if pref.endswith("mafia") else TOWN
        want = None
    elif pref in ROLES:
        team, want = (MAFIA if is_mafia(pref) else TOWN), pref
    else:
        return
    order = MAFIA_ORDER if team == MAFIA else TOWN_ORDER
    present = [r for r in order if any(rr == r for rr in roles.values())]
    if not present:
        return
    if want is None:
        target = rng.choice(present)
    elif want in present:
        target = want
    else:
        i = order.index(want)
        target = min(present, key=lambda r: (abs(order.index(r) - i), order.index(r)))
    if roles[uid] == target:
        return
    partners = sorted(u for u, r in roles.items() if r == target and u != uid and u not in locked)
    if not partners:
        return
    other = rng.choice(partners)
    roles[uid], roles[other] = roles[other], roles[uid]
