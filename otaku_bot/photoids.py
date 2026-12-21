"""معرّفات صور تليجرام (file_id) المشتركة: تُحفظ بعد أول رفع وتبقى بعد إعادة التشغيل، فلا تُقرأ الصورة من القرص ولا تُرفع ثانيةً.
الإرسال من الملف يتم بمسار (FSInputFile) فلا تبقى بايتات الصورة في الذاكرة."""
from __future__ import annotations

from pathlib import Path

from aiogram.types import FSInputFile

ASSETS = Path(__file__).resolve().parent.parent / "assets"
KEY = "fid:{name}"
_FID: dict[str, str] = {}
_db = [None]


def _stamp(name: str) -> str:
    """بصمة محتوى الملف: إن تغيّرت الصورة على القرص لا نستعمل معرّفها القديم المحفوظ في تليجرام."""
    import hashlib
    try:
        f = path(name)
        return hashlib.md5(f.read_bytes()).hexdigest()[:10] if f.is_file() else ""
    except OSError:
        return ""


def bind(db) -> None:
    """يربط قاعدة البيانات مرة واحدة ويحمّل المعرّفات المحفوظة."""
    if _db[0] is db:
        return
    _db[0] = db
    for k, v in list(getattr(db, "_settings", {}).items()):
        if k.startswith("fid:") and v and "|" in v:
            fid, _, st = v.rpartition("|")
            if fid and st == _stamp(k[4:]):              # صورة تغيّرت: يُرفع الملف الجديد بدل المعرّف القديم
                _FID[k[4:]] = fid


def get(name: str) -> str | None:
    return _FID.get(name)


def put(name: str, fid: str) -> None:
    if _FID.get(name) == fid:
        return
    _FID[name] = fid
    if _db[0] is not None:
        try:
            _db[0].set_setting(KEY.format(name=name), f"{fid}|{_stamp(name)}")
        except Exception:  # noqa: BLE001  الحفظ تحسين فقط
            pass


def forget(name: str) -> None:
    """معرّف لم يعد صالحًا (مثلًا تغيّر توكن البوت): نمسحه ليُرفع الملف من جديد."""
    _FID.pop(name, None)
    if _db[0] is not None:
        try:
            _db[0].set_setting(KEY.format(name=name), "")
        except Exception:  # noqa: BLE001
            pass


def path(name: str) -> Path:
    return ASSETS / name if name.startswith("roles/") else ASSETS / "events" / name


def media(name):
    """المعرّف المحفوظ، وإلا مسار الملف (بلا قراءته في الذاكرة)؛ None إن لم توجد. يقبل بايتات مولَّدة."""
    if not name:
        return None
    if isinstance(name, bytes):
        from aiogram.types import BufferedInputFile
        return BufferedInputFile(name, "card.jpg")
    if name in _FID:
        return _FID[name]
    f = path(name)
    return FSInputFile(f, filename=name.replace("/", "_")) if f.is_file() else None
