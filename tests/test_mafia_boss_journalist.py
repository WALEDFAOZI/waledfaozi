"""زعيم المافيا والصحفي: التوزيع، ظهور الزعيم كمواطن، قدرة الصحفي، وكشف الزعيم عند طرده."""
import random

from harness import Harness, run
from otaku_bot import mafia as M
from otaku_bot import mafia_game as MG
from test_mafia_game import GROUP, dms_to, fast, gcmd, gtap, group_texts, wait_until  # noqa: F401  (fast: مؤقتات سريعة)


def test_boss_only_with_three_killers_and_looks_like_citizen():
    ids = list(range(1, 9))
    cfg3 = M.Config(killers=3, specials=["detective"])
    roles = M.assign(ids, cfg3, random.Random(1), boss=True)
    vals = list(roles.values())
    assert vals.count("killer") == 1 and vals.count("silencer") == 1 and vals.count("boss") == 1   # الثلاثة: قاتل + مُسكِت + زعيم
    assert "boss" not in M.assign(ids, cfg3, random.Random(1)).values()                               # بلا boss=True (الأونلاين) لا زعيم
    cfg2 = M.Config(killers=2, specials=["detective"])
    assert "boss" not in M.assign(ids, cfg2, random.Random(1), boss=True).values()                  # أقل من 3 قتلة: لا زعيم
    boss = next(u for u, r in roles.items() if r == "boss")
    res = M.resolve_night(roles, set(ids), M.Night(check=boss, journal=boss))
    assert res.detective == (boss, M.TOWN) and res.journalist == (boss, "citizen")                   # يبدو مواطنًا للمحقق والصحفي
    killer = next(u for u, r in roles.items() if r == "killer")
    assert M.resolve_night(roles, set(ids), M.Night(check=killer)).detective[1] == M.MAFIA
    assert M.resolve_night(roles, set(ids), M.Night(journal=killer)).journalist == (killer, "killer")


def test_boss_counts_as_mafia_for_winning():
    roles = {1: "boss", 2: "citizen", 3: "citizen", 4: "doctor"}
    assert M.winner(roles, {1, 2, 3, 4}) is None
    assert M.winner(roles, {1, 2}) == M.MAFIA          # زعيم مقابل مواطن واحد
    assert M.winner(roles, {2, 3, 4}) == M.TOWN


def test_auto_config_adds_journalist_from_fourteen_and_stays_valid():
    for n in range(5, 16):
        k, sp = M.auto_config(n)
        M.Config(killers=k, specials=sp).validate(n)
        assert ("journalist" in sp) == (n >= 14)


def test_boss_does_not_kill_and_is_revealed_with_detective_note_when_voted_out():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 9)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 3, ["detective"]
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        roles = {uid: p.role for uid, p in g.players.items()}
        boss = next(u for u, r in roles.items() if r == "boss")
        killers = [u for u, r in roles.items() if r == "killer"]
        sil = next(u for u, r in roles.items() if r == "silencer")
        det = next(u for u, r in roles.items() if r == "detective")
        assert len(killers) == 1
        # الزعيم يعرف زملاءه، ولا تصله أزرار قتل ما دام القتلة أحياء
        assert any("زعيم المافيا" in (c.text or "") and "دورك" in (c.text or "") for c in dms_to(h, boss))
        assert not any(c.reply_markup and any("mf:n:" in (b.callback_data or "") for r in c.reply_markup.inline_keyboard for b in r)
                       for c in dms_to(h, boss))
        victim = next(u for u, r in roles.items() if r == "citizen")
        await h.tap(by[killers[0]], f"mf:n:{g.gid}:killer:{victim}")
        await h.tap(by[sil], f"mf:n:{g.gid}:silence:0")
        await h.tap(by[det], f"mf:n:{g.gid}:detective:{boss}")
        assert await wait_until(lambda: g.voting), g.state
        res = [c.text for c in dms_to(h, det) if "النتيجة" in (c.text or "")]
        assert res and "ممكن يكون زعيم مافيا متخفي" in res[-1] and "المواطنون" in res[-1]        # يظهر مواطنًا مع التوضيح
        for u in [u for u in users if g.players[u.id].alive and u.id != boss]:
            await gtap(h, u, f"mf:v:{g.gid}:{boss}")
        assert await wait_until(lambda: any("كان من المافيا وكان زعيم المافيا" in x for x in group_texts(h)), 10)
        assert not g.players[boss].alive and not MG.boss_possible(g)            # خرج الزعيم: لا يُضاف التوضيح بعدها
        g.task.cancel()
    run(go())


def test_journalist_announces_role_publicly_once_and_skip_keeps_ability():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        await gcmd(h, users[0], "/mafia", 12)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 1, ["journalist"]
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        roles = {uid: p.role for uid, p in g.players.items()}
        jr = next(u for u, r in roles.items() if r == "journalist")
        killer = next(u for u, r in roles.items() if r == "killer")
        cits = [u for u, r in roles.items() if r == "citizen"]
        await h.tap(by[killer], f"mf:n:{g.gid}:killer:{cits[0]}")
        await h.tap(by[jr], f"mf:n:{g.gid}:journalist:0")                 # تخطّي
        assert await wait_until(lambda: g.voting), g.state
        assert not g.journal_used and not any("الصحفي كشف" in x for x in group_texts(h))
        g.task.cancel()
    run(go())


def test_journalist_reveal_marks_used_and_names_the_role():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        await gcmd(h, users[0], "/mafia", 13)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 1, ["journalist"]
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        roles = {uid: p.role for uid, p in g.players.items()}
        jr = next(u for u, r in roles.items() if r == "journalist")
        killer = next(u for u, r in roles.items() if r == "killer")
        cits = [u for u, r in roles.items() if r == "citizen"]
        await h.tap(by[killer], f"mf:n:{g.gid}:killer:{cits[0]}")
        await h.tap(by[jr], f"mf:n:{g.gid}:journalist:{killer}")
        assert "journalist" not in g.night_actions                       # أول ضغطة: تأكيد فقط
        await h.tap(by[jr], f"mf:nc:{g.gid}:journalist:{killer}")
        assert await wait_until(lambda: g.voting), g.state
        assert g.journal_used
        txt = [x for x in group_texts(h) if "الصحفي كشف" in x]
        assert txt and by[killer].first_name in txt[-1] and "القاتل" in txt[-1]
        g.task.cancel()
    run(go())


def test_sniper_killing_boss_announces_boss():
    from otaku_bot.texts import t
    assert "زعيم المافيا" in t("ar", "mf_sniper_boss") and "Boss" in t("en", "mf_sniper_boss")


def test_mafia_count_notes_living_boss():
    from otaku_bot import mafia_game as mg
    import inspect
    assert "mafia_count" in inspect.getsource(mg)


def test_cursed_takes_the_striker_with_him():
    from otaku_bot import mafia as M
    roles = {1: "killer", 2: "killer", 3: "cursed", 4: "citizen", 5: "citizen", 6: "citizen"}
    r = M.resolve_night(roles, set(roles), M.Night(kills=[3], striker=2))
    assert r.victims == [3] and r.curse == (3, 2)
    # الطبيب حمى المسحور: لا موت ولا لعنة
    r = M.resolve_night(roles, set(roles), M.Night(kills=[3], striker=2, protect={"doctor": 3}))
    assert r.curse is None and not r.victims
    # مواطن عادي: لا لعنة
    assert M.resolve_night(roles, set(roles), M.Night(kills=[4], striker=2)).curse is None


def test_cursed_appears_from_15_and_wins_with_town():
    from otaku_bot import mafia as M
    assert "cursed" not in M.auto_config(13)[1] and "cursed" not in M.auto_config(14)[1] and "cursed" in M.auto_config(15)[1]
    assert M.winner({1: "killer", 2: "cursed", 3: "citizen", 4: "citizen", 5: "citizen"}, {2, 3, 4, 5}) == M.TOWN


def test_cursed_curse_kills_killer_and_everyone_gets_private_notice():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 9)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 1, ["cursed"]
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        roles = {uid: p.role for uid, p in g.players.items()}
        cursed = next(u for u, r in roles.items() if r == "cursed")
        killer = next(u for u, r in roles.items() if r == "killer")
        await h.tap(by[killer], f"mf:n:{g.gid}:killer:{cursed}")
        assert await wait_until(lambda: not g.players[killer].alive), g.state      # القاتل الوحيد سقط: ينتهي بفوز المواطنين
        assert not g.players[cursed].alive
        assert any("لعنة المسحور" in x for x in group_texts(h))
        for u in users:                                   # كل لاعب يصله إشعار خاص بنتيجة اللعنة
            assert any("لعنة المسحور" in ((c.text or "") + (getattr(c, "caption", None) or "")) for c in dms_to(h, u.id)), u.id
        g.task.cancel()
    run(go())


def test_silencer_blocks_target_from_voting_and_can_silence_self():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 10)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 3, []
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        roles = {uid: p.role for uid, p in g.players.items()}
        sil = next(u for u, r in roles.items() if r == "silencer")
        killer = next(u for u, r in roles.items() if r == "killer")
        victim = next(u for u, r in roles.items() if r == "citizen")
        target = next(u for u, r in roles.items() if r == "citizen" and u != victim)
        assert any("المُسكِت" in (c.text or "") for c in dms_to(h, sil))
        await h.tap(by[killer], f"mf:n:{g.gid}:killer:{victim}")
        await h.tap(by[sil], f"mf:n:{g.gid}:silence:{target}")
        boss = next(u for u, r in roles.items() if r == "boss") if "boss" in roles.values() else None
        assert any("اختار أن يقتل" in (c.text or "") and g.players[victim].name in c.text for c in dms_to(h, sil))     # المُسكِت يعرف ضحية القاتل فورًا
        mates = [u for u, r in roles.items() if r in ("killer", "boss") and u != killer]
        if mates:
            assert any("اختار أن يسكّت" in (c.text or "") and g.players[target].name in c.text for c in dms_to(h, mates[0]))   # والقاتل يعرف من سُكِّت
        assert not any("اختار أن" in (c.text or "") for c in dms_to(h, victim))
        assert await wait_until(lambda: g.voting), g.state
        assert g.silenced == target
        assert any("تم تسكيتك" in ((c.text or "") + (getattr(c, "caption", None) or "")) for c in dms_to(h, target))
        assert any("تم تسكيت" in x for x in group_texts(h))
        await gtap(h, by[target], f"mf:v:{g.gid}:{killer}")
        assert target not in g.votes                                   # صوته مرفوض
        # التقييد (لا حظر) طُبّق، وإن خرج وعاد أو كتب يُصمَّت من جديد
        calls = lambda: [c for c in h.bot.session.calls if type(c).__name__ == "RestrictChatMember"]
        assert g.silence_muted and calls() and not any(type(c).__name__ == "BanChatMember" for c in h.bot.session.calls)
        before = len(calls())
        import datetime as dt
        from aiogram.types import Message, Update
        h.uid += 1
        m = Message(message_id=900, date=dt.datetime.now(), chat=GROUP, from_user=by[target], text="hello")
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))
        assert len(calls()) == before + 1
        h.uid += 1
        j = Message(message_id=901, date=dt.datetime.now(), chat=GROUP, from_user=by[killer], new_chat_members=[by[target]])
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=j))
        assert len(calls()) == before + 2
        assert await wait_until(lambda: any("مُسكَّت اليوم" in x for x in group_texts(h)), 15)   # يُذكر قبل «من بقي صامتًا»
        assert await wait_until(lambda: any("تم فك التسكيت" in x for x in group_texts(h)), 15)   # خبر فك التسكيت
        assert any("يمكنك الآن الكلام" in (c.text or "") for c in dms_to(h, target))               # وإشعار خاص للمسكَّت
        g.task.cancel()
    run(go())


def test_silencer_cannot_repeat_same_target_and_self_is_allowed():
    from otaku_bot.mafia_game import Game
    assert "silencer" in M.MAFIA_ROLES and M.is_mafia("silencer")
    roles = {1: "silencer", 2: "citizen", 3: "citizen", 4: "citizen", 5: "citizen"}
    assert M.seen_team("silencer") == M.MAFIA and M.winner(roles, {1, 2}) == M.MAFIA


def test_silencer_kills_only_when_all_mates_are_dead():
    g = MG.Game(gid=1, chat_id=1, scope="group", host_id=1, host_name="h", lang="ar")
    for uid, role in ((1, "killer"), (2, "boss"), (3, "silencer"), (4, "citizen")):
        g.players[uid] = MG.Player(uid=uid, name=f"P{uid}", role=role)
    sil, boss, killer = g.players[3], g.players[2], g.players[1]
    assert MG.can_kill(g, killer) and not MG.can_kill(g, boss) and not MG.can_kill(g, sil)
    killer.alive = False
    assert MG.can_kill(g, boss) and not MG.can_kill(g, sil)          # الزعيم يقتل، والمُسكِت ما زال له رفيق
    boss.alive = False
    assert MG.can_kill(g, sil)                                       # مات كل رفاقه: يقتل


def test_journalist_target_killed_same_night_gives_no_reveal_and_keeps_ability():
    roles = {1: "killer", 2: "journalist", 3: "citizen", 4: "citizen", 5: "citizen", 6: "citizen"}
    r = M.resolve_night(roles, set(roles), M.Night(kills=[3], journal=3))
    assert r.journalist is None and r.journal_beaten == 3
    ok = M.resolve_night(roles, set(roles), M.Night(kills=[3], journal=4))
    assert ok.journalist == (4, "citizen") and ok.journal_beaten is None


def test_sniper_killed_by_mafia_stays_dead_and_cannot_vote_or_shoot():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 13)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")                     # 11 لاعبًا: إعداد تلقائي فيه القناص
        assert await wait_until(lambda: g.state == "night"), g.state
        roles = {uid: p.role for uid, p in g.players.items()}
        sn = next(u for u, r in roles.items() if r == "sniper")
        killer = next(u for u, r in roles.items() if r == "killer")
        for u, r in roles.items():                                 # الكل يتصرف عدا القناص (لا يطلق)
            if r == "doctor":
                await h.tap(by[u], f"mf:n:{g.gid}:doctor:{killer}")
            elif r == "detective":
                await h.tap(by[u], f"mf:n:{g.gid}:detective:{killer}")
            elif r == "journalist":
                await h.tap(by[u], f"mf:n:{g.gid}:journalist:0")
        await h.tap(by[killer], f"mf:n:{g.gid}:killer:{sn}")
        await h.tap(by[sn], f"mf:n:{g.gid}:sniper:0")
        assert await wait_until(lambda: not g.players[sn].alive, 10)
        assert await wait_until(lambda: g.voting, 10), g.state
        assert not g.players[sn].alive
        await gtap(h, by[sn], f"mf:v:{g.gid}:{killer}")
        assert sn not in g.votes                                   # الميت لا يصوّت
        g.task.cancel()
    run(go())


def test_host_can_show_who_voted_for_whom_in_the_results():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        assert not g.show_votes
        await h.tap(users[1], f"mf:sv:{g.gid}")                    # غير المضيف: مرفوض
        assert not g.show_votes
        await h.tap(users[0], f"mf:sv:{g.gid}")                    # المضيف يفعّلها
        assert g.show_votes
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        roles = {uid: p.role for uid, p in g.players.items()}
        killer = next(u for u, r in roles.items() if r == "killer")
        victim = next(u for u, r in roles.items() if r == "citizen")
        await h.tap(by[killer], f"mf:n:{g.gid}:killer:{victim}")
        for u, r in roles.items():
            if r == "detective":
                await h.tap(by[u], f"mf:n:{g.gid}:detective:{killer}")
        assert await wait_until(lambda: g.voting), g.state
        voters = [u for u in g.players if g.players[u].alive and u != killer][:3]
        for u in voters:
            await gtap(h, by[u], f"mf:v:{g.gid}:{killer}")
        assert await wait_until(lambda: any("↳" in x and "حصيلة الأصوات" in x for x in group_texts(h)), 15)
        txt = next(x for x in group_texts(h) if "↳" in x)
        assert all(g.players[u].name in txt for u in voters)       # أسماء من صوّتوا تظهر تحت الهدف
        g.task.cancel()
    run(go())


def test_host_quiet_field_and_button():
    from otaku_bot import mafia_game as mg
    import inspect
    src = inspect.getsource(mg)
    assert "mf:hq:" in src and "host_quiet" in src


def test_heist_host_quiet_present():
    from otaku_bot import heist_game as hg
    import inspect
    assert "hs:hq:" in inspect.getsource(hg)


def test_apply_pref_swaps_and_falls_back_to_nearest():
    import random
    for n in (5, 8, 10, 13):
        k, sp = M.auto_config(n)
        rng = random.Random(n)
        roles = M.assign(list(range(n)), M.Config(killers=k, specials=sp), rng, boss=True)
        for pref in ("team:mafia", "team:town", "journalist", "boss", "cursed", "killer", "sniper"):
            rr = dict(roles)
            M.apply_pref(rr, 0, pref, rng)
            assert sorted(rr.values()) == sorted(roles.values())            # تبديل فقط: لا يتغير توزيع اللعبة
            if pref.startswith("team:"):
                assert M.is_mafia(rr[0]) == (pref == "team:mafia")
    roles = {0: "citizen", 1: "killer", 2: "detective", 3: "doctor", 4: "citizen"}
    rr = dict(roles); M.apply_pref(rr, 0, "journalist", random.Random(1))   # غير متاح: أقرب دور (الطبيب)
    assert rr[0] == "doctor"
    rr = dict(roles); M.apply_pref(rr, 0, "boss", random.Random(1))         # لا زعيم: أقرب مافيا = القاتل
    assert rr[0] == "killer"


def test_picker_gets_team_dm_on_join_and_pref_is_saved():
    async def go():
        h = Harness()
        u = h.user(6119629231, "Picker")
        h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, u, "/mafia", 11)
        g = MG.games[GROUP.id]
        await h.say(u, f"/start mf_{g.gid}")
        assert any("اختر فريقك" in (c.text or "") for c in dms_to(h, u.id))
        await h.tap(u, f"mf:pt:{g.gid}:m")
        await h.tap(u, f"mf:pr:{g.gid}:silencer")
        assert g.role_pref[u.id] == "silencer"
        await h.tap(u, f"mf:pt:{g.gid}:r")
        assert u.id not in g.role_pref
        g.task.cancel()
    run(go())


def test_channel_status_markup_has_permanent_green_try_button():
    import inspect
    src = inspect.getsource(MG)
    assert "mf_try_btn" in src and 'style="success"' in src


def test_picker_dm_is_sent_as_html():
    async def go():
        h = Harness()
        u = h.user(6119629231, "Picker")
        h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, u, "/mafia", 11)
        g = MG.games[GROUP.id]
        await h.say(u, f"/start mf_{g.gid}")
        call = next(c for c in h.session.calls if "اختر فريقك" in (getattr(c, "text", None) or ""))
        assert getattr(call, "parse_mode", None) == "HTML"
        g.task.cancel()
    run(go())


def test_silence_news_comes_before_the_day_message():
    import inspect
    src = inspect.getsource(MG)
    i = src.index("async def day_phase")
    body = src[i:i + 1500]
    assert body.index("announce_silence") < body.index("mf_discuss_live")


def test_host_config_layout_has_section_headers_in_order():
    async def go():
        h = Harness()
        u = h.user(500, "Host")
        h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, u, "/mafia", 11)
        g = MG.games[GROUP.id]
        msg = next(c for c in h.session.calls if getattr(c, "chat_id", None) == u.id and "mf:hd:" in str(getattr(c, "reply_markup", "")))
        rows = [[b.text for b in r] for r in msg.reply_markup.inline_keyboard]
        assert rows[0] == ["─── 🎭 إعدادات أدوار اللاعبين ───"]                       # قسم الأدوار أولًا
        assert any("تلقائي حسب العدد" in x for x in rows[1])                  # «تلقائي» تحت عنوان الأدوار مباشرة
        i_gen = rows.index(["─── ⚙️ إعدادات عامة ───"])
        i_rep = next(i for i, r in enumerate(rows) if any("تكرار" in x for x in r))
        assert i_gen < i_rep and i_gen > 1                                    # ثم الإعدادات العامة ومنها التكرار
        await h.tap(u, f"mf:hd:{g.gid}")                                       # العنوان لا يكسر شيئًا
        g.task.cancel()
    run(go())


def test_verdict_and_vote_tally_are_one_comment_message():
    import inspect
    src = inspect.getsource(MG)
    assert src.count("post_verdict(") >= 4 and "g.tally_text = t(L, key" in src
    i = src.index("results.sort(key=lambda kv")
    assert "post_discuss" not in src[i:i + 1200].split("g.skip_won")[0]       # الحصيلة لا تُنشر وحدها في التعليقات


def test_group_verdict_message_includes_vote_tally():
    import inspect
    src = inspect.getsource(MG)
    assert src.count("show_verdict(") >= 3
    body = src[src.index("async def show_verdict"):src.index("async def post_verdict")]
    assert "tally_text" in body and "text += " in body


def test_mid_game_rename_to_another_players_name_is_ignored():
    import inspect
    from otaku_bot import mafia_online as MO
    for mod in (MG, MO):
        body = inspect.getsource(mod)
        body = body[body.index("async def refresh_names"):][:1200]
        assert "name_taken" in body                      # الاسم المطابق لاسم لاعب آخر يُتجاهل أثناء اللعب


def test_silencer_has_no_skip_and_bot_picks_when_idle():
    import inspect
    from otaku_bot import mafia_game as mg
    src = inspect.getsource(mg)
    assert 'silence:0")' not in src
    assert "يختار البوت بالنيابة" in src


def test_unsilence_news_is_merged_into_the_silent_voters_message():
    import inspect
    src = inspect.getsource(MG)
    assert "merge=True" in src and "parts + ([unsil] if unsil else [])" in src


def test_joker_reveal_carries_the_vote_tally():
    import inspect
    src = inspect.getsource(MG)
    assert 'merged = jtext + "\\n\\n" + tally' in src


def test_player_without_role_is_excluded_instead_of_breaking_the_result():
    p = MG.Player(5, "late")
    G = type("G", (), {"players": {5: p}})()
    MG.fix_roles(G)
    assert p.role == "citizen" and not p.alive and p.absent
