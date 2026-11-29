"""Generate crisp high-resolution PIL textures for Diorama #9:
Steampunk Floating Island Botanical Glasshouse Conservatory & Moored Airship.
Uses C:\\Windows\\Fonts\\msyhbd.ttc for all CJK/mixed text (zero tofu boxes).
"""

import os as _os, sys as _sys
_REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
if _REPO_ROOT not in _sys.path:
    _sys.path.insert(0, _REPO_ROOT)
try:
    from common.font_fallback import install_font_fallback as _install_font_fallback
    _install_font_fallback()
except Exception:
    pass

import math
import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(OUT_DIR, exist_ok=True)

FONT_CJK = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_SERIF_CANDIDATES = [
    r"C:\Windows\Fonts\georgiab.ttf",
    r"C:\Windows\Fonts\timesbd.ttf",
    FONT_CJK,
]


def load_font(size: int, cjk: bool = True) -> ImageFont.FreeTypeFont:
    if cjk:
        return ImageFont.truetype(FONT_CJK, size)
    for path in FONT_SERIF_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.truetype(FONT_CJK, size)


def add_subtle_grain(img: Image.Image, strength: int = 8, seed: int = 42) -> Image.Image:
    rng = random.Random(seed)
    w, h = img.size
    noise = Image.new("RGB", (w // 2, h // 2))
    px = noise.load()
    for y in range(h // 2):
        for x in range(w // 2):
            v = 128 + rng.randint(-strength, strength)
            px[x, y] = (v, v, v)
    noise = noise.resize((w, h), Image.Resampling.BILINEAR)
    base = img.convert("RGB")
    bp = base.load()
    np = noise.load()
    for y in range(h):
        for x in range(w):
            r, g, b = bp[x, y]
            dv = np[x, y][0] - 128
            bp[x, y] = (
                max(0, min(255, r + dv)),
                max(0, min(255, g + dv)),
                max(0, min(255, b + dv)),
            )
    return base


def draw_centered_text(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill, stroke_width=0, stroke_fill=None):
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = cx - tw / 2 - bbox[0]
    y = cy - th / 2 - bbox[1]
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)


def draw_gear_icon(draw: ImageDraw.ImageDraw, cx: float, cy: float, r_outer: float, r_inner: float, teeth: int, fill, outline=None, width=2):
    pts = []
    for i in range(teeth * 2):
        a0 = (i / (teeth * 2)) * 2 * math.pi
        a1 = ((i + 0.45) / (teeth * 2)) * 2 * math.pi
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + r * math.cos(a0), cy + r * math.sin(a0)))
        pts.append((cx + r * math.cos(a1), cy + r * math.sin(a1)))
    draw.polygon(pts, fill=fill, outline=outline)
    r_hole = r_inner * 0.42
    draw.ellipse((cx - r_hole, cy - r_hole, cx + r_hole, cy + r_hole), fill=(35, 25, 16), outline=outline, width=width)


def make_plaque_conservatory():
    """Engraved antique brass conservatory nameplate."""
    w, h = 1024, 384
    img = Image.new("RGB", (w, h), (44, 32, 18))
    draw = ImageDraw.Draw(img)

    # Brushed antique bronze vertical gradient
    for y in range(h):
        t = y / (h - 1)
        curve = math.sin(t * math.pi)
        r = int(42 + 26 * curve)
        g = int(31 + 20 * curve)
        b = int(17 + 11 * curve)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Outer beveled brass frame
    gold_hi = (236, 198, 108)
    gold_mid = (196, 152, 66)
    gold_dk = (120, 88, 36)
    draw.rectangle([10, 10, w - 11, h - 11], outline=gold_hi, width=8)
    draw.rectangle([22, 22, w - 23, h - 23], outline=gold_dk, width=3)
    draw.rectangle([30, 30, w - 31, h - 31], outline=gold_mid, width=4)

    # Corner Victorian filigree arcs and brass rivets
    rivet_pts = [(56, 56), (w - 56, 56), (56, h - 56), (w - 56, h - 56)]
    for rx, ry in rivet_pts:
        draw.ellipse([rx - 14, ry - 14, rx + 14, ry + 14], fill=gold_mid, outline=gold_dk, width=3)
        draw.ellipse([rx - 8, ry - 9, rx + 5, ry + 4], fill=gold_hi)

    # Decorative side gear & leaf flourishes
    draw_gear_icon(draw, 118, h // 2, 34, 25, 10, fill=gold_mid, outline=gold_hi, width=2)
    draw_gear_icon(draw, w - 118, h // 2, 34, 25, 10, fill=gold_mid, outline=gold_hi, width=2)

    # Horizontal divider with diamond center
    div_y = 248
    draw.line([(165, div_y), (w - 165, div_y)], fill=gold_mid, width=3)
    draw.polygon([(w // 2, div_y - 10), (w // 2 + 16, div_y), (w // 2, div_y + 10), (w // 2 - 16, div_y)], fill=gold_hi)

    # Main Chinese title + English title (all via msyhbd.ttc for zero tofu boxes)
    f_cn = load_font(86, cjk=True)
    f_en = load_font(44, cjk=True)
    f_sub = load_font(30, cjk=True)

    # Embossed shadow + bright engraved gold letters
    draw_centered_text(draw, w / 2 + 3, 118 + 3, "云端温室", f_cn, fill=(22, 14, 6))
    draw_centered_text(draw, w / 2, 118, "云端温室", f_cn, fill=(246, 214, 130))

    draw_centered_text(draw, w / 2 + 2, 204 + 2, "SKY CONSERVATORY", f_en, fill=(22, 14, 6))
    draw_centered_text(draw, w / 2, 204, "SKY CONSERVATORY", f_en, fill=(230, 190, 102))

    draw_centered_text(draw, w / 2, 304, "NO. 07 · AETHER BOTANICALS · EST. 1889", f_sub, fill=(214, 178, 98))

    img = add_subtle_grain(img, strength=7, seed=101)
    out = os.path.join(OUT_DIR, "plaque_conservatory.png")
    img.save(out)
    print("Saved", out)


def make_gauge(filename: str, title_en: str, title_cn: str, unit: str, max_val: int, step: int, needle_frac: float, red_start: float, accent_blue: bool = False):
    """High-resolution Victorian steampunk dial face."""
    size = 1024
    cx = cy = size / 2
    img = Image.new("RGB", (size, size), (42, 31, 18))
    draw = ImageDraw.Draw(img)

    # Outer brass bezel ring
    draw.ellipse([8, 8, size - 9, size - 9], fill=(168, 128, 56), outline=(235, 198, 110), width=12)
    draw.ellipse([48, 48, size - 49, size - 49], fill=(95, 70, 32), outline=(60, 42, 18), width=8)

    # Cream antique parchment dial face with radial vignette
    r_dial = 442
    for r in range(r_dial, 0, -2):
        t = r / r_dial
        shade = 1.0 - 0.14 * (t ** 2.4)
        col = (int(244 * shade), int(234 * shade), int(206 * shade))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)

    # Inner decorative rings
    draw.ellipse([cx - 420, cy - 420, cx + 420, cy + 420], outline=(48, 36, 24), width=6)
    draw.ellipse([cx - 398, cy - 398, cx + 398, cy + 398], outline=(110, 84, 48), width=3)
    draw.ellipse([cx - 210, cy - 210, cx + 210, cy + 210], outline=(172, 146, 108), width=3)

    # Arc range: 135 deg (bottom-left) clockwise to 405 deg (bottom-right) -> 270 deg span
    start_deg = 135.0
    span_deg = 270.0

    # Colored calibration band (red danger zone or altitude sky-blue band)
    r_arc = 376
    if accent_blue:
        # Sky-blue band from 20% to 75%, amber band 75% to 100%
        a1 = start_deg + 0.18 * span_deg
        a2 = start_deg + 0.72 * span_deg
        a3 = start_deg + span_deg
        draw.arc([cx - r_arc, cy - r_arc, cx + r_arc, cy + r_arc], a1, a2, fill=(44, 118, 148), width=28)
        draw.arc([cx - r_arc, cy - r_arc, cx + r_arc, cy + r_arc], a2, a3, fill=(192, 128, 42), width=28)
    else:
        a_red0 = start_deg + red_start * span_deg
        a_red1 = start_deg + span_deg
        draw.arc([cx - r_arc, cy - r_arc, cx + r_arc, cy + r_arc], a_red0, a_red1, fill=(186, 42, 34), width=32)

    # Fine & major ticks + numerals
    f_num = load_font(46, cjk=True)
    num_major = max_val // step
    total_minor = num_major * 5
    for i in range(total_minor + 1):
        frac = i / total_minor
        ang = math.radians(start_deg + frac * span_deg)
        is_major = (i % 5 == 0)
        r0 = 338 if is_major else 362
        r1 = 398
        w_tick = 8 if is_major else 4
        col_tick = (170, 32, 26) if (not accent_blue and frac >= red_start) else (34, 26, 20)
        draw.line(
            [(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
             (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))],
            fill=col_tick,
            width=w_tick,
        )
        if is_major:
            val = (i // 5) * step
            r_txt = 282
            tx = cx + r_txt * math.cos(ang)
            ty = cy + r_txt * math.sin(ang)
            draw_centered_text(draw, tx, ty, str(val), f_num, fill=col_tick)

    # Labels
    f_title = load_font(36, cjk=True)
    f_cn = load_font(42, cjk=True)
    f_unit = load_font(38, cjk=True)
    draw_centered_text(draw, cx, cy - 135, title_en, f_title, fill=(40, 30, 22))
    draw_centered_text(draw, cx, cy - 82, title_cn, f_cn, fill=(120, 62, 24))
    draw_centered_text(draw, cx, cy + 195, unit, f_unit, fill=(44, 34, 24))
    draw_centered_text(draw, cx, cy + 252, "AETHER WORKS", load_font(24, cjk=True), fill=(116, 92, 62))

    # Ornate pointer needle + drop shadow
    n_ang = math.radians(start_deg + needle_frac * span_deg)
    perp = n_ang + math.pi / 2
    tip = (cx + 345 * math.cos(n_ang), cy + 345 * math.sin(n_ang))
    tail = (cx - 115 * math.cos(n_ang), cy - 115 * math.sin(n_ang))
    l_side = (cx + 22 * math.cos(perp), cy + 22 * math.sin(perp))
    r_side = (cx - 22 * math.cos(perp), cy - 22 * math.sin(perp))
    # Shadow
    off = 10
    draw.polygon([(p[0] + off, p[1] + off) for p in [tip, l_side, tail, r_side]], fill=(165, 152, 130))
    # Main needle
    needle_col = (176, 36, 28) if not accent_blue else (28, 36, 48)
    draw.polygon([tip, l_side, tail, r_side], fill=needle_col, outline=(24, 18, 14))
    # Counterweight ring on tail
    twx = cx - 95 * math.cos(n_ang)
    twy = cy - 95 * math.sin(n_ang)
    draw.ellipse([twx - 24, twy - 24, twx + 24, twy + 24], fill=needle_col, outline=(230, 190, 100), width=5)

    # Center brass pivot boss
    draw.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(172, 132, 58), outline=(58, 40, 18), width=6)
    draw.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=(235, 202, 120), outline=(120, 88, 36), width=4)

    img = add_subtle_grain(img, strength=6, seed=202 if not accent_blue else 203)
    out = os.path.join(OUT_DIR, filename)
    img.save(out)
    print("Saved", out)


def make_botanical_chart():
    """Vintage botanical specimen parchment chart for inside the conservatory."""
    w, h = 768, 1024
    img = Image.new("RGB", (w, h), (236, 224, 194))
    draw = ImageDraw.Draw(img)

    # Aged parchment shading
    for y in range(h):
        for band in range(1):
            t = abs(y / h - 0.5) * 2
            shade = 1.0 - 0.09 * (t ** 2)
            draw.line([(0, y), (w, y)], fill=(int(238 * shade), int(226 * shade), int(194 * shade)))

    # Double border
    draw.rectangle([26, 26, w - 27, h - 27], outline=(78, 56, 34), width=6)
    draw.rectangle([42, 42, w - 43, h - 43], outline=(128, 96, 56), width=2)

    # Fine archival grid
    for gx in range(80, w - 70, 56):
        draw.line([(gx, 165), (gx, h - 165)], fill=(214, 200, 170), width=1)
    for gy in range(165, h - 160, 56):
        draw.line([(72, gy), (w - 72, gy)], fill=(214, 200, 170), width=1)

    # Title block
    draw_centered_text(draw, w / 2, 86, "FLORA AETHERIA", load_font(44, cjk=True), fill=(52, 40, 26))
    draw_centered_text(draw, w / 2, 138, "云端植物志  -  SPECIMEN VII", load_font(30, cjk=True), fill=(86, 62, 34))

    # Stylized illustrated fern & tropical frond specimen
    stem_pts = []
    for i in range(40):
        t = i / 39.0
        sx = w * 0.48 + math.sin(t * 2.1) * 44 - t * 35
        sy = h * 0.80 - t * 570
        stem_pts.append((sx, sy))
    draw.line(stem_pts, fill=(46, 94, 48), width=9)

    # Leaflets along curved stem
    for idx in range(4, 37, 2):
        sx, sy = stem_pts[idx]
        t = idx / 39.0
        span = 165 * math.sin(t * math.pi * 0.92 + 0.12)
        for side in (-1, 1):
            ang = math.radians(-18 if side == 1 else 198) + side * (0.28 * t)
            ex = sx + side * span * math.cos(0.32)
            ey = sy - span * 0.46
            mx = (sx + ex) / 2
            my = (sy + ey) / 2 - 18
            poly = [
                (sx, sy),
                (mx - side * 12, my - 16),
                (ex, ey),
                (mx + side * 8, my + 18),
            ]
            green = (42 + int(24 * t), 118 + int(36 * t), 58 + int(16 * t))
            draw.polygon(poly, fill=green, outline=(28, 66, 34))

    # Secondary smaller golden blossom cluster at lower right
    bx, by = 565, 720
    draw.line([(425, 795), (bx, by)], fill=(62, 102, 52), width=6)
    for k in range(6):
        a = k * math.pi / 3
        px = bx + 34 * math.cos(a)
        py = by + 34 * math.sin(a)
        draw.ellipse([px - 20, py - 20, px + 20, py + 20], fill=(224, 146, 56), outline=(140, 74, 24), width=3)
    draw.ellipse([bx - 16, by - 16, bx + 16, by + 16], fill=(168, 56, 32))

    # Botanical red wax stamp
    draw.ellipse([108, 768, 212, 872], fill=(158, 44, 38), outline=(108, 24, 20), width=4)
    draw_centered_text(draw, 160, 820, "NO.07", load_font(24, cjk=True), fill=(240, 210, 145))

    # Footer caption
    draw_centered_text(draw, w / 2, h - 102, "NEPHROLEPIS AETHERIS  -  ALT. 4200 FT", load_font(24, cjk=True), fill=(68, 52, 34))
    draw_centered_text(draw, w / 2, h - 66, "云端浮空温室标本档案", load_font(26, cjk=True), fill=(96, 68, 38))

    img = add_subtle_grain(img, strength=7, seed=303)
    out = os.path.join(OUT_DIR, "botanical_chart.png")
    img.save(out)
    print("Saved", out)


def make_compass_inlay():
    """Ornate brass & slate compass rose floor medallion for promenade deck."""
    size = 1024
    cx = cy = size / 2
    img = Image.new("RGB", (size, size), (38, 44, 50))
    draw = ImageDraw.Draw(img)

    # Slate stone background circle with concentric inlaid brass rings
    draw.ellipse([16, 16, size - 17, size - 17], fill=(42, 48, 54), outline=(218, 178, 86), width=16)
    draw.ellipse([54, 54, size - 55, size - 55], outline=(168, 130, 58), width=6)
    draw.ellipse([128, 128, size - 129, size - 129], outline=(214, 174, 84), width=8)
    draw.ellipse([148, 148, size - 149, size - 149], fill=(32, 38, 44), outline=(146, 112, 48), width=4)

    # Degree ticks between outer rings
    for deg in range(0, 360, 5):
        ang = math.radians(deg)
        r0 = 400 if deg % 15 == 0 else 422
        r1 = 454
        w_t = 6 if deg % 15 == 0 else 3
        draw.line(
            [(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
             (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))],
            fill=(210, 172, 84),
            width=w_t,
        )

    # 8-point secondary star
    for i in range(8):
        ang = math.radians(i * 45 + 22.5)
        tip = (cx + 275 * math.cos(ang), cy + 275 * math.sin(ang))
        a_l = ang - 0.18
        a_r = ang + 0.18
        mid_l = (cx + 72 * math.cos(a_l), cy + 72 * math.sin(a_l))
        mid_r = (cx + 72 * math.cos(a_r), cy + 72 * math.sin(a_r))
        draw.polygon([(cx, cy), mid_l, tip], fill=(182, 142, 62))
        draw.polygon([(cx, cy), tip, mid_r], fill=(122, 92, 38))

    # 4-point intercardinal star (NE, SE, SW, NW)
    for i in range(4):
        ang = math.radians(i * 90 + 45)
        tip = (cx + 325 * math.cos(ang), cy + 325 * math.sin(ang))
        mid_l = (cx + 78 * math.cos(ang - 0.30), cy + 78 * math.sin(ang - 0.30))
        mid_r = (cx + 78 * math.cos(ang + 0.30), cy + 78 * math.sin(ang + 0.30))
        draw.polygon([(cx, cy), mid_l, tip], fill=(222, 184, 96))
        draw.polygon([(cx, cy), tip, mid_r], fill=(144, 108, 44))

    # 4-point cardinal star (N, E, S, W)
    for i in range(4):
        ang = math.radians(i * 90 - 90)
        tip = (cx + 372 * math.cos(ang), cy + 372 * math.sin(ang))
        mid_l = (cx + 88 * math.cos(ang - 0.36), cy + 88 * math.sin(ang - 0.36))
        mid_r = (cx + 88 * math.cos(ang + 0.36), cy + 88 * math.sin(ang + 0.36))
        draw.polygon([(cx, cy), mid_l, tip], fill=(246, 212, 126))
        draw.polygon([(cx, cy), tip, mid_r], fill=(162, 122, 48))

    # Center medallion
    draw.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=(214, 174, 84), outline=(54, 42, 24), width=6)
    draw.ellipse([cx - 32, cy - 32, cx + 32, cy + 32], fill=(42, 88, 92), outline=(244, 210, 124), width=4)

    # Cardinal Letters
    f_card = load_font(62, cjk=True)
    for label, ang_deg in [("N", -90), ("E", 0), ("S", 90), ("W", 180)]:
        ang = math.radians(ang_deg)
        lx = cx + 412 * math.cos(ang)
        ly = cy + 412 * math.sin(ang)
        draw.ellipse([lx - 40, ly - 40, lx + 40, ly + 40], fill=(34, 40, 46), outline=(228, 188, 98), width=5)
        draw_centered_text(draw, lx, ly, label, f_card, fill=(246, 214, 130))

    img = add_subtle_grain(img, strength=7, seed=404)
    out = os.path.join(OUT_DIR, "compass_inlay.png")
    img.save(out)
    print("Saved", out)


def make_airship_stripes():
    """Ribbed cream & burgundy striped canvas envelope texture with NO. 07 flanks."""
    w, h = 2048, 1024
    # UV mapping: u along length (0 = nose, 1 = tail), v around circumference (0..1)
    cream = (238, 224, 194)
    burgundy = (138, 28, 34)
    gold = (214, 170, 74)
    seam = (86, 62, 44)

    img = Image.new("RGB", (w, h), cream)
    draw = ImageDraw.Draw(img)

    # 16 circumferential stripes (alternating cream and burgundy)
    num_stripes = 16
    sh = h / num_stripes
    for i in range(num_stripes):
        y0 = int(round(i * sh))
        y1 = int(round((i + 1) * sh))
        col = burgundy if (i % 2 == 0) else cream
        draw.rectangle([0, y0, w, y1], fill=col)
        # Gold pinstripe along transitions
        draw.rectangle([0, y0, w, y0 + 5], fill=gold)
        draw.line([(0, y0), (w, y0)], fill=seam, width=2)

    # Subtle woven canvas cross-hatching
    for x in range(0, w, 16):
        draw.line([(x, 0), (x, h)], fill=(0, 0, 0), width=1)
    # Blend cross-hatch lightly so it stays crisp
    base = Image.new("RGB", (w, h), cream)
    bd = ImageDraw.Draw(base)
    for i in range(num_stripes):
        y0 = int(round(i * sh))
        y1 = int(round((i + 1) * sh))
        col = burgundy if (i % 2 == 0) else cream
        bd.rectangle([0, y0, w, y1], fill=col)
        bd.rectangle([0, y0, w, y0 + 6], fill=gold)
        bd.line([(0, y0), (w, y0)], fill=seam, width=2)

    # Circumferential stitched rib panel lines along length
    for ux in [0.14, 0.28, 0.42, 0.56, 0.70, 0.84]:
        px = int(ux * w)
        bd.line([(px, 0), (px, h)], fill=(96, 74, 52), width=4)
        bd.line([(px + 4, 0), (px + 4, h)], fill=(212, 174, 96), width=2)

    # Decorative nose & tail gold accent chevron collars
    bd.rectangle([0, 0, int(0.11 * w), h], fill=(122, 24, 30))
    bd.rectangle([int(0.11 * w), 0, int(0.135 * w), h], fill=gold)
    bd.rectangle([int(0.865 * w), 0, int(0.89 * w), h], fill=gold)
    bd.rectangle([int(0.89 * w), 0, w, h], fill=(122, 24, 30))

    # Port & Starboard oval emblem badges at v = 0.25 and v = 0.75 (mid-sides!)
    f_badge = load_font(64, cjk=True)
    f_sub = load_font(30, cjk=True)
    for vy in (0.25, 0.75):
        cx = int(0.51 * w)
        cy = int(vy * h)
        rx, ry = 235, 84
        bd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(38, 24, 18), outline=gold, width=9)
        bd.ellipse([cx - rx + 14, cy - ry + 11, cx + rx - 14, cy + ry - 11], outline=(188, 146, 62), width=3)
        draw_centered_text(bd, cx, cy - 14, "NO. 07", f_badge, fill=(246, 214, 128))
        draw_centered_text(bd, cx, cy + 38, "云端飞艇", f_sub, fill=(228, 198, 124))

    img = Image.blend(base, img, 0.06)
    img = add_subtle_grain(img, strength=6, seed=505)
    out = os.path.join(OUT_DIR, "airship_stripes.png")
    img.save(out)
    print("Saved", out)


def make_airship_pennant():
    """Burgundy & antique gold dock/airship pennant banner."""
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (128, 24, 32))
    draw = ImageDraw.Draw(img)
    gold = (228, 188, 92)
    cream = (246, 232, 196)

    # Border bands
    draw.rectangle([0, 0, w, 34], fill=gold)
    draw.rectangle([0, h - 34, w, h], fill=gold)
    draw.rectangle([18, 48, w - 18, h - 48], outline=gold, width=6)

    # Left gear crest
    draw_gear_icon(draw, 190, h // 2, 118, 88, 12, fill=gold, outline=cream, width=4)
    draw.ellipse([190 - 52, h // 2 - 52, 190 + 52, h // 2 + 52], fill=(35, 25, 16), outline=cream, width=4)
    draw_centered_text(draw, 190, h // 2, "07", load_font(48, cjk=True), fill=cream)

    # Right text
    draw_centered_text(draw, 645, h // 2 - 46, "云端号 · 07", load_font(84, cjk=True), fill=cream)
    draw_centered_text(draw, 645, h // 2 + 56, "AETHER AIRSHIP DOCK", load_font(42, cjk=True), fill=gold)

    img = add_subtle_grain(img, strength=6, seed=606)
    out = os.path.join(OUT_DIR, "airship_pennant.png")
    img.save(out)
    print("Saved", out)


if __name__ == "__main__":
    make_plaque_conservatory()
    make_gauge("gauge_pressure_main.png", "STEAM PRESSURE", "蒸汽压力", "PSI", 100, 10, needle_frac=0.81, red_start=0.78, accent_blue=False)
    make_gauge("gauge_altitude.png", "ALTITUDE", "浮空高度", "FT x100", 80, 10, needle_frac=0.22, red_start=0.85, accent_blue=True)
    make_botanical_chart()
    make_compass_inlay()
    make_airship_stripes()
    make_airship_pennant()
    print("All textures generated successfully!")
