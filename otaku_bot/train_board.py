"""متصدرو البوت داخل لعبة «قطار المجرة»: البوت يرسل لقطة (اسم العرض والنتيجة فقط) إلى Supabase، واللعبة تقرأها.

يعمل فقط إذا وُضع SUPABASE_URL و SUPABASE_SECRET في بيئة البوت. المخفيّون من المتصدرين والأدمن لا يُرسلون.
المفتاح السرّي يبقى في بيئة البوت وحدها، ولا يدخل اللعبة ولا المستودع.
"""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timezone

import aiohttp

from . import board

log = logging.getLogger(__name__)

EVERY = 600
KINDS = (("q", "الاختبار"), ("s", "الموت المفاجئ"), ("tf", "صح أم غلط"), ("ord", "رتّب بالسنة"),
         ("char", "الشخصية"), ("quote", "الاقتباس"))


def snapshot(db, limit: int = 10) -> dict:
    kinds = []
    for key, title in KINDS:
        rows = db.board(key, None, limit)
        if rows:
            kinds.append({"k": key, "t": title, "rows": [
                {"n": board.clean(r["name"]), "s": round(float(r["score"]), 1) if key == "q" else int(r["score"])}
                for r in rows]})
    return {"kinds": kinds}


async def publish(db, url: str, secret: str) -> int:
    """يرفع اللقطة (إدراج أو تحديث لصف واحد). يرجع رمز HTTP."""
    headers = {"apikey": secret, "Prefer": "resolution=merge-duplicates,return=minimal"}
    if secret.startswith("eyJ"):                      # المفتاح القديم (service_role) يحتاج الترويسة أيضًا
        headers["Authorization"] = f"Bearer {secret}"
    row = {"id": "bot", "data": snapshot(db), "updated": datetime.now(timezone.utc).isoformat()}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as s:
        async with s.post(url.rstrip("/") + "/rest/v1/leaderboard", json=row, headers=headers) as r:
            return r.status


async def train_board_loop(db) -> None:
    url, secret = os.getenv("SUPABASE_URL", "").strip(), os.getenv("SUPABASE_SECRET", "").strip()
    if not url or not secret:
        return
    while True:
        try:
            status = await publish(db, url, secret)
            if status >= 300:
                log.warning("train leaderboard not published: HTTP %s", status)
        except Exception as e:                        # لا يُسقط البوت مهما حدث
            log.warning("train leaderboard not published: %s", type(e).__name__)
        await asyncio.sleep(EVERY)
