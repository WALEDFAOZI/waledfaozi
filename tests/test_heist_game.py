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
    names = ("LOBBY_SECS", "CHOOSE_SECS", "INVESTIGATE_SECS", "VOTE_SECS", "EDIT_GAP", "COOLDOWN_SECS", "REPEAT_GAP")
    old = {n: getattr(H, n) for n in names}
    H.LOBBY_SECS, H.CHOOSE_SECS, H.INVESTIGATE_SECS, H.VOTE_SECS = 3, 5, 0.5, 5
    H.EDIT_GAP, H.COOLDOWN_SECS, H.REPEAT_GAP = 0.2, 0, 0.5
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
        await h.say(u, f"/start hs_{g.gid}")                  # الانضمام برابط يفتح الخاص
    await h.tap(users[0], f"hs:s:{g.gid}")                    # البدء من إعدادات المضيف في الخاص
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
        assert any("السارق رقمه" in x and str(g.thief_num) in x for x in dm_texts(h, third.id))    # من اختار «لا» يصله رقم السارق أيضًا
        assert any("تمت السرقة" in x for x in gtexts(h))
        assert await wait_until(lambda: g.state == "vote")
        vote_dm = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == third.id and "بدأ التصويت" in (c.text or "")]
        assert vote_dm and vote_dm[0].reply_markup.inline_keyboard[0][0].url          # رسالة خاصة بزر يودي للتصويت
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
        assert g.thief == H.BOT_ID and g.thief_num == g.bot_num and 1 <= g.bot_num <= 6   # للبوت رقمه بين 1..n+1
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
        await h.say(b, f"/start hs_{g.gid}")
        assert b.id not in g.players                         # اسم مكرر
        assert any("hs_" not in x and "غير اسمك" in x or "اسم" in x for x in [m for m in h.session.texts()][-1:])
        await h.say(c, f"/start hs_{g.gid}")
        await h.tap(a, f"hs:s:{g.gid}")                      # أقل من 5: لا يبدأ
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
        H.POST_ROOT[(chan.id, 50)] = (-5000, 77)                  # نسخة المنشور في مجموعة التعليقات
        await h.tap(owner, f"hs:cs:{chan.id}")
        await h.say(owner, "https://t.me/c/3199/50?comment=7")
        g = H.games[chan.id]
        assert g.scope == "channel" and g.discuss_post == 50 and "3199/50" in g.discuss_url
        users = [h.user(i, f"P{i}") for i in range(11, 17)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
            await h.say(u, f"/start hs_{g.gid}")
        assert len(g.players) == 6
        await h.tap(owner, f"hs:s:{g.gid}")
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
        starts = [c for c in h.session.calls if type(c).__name__ == "SendPhoto" and c.chat_id == -5000]
        edits = [c for c in h.session.calls if type(c).__name__ in ("EditMessageCaption", "EditMessageText") and c.chat_id == chan.id
                 and "تمت السرقة" in (getattr(c, "caption", None) or getattr(c, "text", None) or "")]
        assert edits and any(b.url == g.discuss_url for row in edits[-1].reply_markup.inline_keyboard for b in row)   # زر يودي لتعليقات النقاش
        assert not any("ما وصل الخاص" in (getattr(c, "caption", None) or getattr(c, "text", None) or "") for c in h.session.calls)
        votes = [c for c in h.session.calls if type(c).__name__ == "SendPhoto" and c.chat_id == -5000 and "التصويت" in (c.caption or "")]
        assert votes and "http" not in votes[0].caption and votes[0].reply_markup.inline_keyboard[0][0].url   # إشعار التصويت: صورة + زر
        lobby = [c for c in h.session.calls if type(c).__name__ == "SendPhoto" and c.chat_id == chan.id][0]
        last_row = lobby.reply_markup.inline_keyboard[-1]
        assert len(last_row) == 2 and last_row[1].url == g.discuss_url and "share/url" in last_row[0].url   # ادعُ صديقًا جنب زر النقاش
        assert starts and "http" not in (starts[0].caption or "")                 # إشعار البدء في التعليقات: صورة بلا روابط في النص
        assert any(b.url and f"start=hs_{g.gid}" in b.url for row in starts[0].reply_markup.inline_keyboard for b in row)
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


def test_help_link_config_buttons_and_auto_repeat():
    async def go():
        h = Harness()
        host = h.user(1, "Host")
        h.db.upsert_user(1, "Host")
        await h.say(host, "/start hsh")
        assert any("شرح لعبة سارق الجوهرة" in x for x in h.session.texts())      # شرح اللعبة في الخاص
        await gcmd(h, host, "/thief")
        g = H.games[GROUP.id]
        cfg = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == host.id and "إعدادات سارق" in (c.text or "")]
        assert cfg                                                                # المضيف تصله رسالة الإعدادات في الخاص
        await h.tap(host, f"hs:rp:{g.gid}:+")
        await h.tap(host, f"hs:rp:{g.gid}:+")
        assert g.repeat == 2
        await h.tap(host, f"hs:rp:{g.gid}:-")
        assert g.repeat == 1
        for _ in range(40):
            await h.tap(host, f"hs:rp:{g.gid}:+")
        assert g.repeat == H.MAX_REPEAT                                           # الحد 15
        await h.tap(host, f"hs:rp:{g.gid}:-")
        await h.tap(host, f"hs:tm:{g.gid}:vote:+")
        assert g.vote_secs == H.VOTE_SECS + 15
        await h.tap(host, f"hs:tm:{g.gid}:discuss:-")
        assert g.discuss_secs == 60                                               # أدنى حد دقيقة
        g.discuss_secs = H.INVESTIGATE_SECS                                       # نسرّع الاختبار
        stranger = h.user(9, "X")
        await h.tap(stranger, f"hs:rp:{g.gid}:+")
        assert g.repeat == H.MAX_REPEAT - 1                                       # غير المضيف لا يغيّر
        g.repeat = 1
        users = [host] + [h.user(i, f"P{i}") for i in range(2, 6)]
        for u in users[1:]:
            h.db.upsert_user(u.id, u.first_name)
            await h.say(u, f"/start hs_{g.gid}")
        await h.tap(host, f"hs:s:{g.gid}")
        assert await wait_until(lambda: g.state == "choose")
        for u in users:
            await h.tap(u, f"hs:c:{g.gid}:0")
        assert await wait_until(lambda: g.state == "vote", 12)
        for u in users:
            await gtap(h, u, f"hs:v:{g.gid}:{H.BOT_ID}")
        assert await wait_until(lambda: GROUP.id in H.games and H.games[GROUP.id] is not g and H.games[GROUP.id].state == "lobby", 12)
        g2 = H.games[GROUP.id]                                                    # لعبة جديدة تلقائيًا بنفس الإعدادات
        assert g2.repeat == 0 and g2.vote_secs == g.vote_secs and g2.discuss_secs == g.discuss_secs
        g2.task.cancel()
    run(go())


def test_full_lobby_starts_immediately_and_join_opens_private():
    async def go():
        h = Harness()
        host = h.user(1, "Host")
        h.db.upsert_user(1, "Host")
        await gcmd(h, host, "/thief")
        g = H.games[GROUP.id]
        lobby = [c for c in h.session.calls if type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id][-1]
        join = lobby.reply_markup.inline_keyboard[0][0]
        assert join.url and f"start=hs_{g.gid}" in join.url                      # زر الانضمام يفتح خاص البوت
        for i in range(2, H.MAX_PLAYERS + 1):
            u = h.user(i, f"P{i}")
            h.db.upsert_user(i, u.first_name)
            await h.say(u, f"/start hs_{g.gid}")
        assert len(g.players) == H.MAX_PLAYERS
        assert await wait_until(lambda: g.state == "choose", 5)                  # اكتمل العدد: تبدأ مباشرة بلا انتظار المضيف
        g.task.cancel()
    run(go())


def test_bot_has_its_own_number_among_n_plus_one():
    async def go():
        h = Harness()
        users, g = await start(h, 5)
        nums = [p.order for p in g.players.values()] + [g.bot_num]
        assert sorted(nums) == list(range(1, 7))                       # 5 لاعبين + البوت = 6 أرقام فريدة
        assert any("من 6" in x for x in dm_texts(h, users[1].id))
        g.task.cancel()
    run(go())
