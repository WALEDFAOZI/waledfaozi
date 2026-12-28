"""ألعاب ثنائية: المنطق (إكس أو، أربعة في صف، حجرة ورقة مقص) والطابور وتحدّي الصديق بالرابط."""
import asyncio

from harness import Harness, run
from otaku_bot import arcade as A


def test_xo_rules():
    assert A.xo_state([ "X", "X", "X", None, "O", "O", None, None, None]) == "X"      # صف
    assert A.xo_state(["O", None, None, None, "O", None, None, None, "O"]) == "O"     # قطر
    assert A.xo_state(["X", "O", "X", "X", "O", "O", "O", "X", "X"]) == "draw"        # امتلاء بلا فائز
    assert A.xo_state([None] * 9) is None


def test_c4_rules_vertical_and_diagonal_and_full_column():
    g = [[None] * 7 for _ in range(6)]
    for r in range(4):
        g[r][2] = "R"                                  # عمود من 4
    assert A.c4_state(g) == "R"
    g = [[None] * 7 for _ in range(6)]
    for i in range(4):
        g[i][i] = "Y"                                  # قطر
    assert A.c4_state(g) == "Y"
    g = [[None] * 7 for _ in range(6)]
    assert A.c4_drop(g, 3, "R") == 0 and A.c4_drop(g, 3, "Y") == 1
    for _ in range(4):                                  # العمود 5 فيه قرصان، نكمله حتى يمتلئ
        A.c4_drop(g, 5, "R")
    for _ in range(6):
        A.c4_drop(g, 5, "Y")
    assert A.c4_drop(g, 5, "Y") is None                # العمود ممتلئ


def test_rps_results():
    assert A.rps_result("r", "s") == 1 and A.rps_result("s", "r") == 2
    assert A.rps_result("p", "r") == 1 and A.rps_result("r", "r") == 0


def test_online_queue_pairs_two_players_and_both_get_a_board():
    async def go():
        A.queue["xo"].clear(); A.matches.clear(); A.user_match.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        a, b = h.user(11, "Ali"), h.user(12, "Bob")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)
        await h.tap(a, "ar:q:xo")
        await h.tap(b, "ar:q:xo")
        assert len(A.matches) == 1
        m = next(iter(A.matches.values()))
        assert set(m.players) == {11, 12}
        sent = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id in (11, 12)]
        assert {c.chat_id for c in sent} == {11, 12}
        first = m.players[0]
        await h.tap(h.user(first, "x"), "ar:x:%d:4" % m.gid)     # الأول يلعب الوسط
        assert m.board[4] == "X" and m.turn == 1
    run(go())


def test_friend_invite_link_starts_a_match_with_the_friend():
    async def go():
        A.matches.clear(); A.user_match.clear(); A.invites.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        host, friend = h.user(21, "Host"), h.user(22, "Friend")
        for u in (host, friend):
            h.db.upsert_user(u.id, u.first_name)
        await h.tap(host, "ar:f:rps")
        code = max(A.invites)
        await h.say(friend, f"/start ar_{code}")
        assert len(A.matches) == 1
        m = next(iter(A.matches.values()))
        assert set(m.players) == {21, 22} and m.kind == "rps"
        assert code not in A.invites                             # الرابط يُستهلك
    run(go())


def test_group_xo_two_players_join_and_play_on_one_message():
    from test_mafia_game import GROUP, gcmd

    async def go():
        A.matches.clear(); A.user_match.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        a, b = h.user(31, "Ali"), h.user(32, "Bob")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, a, "/xo", 500)
        assert len(A.matches) == 1
        m = next(iter(A.matches.values()))
        assert m.scope == "c" and m.state == "join" and m.players == [31]
        await h.tap(b, f"ar:j:{m.gid}")
        assert m.state == "play" and m.players == [31, 32]
        await h.tap(b, f"ar:x:{m.gid}:0")                        # ليس دور بوب
        assert m.board[0] is None
        await h.tap(a, f"ar:x:{m.gid}:0")                        # دور علي
        assert m.board[0] == "X" and m.turn == 1
        await h.tap(b, f"ar:x:{m.gid}:3")
        await h.tap(a, f"ar:x:{m.gid}:1")
        await h.tap(b, f"ar:x:{m.gid}:4")
        await h.tap(a, f"ar:x:{m.gid}:2")                        # علي يكمل الصف الأول
        assert m.state == "done" or not A.matches
        assert not A.user_match
        edits = [c for c in h.session.calls if type(c).__name__ in ("EditMessageText", "EditMessageCaption", "EditMessageMedia") and c.chat_id == GROUP.id]

        def shown(c):
            return getattr(c, "text", None) or getattr(c, "caption", None) or getattr(getattr(c, "media", None), "caption", None) or ""
        assert any("فاز" in shown(c) for c in edits)                 # النتيجة في الرسالة الحيّة نفسها
        assert len([c for c in h.session.calls if type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id]) == 1   # اللافتة فقط، بلا بطاقة نتيجة منفصلة
        done = [c for c in edits if "فاز" in shown(c)]
        urls = [b.url for c in done for row in (c.reply_markup.inline_keyboard if c.reply_markup else []) for b in row if b.url]
        assert any("start=ar_" in u for u in urls)               # زر «تحدّاني» على رسالة النتيجة نفسها
    run(go())


def test_inline_invite_ids_are_created_and_capped():
    A.invites.clear()
    ids = [A.make_invite(7, "xo") for _ in range(3)]
    assert all(i in A.invites and A.invites[i] == (7, "xo") for i in ids)
    for _ in range(600):
        A.make_invite(8, "rps")
    assert len(A.invites) <= 500


def test_personal_game_stats_are_recorded_and_shown_in_profile():
    async def go():
        A.matches.clear(); A.user_match.clear(); A.queue["rps"].clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        a, b = h.user(61, "Ali"), h.user(62, "Bob")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)
        await h.tap(a, "ar:q:rps")
        await h.tap(b, "ar:q:rps")
        m = next(iter(A.matches.values()))
        for _ in range(2):                                        # الأول يفوز الجولتين
            first = m.players[0]
            second = m.players[1]
            await h.tap(h.user(first, "x"), f"ar:r:{m.gid}:s")
            await h.tap(h.user(second, "y"), f"ar:r:{m.gid}:p")
            if A.matches.get(m.gid) is None:
                break
        st_a = h.db.personal_game_stats(first)
        st_b = h.db.personal_game_stats(second)
        assert st_a["rps"]["win"] == 1 and st_b["rps"]["lose"] == 1
        assert h.db.personal_game_stats(first)["rps"]["win"] == 1
    run(go())


def test_group_menu_starts_two_player_game_in_the_group_and_private_menu_lists_it():
    from test_mafia_game import GROUP, gtap

    async def go():
        A.matches.clear(); A.user_match.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        a = h.user(81, "Ali")
        h.db.upsert_user(a.id, a.first_name)
        await gtap(h, a, "ar:g:c4")
        ms = list(A.matches.values())
        assert len(ms) == 1 and ms[0].kind == "c4" and ms[0].scope == "c" and ms[0].players == [81]
        assert ms[0].chat_id == GROUP.id
    run(go())



def test_turn_reminder_goes_to_the_player_whose_turn_it_is_and_resets_on_move():
    async def go():
        A.queue["xo"].clear(); A.matches.clear(); A.user_match.clear()
        old = A.REMIND_SECS
        A.REMIND_SECS = 0.2
        try:
            h = Harness()
            h.db.fast_answer_ratio = lambda sid: 0.0
            a, b = h.user(31, "Ali"), h.user(32, "Bob")
            for u in (a, b):
                h.db.upsert_user(u.id, u.first_name)
            await h.tap(a, "ar:q:xo")
            await h.tap(b, "ar:q:xo")
            m = next(iter(A.matches.values()))
            waiting = m.players[m.turn]
            await asyncio.sleep(0.05)
            await h.tap(h.user(waiting, "w"), "ar:x:%d:0" % m.gid)  # يلعب قبل التذكير: تُلغى تذكيرات النوبة السابقة
            other = m.players[m.turn]
            await asyncio.sleep(0.3)                                 # انتهت مهلة النوبة الجديدة
            reminders = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and "دورك في اللعبة" in c.text]
            assert [c.chat_id for c in reminders] == [other]
            assert all(c.chat_id != waiting for c in reminders)
        finally:
            A.REMIND_SECS = old
    asyncio.run(go())


def test_reminder_can_be_turned_off_from_settings():
    async def go():
        A.queue["xo"].clear(); A.matches.clear(); A.user_match.clear()
        old = A.REMIND_SECS
        A.REMIND_SECS = 0.05
        try:
            h = Harness()
            h.db.fast_answer_ratio = lambda sid: 0.0
            h.db.set_setting("arcade_remind_secs", "0")           # الأدمن: بدون تذكير
            a, b = h.user(41, "Ali"), h.user(42, "Bob")
            for u in (a, b):
                h.db.upsert_user(u.id, u.first_name)
            await h.tap(a, "ar:q:xo")
            await h.tap(b, "ar:q:xo")
            await asyncio.sleep(0.2)
            assert not [c for c in h.session.calls if type(c).__name__ == "SendMessage" and "دورك في اللعبة" in c.text]
        finally:
            A.REMIND_SECS = old
    asyncio.run(go())


def test_host_can_cancel_a_group_match_from_its_message():
    from test_mafia_game import GROUP, gcmd

    async def go():
        A.matches.clear(); A.user_match.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        a, b = h.user(51, "Ali"), h.user(52, "Bob")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, a, "/xo", 500)
        m = next(iter(A.matches.values()))
        await h.tap(b, f"ar:j:{m.gid}")                          # بدأت المباراة (لاعبان)
        assert m.state == "play"
        h.uid += 1
        from aiogram.types import CallbackQuery, Message, Update
        import datetime as dt
        msg = Message(message_id=900, date=dt.datetime.now(), chat=GROUP, text=".")
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=CallbackQuery(
            id=str(h.uid), from_user=a, chat_instance="c", data=f"ar:stop:{m.gid}", message=msg)))
        assert m.gid not in A.matches and not A.user_match
        edits = [c for c in h.session.calls if type(c).__name__ in ("EditMessageCaption", "EditMessageText") and c.chat_id == GROUP.id]
        assert any("أُلغي" in (getattr(c, "text", None) or getattr(c, "caption", None) or "") or "تم إلغاء" in (getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in edits)
    run(go())


def test_inline_photo_match_joins_and_edits_its_caption():
    import datetime as dt
    from aiogram.types import CallbackQuery, Update

    async def go():
        A.matches.clear(); A.user_match.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        a, b = h.user(61, "Ali"), h.user(62, "Bob")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)

        async def tap_inline(u, data):
            h.uid += 1
            cb = CallbackQuery(id=str(h.uid), from_user=u, chat_instance="i", data=data, inline_message_id="IID-1")
            await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))
        await tap_inline(a, "ar:ijp:xo")                     # أول ضغطة من نتيجة الصورة
        m = next(iter(A.matches.values()))
        assert m.photo and m.inline_id == "IID-1" and m.state == "join"
        await tap_inline(b, "ar:ijp:xo")                     # الثاني يبدأ المباراة
        assert m.state == "play" and m.players == [61, 62]
        edits = [c for c in h.session.calls if type(c).__name__ == "EditMessageCaption" and getattr(c, "inline_message_id", None) == "IID-1"]
        assert edits                                         # تُعدَّل التعليق لا النص
    run(go())


def test_myid_card_shows_game_record_and_best_game():
    from harness import Harness, run

    async def go():
        h = Harness()
        u = h.user(5, "Z")
        h.db.upsert_user(5, "Z")
        for _ in range(3):
            h.db.record_outcome(5, "xo", "win")
        h.db.record_outcome(5, "xo", "lose")
        h.db.record_outcome(5, "c4", "draw")
        await h.say(u, "ايديي")
        texts = [getattr(c, "caption", None) or getattr(c, "text", None) or "" for c in h.session.calls]
        card = next(x for x in texts if "سجل الألعاب" in x)
        assert "3 فوز · 1 خسارة · 1 تعادل" in card and "أفضل لعبة" in card and "75%" in card
    run(go())


def test_myid_card_shows_message_count():
    async def go():
        h = Harness()
        u = h.user(6, "Msg")
        h.db.upsert_user(6, "Msg")
        for _ in range(25):                                   # يتجاوز حد الكتابة التلقائية (20) ويبقى الباقي في الذاكرة
            h.db.count_msg(6, 6)
        h.db.count_msg(6, -100500)
        assert h.db.msg_counts(6, -100500) == (26, 1)
        await h.say(u, "ايديي")                               # في الخاص: عدد رسائل الخاص فقط (25 + هذه الرسالة)
        texts = [getattr(c, "caption", None) or getattr(c, "text", None) or "" for c in h.session.calls]
        assert any("💬 الرسائل: 26" in x for x in texts), texts
    run(go())


def test_my_messages_and_my_photo_words():
    async def go():
        h = Harness()
        u = h.user(7, "Cnt")
        h.db.upsert_user(7, "Cnt")
        for _ in range(4):
            await h.say(u, "hello")
        await h.say(u, "رسائلي")
        texts = [getattr(c, "text", None) or "" for c in h.session.calls]
        assert any("💬" in x and "Cnt" in x and "5" in x and "هنا" not in x for x in texts), texts
        await h.say(u, "صورتي")
        texts = [getattr(c, "text", None) or "" for c in h.session.calls]
        assert any("ما لقيت صورة" in x for x in texts)
    run(go())
