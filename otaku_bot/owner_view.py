"""قائمة أدوار اللاعبين لمالك البوت: العدد، الأحياء والأموات، وفريق المواطنين وفريق المافيا. تتحدث نفسها أثناء اللعبة."""
import asyncio
import logging

from aiogram.exceptions import TelegramAPIError

from . import mafia as M
from .bot import btn, kb
from .html_util import esc_name as esc
from .texts import t

log = logging.getLogger(__name__)
INTERVAL = 5
ICON = {"killer": "🔪", "citizen": "🧑", "detective": "🔍", "doctor": "🩺", "mayor": "👑", "joker": "🃏", "sniper": "🎯",
        "journalist": "📰", "judge": "⚖️", "poisoner": "🧪", "cursed": "🔮", "boss": "👔", "silencer": "🤐", "seer": "🧿",
        "shaman": "🕯"}


def render(L: str, entries: list[tuple[str, str, bool]]) -> str:
    """entries: (الدور، الاسم، حيّ؟). الأحياء أولًا ثم الأموات داخل كل فريق."""
    ar = L != "en"
    total = len(entries)
    alive = sum(1 for _, _, a in entries if a)
    out = [t(L, "ov_title", n=total, a=alive, d=total - alive)]
    for team, key in ((M.TOWN, "ov_town"), (M.MAFIA, "ov_mafia")):
        mem = [(r, n, a) for r, n, a in entries if M.ROLES[r][1] == team]
        ma = sum(1 for _, _, a in mem if a)
        out.append("")
        out.append(t(L, key, n=len(mem), a=ma))
        for r, n, a in sorted(mem, key=lambda x: not x[2]):
            out.append(f"{'✅' if a else '☠️'} {ICON.get(r, '❔')} {t(L, 'mf_r_' + r)} — {esc(n)}")
        if not mem:
            out.append("—")
    return "\n".join(out)


class Watch:
    """رسائل المالك المفتوحة لقائمة الأدوار: تُحدَّث تلقائيًا كلما تغيّر شيء (موت أو إعادة حياة)."""

    def __init__(self, bot, snapshot, finished, refresh_data: str):
        self.bot, self.snapshot, self.finished, self.refresh_data = bot, snapshot, finished, refresh_data
        self.msgs: dict[tuple[int, int], tuple[str, str]] = {}      # (chat, msg) -> (lang, آخر نص)
        self.task: asyncio.Task | None = None

    def markup(self, L: str):
        return kb([btn(t(L, "ov_refresh"), self.refresh_data)])

    def add(self, chat: int, mid: int, L: str, text: str) -> None:
        self.msgs[(chat, mid)] = (L, text)
        if self.task is None or self.task.done():
            self.task = asyncio.create_task(self._loop())

    async def _loop(self) -> None:
        while True:
            await asyncio.sleep(INTERVAL)
            done = self.finished()
            try:
                for (chat, mid), (L, last) in list(self.msgs.items()):
                    text = render(L, self.snapshot())
                    if text == last:
                        continue
                    self.msgs[(chat, mid)] = (L, text)
                    try:
                        await self.bot.edit_message_text(text, chat_id=chat, message_id=mid, parse_mode="HTML",
                                                         reply_markup=self.markup(L))
                    except TelegramAPIError:
                        pass
            except Exception:  # noqa: BLE001
                log.exception("owner view refresh failed")
            if done:
                return


def team_reveal(L: str, entries: list[tuple[str, str, bool]], winner: str | None = None) -> str:
    """كشف الأدوار عند نهاية اللعبة: العدد (أحياء/أموات)، ثم فريق المواطنين وفريق المافيا كلٌّ على حدة،
    الأحياء أولًا، وعلامة 🏆 على الفريق الفائز (وعلى المجنون إن فاز وحده). entries: (الدور، الاسم، حيّ؟)."""
    alive = sum(1 for _, _, a in entries if a)
    out = [t(L, "rv_total", n=len(entries), a=alive, d=len(entries) - alive)]
    for team, key in ((M.TOWN, "rv_town"), (M.MAFIA, "rv_mafia")):
        mem = sorted([(r, n, a) for r, n, a in entries if M.ROLES[r][1] == team], key=lambda x: not x[2])
        ma = sum(1 for _, _, a in mem if a)
        out.append("")
        out.append(("🏆 " if winner == team else "") + t(L, key, n=len(mem), a=ma, d=len(mem) - ma))
        for r, n, a in mem:
            trophy = " 🏆" if winner == M.SOLO and r == "joker" else ""
            out.append(f"{'💚' if a else '☠️'} {ICON.get(r, '❔')} {t(L, 'mf_r_' + r)} — {esc(n)}{trophy}")
    return "\n".join(out)
