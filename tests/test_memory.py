"""ذاكرة البوت بين إعادة التشغيل: ربط المنشورات، وآخر رد، والحذف المؤجل."""
import asyncio
import time

from otaku_bot import expiry, memory
from otaku_bot.db import DB


def test_post_links_survive_a_restart_and_expire_after_a_day():
    db = DB(":memory:")
    memory.remember(db, memory.POST_ROOT_KEY, memory.key_of(-100, 5), (-200, 77))
    # "إعادة تشغيل": نقرأ من القاعدة من جديد
    assert memory.recall(db, memory.POST_ROOT_KEY)[memory.key_of(-100, 5)] == (-200, 77)
    assert memory.split_key(memory.key_of(-100, 5)) == (-100, 5)
    old = {"x|1": [1, 2, time.time() - memory.KEEP_SECS - 10]}
    import json
    db.set_setting(memory.POST_ROOT_KEY, json.dumps(old))
    assert memory.recall(db, memory.POST_ROOT_KEY) == {}          # الأقدم من يوم لا يُسترجع


def test_scheduled_deletions_are_saved_and_resume_after_restart():
    async def go():
        db = DB(":memory:")
        expiry.bind(db)

        class FakeBot:
            def __init__(self):
                self.deleted = []

            async def delete_message(self, chat_id, mid):
                self.deleted.append((chat_id, mid))
        bot = FakeBot()
        expiry.schedule_delete(bot, -300, [11, 12], 60)                  # مؤجل: يُحفظ
        import json
        saved = json.loads(db.get_setting(expiry.PENDING_KEY))
        assert "-300|11" in saved and "-300|12" in saved
        # "إعادة تشغيل": نسترجع الحذف المؤجل ونخلي موعده الآن
        for k in list(saved):
            saved[k][2] = time.time()
        db.set_setting(expiry.PENDING_KEY, json.dumps(saved))
        n = await expiry.restore(bot)
        assert n == 2
        await asyncio.sleep(0.2)
        assert sorted(bot.deleted) == [(-300, 11), (-300, 12)]
        assert json.loads(db.get_setting(expiry.PENDING_KEY)) == {}      # نظيفة بعد الحذف
    asyncio.run(go())
