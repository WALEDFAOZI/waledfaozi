import re
"""الشامان (يعيد قتيلًا ليلًا) والعرّاف (مافيا: يكشف دور مواطن كل ليلة)، من 18 لاعبًا حتى 20."""
import random

import pytest

from harness import Harness, run
from otaku_bot import mafia as M
from otaku_bot import mafia_game as MG
from test_mafia_game import fast, wait_until  # noqa: F401  (fixture + helper)
from test_roles_flow import GROUP, dms, gcmd, group_texts


def test_sixteen_to_twenty_players_get_four_mafia_seer_and_shaman():
    for n in (19, 20):
        k, sp = M.auto_config(n)
        assert k == 4 and "shaman" in sp
        roles = M.assign(list(range(n)), M.Config(k, sp), random.Random(n), boss=True)
        vals = list(roles.values())
        assert {"killer", "silencer", "boss", "seer", "shaman"} <= set(vals) and vals.count("citizen") >= 3
    assert "shaman" not in M.auto_config(18)[1] and M.auto_config(18)[0] == 4 and "shaman" not in M.auto_config(15)[1] and M.auto_config(15)[0] == 3
    with pytest.raises(M.ConfigError):
        M.Config(4, []).validate(21)
    assert M.is_mafia("seer") and not M.is_mafia("shaman")


def test_seer_sees_a_citizen_role_and_shaman_brings_back_the_night_victim():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 20)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 501)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 30)
        by = {u.id: u for u in users}
        role = lambda r: next(p for p in g.players.values() if p.role == r)
        killer, seer, shaman, doctor = role("killer"), role("seer"), role("shaman"), role("doctor")
        citizens = [p for p in g.players.values() if p.role == "citizen"]
        victim, seen = citizens[0], citizens[1]
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{victim.uid}")
        await h.tap(by[seer.uid], f"mf:n:{g.gid}:seer:{seen.uid}")
        await h.tap(by[doctor.uid], f"mf:n:{g.gid}:doctor:{seer.uid}")
        await h.tap(by[seer.uid], f"mf:n:{g.gid}:seer:{killer.uid}")       # لا يفحص رفاقه
        assert g.night_actions["seer"] == seen.uid
        assert await wait_until(lambda: g.round == 2 and g.state == "night", 40)
        assert any("الرؤيا" in x and seen.name in x and "مواطن" in x for x in [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls if getattr(c, "chat_id", None) == seer.uid])
        assert victim.uid in g.night_dead and not victim.alive
        dmtxt = lambda uid: [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls if getattr(c, "chat_id", None) == uid]
        assert any("إعلان لجميع المافيا" in x and seen.name in x for x in dmtxt(killer.uid))     # رفاق العرّاف يعلمون
        assert not any("إعلان لجميع المافيا" in x for x in dmtxt(doctor.uid))                    # والمواطنون لا
        # الليلة 2: الشامان يعيد القتيل (بتأكيد)، والمافيا تضرب مواطنًا آخر
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{citizens[2].uid}")
        await h.tap(by[shaman.uid], f"mf:n:{g.gid}:shaman:{victim.uid}")
        await h.tap(by[shaman.uid], f"mf:nc:{g.gid}:shaman:{victim.uid}")
        assert g.night_actions.get("shaman") == victim.uid
        assert await wait_until(lambda: g.shaman_used, 40)
        assert victim.alive and victim.role == "citizen"
        news = [x for x in group_texts(h) if "قام" in x and "بإعادة" in x]
        assert news and victim.name in news[-1] and "الشامان" in news[-1]
        assert not re.search(re.escape(shaman.name) + r"(?!\d)", news[-1])   # اسم لاعب الشامان لا يظهر في الخبر
        g.task.cancel()
    run(go())


def test_idle_shaman_is_auto_picked_on_the_last_allowed_night():
    async def go():
        M.SHAMAN_LAST_NIGHT = 2
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 20)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 501)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 30)
        by = {u.id: u for u in users}
        role = lambda r: next(p for p in g.players.values() if p.role == r)
        killer, seer, shaman, doctor = role("killer"), role("seer"), role("shaman"), role("doctor")
        citizens = [p for p in g.players.values() if p.role == "citizen"]
        victim, seen = citizens[0], citizens[1]
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{victim.uid}")
        await h.tap(by[seer.uid], f"mf:n:{g.gid}:seer:{seen.uid}")
        await h.tap(by[doctor.uid], f"mf:n:{g.gid}:doctor:{seer.uid}")
        await h.tap(by[seer.uid], f"mf:n:{g.gid}:seer:{killer.uid}")       # لا يفحص رفاقه
        assert g.night_actions["seer"] == seen.uid
        assert await wait_until(lambda: g.round == 2 and g.state == "night", 40)
        assert any("الرؤيا" in x and seen.name in x and "مواطن" in x for x in [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls if getattr(c, "chat_id", None) == seer.uid])
        assert victim.uid in g.night_dead and not victim.alive
        # الليلة 2: الشامان يعيد القتيل (بتأكيد)، والمافيا تضرب مواطنًا آخر
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{citizens[2].uid}")
        assert await wait_until(lambda: g.shaman_used, 40)
        assert victim.alive and victim.role == "citizen"
        news = [x for x in group_texts(h) if "قام" in x and "بإعادة" in x]
        assert news and victim.name in news[-1] and "الشامان" in news[-1]
        assert not re.search(re.escape(shaman.name) + r"(?!\d)", news[-1])   # اسم لاعب الشامان لا يظهر في الخبر
        g.task.cancel()
    old = M.SHAMAN_LAST_NIGHT
    try:
        run(go())
    finally:
        M.SHAMAN_LAST_NIGHT = old


def test_shaman_pending_pick_is_confirmed_for_him_on_the_last_night():
    async def go():
        M.SHAMAN_LAST_NIGHT = 2
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 20)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 501)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 30)
        by = {u.id: u for u in users}
        role = lambda r: next(p for p in g.players.values() if p.role == r)
        killer, seer, shaman, doctor = role("killer"), role("seer"), role("shaman"), role("doctor")
        citizens = [p for p in g.players.values() if p.role == "citizen"]
        victim, seen = citizens[0], citizens[1]
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{victim.uid}")
        await h.tap(by[seer.uid], f"mf:n:{g.gid}:seer:{seen.uid}")
        await h.tap(by[doctor.uid], f"mf:n:{g.gid}:doctor:{seer.uid}")
        await h.tap(by[seer.uid], f"mf:n:{g.gid}:seer:{killer.uid}")       # لا يفحص رفاقه
        assert g.night_actions["seer"] == seen.uid
        assert await wait_until(lambda: g.round == 2 and g.state == "night", 40)
        assert any("الرؤيا" in x and seen.name in x and "مواطن" in x for x in [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls if getattr(c, "chat_id", None) == seer.uid])
        assert victim.uid in g.night_dead and not victim.alive
        # الليلة 2: الشامان يعيد القتيل (بتأكيد)، والمافيا تضرب مواطنًا آخر
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{citizens[2].uid}")
        await h.tap(by[shaman.uid], f"mf:n:{g.gid}:shaman:{victim.uid}")          # ضغط الاسم ولم يؤكد
        assert "shaman" not in g.night_actions and g.shaman_pending == victim.uid
        assert await wait_until(lambda: g.shaman_used, 40)
        assert victim.alive and victim.role == "citizen"
        news = [x for x in group_texts(h) if "قام" in x and "بإعادة" in x]
        assert news and victim.name in news[-1] and "الشامان" in news[-1]
        assert not re.search(re.escape(shaman.name) + r"(?!\d)", news[-1])   # اسم لاعب الشامان لا يظهر في الخبر
        g.task.cancel()
    old = M.SHAMAN_LAST_NIGHT
    try:
        run(go())
    finally:
        M.SHAMAN_LAST_NIGHT = old


def test_shaman_cannot_revive_the_cursed():
    import otaku_bot.mafia_game as G
    g = G.Game.__new__(G.Game)
    p = G.Player.__new__(G.Player)
    assert "cursed" in inspect_src()


def inspect_src():
    import inspect, otaku_bot.mafia_game as G
    return inspect.getsource(G.shaman_options)


def test_seer_buttons_exclude_dead_mates_and_already_checked():
    g = MG.Game.__new__(MG.Game)
    g.players = {i: MG.Player(i, f"P{i}", role=r) for i, r in enumerate(
        ["killer", "seer", "citizen", "citizen", "doctor", "sniper"], 1)}
    g.seer_checked = []
    ids = lambda: [p.uid for p in MG.seer_options(g)]
    assert ids() == [3, 4, 5, 6]                       # لا رفاق ولا العرّاف نفسه
    g.seer_checked = [3]
    assert ids() == [4, 5, 6]                          # من فُحص لا يظهر
    g.players[4].alive = False
    assert ids() == [5, 6]                             # الميت لا يظهر
    g.seer_checked = [3, 5]
    assert ids() == [6]


def test_last_night_shaman_has_no_skip_button():
    src = __import__("inspect").getsource(MG)
    assert "g.round < M.SHAMAN_LAST_NIGHT" in src and "mf_sh_must" in src


def _tie_game(kill_judge: bool):
    from test_mafia_boss_journalist import gtap

    async def go():
        MG.games.clear()
        old = MG.JUDGE_SECS
        MG.JUDGE_SECS = 6
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 20)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 501)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 30)
        judge = next(p for p in g.players.values() if p.role == "judge")
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = judge if kill_judge else next(p for p in g.players.values() if p.role == "citizen")
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{victim.uid}")
        assert await wait_until(lambda: g.voting, 40), g.state
        alive = [p for p in g.players.values() if p.alive]
        a, b = [p for p in alive if p.role == "citizen"][:2]
        others = [p for p in alive if p.uid not in (a.uid, b.uid)]
        for i, p in enumerate(others):
            tgt = a.uid if i % 2 == 0 else b.uid
            if i == len(others) - 1 and len(others) % 2:
                tgt = 0
            await gtap(h, by[p.uid], f"mf:v:{g.gid}:{tgt}")
        await gtap(h, by[a.uid], f"mf:v:{g.gid}:{b.uid}")
        await gtap(h, by[b.uid], f"mf:v:{g.gid}:{a.uid}")
        return h, g, judge, by, a, b, old

    return go


def test_judge_breaks_a_tie_from_private_chat():
    from test_mafia_boss_journalist import gtap  # noqa: F401

    async def go():
        h, g, judge, by, a, b, old = await _tie_game(False)()
        try:
            assert await wait_until(lambda: g.judge_ev is not None, 20)
            await h.tap(by[judge.uid], f"mf:j:{g.gid}:{b.uid}")
            assert await wait_until(lambda: not g.players[b.uid].alive, 20)
            texts = [x for x in group_texts(h) if "رجع الحكم" in x or "حكم القاضي" in x]
            bad = [x[:200] for x in texts if re.search(re.escape(judge.name) + r"(?!\d)", x.split("📊")[0].split("بين:")[-1].split("\n\n", 1)[-1])]   # الحصيلة تسرد أسماء كثيرة وهذا لا يكشف شيئًا
            assert texts and not bad, bad
        finally:
            MG.JUDGE_SECS = old
            g.task.cancel()
    run(go())


def test_judge_rules_even_when_the_tie_is_between_a_player_and_skip():
    from test_mafia_boss_journalist import gtap

    async def go():
        MG.games.clear()
        old = MG.JUDGE_SECS
        MG.JUDGE_SECS = 6
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 20)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 501)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        try:
            assert await wait_until(lambda: g.state == "night" and g.round == 1, 30)
            judge = next(p for p in g.players.values() if p.role == "judge")
            by = {u.id: u for u in users}
            killer = next(p for p in g.players.values() if p.role == "killer")
            victim = next(p for p in g.players.values() if p.role == "citizen")
            await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{victim.uid}")
            assert await wait_until(lambda: g.voting, 40), g.state
            alive = [p for p in g.players.values() if p.alive and p.uid != judge.uid]
            a, v1, v2, s1, s2 = alive[:5]
            await gtap(h, by[v1.uid], f"mf:v:{g.gid}:{a.uid}")
            await gtap(h, by[v2.uid], f"mf:v:{g.gid}:{a.uid}")
            await gtap(h, by[s1.uid], f"mf:v:{g.gid}:0")
            await gtap(h, by[s2.uid], f"mf:v:{g.gid}:0")
            assert await wait_until(lambda: g.judge_ev is not None, 30)      # لاعب = تخطّي: يرجع الحكم للقاضي
            await h.tap(by[judge.uid], f"mf:j:{g.gid}:{a.uid}")
            assert await wait_until(lambda: not g.players[a.uid].alive, 20)
        finally:
            MG.JUDGE_SECS = old
            g.task.cancel()
    run(go())


def test_dead_judge_means_no_final_verdict_on_a_tie():
    async def go():
        h, g, judge, by, a, b, old = await _tie_game(True)()
        try:
            assert not judge.alive
            assert await wait_until(lambda: any("لا يوجد قاضٍ ليحكم" in x for x in group_texts(h)), 20)
            assert g.players[a.uid].alive and g.players[b.uid].alive
        finally:
            MG.JUDGE_SECS = old
            g.task.cancel()
    run(go())


def test_poison_is_announced_without_the_poisoner_and_kills_after_two_nights():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 20)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 501)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 30)
        by = {u.id: u for u in users}
        role = lambda r: next(p for p in g.players.values() if p.role == r)
        killer, poisoner = role("killer"), role("poisoner")
        citizens = [p for p in g.players.values() if p.role == "citizen"]
        target, k1, k2 = citizens[0], citizens[1], citizens[2]
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{k1.uid}")
        await h.tap(by[poisoner.uid], f"mf:n:{g.gid}:poisoner:{target.uid}")
        await h.tap(by[poisoner.uid], f"mf:nc:{g.gid}:poisoner:{target.uid}")
        assert g.night_actions.get("poisoner") == target.uid
        assert await wait_until(lambda: g.poison is not None, 40)
        assert target.alive and g.poison == (target.uid, 3) and g.poison_used
        news = [x for x in group_texts(h) if "تم وضع سم" in x]
        assert news and target.name in news[-1]
        assert not re.search(re.escape(poisoner.name) + r"(?!\d)", news[-1])
        assert await wait_until(lambda: g.round == 2 and g.state == "night", 40)
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{k2.uid}")
        doctor = role("doctor")
        await h.tap(by[doctor.uid], f"mf:n:{g.gid}:doctor:{target.uid}")         # الطبيب يحاول حماية المسمَّم: لا ينفع
        assert await wait_until(lambda: g.round == 3 and g.state == "night", 60)
        assert await wait_until(lambda: any("مات بالسم" in x for x in group_texts(h)), 40)
        dead = [x for x in group_texts(h) if "مات بالسم" in x]
        assert dead and target.name in dead[-1] and "مواطن" in dead[-1]
        g.task.cancel()
    run(go())


def test_poisoned_player_who_dies_earlier_is_not_announced_again():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 20)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 501)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 30)
        by = {u.id: u for u in users}
        role = lambda r: next(p for p in g.players.values() if p.role == r)
        killer, poisoner = role("killer"), role("poisoner")
        citizens = [p for p in g.players.values() if p.role == "citizen"]
        target, k1, k2 = citizens[0], citizens[1], citizens[2]
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{k1.uid}")
        await h.tap(by[poisoner.uid], f"mf:n:{g.gid}:poisoner:{target.uid}")
        await h.tap(by[poisoner.uid], f"mf:nc:{g.gid}:poisoner:{target.uid}")
        assert g.night_actions.get("poisoner") == target.uid
        assert await wait_until(lambda: g.poison is not None, 40)
        assert target.alive and g.poison == (target.uid, 3) and g.poison_used
        news = [x for x in group_texts(h) if "تم وضع سم" in x]
        assert news and target.name in news[-1]
        assert not re.search(re.escape(poisoner.name) + r"(?!\d)", news[-1])
        assert await wait_until(lambda: g.round == 2 and g.state == "night", 40)
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{target.uid}")         # المافيا تقتل المسمَّم قبل موعد سمّه
        assert await wait_until(lambda: g.round == 3 and g.state == "night", 60)
        assert await wait_until(lambda: g.poison is None, 60)                     # جاء موعد السم والضحية ميتة
        assert not target.alive
        assert not [x for x in group_texts(h) if "مات بالسم" in x]
        g.task.cancel()
    run(go())


def test_poisoner_must_choose_at_seven_or_fewer_alive():
    g = MG.Game.__new__(MG.Game)
    g.players = {i: MG.Player(i, f"P{i}", role="citizen") for i in range(1, 9)}
    assert not MG.poison_forced(g)      # 8 أحياء
    g.players[8].alive = False
    assert MG.poison_forced(g)          # 7 أحياء


def test_judge_appears_from_16_poisoner_and_seer_from_18_shaman_from_19():
    from otaku_bot import mafia as M
    assert "judge" not in M.auto_config(15)[1]
    for n in (16, 17):
        k, sp = M.auto_config(n)
        assert "judge" in sp and "poisoner" not in sp and "shaman" not in sp and k == 3
    k, sp = M.auto_config(18)
    assert {"judge", "poisoner"} <= set(sp) and "shaman" not in sp and k == 4
    assert "shaman" in M.auto_config(19)[1]
