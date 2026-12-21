"""المافيا في تعليقات منشور القناة: اختيار المكان، رابط المنشور، ونسخة المنشور في مجموعة التعليقات."""
import asyncio
import datetime as dt

from aiogram.types import Chat, CallbackQuery, Message, MessageOriginChannel, Update

from harness import Harness, run
from test_mafia_game import fast  # noqa: F401  (fixture)
from otaku_bot import mafia_game as MG

CH = Chat(id=-1001001, type="channel", username=None, title="قناتي")
DISC = Chat(id=-2002, type="supergroup", title="تعليقات قناتي")


def test_parse_and_comment_links():
    assert MG.parse_post_link("https://t.me/Anime1Galaxy/123219?comment=15678255") == ("Anime1Galaxy", None, 123219, 15678255)
    assert MG.parse_post_link("t.me/c/1234567890/456?comment=9") == (None, "1234567890", 456, 9)
    assert MG.parse_post_link("https://t.me/Anime1Galaxy/123") is None          # رابط منشور بدون تعليق: مرفوض
    assert MG.parse_post_link("hello") is None
    assert MG.comment_link("Anime1Galaxy", -1001234567890, 123, 77) == "https://t.me/Anime1Galaxy/123?comment=77"
    assert MG.comment_link(None, -1001234567890, 456, 9) == "https://t.me/c/1234567890/456?comment=9"


def test_comment_link_starts_the_channel_game_with_the_discussion_line():
    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        h = Harness()
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        h.uid += 1
        cb = CallbackQuery(id="c1", from_user=owner, chat_instance="p", data=f"mf:cp:{CH.id}",
                           message=Message(message_id=1, date=dt.datetime.now(),
                                           chat=Chat(id=5, type="private"), text="."))
        await h.dp.feed_update(h.bot, Update(update_id=2, callback_query=cb))
        await h.say(owner, "https://t.me/c/1001/77?comment=15678255")
        game = MG.games.get(CH.id)
        assert game is not None and game.scope == "channel"       # اللعبة تبقى في القناة
        assert MG.games.get(DISC.id) is None                       # لا لعبة في مجموعة التعليقات
        assert game.discuss_url.endswith("?comment=1567825599")       # الرقم 15678255 + 99
        lobby = [c for c in h.session.calls if getattr(c, "chat_id", None) == CH.id
                 and type(c).__name__ in ("SendPhoto", "SendMessage")][-1]
        urls = [b.url for row in lobby.reply_markup.inline_keyboard for b in row if b.url]
        assert any(u.endswith("?comment=1567825599") for u in urls)  # زر النقاش في القناة
    run(go())


def test_host_can_change_the_discussion_post_and_config_shows_both_buttons():
    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        h = Harness()
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        async def tap(data):
            h.uid += 1
            cb = CallbackQuery(id=f"x{h.uid}", from_user=owner, chat_instance="p", data=data,
                               message=Message(message_id=1, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))
            await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))
        await tap(f"mf:cp:{CH.id}")
        await h.say(owner, "https://t.me/c/1001/77?comment=15678255")
        g = MG.games[CH.id]
        cfg = [c for c in h.session.calls if getattr(c, "chat_id", None) == 5 and "mf:cm:" in str(getattr(c, "reply_markup", ""))]
        assert cfg                                                    # زر «تغيير المنشور» موجود في الإعدادات
        rows = cfg[-1].reply_markup.inline_keyboard
        i = next(k for k, r in enumerate(rows) if any(b.callback_data == f"mf:cm:{g.gid}" for b in r))
        assert rows[i][0].url == g.discuss_url                       # زر الرابط وبجنبه زر التغيير
        assert any(b.callback_data == f"mf:s:{g.gid}" for b in rows[i + 1])   # فوق سطر «ابدأ» مباشرة
        assert g.discuss_url not in (cfg[-1].text or "")              # الرابط لم يعد في النص
        n_sent = len([c for c in h.session.calls if type(c).__name__ == "SendMessage" and getattr(c, "chat_id", None) == 5])
        await tap(f"mf:cm:{g.gid}")
        assert any(type(c).__name__ == "EditMessageText" and "mf:cmx:" in str(c.reply_markup) for c in h.session.calls)   # الطلب داخل رسالة الإعدادات
        assert len([c for c in h.session.calls if type(c).__name__ == "SendMessage" and getattr(c, "chat_id", None) == 5]) == n_sent
        await h.say(owner, "https://t.me/c/1001/88?comment=555")
        assert g.discuss_post == 88 and g.discuss_url.endswith("/88?comment=55599")
        g.state = "night"                                            # حتى أثناء اللعب يمدي يغيّر مكان النقاش
        await tap(f"mf:cm:{g.gid}")
        await h.say(owner, "https://t.me/c/1001/99?comment=777")
        assert g.discuss_post == 99 and g.vote_comment is None
        g.state = "lobby"
        await h.say(owner, "https://t.me/c/9999/88?comment=555")      # قناة أخرى: لا تغيير (ولا حالة معلّقة)
        assert g.discuss_post == 99
    run(go())


def test_plain_post_link_and_foreign_comment_links_are_refused():
    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        h = Harness()
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        other = h.user(9, "Other")
        h.uid += 1
        cb = CallbackQuery(id="c2", from_user=other, chat_instance="p", data=f"mf:cp:{CH.id}",
                           message=Message(message_id=1, date=dt.datetime.now(),
                                           chat=Chat(id=9, type="private"), text="."))
        await h.dp.feed_update(h.bot, Update(update_id=3, callback_query=cb))
        await h.say(owner, "https://t.me/c/1001/77?comment=5")     # لم يضغط المالك زر الاختيار: لا جلسة
        assert MG.games.get(CH.id) is None
        cb2 = CallbackQuery(id="c3", from_user=owner, chat_instance="p", data=f"mf:cp:{CH.id}",
                            message=Message(message_id=2, date=dt.datetime.now(),
                                            chat=Chat(id=5, type="private"), text="."))
        await h.dp.feed_update(h.bot, Update(update_id=4, callback_query=cb2))
        await h.say(owner, "https://t.me/Anime1Galaxy/77")         # رابط منشور بلا تعليق
        assert MG.games.get(CH.id) is None
        await h.say(owner, "https://t.me/OtherChannel/77?comment=5")   # قناة أخرى
        assert MG.games.get(CH.id) is None
    run(go())


def test_direct_channel_choice_still_opens_the_lobby_in_the_channel():
    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        h = Harness()
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        h.uid += 1
        cb = CallbackQuery(id="c9", from_user=owner, chat_instance="p", data=f"mf:cc:{CH.id}",
                           message=Message(message_id=3, date=dt.datetime.now(),
                                           chat=Chat(id=5, type="private"), text="."))
        await h.dp.feed_update(h.bot, Update(update_id=9, callback_query=cb))
        game = MG.games.get(CH.id)
        assert game is not None and game.scope == "channel"
        MG.games.clear()
    run(go())


def test_channel_game_keeps_announcements_visible():
    from aiogram.types import CallbackQuery as CQ
    from test_mafia_game import wait_until as wu

    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        users = [h.user(i, f"P{i}") for i in range(11, 16)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        h.uid += 1
        cb = CQ(id="cc", from_user=owner, chat_instance="p", data=f"mf:cc:{CH.id}",
                message=Message(message_id=3, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))
        await h.dp.feed_update(h.bot, Update(update_id=20, callback_query=cb))
        g = MG.games[CH.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        h.uid += 1
        st = CQ(id="st", from_user=owner, chat_instance="p", data=f"mf:s:{g.gid}",
                message=Message(message_id=4, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))
        await h.dp.feed_update(h.bot, Update(update_id=21, callback_query=st))
        assert await wu(lambda: g.state == "night", 15)
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = next(p for p in g.players.values() if p.role == "citizen")
        for p in g.players.values():
            if p.role == "killer":
                h.uid += 1
                kc = CQ(id=f"k{p.uid}", from_user=next(u for u in users if u.id == p.uid), chat_instance="p",
                        data=f"mf:n:{g.gid}:killer:{victim.uid}",
                        message=Message(message_id=5, date=dt.datetime.now(), chat=Chat(id=p.uid, type="private"), text="."))
                await h.dp.feed_update(h.bot, Update(update_id=h.uid + 100, callback_query=kc))
        assert await wu(lambda: g.voting, 15)
        # القناة: رسالة واحدة تعرض الحالة فقط. خبر القتل يصل للمشاركين خاصًّا مع رقم الجولة
        chan_texts = [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls
                      if type(c).__name__ in ("SendMessage", "SendPhoto", "EditMessageCaption", "EditMessageText",
                                              "EditMessageMedia") and c.chat_id == CH.id]
        assert not any("سقط " in x for x in chan_texts), "أخبار الجولات لا تبقى في القناة"
        assert len([c for c in h.session.calls if type(c).__name__ in ("SendMessage", "SendPhoto")
                    and c.chat_id == CH.id]) == 1, "القناة تبقى برسالة واحدة"
        news = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id != CH.id
                and "أخبار الليلة الأولى" in (c.text or "") and "سقط" in (c.text or "")]
        assert news, "أخبار الجولة تصل للمشاركين خاصًّا مع رقم الجولة"
        # المضيف لا يظهر أبدًا في رسائل القناة (ولم ينضم للعب)
        assert not any("Owner" in x for x in chan_texts), "اسم المضيف ظهر في القناة"
        assert owner.id not in g.players
        assert not g.players[victim.uid].alive                 # الضحية مات فعلًا
    run(go())


def test_channel_updates_reply_to_the_post_copy_not_to_a_comment():
    from aiogram.types import Update
    async def go():
        MG.games.clear(); MG.POST_ROOT.clear()
        h = Harness()
        msg = Message(message_id=900, date=dt.datetime.now(), chat=DISC, is_automatic_forward=True,
                      forward_from_chat=CH, forward_from_message_id=123, text=".")
        await h.dp.feed_update(h.bot, Update(update_id=77, message=msg))
        assert MG.POST_ROOT[(CH.id, 123)] == (DISC.id, 900)                  # حُفظ مكان نسخة المنشور
    run(go())


def test_full_channel_game_from_start_to_result_with_real_button_votes():
    from aiogram.types import CallbackQuery as CQ
    from test_mafia_game import wait_until as wu

    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        users = [h.user(i, f"P{i}") for i in range(11, 17)]           # 6 لاعبين
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        h.uid += 1
        cb = CQ(id="cc", from_user=owner, chat_instance="p", data=f"mf:cc:{CH.id}",
                message=Message(message_id=3, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))
        await h.dp.feed_update(h.bot, Update(update_id=30, callback_query=cb))
        g = MG.games[CH.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=31, callback_query=CQ(
            id="st", from_user=owner, chat_instance="p", data=f"mf:s:{g.gid}",
            message=Message(message_id=4, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        assert await wu(lambda: g.state == "night", 15)
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = next(p for p in g.players.values() if p.role == "citizen")
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid + 500, callback_query=CQ(
            id="kk", from_user=by[killer.uid], chat_instance="p", data=f"mf:n:{g.gid}:killer:{victim.uid}",
            message=Message(message_id=5, date=dt.datetime.now(), chat=Chat(id=killer.uid, type="private"), text="."))))
        assert await wu(lambda: g.voting, 20)
        # التصويت بالأزرار على رسالة القناة نفسها: الكل يصوّت على القاتل
        alive = [p for p in g.players.values() if p.alive]
        for p in alive:
            h.uid += 1
            await h.dp.feed_update(h.bot, Update(update_id=h.uid + 900, callback_query=CQ(
                id=f"v{p.uid}", from_user=by[p.uid], chat_instance="c", data=f"mf:v:{g.gid}:{killer.uid}",
                message=Message(message_id=g.day_mid or 1, date=dt.datetime.now(), chat=CH, text="."))))
        assert await wu(lambda: g.state == "done" or CH.id not in MG.games, 30)
        assert await wu(lambda: any(type(c).__name__ == "EditMessageMedia" and c.chat_id == CH.id
                                    and "انتهت الحكاية" in (c.media.caption or "") for c in h.session.calls), 10)   # بطاقة النهاية تحلّ محل صورة الرسالة الحيّة
        # النتيجة النهائية تظهر في القناة (رسالة واحدة محدّثة)، والمافيا خسرت
        chan = [(getattr(c, "text", None) or getattr(c, "caption", None) or (c.media.caption if hasattr(c, "media") else "") or "")
                for c in h.session.calls
                if type(c).__name__ in ("SendMessage", "SendPhoto", "EditMessageText", "EditMessageCaption", "EditMessageMedia")
                and c.chat_id == CH.id]
        assert any("انتهت الحكاية" in x for x in chan), ("النتيجة لازم تظهر في القناة", chan[-2:])
        assert any("فاز المواطنون" in x for x in chan)
        assert all(x.count("المافيا المتبقون") <= 1 for x in chan), "عدد المافيا المتبقين لا يتكرر في رسالة القناة"
        assert await wu(lambda: CH.id not in MG.games, 10)
    run(go())


def test_host_who_did_not_play_still_gets_the_final_result_privately():
    from aiogram.types import CallbackQuery as CQ
    from test_mafia_game import wait_until as wu

    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        users = [h.user(i, f"P{i}") for i in range(11, 17)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=40, callback_query=CQ(
            id="cc", from_user=owner, chat_instance="p", data=f"mf:cc:{CH.id}",
            message=Message(message_id=3, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        g = MG.games[CH.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=41, callback_query=CQ(
            id="st", from_user=owner, chat_instance="p", data=f"mf:s:{g.gid}",
            message=Message(message_id=4, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        assert await wu(lambda: g.state == "night", 15)
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = next(p for p in g.players.values() if p.role == "citizen")
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid + 500, callback_query=CQ(
            id="kk", from_user=by[killer.uid], chat_instance="p", data=f"mf:n:{g.gid}:killer:{victim.uid}",
            message=Message(message_id=5, date=dt.datetime.now(), chat=Chat(id=killer.uid, type="private"), text="."))))
        assert await wu(lambda: g.voting, 20)
        for p in [p for p in g.players.values() if p.alive]:
            h.uid += 1
            await h.dp.feed_update(h.bot, Update(update_id=h.uid + 900, callback_query=CQ(
                id=f"v{p.uid}", from_user=by[p.uid], chat_instance="c", data=f"mf:v:{g.gid}:{killer.uid}",
                message=Message(message_id=g.day_mid or 1, date=dt.datetime.now(), chat=CH, text="."))))
        assert await wu(lambda: CH.id not in MG.games, 30)
        assert owner.id not in g.players                                  # المضيف ما لعب
        got = [c for c in h.session.calls if type(c).__name__ in ("SendMessage", "SendPhoto") and c.chat_id == owner.id
               and "انتهت الحكاية" in ((getattr(c, "text", None) or getattr(c, "caption", None)) or "")]
        btn_urls = [b.url for c in got for row in c.reply_markup.inline_keyboard for b in row if b.url]
        assert any("startgroup=mafia" in u for u in btn_urls)             # «العبها مع رفاقك»: إضافة البوت لمجموعة وبدء مافيا
        assert got, "صاحب اللعبة لازم يستلم النتيجة النهائية في الخاص"
    run(go())


def test_rematch_starts_a_new_lobby_in_the_same_message_for_the_host_only():
    from aiogram.types import CallbackQuery as CQ
    from test_mafia_game import wait_until as wu

    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        MG.REMATCH.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        users = [h.user(i, f"P{i}") for i in range(11, 17)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await h.dp.feed_update(h.bot, Update(update_id=50, callback_query=CQ(
            id="cc", from_user=owner, chat_instance="p", data=f"mf:cc:{CH.id}",
            message=Message(message_id=3, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        g = MG.games[CH.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.dp.feed_update(h.bot, Update(update_id=51, callback_query=CQ(
            id="st", from_user=owner, chat_instance="p", data=f"mf:s:{g.gid}",
            message=Message(message_id=4, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        assert await wu(lambda: g.state == "night", 15)
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = next(p for p in g.players.values() if p.role == "citizen")
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid + 500, callback_query=CQ(
            id="kk", from_user=by[killer.uid], chat_instance="p", data=f"mf:n:{g.gid}:killer:{victim.uid}",
            message=Message(message_id=5, date=dt.datetime.now(), chat=Chat(id=killer.uid, type="private"), text="."))))
        assert await wu(lambda: g.voting, 20)
        for p in [p for p in g.players.values() if p.alive]:
            h.uid += 1
            await h.dp.feed_update(h.bot, Update(update_id=h.uid + 900, callback_query=CQ(
                id=f"v{p.uid}", from_user=by[p.uid], chat_instance="c", data=f"mf:v:{g.gid}:{killer.uid}",
                message=Message(message_id=g.day_mid or 1, date=dt.datetime.now(), chat=CH, text="."))))
        assert await wu(lambda: CH.id not in MG.games, 30)
        assert g.gid in MG.REMATCH, "النتيجة لازم تحفظ بيانات الإعادة"
        result_mid = MG.REMATCH[g.gid]["mid"]
        # غير المضيف ما يقدر يعيد اللعبة
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid + 800, callback_query=CQ(
            id="rx", from_user=by[users[0].id], chat_instance="c", data=f"mf:re:{g.gid}",
            message=Message(message_id=result_mid, date=dt.datetime.now(), chat=CH, text="."))))
        assert CH.id not in MG.games
        # المضيف يعيد اللعبة: لعبة جديدة في نفس الرسالة
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid + 810, callback_query=CQ(
            id="rm", from_user=owner, chat_instance="c", data=f"mf:re:{g.gid}",
            message=Message(message_id=result_mid, date=dt.datetime.now(), chat=CH, text="."))))
        assert await wu(lambda: CH.id in MG.games and MG.games[CH.id].gid != g.gid, 10)
        new = MG.games[CH.id]
        assert new.live == result_mid and new.state == "lobby"
        assert any(type(c).__name__ == "EditMessageMedia" and c.chat_id == CH.id and c.message_id == result_mid
                   and "تبدأ" in (c.media.caption or "") for c in h.session.calls)   # الصورة ترجع للافتة اللوبي
    run(go())


def test_host_private_result_has_a_rematch_button_that_restarts_the_game():
    from aiogram.types import CallbackQuery as CQ
    from test_mafia_game import wait_until as wu

    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        MG.REMATCH.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        users = [h.user(i, f"P{i}") for i in range(11, 17)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await h.dp.feed_update(h.bot, Update(update_id=50, callback_query=CQ(
            id="cc", from_user=owner, chat_instance="p", data=f"mf:cc:{CH.id}",
            message=Message(message_id=3, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        g = MG.games[CH.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.dp.feed_update(h.bot, Update(update_id=51, callback_query=CQ(
            id="st", from_user=owner, chat_instance="p", data=f"mf:s:{g.gid}",
            message=Message(message_id=4, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        assert await wu(lambda: g.state == "night", 15)
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = next(p for p in g.players.values() if p.role == "citizen")
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid + 500, callback_query=CQ(
            id="kk", from_user=by[killer.uid], chat_instance="p", data=f"mf:n:{g.gid}:killer:{victim.uid}",
            message=Message(message_id=5, date=dt.datetime.now(), chat=Chat(id=killer.uid, type="private"), text="."))))
        assert await wu(lambda: g.voting, 20)
        for p in [p for p in g.players.values() if p.alive]:
            h.uid += 1
            await h.dp.feed_update(h.bot, Update(update_id=h.uid + 900, callback_query=CQ(
                id=f"v{p.uid}", from_user=by[p.uid], chat_instance="c", data=f"mf:v:{g.gid}:{killer.uid}",
                message=Message(message_id=g.day_mid or 1, date=dt.datetime.now(), chat=CH, text="."))))
        assert await wu(lambda: CH.id not in MG.games, 30)
        assert g.gid in MG.REMATCH, "النتيجة لازم تحفظ بيانات الإعادة"
        result_mid = MG.REMATCH[g.gid]["mid"]
        host_msgs = [c for c in h.session.calls if type(c).__name__ in ("SendMessage", "SendPhoto") and c.chat_id == owner.id
                     and "انتهت الحكاية" in ((getattr(c, "text", None) or getattr(c, "caption", None)) or "")]
        assert host_msgs and any(b.callback_data == f"mf:re:{g.gid}" for row in host_msgs[-1].reply_markup.inline_keyboard for b in row)
        player_msgs = [c for c in h.session.calls if type(c).__name__ in ("SendMessage", "SendPhoto") and c.chat_id == users[0].id
                       and "انتهت الحكاية" in ((getattr(c, "text", None) or getattr(c, "caption", None)) or "")]
        assert player_msgs and not any(b.callback_data == f"mf:re:{g.gid}" for row in player_msgs[-1].reply_markup.inline_keyboard for b in row)   # غير المضيف بلا زر
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid + 820, callback_query=CQ(                 # المضيف يضغط الزر من الخاص
            id="rpv", from_user=owner, chat_instance="p", data=f"mf:re:{g.gid}",
            message=Message(message_id=900, date=dt.datetime.now(), chat=Chat(id=owner.id, type="private"), text="."))))
        assert await wu(lambda: CH.id in MG.games and MG.games[CH.id].gid != g.gid, 10)
        nxt = MG.games[CH.id]
        assert nxt.live == result_mid and nxt.state == "lobby"
        nxt.task.cancel()
    run(go())


def test_auto_repeat_starts_a_new_game_in_the_same_message_after_the_delay():
    from aiogram.types import CallbackQuery as CQ
    from test_mafia_game import wait_until as wu

    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        MG.REMATCH.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        owner = h.user(5, "Owner")
        h.db.upsert_user(5, "Owner")
        h.db.link_channel(CH.id, 5, "قناتي")
        users = [h.user(i, f"P{i}") for i in range(11, 17)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await h.dp.feed_update(h.bot, Update(update_id=50, callback_query=CQ(
            id="cc", from_user=owner, chat_instance="p", data=f"mf:cc:{CH.id}",
            message=Message(message_id=3, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        g = MG.games[CH.id]
        MG.AUTO_REPEAT_SECS = 1
        g.discuss_group = -100777                                           # قناة بتعليقات
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.dp.feed_update(h.bot, Update(update_id=51, callback_query=CQ(
            id="st", from_user=owner, chat_instance="p", data=f"mf:s:{g.gid}",
            message=Message(message_id=4, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid + 300, callback_query=CQ(     # المضيف: تكرار تلقائي مرة واحدة
            id="rp", from_user=owner, chat_instance="p", data=f"mf:rp:{g.gid}:+",
            message=Message(message_id=4, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
        assert g.repeat == 1
        cfg = [c for c in h.session.calls if type(c).__name__ in ("SendMessage", "EditMessageText") and c.chat_id == 5
               and getattr(c, "reply_markup", None) and any(b.callback_data == f"mf:rp:{g.gid}:+"
                                                            for row in c.reply_markup.inline_keyboard for b in row)]
        assert cfg                                                        # زر التكرار موجود في رسالة المضيف
        assert await wu(lambda: g.state == "night", 15)
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = next(p for p in g.players.values() if p.role == "citizen")
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid + 500, callback_query=CQ(
            id="kk", from_user=by[killer.uid], chat_instance="p", data=f"mf:n:{g.gid}:killer:{victim.uid}",
            message=Message(message_id=5, date=dt.datetime.now(), chat=Chat(id=killer.uid, type="private"), text="."))))
        assert await wu(lambda: g.voting, 20)
        for p in [p for p in g.players.values() if p.alive]:
            h.uid += 1
            await h.dp.feed_update(h.bot, Update(update_id=h.uid + 900, callback_query=CQ(
                id=f"v{p.uid}", from_user=by[p.uid], chat_instance="c", data=f"mf:v:{g.gid}:{killer.uid}",
                message=Message(message_id=g.day_mid or 1, date=dt.datetime.now(), chat=CH, text="."))))
        assert await wu(lambda: CH.id not in MG.games, 30)
        assert g.gid in MG.REMATCH, "النتيجة لازم تحفظ بيانات الإعادة"
        result_mid = MG.REMATCH[g.gid]["mid"]
        n_before = len(h.session.calls)
        assert await wu(lambda: CH.id in MG.games and MG.games[CH.id].gid != g.gid, 10)   # بعد الثواني: لعبة جديدة تلقائيًا
        nxt = MG.games[CH.id]
        assert any(getattr(c, "chat_id", None) == -100777 for c in h.session.calls[n_before:]), "الإعادة لازم ترسل إشعار البدء في التعليقات"
        assert nxt.live == result_mid and nxt.state == "lobby" and nxt.repeat == 0
        assert nxt.killers == g.killers and nxt.lobby_secs == g.lobby_secs                 # نفس الإعدادات
        nxt.task.cancel()
    run(go())


def test_startgroup_mafia_opens_a_lobby():
    from aiogram.types import MessageEntity

    async def go():
        MG.games.clear()
        MG.cooldown.clear()
        h = Harness()
        g_chat = Chat(id=-4401, type="supergroup", title="مجموعة")
        user = h.user(9, "Z")
        h.uid += 1
        m = Message(message_id=5, date=dt.datetime.now(), chat=g_chat, from_user=user, text="/start@otaku_test_bot mafia",
                    entities=[MessageEntity(type="bot_command", offset=0, length=len("/start@otaku_test_bot"))])
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))
        assert g_chat.id in MG.games and MG.games[g_chat.id].state == "lobby"   # أُضيف البوت من البطاقة: لوبي مافيا مباشرة
        MG.games[g_chat.id].task.cancel()
    run(go())


def test_win_images_exist_for_both_teams():
    from pathlib import Path
    ev = Path(MG.__file__).resolve().parent.parent / "assets" / "events"
    assert (ev / "win_town.jpg").is_file() and (ev / "win_mafia.jpg").is_file()
