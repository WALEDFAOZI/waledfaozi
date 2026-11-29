"""صورة السالفة لمن هو داخل السالفة (في الخاص): علم الدولة، أو صورة الحيوان/اللاعب من ويكيبيديا، أو صورة شخصية الأنمي من AniList.

نرسل رابط الصورة لتليجرام ليجلبها بنفسه. أي فشل (لا إنترنت، لا صورة) يرجع None فيصل النص وحده بلا تعطيل اللعبة.
"""
from __future__ import annotations

import asyncio
import logging
from urllib.parse import quote

log = logging.getLogger(__name__)

WIKI_URL = "https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
ANILIST_URL = "https://graphql.anilist.co"
ANILIST_QUERY = "query($s:String){Character(search:$s){name{full} image{large}}}"
FLAG_URL = "https://flagcdn.com/w640/{code}.png"
TIMEOUT = 8
_cache: dict[tuple[str, str], str] = {}


async def fetch_json(url: str, payload: dict | None = None) -> dict:
    import aiohttp
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=TIMEOUT), headers={"User-Agent": "OtakuBot/1.0"}) as s:
        req = s.post(url, json=payload) if payload is not None else s.get(url)
        async with req as r:
            r.raise_for_status()
            return await r.json()


async def topic_image(char: dict) -> str | None:
    """رابط صورة السالفة، أو None إن لم نجد."""
    cat, en = char.get("cat", "anime"), char["en"]
    key = (cat, en)
    if key in _cache:
        return _cache[key]
    url = None
    try:
        if cat == "countries":
            url = FLAG_URL.format(code=char["code"]) if char.get("code") else None
        elif cat in ("animals", "players"):
            data = await fetch_json(WIKI_URL.format(title=quote((char.get("wiki") or en).replace(" ", "_"), safe="")))
            url = ((data.get("originalimage") or data.get("thumbnail") or {}).get("source"))
            thumb = (data.get("thumbnail") or {}).get("source")
            url = thumb or url                                      # المصغّرة أخف وأسرع على تليجرام
        else:
            data = await fetch_json(ANILIST_URL, {"query": ANILIST_QUERY, "variables": {"s": en}})
            url = (((data.get("data") or {}).get("Character") or {}).get("image") or {}).get("large")
    except (asyncio.TimeoutError, OSError, ValueError, Exception) as e:  # noqa: BLE001
        log.info("spy image lookup failed for %s: %s", en, e)
        return None
    if url and url.startswith("https://") and "questionmark" not in url and "default" not in url:
        _cache[key] = url
        return url
    return None
