"""فوضى عشوائية على الألعاب: لا يجوز أن ينهار شيء أو تبقى لعبة معلّقة."""
import asyncio
import os

import pytest
from aiogram.types import Chat

from chaos import Chaos, ErrorCatcher
from harness import Harness, run
from otaku_bot import mafia_game as MG
from otaku_bot import spy_game as SG

GROUP = Chat(id=-9001, type="supergroup", title="فوضى")


async def until(cond, timeout):
    t0 = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - t0 < timeout:
        if cond():
            return True
        await asyncio.sleep(0.05)
    return False


@pytest.fixture(autouse=True)
def fast():
    old = (MG.LOBBY_SECS, MG.NIGHT_SECS, MG.DAY_SECS, MG.DISCUSS_SECS, MG.EDIT_GAP, MG.COOLDOWN_SECS, MG.MAX_ROUNDS)
    MG.LOBBY_SECS, MG.NIGHT_SECS, MG.DAY_SECS, MG.DISCUSS_SECS, MG.EDIT_GAP, MG.COOLDOWN_SECS = 2, 1.2, 1.2, 0.5, 0.1, 0
    MG.MAX_ROUNDS = 4
    MG.JOKER_SECS = 2
    MG.JUDGE_SECS = 1
    names = ("NEXT_SECS", "ASK_SECS", "ANSWER_SECS", "VOTE_SECS", "CHOOSE_SECS", "REVOTE_SECS", "GUESS_SECS", "LOBBY_SECS", "EDIT_GAP", "COOLDOWN_SECS", "ROUNDS")
    sold = {n: getattr(SG, n) for n in names}
    SG.NEXT_SECS = SG.ASK_SECS = SG.ANSWER_SECS = SG.VOTE_SECS = SG.CHOOSE_SECS = SG.REVOTE_SECS = SG.GUESS_SECS = 2
    SG.LOBBY_SECS, SG.EDIT_GAP, SG.COOLDOWN_SECS, SG.ROUNDS = 2, 0.1, 0, 3
    MG.games.clear(); SG.games.clear()
    yield
    MG.LOBBY_SECS, MG.NIGHT_SECS, MG.DAY_SECS, MG.DISCUSS_SECS, MG.EDIT_GAP, MG.COOLDOWN_SECS, MG.MAX_ROUNDS = old
    for n, v in sold.items():
        setattr(SG, n, v)
    MG.JOKER_SECS = 60
    MG.JUDGE_SECS = 30
    MG.games.clear(); SG.games.clear()


SEEDS = range(12) if os.getenv("CHAOS") else range(2)


@pytest.mark.parametrize("seed", SEEDS)
def test_mafia_survives_random_taps_and_always_ends(seed):
    async def go():
        with ErrorCatcher() as ec:
            h = Harness()
            users = [h.user(i, f"P{i}") for i in range(1, 8)]
            for u in users:
                h.db.upsert_user(u.id, u.first_name)
            ch = Chaos(h, users, GROUP, seed)
            await ch.say(users[0], "/mafia")
            g = MG.games.get(GROUP.id)
            assert g, "اللعبة لم تبدأ"
            for u in users:
                await h.say(u, f"/start mf_{g.gid}")
            await ch.tap(GROUP.id, f"mf:s:{g.gid}", users[0])
            deadline = asyncio.get_event_loop().time() + 35
            while GROUP.id in MG.games and asyncio.get_event_loop().time() < deadline:
                await ch.step()
                await asyncio.sleep(0.02)
            ended = await until(lambda: GROUP.id not in MG.games or MG.games[GROUP.id].state in ("done", "lobby"), 15)
            for t in [x for x in MG.games.values() if x.task and not x.task.done()]:
                t.task.cancel()
            assert not ec.errors, ec.errors[:3]
            assert ended, "اللعبة علقت ولم تنتهِ"
    run(go())


@pytest.mark.parametrize("seed", SEEDS)
def test_mafia_19_players_all_new_roles_survives_chaos(seed):
    async def go():
        with ErrorCatcher() as ec:
            h = Harness()
            users = [h.user(i, f"P{i}") for i in range(1, 20)]
            for u in users:
                h.db.upsert_user(u.id, u.first_name)
            ch = Chaos(h, users, GROUP, seed)
            await ch.say(users[0], "/mafia")
            g = MG.games.get(GROUP.id)
            assert g, "اللعبة لم تبدأ"
            for u in users:
                await h.say(u, f"/start mf_{g.gid}")
            await ch.tap(GROUP.id, f"mf:s:{g.gid}", users[0])
            deadline = asyncio.get_event_loop().time() + 60
            while GROUP.id in MG.games and asyncio.get_event_loop().time() < deadline:
                await ch.step()
                await asyncio.sleep(0.02)
            ended = await until(lambda: GROUP.id not in MG.games or MG.games[GROUP.id].state in ("done", "lobby"), 15)
            for t in [x for x in MG.games.values() if x.task and not x.task.done()]:
                t.task.cancel()
            assert not ec.errors, ec.errors[:3]
            assert ended, "اللعبة علقت ولم تنتهِ"
    run(go())


@pytest.mark.parametrize("seed", SEEDS)
def test_spy_survives_random_taps_and_always_ends(seed):
    async def go():
        with ErrorCatcher() as ec:
            h = Harness()
            users = [h.user(i, f"P{i}") for i in range(1, 6)]
            for u in users:
                h.db.upsert_user(u.id, u.first_name)
            ch = Chaos(h, users, GROUP, seed)
            await ch.say(users[0], "/spy")
            g = SG.games.get(GROUP.id)
            assert g, "اللعبة لم تبدأ"
            for u in users[1:]:
                await ch.tap(GROUP.id, f"sp:j:{g.gid}", u)
            await ch.tap(GROUP.id, f"sp:s:{g.gid}", users[0])
            deadline = asyncio.get_event_loop().time() + 35
            while GROUP.id in SG.games and asyncio.get_event_loop().time() < deadline:
                await ch.step()
                await asyncio.sleep(0.02)
            ended = await until(lambda: GROUP.id not in SG.games or SG.games[GROUP.id].state in ("done", "lobby"), 20)
            for x in [x for x in SG.games.values() if x.task and not x.task.done()]:
                x.task.cancel()
            assert not ec.errors, ec.errors[:3]
            assert ended, "اللعبة علقت ولم تنتهِ"
    run(go())


def live_tasks(owner: str) -> list:
    """مهام اللعبة الجارية (حسب اسم الدالة) في حلقة الأحداث الحالية."""
    return [t for t in asyncio.all_tasks() if not t.done() and owner in getattr(t.get_coro(), "__qualname__", "")]


@pytest.mark.parametrize("seed", SEEDS)
def test_group_quiz_survives_random_taps_and_always_ends(seed):
    from otaku_bot import group
    old = (group.LOBBY_SECONDS, group.Q_SECONDS, group.PAUSE, group.CHAT_COOLDOWN, group.START_COOLDOWN)
    group.LOBBY_SECONDS, group.Q_SECONDS, group.PAUSE, group.CHAT_COOLDOWN, group.START_COOLDOWN = 1, 1, 0.05, 0, 0

    async def go():
        with ErrorCatcher() as ec:
            h = Harness()
            users = [h.user(i, f"P{i}") for i in range(1, 6)]
            for u in users:
                h.db.upsert_user(u.id, u.first_name)
            ch = Chaos(h, users, GROUP, seed)
            await ch.say(users[0], "/play")
            deadline = asyncio.get_event_loop().time() + 25
            while asyncio.get_event_loop().time() < deadline and (live_tasks("build_group_router") or ch.idx < 5):
                await ch.step()
                await asyncio.sleep(0.02)
            ended = await until(lambda: not live_tasks("build_group_router"), 45)
            for t in live_tasks("build_group_router"):
                t.cancel()
            assert not ec.errors, ec.errors[:3]
            assert ended, "لعبة المجموعة علقت"
    try:
        run(go())
    finally:
        group.LOBBY_SECONDS, group.Q_SECONDS, group.PAUSE, group.CHAT_COOLDOWN, group.START_COOLDOWN = old


@pytest.mark.parametrize("seed", SEEDS)
def test_online_and_arcade_matches_survive_random_taps_and_finish(seed):
    from otaku_bot import arcade, online
    old = (online.ROUND_SECS, online.GAP_SECS, online.ROUNDS)
    online.ROUND_SECS, online.GAP_SECS, online.ROUNDS = 1.2, 0, 3

    async def go():
        with ErrorCatcher() as ec:
            h = Harness()
            users = [h.user(i, f"P{i}") for i in range(1, 5)]
            for u in users:
                h.db.upsert_user(u.id, u.first_name)
            ch = Chaos(h, users, GROUP, seed)
            for u in users[:2]:
                await h.tap(u, "on:j:quiz")
            for u in users[2:]:
                await h.tap(u, "ar:q:xo")
            deadline = asyncio.get_event_loop().time() + 25
            while asyncio.get_event_loop().time() < deadline:
                await ch.step()
                await asyncio.sleep(0.02)
                if not online.matches and not [m for m in arcade.matches.values() if m.state == "play"]:
                    break
            ended = await until(lambda: not online.matches, 20)
            for m in list(online.matches.values()):
                if m.task:
                    m.task.cancel()
            assert not ec.errors, ec.errors[:3]
            assert ended, "مباراة أونلاين علقت"
    try:
        run(go())
    finally:
        online.ROUND_SECS, online.GAP_SECS, online.ROUNDS = old
        online.matches.clear(); online.user_match.clear()
        for k in online.queue:
            online.queue[k].clear()
