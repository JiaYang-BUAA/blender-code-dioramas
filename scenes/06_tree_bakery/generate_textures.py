"""Generate crisp high-resolution PIL textures for Diorama #17 (Oak Tree Bakery).
Uses C:\\Windows\\Fonts\\msyhbd.ttc (Chinese) and segoeuib.ttf (Latin) with zero tofu boxes.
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

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
FONT_ZH = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_EN = r"C:\Windows\Fonts\segoeuib.ttf"


def draw_wood_grain(img: Image.Image, base_rgb, streak_rgb, horizontal=True, seed=42):
    rng = random.Random(seed)
    w, h = img.size
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w, h], fill=base_rgb)
    n_lines = h // 2 if horizontal else w // 2
    for _ in range(n_lines):
        if horizontal:
            y = rng.randint(0, h - 1)
            amp = rng.uniform(1.0, 5.0)
            freq = rng.uniform(0.003, 0.012)
            phase = rng.uniform(0, 6.28)
            delta = rng.randint(-14, 14)
            col = tuple(max(0, min(255, c + delta)) for c in streak_rgb)
            pts = [(x, int(y + math.sin(x * freq + phase) * amp)) for x in range(0, w + 16, 16)]
            draw.line(pts, fill=col, width=rng.randint(1, 3))
        else:
            x = rng.randint(0, w - 1)
            amp = rng.uniform(1.0, 5.0)
            freq = rng.uniform(0.003, 0.012)
            phase = rng.uniform(0, 6.28)
            delta = rng.randint(-14, 14)
            col = tuple(max(0, min(255, c + delta)) for c in streak_rgb)
            pts = [(int(x + math.sin(y * freq + phase) * amp), y) for y in range(0, h + 16, 16)]
            draw.line(pts, fill=col, width=rng.randint(1, 3))
    return img.filter(ImageFilter.GaussianBlur(radius=0.8))


def draw_wheat_sprig(draw: ImageDraw.Draw, cx, cy, flip=1, scale=1.0, color=(234, 189, 102)):
    """Draw a decorative golden wheat stalk."""
    pts = []
    for i in range(12):
        t = i / 11.0
        x = cx + flip * (t * 95 * scale)
        y = cy - math.sin(t * 2.1) * 32 * scale + t * 10 * scale
        pts.append((x, y))
    draw.line(pts, fill=color, width=max(2, int(4 * scale)))
    for i in range(3, 11):
        px, py = pts[i]
        ang = -0.55 if flip > 0 else math.pi + 0.55
        for side in (-1, 1):
            a = ang + side * 0.65
            rx = px + math.cos(a) * 18 * scale
            ry = py + math.sin(a) * 18 * scale
            r = 8 * scale
            draw.ellipse([rx - r, ry - r * 0.55, rx + r, ry + r * 0.55], fill=color)


def generate_bakery_sign():
    w, h = 1600, 680
    img = Image.new("RGB", (w, h), (58, 34, 21))
    img = draw_wood_grain(img, (54, 31, 19), (42, 23, 13), horizontal=True, seed=17)
    draw = ImageDraw.Draw(img)

    # Subtle vignette border darkening
    for b in range(28):
        col = (max(20, 48 - b), max(12, 27 - b // 2), max(8, 16 - b // 3))
        draw.rectangle([b, b, w - 1 - b, h - 1 - b], outline=col, width=1)

    # Double ornamental warm-gold rounded frame
    gold = (242, 200, 112)
    cream = (252, 238, 202)
    warm_gold = (224, 174, 84)
    draw.rounded_rectangle([38, 38, w - 38, h - 38], radius=34, outline=gold, width=8)
    draw.rounded_rectangle([58, 58, w - 58, h - 58], radius=24, outline=warm_gold, width=3)

    # Corner brass nail studs
    for cx, cy in [(82, 82), (w - 82, 82), (82, h - 82), (w - 82, h - 82)]:
        draw.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(185, 138, 62), outline=(92, 58, 24), width=3)
        draw.ellipse([cx - 5, cy - 5, cx + 2, cy + 2], fill=(250, 224, 152))

    # Decorative wheat sprigs flanking top emblem
    draw_wheat_sprig(draw, w // 2 - 48, 128, flip=-1, scale=1.05, color=gold)
    draw_wheat_sprig(draw, w // 2 + 48, 128, flip=1, scale=1.05, color=gold)

    # Cute croissant / acorn emblem at top center
    draw.arc([w // 2 - 36, 98, w // 2 + 36, 158], start=200, end=340, fill=gold, width=12)
    draw.ellipse([w // 2 - 14, 108, w // 2 + 14, 134], fill=cream)

    # Main Chinese Title: "橡树面包房"
    font_zh = ImageFont.truetype(FONT_ZH, 208)
    title_zh = "橡树面包房"
    bbox = draw.textbbox((0, 0), title_zh, font=font_zh)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (w - tw) // 2 - bbox[0]
    ty = 178 - bbox[1]
    # Drop shadow
    draw.text((tx + 6, ty + 8), title_zh, font=font_zh, fill=(22, 11, 6))
    # Main crisp cream-gold letters
    draw.text((tx, ty), title_zh, font=font_zh, fill=cream)

    # Decorative divider rule
    div_y = 445
    draw.line([(210, div_y), (w // 2 - 40, div_y)], fill=warm_gold, width=4)
    draw.line([(w // 2 + 40, div_y), (w - 210, div_y)], fill=warm_gold, width=4)
    draw.polygon([(w // 2, div_y - 12), (w // 2 + 16, div_y), (w // 2, div_y + 12), (w // 2 - 16, div_y)], fill=gold)

    # Subtitle: "OAK TREE BAKERY"
    font_en = ImageFont.truetype(FONT_EN, 84)
    sub_en = "OAK TREE BAKERY"
    bbox2 = draw.textbbox((0, 0), sub_en, font=font_en)
    sw = bbox2[2] - bbox2[0]
    sx = (w - sw) // 2 - bbox2[0]
    sy = 488 - bbox2[1]
    draw.text((sx + 4, sy + 5), sub_en, font=font_en, fill=(22, 11, 6))
    draw.text((sx, sy), sub_en, font=font_en, fill=gold)

    out = os.path.join(OUT_DIR, "oak_bakery_sign.png")
    img.save(out)
    print("Saved:", out)


def generate_mailbox_sign():
    w, h = 960, 400
    img = Image.new("RGB", (w, h), (156, 36, 30))
    img = draw_wood_grain(img, (68, 36, 22), (52, 26, 15), horizontal=True, seed=99)
    draw = ImageDraw.Draw(img)

    gold = (246, 206, 118)
    cream = (254, 242, 210)
    crimson = (182, 46, 36)

    # Warm crimson & gold painted border
    draw.rounded_rectangle([20, 20, w - 20, h - 20], radius=26, outline=crimson, width=14)
    draw.rounded_rectangle([38, 38, w - 38, h - 38], radius=18, outline=gold, width=5)

    # Main Chinese text: "林间邮筒"
    font_zh = ImageFont.truetype(FONT_ZH, 152)
    txt = "林间邮筒"
    bb = draw.textbbox((0, 0), txt, font=font_zh)
    tw = bb[2] - bb[0]
    tx = (w - tw) // 2 - bb[0]
    ty = 82 - bb[1]
    draw.text((tx + 5, ty + 6), txt, font=font_zh, fill=(24, 12, 6))
    draw.text((tx, ty), txt, font=font_zh, fill=cream)

    # Sub-line: "OWL POST"
    font_en = ImageFont.truetype(FONT_EN, 52)
    sub = "OWL POST"
    bb2 = draw.textbbox((0, 0), sub, font=font_en)
    sw = bb2[2] - bb2[0]
    sx = (w - sw) // 2 - bb2[0]
    sy = 278 - bb2[1]
    draw.text((sx + 3, sy + 4), sub, font=font_en, fill=(24, 12, 6))
    draw.text((sx, sy), sub, font=font_en, fill=gold)

    out = os.path.join(OUT_DIR, "owl_mailbox_sign.png")
    img.save(out)
    print("Saved:", out)


def generate_bakery_menu():
    w, h = 800, 1040
    img = Image.new("RGB", (w, h), (34, 42, 38))
    rng = random.Random(21)
    draw = ImageDraw.Draw(img)
    # Chalkboard dusty grain
    for _ in range(4500):
        x = rng.randint(0, w - 1)
        y = rng.randint(0, h - 1)
        c = rng.randint(30, 50)
        draw.point((x, y), fill=(c, c + 6, c + 3))

    cream = (246, 238, 214)
    gold = (242, 198, 108)
    coral = (238, 148, 102)

    draw.rounded_rectangle([32, 32, w - 32, h - 32], radius=24, outline=cream, width=6)
    draw.rounded_rectangle([48, 48, w - 48, h - 48], radius=16, outline=gold, width=2)

    f_head = ImageFont.truetype(FONT_ZH, 92)
    f_sub = ImageFont.truetype(FONT_EN, 42)
    f_item = ImageFont.truetype(FONT_ZH, 56)

    def center_text(text, font, y, color):
        bb = draw.textbbox((0, 0), text, font=font)
        tw = bb[2] - bb[0]
        draw.text(((w - tw) // 2 - bb[0], y - bb[1]), text, font=font, fill=color)

    center_text("今日窑烤", f_head, 95, gold)
    center_text("FRESH BAKED TODAY", f_sub, 212, cream)
    draw.line([(100, 285), (w - 100, 285)], fill=gold, width=4)

    items = [
        ("橡木法棍", "12", 345),
        ("黄油牛角", "10", 460),
        ("核桃欧包", "18", 575),
        ("莓果松饼", "16", 690),
        ("林间热茶", "14", 805),
    ]
    for name, price, y in items:
        draw.text((100, y), name, font=f_item, fill=cream)
        draw.text((w - 190, y), price, font=f_item, fill=coral)
        draw.line([(100, y + 78), (w - 100, y + 78)], fill=(75, 88, 78), width=2)

    center_text("OAK TREE BAKERY", f_sub, 928, gold)

    out = os.path.join(OUT_DIR, "bakery_menu.png")
    img.save(out)
    print("Saved:", out)


def generate_patchwork_quilt():
    size = 1024
    img = Image.new("RGB", (size, size), (225, 206, 174))
    draw = ImageDraw.Draw(img)
    palette = [
        (196, 86, 62),   # warm terracotta
        (78, 124, 96),   # woodland sage
        (224, 168, 72),  # honey mustard
        (68, 96, 118),   # twilight teal-blue
        (236, 220, 192), # warm linen cream
        (164, 72, 84),   # berry rose
    ]
    grid = 8
    cell = size // grid
    rng = random.Random(77)

    for gy in range(grid):
        for gx in range(grid):
            col = palette[(gx * 3 + gy * 2 + (gx ^ gy)) % len(palette)]
            x0, y0 = gx * cell, gy * cell
            x1, y1 = x0 + cell, y0 + cell
            draw.rectangle([x0, y0, x1, y1], fill=col)

            # Subtle cloth weave
            for sy in range(y0, y1, 4):
                c_l = tuple(max(0, min(255, c + rng.randint(-8, 8))) for c in col)
                draw.line([(x0, sy), (x1, sy)], fill=c_l, width=1)
            for sx in range(x0, x1, 4):
                c_l = tuple(max(0, min(255, c + rng.randint(-6, 6))) for c in col)
                draw.line([(sx, y0), (sx, y1)], fill=c_l, width=1)

            # Cute quilted motif inside each square
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            accent = (248, 236, 208) if sum(col) < 420 else (152, 74, 54)
            pat = (gx + gy) % 3
            if pat == 0:
                # Diamond star
                r = cell // 4
                draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], outline=accent, width=3)
                draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=accent)
            elif pat == 1:
                # Polka dots
                for dx in (-26, 0, 26):
                    for dy in (-26, 0, 26):
                        if (dx + dy) % 52 == 0:
                            draw.ellipse([cx + dx - 6, cy + dy - 6, cx + dx + 6, cy + dy + 6], fill=accent)
            else:
                # Diagonal cross stitches
                r = cell // 3
                draw.line([(cx - r, cy - r), (cx + r, cy + r)], fill=accent, width=3)
                draw.line([(cx - r, cy + r), (cx + r, cy - r)], fill=accent, width=3)

            # Dashed quilt border stitches
            stitch = (242, 232, 206)
            for s in range(x0 + 6, x1 - 6, 12):
                draw.line([(s, y0 + 5), (s + 6, y0 + 5)], fill=stitch, width=2)
                draw.line([(s, y1 - 5), (s + 6, y1 - 5)], fill=stitch, width=2)
            for s in range(y0 + 6, y1 - 6, 12):
                draw.line([(x0 + 5, s), (x0 + 5, s + 6)], fill=stitch, width=2)
                draw.line([(x1 - 5, s), (x1 - 5, s + 6)], fill=stitch, width=2)

    out = os.path.join(OUT_DIR, "patchwork_quilt.png")
    img.save(out)
    print("Saved:", out)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    generate_bakery_sign()
    generate_mailbox_sign()
    generate_bakery_menu()
    generate_patchwork_quilt()
