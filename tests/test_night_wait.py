"""الليل ما يُحسم (ولا يُعلن القتيل) إلا بعد أن يختار الطبيب، أو ينتهي الوقت."""
from otaku_bot import mafia_game as MG


def make_game():
    g = MG.Game(gid=1, chat_id=-100, scope="group", host_id=1, host_name="h", lang="ar")
    for uid, role in [(1, "killer"), (2, "doctor"), (3, "detective"), (4, "citizen"), (5, "citizen")]:
        g.players[uid] = MG.Player(uid=uid, name=f"p{uid}", role=role)
    return g


def test_night_waits_for_the_doctor_even_if_killers_already_picked():
    g = make_game()
    g.night_picks = {1: 4}                       # القاتل اختار
    g.night_actions = {"detective": 4}          # المحقق اختار، والطبيب لم يختر بعد
    assert MG.night_complete(g) is False          # لا إعلان الآن
    g.night_actions["doctor"] = 4                # الطبيب اختار
    assert MG.night_complete(g) is True


def test_dead_doctor_does_not_block_the_night():
    g = make_game()
    g.players[2].alive = False
    g.night_picks = {1: 4}
    g.night_actions = {"detective": 4}
    assert MG.night_complete(g) is True


def test_night_waits_for_killers_too():
    g = make_game()
    g.night_actions = {"doctor": 4, "detective": 5}
    assert MG.night_complete(g) is False          # القاتل لم يختر


def test_night_ends_once_the_first_killer_picked_even_with_other_killers_alive():
    g = make_game()
    g.players[6] = MG.Player(uid=6, name="p6", role="killer")        # قاتل ثاني
    g.night_actions = {"doctor": 4, "detective": 5}
    assert MG.night_complete(g) is False                              # لا أحد من القتلة اختار
    g.night_picks = {1: 4}                                            # الأول اختار: الثاني ما يختار (الأسبقية)
    assert MG.night_complete(g) is True

