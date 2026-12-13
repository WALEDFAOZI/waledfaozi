"""برا السالفة على المجموعات: الانضمام، الجولات، التصويت الخاص، والتخمين."""
import asyncio
import datetime as dt

import pytest
from aiogram.types import CallbackQuery, Chat, Message, MessageEntity, Update

from harness import Harness, run
from otaku_bot import spy_game as S

GROUP = Chat(id=-3001, type="supergroup", title="برا السالفة")


@pytest.fixture(autouse=True)
def fast():
    names = ("NEXT_SECS", "ASK_SECS", "ANSWER_SECS", "VOTE_SECS", "CHOOSE_SECS", "ROUNDS", "REVOTE_SECS", "GUESS_SECS", "LOBBY_SECS", "EDIT_GAP", "COOLDOWN_SECS")
    old = {n: getattr(S, n) for n in names}
    S.NEXT_SECS = S.ASK_SECS = S.ANSWER_SECS = S.VOTE_SECS = S.CHOOSE_SECS = S.REVOTE_SECS = S.GUESS_SECS = 6
    S.LOBBY_SECS, S.EDIT_GAP, S.COOLDOWN_SECS = 4, 0.2, 0
    S.games.clear()
    yield
    for n, v in old.items():
        setattr(S, n, v)
    S.games.clear()


async def gcmd(h, user, text, mid):
    h.uid += 1
    ents = [MessageEntity(type="bot_command", offset=0, length=len(text.split()[0]))] if text.startswith("/") else None
    m = Message(message_id=mid, date=dt.datetime.now(), chat=GROUP, from_user=user, text=text, entities=ents)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))


async def gsay(h, user, text, mid=700):
    h.uid += 1
    m = Message(message_id=mid, date=dt.datetime.now(), chat=GROUP, from_user=user, text=text)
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


def group_texts(h):
    return [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls
            if type(c).__name__ in ("SendMessage", "SendPhoto", "EditMessageText", "EditMessageCaption", "EditMessageMedia")
            and c.chat_id == GROUP.id]


def test_full_game_rounds_vote_and_guess():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 5)]
        by_id = {u.id: u for u in users}
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/spy", 11)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        await gtap(h, host, f"sp:s:{g.gid}")
        assert await wait_until(lambda: g.state == "play")
        out = next(p.uid for p in g.players.values() if p.outsider)
        ins = [u for u in g.players if u != out]
        char_en = g.char["en"]
        # الداخل يعرف الشخصية، والبرا لا يعرفها
        txt = lambda c: (getattr(c, "text", None) or getattr(c, "caption", None) or "")      # noqa: E731  (نص أو تعليق الصورة)
        kinds = ("SendMessage", "SendPhoto")
        assert any(char_en in txt(c) for u in ins for c in h.session.calls
                   if getattr(c, "chat_id", None) == u and type(c).__name__ in kinds)
        assert not any(char_en in txt(c) for c in h.session.calls
                       if getattr(c, "chat_id", None) == out and type(c).__name__ in kinds)
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id in ins for c in h.session.calls)   # الداخل يستلم صورة السالفة
        assert any("تم توزيع الأدوار" in x for x in group_texts(h))
        # 10 جولات: المضيف يضغط التالي، والبوت يختار السائل والمجيب
        for r in range(1, S.ROUNDS + 1):
            assert await wait_until(lambda: g.round == r)
            await asyncio.sleep(0.3)
            await gtap(h, host, f"sp:n:{g.gid}")
            assert await wait_until(lambda: g.cur is not None and g.question is None and g.round == r)
            asker, target = g.cur
            await gsay(h, by_id[asker], "سؤال عن الشخصية؟")
            assert await wait_until(lambda: g.question is not None)
            await gsay(h, by_id[target], "جواب عام")
            assert await wait_until(lambda: g.answer is not None)
        # بعد 10 جولات: الكل يختار التصويت
        assert await wait_until(lambda: g.state == "choose")
        for u in users:
            await gtap(h, u, f"sp:c:{g.gid}:vote")
        assert await wait_until(lambda: g.state == "vote")
        for u in users:
            target = out if u.id != out else ins[0]
            pm = next(x for x in users if x.id == u.id)
            await h.tap(pm, f"sp:v:{g.gid}:{target}")
        assert await wait_until(lambda: g.caught is not None or g.state == "done")
        assert g.caught == out
        idx = next(i for i, o in enumerate(g.guess_opts) if o["en"] == char_en)
        await gtap(h, by_id[out], f"sp:g:{g.gid}:{idx}")
        assert await wait_until(lambda: g.state == "done")
        assert await wait_until(lambda: any(type(c).__name__ == "SendMessage" and c.chat_id == GROUP.id
                                            and "انتهت برا السالفة" in (c.text or "") for c in h.session.calls), 10)   # النتيجة نصًا (بلا بطاقة مرسومة)
        assert await wait_until(lambda: any(type(c).__name__ == "SendMessage" and c.chat_id == host.id
                                            and "انتهت برا السالفة" in (c.text or "") for c in h.session.calls), 5)
        host_card = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == host.id
                     and "انتهت برا السالفة" in (c.text or "")]
        assert host_card and any(b.callback_data == f"sp:re:{g.gid}" for row in host_card[-1].reply_markup.inline_keyboard for b in row)   # زر «جولة أخرى» للمضيف في الخاص
        res = [x for x in group_texts(h) if "انتهت برا السالفة" in x][-1]
        assert "خمّن السالفة صح" in res and "المواطنون" not in res          # لا فريق: كل لاعب لنفسه
        assert res.count("+100") == len(ins) + 1                             # كل من صوّت صح + برا السالفة (خمّن صح)
        assert any(type(c).__name__ == "DeleteMessage" and c.chat_id == GROUP.id for c in h.session.calls)   # الحالات المؤقتة (التصويت/التخمين) تُحذف
        assert len(h.db.conn.execute("SELECT 1 FROM group_results WHERE chat_id=? AND kind='spy'", (GROUP.id,)).fetchall()) == 4
        assert GROUP.id not in S.games
        # «لعب جولة أخرى»: نفس اللاعبين فورًا، والنقاط تتراكم
        final = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == GROUP.id
                 and "انتهت برا السالفة" in (c.text or "")][-1]
        assert f"sp:re:{g.gid}" in [b.callback_data for row in final.reply_markup.inline_keyboard for b in row]
        await gtap(h, by_id[out], f"sp:re:{g.gid}")
        assert await wait_until(lambda: GROUP.id in S.games and S.games[GROUP.id].state == "play")
        g2 = S.games[GROUP.id]
        assert g2.gid != g.gid and set(g2.players) == set(g.players) and g2.session_round == 2
        assert g2.scores == g.scores and sum(g2.scores.values()) == 100 * (len(ins) + 1)
        g2.task.cancel()
    run(go())


def test_names_are_removed_from_group_and_outsider_only_guesses_when_caught():
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 5)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/spy", 12)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        await gtap(h, users[0], f"sp:s:{g.gid}")
        assert await wait_until(lambda: g.state == "play")
        await gtap(h, users[0], f"sp:n:{g.gid}")
        assert await wait_until(lambda: g.cur is not None and g.question is None)
        asker = next(x for x in users if x.id == g.cur[0])
        await gsay(h, asker, f"هل هي {g.char['en']}؟")                  # اسم الشخصية في المجموعة
        assert any(type(c).__name__ == "DeleteMessage" for c in h.session.calls) or any("حذفت رسالتك" in x or "ما أقدر أحذفها" in x for x in group_texts(h))
        assert g.question is None                                          # الرسالة لم تُحسب سؤالًا
        out = next(p for p in g.players.values() if p.outsider)
        await gtap(h, next(x for x in users if x.id == out.uid), f"sp:g:{g.gid}:0")
        assert not S.games or g.guessed is None                            # لا تخمين قبل الكشف
        g.task.cancel()
    run(go())


def test_vote_prompt_after_each_round_and_forced_vote_at_the_cap():
    """القاعدة: بعد الجولة الأخيرة سؤال «تصويت أم جولة إضافية»، والاستمرار يضيف جولة واحدة فقط، وعند الحد الأقصى تصويت إجباري."""
    async def go():
        old = (S.ROUNDS, S.EXTRA_MAX)
        S.ROUNDS, S.EXTRA_MAX = 2, 2
        try:
            h = Harness()
            h.db.fast_answer_ratio = lambda sid: 0.0
            users = [h.user(i, f"P{i}") for i in range(1, 5)]
            by_id = {u.id: u for u in users}
            for u in users:
                h.db.upsert_user(u.id, u.first_name)
            host = users[0]
            await gcmd(h, host, "/spy", 11)
            g = S.games[GROUP.id]
            for u in users[1:]:
                await gtap(h, u, f"sp:j:{g.gid}")
            await gtap(h, host, f"sp:s:{g.gid}")
            assert await wait_until(lambda: g.state == "play")

            async def play_round(r):
                assert await wait_until(lambda: g.round == r)
                await asyncio.sleep(0.3)
                await gtap(h, host, f"sp:n:{g.gid}")
                assert await wait_until(lambda: g.cur is not None and g.question is None and g.round == r)
                asker, target = g.cur
                await gsay(h, by_id[asker], "سؤال؟")
                assert await wait_until(lambda: g.question is not None)
                await gsay(h, by_id[target], "جواب")
                assert await wait_until(lambda: g.answer is not None)

            await play_round(1)
            await play_round(2)
            assert await wait_until(lambda: g.state == "choose")         # بعد الجولة 2: السؤال
            for u in users:
                await gtap(h, u, f"sp:c:{g.gid}:more")                   # الأغلبية: استمرار
            assert await wait_until(lambda: g.extra == 1 and g.state == "play")
            await play_round(3)                                          # جولة واحدة فقط
            assert await wait_until(lambda: g.state == "choose")         # ثم السؤال من جديد
            for u in users:
                await gtap(h, u, f"sp:c:{g.gid}:more")
            assert await wait_until(lambda: g.extra == 2)
            await play_round(4)                                          # الحد الأقصى: بعدها تصويت إجباري
            assert await wait_until(lambda: g.state == "vote")
            assert g.round == 4
        finally:
            S.ROUNDS, S.EXTRA_MAX = old
    run(go())


def test_each_round_is_a_new_message_and_old_buttons_are_removed():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 5)]
        by_id = {u.id: u for u in users}
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/spy", 11)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        await gtap(h, host, f"sp:s:{g.gid}")
        assert await wait_until(lambda: g.state == "play")
        ask_ids = []
        for r in (1, 2):
            await gtap(h, host, f"sp:n:{g.gid}")
            assert await wait_until(lambda: g.cur is not None and g.question is None and g.round == r)
            ask_ids.append(g.live)
            if r == 1:
                first = g.live
            await gsay(h, by_id[g.cur[0]], "سؤال؟")
            assert await wait_until(lambda: g.question is not None)
            await gsay(h, by_id[g.cur[1]], "جواب")
            assert await wait_until(lambda: g.answer is not None)
        assert len(set(ask_ids)) == 2 and all(ask_ids)                     # كل جولة رسالة جديدة، لا تعديل للأولى
        stripped = [c for c in h.session.calls if type(c).__name__ == "EditMessageReplyMarkup"
                    and c.chat_id == GROUP.id and c.message_id == first and c.reply_markup is None]
        assert stripped                                                    # أزرار الجولة الأولى أُزيلت
    run(go())


def test_answerers_rotate_instead_of_repeating_the_same_person():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 5)]
        by_id = {u.id: u for u in users}
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/spy", 11)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        await gtap(h, host, f"sp:s:{g.gid}")
        assert await wait_until(lambda: g.state == "play")
        targets = []
        for r in (1, 2, 3):
            await gtap(h, host, f"sp:n:{g.gid}")
            assert await wait_until(lambda: g.cur is not None and g.question is None and g.round == r)
            targets.append(g.cur[1])
            await gsay(h, by_id[g.cur[0]], "سؤال؟")
            assert await wait_until(lambda: g.question is not None)
            await gsay(h, by_id[g.cur[1]], "جواب")
            assert await wait_until(lambda: g.answer is not None)
        assert len(set(targets)) == 3                       # ثلاث جولات، ثلاثة مجيبين مختلفين
    run(go())


def test_vote_request_button_depends_on_player_count_and_majority_starts_vote():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 5)]
        by_id = {u.id: u for u in users}
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/spy", 11)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        await gtap(h, host, f"sp:s:{g.gid}")
        assert await wait_until(lambda: g.state == "play")
        # 4 لاعبين: الزر يبدأ من الجولة 8 (جولة لكل لاعب زيادة بعد الثلاثة)
        assert S.vote_req_from(g) == 8
        for r in range(1, 9):
            await gtap(h, host, f"sp:n:{g.gid}")
            assert await wait_until(lambda: g.cur is not None and g.question is None and g.round == r)
            await gsay(h, by_id[g.cur[0]], "سؤال؟")
            assert await wait_until(lambda: g.question is not None)
            await gsay(h, by_id[g.cur[1]], "جواب")
            assert await wait_until(lambda: g.answer is not None)
        # في الجولة 8: الزر ظاهر في رسالة الجولة
        markups = [c.reply_markup for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == GROUP.id]
        assert any("sp:wv:" in str(b.callback_data) for mk in markups[-3:] for row in mk.inline_keyboard for b in row)
        await gtap(h, users[1], f"sp:wv:{g.gid}")            # صوت واحد: لا يكفي من أربعة
        assert not g.vote_now
        await gtap(h, users[2], f"sp:wv:{g.gid}")
        await gtap(h, users[2], f"sp:wv:{g.gid}")            # التكرار من نفس اللاعب لا يُحسب
        assert not g.vote_now
        await gtap(h, users[3], f"sp:wv:{g.gid}")            # ثلاثة من أربعة: الأغلبية
        assert await wait_until(lambda: g.state in ("choose", "vote", "done", "guess") or g.vote_now)
        assert await wait_until(lambda: g.state != "play", timeout=10)
    run(go())


def test_stop_command_ends_a_running_spy_game_for_its_host():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 4)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/spy", 11)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        await gtap(h, host, f"sp:s:{g.gid}")
        assert await wait_until(lambda: g.state == "play")
        await gcmd(h, users[1], "/stop", 801)                  # ليس المضيف: مرفوض
        await asyncio.sleep(0.2)
        assert GROUP.id in S.games and g.state == "play"
        await gcmd(h, host, "/stop", 802)                      # المضيف: يوقف اللعبة
        assert await wait_until(lambda: GROUP.id not in S.games, 5)
    run(go())


def test_players_who_do_not_choose_count_as_voting():
    async def go():
        S.ROUNDS, S.CHOOSE_SECS = 1, 2
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 5)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/spy", 12)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        await gtap(h, users[0], f"sp:s:{g.gid}")
        assert await wait_until(lambda: g.round == 1)
        await asyncio.sleep(0.3)
        by_id = {u.id: u for u in users}
        assert await wait_until(lambda: g.cur is not None and g.question is None)
        asker, target = g.cur
        await gsay(h, by_id[asker], "سؤال؟")
        assert await wait_until(lambda: g.question is not None)
        await gsay(h, by_id[target], "جواب")
        assert await wait_until(lambda: g.state == "choose", 10)
        await gtap(h, users[0], f"sp:c:{g.gid}:vote")
        await gtap(h, users[1], f"sp:c:{g.gid}:more")           # الاثنان الآخران لا يختاران
        assert await wait_until(lambda: g.state == "vote", 10)   # بعد المهلة: الصامتون = تصويت (3 من 4)
        assert g.extra == 0
    run(go())


def test_categories_vote_pick_famous_topics_and_whole_word_name_filter():
    from otaku_bot.spy_game import load_topics, mentions, cname, winning_cat
    import random
    topics = load_topics()
    assert set(topics) == {"animals", "countries", "players"} and all(len(v) >= 25 for v in topics.values())
    lion = next(c for c in topics["animals"] if c["en"] == "Lion")
    assert mentions("هذا الأسد قوي", lion) and mentions("اسد", lion) and mentions("I think lion", lion)
    assert not mentions("اسدل الستار", lion)                    # كلمة كاملة فقط
    assert cname(lion, "ar") == "أسد" and cname(lion, "en") == "Lion"
    assert winning_cat({}, random.Random(1)) == "anime"
    assert winning_cat({1: "players", 2: "players", 3: "animals"}, random.Random(1)) == "players"

    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 5)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/spy", 13)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        for u in users[:3]:
            await gtap(h, u, f"sp:k:{g.gid}:countries")
        await gtap(h, users[3], f"sp:k:{g.gid}:animals")
        await gtap(h, users[0], f"sp:s:{g.gid}")
        assert await wait_until(lambda: g.state == "play")
        assert g.cat == "countries" and g.char["cat"] == "countries" and all(o["cat"] == "countries" for o in g.decoys)
        ins = next(p.uid for p in g.players.values() if not p.outsider)
        photos = [c for c in h.session.calls if getattr(c, "chat_id", None) == ins and type(c).__name__ == "SendPhoto"]
        assert photos and g.char["ar"] in photos[0].caption and "🌍" in photos[0].caption     # صورة (العلم) مع اسم السالفة
        assert photos[0].photo == f"https://flagcdn.com/w640/{g.char['code']}.png"
        out = next(p.uid for p in g.players.values() if p.outsider)
        assert not [c for c in h.session.calls if getattr(c, "chat_id", None) == out and type(c).__name__ == "SendPhoto"]   # برا السالفة بلا صورة
        g.task.cancel()
    run(go())


def test_spy_game_resumes_after_a_bot_restart():
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 5)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/spy", 11)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        await gtap(h, users[0], f"sp:s:{g.gid}")
        assert await wait_until(lambda: g.state == "play" and g.round >= 1)
        out = next(p.uid for p in g.players.values() if p.outsider)
        char = g.char["en"]
        g.task.cancel()                                               # إعادة تشغيل وليست إيقافًا من المضيف
        assert await wait_until(lambda: GROUP.id not in S.games, 5)
        S.games.clear()
        kept = await h.ctx.spy_resume(h.bot)
        assert kept == {f"spy:{GROUP.id}"}
        g2 = S.games[GROUP.id]
        assert g2 is not g and g2.char["en"] == char
        assert next(p.uid for p in g2.players.values() if p.outsider) == out
        assert await wait_until(lambda: g2.state == "play" and g2.round >= 1, 5)
        assert any("وتُكمل اللعبة" in x for x in group_texts(h))
        g2.user_stop = True
        g2.task.cancel()
        await wait_until(lambda: GROUP.id not in S.games, 5)
        assert h.db.get_setting("spy_state") == "{}"
    run(go())


def test_game_ends_when_host_does_not_press_next_in_time(monkeypatch):
    """جولة عالقة بلا سؤال ولم يضغط المضيف «التالي»: تنتهي اللعبة لعدم تواجد المضيف."""
    monkeypatch.setattr(S, "HOST_WAIT_SECS", 1)
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 4)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/spy", 11)
        g = S.games[GROUP.id]
        for u in users[1:]:
            await gtap(h, u, f"sp:j:{g.gid}")
        await gtap(h, users[0], f"sp:s:{g.gid}")
        assert await wait_until(lambda: GROUP.id not in S.games, 15)
        assert any("عدم تواجد المضيف" in x for x in group_texts(h))
    run(go())
