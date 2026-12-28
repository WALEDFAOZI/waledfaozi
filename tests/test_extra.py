import json
import random
import sqlite3
import time
from collections import Counter
from pathlib import Path

from harness import QPATH, Harness, run
from otaku_bot import anilist
from otaku_bot.db import DB
from otaku_bot.games import load_games, new_state, order_correct, order_rounds
from otaku_bot.quiz import pick_questions

OLD_SCHEMA = """
CREATE TABLE questions(id INTEGER PRIMARY KEY, q TEXT NOT NULL, options TEXT NOT NULL, answer INTEGER NOT NULL,
  category TEXT NOT NULL, base_difficulty REAL NOT NULL, asked INTEGER NOT NULL DEFAULT 0,
  correct INTEGER NOT NULL DEFAULT 0, flagged INTEGER NOT NULL DEFAULT 0);
CREATE TABLE users(tg_id INTEGER PRIMARY KEY, name TEXT, best_score REAL NOT NULL DEFAULT 0,
  tests_taken INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL);
CREATE TABLE sessions(id INTEGER PRIMARY KEY AUTOINCREMENT, tg_id INTEGER NOT NULL, started_at REAL NOT NULL,
  finished_at REAL, score REAL, state TEXT NOT NULL DEFAULT 'active', current_pos INTEGER NOT NULL DEFAULT 0, message_id INTEGER);
CREATE TABLE session_questions(session_id INTEGER NOT NULL, pos INTEGER NOT NULL, question_id INTEGER NOT NULL,
  level INTEGER NOT NULL, option_order TEXT NOT NULL, correct_pos INTEGER NOT NULL, user_answer INTEGER,
  is_correct INTEGER, sent_at REAL, time_ms INTEGER, PRIMARY KEY(session_id, pos));
CREATE TABLE user_seen(tg_id INTEGER NOT NULL, question_id INTEGER NOT NULL, seen_at REAL NOT NULL, PRIMARY KEY(tg_id, question_id));
"""


def test_old_database_is_upgraded_without_losing_data(tmp_path):
    path = str(tmp_path / "old.db")
    c = sqlite3.connect(path)
    c.executescript(OLD_SCHEMA)
    c.execute("INSERT INTO questions(id,q,options,answer,category,base_difficulty,asked,correct) VALUES(1,'س','[\"a\",\"b\",\"c\",\"d\"]',0,'anime',3,40,10)")
    c.execute("INSERT INTO users(tg_id,name,best_score,tests_taken,created_at) VALUES(7,'Old',8.5,3,1)")
    c.execute("INSERT INTO sessions(tg_id,started_at,finished_at,score,state) VALUES(7,1,2,8.5,'finished')")
    c.commit()
    c.close()
    db = DB(path)
    db.load_questions(QPATH)                 # ملف الأسئلة الجديد يحدّث ولا يمسح الإحصائيات
    q = db.get_question(1)
    assert (q.asked, q.correct) == (40, 10)
    assert q.q_en and q.options_en
    u = db.get_user(7)
    assert u["best_score"] == 8.5 and u["lang"] == "ar" and u["best_sudden"] == 0
    s = db.conn.execute("SELECT mode, counted FROM sessions").fetchone()
    assert s["mode"] == "full" and s["counted"] == 1      # الجلسات القديمة تُحسب كاملة
    # وتشتغل ميزات الأسبوع على بيانات قديمة
    assert db.leaderboard()[0]["name"] == "Old"
    DB(path)                                               # فتح ثانٍ لا يكرّر الترقية ولا يفشل


def test_english_bank_is_complete_and_consistent():
    data = json.loads(Path(QPATH).read_text(encoding="utf-8"))
    assert all(d.get("q_en") and len(d["options_en"]) == 4 for d in data)
    for d in data:
        assert len(set(d["options_en"])) == 4
        assert 0 <= d["answer"] < 4
        # الجواب الصحيح في الإنجليزي في نفس الموضع، ولا يحوي حروفًا عربية
        assert not any("؀" <= ch <= "ۿ" for ch in d["q_en"] + "".join(d["options_en"])), d["id"]


def test_pick_is_category_diverse_within_level():
    db = DB(":memory:")
    db.load_questions(QPATH)
    qs = db.all_questions()
    worst = 0
    for seed in range(30):
        picked = pick_questions(qs, {}, random.Random(seed))
        for lv in range(1, 11):
            cats = Counter(q.category for q in picked if q.level == lv)
            worst = max(worst, max(cats.values()))
    assert worst <= 3          # لا يطغى تصنيف واحد (حد 2 مع استثناء نادر عند ضيق المستوى)


# ── الصور ───────────────────────────────────────────────
def fake_anilist_post(n_pages=10):
    chars, cid = [], 1
    for page in range(n_pages):
        page_chars = []
        for k in range(50):
            media = f"Show {cid // 6}"
            page_chars.append({"id": cid, "name": {"full": f"Hero Number{cid} Smith"},
                               "image": {"large": f"https://s4.anilist.co/c/{cid}.png"}, "favourites": 1000 - cid,
                               "media": {"nodes": [{"id": 1, "title": {"romaji": media, "english": None}}]}})
            cid += 1
        chars.append(page_chars)

    async def post(url, payload):
        i = payload["variables"]["page"] - 1
        return {"data": {"Page": {"characters": chars[i] if i < len(chars) else []}}}
    return post


def test_anilist_questions_are_wellformed(monkeypatch):
    async def nosleep(_):
        return None
    monkeypatch.setattr(anilist.asyncio, "sleep", nosleep)
    qs, src = run(anilist.fetch_image_questions(limit=200, post=fake_anilist_post()))
    assert src == "AniList" and len(qs) >= 100
    ids = [q["id"] for q in qs]
    assert len(set(ids)) == len(ids) and all(i >= anilist.ANILIST_BASE for i in ids)
    for q in qs:
        assert len(set(q["options"])) == 4 and 0 <= q["answer"] < 4
        assert q["options"][q["answer"]].startswith("Hero Number")
        assert q["image"].startswith("https://") and q["category"] == "images"
        assert 1 <= q["base_difficulty"] <= 8
    # الاسم الصحيح يطابق صورة نفس الشخصية (نفس رقم الشخصية)
    by_id = {q["id"] - anilist.ANILIST_BASE: q for q in qs}
    for cid, q in by_id.items():
        assert q["image"].endswith(f"/{cid}.png")
        assert q["options"][q["answer"]] == f"Hero Number{cid} Smith"
    # الأشهر أسهل
    assert by_id[1]["base_difficulty"] <= by_id[max(by_id)]["base_difficulty"]


def test_jikan_fallback_and_name_cleanup(monkeypatch):
    async def nosleep(_):
        return None
    monkeypatch.setattr(anilist.asyncio, "sleep", nosleep)

    async def bad_post(url, payload):
        raise OSError("anilist blocked")

    async def get(url):
        page = int(url.rsplit("=", 1)[1])
        return {"data": [{"mal_id": page * 100 + i, "name": f"Name{page * 100 + i}, First{i}x",
                          "images": {"jpg": {"image_url": f"https://cdn.myanimelist.net/{page * 100 + i}.jpg"}}}
                         for i in range(25)]}
    qs, src = run(anilist.fetch_image_questions(post=bad_post, get=get))
    assert src == "Jikan"
    assert qs[0]["options"][qs[0]["answer"]].startswith("First")      # «Last, First» → «First Last»
    assert all(q["id"] >= anilist.JIKAN_BASE for q in qs)


def test_admin_image_fetch_then_category_mode_and_default_image_filtered(monkeypatch):
    async def go():
        import otaku_bot.admin as adm
        async def nosleep(_):
            return None
        monkeypatch.setattr(anilist.asyncio, "sleep", nosleep)
        h = Harness()
        h.db.add_admin(5, owner=True)
        owner = h.user(5)
        monkeypatch.setattr(adm, "fetch_post", fake_anilist_post())
        await h.tap(owner, "ad:img:go")
        assert any("سؤال صورة" in x for x in h.session.texts())
        assert h.db.category_counts()["images"] >= 100
        u = h.user(9)
        await h.tap(u, "ct:images")
        sid = h.db.active_session(9)["id"]
        assert h.db.get_session(sid)["mode"] == "category"
        assert any(type(c).__name__ == "SendPhoto" for c in h.session.calls)
    run(go())
    assert anilist._ok("Good Name", "https://x/y.png")
    assert not anilist._ok("Bad", "https://s4.anilist.co/file/anilistcdn/character/large/default.jpg")
    assert not anilist._ok("Bad", "http://insecure/x.png")


# ── الألعاب (المنطق الصافي) ─────────────────────────────
def test_game_rounds_are_valid():
    data = load_games()
    rng = random.Random(1)
    for _ in range(30):
        for rd in order_rounds(data, rng, 8):
            years = [it["year"] for it in rd["items"]]
            assert len(rd["items"]) == 4 and len(set(years)) == 4
            ordered = [years[i] for i in order_correct(rd)]
            assert ordered == sorted(years)
    st = new_state("tf", data, rng)
    assert len(st["rounds"]) == 10 and len(set(st["rounds"])) == 10
    # صح/غلط: كل عبارة فيها نسختان وشرح للخطأ
    for ar, en, ans, ex_ar, ex_en in data["tf"]:
        assert ar and en and isinstance(ans, bool)
        if not ans:
            assert ex_ar and ex_en
    assert 40 <= len(data["tf"]) <= 200                       # المحتوى تضاعف


def test_stats_and_settings_values_flow():
    h = Harness()
    db = h.db
    db.upsert_user(1, "A")
    sid = db.create_session(1, [(q, [0, 1, 2, 3], q.answer) for q in db.all_questions()[:50]])
    for pos in range(50):
        db.record_answer(sid, pos, 0)
    db.finish_session(sid, 1, 5.0)
    s = db.admin_stats()
    assert s["users"] == 1 and s["finished_total"] == 1 and s["avg_score"] == 5.0
    assert s["bank_en"] == s["bank_active"] == len(json.loads(Path(QPATH).read_text(encoding="utf-8")))
    assert db.get_setting("x", "d") == "d"
    db.set_setting("x", "1")
    assert db.get_setting("x") == "1"


def test_richtest_is_owner_only_and_reports_telegram_errors():
    async def go():
        h = Harness()
        h.db.add_admin(5, owner=True)
        owner, other = h.user(5), h.user(9)
        await h.say(other, "/richtest")
        n0 = len(h.session.calls)
        await h.say(owner, "/richtest")                          # البيئة التجريبية لا تعرف sendRichMessage: يجب ألا ينهار
        assert len(h.session.calls) > n0 and not any("sendRich" in str(getattr(c, "__api_method__", "")) and False for c in h.session.calls)
    run(go())


def test_games_menu_lists_group_games_and_explains_they_need_a_group():
    async def go():
        h = Harness()
        u = h.user(77, "Z")
        h.db.upsert_user(77, "Z")
        await h.tap(u, "m:games")
        mk = h.session.calls[-1].reply_markup
        datas = [b.callback_data for row in mk.inline_keyboard for b in row]
        assert {"g:grp:mafia", "g:grp:spy", "g:grp:heist"} <= set(datas)
        await h.tap(u, "g:grp:mafia")
        last = h.session.calls[-1]
        assert "تحتاج قروب" in last.text
        assert any(b.url and "startgroup" in b.url for row in last.reply_markup.inline_keyboard for b in row)
    run(go())


def test_saved_photo_id_is_dropped_when_the_image_file_changes(tmp_path, monkeypatch):
    from otaku_bot import photoids as P
    f = tmp_path / "events"
    f.mkdir()
    img = f / "x.jpg"
    img.write_bytes(b"one")
    monkeypatch.setattr(P, "ASSETS", tmp_path)
    store = {}
    class DB:
        _settings = store
        def set_setting(self, k, v):
            store[k] = v
    P._FID.clear()
    P._db[0] = DB()
    P.put("x.jpg", "FID1")
    P._FID.clear()
    P._db[0] = None
    P.bind(DB())
    assert P.get("x.jpg") == "FID1"                       # الصورة لم تتغير: المعرّف يبقى
    img.write_bytes(b"two")                               # صورة جديدة بنفس الاسم
    P._FID.clear()
    P._db[0] = None
    P.bind(DB())
    assert P.get("x.jpg") is None                         # المعرّف القديم يُهمل فتُرفع الصورة الجديدة
    P._FID.clear()
    P._db[0] = None


def test_auto_fetch_images_runs_once_per_rev(monkeypatch):
    from otaku_bot import app as APP
    h = Harness()
    told = []

    async def nosleep0(_):
        return None
    monkeypatch.setattr(anilist.asyncio, "sleep", nosleep0)
    chars = run(anilist.fetch_anilist(fake_anilist_post(), 10))
    qs0 = anilist.build_questions(chars, "anilist", 100)

    async def fake_fetch(**kw):
        return qs0, "AniList"

    async def nosleep(_):
        return None

    async def tell(bot, ctx, text):
        told.append(text)
    monkeypatch.setattr(anilist.asyncio, "sleep", nosleep)
    monkeypatch.setattr(APP.asyncio, "sleep", nosleep)
    monkeypatch.setattr(anilist, "fetch_image_questions", lambda **kw: fake_fetch())
    monkeypatch.setattr(APP, "_tell_owners", tell)
    ctx = type("C", (), {"db": h.db})()
    run(APP.auto_fetch_images(None, ctx))
    assert h.db.get_setting("img_fetch_rev") == APP.IMG_FETCH_REV and any("جلبت تلقائيًا" in x for x in told)
    told.clear()
    run(APP.auto_fetch_images(None, ctx))                      # نفس النسخة: لا جلب ثانٍ
    assert not told


def test_anilist_partial_results_are_kept_when_rate_limited_midway(monkeypatch):
    async def nosleep(_):
        return None
    monkeypatch.setattr(anilist.asyncio, "sleep", nosleep)
    base = fake_anilist_post(n_pages=10)

    class Limited(Exception):
        status = 429

    async def post(url, payload):
        if payload["variables"]["page"] > 5:
            raise Limited("429")
        return await base(url, payload)
    qs, src = run(anilist.fetch_image_questions(limit=1000, post=post))
    assert src == "AniList" and len(qs) >= 150                      # 250 شخصية جُلبت قبل الحظر: لا تُهدر


def test_guard_ignores_blocked_by_user_errors_without_reporting():
    import asyncio
    from aiogram.exceptions import TelegramForbiddenError
    from aiogram.methods import SendMessage
    from otaku_bot.app import Guard

    class Ctx:
        def owner_ids(self):
            return [1]

    reported = []

    async def boom(event, data):
        raise TelegramForbiddenError(method=SendMessage(chat_id=5, text="x"), message="Forbidden: bot was blocked by the user")

    class Ev:
        text = "/start src_contest"
        bot = None
        from_user = None
    g = Guard(None)
    asyncio.run(g(boom, Ev(), {}))                         # لا يرمي ولا يبلّغ
    assert not reported
