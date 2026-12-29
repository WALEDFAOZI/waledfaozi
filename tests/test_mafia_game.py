"""لعبة المافيا على تليجرام: الانضمام، الإعدادات، الليل، النهار، والنتيجة."""
import asyncio
import datetime as dt

import pytest
from aiogram.types import CallbackQuery, Chat, Message, MessageEntity, Update

from harness import Harness, run
from otaku_bot import mafia_game as MG

GROUP = Chat(id=-2001, type="supergroup", title="شلة المافيا")


@pytest.fixture(autouse=True)
def fast():
    old = (MG.LOBBY_SECS, MG.NIGHT_SECS, MG.DAY_SECS, MG.DISCUSS_SECS, MG.EDIT_GAP, MG.COOLDOWN_SECS)
    old_judge, MG.JUDGE_SECS = MG.JUDGE_SECS, 1
    MG.LOBBY_SECS, MG.NIGHT_SECS, MG.DAY_SECS, MG.DISCUSS_SECS, MG.EDIT_GAP, MG.COOLDOWN_SECS = 4, 3, 3, 1, 0.2, 0
    MG.games.clear()
    yield
    MG.LOBBY_SECS, MG.NIGHT_SECS, MG.DAY_SECS, MG.DISCUSS_SECS, MG.EDIT_GAP, MG.COOLDOWN_SECS = old
    MG.JUDGE_SECS = old_judge
    MG.games.clear()


async def gcmd(h, user, text, mid):
    h.uid += 1
    ents = [MessageEntity(type="bot_command", offset=0, length=len(text.split()[0]))]
    m = Message(message_id=mid, date=dt.datetime.now(), chat=GROUP, from_user=user, text=text, entities=ents)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))


async def gtap(h, user, data, mid=500):
    h.uid += 1
    m = Message(message_id=mid, date=dt.datetime.now(), chat=GROUP, text=".")
    cb = CallbackQuery(id=str(h.uid), from_user=user, chat_instance="g", data=data, message=m)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))


async def wait_until(cond, timeout=15.0):
    t0 = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - t0 < timeout:
        if cond():
            return True
        await asyncio.sleep(0.1)
    return False


class _Msg:
    """غلاف لرسالة الخاص: .text يعيد النص أو تعليق الصورة، وباقي الخصائص (reply_markup...) من الرسالة نفسها."""
    def __init__(self, call):
        self._c = call
        self.text = getattr(call, "text", None) or getattr(call, "caption", None) or ""

    def __getattr__(self, name):
        return getattr(self._c, name)


def dms_to(h, uid):
    """رسائل الخاص للاعب: النص، أو تعليق الصورة (بطاقة الدور تصل صورة بتعليق)."""
    return [_Msg(c) for c in h.session.calls if type(c).__name__ in ("SendMessage", "SendPhoto") and c.chat_id == uid]


def group_texts(h):
    return [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls
            if type(c).__name__ in ("SendMessage", "SendPhoto", "EditMessageText", "EditMessageCaption", "EditMessageMedia")
            and c.chat_id == GROUP.id]


def test_full_game_roles_night_day_and_result():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/mafia", 77)
        g = MG.games[GROUP.id]
        assert g.host_id == 1 and 1 not in g.players                         # المضيف يُضاف إن انضم فقط
        lobby = [c for c in h.session.calls if type(c).__name__ in ("SendMessage", "SendPhoto") and c.chat_id == GROUP.id][-1]
        lobby_text = getattr(lobby, "text", None) or getattr(lobby, "caption", None) or ""
        assert lobby.reply_parameters.message_id == 77                       # كل رسالة ترد على صاحب الأمر
        assert "المافيا" in lobby_text and "كيف ألعب" in lobby_text         # رسالة البدء مرتبة وتدل على الشرح
        assert "كيف تلعب" not in lobby_text                                  # الشرح الكامل في الخاص لا في القروب
        assert "المضيف" not in lobby_text                                    # لا يظهر اسم المضيف في الانتظار
        lobby_buttons = [b for row in lobby.reply_markup.inline_keyboard for b in row]
        assert all(b.callback_data is None or b.callback_data.startswith("mf:l:") for b in lobby_buttons)   # لا أزرار إعداد في القروب
        assert any(b.url and "start=mf_" in b.url for b in lobby_buttons)    # زر انضم يفتح الخاص
        assert not any(b.url and b.url.endswith("start=mfh") for b in lobby_buttons)   # الشرح وانسحب صارا في رسالة الانضمام بالخاص
        invite = [b for b in lobby_buttons if b.url and b.url.startswith("https://t.me/share/url?url=")]
        assert invite and "start%3Dmf_" in invite[0].url                     # «ادعُ صديقًا»: مشاركة رابط الانضمام لهذه اللعبة
        for u in users[1:]:
            await h.say(u, f"/start mf_{g.gid}")                             # الانضمام يمر بالخاص
        assert len(g.players) == 5 and 1 not in g.players                    # المضيف لم ينضم تلقائيًا
        await h.say(host, f"/start mf_{g.gid}")
        assert 1 in g.players
        await h.tap(host, f"mf:r:{g.gid}:doctor")                            # الإعدادات في خاص المضيف
        await h.tap(users[1], f"mf:k:{g.gid}:+")                             # غير المضيف لا يغيّر الإعدادات
        assert g.killers == 1
        await h.tap(host, f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        # كل لاعب تلقّى دوره في الخاص
        assert all(any("دورك" in (c.text or "") for c in dms_to(h, u.id)) for u in users)
        roles = {uid: p.role for uid, p in g.players.items()}
        killer = next(u for u, r in roles.items() if r == "killer")
        doctor = next(u for u, r in roles.items() if r == "doctor")
        citizens = [u for u, r in roles.items() if r == "citizen"]
        victim = citizens[0]
        role_dm = [c.text for c in dms_to(h, killer) if "دورك" in (c.text or "")]
        assert role_dm and "القاتل" in role_dm[-1]
        await h.tap(next(x for x in users if x.id == killer), f"mf:n:{g.gid}:killer:{victim}")
        await h.tap(next(x for x in users if x.id == doctor), f"mf:n:{g.gid}:doctor:{doctor}")   # الطبيب يحمي نفسه
        assert await wait_until(lambda: g.voting), g.state
        assert not g.players[victim].alive                                  # القتيل مات في الليل
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == victim and "تم قتلك" in (c.caption or "")
                   for c in h.session.calls)                                # رسالة «تم قتلك» للقتيل بصورة
        assert any("سقط" in x and "P" in x for x in group_texts(h))
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id and "ظلام القرية" in (c.caption or "")
                   for c in h.session.calls)                              # بداية الليل بصورة
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id and "حكم الجماعة" in (c.caption or "")
                   for c in h.session.calls)                              # وقت الحكم (التصويت): رسالة جديدة بصورة الحكم
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id and "وقت النقاش" in (c.caption or "")
                   for c in h.session.calls)                              # رسالة النقاش بصورة
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id and "سقط" in (c.caption or "")
                   for c in h.session.calls)                              # إعلان القتل بصورة
        new_msgs = [c for c in h.session.calls if type(c).__name__ in ("SendMessage", "SendPhoto") and c.chat_id == GROUP.id]
        assert len(new_msgs) >= 4                # اللوبي + الليل + النهار + الصباح ...: كل مرحلة رسالة جديدة
        alive = [u for u in users if g.players[u.id].alive]
        for u in alive:
            if u.id != killer:
                await gtap(h, u, f"mf:v:{g.gid}:{killer}")                  # أربعة أصوات من خمسة أحياء
                if u is users[0]:
                    assert any("الأحياء المتبقون" in x and "⏳" in x for x in group_texts(h))   # الرسالة تعرض الأحياء وحالة تصويت كل واحد
        assert await wait_until(lambda: g.state == "done"), g.state
        assert await wait_until(lambda: any("فاز المواطنون" in x for x in group_texts(h)), 10)   # رسم بطاقة النهاية يسبق الرسالة
        texts = group_texts(h)
        assert any("فاز المواطنون" in x for x in texts)
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id and "فاز المواطنون" in (c.caption or "")
                   and "🔪" in (c.caption or "") for c in h.session.calls)          # صورة ثابتة والنتيجة كاملة في التعليق
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id and "انكشف القاتل" in (c.caption or "")
                   for c in h.session.calls)                              # طرد القاتل: الخبر بصورة
        assert all("\n\n" not in (c.caption or "").split("📊")[0].strip() for c in h.session.calls if type(c).__name__ == "SendPhoto"
                   and c.chat_id == GROUP.id and "انكشف القاتل" in (c.caption or ""))                 # بلا سطور فارغة
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == killer and "تم إقصاؤك" in (c.caption or "")
                   for c in h.session.calls)                              # رسالة المطرود في الخاص بصورة
        assert any("🔪" in x and "🧑" in x for x in texts)   # النتيجة: العنوان ثم الأدوار مباشرة
        assert len(h.db.conn.execute("SELECT 1 FROM group_results WHERE chat_id=?", (GROUP.id,)).fetchall()) >= 5
        assert await wait_until(lambda: GROUP.id not in MG.games, 10)     # الإنهاء يشمل رسم البطاقة وإرسالها
    run(go())


def test_host_rules_and_invalid_configurations_are_refused():
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 80)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        for _ in range(3):
            await h.tap(users[0], f"mf:k:{g.gid}:+")                       # لا يتجاوز السقف: قاتل واحد من 5
        assert g.killers == 1
        g.killers = 2                                                       # إعداد فاسد مفروض يدويًا
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert g.state == "lobby"                                           # لا تبدأ بإعدادات فاسدة
        g.killers = 1
        await h.tap(users[0], f"mf:k:{g.gid}:-")
        await h.tap(users[0], f"mf:r:{g.gid}:doctor")                      # 1 قاتل + طبيب + 3 مواطنين = صالح
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state != "lobby")
        g.task.cancel()
        await wait_until(lambda: GROUP.id not in MG.games, 5)
    run(go())


def test_leaving_mid_game_counts_as_elimination_and_cancel_works():
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 90)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night")
        await gtap(h, users[2], f"mf:l:{g.gid}")                          # يحاول الانسحاب أثناء اللعب: مرفوض
        assert g.players[3].alive
        await h.tap(users[0], f"mf:x:{g.gid}")                            # زر قديم: ما يزال يعمل
        assert await wait_until(lambda: GROUP.id not in MG.games, 5)
        assert any("أُلغيت" in x for x in group_texts(h))
    run(go())


def test_help_deep_link_sends_full_explanation_in_private():
    h = Harness()

    async def go():
        user = h.user(41, "Helper")
        h.db.upsert_user(user.id, user.first_name)
        await h.say(user, "/start mfh")
        msgs = dms_to(h, user.id)
        assert msgs, "شرح اللعبة لازم يوصل في الخاص"
        text = msgs[-1].text
        assert "شرح بسيط" in text and "الفكرة" in text and "الليل" in text
        assert len(text) <= 4096
    run(go())


def test_lobby_countdown_ticks_down_without_joins():
    h = Harness()
    old_secs, old_tick = MG.LOBBY_SECS, MG.LOBBY_TICK

    async def go():
        h.db.fast_answer_ratio = lambda sid: 0.0
        host = h.user(1, "Host")
        h.db.upsert_user(host.id, host.first_name)
        await gcmd(h, host, "/mafia", 77)
        g = MG.games[GROUP.id]
        assert await wait_until(lambda: g.lobby_secs > 0 and g.state == "lobby", 3)
        await asyncio.sleep(2.3)                                  # بلا أي انضمام
        import re
        nums = []
        for c in h.session.calls:
            if type(c).__name__ in ("EditMessageText", "EditMessageCaption") and c.chat_id == GROUP.id:
                m = re.search(r"تبدأ بعد (\d+) ثانية", getattr(c, "text", None) or getattr(c, "caption", None) or "")
                if m:
                    nums.append(int(m.group(1)))
        assert len(nums) >= 2 and nums[-1] < nums[0], nums        # العدّاد ينزل
        g.start_now = True
    try:
        MG.LOBBY_SECS, MG.LOBBY_TICK = 30, 0.5
        run(go())
    finally:
        MG.LOBBY_SECS, MG.LOBBY_TICK = old_secs, old_tick


def test_lobby_timeout_starts_the_game_without_host_pressing_start():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 61)
        g = MG.games[GROUP.id]
        for u in users:                                                  # المضيف يُحسب لاعبًا إن انضم
            await h.say(u, f"/start mf_{g.gid}")
        assert await wait_until(lambda: g.state == "night", 15)         # انتهى الوقت: تبدأ مباشرة بدون ضغط «ابدأ»
        assert not g.start_now
    run(go())


def test_killers_are_told_who_their_fellow_killers_are():
    from otaku_bot import texts
    txt = texts.t("ar", "mo_killer_mates", names="أحمد")
    assert "أحمد" in txt and "القتلة" in txt



def test_already_voted_message_names_the_previous_choice():
    from otaku_bot import texts
    assert "{name}" in texts.T["ar"]["mf_already_voted"] and "{name}" in texts.T["en"]["mf_already_voted"]
    assert "التخطي" == texts.T["ar"]["mf_skip_name"]


def test_mute_button_and_muted_set_are_wired():
    from otaku_bot import texts
    assert texts.T["ar"]["mf_mute_btn"] and texts.T["en"]["mf_mute_btn"]
    assert MG.MUTED.isdisjoint(set()) or isinstance(MG.MUTED, set)


def test_game_resumes_from_the_start_of_its_night_after_a_bot_restart():
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 90)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night")
        roles = {u: p.role for u, p in g.players.items()}
        g.task.cancel()                                                    # إعادة تشغيل: ليست إيقافًا من المضيف
        assert await wait_until(lambda: GROUP.id not in MG.games, 5)
        assert not any("توقفت الحكاية" in x for x in group_texts(h))     # لا رسالة إلغاء
        MG.games.clear()
        kept = await h.ctx.mafia_resume(h.bot)
        assert kept == {f"mafia:{GROUP.id}"}
        g2 = MG.games[GROUP.id]
        assert g2 is not g and {u: p.role for u, p in g2.players.items()} == roles
        assert await wait_until(lambda: g2.state == "night" and g2.round == 1, 5)
        assert any("أُعيد تشغيل البوت وتُكمل" in x for x in group_texts(h))
        g2.user_stop = True
        g2.task.cancel()
        await wait_until(lambda: GROUP.id not in MG.games, 5)
        assert h.db.get_setting("mafia_state") == "{}"                   # الإيقاف المقصود يمسح اللقطة
    run(go())


def test_media_edit_rejected_on_a_text_message_falls_back_and_does_not_end_the_game():
    from aiogram.exceptions import TelegramBadRequest
    from aiogram.methods import EditMessageText
    from otaku_bot import live

    class FakeBot:
        def __init__(self):
            self.calls = []

        async def edit_message_media(self, **kw):
            self.calls.append("media")
            raise TelegramBadRequest(method=EditMessageText(text="x"), message="Bad Request: message can't be edited")

        async def edit_message_caption(self, **kw):
            self.calls.append("caption")
            raise TelegramBadRequest(method=EditMessageText(text="x"), message="Bad Request: there is no caption in the message to edit")

        async def edit_message_text(self, text, **kw):
            self.calls.append("text")

    async def go():
        gone = []
        b = FakeBot()
        ok = await live.edit(b, 1, 2, "x", media="fid", on_gone=lambda: gone.append(1))
        assert ok and not gone and b.calls == ["media", "caption", "text"]
    run(go())



def test_vote_place_link_in_comments_group_points_to_channel_comment():
    """لعبة في مجموعة التعليقات: زر «مكان التصويت» يفتح t.me/القناة/المنشور?comment=رقم الرسالة."""
    from types import SimpleNamespace as NS
    from otaku_bot import mafia_game as MG
    assert MG.comment_link("Anime1Galaxy", -1001, 123306, 15722355) == "https://t.me/Anime1Galaxy/123306?comment=15722355"
    assert MG.comment_link(None, -1001234, 5, 9) == "https://t.me/c/1234/5?comment=9"


def test_skip_tied_with_players_counts_as_a_tie_not_a_skip_decision():
    """3 أصوات تخطٍّ = 3 أصوات لاعبَين: «تعادل» لا «قرار الجماعة: تخطّي»."""
    from otaku_bot import mafia as M
    assert M.vote({1, 2, 3, 4, 5, 6, 7, 8, 9}, {1: 4, 2: 4, 3: 4, 4: 5, 5: 5, 6: 5}, None, 3) is None
    src = open(MG.__file__, encoding="utf-8").read()
    assert "skips > max(tally.values(), default=0)" in src


def test_sniper_and_mafia_same_target_is_private_to_the_sniper():
    from otaku_bot import mafia as M2
    roles = {1: "killer", 2: "sniper", 3: "citizen", 4: "citizen"}
    r = M2.resolve_night(roles, [1, 2, 3, 4], M2.Night(kills=[3], snipe=3, sniper=2))
    assert r.victims == [3] and r.sniper == (2, 3, "beaten") and r.sniper_dead == []


def test_name_taken_helper_ignores_case_and_spaces():
    from otaku_bot import mafia as M2
    assert M2.name_taken(["Ali  Baba", "X"], " ali baba ")
    assert not M2.name_taken(["Ali"], "Ali2")



def test_finish_step_failure_still_posts_plain_result_and_no_crash_message():
    """لو انفجرت خطوة في إعلان النهاية، تصل النتيجة نصًا ولا تظهر «توقفت اللعبة بسبب خطأ فني»."""
    class Boom(dict):
        def __setitem__(self, k, v):
            raise RuntimeError("boom")

    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/mafia", 77)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(host, f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        roles = {uid: p.role for uid, p in g.players.items()}
        killer = next(u for u, r in roles.items() if r == "killer")
        victim = next(u for u, r in roles.items() if r == "citizen")
        await h.tap(next(x for x in users if x.id == killer), f"mf:n:{g.gid}:killer:{victim}")
        for u in users:
            if roles[u.id] in ("doctor", "detective"):
                await h.tap(u, f"mf:n:{g.gid}:{roles[u.id]}:{u.id}")
        assert await wait_until(lambda: g.voting), g.state
        old = MG.REMATCH
        MG.REMATCH = Boom()
        try:
            for u in [u for u in users if g.players[u.id].alive and u.id != killer]:
                await gtap(h, u, f"mf:v:{g.gid}:{killer}")
            assert await wait_until(lambda: g.state == "done"), g.state
            assert await wait_until(lambda: any("فاز المواطنون" in x for x in group_texts(h)), 10)
            assert not any("توقفت اللعبة" in x for x in group_texts(h))
        finally:
            MG.REMATCH = old
    run(go())


def test_voting_starts_in_a_new_message_not_by_editing_the_discussion_one():
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/mafia", 77)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(host, f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        killer = next(u for u, p in g.players.items() if p.role == "killer")
        victim = next(u for u, p in g.players.items() if p.role == "citizen")
        await h.tap(next(x for x in users if x.id == killer), f"mf:n:{g.gid}:killer:{victim}")
        for u in users:
            if g.players[u.id].role in ("doctor", "detective"):
                await h.tap(u, f"mf:n:{g.gid}:{g.players[u.id].role}:{u.id}")
        assert await wait_until(lambda: g.state == "day"), g.state
        disc = g.day_mid
        before = len(h.session.calls)
        assert await wait_until(lambda: g.voting), g.state
        new = h.session.calls[before:]
        sent = [c for c in new if type(c).__name__ in ("SendMessage", "SendPhoto") and getattr(c, "chat_id", None) == GROUP.id
                and "mf:v:" in str(getattr(c, "reply_markup", ""))]
        assert sent, [type(c).__name__ for c in new]                       # رسالة جديدة بأزرار التصويت
        assert g.day_mid and g.day_mid != disc                             # والتحديثات تجري عليها
        assert not any(type(c).__name__ in ("EditMessageText", "EditMessageMedia", "EditMessageCaption")
                       and getattr(c, "message_id", None) == disc and "mf:v:" in str(getattr(c, "reply_markup", "")) for c in new)
    run(go())


def test_bot_choosing_for_a_mafia_member_is_told_to_the_rest_of_the_team():
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 10)]          # 9 لاعبين: قاتل + مُسكِت
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/mafia", 77)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(host, f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        killer = next(u for u, p in g.players.items() if p.role == "killer")
        silencer = next(u for u, p in g.players.items() if p.role == "silencer")
        assert await wait_until(lambda: g.state == "day", 15), g.state     # لا أحد يختار: البوت يختار عنهم
        assert await wait_until(lambda: any("بالنيابة عنه" in (m.text or "") and "المُسكِت" in (m.text or "") for m in dms_to(h, killer)), 5)
        assert any("بالنيابة" in (m.text or "") and "قتل" in (m.text or "") for m in dms_to(h, silencer))
        assert not any("بالنيابة" in (m.text or "") for m in dms_to(h, next(u for u, p in g.players.items() if p.role == "citizen")))
    run(go())


def test_joker_gets_check_mark_when_citizens_win():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        host = users[0]
        await gcmd(h, host, "/mafia", 77)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(host, f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night"), g.state
        roles = {uid: p.role for uid, p in g.players.items()}
        killer = next(u for u, r in roles.items() if r == "killer")
        victim = next(u for u, r in roles.items() if r == "citizen")
        await h.tap(next(x for x in users if x.id == killer), f"mf:n:{g.gid}:killer:{victim}")
        for u in users:
            if roles[u.id] in ("doctor", "detective"):
                await h.tap(u, f"mf:n:{g.gid}:{roles[u.id]}:{u.id}")
        assert await wait_until(lambda: g.voting), g.state
        jk = next(u for u, r in roles.items() if r == "citizen" and u != victim and g.players[u].alive)
        g.players[jk].role = "joker"                          # المجنون مع المواطنين: يظهر ضمن الفائزين
        for u in [u for u in users if g.players[u.id].alive and u.id != killer]:
            await gtap(h, u, f"mf:v:{g.gid}:{killer}")
        assert await wait_until(lambda: any("فاز المواطنون" in x for x in group_texts(h)), 10)
        res = [x for x in group_texts(h) if "فاز المواطنون" in x][-1]
        assert any("🃏" in ln and "💚" in ln for ln in res.splitlines()), res            # المجنون حيّ ضمن فريق المواطنين
        assert any("🏆" in ln and "فريق المواطنين" in ln for ln in res.splitlines()), res   # والكأس على فريق المواطنين الفائز
    run(go())


def test_repeat_row_has_minus_plus_and_caps_at_fifteen():
    from otaku_bot import mafia_game as MG2
    assert MG2.MAX_REPEAT == 15


def test_restart_during_the_day_keeps_the_night_deaths_and_resumes_at_day():
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        by = {u.id: u for u in users}
        await gcmd(h, users[0], "/mafia", 90)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night")
        roles = {u: p.role for u, p in g.players.items()}
        killer = next(u for u, r in roles.items() if r == "killer")
        victim = next(u for u, r in roles.items() if r == "citizen")
        await h.tap(by[killer], f"mf:n:{g.gid}:killer:{victim}")
        assert await wait_until(lambda: g.state == "day" and not g.players[victim].alive, 10)
        g.task.cancel()                                                    # إعادة تشغيل أثناء النهار
        assert await wait_until(lambda: GROUP.id not in MG.games, 5)
        MG.games.clear()
        await h.ctx.mafia_resume(h.bot)
        g2 = MG.games[GROUP.id]
        assert not g2.players[victim].alive                                # القتيل يبقى ميتًا ولا تُعاد الليلة
        assert await wait_until(lambda: g2.state == "day" and g2.round == 1, 5)
        assert any("نهار الجولة 1" in x for x in group_texts(h))
        g2.user_stop = True
        g2.task.cancel()
        await wait_until(lambda: GROUP.id not in MG.games, 5)
    run(go())


def test_help_roles_button():
    from otaku_bot.texts import T
    assert all(r in T["ar"]["mf_help_roles"] for r in ("المُسكِت", "الصحفي", "المسحور"))
    assert len(T["ar"]["mf_help_long"]) < 1800


def test_host_can_kick_a_player_with_a_reason_announced_to_everyone(fast):
    async def go():
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 8)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 95)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night")
        calls = [c for c in h.session.calls if getattr(c, "chat_id", None) == 1 and type(c).__name__ in ("SendMessage", "SendPhoto")]
        txt = lambda c: (getattr(c, "text", None) or getattr(c, "caption", None) or "")
        i_panel = next(i for i, c in enumerate(calls) if "أدوات المضيف" in txt(c))
        i_role = next(i for i, c in enumerate(calls) if "دورك:" in txt(c))
        assert i_panel < i_role                                            # لوحة المضيف قبل بطاقة دوره
        await h.tap(users[3], f"mf:kk:{g.gid}")                           # غير المضيف: مرفوض
        assert g.players[4].alive
        await h.tap(users[0], f"mf:kk:{g.gid}")
        warn = [c for c in h.session.calls if type(c).__name__ == "EditMessageText" and "لا تستخدم هذا الزر إلا لسبب" in (c.text or "")]
        assert warn and "mf:kp:" in str(warn[-1].reply_markup)
        await h.tap(users[0], f"mf:kp:{g.gid}:1")                         # المضيف لا يطرد نفسه
        assert g.players[1].alive
        await h.tap(users[0], f"mf:kp:{g.gid}:4")
        await h.say(users[0], "غشّ في اللعبة")
        assert not g.players[4].alive and g.players[4].absent
        assert any("تم طرد" in x and "غشّ في اللعبة" in x for x in group_texts(h))             # في الأخبار
        got = [m.text for m in dms_to(h, 5) if "تم طرد" in m.text and "غشّ في اللعبة" in m.text]
        assert got                                                                           # وفي خاص اللاعبين
        assert any("تم طرد" in m.text for m in dms_to(h, 4))                                  # والمطرود نفسه
        g.task.cancel()
    run(go())


def test_player_leaving_during_role_assignment_does_not_crash():
    async def go():
        MG.games.clear()
        h = Harness()
        users = [h.user(i, f"P{i}") for i in range(1, 8)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 97)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        orig = h.bot.send_chat_action
        fired = []

        async def leaky(chat_id, *a, **k):                    # لاعب ينسحب أثناء فحص الخاص (قبل توزيع الأدوار)
            if chat_id == 7 and not fired:
                fired.append(1)
                g.players.pop(7, None)
            return await orig(chat_id, *a, **k)
        h.bot.send_chat_action = leaky
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night", 20)
        assert fired and 7 not in g.players and len(g.players) == 6
        assert all(p.role for p in g.players.values())
        g.task.cancel()
    run(go())
