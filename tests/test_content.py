"""سلامة المحتوى بعد المضاعفة: عدد، بنية، عدم تكرار، وأمان قائمة الأنمي."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from merge_new import check_question, norm  # noqa: E402


def test_questions_doubled_valid_and_unique():
    qs = json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))
    assert len(qs) >= 1000
    assert not [q for q in qs if q["category"] == "music" or (q["category"] != "anime" and any(w in q["q"] for w in ("أخرج", "مخرج", "موسيق")))]   # لا موسيقى ولا مخرجين (صعبة)
    assert len({q["id"] for q in qs}) == len(qs)
    assert len({norm(q["q"]) for q in qs}) == len(qs) and len({norm(q["q_en"]) for q in qs}) == len(qs)
    for q in qs:
        if q["id"] > 670:
            assert check_question(q) is None, (q["id"], check_question(q))
        assert len(q["options"]) == 4 and 0 <= q["answer"] < 4 and q["q_en"] and len(q["options_en"]) == 4
    levels = {}
    for q in qs:
        levels[round(q["base_difficulty"])] = levels.get(round(q["base_difficulty"]), 0) + 1
    assert all(levels.get(i, 0) >= 60 for i in range(1, 11)), levels      # كل مستوى فيه مخزون كافي


def test_games_and_anime_lists_grew_and_stay_safe():
    g = json.loads((ROOT / "data" / "games.json").read_text(encoding="utf-8"))
    assert len(g["tf"]) >= 85 and len(g["anime"]) >= 55 and len(g["chars"]) >= 50 and len(g["quotes"]) >= 40
    years = [y for _, y in g["anime"]]
    assert len(g["anime"]) == len({n.lower() for n, _ in g["anime"]}) and all(1950 <= y <= 2026 for y in years)
    anime = json.loads((ROOT / "data" / "anime.json").read_text(encoding="utf-8"))
    assert len(anime) >= 115 and len({a["key"] for a in anime}) == len(anime)
    banned = ("steins", "champloo", "dororo", "yu yu hakusho", "konosuba", "berserk", "chainsaw", "evangelion", "tokyo ghoul",
              "naruto", "one piece", "bleach", "dragon ball", "fairy tail", "sword art")
    assert not [x["en"] for x in anime if any(b in x["en"].lower() for b in banned)]
    for x in anime:
        assert not any(w in (x["en"] + x["syn_en"]).lower() for w in ("ecchi", "hentai", "harem", "erotic"))


def test_arabic_quiz_banner_uses_the_ready_made_image():
    import asyncio
    from otaku_bot import live
    live._BANNER.clear()
    data = asyncio.run(live.banner("ar", "quiz"))
    assert data == (ROOT / "assets" / "banners" / "quiz_ar.jpg").read_bytes()          # صورة اختبار الأوتاكو العربية
    assert asyncio.run(live.banner("en", "quiz")) != data                              # الإنجليزية والباقي كما هي


def test_arabic_mafia_banner_uses_the_ready_made_image():
    import asyncio
    from otaku_bot import live
    live._BANNER.clear()
    assert asyncio.run(live.banner("ar", "mafia")) == (ROOT / "assets" / "banners" / "mafia_ar.jpg").read_bytes()
    assert asyncio.run(live.banner("en", "mafia")) != (ROOT / "assets" / "banners" / "mafia_ar.jpg").read_bytes()


def test_player_names_are_direction_isolated_inside_sentences():
    from otaku_bot.html_util import esc_name
    s = esc_name("Moayad <b>")
    assert s == "⁨Moayad &lt;b&gt;⁩"          # معزول الاتجاه ومهروب HTML


def _same_picture(data: bytes, asset_name: str) -> bool:
    """اللافتات الكبيرة تُصغَّر إلى 1280 عرضًا (حد تليجرام): نتحقق أنها نفس الصورة بنفس النسبة وبحجم أخف."""
    import io
    from PIL import Image
    src = ROOT / "assets" / "banners" / asset_name
    a, b = Image.open(src), Image.open(io.BytesIO(data))
    return b.width <= 1280 and abs(a.width / a.height - b.width / b.height) < 0.01 and len(data) <= src.stat().st_size


def test_arabic_quote_banner_uses_the_ready_made_image():
    import asyncio
    from otaku_bot import live
    live._BANNER.clear()
    assert _same_picture(asyncio.run(live.banner("ar", "quote")), "quote_ar.jpg")
    assert _same_picture(asyncio.run(live.banner("en", "quote")), "quote_en.jpg")


def test_more_character_and_anime_names_have_arabic():
    from otaku_bot.names import loc
    assert loc("Jiraiya", "ar") == "جيرايا (Jiraiya)"
    assert loc("Kenpachi Zaraki", "ar") == "كينباتشي زاراكي (Kenpachi Zaraki)"
    assert loc("Zom 100", "ar") == "زوم 100 (Zom 100)"
    assert loc("Jiraiya", "en") == "Jiraiya"                                   # الإنجليزية لا تتغير
    from otaku_bot.spy_game import cname
    assert cname({"en": "L", "cat": "anime"}, "ar") == "إل (L)"


def test_arabic_spy_banner_uses_the_ready_made_image():
    import asyncio
    from otaku_bot import live
    live._BANNER.clear()
    img = (ROOT / "assets" / "banners" / "spy_ar.jpg").read_bytes()
    assert asyncio.run(live.banner("ar", "spy")) == img
    assert asyncio.run(live.banner("en", "spy")) != img


def test_arabic_sudden_banner_uses_the_ready_made_image():
    import asyncio
    from otaku_bot import live
    live._BANNER.clear()
    ar = asyncio.run(live.banner("ar", "sudden"))
    assert _same_picture(ar, "sudden_ar.jpg")
    assert asyncio.run(live.banner("en", "sudden")) != ar
