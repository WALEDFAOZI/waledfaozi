"""إشعار «بدأ طابور لعبة أونلاين»: اختياري (مغلق افتراضيًا)، ويصل لمن فعّله فقط.

الرسالة فيها زر انضمام يفتح الطابور مباشرة. الإشعار يُرسل مرة واحدة عند فتح كل طابور.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Callable

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from .bot import btn, kb
from .texts import t

log = logging.getLogger(__name__)
KEY = "onnotify:{uid}"
GAP = 0.05          # ثانية بين الرسائل حتى لا نغرق تليجرام


def is_on(db, uid: int) -> bool:
    return db.get_setting(KEY.format(uid=uid)) == "1"


def toggle(db, uid: int) -> bool:
    now = not is_on(db, uid)
    db.set_setting(KEY.format(uid=uid), "1" if now else "0")
    return now


GAME_KEY = "onnotify_g:{uid}:{game}"      # "0" = هذه اللعبة مكتومة (الافتراضي: مفعّلة لمن فعّل الإشعارات)
CH_KEY = "onnotify_ch:{uid}"              # "0" = إشعار بدء لعبة في القناة الرئيسية مكتوم (الافتراضي: مفعّل)
GAMES = ("mafia", "quiz", "tf", "sudden", "images")


def game_on(db, uid: int, game: str) -> bool:
    return db.get_setting(GAME_KEY.format(uid=uid, game=game)) != "0"


def toggle_game(db, uid: int, game: str) -> bool:
    now = not game_on(db, uid, game)
    db.set_setting(GAME_KEY.format(uid=uid, game=game), "1" if now else "0")
    return now


def channel_on(db, uid: int) -> bool:
    return db.get_setting(CH_KEY.format(uid=uid)) != "0"


def toggle_channel(db, uid: int) -> bool:
    now = not channel_on(db, uid)
    db.set_setting(CH_KEY.format(uid=uid), "1" if now else "0")
    return now


def subscribers(db, game: str | None = None) -> list[int]:
    out = []
    for k, v in list(db._settings.items()):            # الإعدادات مخزنة في الذاكرة أيضًا
        if k.startswith("onnotify:") and v == "1":
            uid = int(k.split(":", 1)[1])
            if game is None or game_on(db, uid, game):
                out.append(uid)
    return out


async def announce(bot: Bot, db, opener: int, label_key: str, join_data: str,
                   busy: Callable[[int], bool], game: str | None = None) -> None:
    """يُرسل لمن فعّل الإشعار (ولم يكتم هذه اللعبة): «بدأ طابور {game}، تحب تنضم؟» مع زر انضمام."""
    for uid in subscribers(db, game):
        if uid == opener or busy(uid):
            continue
        L = db.get_lang(uid)
        try:
            await bot.send_message(uid, t(L, "on_notify_open", game=t(L, label_key)), parse_mode="HTML",
                                   reply_markup=kb([btn(t(L, "on_notify_join"), join_data, style="success")]))
        except TelegramAPIError:
            pass
        await asyncio.sleep(GAP)


_MAIN_ID: dict[str, int] = {}


async def is_main_channel(bot: Bot, channel: str, chat_id: int) -> bool:
    """هل هذه القناة هي القناة الرئيسية المضبوطة في البوت؟"""
    ch = (channel or "").strip()
    if not ch or chat_id >= 0:
        return False
    if ch not in _MAIN_ID:
        try:
            _MAIN_ID[ch] = (await bot.get_chat(ch if ch.startswith("@") or ch.lstrip("-").isdigit() else "@" + ch)).id
        except TelegramAPIError:
            return False
    return _MAIN_ID[ch] == chat_id


async def announce_channel(bot: Bot, db, channel: str, chat_id: int, label_key: str, post_id: int | None, opener: int,
                           busy: Callable[[int], bool] = lambda uid: False) -> None:
    """بدأت لعبة في القناة الرئيسية: يصل المشتركين بالإشعارات (ولم يكتموا إشعار القناة) رابط الرسالة."""
    if not await is_main_channel(bot, channel, chat_id):
        return
    ch = channel.lstrip("@")
    url = f"https://t.me/{ch}/{post_id}" if post_id else f"https://t.me/{ch}"
    for uid in subscribers(db):
        if uid == opener or busy(uid) or not channel_on(db, uid):
            continue
        L = db.get_lang(uid)
        try:
            await bot.send_message(uid, t(L, "on_ch_open", game=t(L, label_key)), parse_mode="HTML",
                                   reply_markup=kb([btn(t(L, "on_ch_join"), url=url, style="success")]))
        except TelegramAPIError:
            pass
        await asyncio.sleep(GAP)
