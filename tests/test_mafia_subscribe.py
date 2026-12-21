"""تنبيه «بدأت لعبة جديدة»: زر بعد بدء اللعبة فقط، والاشتراك بالرابط."""
from harness import Harness, run
from otaku_bot import mafia_game as MG

from test_mafia_game import GROUP, fast, gcmd, wait_until  # noqa: F401


def _sub_urls(h):
    out = []
    for c in h.session.calls:
        rm = getattr(c, "reply_markup", None)
        for row in getattr(rm, "inline_keyboard", []) or []:
            out += [b.url for b in row if b.url and "mfn_" in b.url]
    return out


def test_subscribe_button_only_after_start_and_link_subscribes(fast):
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        out = h.user(50, "Out")
        for u in users + [out]:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        assert not _sub_urls(h)                                  # في اللوبي: لا زر
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        assert await wait_until(lambda: bool(_sub_urls(h)), 10)  # بعد البدء: يظهر
        await h.say(out, f"/start mfn_{GROUP.id}")
        assert h.db.get_setting(f"mfsub:{GROUP.id}:{out.id}") == "1"
    run(go())


def test_join_by_a_user_who_blocked_the_bot_does_not_crash_and_is_not_kept(fast):
    from aiogram.exceptions import TelegramForbiddenError
    from aiogram.methods import SendMessage

    async def go():
        h = Harness()
        a, b = h.user(1, "A"), h.user(2, "B")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, a, "/mafia", 11)
        g = MG.games[GROUP.id]
        orig = h.session.make_request

        async def blocked(bot, method, *args, **kw):
            if isinstance(method, SendMessage) and method.chat_id == b.id:
                raise TelegramForbiddenError(method=method, message="Forbidden: bot was blocked by the user")
            return await orig(bot, method, *args, **kw)
        h.session.make_request = blocked
        await h.say(b, f"/start mf_{g.gid}")                    # لا يرمي خطأً
        assert b.id not in g.players
    run(go())


def test_try_bot_button_is_not_in_the_lobby(fast):
    async def go():
        h = Harness()
        a = h.user(1, "A")
        h.db.upsert_user(a.id, a.first_name)
        await gcmd(h, a, "/mafia", 11)
        urls = []
        for c in h.session.calls:
            rm = getattr(c, "reply_markup", None)
            for row in getattr(rm, "inline_keyboard", []) or []:
                urls += [b.url for b in row if b.url and b.url.rstrip("/").endswith("otaku_test_bot")]
        assert not urls                                          # لا زر «جرّب البوت» في اللوبي
    run(go())


def test_subscriber_is_notified_when_the_game_ends_without_a_new_game(fast):
    from test_mafia_game import dms_to

    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        out = h.user(50, "Out")
        for u in users + [out]:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 11)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        await h.say(out, f"/start mfn_{GROUP.id}")
        assert not [x for x in dms_to(h, out.id) if "انتهت لعبة" in (x.text or "")]       # لا تنبيه أثناء اللعبة
        await gcmd(h, users[0], "/stop", 12)
        assert await wait_until(lambda: any("انتهت لعبة" in (x.text or "") for x in dms_to(h, out.id)), 10)
        assert h.db.get_setting(f"mfsub:{GROUP.id}:{out.id}") == "0"        # مرة واحدة فقط
        note = next(x for x in dms_to(h, out.id) if "انتهت لعبة" in (x.text or ""))
        urls = [b.url for row in note.reply_markup.inline_keyboard for b in row if b.url]
        assert urls and str(g.live) in urls[0]                                 # زر يودي لرسالة اللوبي
    run(go())


def test_join_dm_has_an_invite_button(fast):
    async def go():
        h = Harness()
        a, b = h.user(1, "A"), h.user(2, "B")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, a, "/mafia", 11)
        g = MG.games[GROUP.id]
        await h.say(b, f"/start mf_{g.gid}")
        from test_mafia_game import dms_to
        dm = next(x for x in dms_to(h, b.id) if x.reply_markup and any("share/url" in (bt.url or "") for r in x.reply_markup.inline_keyboard for bt in r))
        assert f"mf_{g.gid}" in str([bt.url for r in dm.reply_markup.inline_keyboard for bt in r])     # الرابط يودي لهذه اللعبة
    run(go())


def test_last_minute_call_is_posted_to_comments_once(fast):
    async def go():
        h = Harness()
        a = h.user(1, "A")
        h.db.upsert_user(a.id, a.first_name)
        await gcmd(h, a, "/mafia", 11)
        g = MG.games[GROUP.id]
        g.discuss_group = -100777                                # مجموعة التعليقات
        g.lobby_secs = 67                                        # يبقى أقل من دقيقة بعد ثوانٍ قليلة
        def sent():
            return [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == -100777 and "آخر دقيقة" in (c.text or "")]
        assert await wait_until(lambda: bool(sent()), 15)
        await wait_until(lambda: False, 2)
        assert len(sent()) == 1                                   # مرة واحدة فقط
        assert "المنضمون حتى الآن (" in sent()[0].text                                  # عدد المنضمين
    run(go())


def test_join_dm_button_order_and_leave_needs_confirmation(fast):
    async def go():
        h = Harness()
        a, b = h.user(1, "A"), h.user(2, "B")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, a, "/mafia", 21)
        g = MG.games[GROUP.id]
        await h.say(b, f"/start mf_{g.gid}")
        msg = [c for c in h.session.calls if getattr(c, "chat_id", None) == 2 and "mf:lp:" in str(getattr(c, "reply_markup", ""))][-1]
        rows = msg.reply_markup.inline_keyboard
        assert "share/url" in rows[0][0].url and rows[0][1].callback_data == f"mf:lp:{g.gid}"     # ادعُ أصدقاءك | انسحب
        assert rows[1][0].callback_data == "mf:hl"                                                  # كيف ألعب | مكان النقاش
        await h.tap(b, f"mf:lp:{g.gid}")
        assert 2 in g.players                                                                       # أول ضغطة: تأكيد فقط
        await h.tap(b, f"mf:ln:{g.gid}")
        assert 2 in g.players
        await h.tap(b, f"mf:ly:{g.gid}")
        assert 2 not in g.players
        g.task.cancel()
    run(go())
