"""صور الأحداث (طرد، قتل، بطاقات الأدوار...) للرسائل الخاصة: صورة بتعليق، وعند أي فشل يصل النص وحده.
المعرّف المحفوظ في تليجرام يُعاد استعماله فلا تُرفع الصورة كل مرة. للعربي فقط (الصور نصوصها عربية).
"""
from __future__ import annotations

from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import BufferedInputFile

from .live import fit

ASSETS = Path(__file__).resolve().parent.parent / "assets"
_FID: dict[str, str] = {}


def photo(name):
    """ملف الصورة (events/x.jpg أو roles/x.jpg) أو بايتات مولَّدة؛ None إن لم توجد."""
    if not name:
        return None
    if isinstance(name, bytes):
        return BufferedInputFile(name, "card.jpg")
    if name in _FID:
        return _FID[name]
    f = ASSETS / name if name.startswith("roles/") else ASSETS / "events" / name
    return BufferedInputFile(f.read_bytes(), name.replace("/", "_")) if f.is_file() else None


async def send(bot: Bot, uid: int, text: str, photo_name=None, markup=None, protect: bool = True) -> bool:
    pic = photo(photo_name)
    if pic is not None:
        try:
            sent = await bot.send_photo(uid, pic, caption=fit(text), parse_mode="HTML", protect_content=protect, reply_markup=markup)
            if sent.photo and isinstance(photo_name, str):
                _FID[photo_name] = sent.photo[-1].file_id
            return True
        except TelegramAPIError:
            pass
    try:
        await bot.send_message(uid, text, parse_mode="HTML", protect_content=protect, reply_markup=markup)
        return True
    except TelegramAPIError:
        return False
