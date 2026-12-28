"""الأدوار في اللعبة الفعلية: المحقق (النتيجة + منع تكرار الشخص)."""
import asyncio
import datetime as dt

from aiogram.types import Chat, Message, MessageEntity, Update

from harness import Harness, run
from otaku_bot import mafia as M
from otaku_bot import mafia_game as MG
from test_mafia_game import dms_to, fast, wait_until  # noqa: F401  (fixture + helper)

GROUP = Chat(id=-2601, type="supergroup", title="أدوار")


async def gcmd(h, user, text, mid):
    h.uid += 1
    ents = [MessageEntity(type="bot_command", offset=0, length=len(text.split()[0]))]
    m = Message(message_id=mid, date=dt.datetime.now(), chat=GROUP, from_user=user, text=text, entities=ents)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))


def dms(h, uid):
    return [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == uid]


def group_texts(h):
    return [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls
            if type(c).__name__ in ("SendMessage", "SendPhoto", "EditMessageText", "EditMessageCaption", "EditMessageMedia")
            and c.chat_id == GROUP.id]


def alerts(h):
    return [c for c in h.session.calls if type(c).__name__ == "AnswerCallbackQuery" and getattr(c, "show_alert", False)]


def test_detective_gets_the_result_and_cannot_repeat_the_same_person_in_the_next_cycle():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 8)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 91)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 1, ["detective"]
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 20)
        by = {u.id: u for u in users}
        det = next(p for p in g.players.values() if p.role == "detective")
        others = [p for p in g.players.values() if p.alive and p.uid != det.uid and p.role != "killer"]
        target = others[0]
        # القاتل يضرب مواطناً غير المحقق، عشان المحقق يبقى حيّاً للليلة التالية
        killer = next(p for p in g.players.values() if p.role == "killer")
        victim = next(p for p in g.players.values() if p.alive and p.role == "citizen" and p.uid != det.uid)
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{victim.uid}")
        await h.tap(by[det.uid], f"mf:n:{g.gid}:detective:{target.uid}")
        assert not [c.text for c in dms(h, det.uid) if "🔍 النتيجة" in (c.text or "")]     # لا نتيجة قبل الصباح
        # ينتهي الليل: النتيجة تصل في الصباح، وفي الليلة التالية ما يقدر يحقق مع نفس الشخص
        assert await wait_until(lambda: g.state == "night" and g.round == 2, 25)
        result = [(getattr(c, "text", None) or getattr(c, "caption", None) or "") for c in h.session.calls
                  if type(c).__name__ in ("SendMessage", "SendPhoto") and c.chat_id == det.uid
                  and target.name in ((getattr(c, "text", None) or getattr(c, "caption", None)) or "")
                  and "🔍 النتيجة" in ((getattr(c, "text", None) or getattr(c, "caption", None)) or "")]
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == det.uid and "🔍 النتيجة" in (c.caption or "")
                   for c in h.session.calls)                              # نتيجة التحقيق (مواطن أو مافيا): تصل بصورة
        expected_team = "المافيا" if g.players[target.uid].role == "killer" else "المواطنون"
        assert result and any(expected_team in (x or "") for x in result)
        n_alerts = len(alerts(h))
        await h.tap(by[det.uid], f"mf:n:{g.gid}:detective:{target.uid}")
        new = alerts(h)[n_alerts:]
        assert new and "حققت مع هذا الشخص قبل" in new[-1].text
    run(go())


def test_joker_voted_out_reveals_and_only_he_takes_someone_with_him():
    from aiogram.types import CallbackQuery

    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 12)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 92)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 25)
        by = {u.id: u for u in users}
        joker = next(p for p in g.players.values() if p.role == "joker")
        # القاتل يضرب مواطناً (لا المجنون)، عشان المجنون يبقى حيّاً للتصويت
        killer = next(p for p in g.players.values() if p.role == "killer")
        safe = next(p for p in g.players.values() if p.alive and p.role == "citizen")
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{safe.uid}")
        assert await wait_until(lambda: g.voting, 25)
        for p in g.players.values():                       # الكل يصوّت على المجنون
            if p.alive:
                g.votes[p.uid] = joker.uid
        ok = await wait_until(lambda: g.state == "joker", 25)
        assert ok, (g.state, g.round, g.last_out, [(p.name, p.role, p.alive) for p in g.players.values()])
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id and "الضحكة الأخيرة" in (c.caption or "")
                   for c in h.session.calls)                       # رسالة المجنون تأتي بصورته
        # غير المجنون ما يقدر يختار الضحية
        other = next(p for p in g.players.values() if p.alive and p.uid != joker.uid)
        victim = next(p for p in g.players.values() if p.alive and p.uid not in (joker.uid, other.uid) and p.role == "citizen")
        h.uid += 1
        cb = CallbackQuery(id="jk1", from_user=by[other.uid], chat_instance="g", data=f"mf:jk:{g.gid}:{victim.uid}",
                           message=Message(message_id=601, date=dt.datetime.now(), chat=GROUP, text="."))
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))
        assert g.joker_pick is None
        # المجنون يسحب الضحية
        h.uid += 1
        cb2 = CallbackQuery(id="jk2", from_user=by[joker.uid], chat_instance="g", data=f"mf:jk:{g.gid}:{victim.uid}",
                            message=Message(message_id=602, date=dt.datetime.now(), chat=GROUP, text="."))
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb2))
        assert g.joker_pick is None                                # أول ضغطة: تأكيد في الخاص فقط
        assert any("متأكد أنك تبي تسحب" in (c.text or "") for c in dms_to(h, joker.uid))
        await h.tap(by[joker.uid], f"mf:jc:{g.gid}:{victim.uid}")   # يؤكد في الخاص
        assert await wait_until(lambda: g.joker_pick == victim.uid, 10)
        assert await wait_until(lambda: g.players[victim.uid].alive is False, 5)   # الضحية تموت بعد أن تستيقظ دالة المجنون
        assert g.players[joker.uid].alive is False                 # المجنون طُرد بالتصويت
        took = [x for x in group_texts(h) if "لن يخرج وحده" in x]
        assert "\nسحب معه\n" in took[-1] and "\nإلى الظلام!" in took[-1]          # اسم المجنون والضحية كل منهما في سطر مستقل
        assert any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id and "لن يخرج وحده" in (c.caption or "")
                   for c in h.session.calls)                       # سحب مواطن: الرسالة بصورة
        assert took and "لم يكن من المافيا" in took[-1] and "دوره يبقى سرًّا" in took[-1]   # الضحية مواطن: يُوضَّح أنه ليس من المافيا ودوره سرّ
    run(go())


def test_first_killer_decides_and_the_others_are_told_and_cannot_pick():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 11)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 93)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 25)
        by = {u.id: u for u in users}
        a = next(p for p in g.players.values() if p.role == "killer")
        b = next(p for p in g.players.values() if p.role == "silencer")          # 9+ لاعبين: قاتل + مُسكِت
        citizens = [p for p in g.players.values() if p.alive and p.role == "citizen"]
        t1, t2 = citizens[0], citizens[1]
        await h.tap(by[a.uid], f"mf:n:{g.gid}:killer:{t1.uid}")          # A يختار أولاً
        assert g.night_picks == {a.uid: t1.uid}
        await h.tap(by[b.uid], f"mf:n:{g.gid}:killer:{t2.uid}")          # المُسكِت لا يقتل ما دام القاتل حيًّا
        assert g.night_picks == {a.uid: t1.uid}
        await h.tap(by[b.uid], f"mf:n:{g.gid}:killer:{t2.uid}")          # B يحاول يختار ثاني
        assert g.night_picks == {a.uid: t1.uid}                          # الأسبقية لـ A
    run(go())


def test_doctor_full_group_game_saves_the_victim_and_morning_says_so():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 9)]   # الطبيب يظهر من 7 لاعبين
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 94)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 1, ["detective", "doctor"]
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 20)
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        doctor = next(p for p in g.players.values() if p.role == "doctor")
        victim = next(p for p in g.players.values() if p.alive and p.role == "citizen")
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{victim.uid}")
        await h.tap(by[doctor.uid], f"mf:n:{g.gid}:doctor:{victim.uid}")
        assert await wait_until(lambda: g.state != "night", 15)
        assert g.players[victim.uid].alive is True                     # الطبيب أنقذه
        assert any("ضربة القاتل ارتدت" in x for x in group_texts(h))  # الصباح يعلن النجاة
    run(go())


def test_long_names_are_shortened_when_many_players_so_the_list_fits():
    assert MG.short_name("اسم قصير", 15) == "اسم قصير"
    long = "𝙼𝚒𝚛𝚘 ୨୧ " + "مستخدم باسم طويل جدا " * 4
    for count, limit in ((8, 40), (11, 26), (15, 20)):
        out = MG.short_name(long, count)
        assert len(out) <= limit and out.endswith("…")
    assert MG.short_name("   ", 15) == "👤"                   # اسم فارغ: لا يترك السطر فاضي


def test_bot_owner_who_starts_a_game_gets_one_message_whose_button_reveals_the_roles():
    async def go():
        MG.games.clear()
        h = Harness(admin_ids=(1,))
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 95)
        g = MG.games[GROUP.id]
        for u in users[1:]:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night", 20)
        msgs = [c for c in dms(h, 1) if c.reply_markup and any(
            b.callback_data == f"mf:ar:{g.gid}" for row in c.reply_markup.inline_keyboard for b in row)]
        assert len(msgs) == 1                                 # رسالة واحدة بزر، بلا قائمة مكشوفة
        assert not [c for c in dms(h, 1) if "القاتل" in (c.text or "") and "—" in (c.text or "")]
        assert not [c for c in dms(h, 2) if "أدوار اللاعبين" in (c.text or "")]     # غيره لا
        n = len(dms(h, 1))
        await h.tap(users[0], f"mf:ar:{g.gid}")
        edits = [c for c in h.session.calls if type(c).__name__ == "EditMessageText" and c.chat_id == 1
                 and "القاتل" in (c.text or "")]
        assert edits and all(p.name in edits[-1].text for p in g.players.values())
        assert len(dms(h, 1)) == n                            # لا رسائل جديدة
    run(go())


def test_doctor_save_is_announced_with_a_photo():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 9)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 96)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 1, ["detective", "doctor"]
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 20)
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        doctor = next(p for p in g.players.values() if p.role == "doctor")
        target = next(p for p in g.players.values() if p.role == "citizen")
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{target.uid}")
        await h.tap(by[doctor.uid], f"mf:n:{g.gid}:doctor:{target.uid}")       # الطبيب يحمي الضحية نفسها
        assert await wait_until(lambda: any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id
                                            and "ضربة القاتل ارتدت" in (c.caption or "") for c in h.session.calls), 20)
        assert g.players[target.uid].alive
        g.task.cancel()
    run(go())


def test_all_skip_vote_means_no_execution_announced_with_a_photo():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 97)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 20)
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        safe = next(p for p in g.players.values() if p.alive and p.role == "citizen")
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{safe.uid}")
        assert await wait_until(lambda: g.voting, 25)
        for p in g.players.values():
            if p.alive:
                g.votes[p.uid] = 0                                  # الكل يتخطى
        assert await wait_until(lambda: any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id
                                            and "لم يُحسم الحكم" in (c.caption or "") for c in h.session.calls), 20)
        g.task.cancel()
    run(go())


def test_players_who_stay_silent_are_announced_with_a_photo():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 98)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 20)
        by = {u.id: u for u in users}
        killer = next(p for p in g.players.values() if p.role == "killer")
        safe = next(p for p in g.players.values() if p.alive and p.role == "citizen")
        await h.tap(by[killer.uid], f"mf:n:{g.gid}:killer:{safe.uid}")
        assert await wait_until(lambda: g.voting, 25)                      # ولا أحد يصوّت
        assert await wait_until(lambda: any(type(c).__name__ == "SendPhoto" and c.chat_id == GROUP.id
                                            and "من بقي صامتًا" in (c.caption or "") for c in h.session.calls), 40)
        g.task.cancel()
    run(go())


def test_role_cards_arrive_as_photos_for_roles_that_have_one():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 9)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 99)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        g.auto, g.killers, g.specials = False, 1, ["detective", "doctor"]
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night", 20)
        killer = next(p for p in g.players.values() if p.role == "killer")
        doctor = next(p for p in g.players.values() if p.role == "doctor")
        citizen = next(p for p in g.players.values() if p.role == "citizen")
        photos = lambda uid: [c for c in h.session.calls if type(c).__name__ == "SendPhoto" and c.chat_id == uid]   # noqa: E731
        assert photos(killer.uid) and "القاتل" in photos(killer.uid)[0].caption                  # بطاقة القاتل
        assert photos(doctor.uid) and "الطبيب" in photos(doctor.uid)[0].caption                  # بطاقة الطبيب
        assert photos(citizen.uid) and "المواطن" in photos(citizen.uid)[0].caption or "مواطن" in photos(citizen.uid)[0].caption   # بطاقة المواطن
        detective = next(p for p in g.players.values() if p.role == "detective")
        assert photos(detective.uid) and "المحقق" in photos(detective.uid)[0].caption            # بطاقة المحقق
        g.task.cancel()
    run(go())


def test_player_name_changes_are_picked_up_at_the_start_of_each_night():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 7)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 100)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        h.session.user_names = {3: ("Moayad", "Ali")}               # اللاعب 3 عدّل اسمه قبل الليلة الأولى
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 20)
        assert g.players[3].name == "Moayad Ali" and g.players[2].name == "P2"   # المعدَّل يتحدث، وغيره كما هو
        g.task.cancel()
    run(go())


def test_mafia_member_message_in_private_reaches_only_mafia_mates():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 11)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 95)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 25)
        by = {u.id: u for u in users}
        k = next(p for p in g.players.values() if p.role == "killer")
        s_ = next(p for p in g.players.values() if p.role == "silencer")
        cit = next(p for p in g.players.values() if p.role == "citizen")
        await h.say(by[k.uid], "نصوت على سارة")
        assert any("🔪 " in (c.text or "") and "</b> : " in (c.text or "") and "نصوت على سارة" in (c.text or "") and k.name in (c.text or "")
                   for c in dms(h, s_.uid))
        assert not any("نصوت على سارة" in (c.text or "") for c in dms(h, cit.uid))
        await h.say(by[cit.uid], "مرحبا")
        assert not any("مرحبا" in (c.text or "") for c in dms(h, s_.uid))
        # تعديل رسالة المافيا يُعدّل نسختها عند الزميل
        edited = h._msg(by[k.uid], "نصوت على علي")
        h.uid += 1
        from aiogram.types import Update as _U
        await h.dp.feed_update(h.bot, _U(update_id=h.uid, edited_message=edited))
        eds = [c for c in h.session.calls if type(c).__name__ == "EditMessageText" and c.chat_id == s_.uid and "نصوت على علي" in (c.text or "")]
        assert eds
        assert not any("نصوت على علي" in (getattr(c, "text", "") or "") for c in h.session.calls if getattr(c, "chat_id", None) == cit.uid)
    run(go())


async def gtap(h, user, data, mid=500):
    from aiogram.types import CallbackQuery
    h.uid += 1
    m = Message(message_id=mid, date=dt.datetime.now(), chat=GROUP, text=".")
    cb = CallbackQuery(id=str(h.uid), from_user=user, chat_instance="g", data=data, message=m)
    await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))


def test_mafia_vote_is_shown_to_the_other_mafia_in_private():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 11)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 96)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 25)
        by = {u.id: u for u in users}
        k = next(p for p in g.players.values() if p.role == "killer")
        s_ = next(p for p in g.players.values() if p.role == "silencer")
        assert await wait_until(lambda: g.state == "day" and g.voting, 25)        # يبدأ التصويت من تلقاء نفسه (الليلة بلا اختيار)
        mafia = [p for p in g.players.values() if M.is_mafia(p.role) and p.alive and p.uid != g.silenced]
        assert len(mafia) >= 1 and len([p for p in g.players.values() if M.is_mafia(p.role) and p.alive]) >= 2
        k = mafia[0]
        s_ = next(p for p in g.players.values() if M.is_mafia(p.role) and p.alive and p.uid != k.uid)
        cits = [p for p in g.players.values() if p.role == "citizen" and p.alive]
        cit, other = cits[0], cits[1]
        await gtap(h, by[k.uid], f"mf:v:{g.gid}:{cit.uid}")
        await asyncio.sleep(0.2)
        got = [c.text for c in dms(h, s_.uid) if "صوّت على" in (c.text or "")]
        assert got and k.name in got[-1] and cit.name in got[-1]
        assert not any("صوّت على" in (c.text or "") for c in dms(h, cit.uid))      # المواطن لا يصله شيء
        await gtap(h, by[k.uid], f"mf:v:{g.gid}:{other.uid}")                      # تغيير الصوت
        await asyncio.sleep(0.2)
        assert any("غيّر صوته" in (c.text or "") and other.name in (c.text or "") for c in dms(h, s_.uid))
        n_before = len([c for c in dms(h, s_.uid) if "من المافيا" in (c.text or "")])
        await gtap(h, by[cit.uid], f"mf:v:{g.gid}:{k.uid}")                        # تصويت مواطن: لا إشعار للمافيا
        await asyncio.sleep(0.2)
        assert len([c for c in dms(h, s_.uid) if "من المافيا" in (c.text or "")]) == n_before
        g.task.cancel()
    run(go())


def test_mafia_private_reply_arrives_as_a_reply_to_the_original_message():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 11)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 97)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 25)
        by = {u.id: u for u in users}
        k = next(p for p in g.players.values() if p.role == "killer")
        s_ = next(p for p in g.players.values() if p.role == "silencer")

        async def send(user, text, mid, reply_mid=None):
            m = h._msg(user, text).model_copy(update={"message_id": mid})
            if reply_mid:
                m = m.model_copy(update={"reply_to_message": Message(message_id=reply_mid, date=dt.datetime.now(), chat=m.chat, from_user=h.user(999, "bot"), text="x")})
            h.uid += 1
            await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))

        await send(by[k.uid], "نبدأ بفلان", 1001)
        copy_id = MG.MAFIA_RELAY[(k.uid, 1001)][1][0][1]                      # نسخة رسالة القاتل عند المُسكِت
        await send(by[s_.uid], "موافق", 2001, reply_mid=copy_id)               # المُسكِت يرد على تلك النسخة
        sends = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == k.uid and "موافق" in (c.text or "")]
        assert sends and sends[-1].reply_parameters is not None and sends[-1].reply_parameters.message_id == 1001   # عند القاتل: رد على رسالته الأصلية
        first = [c for c in h.session.calls if type(c).__name__ == "SendMessage" and c.chat_id == s_.uid and "نبدأ بفلان" in (c.text or "")]
        assert first and first[-1].reply_parameters is None                   # رسالة عادية: بلا رد
        g.task.cancel()
    run(go())


def test_mafia_voice_message_reaches_the_other_mafia_and_citizen_voice_does_not():
    async def go():
        from aiogram.types import Voice
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 11)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 98)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 25)
        by = {u.id: u for u in users}
        k = next(p for p in g.players.values() if p.role == "killer")
        s_ = next(p for p in g.players.values() if p.role == "silencer")
        cit = next(p for p in g.players.values() if p.role == "citizen")

        async def voice(user, mid):
            m = h._msg(user, None).model_copy(update={"message_id": mid, "voice": Voice(file_id="V", file_unique_id="u", duration=3)})
            h.uid += 1
            await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))

        await voice(by[k.uid], 3001)
        copies = [c for c in h.session.calls if type(c).__name__ == "CopyMessage" and c.chat_id == s_.uid and c.message_id == 3001]
        assert copies and copies[0].from_chat_id == k.uid                      # الصوت نُسخ للمُسكِت
        assert any("أرسل" in (c.text or "") and k.name in (c.text or "") for c in dms(h, s_.uid))   # وسطر يوضح المرسل
        await voice(by[cit.uid], 3002)
        assert not [c for c in h.session.calls if type(c).__name__ == "CopyMessage" and c.message_id == 3002]   # مواطن: لا يُنقل
        g.task.cancel()
    run(go())


def test_mafia_reply_delete_removes_copies_at_teammates():
    async def go():
        MG.games.clear()
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(i, f"P{i}") for i in range(1, 11)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[0], "/mafia", 99)
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night" and g.round == 1, 25)
        by = {u.id: u for u in users}
        k = next(p for p in g.players.values() if p.role == "killer")
        s_ = next(p for p in g.players.values() if p.role == "silencer")

        async def send(user, text, mid, reply_mid=None):
            m = h._msg(user, text).model_copy(update={"message_id": mid})
            if reply_mid:
                m = m.model_copy(update={"reply_to_message": Message(message_id=reply_mid, date=dt.datetime.now(), chat=m.chat, from_user=user, text="x")})
            h.uid += 1
            await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))

        await send(by[k.uid], "رسالة بالغلط", 4001)
        copy_id = MG.MAFIA_RELAY[(k.uid, 4001)][1][0][1]
        await asyncio.sleep(2.1)                                              # حد السرعة بين رسالتين
        await send(by[k.uid], "حذف", 4002, reply_mid=4001)
        dels = [c for c in h.session.calls if type(c).__name__ == "DeleteMessage" and c.chat_id == s_.uid and c.message_id == copy_id]
        assert dels                                                           # نسخة المُسكِت حُذفت
        assert (k.uid, 4001) not in MG.MAFIA_RELAY
        g.task.cancel()
    run(go())
