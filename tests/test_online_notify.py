"""إشعار الأونلاين: مغلق افتراضيًا، يُفعَّل من الرئيسية، ويصل عند فتح طابور."""
import asyncio

from harness import Harness, run
from otaku_bot import online, online_notify


def dms(h, uid):
    return [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == uid]


def test_notification_is_off_by_default_and_fires_when_a_queue_opens():
    async def go():
        online.queue["quiz"].clear(); online.user_match.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        watcher = h.user(1, "Watcher")
        opener = h.user(2, "Opener")
        for u in (watcher, opener):
            h.db.upsert_user(u.id, u.first_name)
        assert online_notify.is_on(h.db, watcher.id) is False        # مغلق افتراضيًا
        await h.tap(opener, "on:j:quiz")                              # يفتح الطابور
        await asyncio.sleep(0.2)
        assert not dms(h, watcher.id)                                 # غير مشترك: لا إشعار
        await h.tap(watcher, "on:nt")                                 # يفعّل الإشعار
        assert online_notify.is_on(h.db, watcher.id) is True
        online.queue["quiz"].clear()
        await h.tap(opener, "on:j:quiz")                              # طابور جديد يُفتح
        await asyncio.sleep(0.3)
        msgs = dms(h, watcher.id)
        assert msgs and "طابور" in msgs[-1].text
        assert not dms(h, opener.id) or all("طابور" not in (c.text or "") for c in dms(h, opener.id))
        await h.tap(watcher, "on:nt")                                 # يطفئ
        assert online_notify.is_on(h.db, watcher.id) is False
    run(go())


def test_per_game_mute_and_main_channel_alert_defaults_on():
    async def go():
        online.queue["quiz"].clear(); online.queue["tf"].clear(); online.user_match.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        w, o = h.user(1, "Watcher"), h.user(2, "Opener")
        for u in (w, o):
            h.db.upsert_user(u.id, u.first_name)
        await h.tap(w, "on:nt")                                       # مفعّل الإشعارات
        assert online_notify.game_on(h.db, w.id, "quiz") and online_notify.channel_on(h.db, w.id)   # كل شيء مفعّل تلقائيًا
        await h.tap(w, "on:ng:quiz")                                  # يكتم لعبة واحدة
        assert not online_notify.game_on(h.db, w.id, "quiz") and online_notify.game_on(h.db, w.id, "tf")
        await h.tap(o, "on:j:quiz")
        await asyncio.sleep(0.3)
        assert not dms(h, w.id)                                       # المكتومة لا تنبّه
        online.queue["quiz"].clear()
        await h.tap(o, "on:j:tf")
        await asyncio.sleep(0.3)
        assert any("طابور" in (c.text or "") for c in dms(h, w.id))   # غيرها تنبّه
        # إشعار القناة الرئيسية
        class FakeChat:
            id = -100777
        async def get_chat(x):
            return FakeChat()
        h.bot.get_chat = get_chat
        online_notify._MAIN_ID.clear()
        await online_notify.announce_channel(h.bot, h.db, "@Main", -100777, "gpk_mafia", 55, 99)
        got = [c for c in dms(h, w.id) if "قناتنا" in (c.text or "")]
        assert got and "https://t.me/Main/55" in str(got[-1].reply_markup)
        await h.tap(w, "on:nc")                                       # يكتم القناة
        n = len(dms(h, w.id))
        await online_notify.announce_channel(h.bot, h.db, "@Main", -100777, "gpk_mafia", 56, 99)
        assert len(dms(h, w.id)) == n
        await online_notify.announce_channel(h.bot, h.db, "@Main", -100123, "gpk_mafia", 57, 99)   # قناة أخرى: لا شيء
        assert len(dms(h, w.id)) == n
    run(go())
