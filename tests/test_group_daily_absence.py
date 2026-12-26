"""سؤال اليوم للمجموعات، وتنبيه الغائبين."""
import datetime as dt
import time

from aiogram.types import CallbackQuery, Chat, Message, MessageEntity, Update

from harness import Harness, run
from otaku_bot import absence, group_daily

GROUP = Chat(id=-4001, type="supergroup", title="شلة")


def _noon_mecca_day(offset=0):
    base = time.time()
    local = (base + 3 * 3600) % 86400
    return base - local + 15 * 3600 + offset * 86400 - 3 * 3600 + 3 * 3600   # 15:00 بتوقيت مكة


def seed_question(h, qid=9001):
    from otaku_bot.quiz import Question
    q = Question(id=qid, q="من بطل ناروتو؟", options=["ناروتو", "ساسكي", "ساكورا", "كاكاشي"], answer=0, category="anime",
                 base_difficulty=0.3, q_en="Who is Naruto's hero?", options_en=["Naruto", "Sasuke", "Sakura", "Kakashi"])
    h.db.all_questions = lambda: [q]
    return q


async def gtap(h, user, data):
    h.uid += 1
    m = Message(message_id=5, date=dt.datetime.now(), chat=GROUP, text="q")
    cb = CallbackQuery(id=str(h.uid), from_user=user, chat_instance="g", data=data, message=m)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))


def test_group_daily_posts_once_a_day_only_to_enabled_groups():
    async def go():
        h = Harness()
        seed_question(h)
        h.db.touch_group(-4001, "A")
        h.db.touch_group(-4002, "B")
        h.db.touch_group(-4003, "قناة")
        h.db.link_channel(-4003, 1, "قناة")                                       # القنوات لا يصلها السؤال
        h.db.set_setting("gdaily:-4002", "0")                                     # مجموعة أوقفه مشرفها
        now = _noon_mecca_day()
        assert await group_daily.post_due(h.bot, h.db, now) == 1
        assert await group_daily.post_due(h.bot, h.db, now + 600) == 0         # مرة واحدة في اليوم
        assert await group_daily.post_due(h.bot, h.db, now + 86400) == 1       # وفي الغد مرة أخرى
        sent = [c for c in h.session.calls if type(c).__name__ == "SendMessage"]
        assert sent and all(c.chat_id == -4001 for c in sent) and "سؤال اليوم" in sent[0].text
        early = _noon_mecca_day(2) - 8 * 3600                                   # الساعة 7 صباحًا: لا نشر قبل 13:00
        assert await group_daily.post_due(h.bot, h.db, early) == 0
    run(go())


def test_group_daily_right_answer_scores_and_first_gets_bonus():
    async def go():
        h = Harness()
        seed_question(h)
        a, b = h.user(11, "Aya"), h.user(12, "Bob")
        day = h.db.today()
        await gtap(h, a, f"gdq:{day}:1")                                        # غلط
        assert "غلط" in str(h.session.calls[-1]) or any("غلط" in str(getattr(c, "text", "")) for c in h.session.calls)
        await gtap(h, a, f"gdq:{day}:0")                                        # مرة ثانية: ممنوع
        await gtap(h, b, f"gdq:{day}:0")                                        # صح، أول من يصيب
        await gtap(h, h.user(13, "Cy"), f"gdq:{day}:0")                         # صح لكن ليس الأول
        rows = {r["tg_id"]: r["pts"] for r in h.db.conn.execute(
            "SELECT tg_id, SUM(points) pts FROM group_results WHERE chat_id=? GROUP BY tg_id", (GROUP.id,))}
        assert rows == {12: 20, 13: 10}
        await gtap(h, h.user(14, "Dee"), f"gdq:{day - 1}:0")                    # سؤال قديم: لا نقاط
        assert 14 not in {r["tg_id"] for r in h.db.conn.execute("SELECT tg_id FROM group_results")}
    run(go())


def test_gdaily_command_toggles_for_admins_only():
    async def go():
        h = Harness()
        h.ctx.claim_code = "abc"
        owner, rando = h.user(5, "Owner"), h.user(6, "Rando")
        await h.say(owner, "/claim abc")
        h.db.touch_group(-4001, "A")
        for u, expect in ((rando, None), (owner, "0"), (owner, "1")):
            h.uid += 1
            m = Message(message_id=7, date=dt.datetime.now(), chat=GROUP, from_user=u, text="/gdaily",
                        entities=[MessageEntity(type="bot_command", offset=0, length=7)])
            await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))
            assert h.db.get_setting("gdaily:-4001") == expect
    run(go())


def test_absence_nudge_is_off_by_default_once_per_absence_and_uses_custom_message():
    async def go():
        h = Harness()
        now = time.time()
        u = h.user(21, "Ghost")
        h.db.upsert_user(u.id, u.first_name)
        h.db.conn.execute("UPDATE users SET last_seen=? WHERE tg_id=21", (now - 20 * 86400,))
        assert await absence.sweep(h.bot, h.db, now) == 0                       # الافتراضي مغلق
        h.db.set_setting("absent_on", "1")
        assert absence.days(h.db) == 15
        assert await absence.sweep(h.bot, h.db, now) == 1
        txt = h.session.texts()[-1]
        assert "Ghost" in txt and "15" in txt                                    # الرسالة الافتراضية
        assert await absence.sweep(h.bot, h.db, now + 60) == 0                  # مرة واحدة لكل غياب
        h.db.set_setting("absent_msg", "يا {name} غبت {days} يوم!")
        h.db.conn.execute("UPDATE users SET last_seen=? WHERE tg_id=21", (now - 40 * 86400,))   # عاد ثم غاب من جديد
        h.db.conn.execute("UPDATE users SET nudged_at=? WHERE tg_id=21", (now - 50 * 86400,))
        assert await absence.sweep(h.bot, h.db, now) == 1
        assert h.session.texts()[-1].startswith("يا Ghost غبت 15 يوم")
        h.db.touch_seen(21, now + 7200)                                          # عودة المستخدم تُسجَّل
        assert h.db.get_user(21)["last_seen"] == now + 7200
    run(go())


def test_group_daily_has_no_admin_hint_and_replies_to_last_channel_post():
    async def go():
        h = Harness()
        seed_question(h)
        h.db.touch_group(-4001, "A")
        post = Message(message_id=77, date=dt.datetime.now(), chat=GROUP, is_automatic_forward=True, text="منشور")
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=post))
        assert await group_daily.post_due(h.bot, h.db, _noon_mecca_day()) == 1
        c = [c for c in h.session.calls if type(c).__name__ == "SendMessage"][-1]
        assert "/gdaily" not in c.text
        assert c.reply_parameters and c.reply_parameters.message_id == 77
    run(go())


def test_gpost_command_sets_the_post_the_daily_question_replies_to():
    async def go():
        from aiogram.types import User
        h = Harness()
        seed_question(h)
        h.db.touch_group(-4001, "A")
        adm = h.user(7, "Adm")
        h.db.add_admin(7)
        base = Message(message_id=300, date=dt.datetime.now(), chat=GROUP, from_user=adm, text="/gpost",
                       entities=[MessageEntity(type="bot_command", offset=0, length=6)])
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=base))              # بلا ردّ: يشرح
        assert h.db.get_setting("gdlast:-4001") is None
        rep = base.model_copy(update={"message_id": 301, "reply_to_message": Message(message_id=88, date=dt.datetime.now(), chat=GROUP, text="منشور")})
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=rep))
        assert h.db.get_setting("gdlast:-4001") == "88"
        assert await group_daily.post_due(h.bot, h.db, _noon_mecca_day()) == 1
        c = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and "سؤال اليوم" in (getattr(c, "text", "") or "")][-1]
        assert c.reply_parameters and c.reply_parameters.message_id == 88
    run(go())


def test_anonymous_group_admin_can_use_gpost_and_gdaily():
    async def go():
        h = Harness()
        seed_question(h)
        anon = h.user(1087968824, "Group")
        ent = [MessageEntity(type="bot_command", offset=0, length=6)]
        rep = Message(message_id=301, date=dt.datetime.now(), chat=GROUP, from_user=anon, sender_chat=GROUP, text="/gpost",
                      entities=ent, reply_to_message=Message(message_id=88, date=dt.datetime.now(), chat=GROUP, text="منشور"))
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=rep))
        assert h.db.get_setting(f"gdlast:{GROUP.id}") == "88"                         # المشرف المخفي يُعرَف
        # غير مشرف عادي (بدون sender_chat) يُرفض
        other = h.user(55, "X")
        rep2 = rep.model_copy(update={"message_id": 302, "from_user": other, "sender_chat": None,
                                      "reply_to_message": Message(message_id=99, date=dt.datetime.now(), chat=GROUP, text="م")})
        h.uid += 1
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=rep2))
        assert h.db.get_setting(f"gdlast:{GROUP.id}") == "88"
    run(go())


def test_daily_question_has_channel_link_button_below_options():
    from otaku_bot import bot as B
    h = Harness()                                                   # يضبط القناة الحالية، فنعدّلها بعده
    B._CHAN["get"] = lambda: "@Anime1Galaxy"
    try:
        seed_question(h)
        text, markup = group_daily.question_message(h.db, -4001, h.db.today(), "ar")
        rows = markup.inline_keyboard
        assert len(rows[0]) == 4 and all(b.callback_data for b in rows[0])           # A B C D كما هي
        assert rows[-1][0].url == "https://t.me/Anime1Galaxy"                        # وصف القناة رابط فقط
    finally:
        B._CHAN["get"] = lambda: ""
