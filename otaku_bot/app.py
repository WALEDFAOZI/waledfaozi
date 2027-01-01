from __future__ import annotations

import asyncio
import logging
import secrets
import time
from pathlib import Path

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramNetworkError, TelegramRetryAfter, TelegramServerError
from aiogram import BaseMiddleware, Bot, Dispatcher
from aiogram.utils.backoff import BackoffConfig
from aiogram.types import BotCommand, CallbackQuery, Message

from .admin import build_admin_router
from .backup import RESTORE_MESSAGES, backup_loop, db_user_count, restore_if_empty
from .daily import reminder_loop
from .growth import growth_loop
from .bot import build_router
from .config import Settings
from .ctx import Ctx
from .db import DB
from .texts import t
from .recommend import build_recommend_router
from .teams import build_teams_router
from .personality import build_persona_router
from .mafia_game import build_mafia_router
from .spy_game import build_spy_router
from .heist_game import build_heist_router
from .swap_game import build_swap_router
from .online import build_online_router
from .mafia_online import build_mafia_online_router
from .arcade import build_arcade_router
from .games import build_games_router
from .group import build_group_router

log = logging.getLogger(__name__)


class SubGate(BaseMiddleware):
    """الاشتراك الإجباري على كل زر: من غادر القناة في منتصف الاختبار لا يضغط أي زر حتى يعود مشتركًا.
    المستثنى: زر «تحققت» نفسه، والأدمن (يمرّون في subscribed)، ومن تعذّر التحقق منه (البوت ليس أدمن بالقناة)."""
    EXEMPT = ("chk", "noop")

    def __init__(self, ctx: Ctx):
        self.ctx = ctx

    async def __call__(self, handler, event, data):
        if isinstance(event, CallbackQuery) and event.message and event.message.chat.type == "channel":
            return await handler(event, data)             # مسابقات القنوات: لا فحص لكل ضغطة (آلاف)؛ يُتحقق من الفائزين فقط
        if (isinstance(event, CallbackQuery) and self.ctx.subscribed and self.ctx.channel()
                and (event.data or "") not in self.EXEMPT):
            try:
                ok = await self.ctx.subscribed(event.bot, event.from_user.id)
            except Exception:  # noqa: BLE001
                ok = None
            if ok is False:
                L = self.ctx.db.get_lang(event.from_user.id)
                try:
                    await event.answer(t(L, "sub_left"), show_alert=True)
                except Exception:  # noqa: BLE001
                    pass
                if event.message and event.message.chat.type == "private":     # في المجموعات: تنبيه فقط (بلا رسائل)
                    await self.ctx.gate(event.bot, event.message.chat.id, event.from_user.id)
                return None
        return await handler(event, data)


class Guard(BaseMiddleware):
    """يسجّل أي تحديث أبطأ من ثانية، وإن فشل المعالج يردّ على الزر حتى لا يبقى «يحمّل» بلا نهاية، ويبلّغ المالك."""

    def __init__(self, ctx=None):
        self.ctx = ctx
        self._known: set[int] = set()

    async def __call__(self, handler, event, data):
        t0 = time.monotonic()
        sent_at = getattr(event, "date", None)          # وقت إرسال المستخدم للرسالة (للرسائل فقط)
        if sent_at is not None:
            age = time.time() - sent_at.timestamp()
            if age > 4:
                log.warning("late update: delivered %.1fs after it was sent (polling/network/Conflict delay, not handler speed): %s",
                            age, getattr(event, "text", None))
        try:
            if self.ctx is not None and getattr(event, "is_automatic_forward", False) and getattr(event, "chat", None) is not None:
                from .group_daily import LASTPOST            # نسخة منشور القناة في مجموعة التعليقات: نحفظها قبل أي موجّه (لا يبتلعها موجّه آخر)
                self.ctx.db.set_setting(LASTPOST.format(chat=event.chat.id), str(event.message_id))
            u = getattr(event, "from_user", None)
            if u is not None and self.ctx is not None and not u.is_bot:
                db_ = self.ctx.db
                if isinstance(event, CallbackQuery) and u.id not in self._known and u.id not in self.ctx.owner_ids() \
                        and getattr(getattr(event.message, 'chat', None), 'type', None) == 'private':                  # ضغطة من مستخدم غير مسجّل (قاعدة جُدّدت أو زر قديم): نسجّله حتى لا ينهار أي معالج
                    if db_.get_user(u.id) is None:
                        db_.upsert_user(u.id, u.full_name)
                    self._known.add(u.id)
                    if len(self._known) > 50000:
                        self._known.clear()
                db_.touch_seen(u.id)                         # آخر ظهور: لتنبيه الغائبين
                if isinstance(event, Message) and getattr(event, "chat", None) is not None:
                    db_.count_msg(u.id, event.chat.id)       # عدّاد رسائل الشخص (قروب أو خاص)
            return await handler(event, data)
        except TelegramForbiddenError as e:                    # المستخدم حظر البوت (أو أخرجه من القروب) أثناء الرد: ليس خطأ في البوت
            log.info("forbidden (user blocked the bot / removed it): %s", e)
            if isinstance(event, CallbackQuery):
                try:
                    await event.answer()
                except Exception:  # noqa: BLE001
                    pass
        except Exception as e:  # noqa: BLE001
            log.exception("handler failed")
            if self.ctx is not None and getattr(event, "bot", None) is not None:
                from .errors import report
                await report(event.bot, self.ctx, "معالج تحديث", e, str(getattr(event, "data", None) or getattr(event, "text", None) or "")[:80])
            if isinstance(event, CallbackQuery):
                try:
                    await event.answer("⚠️ حدث خطأ مؤقت، جرّب مرة ثانية · Temporary error, please try again")
                except Exception:  # noqa: BLE001
                    pass
        finally:
            dt = time.monotonic() - t0
            if dt > 1.0:
                log.warning("slow update %.2fs: %s", dt, getattr(event, "data", None) or getattr(event, "text", None))


async def _tell_owners(bot: Bot, ctx: Ctx, text: str) -> None:
    for owner in ctx.owner_ids():
        try:
            await bot.send_message(owner, text)
        except Exception:  # noqa: BLE001
            pass


_STALE = ("query is too old", "query id is invalid", "message is not modified")


async def _swallow_stale(event) -> bool:
    """زر قديم/ضغطة متأخرة: تليجرام يرفض الرد، ولا يعني ذلك عطلًا. نتجاهله بصمت لكل الراوترات."""
    exc = event.exception
    if isinstance(exc, TelegramBadRequest) and any(k in str(exc).lower() for k in _STALE):
        log.debug("ignored stale callback: %s", exc)
        return True
    return False


def build_dispatcher(ctx: Ctx) -> Dispatcher:
    dp = Dispatcher()
    dp.errors.register(_swallow_stale)
    dp.message.outer_middleware(Guard(ctx))
    dp.callback_query.outer_middleware(Guard(ctx))
    dp.callback_query.outer_middleware(SubGate(ctx))
    dp.include_router(build_admin_router(ctx))   # أولًا: محميّ بفلتر المشرفين
    from .admin import GameGate
    dp.callback_query.outer_middleware(GameGate(ctx))   # الألعاب المعطّلة والمحظورة من الأدمن
    dp.message.outer_middleware(GameGate(ctx))
    dp.include_router(build_mafia_router(ctx))    # قبل المجموعات: أزرار المافيا
    dp.include_router(build_spy_router(ctx))      # برا السالفة
    dp.include_router(build_heist_router(ctx))    # سارق الجوهرة
    dp.include_router(build_swap_router(ctx))     # تبادل الشخصيات (قبل start العادي)
    from .kt import build_kt_router
    dp.include_router(build_kt_router(ctx))       # لعبة «كت» (تقبل الكلمة في الخاص والمجموعات)
    from .fun import build_fun_router
    dp.include_router(build_fun_router(ctx))      # «شخصيتي» و«تخيل»: كلمة واحدة وردّ فوري
    dp.include_router(build_arcade_router(ctx))   # ألعاب ثنائية (قبل start العادي: روابط التحدّي)
    from .chess_bot import build_chess_router
    dp.include_router(build_chess_router(ctx))    # الشطرنج (Mini App): الخاص والمجموعات والقنوات
    dp.include_router(build_online_router(ctx))   # لعب أونلاين
    dp.include_router(build_mafia_online_router(ctx))  # مافيا أونلاين (طابور + غرف خاصة)
    from .group_daily import build_group_daily_router
    dp.include_router(build_group_daily_router(ctx))   # سؤال اليوم للمجموعات (/gdaily)
    from .myid import build_myid_router
    dp.include_router(build_myid_router(ctx))     # «ايديي»: بطاقة الحساب
    dp.include_router(build_group_router(ctx))    # المجموعات: قبل الباقي، والباقي مقيّد بالخاص
    dp.include_router(build_games_router(ctx))
    dp.include_router(build_recommend_router(ctx))
    dp.include_router(build_teams_router(ctx))
    dp.include_router(build_persona_router(ctx))
    dp.include_router(build_router(ctx))
    return dp


IMG_FETCH_REV = "3"          # يُرفع عند تغيير حجم الجلب فيُعاد الجلب تلقائيًا بعد التحديث


async def auto_fetch_images(bot: Bot, ctx: Ctx, delay: float = 60) -> None:
    """بعد رفع تحديث جديد: يجلب شخصيات أسئلة الصور تلقائيًا مرة واحدة لكل نسخة جلب (وإن فشل يعيد المحاولة عند التشغيل التالي)."""
    from . import anilist
    db = ctx.db
    if db.get_setting("img_fetch_rev") == IMG_FETCH_REV:
        return
    await asyncio.sleep(delay)                          # بعد استقرار البوت
    try:
        qs, src = await anilist.fetch_image_questions()
        n = db.upsert_questions(qs)
        db.set_setting("img_fetch_rev", IMG_FETCH_REV)
        await _tell_owners(bot, ctx, f"🖼 جلبت تلقائيًا {n} سؤال صورة من {src} بعد التحديث.")
    except asyncio.CancelledError:
        raise
    except Exception as e:  # noqa: BLE001
        log.warning("auto image fetch failed: %s", e)
        await _tell_owners(bot, ctx, f"⚠️ فشل الجلب التلقائي لأسئلة الصور: {str(e)[:300] or 'انتهت المهلة'}\nسأعيد المحاولة عند التشغيل القادم، أو اجلبها يدويًا من لوحة المالك.")


async def start_chess_web(bot: Bot, ctx: Ctx) -> None:
    """يشغّل خادم صفحة الشطرنج بجانب البوت. المنفذ من WEB_PORT (الافتراضي 8080)."""
    import os
    from aiohttp import web
    from .chess_bot import announce_result
    from .chess_web import build_app

    async def finished(gid: int) -> None:
        await announce_result(bot, ctx.db, gid)

    try:
        from .app_hub import add_hub_routes
        from .chess_bot import _BOT_USERNAME
        app = build_app(ctx.settings.token, ctx.db.conn, on_finish=finished)
        add_hub_routes(app, ctx.settings.token, ctx.db, lambda: _BOT_USERNAME["u"])   # التطبيق المصغّر على نفس الخادم
        runner = web.AppRunner(app)
        await runner.setup()
        port = int(os.getenv("WEB_PORT", "8080") or 8080)
        await web.TCPSite(runner, "0.0.0.0", port).start()
        log.info("chess web server on port %s", port)
    except OSError as e:
        log.warning("chess web server not started: %s", e)


async def run(settings: Settings) -> None:
    bot = Bot(settings.token)
    from .stale import install as ignore_stale_answers
    ignore_stale_answers(bot)
    restore = await restore_if_empty(bot, settings)          # قبل فتح القاعدة: لو انمسح القرص نستعيد التقدم
    if restore != "kept":
        log.warning("database startup: %s", restore)
        print(f"\n[قاعدة البيانات] {RESTORE_MESSAGES.get(restore, restore)}\n", flush=True)
    db = DB(settings.db_path)
    from .expiry import bind as bind_expiry
    bind_expiry(db)                                                  # الحذف المؤجل يُحفظ في القاعدة
    n = db.load_questions(settings.questions_path)
    ctx = Ctx(settings, db)
    log.info("loaded %d questions", n)
    from . import runguard
    from . import VERSION as _VERSION
    from .backup import backup_on_upgrade
    ctx.tasks.append(asyncio.create_task(backup_on_upgrade(bot, ctx, _VERSION)))   # نسخة قبل أول تشغيل لإصدار جديد
    prev_exit = runguard.begin(settings.db_path)
    if prev_exit:                                                    # سبب إعادة التشغيل يصل للمالك بدل أن يخمّن
        ctx.tasks.append(asyncio.create_task(_tell_owners(bot, ctx, f"{prev_exit}\n💾 الذاكرة الآن: {runguard.rss_mb()} MB")))
    if not settings.admin_ids and db.admin_count() == 0:
        ctx.claim_code = secrets.token_hex(4)
        banner = f"\n{'=' * 50}\n  كود تفعيل المالك (مرة واحدة):  /claim {ctx.claim_code}\n  أرسله للبوت من حسابك لتصير المالك.\n{'=' * 50}"
        log.warning(banner)
        print(banner, flush=True)
    if restore in ("restored", "restored-local"):
        ctx.tasks.append(asyncio.create_task(_tell_owners(bot, ctx, RESTORE_MESSAGES[restore]
                                                              + f"\n👥 اللاعبون الآن: {db_user_count(Path(settings.db_path))}")))
    elif restore in ("chat-unreachable", "download-failed", "bad-zip", "bad-db"):
        ctx.tasks.append(asyncio.create_task(_tell_owners(bot, ctx, RESTORE_MESSAGES[restore])))
    # لا نفقد الرسائل المعلّقة أثناء إعادة التشغيل. إن تعذّر الوصول لتليجرام مؤقتًا لا ننهار: نعيد المحاولة.
    for attempt in range(1, 1000):
        try:
            await bot.delete_webhook(drop_pending_updates=False)
            break
        except (TelegramNetworkError, TelegramServerError, TelegramRetryAfter, asyncio.TimeoutError, OSError) as e:
            wait = min(60, 3 * attempt)
            log.warning("cannot reach Telegram yet (%s). retry #%d in %ds", e, attempt, wait)
            await asyncio.sleep(wait)
    try:   # اسم البوت لزر «بوت اللعبة» بجانب زر القناة
        from .bot import set_bot_username
        set_bot_username((await bot.get_me()).username)
    except (TelegramNetworkError, TelegramServerError, TelegramRetryAfter, asyncio.TimeoutError, OSError):
        log.warning("cannot read bot username yet; bot button will appear after restart")
    try:   # زر «القائمة» الدائم بجانب خانة الكتابة
        await bot.set_my_commands([
            BotCommand(command="start", description="القائمة الرئيسية 🎌"),
            BotCommand(command="games", description="الألعاب 🎮"),
            BotCommand(command="weekly", description="متصدرو الأسبوع 📅"),
            BotCommand(command="top", description="المتصدرون 🏆"),
            BotCommand(command="stats", description="إحصائياتي 📈"),
            BotCommand(command="lang", description="اللغة 🌐")])
        await bot.set_my_commands([
            BotCommand(command="start", description="Main menu 🎌"),
            BotCommand(command="games", description="Games 🎮"),
            BotCommand(command="weekly", description="Weekly board 📅"),
            BotCommand(command="top", description="Leaderboard 🏆"),
            BotCommand(command="stats", description="My stats 📈"),
            BotCommand(command="lang", description="Language 🌐")], language_code="en")
    except Exception as e:  # noqa: BLE001
        log.warning("set_my_commands failed: %s", e)
    try:   # أوامر المجموعات تظهر في قائمة «/» داخل المجموعات فقط
        from aiogram.types import BotCommandScopeAllGroupChats
        await bot.set_my_commands([
            BotCommand(command="play", description="ابدأ لعبة جماعية 🎮"), BotCommand(command="quiz", description="أسئلة عامة 🎯"),
            BotCommand(command="sudden", description="الموت المفاجئ ☠️"), BotCommand(command="gtop", description="متصدرو المجموعة 🏆"),
            BotCommand(command="gstop", description="إيقاف اللعبة ⛔")], scope=BotCommandScopeAllGroupChats())
        await bot.set_my_commands([
            BotCommand(command="play", description="Start a group game 🎮"), BotCommand(command="quiz", description="General quiz 🎯"),
            BotCommand(command="sudden", description="Sudden death ☠️"), BotCommand(command="gtop", description="Group leaderboard 🏆"),
            BotCommand(command="gstop", description="Stop the game ⛔")], scope=BotCommandScopeAllGroupChats(), language_code="en")
    except Exception as e:  # noqa: BLE001
        log.warning("group commands failed: %s", e)
    try:   # اسم البوت لروابط الشطرنج (startapp)
        from .chess_bot import set_username as chess_username
        chess_username((await bot.get_me()).username)
    except (TelegramNetworkError, TelegramServerError, TelegramRetryAfter, asyncio.TimeoutError, OSError):
        log.warning("chess: bot username not known yet")
    from .expiry import restore as restore_deletes
    from .activegames import sweep as close_dead_games
    resumed = set()
    for hook in (ctx.mafia_resume, ctx.spy_resume):
        resumed |= await hook(bot) if hook else set()   # المافيا: تُستأنف من بداية ليلتها
    await close_dead_games(bot, db, resumed)                                  # ألعاب ماتت مع إعادة التشغيل: تُغلق بإعلان
    restored = await restore_deletes(bot)                           # يكمل الحذف المؤجل اللي كان قبل إعادة التشغيل
    if restored:
        log.info("resumed %d scheduled deletions", restored)
    await start_chess_web(bot, ctx)                                 # خادم صفحة الشطرنج (Mini App)
    from .group_daily import daily_loop
    ctx.tasks.append(asyncio.create_task(daily_loop(bot, ctx)))   # سؤال اليوم في المجموعات المفعّلة
    from .absence import absence_loop
    ctx.tasks.append(asyncio.create_task(absence_loop(bot, ctx)))   # تنبيه الغائبين (إن فعّله المالك)
    from .memwatch import memory_loop
    ctx.tasks.append(asyncio.create_task(memory_loop(lambda text: _tell_owners(bot, ctx, text))))   # تنبيه قرب نفاد الذاكرة
    ctx.tasks.append(asyncio.create_task(growth_loop(bot, ctx)))   # لقطة يومية لعدد مشتركي القناة
    ctx.tasks.append(asyncio.create_task(reminder_loop(bot, ctx)))   # تذكير يومي اختياري
    from .weekly import weekly_loop
    ctx.tasks.append(asyncio.create_task(weekly_loop(bot, ctx)))   # أسبوعيات المجموعات (كل أحد)
    ctx.tasks.append(asyncio.create_task(auto_fetch_images(bot, ctx)))   # جلب أسئلة الصور تلقائيًا بعد التحديث
    ctx.tasks.append(asyncio.create_task(backup_loop(bot, ctx)))   # نسخة احتياطية يومية تلقائية
    from .train_board import train_board_loop
    ctx.tasks.append(asyncio.create_task(train_board_loop(ctx.db)))   # متصدرو البوت داخل قطار المجرة (اختياري)
    dp = build_dispatcher(ctx)
    await dp.start_polling(
        bot, allowed_updates=dp.resolve_used_update_types(),
        backoff_config=BackoffConfig(min_delay=0.2, max_delay=1.5, factor=1.3, jitter=0.1))   # إعادة اتصال أسرع (الافتراضي حتى 5ث)
