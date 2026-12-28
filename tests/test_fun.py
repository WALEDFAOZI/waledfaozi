"""«شخصيتي» و«تخيل»: ردّ فوري بكلمة واحدة."""
import random

from harness import Harness, run
from otaku_bot import imagine, personality as P


def _last_sent(h, uid):
    return [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == uid][-1]


def test_persona_without_a_saved_type_offers_the_test_link():
    async def go():
        h = Harness()
        u = h.user(81, "Ali")
        h.db.upsert_user(u.id, u.first_name)
        await h.say(u, "شخصيتي")
        msg = _last_sent(h, u.id)
        assert "ما عرفت" in msg.text
        btn = msg.reply_markup.inline_keyboard[0][0]
        assert btn.url.endswith("?start=ps") and "اختبر" in btn.text
    run(go())


def test_persona_with_a_saved_type_shows_type_percentages_and_characters_and_test_link_opens_the_test():
    async def go():
        h = Harness()
        u = h.user(82, "Nour")
        h.db.upsert_user(u.id, u.first_name)
        h.db.set_setting(P.PERSONA_KEY.format(uid=u.id), "INTJ")
        h.db.set_setting(P.PCT_KEY.format(uid=u.id), "30,40,70,65")
        await h.say(u, "شخصيتي")
        msg = _last_sent(h, u.id)
        assert "INTJ" in msg.text and "30٪" in msg.text and "Sasuke" in msg.text or "ساسكي" in msg.text
        assert "أعد" in msg.reply_markup.inline_keyboard[0][0].text
        assert msg.text.startswith("<blockquote expandable>") and msg.text.endswith("</blockquote>")      # كله اقتباس منطوي
        await h.say(u, "/start ps")                                           # رابط الاختبار يبدأ بأول سؤال مباشرة
        q = h.session.calls[-1]
        assert q.reply_markup.inline_keyboard[0][0].callback_data.startswith("pa:")
    run(go())


def test_imagine_gives_a_scenario_and_button_gives_another():
    async def go():
        h = Harness()
        u = h.user(83, "Sara")
        h.db.upsert_user(u.id, u.first_name)
        await h.say(u, "تخيل")
        msg = _last_sent(h, u.id)
        assert "تخيل" in msg.text and msg.reply_markup.inline_keyboard[0][0].callback_data == "im:n"
        await h.tap(u, "im:n")
        assert h.session.calls                                                # لا يرمي خطأً
    run(go())


def test_scenarios_are_many_and_well_formed_in_both_languages():
    rng = random.Random(1)
    ar = {imagine.make(rng, "ar") for _ in range(400)}
    en = {imagine.make(rng, "en") for _ in range(400)}
    assert len(ar) > 250 and len(en) > 250                                    # كثيرة ومتنوعة
    assert not any("{" in x or "}" in x for x in ar | en)                     # كل الخانات مملوءة
    assert len(imagine.HAND) >= 40 and len(imagine.FRAMES) >= 12
    assert all(a and e for a, e in imagine.HAND + imagine.FRAMES)


def test_persona_card_has_detailed_description_and_cooldown():
    async def go():
        h = Harness()
        u = h.user(83, "Dee")
        h.db.upsert_user(u.id, u.first_name)
        h.db.set_setting(P.PERSONA_KEY.format(uid=u.id), "ENFP")
        await h.say(u, "نمطي")
        msg = _last_sent(h, u.id)
        for part in ("يحب غالبًا", "يكره غالبًا", "نقاط القوة", "نقاط الضعف", "في الحب", "في العمل", "نصيحة"):
            assert part in msg.text, part
        assert len(msg.text) < 4096
        await h.say(u, "نمطي")                                               # مرة ثانية فورًا: مهلة
        assert "بعد" in _last_sent(h, u.id).text and "دقيقة" in _last_sent(h, u.id).text
    run(go())


def test_persona_card_has_compatibility_and_group_types_command():
    async def go():
        from test_mafia_game import gcmd, GROUP
        h = Harness()
        a, b, c = h.user(91, "A"), h.user(92, "B"), h.user(93, "C")
        for u in (a, b, c):
            h.db.upsert_user(u.id, u.first_name)
        h.db.set_setting(P.PERSONA_KEY.format(uid=a.id), "ENFP")
        h.db.set_setting(P.PERSONA_KEY.format(uid=b.id), "ENFP")
        h.db.set_setting(P.PERSONA_KEY.format(uid=c.id), "INTJ")
        await h.say(a, "نمطي")
        txt = _last_sent(h, a.id).text
        assert "تتوافق معها بسهولة" in txt and "INTJ" in txt and "أنماط صعبة" in txt and "ESTJ" in txt
        for u in (a, b, c):
            h.db.count_msg(u.id, GROUP.id)
        await gcmd(h, a, "أنماط القروب", 5)
        outs = [getattr(x, "text", "") or "" for x in h.session.calls if type(x).__name__ == "SendMessage"]
        got = [x for x in outs if "أنماط القروب" in x]
        assert got and "ENFP" in got[-1] and "67٪" in got[-1] and "INTJ" in got[-1] and "33٪" in got[-1]
    run(go())


def test_compat_is_symmetric_for_golden_pairs_and_hard_excludes_self():
    for code in P.CODES:
        c = P.compat(code)
        assert code not in c["easy"] + c["mid"] + c["hard"]
        assert P.GOLDEN[code] == c["easy"][0]
        assert len(c["easy"]) + len(c["mid"]) + len(c["hard"]) == 15


def test_replying_to_someone_shows_their_type_and_channel_post_reply_shows_own():
    async def go():
        h = Harness()
        a, b = h.user(94, "Asker"), h.user(95, "Target")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)
        h.db.set_setting(P.PERSONA_KEY.format(uid=a.id), "INTJ")
        h.db.set_setting(P.PERSONA_KEY.format(uid=b.id), "ENFP")
        await h.say(a, "نمطي", reply_to=b)                                   # رد على رسالة شخص: يظهر نمطه هو
        txt = _last_sent(h, a.id).text
        assert "Target" in txt and "ENFP" in txt and "INTJ (" not in txt.split("💚")[0]
        tg = h.user(777000, "Telegram")
        h.db.set_setting(P.PERSONA_KEY.format(uid=b.id), "ENFP")
        c = h.user(96, "Third")
        h.db.upsert_user(c.id, c.first_name)
        h.db.set_setting(P.PERSONA_KEY.format(uid=c.id), "ISFJ")
        await h.say(c, "نمطي", reply_to=tg)                                  # رد على رسالة منشور قناة (777000): نمطه هو
        txt2 = _last_sent(h, c.id).text
        assert "Third" in txt2 and "ISFJ" in txt2
    run(go())


def test_pair_compatibility_by_reply_and_group_activity_buttons():
    async def go():
        from test_mafia_game import gcmd, GROUP
        from aiogram.types import CallbackQuery, Message as _M, Update as _U
        import datetime as _dt
        h = Harness()
        a, b = h.user(97, "Aa"), h.user(98, "Bb")
        for u in (a, b):
            h.db.upsert_user(u.id, u.first_name)
        h.db.set_setting(P.PERSONA_KEY.format(uid=a.id), "ENFP")
        await h.say(a, "توافق", reply_to=b)                                   # الثاني بلا نمط
        assert "ما أجرى اختبار النمط" in _last_sent(h, a.id).text
        h.db.set_setting(P.PERSONA_KEY.format(uid=b.id), "INTJ")
        await h.say(a, "توافق", reply_to=b)
        txt = _last_sent(h, a.id).text
        assert "95" in txt and "ENFP" in txt and "INTJ" in txt
        assert P.pair_score("ENFP", "ISTJ") < P.pair_score("ENFP", "INFP")
        # ترتيب التفاعل
        for _ in range(3):
            h.db.count_msg(a.id, GROUP.id)
        h.db.count_msg(b.id, GROUP.id)
        await gcmd(h, a, "التفاعل", 7)
        outs = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and "تفاعل القروب" in (getattr(c, "text", "") or "")]
        assert outs and "Aa" in outs[-1].text and "<b>4</b>" in outs[-1].text and "<b>1</b>" in outs[-1].text
        kb_ = outs[-1].reply_markup.inline_keyboard
        assert [bn.callback_data for row in kb_ for bn in row] == ["ga:t", "ga:w", "ga:m", "ga:l"]
        cb = CallbackQuery(id="9", from_user=a, chat_instance="g", data="ga:l",
                           message=_M(message_id=8, date=_dt.datetime.now(), chat=GROUP, text="."))
        h.uid += 1
        await h.dp.feed_update(h.bot, _U(update_id=h.uid, callback_query=cb))
        edits = [c for c in h.session.calls if type(c).__name__ == "EditMessageText" and "الشهر الماضي" in (c.text or "")]
        assert edits and "ما فيه رسائل" in edits[-1].text                     # الشهر الماضي فارغ في الاختبار
    run(go())
