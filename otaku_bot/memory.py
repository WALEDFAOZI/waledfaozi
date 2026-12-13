"""ذاكرة البوت بين إعادة التشغيل: ربط منشورات القناة بتعليقاتها، وآخر رد في كل خيط، والحذف المؤجل.

تُحفظ في الإعدادات الدائمة (قاعدة البيانات) وتُحتفظ يوماً كاملاً. بعد التحديث يتعرف البوت على الرسائل القديمة.
"""
from __future__ import annotations

import json
import time

KEEP_SECS = 86400          # يوم كامل
POST_ROOT_KEY = "mem:post_root"
ANCHOR_KEY = "mem:bot_anchor"          # أول رسالة للبوت تحت كل منشور (احتياط للتعليقات)
PENDING_KEY = "mem:pending_deletes"


def _load(db, key: str) -> dict:
    try:
        return json.loads(db.get_setting(key) or "{}")
    except ValueError:
        return {}


def _save(db, key: str, data: dict) -> None:
    now = time.time()
    data = {k: v for k, v in data.items() if now - v[-1] <= KEEP_SECS}   # نحذف الأقدم من يوم
    db.set_setting(key, json.dumps(data, ensure_ascii=False))


def remember(db, key: str, id_key: str, value: tuple) -> None:
    """يحفظ قيمة (رقمين) تحت مفتاح نصي، ويحدّث وقتها."""
    data = _load(db, key)
    data[id_key] = [*value, time.time()]
    _save(db, key, data)


def recall(db, key: str) -> dict[str, tuple]:
    """كل القيم المحفوظة خلال يوم، بالشكل {المفتاح: (رقم، رقم)}."""
    now = time.time()
    return {k: (v[0], v[1]) for k, v in _load(db, key).items() if now - v[-1] <= KEEP_SECS}


def key_of(a: int, b: int) -> str:
    return f"{a}|{b}"


def split_key(k: str) -> tuple[int, int]:
    a, b = k.split("|")
    return int(a), int(b)
