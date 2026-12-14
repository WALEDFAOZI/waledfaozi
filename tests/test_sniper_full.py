"""القناص: سيناريوهات مباشرة (مجموعة، أونلاين) + فوضى على ألعاب من 10 لاعبين فأكثر، في المجموعة والقناة والأونلاين."""
import asyncio
import datetime as dt
import os

import pytest
from aiogram.types import CallbackQuery, Chat, Message, Update

from chaos import Chaos, ErrorCatcher
from harness import Harness, run
from otaku_bot import mafia_game as MG
from otaku_bot import mafia_online as MO
from test_mafia_game import GROUP, dms_to, gcmd, gtap, group_texts, wait_until  # noqa: F401
from test_mafia_post import CH, DISC  # noqa: F401

SEEDS = range(8) if os.getenv("CHAOS") else range(2)


@pytest.fixture(autouse=True)
def fast_all():
    old = (MG.LOBBY_SECS, MG.NIGHT_SECS, MG.DAY_SECS, MG.DISCUSS_SECS, MG.EDIT_GAP, MG.COOLDOWN_SECS, MG.MAX_ROUNDS)
    MG.LOBBY_SECS, MG.NIGHT_SECS, MG.DAY_SECS, MG.DISCUSS_SECS, MG.EDIT_GAP, MG.COOLDOWN_SECS = 3, 8, 3, 1, 0.1, 0
    mold = (MO.QUEUE_SECS, MO.NIGHT_SECS, MO.TALK_SECS, MO.VOTE_SECS, MO.MSG_GAP, MO.FILL_SECS)
    MO.QUEUE_SECS, MO.NIGHT_SECS, MO.TALK_SECS, MO.VOTE_SECS, MO.MSG_GAP, MO.FILL_SECS = 1, 6, 1, 1, 0, 1
    MG.games.clear(); MG.cooldown.clear()
    MG.JOKER_SECS = 2
    MO.queue.clear(); MO.rooms.clear(); MO.user_room.clear(); MO.queue_token[0] += 1; MO.fill_pending[0] = False
    yield
    MG.LOBBY_SECS, MG.NIGHT_SECS, MG.DAY_SECS, MG.DISCUSS_SECS, MG.EDIT_GAP, MG.COOLDOWN_SECS, MG.MAX_ROUNDS = old
    MO.QUEUE_SECS, MO.NIGHT_SECS, MO.TALK_SECS, MO.VOTE_SECS, MO.MSG_GAP, MO.FILL_SECS = mold
    MG.JOKER_SECS = 60
    for g in list(MG.games.values()):
        if g.task and not g.task.done():
            g.task.cancel()
    MG.games.clear(); MO.rooms.clear(); MO.user_room.clear(); MO.queue.clear(); MO.queue_token[0] += 1


async def start_group_game(h, n=12):
    users = [h.user(i, f"P{i}") for i in range(1, n + 1)]
    for u in users:
        h.db.upsert_user(u.id, u.first_name)
    await gcmd(h, users[0], "/mafia", 11)
    g = MG.games[GROUP.id]
    for u in users:
        await h.say(u, f"/start mf_{g.gid}")
    await gtap(h, users[0], f"mf:s:{g.gid}")
    assert await wait_until(lambda: g.state == "night", 25)
    return g, {u.id: u for u in users}


async def night_taps(h, g, by, shoot, protect=None):
    """القاتل والمحقق والطبيب يتصرفون، والقناص يطلق على shoot (0 = لا يطلق)."""
    kl = next(p for p in g.players.values() if p.role == "killer")
    victim = next(p for p in g.players.values() if p.role == "citizen" and p.uid != shoot)
    await h.tap(by[kl.uid], f"mf:n:{g.gid}:killer:{victim.uid}")
    for p in g.players.values():
        if p.role == "detective":
            other = next(q for q in g.players.values() if q.uid != p.uid)
            await h.tap(by[p.uid], f"mf:n:{g.gid}:detective:{other.uid}")
        if p.role == "doctor":
            tgt = protect if protect else next(q.uid for q in g.players.values() if q.role == "citizen" and q.uid not in (shoot, victim.uid))
            await h.tap(by[p.uid], f"mf:n:{g.gid}:doctor:{tgt}")
        if p.role == "sniper":
            await h.tap(by[p.uid], f"mf:n:{g.gid}:sniper:{shoot}")
            if shoot:
                await h.tap(by[p.uid], f"mf:nc:{g.gid}:sniper:{shoot}")      # تأكيد الطلقة


def test_group_sniper_hits_citizen_both_die_and_news_hides_the_shooter():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        g, by = await start_group_game(h)
        sn = next(p for p in g.players.values() if p.role == "sniper")
        cit = next(p for p in g.players.values() if p.role == "citizen")
        await night_taps(h, g, by, cit.uid)
        assert await wait_until(lambda: not g.players[cit.uid].alive, 20)
        assert not g.players[sn.uid].alive and g.ammo == 1
        assert await wait_until(lambda: any("رصاصة طائشة" in x for x in group_texts(h)), 10)
        assert all(sn.name not in x for x in group_texts(h) if "رصاصة طائشة" in x)   # اسم القناص لا يُذكر علنًا
        assert any("أصبت مواطنًا" in c.text for c in dms_to(h, sn.uid))
    run(go())


def test_group_doctor_protects_the_target_from_the_sniper_and_news_says_so():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        g, by = await start_group_game(h)
        cit = next(p for p in g.players.values() if p.role == "citizen")
        await night_taps(h, g, by, cit.uid, protect=cit.uid)
        assert await wait_until(lambda: g.ammo == 1, 20)
        assert await wait_until(lambda: any("حماه من رصاصة القناص" in x for x in group_texts(h)), 10)
        assert g.players[cit.uid].alive and any(p.role == "sniper" and p.alive for p in g.players.values())
    run(go())


def test_group_sniper_skip_keeps_both_bullets_and_hit_on_mafia_keeps_sniper_alive():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        g, by = await start_group_game(h)
        await night_taps(h, g, by, 0)                               # لا أطلق
        assert await wait_until(lambda: g.state in ("day", "done") or g.round >= 1 and g.voting, 20)
        assert g.ammo == 2
        for gg in [g]:
            gg.task.cancel()
    run(go())


def test_group_sniper_hitting_mafia_continues():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        g, by = await start_group_game(h)
        sn = next(p for p in g.players.values() if p.role == "sniper")
        kl = next(p for p in g.players.values() if p.role == "killer")
        await night_taps(h, g, by, kl.uid)
        assert await wait_until(lambda: not g.players[kl.uid].alive, 20)
        assert g.players[sn.uid].alive and g.ammo == 1
        assert await wait_until(lambda: any("أصابت الهدف" in x for x in group_texts(h)), 10)
    run(go())


def test_online_room_of_twelve_has_a_sniper_who_can_shoot():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 13)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        for u in users:
            await h.tap(u, "mo:j")
        assert await wait_until(lambda: len(MO.rooms) == 1, 15)
        room = next(iter(MO.rooms.values()))
        sn = next(s for s in room.seats.values() if s.role == "sniper")
        kl = next(s for s in room.seats.values() if s.role == "killer")
        assert await wait_until(lambda: room.state == "night" and room.round >= 1, 10)
        by = {u.id: u for u in users}
        other = next(x for x in room.seats.values() if x.role == "citizen")
        await h.tap(by[kl.uid], f"mo:n:{room.rid}:killer:{other.uid}")       # القاتل لا يصيب القناص في هذا الاختبار
        for d in (x for x in room.seats.values() if x.role == "doctor"):      # الطبيب لا يحمي القاتل (حتى لا تضيع الرصاصة)
            await h.tap(by[d.uid], f"mo:n:{room.rid}:doctor:{other.uid}")
        await h.tap(by[sn.uid], f"mo:n:{room.rid}:sniper:{kl.uid}")
        assert await wait_until(lambda: not room.seats[kl.uid].alive, 15)
        assert room.seats[sn.uid].alive and room.ammo == 1
        assert await wait_until(lambda: any("أصابت الهدف" in c.text for c in [m for u in users for m in dms_to(h, u.id)]), 10)
    run(go())


@pytest.mark.parametrize("seed", SEEDS)
def test_chaos_group_mafia_with_twelve_players_including_sniper(seed):
    async def go():
        with ErrorCatcher() as ec:
            h = Harness()
            users = [h.user(i, f"P{i}") for i in range(1, 13)]
            for u in users:
                h.db.upsert_user(u.id, u.first_name)
            MG.NIGHT_SECS, MG.DAY_SECS, MG.MAX_ROUNDS = 1.5, 1.5, 4
            ch = Chaos(h, users, GROUP, seed)
            await ch.say(users[0], "/mafia")
            g = MG.games[GROUP.id]
            for u in users:
                await h.say(u, f"/start mf_{g.gid}")
            await ch.tap(GROUP.id, f"mf:s:{g.gid}", users[0])
            end = asyncio.get_event_loop().time() + 45
            while GROUP.id in MG.games and asyncio.get_event_loop().time() < end:
                await ch.step()
                await asyncio.sleep(0.02)
            gg = MG.games.get(GROUP.id)
            assert await wait_until(lambda: GROUP.id not in MG.games or MG.games[GROUP.id].state in ("done", "lobby"), 20), \
                f"علقت state={gg and gg.state} round={gg and gg.round} alive={gg and sum(p.alive for p in gg.players.values())} voting={gg and gg.voting} task={gg and gg.task} ammo={gg and gg.ammo}"
            assert not ec.errors, ec.errors[:3]
    run(go())


@pytest.mark.parametrize("seed", SEEDS)
def test_chaos_channel_mafia_with_comments_and_twelve_players(seed):
    async def go():
        with ErrorCatcher() as ec:
            h = Harness()
            owner = h.user(5, "Owner")
            h.db.upsert_user(5, "Owner")
            h.db.link_channel(CH.id, 5, "قناتي")
            users = [h.user(i, f"P{i}") for i in range(21, 33)]
            for u in users:
                h.db.upsert_user(u.id, u.first_name)
            MG.NIGHT_SECS, MG.DAY_SECS, MG.MAX_ROUNDS = 1.5, 1.5, 4
            h.uid += 1
            await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=CallbackQuery(
                id="cp", from_user=owner, chat_instance="p", data=f"mf:cp:{CH.id}",
                message=Message(message_id=1, date=dt.datetime.now(), chat=Chat(id=5, type="private"), text="."))))
            await h.say(owner, "https://t.me/c/1001/77?comment=15678255")
            g = MG.games[CH.id]
            for u in users:
                await h.say(u, f"/start mf_{g.gid}")
            ch = Chaos(h, users + [owner], CH, seed)
            await ch.tap(5, f"mf:s:{g.gid}", owner)
            end = asyncio.get_event_loop().time() + 45
            while CH.id in MG.games and asyncio.get_event_loop().time() < end:
                await ch.step()
                await asyncio.sleep(0.02)
            gg = MG.games.get(CH.id)
            assert await wait_until(lambda: CH.id not in MG.games or MG.games[CH.id].state in ("done", "lobby"), 20), \
                f"علقت state={gg and gg.state} round={gg and gg.round} players={gg and len(gg.players)} alive={gg and sum(p.alive for p in gg.players.values())} voting={gg and gg.voting} task={gg and gg.task}"
            assert not ec.errors, ec.errors[:3]
    run(go())


@pytest.mark.parametrize("seed", SEEDS)
def test_chaos_online_mafia_room_of_eleven(seed):
    async def go():
        with ErrorCatcher() as ec:
            h = Harness()
            users = [h.user(i, f"P{i}") for i in range(41, 52)]
            for u in users:
                h.db.upsert_user(u.id, u.first_name)
            for u in users:
                await h.tap(u, "mo:j")
            assert await wait_until(lambda: len(MO.rooms) == 1, 15)
            ch = Chaos(h, users, Chat(id=-9999, type="supergroup", title="x"), seed)
            end = asyncio.get_event_loop().time() + 50
            while MO.rooms and asyncio.get_event_loop().time() < end:
                ch.harvest()
                u = ch.rng.choice(users)
                cands = [(c, d) for c, d in ch.cands if c > 0 and d.startswith("mo:")]
                if cands and ch.rng.random() < 0.9:
                    chat, data = ch.rng.choice(cands)
                    await ch.tap(chat, data, next((x for x in users if x.id == chat), u))
                else:
                    await ch.say(u, ch.rng.choice(["مرحبا", "مين المافيا", "1"]), in_group=False)
                await asyncio.sleep(0.02)
            assert await wait_until(lambda: not MO.rooms, 25), "غرفة أونلاين علقت"
            assert not ec.errors, ec.errors[:3]
    run(go())


def test_doctor_gets_a_private_message_when_the_protection_succeeds():
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        g, by = await start_group_game(h)
        cit = next(p for p in g.players.values() if p.role == "citizen")
        doc = next(p for p in g.players.values() if p.role == "doctor")
        await night_taps(h, g, by, cit.uid, protect=cit.uid)
        assert await wait_until(lambda: any("نجحت مهمتك" in c.text for c in dms_to(h, doc.uid)), 20)
    run(go())
