"""يسجّل كيف انتهى التشغيل السابق، ليعرف المالك سبب إعادة التشغيل: انهيار (مع التتبّع)، أو قتل من الخارج (غالبًا نفاد الذاكرة)، أو إيقاف نظيف."""
from __future__ import annotations

import os
import time
import traceback
from pathlib import Path

MAX_TB = 1500
STARTED = time.time()


def _paths(db_path: str) -> tuple[Path, Path]:
    d = Path(db_path).resolve().parent
    return d / ".bot_running", d / ".bot_last_crash"


def rss_mb() -> int:
    try:
        with open("/proc/self/status", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) // 1024
    except OSError:
        pass
    return 0


def begin(db_path: str) -> str | None:
    """عند التشغيل: يرجع وصف نهاية التشغيل السابق إن لم تكن نظيفة، ثم يكتب علامة التشغيل الجديدة."""
    running, crash = _paths(db_path)
    note = None
    try:
        if running.exists():
            since = running.read_text(encoding="utf-8").strip()
            if crash.exists():
                note = "💥 انهار البوت وأعاد تشغيل نفسه:\n" + crash.read_text(encoding="utf-8")[-MAX_TB:]
            else:
                note = ("⚠️ البوت توقف فجأة بدون خطأ في الكود (غالبًا قتله النظام لنفاد الذاكرة، أو انقطعت الاستضافة).\n"
                        f"آخر تشغيل بدأ: {since}")
        crash.unlink(missing_ok=True)
        running.write_text(time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()) + f" pid={os.getpid()}", encoding="utf-8")
    except OSError:
        pass
    return note


def crashed(db_path: str) -> None:
    _, crash = _paths(db_path)
    try:
        crash.write_text(traceback.format_exc()[-MAX_TB:], encoding="utf-8")
    except OSError:
        pass


def end(db_path: str) -> None:
    """إيقاف نظيف (SIGTERM/Ctrl+C): نحذف العلامة فلا يُعدّ التشغيل التالي انهيارًا."""
    running, crash = _paths(db_path)
    for p in (running, crash):
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass
