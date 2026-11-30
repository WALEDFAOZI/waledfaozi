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


def _has_glyph(f, ch: str) -> bool:
    """هل الخط يرسم هذا الحرف فعلًا (لا مربع «غير موجود»)؟"""
    if ch.isspace():
        return True
    try:
        m, nd = f.getmask(ch), f.getmask("\uFFFF")
        return m.getbbox() is not None and (m.size, bytes(m)) != (nd.size, bytes(nd))
    except Exception:  # noqa: BLE001
        return False


def _safe_name(name: str, i: int, limit: int = 20) -> str:
    """الاسم كما هو قدر الإمكان: الزخارف الرياضية (𝐙𝐄𝐑𝟎) تتحول لحروف عادية (NFKC)، ويُقصّ الطويل بـ«…».
    الرموز التي لا يدعمها أي خط تُحذف عند الرسم (في _draw_name)، ولو فرغ الاسم يظهر رمز بدل «لاعب n»."""
    import unicodedata
    n = " ".join(unicodedata.normalize("NFKC", name or "").split())
    if not n:
        return "★"
    return n if len(n) <= limit else n[: limit - 1].rstrip() + "…"


def _draw_name(c: Canvas, center: tuple[float, float], name: str, size: float, max_w: float, fill, stroke: int = 3) -> None:
    """يرسم الاسم بتسلسل خطوط: العربي/اللاتيني أولًا ثم الياباني للرموز. ما لا يدعمه أي خط يُحذف؛ وإن لم يبقَ شيء يُرسم «★»."""
    from .art import font as _font, has_jp, shape
    kinds = ["ar"] + (["jp"] if has_jp() else [])
    sz = size
    while True:
        fonts = {k: _font(k, sz) for k in kinds}
        runs: list[tuple[str, str]] = []                      # (خط، نص)
        for ch in name:
            k = next((k for k in kinds if _has_glyph(fonts[k], ch)), None)
            if k is None:
                continue
            if runs and runs[-1][0] == k:
                runs[-1] = (k, runs[-1][1] + ch)
            else:
                runs.append((k, ch))
        if not runs:
            runs = [("ar", "★" if _has_glyph(fonts["ar"], "★") else "•")]
        rtl = any("\u0600" <= ch <= "\u06FF" for ch in name)
        texts = [(k, shape(t) if k == "ar" else t) for k, t in runs]
        widths = [fonts[k].getlength(t) / S for k, t in texts]
        total = sum(widths)
        if total <= max_w or sz <= 14:
            break
        sz -= 2
    order = list(range(len(texts)))
    if rtl:
        order.reverse()                                       # الاسم العربي: يبدأ من اليمين
    x = center[0] - total / 2
    for idx in order:
        k, t = texts[idx]
        c.d.text((x * S, center[1] * S), t, font=fonts[k], fill=fill, anchor="lm", stroke_width=int(stroke * S),
                 stroke_fill=BLACK)
        x += widths[idx]


# ألوان البطاقة حسب الفائز: المواطنون أزرق هادئ بلمسة ذهبية، المافيا أحمر داكن، وغير ذلك بنفسجي
THEMES = {"town": ((14, 38, 92), (30, 150, 175)), "mafia": ((14, 8, 18), (150, 24, 44)),
          "solo": ((30, 12, 60), (120, 50, 160)), "draw": ((30, 30, 48), (95, 95, 125))}
ROLE_FILL = {"mafia": (200, 40, 60), "special": (55, 110, 215), "citizen": (95, 90, 120)}


def make_mafia_card(title: str, rows: list[tuple[str, str, str]], footer: str = "", cta: str = "العبها مع رفاقك",
                    handle: str = "@Otaku1GalaxyBot", winner: str = "mafia") -> bytes | None:
    """بطاقة نهاية المافيا: الفائز وأدوار اللاعبين. rows = [(الاسم، الدور، النوع: mafia|special|citizen)]. يرجع JPEG أو None."""
    try:
        if not find_font():
            return None
        n = len(rows)
        cols = 2 if n > 6 else 1
        per = (n + cols - 1) // cols
        row_h = 56
        top = 170                                           # بداية اللوحة
        panel_h = per * row_h + 28
        h = top + panel_h + 74                              # الحقوق في آخر الصورة
        c = Canvas(W, h, "mafia-result")
        top_c, bot_c = THEMES.get(winner, THEMES["draw"])
        c.gradient(top_c, bot_c)
        c.text((W / 2, 56), strip_emoji(title), "ar", 52, fill=PAPER, stroke=5, stroke_fill=BLACK)
        if footer:                                          # شارة عدد اللاعبين
            fw = c.text_width(strip_emoji(footer), "ar", 28) + 56
            c.d.rounded_rectangle(c.B((W / 2 - fw / 2, 100, W / 2 + fw / 2, 144)), radius=22 * S, fill=(255, 215, 90))
            c.text((W / 2, 122), strip_emoji(footer), "ar", 28, fill=(40, 22, 10))
        # اللوحة خلف الأسماء
        c.overlay(lambda d: d.rounded_rectangle(c.B((36, top, W - 36, top + panel_h)), radius=26 * S, fill=(0, 0, 0, 105),
                                                outline=(255, 255, 255, 60), width=2 * S))
        colw = (W - 72) / cols
        for i, (name, role, kind) in enumerate(rows):
            col, r = divmod(i, per)
            x0 = 36 + col * colw
            y = top + 14 + r * row_h + row_h / 2
            if r % 2 == 0:                                  # خطوط متناوبة لسهولة القراءة
                c.overlay(lambda d, x0=x0, y=y: d.rounded_rectangle(c.B((x0 + 10, y - 24, x0 + colw - 10, y + 24)), radius=14 * S,
                                                                    fill=(255, 255, 255, 18)))
            nm = _safe_name(name, i)
            pill_w = 132
            name_cx = x0 + 18 + (colw - pill_w - 56) / 2 + 4
            _draw_name(c, (name_cx, y), nm, 30, colw - pill_w - 70, PAPER)
            px = x0 + colw - 20 - pill_w / 2
            c.d.rounded_rectangle(c.B((px - pill_w / 2, y - 19, px + pill_w / 2, y + 19)), radius=19 * S,
                                  fill=ROLE_FILL.get(kind, ROLE_FILL["citizen"]), outline=BLACK, width=2 * S)
            rl = strip_emoji(role)[:10]
            c.text((px, y), rl, "ar", c.fit(rl, "ar", 25, pill_w - 20), fill=(255, 255, 255))
        c.text((W / 2, h - 32), handle, "display", 24, fill=PAPER, stroke=3, stroke_fill=BLACK, arabic=False)
        return c.jpeg(grain=0.03, quality=90)
    except Exception:  # noqa: BLE001 - البطاقة ميزة إضافية؛ لا تكسر اللعبة
        return None


def make_template_card(bg_path: str, rows: list[tuple[str, str, str]], stats: list[tuple[str, str]],
                       panel: tuple[int, int, int, int] = (60, 450, 1194, 1110), cta: str = "العبها مع رفاقك",
                       handle: str = "@Otaku1GalaxyBot") -> bytes | None:
    """بطاقة نهاية بخلفية جاهزة (إطار فيه لوحة فارغة): إحصاءات اللعبة ثم اللاعبون وأدوارهم وزر الدعوة داخل اللوحة.
    stats = [(العنوان، القيمة)] تظهر كشارات في أعلى اللوحة. يرجع JPEG أو None عند الفشل."""
    try:
        from PIL import Image
        if not find_font():
            return None
        bg = Image.open(bg_path).convert("RGB")
        w, h = bg.size
        c = Canvas(w, h, "template-result")
        c.img.paste(bg.resize((w * S, h * S)).convert("RGBA"))
        c.d = __import__("PIL.ImageDraw", fromlist=["ImageDraw"]).Draw(c.img)
        x0, y0, x1, y1 = panel
        n = len(rows)
        cols = 2 if n > 6 else 1
        per = (n + cols - 1) // cols
        # الإحصاءات: شارات متساوية العرض في أعلى اللوحة
        chip_h, chip_y = 76, y0 + 22
        if stats:
            gap = 18
            cw = (x1 - x0 - 60 - gap * (len(stats) - 1)) / len(stats)
            for i, (label, value) in enumerate(stats):
                cx0 = x0 + 30 + i * (cw + gap)
                c.d.rounded_rectangle(c.B((cx0, chip_y, cx0 + cw, chip_y + chip_h)), radius=22 * S,
                                      fill=(255, 215, 90), outline=BLACK, width=3 * S)
                c.text((cx0 + cw / 2, chip_y + 25), strip_emoji(value), "ar", 40, fill=(40, 22, 10))
                c.text((cx0 + cw / 2, chip_y + 56), strip_emoji(label), "ar", 23, fill=(70, 42, 12))
        list_top = chip_y + (chip_h + 16 if stats else 0)
        avail = y1 - 24 - list_top
        row_h = min(64.0, avail / per)                       # صفوف أصغر عند كثرة اللاعبين حتى تتسع كلها داخل اللوحة
        k = row_h / 60
        top = list_top + max(0, (avail - per * row_h) / 2)
        colw = (x1 - x0 - 60) / cols
        for i, (name, role, kind) in enumerate(rows):
            col, r = divmod(i, per)
            cx0 = x0 + 30 + col * colw
            y = top + r * row_h + row_h / 2
            if r % 2 == 0:
                c.overlay(lambda d, cx0=cx0, y=y: d.rounded_rectangle(c.B((cx0 + 6, y - row_h / 2 + 2, cx0 + colw - 6, y + row_h / 2 - 2)), radius=int(16 * k) * S,
                                                                      fill=(255, 255, 255, 22)))
            nm = _safe_name(name, i)
            pill_w = 150
            _draw_name(c, (cx0 + 16 + (colw - pill_w - 60) / 2, y), nm, 34 * k, colw - pill_w - 80, PAPER)
            px = cx0 + colw - 20 - pill_w / 2
            c.d.rounded_rectangle(c.B((px - pill_w / 2, y - 22 * k, px + pill_w / 2, y + 22 * k)), radius=int(22 * k) * S,
                                  fill=ROLE_FILL.get(kind, ROLE_FILL["citizen"]), outline=BLACK, width=2 * S)
            rl = strip_emoji(role)[:10]
            c.text((px, y), rl, "ar", c.fit(rl, "ar", 28 * k, pill_w - 24), fill=(255, 255, 255))
        c.text((w / 2, h - 30), handle, "display", 28, fill=PAPER, stroke=4, stroke_fill=BLACK, arabic=False)   # الحقوق في آخر الصورة
        return c.jpeg(grain=0.0, quality=90)
    except Exception:  # noqa: BLE001
        return None
