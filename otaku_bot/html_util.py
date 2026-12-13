"""هروب HTML (نسخة مستقلة لتجنّب الاستيراد الدائري)."""
import html
import re


def esc(text: str) -> str:
    return html.escape(text or "", quote=False)


FSI, PDI = "⁨", "⁩"


ZW = "\u200b"


def unlink(text: str) -> str:
    """يمنع تليجرام من تحويل الاسم إلى رابط (@يوزر، #وسم، $، /أمر، نطاق site.com، رقم هاتف): يبقى نصًا فقط."""
    t = (text or "")
    for ch in "@#$/":
        t = t.replace(ch, ch + ZW)
    t = re.sub(r"(?<=\w)\.(?=\w)", "." + ZW, t)
    return re.sub(r"\d{5,}", lambda m: ZW.join(m.group()[i:i + 3] for i in range(0, len(m.group()), 3)), t)


def esc_name(text: str) -> str:
    """اسم لاعب داخل جملة: يُعزل اتجاهه (FSI/PDI) فلا يقلب ترتيب الجملة العربية حين يكون الاسم إنجليزيًا، ولا يصير رابطًا."""
    return FSI + esc(unlink(text)) + PDI
