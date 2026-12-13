"""الألعاب الجارية عبر إعادة التشغيل: نسجّل كل لعبة بدأت، ونمسح سجلها عند نهايتها.
إذا أُعيد تشغيل البوت وبقي سجل، فاللعبة ماتت معه: نغلق رسالتها بإعلان واضح وننبّه المضيف، بدل أن يبقى اللاعبون ينتظرون.
"""
from __future__ import annotations

import json
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from .texts import t

log = logging.getLogger(__name__)
KEY = "active_games"


def _load(db) -> dict:
    try:
        return json.loads(db.get_setting(KEY) or "{}")
    except ValueError:
        return {}


def _save(db, data: dict) -> None:
    db.set_setting(KEY, json.dumps(data, ensure_ascii=False))


def mark(db, kind: str, chat_id: int, gid: int, mid: int | None, host_id: int | None, lang: str) -> None:
    data = _load(db)
    data[f"{kind}:{chat_id}"] = {"kind": kind, "chat_id": chat_id, "gid": gid, "mid": mid, "host": host_id, "lang": lang}
    _save(db, data)


def clear(db, kind: str, chat_id: int, gid: int | None = None) -> None:
    data = _load(db)
    rec = data.get(f"{kind}:{chat_id}")
    if rec and (gid is None or rec.get("gid") == gid):
        data.pop(f"{kind}:{chat_id}", None)
        _save(db, data)


async def sweep(bot: Bot, db, keep: frozenset | set = frozenset()) -> int:
    """عند التشغيل: يغلق كل لعبة بقي سجلها (ماتت مع إعادة التشغيل). يرجع عددها."""
    data = _load(db)
    saved = {k: v for k, v in data.items() if k in keep}      # ألعاب استؤنفت: تبقى مسجّلة
    data = {k: v for k, v in data.items() if k not in keep}
    if not data:
        return 0
    _save(db, saved)
    for rec in data.values():
        L = rec.get("lang") or "ar"
        notice = t(L, "ag_restart")
        closed = False
        if rec.get("mid"):
            for edit in (lambda: bot.edit_message_caption(chat_id=rec["chat_id"], message_id=rec["mid"], caption=notice,
                                                          parse_mode="HTML", reply_markup=None),
                         lambda: bot.edit_message_text(notice, chat_id=rec["chat_id"], message_id=rec["mid"],
                                                       parse_mode="HTML", reply_markup=None)):
                try:
                    await edit()
                    closed = True
                    break
                except TelegramAPIError:
                    continue
        if not closed:
            try:
                await bot.send_message(rec["chat_id"], notice, parse_mode="HTML")
            except TelegramAPIError:
                pass
        if rec.get("host"):
            try:
                await bot.send_message(rec["host"], notice, parse_mode="HTML")
            except TelegramAPIError:
                pass
    log.info("closed %d games left over from a restart", len(data))
    return len(data)
