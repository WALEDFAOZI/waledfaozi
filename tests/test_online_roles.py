"""أدوار المافيا الأونلاين: الطبيب ينقذ الضحية، والأسبقية لأول قاتل."""
import asyncio

import pytest

from harness import Harness, run
from otaku_bot import mafia_online as MO
from test_mafia_online import fast_online, wait_until  # noqa: F401  (fixture + helper)


def _room_ready(h, users):
    async def join():
        for u in users:
            await h.tap(u, "mo:j")
    return join


def test_doctor_saves_the_victim_online():
    async def go():
        MO.NIGHT_SECS = 3
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 10)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: len(MO.rooms) == 1, 10)
        room = next(iter(MO.rooms.values()))
        assert await wait_until(lambda: room.state == "night", 10)
        by = {u.id: u for u in users}
        killer = next(s for s in room.seats.values() if s.role == "killer")
        doctor = next(s for s in room.seats.values() if s.role == "doctor")
        victim = next(s for s in room.seats.values() if s.role == "citizen" and s.alive)
        await h.tap(by[killer.uid], f"mo:n:{room.rid}:killer:{victim.uid}")
        await h.tap(by[doctor.uid], f"mo:n:{room.rid}:doctor:{victim.uid}")
        assert await wait_until(lambda: room.state != "night", 15)
        assert room.seats[victim.uid].alive is True              # الطبيب أنقذه
    run(go())


def test_doctor_cannot_protect_the_same_person_twice_online():
    async def go():
        MO.NIGHT_SECS = 2
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 10)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: len(MO.rooms) == 1, 10)
        room = next(iter(MO.rooms.values()))
        assert await wait_until(lambda: room.state == "night", 10)
        by = {u.id: u for u in users}
        doctor = next(s for s in room.seats.values() if s.role == "doctor")
        target = next(s for s in room.seats.values() if s.alive and s.uid != doctor.uid)
        room.last_protect = target.uid                           # حماه الليلة الماضية
        n = len([c for c in h.session.calls if type(c).__name__ == "AnswerCallbackQuery"])
        await h.tap(by[doctor.uid], f"mo:n:{room.rid}:doctor:{target.uid}")
        new = [c for c in h.session.calls if type(c).__name__ == "AnswerCallbackQuery"][n:]
        assert new and new[-1].show_alert and room.night_actions.get("doctor") != target.uid
    run(go())


def test_first_killer_decides_online_and_second_is_refused():
    async def go():
        MO.NIGHT_SECS = 3
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 11)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: len(MO.rooms) == 1, 10)
        room = next(iter(MO.rooms.values()))
        assert await wait_until(lambda: room.state == "night", 10)
        by = {u.id: u for u in users}
        a = next(s for s in room.seats.values() if s.role == "killer")
        b = next(s for s in room.seats.values() if s.role == "silencer")      # 9+ لاعبين: قاتل + مُسكِت
        cits = [s for s in room.seats.values() if s.alive and s.role == "citizen"]
        await h.tap(by[a.uid], f"mo:n:{room.rid}:killer:{cits[0].uid}")
        await h.tap(by[b.uid], f"mo:n:{room.rid}:killer:{cits[1].uid}")
        assert room.night_picks == {a.uid: cits[0].uid}          # الأسبقية لـ A
        told = [c.text for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == b.uid
                and a.name in (c.text or "")]
        assert told
    run(go())


def test_online_mafia_cannot_chat_privately_at_night():
    import inspect
    from otaku_bot import mafia_online
    assert "mf_mafia_say" not in inspect.getsource(mafia_online)          # لا قناة سرية بين المافيا في الأونلاين
