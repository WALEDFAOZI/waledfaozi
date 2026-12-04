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
    # التحويل لحروف عادية للزخارف الرياضية (𝐙𝐄𝐑𝟎) والحروف كاملة العرض فقط؛ الباقي (مثل ¯) يبقى كما هو
    n = "".join(unicodedata.normalize("NFKC", ch) if (0x1D400 <= ord(ch) <= 0x1D7FF or 0xFF01 <= ord(ch) <= 0xFF5E) else ch
                for ch in (name or ""))
    n = " ".join(n.split())
    if not n:
        return "★"
    return n if len(n) <= limit else n[: limit - 1].rstrip() + "…"


def _draw_name(c: Canvas, center: tuple[float, float], name: str, size: float, max_w: float, fill, stroke: int = 3) -> None:
    """يرسم الاسم بتسلسل خطوط: العربي/اللاتيني أولًا ثم الياباني للرموز. ما لا يدعمه أي خط يُحذف؛ وإن لم يبقَ شيء يُرسم «★»."""
    from .art import font as _font, has_jp, shape
    from .art import has_tj
    kinds = (["tj"] if has_tj() else []) + ["ar"] + (["jp"] if has_jp() else [])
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
            sk = next((k for k in kinds if _has_glyph(fonts[k], "★")), kinds[0])        # رمز بديل لاسم لا يُرسم
            runs = [(sk, "★" if _has_glyph(fonts[sk], "★") else "•")]
        rtl = any("\u0600" <= ch <= "\u06FF" for ch in name)
        texts = [(k, shape(t) if k in ("ar", "tj") else t) for k, t in runs]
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


ROLE_STYLE = {"mafia": ((176, 36, 56), (255, 130, 140)), "special": ((46, 104, 205), (140, 188, 255)),
              "citizen": ((78, 82, 118), (160, 166, 205))}       # (تعبئة الشارة، لون حدّها)


def make_template_card(bg_path: str, rows: list[tuple[str, str, str]], stats: list[tuple[str, str]],
                       panel: tuple[int, int, int, int] = (60, 450, 1194, 1110), cta: str = "",
                       handle: str = "@Otaku1GalaxyBot") -> bytes | None:
    """بطاقة نهاية بخلفية جاهزة (إطار فيه لوحة فارغة): إحصاءات اللعبة ثم اللاعبون وأدوارهم داخل اللوحة، والحقوق في آخر الصورة.
    stats = [(العنوان، القيمة)] شارات زجاجية في أعلى اللوحة. خط Tajawal المريح، وألوان هادئة. يرجع JPEG أو None."""
    try:
        from PIL import Image, ImageDraw
        from .art import has_tj
        if not find_font():
            return None
        kind_main = "tjx" if has_tj() else "ar"
        bg = Image.open(bg_path).convert("RGB")
        w, h = bg.size
        c = Canvas(1, 1, "template-result")                  # لا نحجز لوحة سوداء كاملة ثم نرميها: نبني اللوحة من الخلفية مباشرة
        c.w, c.h = w, h
        big = bg.resize((w * S, h * S))
        del bg
        c.img = big.convert("RGBA")
        del big
        c.d = ImageDraw.Draw(c.img)
        x0, y0, x1, y1 = panel
        n = len(rows)
        cols = 2 if n > 6 else 1
        per = (n + cols - 1) // cols
        gold, soft = (255, 214, 110), (226, 232, 248)
        # كل الأشكال الشفافة تُرسم على طبقة واحدة بحجم اللوحة (أخف بكثير في الذاكرة والزمن) ثم تُلصق مرة واحدة
        layer = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)

        def LB(box):
            a, b, cc, dd = box
            return ((a - x0) * S, (b - y0) * S, (cc - x0) * S, (dd - y0) * S)
        texts: list = []                                      # النصوص تُرسم بعد لصق الطبقة
        # الإحصاءات: شارات زجاجية متساوية العرض
        chip_h, chip_y = 82, y0 + 24
        if stats:
            gap = 20
            cw = (x1 - x0 - 64 - gap * (len(stats) - 1)) / len(stats)
            for i, (label, value) in enumerate(stats):
                cx0 = x0 + 32 + i * (cw + gap)
                ld.rounded_rectangle(LB((cx0, chip_y, cx0 + cw, chip_y + chip_h)), radius=26 * S,
                                     fill=(0, 0, 0, 120), outline=(255, 214, 110, 170), width=2 * S)
                texts.append(lambda cx0=cx0, cw=cw, value=value, label=label: (
                    c.text((cx0 + cw / 2, chip_y + 29), strip_emoji(value), kind_main, 40, fill=gold),
                    c.text((cx0 + cw / 2, chip_y + 62), strip_emoji(label), "tj" if has_tj() else "ar", 22, fill=soft)))
        list_top = chip_y + (chip_h + 22 if stats else 0)
        avail = y1 - 26 - list_top
        row_h = min(68.0, avail / per)                       # صفوف أصغر عند كثرة اللاعبين حتى تتسع كلها
        k = row_h / 64
        top = list_top + max(0, (avail - per * row_h) / 2)
        colw = (x1 - x0 - 64) / cols
        for i, (name, role, kind) in enumerate(rows):
            col, r = divmod(i, per)
            cx0 = x0 + 32 + col * colw
            y = top + r * row_h + row_h / 2
            inner = row_h - 10 * k
            ld.rounded_rectangle(LB((cx0 + 8, y - inner / 2, cx0 + colw - 8, y + inner / 2)), radius=int(18 * k) * S,
                                 fill=(255, 255, 255, 22 if r % 2 == 0 else 10))
            pill_w, pill_h = 156, 40 * k
            px = cx0 + colw - 22 - pill_w / 2
            fill, border = ROLE_STYLE.get(kind, ROLE_STYLE["citizen"])
            ld.rounded_rectangle(LB((px - pill_w / 2, y - pill_h / 2, px + pill_w / 2, y + pill_h / 2)), radius=int(pill_h / 2) * S,
                                 fill=fill + (235,), outline=border + (255,), width=2 * S)
            rl = strip_emoji(role)[:10]
            nm = _safe_name(name, i)
            texts.append(lambda px=px, y=y, rl=rl, k=k, cx0=cx0, nm=nm: (
                c.text((px, y), rl, kind_main, c.fit(rl, kind_main, 27 * k, pill_w - 26), fill=(255, 255, 255)),
                _draw_name(c, (cx0 + 22 + (colw - pill_w - 70) / 2, y), nm, 33 * k, colw - pill_w - 84, (255, 255, 255), stroke=0)))
        c.img.alpha_composite(layer, (x0 * S, y0 * S))
        c.d = ImageDraw.Draw(c.img)
        for draw in texts:
            draw()
        c.text((w / 2, h - 30), handle, "display", 26, fill=soft, stroke=3, stroke_fill=BLACK, arabic=False)   # الحقوق في آخر الصورة
        return c.jpeg(grain=0.0, quality=92)
    except Exception:  # noqa: BLE001
        return None


def make_spy_card(out_name: str, topic: str, outcome: str, rows: list[tuple[str, int, int | None]], round_no: int = 1,
                  labels: dict | None = None, handle: str = "@Otaku1GalaxyBot") -> bytes | None:
    """بطاقة نهاية «برا السالفة»: من كان برا السالفة، والسالفة، ما حدث له، ونقاط كل لاعب (والمجموع من الجولة الثانية).
    rows = [(الاسم، نقاط الجولة، المجموع أو None)]. labels: عناوين الحقول (عربي/إنجليزي). يرجع JPEG أو None."""
    try:
        from PIL import ImageDraw
        from .art import has_tj
        if not find_font():
            return None
        lb = {"title": "برا السالفة", "out": "برا السالفة", "topic": "السالفة", "round": "نقاط الجولة", "total": "المجموع",
              "none": "ما أحد أخذ نقاطًا هذه الجولة"} | (labels or {})
        kind_main = "tjx" if has_tj() else "ar"
        kind_soft = "tj" if has_tj() else "ar"
        w = 1000
        shown = rows[:10]
        n = len(shown)
        row_h = 62
        h = 120 + 150 + 110 + (60 + max(1, n) * row_h + 40) + 90
        c = Canvas(w, h, "spy-card")
        c.gradient((30, 14, 64), (24, 120, 150))
        gold, soft = (255, 214, 110), (226, 232, 248)
        layer = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)) if False else None
        c.text((w / 2, 62), strip_emoji(lb["title"]), kind_main, 56, fill=(255, 255, 255), stroke=0)
        # بطاقتا المعلومات
        y0 = 120
        cards = [(lb["out"], out_name), (lb["topic"], topic)]
        cw = (w - 100 - 24) / 2

        def glass(x0, y0_, x1, y1_, radius=28, fill=(0, 0, 0, 105), outline=(255, 255, 255, 70)):
            c.overlay(lambda d: d.rounded_rectangle(c.B((x0, y0_, x1, y1_)), radius=radius * S, fill=fill, outline=outline, width=2 * S))
        for i, (label, value) in enumerate(cards):
            x0 = 50 + i * (cw + 24)
            glass(x0, y0, x0 + cw, y0 + 150)
            c.text((x0 + cw / 2, y0 + 36), strip_emoji(label), kind_soft, 26, fill=gold)
            _draw_name(c, (x0 + cw / 2, y0 + 96), _safe_name(value, i, 40), 40, cw - 40, (255, 255, 255), stroke=0)
        # ما حدث
        oy = y0 + 150 + 22
        glass(50, oy, w - 50, oy + 76, radius=38, fill=(255, 214, 110, 235), outline=(255, 255, 255, 120))
        c.text((w / 2, oy + 38), strip_emoji(outcome)[:60], kind_main, c.fit(strip_emoji(outcome)[:60], kind_main, 30, w - 140),
               fill=(40, 22, 10))
        # النقاط
        py = oy + 76 + 26
        glass(50, py, w - 50, py + 60 + max(1, n) * row_h + 20)
        has_total = any(r[2] is not None for r in shown)
        c.text((330, py + 34), strip_emoji(lb["round"]), kind_soft, 24, fill=soft, anchor="mm")
        if has_total:
            c.text((130, py + 34), strip_emoji(lb["total"]), kind_soft, 24, fill=soft, anchor="mm")
        if not shown:
            c.text((w / 2, py + 60 + row_h / 2), lb["none"], kind_soft, 30, fill=soft)
        for i, (name, pts, total) in enumerate(shown):
            y = py + 60 + i * row_h + row_h / 2
            if i % 2 == 0:
                c.overlay(lambda d, y=y: d.rounded_rectangle(c.B((62, y - 27, w - 62, y + 27)), radius=18 * S, fill=(255, 255, 255, 20)))
            _draw_name(c, (690, y), _safe_name(name, i), 32, 400, (255, 255, 255), stroke=0)
            if has_total and total is not None:
                c.text((130, y), str(total), kind_main, 32, fill=soft)
            c.overlay(lambda d, y=y: d.rounded_rectangle(c.B((255, y - 21, 405, y + 21)), radius=21 * S, fill=(255, 214, 110, 235)))
            c.text((330, y), f"+{pts}" if pts else "0", kind_main, 28, fill=(40, 22, 10))
        c.text((w / 2, h - 40), handle, "display", 24, fill=soft, stroke=3, stroke_fill=BLACK, arabic=False)
        return c.jpeg(grain=0.0, quality=92)
    except Exception:  # noqa: BLE001
        return None
