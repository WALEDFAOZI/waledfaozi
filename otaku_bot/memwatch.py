"""تنبيه المالك عندما تقترب الذاكرة من سقف الاستضافة (قبل أن يقتل النظام البوت)."""
from __future__ import annotations

import asyncio
import gc
import logging
import os
from pathlib import Path

from . import runguard

log = logging.getLogger(__name__)
CHECK_SECS = 60
REALERT_SECS = 30 * 60


def limit_mb() -> int | None:
    """سقف ذاكرة الحاوية بالميجابايت إن عُرف."""
    for f in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            lim = int(Path(f).read_text().strip())
            if 0 < lim < 64 * 1024 ** 3:
                return lim // (1024 * 1024)
        except (OSError, ValueError):
            continue
    return None


ALERT_DEFAULT_MB = 300


def threshold_mb() -> int:
    """MEM_ALERT_MB إن حُدّد، وإلا 300MB (أو 85% من السقف إن كان السقف المعروف 300MB فأقل)."""
    v = os.getenv("MEM_ALERT_MB", "").strip()
    if v.isdigit():
        return int(v)
    lim = limit_mb()
    return min(ALERT_DEFAULT_MB, int(lim * 0.85)) if lim and lim <= ALERT_DEFAULT_MB else ALERT_DEFAULT_MB


def trim() -> None:
    gc.collect()
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass


async def memory_loop(notify) -> None:
    """notify: async (text) -> None. ينبّه مرة كل نصف ساعة كحد أقصى، ويحاول تحرير الذاكرة أولًا."""
    last = -1e9
    loop = asyncio.get_running_loop()
    base = runguard.rss_mb()                              # الذاكرة عند التشغيل: الفرق عنها هو ما استهلكه الاستخدام
    while True:
        await asyncio.sleep(CHECK_SECS)
        used, thr = runguard.rss_mb(), threshold_mb()
        if used < thr:
            continue
        trim()
        after = runguard.rss_mb()
        if after < thr or loop.time() - last < REALERT_SECS:
            continue
        last = loop.time()
        lim = limit_mb()
        try:
            await notify(f"🧠 تنبيه الذاكرة: {after} MB" + (f" من {lim} MB" if lim else "")
                         + f" (حد التنبيه {thr} MB، عند التشغيل {base} MB).\nقد يقتل النظام البوت قريبًا. جرّب CARD_SCALE=1 أو ترقية الخطة.")
        except Exception:  # noqa: BLE001
            log.exception("memory alert failed")
