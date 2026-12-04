"""أدوات اختبار الفوضى: ضغطات وكتابة عشوائية على الألعاب لاكتشاف الانهيار أو التعليق."""
import asyncio
import datetime as dt
import random
import sys

from aiogram.types import CallbackQuery, Chat, InlineKeyboardMarkup, Message, Update


class ErrorCatcher:
    """يلتقط كل خطأ كان سيُبلَّغ للمالك (report) بدل إرساله."""

    def __init__(self):
        self.errors = []
        self._orig = {}

    def __enter__(self):
        import otaku_bot.errors as E
        self._E = E
        orig = E.report

        async def fake(bot, ctx, where, exc=None, extra=""):
            self.errors.append((where, repr(exc), extra))
            return False
        for name, mod in list(sys.modules.items()):
            if name.startswith("otaku_bot") and getattr(mod, "report", None) is orig:
                self._orig[name] = orig
                mod.report = fake
        E.report = fake
        self._orig["otaku_bot.errors"] = orig
        return self

    def __exit__(self, *a):
        for name, orig in self._orig.items():
            sys.modules[name].report = orig


class Chaos:
    def __init__(self, h, users, group, seed):
        self.h, self.users, self.group = h, users, group
        self.rng = random.Random(seed)
        self.idx = 0
        self.cands: list[tuple[int, str]] = []

    def harvest(self):
        calls = self.h.session.calls
        for c in calls[self.idx:]:
            mk = getattr(c, "reply_markup", None)
            chat = getattr(c, "chat_id", None)
            if isinstance(mk, InlineKeyboardMarkup) and chat is not None:
                for row in mk.inline_keyboard:
                    for b in row:
                        if b.callback_data:
                            self.cands.append((chat, b.callback_data))
        self.idx = len(calls)
        self.cands = self.cands[-300:]

    async def tap(self, chat, data, user):
        h = self.h
        h.uid += 1
        ch = self.group if chat < 0 else Chat(id=chat, type="private")
        m = Message(message_id=self.rng.randint(1, 500), date=dt.datetime.now(), chat=ch, text=".")
        cb = CallbackQuery(id=str(h.uid), from_user=user, chat_instance="c", data=data, message=m)
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, callback_query=cb))

    async def say(self, user, text, in_group=True):
        h = self.h
        h.uid += 1
        ch = self.group if in_group else Chat(id=user.id, type="private")
        m = Message(message_id=self.rng.randint(1, 500), date=dt.datetime.now(), chat=ch, from_user=user, text=text)
        await h.dp.feed_update(h.bot, Update(update_id=h.uid, message=m))

    async def step(self):
        self.harvest()
        r = self.rng
        user = r.choice(self.users)
        roll = r.random()
        if roll < 0.12:
            await self.say(user, r.choice(["ايديي", "/start", "نعم", "1", "اجابة", "🔥", "/mafia", "/spy"]), r.random() < 0.7)
        elif roll < 0.18:
            await self.tap(r.choice([self.group.id, user.id]), r.choice(["noop", "ad:home", "mf:v:0:0", "x", "sp:n:999", "on:a:1:1:9"]), user)
        elif self.cands:
            chat, data = r.choice(self.cands)
            if ":tm:" in data:
                return                                           # تغيير مدد المضيف مشروع لكنه يطيل اللعبة بلا فائدة هنا
            if data.split(":")[:2][-1:] in (["x"], ["l"], ["c"], ["q"], ["xt"]) and r.random() > 0.03:
                return                                           # الإلغاء والمغادرة والانسحاب نادرة حتى تتقدم اللعبة
            if chat > 0 and r.random() < 0.85:
                owner = next((u for u in self.users if u.id == chat), user)
                user = owner
            await self.tap(chat, data, user)
