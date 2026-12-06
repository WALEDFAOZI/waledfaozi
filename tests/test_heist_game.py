"""من سارق الجوهرة: اللوبي، الاختيار السري، السارق/البوت، التصويت، والنقاط."""
import asyncio
import datetime as dt

import pytest
from aiogram.types import CallbackQuery, Chat, Message, MessageEntity, Update

from harness import Harness, run
from otaku_bot import heist_game as H

GROUP = Chat(id=-3101, type="supergroup", title="سارق")


@pytest.fixture(autouse=True)
def fast():
    names = ("LOBBY_SECS", "CHOOSE_SECS", "INVESTIGATE_SECS", "VOTE_SECS", "EDIT_GAP", "COOLDOWN_SECS")
    old = {n: getattr(H, n) for n in names}
    H.LOBBY_SECS, H.CHOOSE_SECS, H.INVESTIGATE_SECS, H.VOTE_SECS = 3, 5, 0.5, 5
    H.EDIT_GAP, H.COOLDOWN_SECS = 0.2, 0
    H.games.clear()
    yield
    for n, v in old.items():
        setattr(H, n, v)
    H.games.clear()


async def gcmd(h, user, text, mid=11):
    h.uid += 1
    ents = [MessageEntity(type="bot_command", offset=0, length=len(text))]
    m = Message(message_id=mid, date=dt.datetime.now(), chat=GROUP, from_user=user, text=text, entities=ents)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))


async def gtap(h, user, data, mid=600):
    h.uid += 1
    m = Message(message_id=mid, date=dt.datetime.now(), chat=GROUP, text=".")
    cb = CallbackQuery(id=str(h.uid), from_user=user, chat_instance="g", data=data, message=m)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))


async def wait_until(cond, timeout=20.0):
    t0 = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - t0 < timeout:
        if cond():
            return True
        await asyncio.sleep(0.1)
    return False


def gtexts(h):
    return [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls
            if type(c).__name__ in ("SendMessage", "SendPhoto", "EditMessageText", "EditMessageCaption") and c.chat_id == GROUP.id]


def dm_texts(h, uid):
    return [(c.text or "") for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == uid]


def test_decide_thief_and_vote_logic():
    assert H.decide_thief({1: 3, 2: 1, 3: 2}, {1, 3}) == 3      # أصغر رقم بين من سرق
    assert H.decide_thief({1: 1}, set()) == H.BOT_ID
    assert H.winners_of_vote({1: 2, 2: 2, 3: 1}) == 2
    assert H.winners_of_vote({1: 2, 2: 3}) is None               # تعادل
    assert H.winners_of_vote({}) is None


async def start(h, n, cmd="/thief"):
    users = [h.user(i, f"P{i}") for i in range(1, n + 1)]
    for u in users:
        h.db.upsert_user(u.id, u.first_name)
    await gcmd(h, users[0], cmd)
    g = H.games[GROUP.id]
    for u in users[1:]:
        await gtap(h, u, f"hs:j:{g.gid}")
    await gtap(h, users[0], f"hs:s:{g.gid}")
    assert await wait_until(lambda: g.state == "choose")
    return users, g


def test_full_game_thief_caught():
    async def go():
        h = Harness()
        users, g = await start(h, 5)
        by = sorted(users, key=lambda u: g.players[u.id].order)
        first, second, third = by[0], by[1], by[2]
        await h.tap(first, f"hs:c:{g.gid}:1")
        await h.tap(second, f"hs:c:{g.gid}:1")
        await h.tap(third, f"hs:c:{g.gid}:0")
        for u in by[3:]:
            await h.tap(u, f"hs:c:{g.gid}:0")
        assert await wait_until(lambda: g.state == "investigate")
        assert g.thief == first.id
        assert any("نجحت سرقتك" in x for x in dm_texts(h, first.id))
        assert any("دخل الغرفة قبلك" in x for x in dm_texts(h, second.id))
        assert not any("سرقت" in x and "الجوهرة" in x for x in dm_texts(h, third.id) if "ترتيبك" not in x)
        assert any("تمت السرقة" in x for x in gtexts(h))
        assert await wait_until(lambda: g.state == "vote")
        for u in users:
            tgt = first.id if u.id != first.id else second.id
            await gtap(h, u, f"hs:v:{g.gid}:{tgt}")
        assert await wait_until(lambda: g.state == "done")
        assert await wait_until(lambda: any("انتهت اللعبة" in x for x in gtexts(h)), 5)
        res = [x for x in gtexts(h) if "انتهت اللعبة" in x][-1]
        assert "انكشف السارق" in res and res.count("+100") == 4
        assert len(h.db.conn.execute("SELECT 1 FROM group_results WHERE chat_id=? AND kind='heist'", (GROUP.id,)).fetchall()) == 5
        assert GROUP.id not in H.games
    run(go())


def test_bot_is_thief_when_nobody_steals_and_tie_frees_thief():
    async def go():
        h = Harness()
        users, g = await start(h, 5)
        for u in users:
            await h.tap(u, f"hs:c:{g.gid}:0")
        assert await wait_until(lambda: g.state == "investigate")
        assert g.thief == H.BOT_ID and 1 <= g.thief_num <= 5          # البوت يعلن رقمًا كأنه لاعب
        assert any(f"<b>{g.thief_num}</b>" in x for x in gtexts(h))
        assert await wait_until(lambda: g.state == "vote")
        ids = [u.id for u in users]
        for i, u in enumerate(users):                       # كل واحد على شخص مختلف: تعادل
            tgt = ids[(i + 1) % 5]
            await gtap(h, u, f"hs:v:{g.gid}:{tgt}")
        assert await wait_until(lambda: g.state == "done")
        assert await wait_until(lambda: any("انتهت اللعبة" in x for x in gtexts(h)), 5)
        res = [x for x in gtexts(h) if "انتهت اللعبة" in x][-1]
        assert "البوت" in res and "+200" not in res
    run(go())


def test_bot_thief_found_scores_200_and_timeout_means_pass():
    async def go():
        h = Harness()
        users, g = await start(h, 5)
        assert await wait_until(lambda: g.state == "investigate", 12)   # لا أحد ضغط: كلهم «لا»
        assert g.thief == H.BOT_ID
        assert await wait_until(lambda: g.state == "vote")
        for u in users:
            await gtap(h, u, f"hs:v:{g.gid}:{H.BOT_ID}")
        assert await wait_until(lambda: g.state == "done")
        assert await wait_until(lambda: any("انتهت اللعبة" in x for x in gtexts(h)), 5)
        assert [x for x in gtexts(h) if "انتهت اللعبة" in x][-1].count("+200") == 5
    run(go())


def test_too_few_duplicate_name_and_no_self_vote():
    async def go():
        h = Harness()
        a, b, c = h.user(1, "same"), h.user(2, "same"), h.user(3, "Z")
        await gcmd(h, a, "/thief")
        g = H.games[GROUP.id]
        await gtap(h, b, f"hs:j:{g.gid}")
        assert b.id not in g.players                         # اسم مكرر
        await gtap(h, c, f"hs:j:{g.gid}")
        await gtap(h, a, f"hs:s:{g.gid}")                    # أقل من 5: لا يبدأ
        assert g.state == "lobby"
        assert await wait_until(lambda: any("لازم 5" in x for x in gtexts(h)), 8)
        assert await wait_until(lambda: GROUP.id not in H.games, 5)
    run(go())


def test_self_vote_rejected():
    async def go():
        h = Harness()
        users, g = await start(h, 5)
        for u in users:
            await h.tap(u, f"hs:c:{g.gid}:0")
        assert await wait_until(lambda: g.state == "vote", 12)
        await gtap(h, users[0], f"hs:v:{g.gid}:{users[0].id}")
        assert users[0].id not in g.votes
        g.task.cancel()
    run(go())


def test_channel_game_from_private_edits_live_post_and_result_in_comments():
    async def go():
        h = Harness()
        chan = Chat(id=-1003199, type="channel", title="قناة")
        h.db.link_channel(chan.id, 5, chan.title)
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        await h.tap(owner, f"hs:cs:{chan.id}")
        await h.say(owner, "https://t.me/c/3199/50?comment=7")
        g = H.games[chan.id]
        assert g.scope == "channel" and g.discuss_post == 50 and "3199/50" in g.discuss_url
        H.POST_ROOT[(chan.id, 50)] = (-5000, 77)                  # نسخة المنشور في مجموعة التعليقات
        users = [h.user(i, f"P{i}") for i in range(11, 17)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
            h.uid += 1
            m = Message(message_id=g.live, date=dt.datetime.now(), chat=chan, text=".")
            cb = CallbackQuery(id=str(h.uid), from_user=u, chat_instance="c", data=f"hs:j:{g.gid}", message=m)
            await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))
        assert len(g.players) == 6
        h.uid += 1
        m = Message(message_id=g.live, date=dt.datetime.now(), chat=chan, text=".")
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=CallbackQuery(
            id=str(h.uid), from_user=owner, chat_instance="c", data=f"hs:s:{g.gid}", message=m)))
        assert await wait_until(lambda: g.state == "choose")
        for u in users:
            await h.tap(u, f"hs:c:{g.gid}:0")
        assert await wait_until(lambda: g.state == "vote", 12)
        for u in users:
            h.uid += 1
            m = Message(message_id=g.live, date=dt.datetime.now(), chat=chan, text=".")
            await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=CallbackQuery(
                id=str(h.uid), from_user=u, chat_instance="c", data=f"hs:v:{g.gid}:{H.BOT_ID}", message=m)))
        assert await wait_until(lambda: g.state == "done")
        assert await wait_until(lambda: any("انتهت اللعبة" in (getattr(c, "caption", None) or getattr(c, "text", None) or "")
                                            for c in h.session.calls if type(c).__name__ in ("EditMessageCaption", "EditMessageText")
                                            and c.chat_id == chan.id), 5)                 # المنشور الحي يتعدل ويعرض النتيجة
        assert await wait_until(lambda: any("انتهت اللعبة" in (c.text or "") for c in h.session.calls
                                            if type(c).__name__ == "SendMessage" and c.chat_id == -5000), 5)   # والنتيجة في التعليقات
        assert not any(type(c).__name__ in ("SendMessage", "SendPhoto") and c.chat_id == chan.id for c in h.session.calls[1:]
                       if "انتهت اللعبة" in (getattr(c, "text", None) or getattr(c, "caption", None) or ""))
    run(go())


def test_non_voter_counts_as_self_vote_and_game_continues_when_dm_fails():
    async def go():
        h = Harness()
        users, g = await start(h, 5)
        for u in users:
            await h.tap(u, f"hs:c:{g.gid}:0")
        assert await wait_until(lambda: g.state == "vote", 12)
        for u in users[1:]:
            await gtap(h, u, f"hs:v:{g.gid}:{users[1].id if u.id != users[1].id else users[2].id}")
        assert await wait_until(lambda: g.state == "done", 12)
        assert g.votes[users[0].id] == users[0].id            # لم يصوّت = صوّت على نفسه
    run(go())
