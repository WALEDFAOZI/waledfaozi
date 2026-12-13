"""أسبوعيات المجموعات: تُنشر مرة واحدة لكل أسبوع، فقط للمجموعات التي لعبت فيها."""
import asyncio
import time

from harness import Harness
from otaku_bot import weekly
from otaku_bot.timeutil import week_start


def test_weekly_board_is_posted_once_to_groups_that_played_last_week():
    async def go():
        h = Harness()
        now = time.time()
        ws = week_start(now)
        at = ws - 2 * 86400                                   # الأسبوع الماضي
        for uid, name in [(11, "Ali"), (12, "Sara"), (13, "Lone")]:
            h.db.upsert_user(uid, name)
            h.user(uid, name)                                  # يعرفه get_chat_member في الاختبار (اسمه الحالي)
        for uid, pts in [(11, 300), (12, 120)]:
            h.db.conn.execute("INSERT INTO group_results(chat_id,tg_id,points,kind,won,at) VALUES(?,?,?,?,?,?)",
                              (-5001, uid, pts, "quiz", int(uid == 11), at))
        h.db.conn.execute("INSERT INTO group_results(chat_id,tg_id,points,kind,won,at) VALUES(?,?,?,?,?,?)",
                          (-5002, 13, 50, "quiz", 1, at))      # لاعب واحد فقط: لا نشر
        h.db.conn.commit()
        noon = ws + 4 * 86400 + 12 * 3600                     # الخميس 12:00 بتوقيت مكة
        assert await weekly.post_due(h.bot, h.db, ws + 3600) == 0      # الأحد 01:00: أبكر من موعد النشر
        assert await weekly.post_due(h.bot, h.db, noon) == 1
        sent = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == -5001]
        assert len(sent) == 1 and "Ali" in sent[0].text and "Sara" in sent[0].text and "👑" in sent[0].text
        assert not [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == -5002]
        assert await weekly.post_due(h.bot, h.db, noon + 600) == 0   # لا تكرار في نفس الأسبوع
    asyncio.run(go())
