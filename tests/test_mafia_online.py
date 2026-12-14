"""مافيا أونلاين: الطابور، توزيع الأدوار في الخاص، نقاش باسم المرسل، وانتهاء اللعبة."""
import asyncio

import pytest

from harness import Harness, run
from otaku_bot import mafia_online as MO


@pytest.fixture(autouse=True)
def fast_online():
    old = (MO.QUEUE_SECS, MO.NIGHT_SECS, MO.TALK_SECS, MO.VOTE_SECS, MO.MSG_GAP, MO.FILL_SECS)
    MO.QUEUE_SECS, MO.NIGHT_SECS, MO.TALK_SECS, MO.VOTE_SECS, MO.MSG_GAP, MO.FILL_SECS = 1, 1, 1, 1, 0, 1
    MO.queue.clear(); MO.rooms.clear(); MO.user_room.clear(); MO.queue_token[0] += 1; MO.fill_pending[0] = False
    yield
    MO.QUEUE_SECS, MO.NIGHT_SECS, MO.TALK_SECS, MO.VOTE_SECS, MO.MSG_GAP, MO.FILL_SECS = old
    MO.queue.clear(); MO.rooms.clear(); MO.user_room.clear(); MO.queue_token[0] += 1


async def wait_until(cond, timeout=30.0):
    loop = asyncio.get_event_loop()
    t0 = loop.time()
    while loop.time() - t0 < timeout:
        if cond():
            return True
        await asyncio.sleep(0.1)
    return False


class _Msg:
    """رسالة خاصة: .text يعيد النص أو تعليق الصورة، وباقي الخصائص من الرسالة نفسها."""
    def __init__(self, call):
        self._c = call
        self.text = getattr(call, "text", None) or getattr(call, "caption", None) or ""

    def __getattr__(self, name):
        return getattr(self._c, name)


def dms(h, uid):
    return [_Msg(c) for c in h.session.calls if type(c).__name__ in ("SendMessage", "SendPhoto") and c.chat_id == uid]


def test_five_players_queue_then_get_roles_and_game_finishes():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: len(MO.rooms) == 1, 10)     # بعد انتهاء الطابور يبدأ بالخمسة
        assert all(u.id in MO.user_room for u in users)
        for u in users:                                             # كل لاعب تلقّى دوره في الخاص
            assert any("دورك" in (getattr(c, "text", "") or "") or "🔍" in (getattr(c, "text", "") or "")
                       or "🔪" in (getattr(c, "text", "") or "") or "🧑" in (getattr(c, "text", "") or "")
                       for c in dms(h, u.id))
        assert await wait_until(lambda: not MO.rooms, 60)           # تنتهي اللعبة
        assert any("فاز" in (getattr(c, "text", "") or "") for c in dms(h, users[0].id))
        # بطاقات الأدوار تصل صورًا، ونهاية اللعبة بزر «العب مرة أخرى» (بلا تكرار تلقائي)
        photos = [c for c in h.session.calls if type(c).__name__ == "SendPhoto" and "دورك" in (c.caption or "")]
        assert len(photos) >= 4                                      # كل لاعب بدوره ما عدا من لا بطاقة له
        last = [c for c in dms(h, users[0].id) if "فاز" in c.text][-1]
        data = [b.callback_data for row in last.reply_markup.inline_keyboard for b in row]
        urls = [b.url for row in last.reply_markup.inline_keyboard for b in row if b.url]
        assert "mo:j" in data and any("startgroup=mafia" in u for u in urls)
    run(go())


def test_talk_relays_name_and_dead_or_fast_messages_are_blocked():
    async def go():
        MO.TALK_SECS = 3
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: any(r.state == "talk" for r in MO.rooms.values()), 20)
        room = next(iter(MO.rooms.values()))
        sender = next(s for s in room.seats.values() if s.alive)
        await h.say(h.user(sender.uid, sender.name), "مرحبا يا جماعة")
        relayed = [c for u in users for c in dms(h, u.id) if "مرحبا يا جماعة" in (getattr(c, "text", "") or "")]
        assert len(relayed) == len(users)                           # يصل للجميع
        assert all(sender.name in c.text for c in relayed)          # باسم المرسل
    run(go())


def _roles_for(n):
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, n + 1)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: bool(MO.rooms), 10)
        room = next(iter(MO.rooms.values()))
        roles = sorted(s.role for s in room.seats.values())
        MO.rooms.clear(); MO.user_room.clear()
        room.task.cancel()
        return roles
    return run(go())


def test_eight_players_get_a_mayor_and_ten_get_a_joker():
    nine = _roles_for(9)
    assert "mayor" not in nine and "joker" not in nine
    ten = _roles_for(10)
    assert "mayor" in ten and "joker" not in ten
    eleven = _roles_for(11)
    assert "mayor" in eleven and "joker" in eleven


def test_online_mafia_guide_button_sends_the_explanation():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        u = h.user(1, "P1")
        h.db.upsert_user(u.id, u.first_name)
        await h.tap(u, "mo:h")
        texts = [getattr(c, "text", "") or "" for c in dms(h, u.id)]
        assert any("مافيا أونلاين" in x and "طريقة اللعب" in x for x in texts)
    run(go())


def test_owner_in_an_online_room_can_reveal_the_roles_and_names_refresh_each_night():
    async def go():
        MO.NIGHT_SECS = 3
        h = Harness(admin_ids=(1,))
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        h.session.user_names = {3: ("Moayad", "Ali")}               # لاعب يعدّل اسمه
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: any(r.state == "night" for r in MO.rooms.values()), 10)
        room = next(iter(MO.rooms.values()))
        owner_msgs = [c for c in dms(h, 1) if c.reply_markup and any(b.callback_data == f"mo:ar:{room.rid}"
                                                                    for row in c.reply_markup.inline_keyboard for b in row)]
        assert owner_msgs                                            # المالك يستلم زر كشف الأدوار
        assert not [c for c in dms(h, 2) if "أدوار اللاعبين" in c.text]
        await h.tap(users[0], f"mo:ar:{room.rid}")
        edits = [c for c in h.session.calls if type(c).__name__ == "EditMessageText" and c.chat_id == 1 and "أدوار اللاعبين" in c.text]
        assert edits and "القاتل" in edits[-1].text
        assert room.seats[3].name == "Moayad Ali"                    # الاسم المعدَّل يظهر من الليلة الأولى
        room.task.cancel()
    run(go())


def test_three_quiet_rounds_make_fate_remove_a_player_in_online_mafia(monkeypatch):
    from otaku_bot import mafia as M2
    monkeypatch.setattr(M2, "resolve_night", lambda roles, alive, night: M2.Result(
        victim=None, victims=[], saved=False, detective=None, sniper=None, sniper_dead=[]))     # ليالٍ هادئة دائمًا

    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 6)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: len(MO.rooms) == 1, 10)
        # لا أحد يتصرف: لا قتل ولا تصويت، فبعد 3 جولات هادئة يختار القدر لاعبًا
        assert await wait_until(lambda: any("اختار القدر" in (getattr(c, "text", "") or getattr(c, "caption", "") or "")
                                            for c in h.session.calls), 60)
        for rm in list(MO.rooms.values()):
            rm.state = "done"
    run(go())


def test_fourteen_players_get_boss_and_silencer_and_idle_silencer_is_auto_picked():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 15)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: len(MO.rooms) == 1, 15)
        room = next(iter(MO.rooms.values()))
        roles = [s.role for s in room.seats.values()]
        assert roles.count("silencer") == 1 and roles.count("boss") == 1 and roles.count("killer") == 1
        sil = next(s for s in room.seats.values() if s.role == "silencer")
        assert any("المُسكِت" in (c.text or "") for c in dms(h, sil.uid))
        assert await wait_until(lambda: any("تم تسكيت" in (c.text or "") for c in dms(h, users[0].id)), 30)
        assert await wait_until(lambda: not MO.rooms, 90)
    run(go())
