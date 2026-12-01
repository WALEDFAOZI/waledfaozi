"""تنبيه المالك بأي خطأ داخلي: يصله في الخاص ملخص قصير (أين، نوع الخطأ، نهاية التتبّع) بدل أن يبحث في سجل التشغيل.

لا يرسل التنبيه نفسه أكثر من مرة كل دقيقتين (حتى لا تُغرق الأخطاء المتكررة الخاص)، ولا يرمي هو نفسه أي خطأ.
"""
from __future__ import annotations

import html
import logging
import time
import traceback

log = logging.getLogger(__name__)

_LAST: dict[str, float] = {}
GAP = 120                       # ثانية بين تنبيهين متطابقين
MAX_TB = 900                    # أقصى طول لنهاية التتبّع


def _short_tb(exc: BaseException) -> str:
    tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    return tb[-MAX_TB:]


async def report(bot, ctx, where: str, exc: BaseException | None = None, extra: str = "") -> bool:
    """يرسل تنبيه خطأ لمالكي البوت. يرجع True إن أُرسل لأحدهم."""
    try:
        sig = f"{where}|{type(exc).__name__ if exc else ''}|{str(exc)[:60] if exc else extra[:40]}"
        now = time.monotonic()
        if now - _LAST.get(sig, -1e9) < GAP:
            return False
        _LAST[sig] = now
        body = f"⚠️ <b>خطأ في البوت</b>\n📍 {html.escape(where)}"
        if extra:
            body += f"\n{html.escape(extra)[:300]}"
        if exc is not None:
            body += f"\n<code>{html.escape(type(exc).__name__)}: {html.escape(str(exc))[:250]}</code>"
            body += f"\n<pre>{html.escape(_short_tb(exc))}</pre>"
        sent = False
        for owner in ctx.owner_ids():
            try:
                await bot.send_message(owner, body[:3900], parse_mode="HTML")
                sent = True
            except Exception:  # noqa: BLE001
                pass
        return sent
    except Exception:  # noqa: BLE001
        log.exception("error report failed")
        return False
