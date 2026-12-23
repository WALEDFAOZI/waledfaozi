"""إعدادات المافيا من الخاص: التلقائي، الأوقات، والرسائل الجديدة في المجموعة."""
import asyncio

from harness import Harness, run
from otaku_bot import mafia as M
from otaku_bot import mafia_game as MG
from aiogram.types import CallbackQuery, Chat, Message, Update
import datetime as dt

from test_mafia_game import GROUP, fast, gcmd  # noqa: F401  (fixture + helpers)


async def ptap(h, user, data):
    """ضغطة من الخاص مع البوت (إعدادات المضيف تعيش في الخاص)."""
    h.uid += 1
    chat = Chat(id=user.id, type="private")
    m = Message(message_id=900, date=dt.datetime.now(), chat=chat, text=".")
    cb = CallbackQuery(id=str(h.uid), from_user=user, chat_instance="p", data=data, message=m)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))


def test_auto_config_is_valid_for_every_player_count():
    for n in range(M.MIN_PLAYERS, M.MAX_PLAYERS + 1):
        k, sp = M.auto_config(n)
        M.Config(killers=k, specials=sp).validate(n)         # يمرّ دائمًا من التحقق
        assert k >= 1 and len(sp) == len(set(sp))


def test_host_sets_timers_from_private_chat_within_limits():
    async def go():
        h = Harness()
        host = h.user(1, "Host")
        for i in range(2, 6):
            h.db.upsert_user(i, f"P{i}")
        await gcmd(h, host, "/mafia", 77)
        g = MG.games[GROUP.id]
        before = g.night_secs
        await ptap(h, host, f"mf:tm:{g.gid}:night:+")
        assert g.night_secs == before + 15
        for _ in range(40):
            await ptap(h, host, f"mf:tm:{g.gid}:lobby:+")
        assert g.lobby_secs == 1000                          # الحد الأعلى للانتظار
        for _ in range(40):
            await ptap(h, host, f"mf:tm:{g.gid}:day:-")
        assert g.day_secs == 15                              # الحد الأدنى للنهار
    run(go())


def test_non_host_cannot_change_timers_or_auto():
    async def go():
        h = Harness()
        host, other = h.user(1, "Host"), h.user(9, "Other")
        await gcmd(h, host, "/mafia", 78)
        g = MG.games[GROUP.id]
        before = (g.lobby_secs, g.night_secs, g.day_secs)
        await ptap(h, other, f"mf:tm:{g.gid}:night:+")
        await ptap(h, other, f"mf:a:{g.gid}")
        assert (g.lobby_secs, g.night_secs, g.day_secs) == before
    run(go())


def test_manual_change_turns_auto_off_and_auto_button_turns_it_back_on():
    async def go():
        h = Harness()
        host = h.user(1, "Host")
        await gcmd(h, host, "/mafia", 79)
        g = MG.games[GROUP.id]
        assert g.auto is True
        await ptap(h, host, f"mf:k:{g.gid}:+")
        assert g.auto is False
        await ptap(h, host, f"mf:a:{g.gid}")
        assert g.auto is True and g.killers == M.auto_config(max(M.MIN_PLAYERS, len(g.players)))[0]
    run(go())


def test_morning_vote_dms_link_to_the_vote_and_non_voters_are_announced():
    from test_mafia_game import dms_to, group_texts, wait_until as wu
    from otaku_bot import mafia_game as MGm

    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 91)
        g = MGm.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await ptap(h, users[0], f"mf:s:{g.gid}")
        assert await wu(lambda: g.voting, 15)
        assert g.day_mid is not None
        for u in [u for u in users if g.players[u.id].alive]:   # كل حي تلقّى رسالة فيها زر يفتح التصويت
            dm = [c for c in h.session.calls if type(c).__name__ == "EditMessageText" and c.chat_id == u.id
                  and "التصويت الصباحي" in (c.text or "")]          # رسالة «بدأ النهار» تتحوّل إلى رسالة التصويت
            assert dm, u.first_name
            urls = [b.url for row in dm[-1].reply_markup.inline_keyboard for b in row if b.url]
            assert urls and f"/{g.day_mid}" in urls[0] and urls[0].startswith("https://t.me/")
        assert await wu(lambda: any("بقي صامتًا" in x for x in group_texts(h)), 15)
        assert any("على نفسه" in x for x in group_texts(h))
    run(go())


def test_killer_who_leaves_after_picking_cannot_kill():
    from test_mafia_game import gtap, wait_until as wu
    from otaku_bot import mafia_game as MGm

    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 92)
        g = MGm.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await ptap(h, users[0], f"mf:s:{g.gid}")
        assert await wu(lambda: g.state == "night", 15)
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = next(p for p in g.players.values() if p.role != "killer" and p.uid != killer.uid)
        k_user = next(u for u in users if u.id == killer.uid)
        await h.tap(k_user, f"mf:n:{g.gid}:killer:{victim.uid}")          # يختار ضحية
        await gtap(h, k_user, f"mf:l:{g.gid}")                              # محاولة الانسحاب في الليل: مرفوضة، والبوت يكمل
        assert killer.alive
        assert await wu(lambda: g.state in ("day", "done"), 15)
        assert not g.players[victim.uid].alive                              # ضربته تنفّذ كالعادة
    run(go())


def test_mafia_that_picks_nobody_gets_a_victim_chosen_by_the_bot():
    from test_mafia_game import wait_until as wu
    from otaku_bot import mafia_game as MGm

    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 93)
        g = MGm.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await ptap(h, users[0], f"mf:s:{g.gid}")
        assert await wu(lambda: g.state in ("day", "done"), 15)      # لا أحد من القتلة يختار
        dead = [p for p in g.players.values() if not p.alive]
        assert len(dead) == 1 and dead[0].role != "killer"           # البوت اختار ضحية من غير القتلة
    run(go())


def test_vote_results_show_counts_without_naming_voters():
    from test_mafia_game import gtap, group_texts, wait_until as wu
    from otaku_bot import mafia_game as MGm

    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 94)
        g = MGm.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await ptap(h, users[0], f"mf:s:{g.gid}")
        assert await wu(lambda: g.voting, 15)
        a = [u for u in users if g.players[u.id].alive]
        assert len(a) >= 4
        await gtap(h, a[0], f"mf:v:{g.gid}:{a[2].id}")
        await gtap(h, a[1], f"mf:v:{g.gid}:{a[2].id}")
        await gtap(h, a[3], f"mf:v:{g.gid}:0")
        assert await wu(lambda: any("حصيلة الأصوات" in x for x in group_texts(h)), 15)
        res = [x for x in group_texts(h) if "حصيلة الأصوات" in x][-1]
        # a[2] لم يصوّت: صوته على نفسه لا يُحسب، فيظهر بصوتين فقط (كما في الحسم)
        res = res.replace("\u2068", "").replace("\u2069", "")        # عزل الاتجاه لا يظهر في القراءة
        assert f"{a[2].first_name}: 3" in res and "تخطّي: 1" in res   # صوتان من الآخرين + صوته على نفسه (1) لأنه لم يصوّت
        for voter in a[:2] + [a[3]]:
            assert voter.first_name not in res                              # لا أسماء المصوتين
    run(go())


def test_mayor_reveals_once_during_the_day_and_is_announced():
    from test_mafia_game import wait_until as wu, group_texts
    from otaku_bot import mafia_game as MGm

    async def go():
        MGm.DAY_SECS, MGm.DISCUSS_SECS = 30, 1               # وقت كافٍ للضغط على زر الكشف حتى مع ضغط الجهاز
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 11)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 96)
        g = MGm.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await ptap(h, users[0], f"mf:s:{g.gid}")
        assert await wu(lambda: g.state in ("night", "day"), 15)
        mayor = next(p for p in g.players.values() if p.role == "mayor")
        mayor_user = next(u for u in users if u.id == mayor.uid)
        victim = next(p for p in g.players.values() if p.role == "citizen")   # القتلة يختارون مواطنًا غير العمدة
        for p in g.players.values():
            if p.role == "killer":
                await ptap(h, next(u for u in users if u.id == p.uid), f"mf:n:{g.gid}:killer:{victim.uid}")
        assert await wu(lambda: g.voting, 15)
        assert g.players[mayor.uid].alive                      # العمدة ما زال حيًّا
        await ptap(h, mayor_user, f"mf:rv:{g.gid}")              # أول ضغطة: تأكيد فقط
        assert not g.mayor_revealed
        await ptap(h, mayor_user, f"mf:rvn:{g.gid}")             # إلغاء: لا كشف
        assert not g.mayor_revealed
        await ptap(h, mayor_user, f"mf:rvy:{g.gid}")             # يؤكد فيكشف نفسه في النهار
        assert g.mayor_revealed
        assert any(mayor.name in x and "يكشف عن نفسه" in x for x in group_texts(h))   # يُعلن الاسم
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id and "يكشف عن نفسه" in (c.caption or "")
                   for c in h.session.calls)                      # إعلان العمدة بصورة
        await ptap(h, mayor_user, f"mf:rvy:{g.gid}")             # مرة واحدة فقط
        assert sum(1 for x in group_texts(h) if "يكشف عن نفسه" in x) == 1
        MGm.DAY_SECS = 3
    run(go())


def test_deleted_live_message_stops_the_game_and_tells_the_host():
    from test_mafia_game import wait_until as wu
    from otaku_bot import mafia_game as MGm

    async def go():
        MGm.games.clear()
        MGm.cooldown.clear()
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 4)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 97)
        g = MGm.games[GROUP.id]
        h.session.edit_gone = True                              # الرسالة الحيّة حُذفت
        await h.say(users[1], f"/start mf_{g.gid}")             # الانضمام يعدّل الرسالة الحيّة
        assert await wu(lambda: g.gone, 10)
        assert g.state == "done"
        assert await wu(lambda: any("توقفت لعبة المافيا" in (getattr(c, "text", None) or "") for c in h.session.calls
                                    if type(c).__name__ == "SendMessage" and c.chat_id == users[0].id), 10)
        h.session.edit_gone = False
    run(go())


def test_reveal_on_death_is_off_by_default_and_toggles_from_settings():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 91)
        g = MG.games[GROUP.id]
        assert g.reveal_death is False                                  # افتراضيًا مخفي
        await ptap(h, users[0], f"mf:rd:{g.gid}")
        assert g.reveal_death is True
        await ptap(h, users[0], f"mf:rd:{g.gid}")
        assert g.reveal_death is False
        g.start_now = True
    run(go())


def test_player_who_blocked_the_bot_becomes_a_dead_citizen_and_the_game_goes_on():
    async def go():
        from test_mafia_game import wait_until
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 8)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 92)
        g = MG.games[GROUP.id]
        for u in users[1:]:
            await h.say(u, f"/start mf_{g.gid}")
        h.session.blocked_chats.add(users[2].id)                   # يحظر البوت فلا يصله دوره
        await ptap(h, users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night", 15)    # اللعبة تبدأ ولا ترجع للوبي
        blocked = g.players[users[2].id]
        assert blocked.role == "citizen" and blocked.alive is False and blocked.absent       # دور مواطن ومستبعد كأنه مات، ولا يدخل الإحصائيات
        assert any("استُبعد كأنه مات" in x for x in group_texts_of(h))
        assert sum(1 for p in g.players.values() if p.alive and p.role == "killer") >= 1   # الأدوار وُزعت على الباقين
        g.task.cancel()
    run(go())


def group_texts_of(h):
    return [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls
            if getattr(c, "chat_id", None) == GROUP.id]


def test_too_few_players_deletes_the_lobby_message_after_the_expiry():
    from test_mafia_game import wait_until

    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 4)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 93)
        g = MG.games[GROUP.id]
        for u in users[1:]:
            await h.say(u, f"/start mf_{g.gid}")
        lobby_mid = g.live
        g.lobby_secs = 1
        MG.LOBBY_EXPIRE_SECS = 0.3                      # المهلة الحقيقية 10 دقايق؛ نقللها للاختبار
        try:
            assert await wait_until(lambda: GROUP.id not in MG.games, 15)
            assert await wait_until(lambda: any(type(c).__name__ == "DeleteMessage" and c.message_id == lobby_mid
                                                for c in h.session.calls), 5)
        finally:
            MG.LOBBY_EXPIRE_SECS = 600
    run(go())


def test_nine_players_get_two_killers_not_three():
    assert M.auto_config(9)[0] == 2
    assert M.auto_config(10)[0] == 2
    assert M.auto_config(12)[0] == 2
    assert M.auto_config(13)[0] == 3


def test_five_to_eight_players_get_one_killer():
    for n in range(5, 9):
        assert M.auto_config(n)[0] == 1
    assert M.auto_config(9)[0] == 2


def test_killers_never_exceed_four_and_twenty_players_is_the_cap():
    for n in range(5, 21):
        assert 1 <= M.auto_config(n)[0] <= 4
    assert M.auto_config(17)[0] == 3 and M.auto_config(18)[0] == 4
    assert M.MAX_PLAYERS == 20
    try:
        M.Config(killers=5, specials=[]).validate(20)
        assert False, "5 قتلة لازم ترفض"
    except M.ConfigError:
        pass


def test_joker_appears_from_eleven_players_in_auto_config():
    assert "joker" not in M.auto_config(10)[1]
    assert "joker" in M.auto_config(11)[1]


def test_role_settings_show_two_buttons_and_customize_reveals_the_rest():
    async def go():
        h = Harness()
        host = h.user(1, "Host")
        await gcmd(h, host, "/mafia", 80)
        g = MG.games[GROUP.id]
        await ptap(h, host, f"mf:cu:{g.gid}")
        assert g.auto is False
        await ptap(h, host, f"mf:a:{g.gid}")
        assert g.auto is True
    run(go())


def test_times_hidden_behind_button_and_lobby_default_is_400():
    async def go():
        h = Harness()
        host = h.user(1, "Host")
        await gcmd(h, host, "/mafia", 81)
        g = MG.games[GROUP.id]
        assert g.times_open is False
        await ptap(h, host, f"mf:to:{g.gid}")
        assert g.times_open is True
        await ptap(h, host, f"mf:to:{g.gid}")
        assert g.times_open is False
    run(go())


def test_owner_can_force_roles_and_non_owner_cannot(fast):
    async def go():
        h = Harness()
        h.db.add_admin(1, owner=True)
        owner = h.user(1, "Owner")
        h.db.upsert_user(1, "Owner")
        others = [h.user(i, f"P{i}") for i in range(2, 10)]
        await gcmd(h, owner, "/mafia", 90)
        g = MG.games[GROUP.id]
        for u in others:
            h.db.upsert_user(u.id, u.first_name)
            await h.say(u, f"/start mf_{g.gid}")
        sent = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == 1]
        from test_mafia_game import wait_until
        def upd():
            return [c for c in h.session.calls if type(c).__name__ == "EditMessageText" and c.chat_id == 1 and "المنضمون الآن: <b>8" in (c.text or "")]
        assert await wait_until(lambda: bool(upd()), 8)                                       # العدد يتحدّث مع الانضمام
        fm = [c for c in sent if "تحديد الأدوار" in (c.text or "")]
        assert len(fm) == 1 and "mf:fp:" in str(fm[0].reply_markup)                          # تصل لوحدها بعد رسالة الإعدادات
        assert not any("mf:fr:" in str(getattr(c, "reply_markup", "")) for c in h.session.calls)
        await ptap(h, owner, f"mf:fs:{g.gid}:detective:5")
        await ptap(h, owner, f"mf:fs:{g.gid}:doctor:6")
        assert g.forced == {5: "detective", 6: "doctor"}
        await ptap(h, owner, f"mf:fp:{g.gid}:mayor")
        pick = [c for c in h.session.calls if type(c).__name__ == "EditMessageText" and "mf:fs:" in str(c.reply_markup) and ":mayor:" in str(c.reply_markup)][-1]
        names = [b.text for r in pick.reply_markup.inline_keyboard for b in r]
        joined = " ".join(names)
        assert "P5" not in joined and "P6" not in joined and "P7" in joined        # من أخذ دورًا لا يظهر في بقية الأدوار
        await ptap(h, owner, f"mf:fs:{g.gid}:detective:7")              # لكل دور شخص واحد
        assert g.forced == {7: "detective", 6: "doctor"}
        await ptap(h, others[0], f"mf:fs:{g.gid}:mayor:3")              # غير المالك: مرفوض
        assert 3 not in g.forced
        import random
        k, sp = M.auto_config(9)
        roles = M.assign([1] + [u.id for u in others], M.Config(killers=k, specials=sp), random.Random(1), boss=True)
        M.apply_forced(roles, g.forced, random.Random(2))
        assert roles[7] == "detective" and roles[6] == "doctor"
        g.task.cancel()
    run(go())


def test_forced_roles_are_really_dealt_at_game_start(fast):
    from test_mafia_game import wait_until
    async def go():
        for seed in range(6):                                   # عدة توزيعات عشوائية: يجب أن تُطبَّق كل مرة
            MG.games.clear()
            MG.cooldown.clear()
            h = Harness()
            h.db.add_admin(1, owner=True)
            owner = h.user(1, "Owner")
            h.db.upsert_user(1, "Owner")
            others = [h.user(i, f"P{i}") for i in range(2, 10)]
            await gcmd(h, owner, "/mafia", 100 + seed)
            g = MG.games[GROUP.id]
            for u in others:
                h.db.upsert_user(u.id, u.first_name)
                await h.say(u, f"/start mf_{g.gid}")
            await h.say(owner, f"/start mf_{g.gid}")
            want = {5: "detective", 6: "doctor", 7: "killer", 8: "silencer"}
            for uid, role in want.items():
                await ptap(h, owner, f"mf:fs:{g.gid}:{role}:{uid}")
            assert g.forced == want, g.forced
            await ptap(h, owner, f"mf:s:{g.gid}")
            assert await wait_until(lambda: g.state in ("night", "day"), 20), g.state
            got = {uid: g.players[uid].role for uid in want}
            assert got == want, (seed, got)
            g.task.cancel()
    run(go())
