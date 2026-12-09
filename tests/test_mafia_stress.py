"""اختبار ضغط: ألعاب كاملة بأدوار كل الأعداد (13-15 لاعبًا) بتصرفات عشوائية، للتأكد أنها تنتهي بلا أخطاء ولا تعلق."""
import random

import pytest

from harness import Harness, run
from otaku_bot import mafia_game as MG
from test_mafia_game import GROUP, fast, gcmd, gtap, wait_until  # noqa: F401  (fast: مؤقتات سريعة)


@pytest.mark.parametrize("n,seed", [(13, 1), (14, 2), (15, 3), (11, 4), (9, 5)])
def test_random_full_game_finishes_without_errors(n, seed):
    async def go():
        rnd = random.Random(seed)
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, n + 1)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night", 10), g.state
        seen_roles = {p.role for p in g.players.values()}
        last_round = 0
        import time as _time
        t_end = _time.monotonic() + 150
        while _time.monotonic() < t_end:                      # حلقة قيادة: كل لاعب حي يتصرف عشوائيًا
            if g.state == "done" or g.task is None or g.task.done():
                break
            alive = [p for p in g.players.values() if p.alive]
            if g.state == "night":
                for p in alive:
                    others = [q.uid for q in alive if q.uid != p.uid]
                    town = [q.uid for q in alive if q.role not in ("killer", "boss", "silencer")]
                    try:
                        if MG.can_kill(g, p) and town:
                            await h.tap(by[p.uid], f"mf:n:{g.gid}:killer:{rnd.choice(town)}")
                        if p.role in ("doctor", "detective") and others:
                            await h.tap(by[p.uid], f"mf:n:{g.gid}:{p.role}:{rnd.choice(others)}")
                        if p.role == "journalist":
                            await h.tap(by[p.uid], f"mf:n:{g.gid}:journalist:{rnd.choice(others + [0])}")
                        if p.role == "sniper":
                            tg = rnd.choice(others + [0, 0])
                            await h.tap(by[p.uid], f"mf:n:{g.gid}:sniper:{tg}")
                            if tg:
                                await h.tap(by[p.uid], f"mf:nc:{g.gid}:sniper:{tg}")
                        if p.role == "silencer":
                            await h.tap(by[p.uid], f"mf:n:{g.gid}:silence:{rnd.choice([q.uid for q in alive] + [0])}")
                    except Exception:  # noqa: BLE001
                        raise
            elif g.state == "day" and g.voting:
                for p in alive:
                    await gtap(h, by[p.uid], f"mf:v:{g.gid}:{rnd.choice([q.uid for q in alive if q.uid != p.uid] + [0])}")
            elif g.state == "joker" and g.joker_uid:
                tgt = [q.uid for q in alive if q.uid != g.joker_uid]
                if tgt:
                    await h.tap(by[g.joker_uid], f"mf:jc:{g.gid}:{rnd.choice(tgt)}")
            await wait_until(lambda: False, 0.05)
        ok = await wait_until(lambda: g.state == "done" or g.task is None or g.task.done(), 60)
        if not ok:
            import io, time as _t
            buf = io.StringIO(); g.task.print_stack(file=buf, limit=6)
            print("STACK", buf.getvalue(), "deadline_left", g.vote_deadline - _t.monotonic(), "dayS", g.day_secs, g.discuss_secs)
        assert ok, (g.state, g.round, g.voting, g.silenced, g.task and g.task.done(), [(p.name, p.role, p.alive) for p in g.players.values()])
        bad = [getattr(c, "text", "") for c in h.session.calls if "تعذّر" in (getattr(c, "text", "") or "") or "Traceback" in (getattr(c, "text", "") or "")]
        assert not bad, bad[:2]                                     # لا بلاغ أخطاء
        assert seen_roles
    run(go())
