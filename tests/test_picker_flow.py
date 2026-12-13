"""الحساب المميّز: اختياره للفريق/الدور في الخاص يُطبَّق فعلًا عند توزيع الأدوار."""
import pytest

from harness import Harness, run
from otaku_bot import mafia_game as MG
from test_mafia_game import GROUP, fast, gcmd, wait_until  # noqa: F401

PICKER = 6119629231


@pytest.mark.parametrize("n,pref_team,pref_role,expect_mafia", [(8, "m", "boss", True), (14, "m", "boss", True), (8, "t", "citizen", False)])
def test_picker_choice_is_applied_at_start(n, pref_team, pref_role, expect_mafia):
    async def go():
        h = Harness()
        h.db.fast_answer_ratio = lambda sid: 0.0
        users = [h.user(PICKER if i == 1 else i + 100, f"P{i}") for i in range(1, n + 1)]
        for u in users:
            h.db.upsert_user(u.id, u.first_name)
        await gcmd(h, users[1], "/mafia", 11)          # المضيف غيره
        g = MG.games[GROUP.id]
        for u in users:
            await h.say(u, f"/start mf_{g.gid}")
        await h.tap(users[0], f"mf:pt:{g.gid}:{pref_team}")
        await h.tap(users[0], f"mf:pr:{g.gid}:{pref_role}")
        assert g.role_pref.get(PICKER) == pref_role
        await h.tap(users[1], f"mf:s:{g.gid}")
        assert await wait_until(lambda: g.state == "night", 20), g.state
        role = g.players[PICKER].role
        from otaku_bot import mafia as M
        assert M.is_mafia(role) == expect_mafia, role
        dms = [getattr(c, "text", None) or "" for c in h.session.calls if getattr(c, "chat_id", None) == PICKER]
        assert any("حصلت على" in x for x in dms)                          # يُبلَّغ بما سُجّل وما حصل عليه
        g.task.cancel()
    run(go())
