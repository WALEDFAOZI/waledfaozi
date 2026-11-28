"""الأدوار في اللعبة الفعلية: المحقق (النتيجة + منع تكرار الشخص)."""
import datetime as dt

from aiogram.types import Chat, Message, MessageEntity, Update

from harness import Harness, run
from otaku_bot import mafia_game as MG
from test_mafia_game import fast, wait_until  # noqa: F401  (fixture + helper)

GROUP = Chat(id=-2601, type="supergroup", title="أدوار")


async def gcmd(h, user, text, mid):
    h.uid += 1
    ents = [MessageEntity(type="bot_command", offset=0, length=len(text.split()[0]))]
    m = Message(message_id=mid, date=dt.datetime.now(), chat=GROUP, from_user=user, text=text, entities=ents)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))


def dms(h, uid):
    return [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == uid]


def alerts(h):
    return [c for c in h.session.calls if type(c).__name__ == "AnswerCallbackQuery" and getattr(c, "show_alert", False)]


def test_detective_gets_the_result_and_cannot_repeat_the_same_person_in_the_next_cycle():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 91)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 20)
        by = {u.id: u for u in users}
        det = next(p for p in g.players.values() if p.role == "detective")
        others = [p for p in g.players.values() if p.alive and p.uid != det.uid and p.role != "killer"]
        target = others[0]
        # القاتل يضرب مواطناً غير المحقق، عشان المحقق يبقى حيّاً للليلة التالية
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = next(p for p in g.players.values() if p.alive and p.role == "citizen" and p.uid != det.uid)
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{victim.uid}")
        await h.tap(by[det.uid], f"mf:n:{g.gid}:detective:{target.uid}")
        result = [c.text for c in dms(h, det.uid) if target.name in (c.text or "")]
        expected_team = "المافيا" if g.players[target.uid].role == "killer" else "المواطنون"
        assert result and any(expected_team in (x or "") for x in result)
        # ينتهي الليل، وفي الليلة التالية ما يقدر يحقق مع نفس الشخص
        assert await wait_until(lambda: g.state == "night" and g.round == 2, 25)
        n_alerts = len(alerts(h))
        await h.tap(by[det.uid], f"mf:n:{g.gid}:detective:{target.uid}")
        new = alerts(h)[n_alerts:]
        assert new and "حققت مع هذا الشخص قبل" in new[-1].text
    run(go())


def test_joker_voted_out_reveals_and_only_he_takes_someone_with_him():
    from aiogram.types import CallbackQuery

    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 11)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 92)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 25)
        by = {u.id: u for u in users}
        joker = next(p for p in g.players.values() if p.role == "joker")
        assert await wait_until(lambda: g.voting, 25)
        for p in g.players.values():                       # الكل يصوّت على المجنون
            if p.alive:
                g.votes[p.uid] = joker.uid
        ok = await wait_until(lambda: g.state == "joker", 25)
        assert ok, (g.state, g.round, g.last_out, [(p.name, p.role, p.alive) for p in g.players.values()])
        # غير المجنون ما يقدر يختار الضحية
        other = next(p for p in g.players.values() if p.alive and p.uid != joker.uid)
        victim = next(p for p in g.players.values() if p.alive and p.uid not in (joker.uid, other.uid) and p.role == "citizen")
        h.uid += 1
        cb = CallbackQuery(id="jk1", from_user=by[other.uid], chat_instance="g", data=f"mf:jk:{g.gid}:{victim.uid}",
                           message=Message(message_id=601, date=dt.datetime.now(), chat=GROUP, text="."))
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))
        assert g.joker_pick is None
        # المجنون يسحب الضحية
        h.uid += 1
        cb2 = CallbackQuery(id="jk2", from_user=by[joker.uid], chat_instance="g", data=f"mf:jk:{g.gid}:{victim.uid}",
                            message=Message(message_id=602, date=dt.datetime.now(), chat=GROUP, text="."))
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb2))
        assert await wait_until(lambda: g.joker_pick == victim.uid, 10)
        assert await wait_until(lambda: g.players[victim.uid].alive is False, 5)   # الضحية تموت بعد أن تستيقظ دالة المجنون
        assert g.players[joker.uid].alive is False                 # المجنون طُرد بالتصويت
    run(go())
