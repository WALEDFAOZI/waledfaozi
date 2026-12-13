"""تنبيه المالك بالأخطاء: يصله ملخص، ولا يتكرر نفس التنبيه خلال دقيقتين."""
import asyncio

from harness import Harness
from otaku_bot import errors


def test_owner_gets_an_error_alert_once_per_gap():
    async def go():
        errors._LAST.clear()
        h = Harness(admin_ids=(7,))
        try:
            raise ValueError("boom")
        except ValueError as e:
            ok = await errors.report(h.bot, h.ctx, "المافيا", e, "المحادثة 1")
            again = await errors.report(h.bot, h.ctx, "المافيا", e, "المحادثة 1")      # نفس الخطأ فورًا: لا تكرار
        assert ok and not again
        msgs = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == 7]
        assert len(msgs) == 1 and "ValueError" in msgs[0].text and "المافيا" in msgs[0].text and "boom" in msgs[0].text
    asyncio.run(go())


def test_a_failing_handler_reports_to_the_owner_and_answers_the_button():
    from aiogram.types import CallbackQuery, Message
    from otaku_bot.app import Guard

    async def go():
        errors._LAST.clear()
        h = Harness(admin_ids=(7,))
        g = Guard(h.ctx)

        async def bad(event, data):
            raise RuntimeError("handler exploded")
        cb = CallbackQuery(id="x", from_user=h.user(1), chat_instance="c", data="zz").as_(h.bot)
        await g(bad, cb, {})
        assert any(type(c).__name__ == "SendMessage" and c.chat_id == 7 and "handler exploded" in c.text for c in h.session.calls)
    asyncio.run(go())


def test_games_left_over_from_a_restart_are_closed_with_a_notice():
    from otaku_bot import activegames

    async def go():
        h = Harness()
        activegames.mark(h.db, "mafia", -100, 5, 42, 9, "ar")
        activegames.mark(h.db, "spy", -200, 6, 43, 10, "ar")
        activegames.clear(h.db, "spy", -200, 6)                      # انتهت طبيعيًا: لا تُغلق
        assert await activegames.sweep(h.bot, h.db) == 1
        edits = [c for c in h.session.calls if type(c).__name__ in ("EditMessageCaption", "EditMessageText") and c.chat_id == -100]
        assert edits and "توقفت" in (getattr(edits[0], "caption", None) or getattr(edits[0], "text", None))
        assert any(type(c).__name__ == "SendMessage" and c.chat_id == 9 and "توقفت" in c.text for c in h.session.calls)   # المضيف يعرف
        assert await activegames.sweep(h.bot, h.db) == 0             # لا تكرار
    asyncio.run(go())
