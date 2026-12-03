"""أوامر الشطرنج في الخاص والمجموعات والقنوات: كل مكان يفتح نفس اللعبة (Mini App) برابط startapp."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message, ReplyParameters

from . import chess_engine as CE
from . import renderlimit
from .resultcard import make_match_card
from .texts import t
from .expiry import AFTER_GAME_SECS, LOBBY_EXPIRE_SECS, schedule_delete
from .thread_anchor import anchor_id

log = logging.getLogger(__name__)
_BOT_USERNAME = {"u": ""}   # اسم البوت (يُضبط عند التشغيل)


def set_username(u: str) -> None:
    _BOT_USERNAME["u"] = (u or "").lstrip("@")


def play_markup(gid: int) -> InlineKeyboardMarkup:
    url = f"https://t.me/{_BOT_USERNAME['u']}?startapp=chess_{gid}"
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="♟ العب الآن", url=url)]])


async def _expire_lobby(bot: Bot, db, gid: int, chat_id: int, mid: int) -> None:
    await asyncio.sleep(LOBBY_EXPIRE_SECS)
    if CE.view(db.conn, gid, None) and CE.view(db.conn, gid, None)["state"] == "wait":
        try:
            await bot.delete_message(chat_id, mid)
        except TelegramAPIError:
            pass


def build_chess_router(ctx) -> Router:
    db = ctx.db
    r = Router(name="chess")

    @r.message(Command("chess"))
    @r.channel_post(Command("chess"))
    async def cmd_chess(m: Message):
        L = db.group_lang(m.chat.id) if m.chat.type != "private" else db.get_lang(m.from_user.id)
        if not db.game_on("chess"):
            await m.answer(t(L, "chess_off"))
            return
        if not _BOT_USERNAME["u"]:
            await m.answer(t(L, "chess_not_ready"))
            return
        if m.from_user is None:
            await m.answer(t(L, "chess_need_user"))
            return
        name = (m.from_user.first_name or "?")[:32]
        gid = CE.create(db.conn, m.from_user.id, name, m.chat.id, m.message_id)
        kw = {}
        if m.chat.type != "channel":
            kw["reply_parameters"] = ReplyParameters(message_id=anchor_id(m), allow_sending_without_reply=True)
        try:
            sent = await m.bot.send_message(m.chat.id, t(L, "chess_lobby", name=name), parse_mode="HTML",
                                            reply_markup=play_markup(gid), **kw)
        except TelegramAPIError:
            log.warning("chess: cannot post lobby in %s", m.chat.id)
            return
        if m.chat.type != "private":                       # لوبي ما اكتمل (ما انضم أحد): يختفي بعد 10 دقايق
            asyncio.get_running_loop().create_task(_expire_lobby(m.bot, db, gid, m.chat.id, sent.message_id))

    return r


def challenge_markup(db, uid: int, name: str, origin_chat: int | None = None) -> InlineKeyboardMarkup:
    """زر «⚔️ تحدّاني» على بطاقة النتيجة: مباراة شطرنج جديدة جاهزة لصاحب البطاقة."""
    gid = CE.create(db.conn, uid, name[:32], origin_chat, None)
    url = f"https://t.me/{_BOT_USERNAME['u']}?startapp=chess_{gid}"
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t(db.get_lang(uid), "ar_challenge_btn"), url=url)]])


async def _send_card(bot: Bot, chat_id: int, png, caption: str, markup, **kw):
    """بطاقة النتيجة كصورة (وإن فشل الرسم رسالة نصية)."""
    if png:
        return await bot.send_photo(chat_id, BufferedInputFile(png, "chess.jpg"), caption=caption,
                                    parse_mode="HTML", reply_markup=markup, **kw)
    return await bot.send_message(chat_id, caption, parse_mode="HTML", reply_markup=markup, **kw)


async def announce_result(bot: Bot, db, gid: int) -> None:
    """بعد انتهاء اللعبة: بطاقة نتيجة في الشات الأصلي ولكل لاعب في الخاص (فيها زر «تحدّاني»)، وتسجيل الإحصائيات."""
    v = CE.view(db.conn, gid, None)
    if not v or v["state"] != "done":
        return
    white, black = CE.players(db.conn, gid)
    res = v["result"]
    g = db.conn.execute("SELECT origin_chat, origin_msg FROM chess_games WHERE id=?", (gid,)).fetchone()
    names = {"white": v["white_name"], "black": v["black_name"]}
    moves = f"{len(v['moves'])} حركة"
    for uid, color in ((white, "white"), (black, "black")):
        if uid is None:
            continue
        outcome = "draw" if res == "draw" else ("win" if res == color else "lose")
        db.record_outcome(uid, "chess", outcome)
        L = db.get_lang(uid)
        line = t(L, "chess_result_" + outcome, name=names["black" if color == "white" else "white"])
        png = await renderlimit.render(make_match_card, "chess", None, [names["white"], names["black"]],
                                      "الشطرنج", strip_line(line), moves)
        try:
            await _send_card(bot, uid, png, line, challenge_markup(db, uid, names[color]))
        except TelegramAPIError:
            pass
    if g and g["origin_chat"]:
        L = db.group_lang(g["origin_chat"])
        winner_name = names["white"] if res == "white" else names["black"]
        line = (t(L, "chess_result_draw_chat") if res == "draw" else t(L, "chess_result_win_chat", name=winner_name))
        owner, owner_name = (white, names["white"]) if res in ("white", "draw") else (black, names["black"])
        png = await renderlimit.render(make_match_card, "chess", None, [names["white"], names["black"]],
                                      "الشطرنج", strip_line(line), moves)
        try:
            kw = {}
            if g["origin_msg"]:
                kw["reply_parameters"] = ReplyParameters(message_id=g["origin_msg"], allow_sending_without_reply=True)
            sent = await _send_card(bot, g["origin_chat"], png, line, challenge_markup(db, owner, owner_name, g["origin_chat"]), **kw)
            if g["origin_chat"] < 0:                       # المجموعات والقنوات: نتيجة الشطرنج تنحذف بعد ساعة
                schedule_delete(bot, g["origin_chat"], [sent.message_id], AFTER_GAME_SECS)
        except TelegramAPIError:
            pass


def strip_line(text: str) -> str:
    """نص بلا وسوم HTML لبطاقة الصورة."""
    import re
    return re.sub(r"<[^>]+>", "", text)
