import asyncio

from harness import run
from otaku_bot import owner_view


def test_render_splits_teams_and_counts():
    ents = [("killer", "K", True), ("citizen", "A", False), ("doctor", "D", True), ("silencer", "S", False)]
    txt = owner_view.render("ar", ents)
    assert "العدد: <b>4</b>" in txt and "أحياء: <b>2</b>" in txt and "أموات: <b>2</b>" in txt
    town, mafia = txt.split("فريق المافيا")
    assert "فريق المواطنين" in town and "(1/2 حيّ)" in town and "D" in town and "A" in town and "K" not in town
    assert "(1/2 حيّ)" in mafia and "K" in mafia and "S" in mafia
    assert town.index("D") < town.index("A")                     # الأحياء قبل الأموات


def test_watch_edits_when_someone_dies():
    async def go():
        owner_view.INTERVAL = 0.05
        state = [("killer", "K", True), ("citizen", "A", True)]
        edits = []

        class Bot:
            async def edit_message_text(self, text, **kw):
                edits.append(text)
        fin = [False]
        w = owner_view.Watch(Bot(), lambda: list(state), lambda: fin[0], "mf:ar:1")
        w.add(1, 2, "ar", owner_view.render("ar", state))
        await asyncio.sleep(0.2)
        assert not edits                                          # لا تغيير: لا تعديل
        state[1] = ("citizen", "A", False)
        await asyncio.sleep(0.2)
        assert edits and "أموات: <b>1</b>" in edits[-1]
        fin[0] = True
        await asyncio.sleep(0.2)
        assert w.task.done()
    run(go())


def test_team_reveal_splits_teams_marks_alive_dead_and_winner():
    ents = [("killer", "K", True), ("citizen", "A", False), ("boss", "B", True), ("joker", "J", True), ("doctor", "D", False)]
    txt = owner_view.team_reveal("ar", ents, "mafia")
    lines = txt.splitlines()
    assert "عدد اللاعبين: <b>5</b>" in lines[0] and "أحياء: <b>3</b>" in lines[0] and "أموات: <b>2</b>" in lines[0]
    town_i = next(i for i, x in enumerate(lines) if "فريق المواطنين" in x)
    mafia_i = next(i for i, x in enumerate(lines) if "فريق المافيا" in x)
    assert "(3) — 💚 1 · ☠️ 2" in lines[town_i] and "🏆" not in lines[town_i]
    assert lines[mafia_i].startswith("🏆 ") and "(2) — 💚 2 · ☠️ 0" in lines[mafia_i]
    town = lines[town_i + 1:mafia_i]
    assert town[0].startswith("💚") and "J" in town[0] and all(x.startswith("☠️") for x in town[1:3])   # الأحياء أولًا
    assert all(x.startswith("💚") for x in lines[mafia_i + 1:])
    solo = owner_view.team_reveal("ar", ents, "solo")
    assert solo.count("🏆") == 1 and "🃏 المجنون — \u2068J\u2069 🏆" in solo
    draw = owner_view.team_reveal("ar", ents, None)
    assert "🏆" not in draw
