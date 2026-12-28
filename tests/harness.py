"""أدوات اختبار: بوت تليجرام وهمي يسجّل الطلبات ويسمح بتمرير تحديثات حقيقية للموزِّع."""
import asyncio
import datetime as dt
from dataclasses import replace
from pathlib import Path

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.methods import (GetChat, GetFile, PinChatMessage, EditMessageMedia, GetChatMember, GetChatMemberCount, GetMe, SendDocument, SendMessage,
                             SendPhoto, EditMessageText)
from aiogram.types import (AcceptedGiftTypes, ChatFullInfo, Document, File, CallbackQuery, Chat, ChatMemberLeft, ChatMemberMember, Location, Message,
                           MessageEntity, Update, User)

from otaku_bot.app import build_dispatcher
from otaku_bot.config import Settings
from otaku_bot.ctx import Ctx
from otaku_bot.db import DB

QPATH = str(Path(__file__).resolve().parent.parent / "data" / "questions.json")


KNOWN_NAMES: dict = {}   # اسم كل مستخدم أنشأه الاختبار (لردّ get_chat_member)

class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls = []
        self.n = 100
        self.member = True          # True / False / None(خطأ)
        self.bad_photos = set()     # صور تُرفض كأن الرابط معطوب
        self.blocked_chats = set()  # مستخدمون حظروا البوت
        self.channel_count = 1000   # عدد مشتركي القناة الذي يرجعه تليجرام
        self.pinned = None          # الرسالة المثبتة في قناة النسخ
        self.files = {}             # file_id -> bytes (ما «حفظه تليجرام»)
        self.messages = {}          # message_id -> Message
        self.pin_error = False
        self.chat_error = False
        self.count_error = False
        self.admins = set()         # مستخدمون يُعدّون أدمن في المجموعة

    async def close(self): ...
    async def stream_content(self, url, *a, **k):
        yield self.files.get(url.rsplit("/", 1)[-1], b"")

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        if getattr(self, "edit_gone", False) and type(method).__name__ in (
                "EditMessageCaption", "EditMessageText", "EditMessageMedia"):
            raise TelegramBadRequest(method=method, message="Bad Request: message to edit not found")
        if isinstance(method, (SendMessage, EditMessageText, SendPhoto, EditMessageMedia, SendDocument)) \
                or type(method).__name__ == "SendChatAction":
            if getattr(method, "chat_id", None) in self.blocked_chats:
                raise TelegramForbiddenError(method=method, message="Forbidden: bot was blocked by the user")
            bad = (isinstance(method, SendPhoto) and str(method.photo) in self.bad_photos) or \
                  (isinstance(method, EditMessageMedia) and str(method.media.media) in self.bad_photos)
            if bad:
                raise TelegramBadRequest(method=method, message="Bad Request: failed to get HTTP URL content")
            self.n += 1
            chat_id = getattr(method, "chat_id", 1)
            doc = None
            if isinstance(method, SendDocument):
                fid = f"DOC{self.n}"
                path = getattr(method.document, "path", None)
                if path:                                   # يقرأ الملف الآن لأن المجلد المؤقت يُحذف بعد الإرسال
                    from pathlib import Path as _P
                    self.files[fid] = _P(path).read_bytes()
                doc = Document(file_id=fid, file_unique_id=f"U{self.n}", file_name="backup.zip")
            msg = Message(message_id=self.n, date=dt.datetime.now(), chat=Chat(id=chat_id, type="private"),
                          document=doc).as_(bot)
            self.messages[self.n] = msg
            return msg
        if type(method).__name__ == "CopyMessage":
            from aiogram.types import MessageId
            self.n += 1
            return MessageId(message_id=self.n)
        if isinstance(method, PinChatMessage):
            if self.pin_error:
                raise TelegramBadRequest(method=method, message="Bad Request: not enough rights to pin a message")
            self.pinned = self.messages.get(method.message_id)
            return True
        if isinstance(method, GetChat) and method.chat_id in getattr(self, "user_names", {}):     # اسم مستخدم حالي (للاختبارات)
            first, last = self.user_names[method.chat_id]
            return ChatFullInfo(id=method.chat_id, type="private", first_name=first, last_name=last, accent_color_id=0,
                                max_reaction_count=0, accepted_gift_types=AcceptedGiftTypes(
                                    unlimited_gifts=False, limited_gifts=False, unique_gifts=False,
                                    premium_subscription=False, gifts_from_channels=False)).as_(bot)
        if isinstance(method, GetChat):
            if self.chat_error:
                raise TelegramBadRequest(method=method, message="Bad Request: chat not found")
            return ChatFullInfo(id=method.chat_id if isinstance(method.chat_id, int) else -100, type="channel", title="Backups",
                                accent_color_id=0, max_reaction_count=0, pinned_message=self.pinned,
                                accepted_gift_types=AcceptedGiftTypes(unlimited_gifts=False, limited_gifts=False,
                                                                      unique_gifts=False, premium_subscription=False,
                                                                      gifts_from_channels=False)).as_(bot)
        if isinstance(method, GetFile):
            return File(file_id=method.file_id, file_unique_id="u", file_path=f"docs/{method.file_id}")
        if isinstance(method, GetChatMember):
            if self.member is None:
                raise TelegramBadRequest(method=method, message="Bad Request: chat not found")
            u = User(id=method.user_id, is_bot=False, first_name=KNOWN_NAMES.get(method.user_id, "x"))
            if method.user_id in self.admins:
                from aiogram.types import ChatMemberOwner
                return ChatMemberOwner(user=u, is_anonymous=False)
            return ChatMemberMember(user=u) if self.member else ChatMemberLeft(user=u)
        if isinstance(method, GetChatMemberCount):
            if self.count_error:
                raise TelegramBadRequest(method=method, message="Bad Request: chat not found")
            return self.channel_count
        if isinstance(method, GetMe):
            return User(id=999, is_bot=True, first_name="bot", username="otaku_test_bot")
        if type(method).__name__ == "CreateChatInviteLink":
            from aiogram.types import ChatInviteLink
            self.invite_n = getattr(self, "invite_n", 0) + 1
            return ChatInviteLink(invite_link=f"https://t.me/+TESTLINK{self.invite_n}", creator=User(
                id=999, is_bot=True, first_name="bot"), creates_join_request=False, is_primary=False, is_revoked=False)
        return True

    def texts(self):
        return [getattr(c, "text", None) or getattr(c, "caption", None) or "" for c in self.calls]

    def sent_to(self, chat_id):
        return [c for c in self.calls if isinstance(c, (SendMessage, SendPhoto)) and c.chat_id == chat_id]


class Harness:
    def __init__(self, channel="", timer=0, cooldown=0, admin_ids=(), backup_chat="", backup_hours=6):
        self.db = DB(":memory:")
        self.db.load_questions(QPATH)
        s = Settings(token="1:fake", db_path=":memory:", questions_path=QPATH, timer_seconds=timer,
                     cooldown_minutes=cooldown, admin_ids=tuple(admin_ids), required_channel=channel,
                     backup_chat=backup_chat, backup_hours=backup_hours)
        self.ctx = Ctx(s, self.db)
        self.session = FakeSession()
        self.bot = Bot("1:fake", session=self.session)
        self.dp = build_dispatcher(self.ctx)
        self.uid = 0

    def user(self, i, name="U", lang="ar"):
        KNOWN_NAMES[i] = name
        return User(id=i, is_bot=False, first_name=name, language_code=lang)

    def _msg(self, user, text=None, photo=None, caption=None, location=None):
        ents = [MessageEntity(type="bot_command", offset=0, length=len(text.split()[0]))] \
            if text and text.startswith("/") else None
        return Message(message_id=1, date=dt.datetime.now(), chat=Chat(id=user.id, type="private"),
                       from_user=user, text=text, entities=ents, photo=photo, caption=caption)

    async def say(self, user, text, reply_to=None):
        self.uid += 1
        m = self._msg(user, text)
        if reply_to is not None:
            m = m.model_copy(update={"reply_to_message": Message(message_id=0, date=dt.datetime.now(), chat=m.chat,
                                                                 from_user=reply_to, text="x")})
        await self.dp.feed_update(self.bot, Update(update_id=self.uid, message=m))

    async def photo(self, user, file_id="FILEID", caption=None):
        from aiogram.types import PhotoSize
        self.uid += 1
        m = self._msg(user, None, photo=[PhotoSize(file_id=file_id, file_unique_id="u", width=1, height=1)],
                      caption=caption)
        await self.dp.feed_update(self.bot, Update(update_id=self.uid, message=m))

    async def location(self, user, lat, lon):
        self.uid += 1
        m = self._msg(user, location=Location(latitude=lat, longitude=lon))
        await self.dp.feed_update(self.bot, Update(update_id=self.uid, message=m))

    async def tap(self, user, data):
        self.uid += 1
        cb = CallbackQuery(id=str(self.uid), from_user=user, chat_instance="x", data=data,
                           message=self._msg(user, "."))
        await self.dp.feed_update(self.bot, Update(update_id=self.uid, callback_query=cb))

    async def play(self, user, correct=True, limit=None):
        """يلعب الجلسة النشطة حتى تنتهي؛ يرجع معرّف الجلسة."""
        sid = self.db.active_session(user.id)["id"]
        done = 0
        while True:
            s = self.db.get_session(sid)
            if s["state"] != "active" or (limit is not None and done >= limit):
                return sid
            pos = s["current_pos"]
            row = self.db.session_question(sid, pos)
            choice = row["correct_pos"] if correct else (row["correct_pos"] + 1) % 4
            await self.tap(user, f"a:{sid}:{pos}:{choice}")
            done += 1


def run(coro):
    return asyncio.run(coro)


def last_menu_call(h):
    """آخر رسالة أو صورة فيها أزرار (بعد /start يكون الترحيب صورة بانر + نص)."""
    return [c for c in h.session.calls if type(c).__name__ in ("SendMessage", "SendPhoto") and c.reply_markup is not None][-1]


# الرسائل الحيّة للألعاب صارت صورًا بتعليق: نقرأ التعليق كنص في الاختبارات
from aiogram.methods import EditMessageCaption as _EMC, EditMessageMedia as _EMM, SendPhoto as _SP  # noqa: E402

_EMM.text = property(lambda self: getattr(getattr(self, "media", None), "caption", None))
for _cls in (_SP, _EMC):
    if "text" not in _cls.__dict__ and not hasattr(_cls, "text"):
        _cls.text = property(lambda self: getattr(self, "caption", None))
