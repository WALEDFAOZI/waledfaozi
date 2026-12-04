"""رسم الصور الثقيلة (بطاقات النتائج) واحدة في كل مرة: يمنع تراكم قمم الذاكرة عند انتهاء عدة ألعاب معًا."""
from __future__ import annotations

import asyncio

_SLOT: tuple[asyncio.AbstractEventLoop, asyncio.Semaphore] | None = None


def _slot() -> asyncio.Semaphore:
    global _SLOT
    loop = asyncio.get_running_loop()
    if _SLOT is None or _SLOT[0] is not loop:           # البوت يعيد تشغيل الحلقة بعد أي انهيار
        _SLOT = (loop, asyncio.Semaphore(1))
    return _SLOT[1]


def _trim() -> None:
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:  # noqa: BLE001 - غير متاح خارج glibc: لا يهم
        pass


RENDER_TIMEOUT = 45          # لا ينتظر أي نداء رسمًا عالقًا إلى الأبد: بعدها TimeoutError ويتحرر الدور للتالي


async def render(fn, *args, **kw):
    async with _slot():
        try:
            return await asyncio.wait_for(asyncio.to_thread(fn, *args, **kw), RENDER_TIMEOUT)
        finally:
            _trim()
