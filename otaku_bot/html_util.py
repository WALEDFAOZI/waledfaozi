"""هروب HTML (نسخة مستقلة لتجنّب الاستيراد الدائري)."""
import html


def esc(text: str) -> str:
    return html.escape(text or "", quote=False)


FSI, PDI = "⁨", "⁩"


def esc_name(text: str) -> str:
    """اسم لاعب داخل جملة: يُعزل اتجاهه (FSI/PDI) فلا يقلب ترتيب الجملة العربية حين يكون الاسم إنجليزيًا."""
    return FSI + esc(text) + PDI
