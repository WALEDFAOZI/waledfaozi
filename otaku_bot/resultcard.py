"""بطاقة نتيجة الألعاب الثنائية: اللوحة النهائية واسم الفائز، كصورة قابلة للمشاركة.

تُرسم بـ Pillow (نفس أسلوب باقي البطاقات). إن فشل الرسم لأي سبب ترجع None، ولا تتأثر اللعبة.
"""
from __future__ import annotations

from .art import BLACK, PAPER, S, Canvas, find_font
from .card import strip_emoji

W, H = 900, 520
RED = (226, 58, 70)
YELLOW = (255, 200, 60)
EMPTY = (235, 228, 240)
X_COLOR = (40, 40, 60)
O_COLOR = (230, 70, 110)


def _xo(c: Canvas, board: list) -> None:
    x0, y0, cell = 330, 96, 92
    for i in range(1, 3):
        c.d.line([((x0 + cell * i) * S, y0 * S), ((x0 + cell * i) * S, (y0 + 3 * cell) * S)], fill=BLACK, width=6 * S)
        c.d.line([(x0 * S, (y0 + cell * i) * S), ((x0 + 3 * cell) * S, (y0 + cell * i) * S)], fill=BLACK, width=6 * S)
    for i, v in enumerate(board):
        cx = x0 + (i % 3) * cell + cell / 2
        cy = y0 + (i // 3) * cell + cell / 2
        r = cell * 0.32
        if v == "X":
            c.d.line([((cx - r) * S, (cy - r) * S), ((cx + r) * S, (cy + r) * S)], fill=X_COLOR, width=12 * S)
            c.d.line([((cx + r) * S, (cy - r) * S), ((cx - r) * S, (cy + r) * S)], fill=X_COLOR, width=12 * S)
        elif v == "O":
            c.d.ellipse([((cx - r) * S, (cy - r) * S), ((cx + r) * S, (cy + r) * S)], outline=O_COLOR, width=12 * S)


def _c4(c: Canvas, grid: list) -> None:
    cell = 58
    x0, y0 = (W - 7 * cell) / 2, 84
    for r in range(6):
        for col in range(7):
            v = grid[r][col]
            cx = x0 + col * cell + cell / 2
            cy = y0 + (5 - r) * cell + cell / 2
            color = RED if v == "R" else YELLOW if v == "Y" else EMPTY
            rad = cell * 0.4
            c.d.ellipse([((cx - rad) * S, (cy - rad) * S), ((cx + rad) * S, (cy + rad) * S)], fill=color,
                        outline=BLACK, width=3 * S)


def make_match_card(kind: str, board, names: list[str], title: str, result: str, scores: str | None = None,
                    handle: str = "@Otaku1GalaxyBot") -> bytes | None:
    """بطاقة نتيجة مباراة. names = [اللاعب الأول، الثاني]. يرجع JPEG أو None عند الفشل."""
    try:
        if not find_font():
            return None
        c = Canvas(W, H, "result-" + kind)
        c.gradient((30, 14, 60), (255, 70, 120))
        c.text((W / 2, 42), strip_emoji(title), "ar", 46, fill=PAPER, stroke=5, stroke_fill=BLACK)
        if kind == "xo":
            _xo(c, board)
        elif kind == "c4":
            _c4(c, board)
        else:                                               # حجرة ورقة مقص والشطرنج: نتيجة نصية
            c.text((W / 2, 230), scores or "", "ar", 90, fill=PAPER, stroke=6, stroke_fill=BLACK)
        left, right = (names + ["", ""])[:2]
        name_y = 330 if kind in ("rps", "chess") else 250
        c.text((120 if kind == "c4" else 160, name_y), strip_emoji(left)[:18], "ar", 34, fill=PAPER, stroke=4, stroke_fill=BLACK)
        c.text((W - (120 if kind == "c4" else 160), name_y), strip_emoji(right)[:18], "ar", 34, fill=PAPER, stroke=4, stroke_fill=BLACK)
        c.text((W / 2, H - 66), strip_emoji(result), "ar", 50, fill=(255, 235, 140), stroke=6, stroke_fill=BLACK)
        c.text((W / 2, H - 22), handle, "display", 24, fill=PAPER, stroke=3, stroke_fill=BLACK, arabic=False)
        return c.jpeg(grain=0.03, quality=90)
    except Exception:  # noqa: BLE001 - البطاقة ميزة إضافية؛ لا تكسر اللعبة
        return None


def _safe_name(name: str, i: int, limit: int = 20) -> str:
    """اسم صالح للرسم: الزخارف (𝐙𝐄𝐑𝟎) تتحول لحروف عادية، وما لا يدعمه الخط يُحذف؛ ولو لم يبقَ شيء: «لاعب n»."""
    import re
    import unicodedata
    n = unicodedata.normalize("NFKC", name or "")
    n = re.sub(r"[^A-Za-z0-9\u0600-\u06FF \-_.]", "", n)          # لاتيني + أرقام + عربي فقط
    n = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", n)             # التشكيل والتطويل
    n = " ".join(n.split())
    if not n:
        return f"لاعب {i + 1}"
    return n if len(n) <= limit else n[: limit - 1].rstrip() + "…"


def make_mafia_card(title: str, rows: list[tuple[str, str, bool]], footer: str = "",
                    handle: str = "@Otaku1GalaxyBot") -> bytes | None:
    """بطاقة نهاية المافيا: الفائز وأدوار اللاعبين. rows = [(الاسم، الدور، هل من المافيا؟)]. يرجع JPEG أو None."""
    try:
        if not find_font():
            return None
        cols = 2 if len(rows) > 6 else 1
        per = (len(rows) + cols - 1) // cols
        h = 190 + per * 52 + 110
        c = Canvas(W, h, "mafia-result")
        c.gradient((20, 10, 40), (150, 30, 60))
        c.text((W / 2, 46), strip_emoji(title), "ar", 46, fill=PAPER, stroke=5, stroke_fill=BLACK)
        c.text((W / 2, 108), strip_emoji(footer), "ar", 30, fill=(255, 235, 140), stroke=4, stroke_fill=BLACK)
        for i, (name, role, mafia) in enumerate(rows):
            col, row = divmod(i, per)
            colc = W / 2 if cols == 1 else (W * 0.25 if col == 0 else W * 0.75)
            y = 170 + row * 52
            color = (255, 120, 130) if mafia else PAPER
            nm, rl = _safe_name(name, i), strip_emoji(role)[:10]
            c.text((colc - 85, y), nm, "ar", c.fit(nm, "ar", 30, 220), fill=color, stroke=4, stroke_fill=BLACK)
            c.text((colc + 135, y), rl, "ar", c.fit(rl, "ar", 28, 120), fill=color, stroke=4, stroke_fill=BLACK)
        if cols == 2:                                                       # خط فاصل بين العمودين
            c.d.line([(W / 2 * S, 150 * S), (W / 2 * S, (170 + per * 52 - 20) * S)], fill=(150, 90, 115), width=2 * S)
        c.text((W / 2, h - 50), strip_emoji("العبها مع رفاقك"), "ar", 40, fill=(255, 235, 140), stroke=5, stroke_fill=BLACK)
        c.text((W / 2, h - 18), handle, "display", 22, fill=PAPER, stroke=3, stroke_fill=BLACK, arabic=False)
        return c.jpeg(grain=0.03, quality=90)
    except Exception:  # noqa: BLE001 - البطاقة ميزة إضافية؛ لا تكسر اللعبة
        return None
