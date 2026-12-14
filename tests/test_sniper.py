"""القناص: يظهر من 10 لاعبين، رصاصتان، مواطن = يموت الاثنان، مافيا = يكمل، الطبيب يحمي من الرصاصة."""
import asyncio
import random

import pytest

from harness import Harness, run
from otaku_bot import mafia as M
from otaku_bot import mafia_game as MG
from test_mafia_game import GROUP, fast, gcmd, gtap, wait_until, dms_to  # noqa: F401


ROLES = {1: "killer", 2: "sniper", 3: "doctor", 4: "citizen", 5: "citizen", 6: "citizen"}
ALIVE = set(ROLES)


def test_sniper_only_from_twelve_players_and_unique():
    assert "sniper" not in M.auto_config(11)[1]
    assert M.auto_config(12)[1].count("sniper") == 1
    with pytest.raises(M.ConfigError):
        M.Config(killers=1, specials=["sniper"]).validate(11)
    with pytest.raises(M.ConfigError):
        M.Config(killers=1, specials=["sniper", "sniper"]).validate(12)
    roles = M.assign(list(range(1, 13)), M.Config(*M.auto_config(12)), random.Random(1))
    assert list(roles.values()).count("sniper") == 1


def test_sniper_hitting_mafia_kills_it_and_sniper_survives():
    r = M.resolve_night(ROLES, ALIVE, M.Night(kills=[4], snipe=1, sniper=2))
    assert r.sniper == (2, 1, "mafia") and r.sniper_dead == [1] and r.victims == [4]


def test_sniper_hitting_a_citizen_kills_both():
    r = M.resolve_night(ROLES, ALIVE, M.Night(snipe=4, sniper=2))
    assert r.sniper == (2, 4, "citizen") and set(r.sniper_dead) == {4, 2}


def test_doctor_protects_from_the_bullet_but_it_is_spent():
    r = M.resolve_night(ROLES, ALIVE, M.Night(snipe=4, sniper=2, protect={"doctor": 4}))
    assert r.sniper == (2, 4, "saved") and r.sniper_dead == [] and not r.victims


def test_no_shot_means_nothing_happens():
    r = M.resolve_night(ROLES, ALIVE, M.Night(snipe=None, sniper=2))
    assert r.sniper is None and r.sniper_dead == []


def test_sniper_in_a_real_game_shoots_mafia_and_loses_a_bullet():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 13)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        MG.NIGHT_SECS = 6
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await gtap(h, users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night", 20)
        sn = next(p for p in g.players.values() if p.role == "sniper")
        kl = next(p for p in g.players.values() if p.role == "killer")
        assert g.ammo == 2
        su = next(u for u in users if u.id == sn.uid)
        cit = next(p for p in g.players.values() if p.role == "citizen")
        for p in g.players.values():                     # الطبيب لا يحمي القاتل، والقاتل لا يصيب القناص (يتغير عشوائيًا بلا هذا)
            if p.role == "doctor":
                await h.tap(next(u for u in users if u.id == p.uid), f"mf:n:{g.gid}:doctor:{cit.uid}")
        await h.tap(next(u for u in users if u.id == kl.uid), f"mf:n:{g.gid}:killer:{cit.uid}")
        await h.tap(su, f"mf:n:{g.gid}:sniper:{kl.uid}")
        await h.tap(su, f"mf:nc:{g.gid}:sniper:{kl.uid}")                 # تأكيد الطلقة
        assert await wait_until(lambda: g.state == "day" or g.state == "done" or not g.players[kl.uid].alive, 20)
        assert g.ammo == 1
        assert not g.players[kl.uid].alive and g.players[sn.uid].alive
        for t in [x for x in MG.games.values() if x.task and not x.task.done()]:
            t.task.cancel()
    run(go())


def test_sniped_silencer_cannot_silence_that_night():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 13)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        MG.NIGHT_SECS = 6
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 3, ["sniper"]
        await gtap(h, users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night", 20)
        role = lambda r: next(p.uid for p in g.players.values() if p.role == r)
        sn, sil, kl = role("sniper"), role("silencer"), role("killer")
        cits = [p.uid for p in g.players.values() if p.role == "citizen"]
        await h.tap(by[kl], f"mf:n:{g.gid}:killer:{cits[0]}")
        await h.tap(by[sil], f"mf:n:{g.gid}:silence:{cits[1]}")
        await h.tap(by[sn], f"mf:n:{g.gid}:sniper:{sil}")
        await h.tap(by[sn], f"mf:nc:{g.gid}:sniper:{sil}")
        assert await wait_until(lambda: g.state in ("day", "done") or g.voting, 20)
        assert not g.players[sil].alive
        assert g.silenced is None and not g.silence_muted
        for t in [x for x in MG.games.values() if x.task and not x.task.done()]:
            t.task.cancel()
    run(go())


def test_doctor_has_priority_over_sniper_even_if_shot():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 13)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        MG.NIGHT_SECS = 6
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 1, ["sniper", "doctor"]
        await gtap(h, users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night", 20)
        role = lambda r: next(p.uid for p in g.players.values() if p.role == r)
        sn, doc, kl = role("sniper"), role("doctor"), role("killer")
        cit = next(p.uid for p in g.players.values() if p.role == "citizen")
        await h.tap(by[doc], f"mf:n:{g.gid}:doctor:{cit}")
        await h.tap(by[kl], f"mf:n:{g.gid}:killer:{cit}")
        await h.tap(by[sn], f"mf:n:{g.gid}:sniper:{doc}")
        await h.tap(by[sn], f"mf:nc:{g.gid}:sniper:{doc}")
        assert await wait_until(lambda: g.state in ("day", "done") or g.voting, 20)
        assert g.players[cit].alive                       # حماية الطبيب نفذت قبل أن تصيبه الرصاصة
        assert not g.players[doc].alive
        for t in [x for x in MG.games.values() if x.task and not x.task.done()]:
            t.task.cancel()
    run(go())
