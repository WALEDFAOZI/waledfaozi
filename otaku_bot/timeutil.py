from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

TZ_HOURS = 3  # توقيت مكة/الرياض


def _local(now: float) -> datetime:
    return datetime.fromtimestamp(now, timezone.utc) + timedelta(hours=TZ_HOURS)


def day_start(now: float | None = None) -> float:
    n = _local(now if now is not None else time.time())
    start = n.replace(hour=0, minute=0, second=0, microsecond=0)
    return (start - timedelta(hours=TZ_HOURS)).timestamp()


def week_start(now: float | None = None) -> float:
    """بداية الأسبوع: الأحد 00:00 بتوقيت مكة."""
    n = _local(now if now is not None else time.time())
    days = (n.weekday() + 1) % 7          # الأحد = 0
    start = (n - timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)
    return (start - timedelta(hours=TZ_HOURS)).timestamp()


def local_day(offset_days: int = 0, now: float | None = None) -> str:
    """تاريخ اليوم بتوقيت مكة بصيغة YYYY-MM-DD (offset_days سالب للأيام الماضية)."""
    return (_local(now if now is not None else time.time()) + timedelta(days=offset_days)).strftime("%Y-%m-%d")


def month_range(back: int = 0, now: float | None = None) -> tuple[str, str]:
    """أول وآخر يوم من شهر ميلادي: back=0 الحالي، 1 الماضي (بتوقيت مكة)."""
    n = _local(now if now is not None else time.time())
    y, m = n.year, n.month - back
    while m < 1:
        m += 12
        y -= 1
    first = datetime(y, m, 1)
    nxt = datetime(y + (m == 12), 1 if m == 12 else m + 1, 1)
    return first.strftime("%Y-%m-%d"), (nxt - timedelta(days=1)).strftime("%Y-%m-%d")


def week_first_day(now: float | None = None) -> str:
    return (datetime.fromtimestamp(week_start(now), timezone.utc) + timedelta(hours=TZ_HOURS)).strftime("%Y-%m-%d")
