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


def test_team_reveal_splits_teams_and_shows_player_count():
    ents = [("killer", "K", True), ("citizen", "A", False), ("boss", "B", True), ("joker", "J", False)]
    txt = owner_view.team_reveal("ar", ents)
    assert "عدد اللاعبين: <b>4</b>" in txt
    town, mafia = txt.split("فريق المافيا")
    assert "فريق المواطنين</b> (2)" in town and "A" in town and "J" in town and "K" not in town
    assert "(2)" in mafia and "K" in mafia and "B" in mafia and "✅" in mafia and "❌" in town
