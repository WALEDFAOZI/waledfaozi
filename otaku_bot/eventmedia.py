"""صور الأحداث (طرد، قتل، بطاقات الأدوار...) للرسائل الخاصة: صورة بتعليق، وعند أي فشل يصل النص وحده.
المعرّف المحفوظ في تليجرام يُعاد استعماله فلا تُرفع الصورة كل مرة. للعربي فقط (الصور نصوصها عربية).
"""
from __future__ import annotations

from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import BufferedInputFile

from . import photoids
from .live import fit

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def photo(name):
    """ملف الصورة (events/x.jpg أو roles/x.jpg) أو بايتات مولَّدة؛ None إن لم توجد."""
    return photoids.media(name)


async def send(bot: Bot, uid: int, text: str, photo_name=None, markup=None, protect: bool = True) -> bool:
    for _ in range(2):
        pic = photo(photo_name)
        if pic is None:
            break
        try:
            sent = await bot.send_photo(uid, pic, caption=fit(text), parse_mode="HTML", protect_content=protect, reply_markup=markup)
            if sent.photo and isinstance(photo_name, str):
                photoids.put(photo_name, sent.photo[-1].file_id)
            return True
        except TelegramAPIError:
            if isinstance(pic, str) and isinstance(photo_name, str):
                photoids.forget(photo_name)                 # المعرّف القديم مرفوض: نعيد المحاولة برفع الملف
                continue
            break
    try:
        await bot.send_message(uid, text, parse_mode="HTML", protect_content=protect, reply_markup=markup)
        return True
    except TelegramAPIError:
        return False
