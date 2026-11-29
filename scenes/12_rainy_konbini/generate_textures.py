"""Generate crisp rainy-night neon & backlit PNG textures for Diorama #2 (24H Rainy Konbini)."""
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
os.makedirs(OUT_DIR, exist_ok=True)

FONT_MSYH_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_LATIN_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"


def load_font(size, latin=False):
    candidates = [FONT_LATIN_BOLD, FONT_MSYH_BOLD] if latin else [FONT_MSYH_BOLD]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def add_subtle_grain(img, strength=5, seed=42):
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            d = rng.randint(-strength, strength)
            r, g, b = px[x, y][:3]
            nr = max(0, min(255, r + d))
            ng = max(0, min(255, g + d))
            nb = max(0, min(255, b + d))
            for dy in range(min(2, h - y)):
                for dx in range(min(2, w - x)):
                    px[x + dx, y + dy] = (nr, ng, nb)
    return img


def draw_centered_text(draw, cx, y, text, font, fill, shadow=None):
    bb = draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    tx = int(cx - tw * 0.5) - bb[0]
    ty = int(y) - bb[1]
    if shadow is not None:
        sox, soy, scol = shadow
        draw.text((tx + sox, ty + soy), text, font=font, fill=scol)
    draw.text((tx, ty), text, font=font, fill=fill)


def draw_neon_text(base_img, pos, text, font, core_col, glow_col, radius=8, center_x=None):
    """Render soft neon halo + crisp bright core lettering onto base_img."""
    glow_layer = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    bb = gd.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    if center_x is not None:
        tx = int(center_x - tw * 0.5) - bb[0]
        ty = int(pos[1]) - bb[1]
    else:
        tx, ty = int(pos[0]) - bb[0], int(pos[1]) - bb[1]

    # Outer wide glow
    gd.text((tx, ty), text, font=font, fill=(*glow_col, 235), stroke_width=4, stroke_fill=(*glow_col, 220))
    outer = glow_layer.filter(ImageFilter.GaussianBlur(radius=radius))
    inner = glow_layer.filter(ImageFilter.GaussianBlur(radius=max(2, radius // 3)))

    comp = base_img.convert("RGBA")
    comp = Image.alpha_composite(comp, outer)
    comp = Image.alpha_composite(comp, inner)
    cd = ImageDraw.Draw(comp)
    cd.text((tx, ty), text, font=font, fill=(*core_col, 255))
    return comp.convert("RGB")


def draw_oden_icon(draw, cx, cy, scale=1.0):
    """Minimalist steaming oden skewer icon."""
    s = scale
    # Skewer stick
    draw.line([(cx - 32 * s, cy + 36 * s), (cx + 34 * s, cy - 38 * s)], fill=(120, 74, 38), width=max(3, int(5 * s)))
    # Konjac triangle
    tri = [(cx - 24 * s, cy + 16 * s), (cx + 2 * s, cy + 28 * s), (cx - 10 * s, cy - 2 * s)]
    draw.polygon(tri, fill=(108, 114, 122), outline=(42, 48, 52), width=2)
    # Daikon round slice
    draw.ellipse([cx - 16 * s, cy - 18 * s, cx + 16 * s, cy + 14 * s], fill=(246, 230, 178), outline=(168, 128, 62), width=3)
    # Egg / fishcake top
    draw.ellipse([cx + 4 * s, cy - 36 * s, cx + 32 * s, cy - 10 * s], fill=(238, 142, 62), outline=(158, 72, 26), width=3)


def draw_coffee_icon(draw, cx, cy, scale=1.0):
    """Minimalist steaming hot coffee cup icon."""
    s = scale
    # Cup body
    cup = [(cx - 24 * s, cy - 14 * s), (cx + 24 * s, cy - 14 * s), (cx + 18 * s, cy + 32 * s), (cx - 18 * s, cy + 32 * s)]
    draw.polygon(cup, fill=(245, 112, 54), outline=(58, 34, 24), width=3)
    # Sleeve
    slv = [(cx - 21 * s, cy + 2 * s), (cx + 21 * s, cy + 2 * s), (cx + 19 * s, cy + 20 * s), (cx - 19 * s, cy + 20 * s)]
    draw.polygon(slv, fill=(252, 245, 232))
    # Lid
    draw.rounded_rectangle([cx - 28 * s, cy - 24 * s, cx + 28 * s, cy - 12 * s], radius=4, fill=(250, 248, 244), outline=(58, 34, 24), width=2)
    # Steam waves
    for ox in (-12 * s, 0, 12 * s):
        draw.line([(cx + ox, cy - 30 * s), (cx + ox + 4 * s, cy - 42 * s), (cx + ox - 2 * s, cy - 52 * s)], fill=(252, 168, 72), width=max(2, int(3 * s)))


def make_fascia_signboard(filename, main_text, sub_text, icon_mode="main"):
    """Signature 24H convenience store backlit tri-color fascia signboard."""
    w, h = 1800, 360
    img = Image.new("RGB", (w, h), (248, 250, 246))
    draw = ImageDraw.Draw(img)

    # Top emerald-green band & bottom coral-orange band (classic iconic konbini stripe)
    draw.rectangle([0, 0, w, 58], fill=(12, 152, 92))
    draw.rectangle([0, 58, w, 66], fill=(228, 246, 236))
    draw.rectangle([0, h - 66, w, h - 58], fill=(255, 224, 198))
    draw.rectangle([0, h - 58, w, h], fill=(242, 96, 46))

    # Subtle internal fluorescent backlight falloff along top/bottom of white band
    for y in range(66, h - 66):
        t = abs((y - h * 0.5) / ((h - 132) * 0.5))
        v = int(252 - 14 * (t ** 2))
        draw.line([(0, y), (w, y)], fill=(v, min(255, v + 2), max(0, v - 3)))

    # Left rounded 24H badge
    draw.rounded_rectangle([42, 86, 258, 274], radius=24, fill=(14, 146, 88), outline=(242, 96, 46), width=8)
    f_badge = load_font(86)
    f_badge_sm = load_font(34)
    draw_centered_text(draw, 150, 114, "24H", f_badge, (255, 252, 242))
    draw_centered_text(draw, 150, 214, "OPEN", f_badge_sm, (255, 216, 128))

    # Right icon badge
    draw.rounded_rectangle([w - 252, 86, w - 42, 274], radius=24, fill=(252, 244, 228), outline=(14, 146, 88), width=6)
    if icon_mode == "main":
        draw_oden_icon(draw, w - 147, 184, scale=1.35)
    else:
        draw_coffee_icon(draw, w - 147, 190, scale=1.35)

    # Main bold Chinese typography (auto-fit between left & right badges with generous margins)
    font_sz = 102
    f_main = load_font(font_sz)
    max_tw = w - 600
    while font_sz > 54:
        bb = draw.textbbox((0, 0), main_text, font=f_main)
        if (bb[2] - bb[0]) <= max_tw:
            break
        font_sz -= 4
        f_main = load_font(font_sz)
    f_sub = load_font(30, latin=True)
    y_main = 96 + (102 - font_sz) // 2
    draw_centered_text(draw, w * 0.5, y_main, main_text, f_main, (18, 42, 34), shadow=(3, 3, (195, 210, 202)))
    draw_centered_text(draw, w * 0.5, 228, sub_text, f_sub, (226, 86, 38))

    add_subtle_grain(img, strength=3, seed=201 if icon_mode == "main" else 202)
    img.save(os.path.join(OUT_DIR, filename))


def make_neon_vertical():
    """Vertical glowing neon side blade sign: 24H 营业中 / 关东煮 · 热咖啡."""
    w, h = 360, 1200
    img = Image.new("RGB", (w, h), (12, 18, 34))
    draw = ImageDraw.Draw(img)

    # Subtle vertical dark metallic gradient
    for y in range(h):
        b = int(34 + 14 * math.sin(y / h * math.pi))
        draw.line([(0, y), (w, y)], fill=(10, 16, b))

    # Glowing outer neon frame (layered emerald-cyan + coral inner bar)
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle([18, 18, w - 18, h - 18], radius=26, outline=(36, 248, 198, 255), width=12)
    gd.rounded_rectangle([36, 36, w - 36, 246], radius=18, outline=(255, 118, 66, 255), width=8)
    gd.line([(54, 738), (w - 54, 738)], fill=(48, 240, 210, 255), width=8)
    outer = glow.filter(ImageFilter.GaussianBlur(radius=10))
    inner = glow.filter(ImageFilter.GaussianBlur(radius=3))
    comp = Image.alpha_composite(img.convert("RGBA"), outer)
    comp = Image.alpha_composite(comp, inner)
    cd = ImageDraw.Draw(comp)
    cd.rounded_rectangle([18, 18, w - 18, h - 18], radius=26, outline=(205, 255, 242, 255), width=5)
    cd.rounded_rectangle([36, 36, w - 36, 246], radius=18, outline=(255, 218, 194, 255), width=3)
    cd.line([(54, 738), (w - 54, 738)], fill=(210, 255, 246, 255), width=3)
    img = comp.convert("RGB")

    # Top "24H" blazing warm coral-orange neon
    f_24 = load_font(118)
    img = draw_neon_text(img, (0, 74), "24H", f_24, (255, 244, 224), (255, 92, 36), radius=10, center_x=w * 0.5)

    # Vertical "营 业 中" glowing warm gold-amber neon
    f_big = load_font(118)
    for idx, ch in enumerate(["营", "业", "中"]):
        img = draw_neon_text(img, (0, 286 + idx * 144), ch, f_big, (255, 250, 228), (255, 168, 32), radius=9, center_x=w * 0.5)

    # Lower "关东煮" + "热咖啡" glowing cyan & warm coral
    f_mid = load_font(76)
    img = draw_neon_text(img, (0, 782), "关东煮", f_mid, (232, 255, 246), (22, 232, 162), radius=8, center_x=w * 0.5)
    # Small glowing dot separator
    d2 = ImageDraw.Draw(img)
    d2.ellipse([w // 2 - 10, 912, w // 2 + 10, 932], fill=(255, 200, 96))
    img = draw_neon_text(img, (0, 962), "热咖啡", f_mid, (255, 236, 224), (255, 86, 62), radius=8, center_x=w * 0.5)

    # Tiny "OPEN" footer
    f_sm = load_font(34, latin=True)
    img = draw_neon_text(img, (0, 1094), "OPEN ALL NIGHT", f_sm, (220, 250, 255), (42, 198, 255), radius=5, center_x=w * 0.5)

    img.save(os.path.join(OUT_DIR, "neon_vertical.png"))


def make_vending_machine(filename, header_text, header_col, accent_col, poster_l1, poster_l2, mode="cold", seed=301):
    w, h = 640, 1024
    bg_col = (232, 240, 248) if mode == "cold" else (246, 236, 226)
    img = Image.new("RGB", (w, h), bg_col)
    draw = ImageDraw.Draw(img)

    # Top glowing header
    draw.rounded_rectangle([24, 24, w - 24, 134], radius=14, fill=header_col, outline=(28, 38, 48), width=4)
    f_hdr = load_font(44)
    f_small = load_font(24, latin=True)
    draw_centered_text(draw, w * 0.5, 52, header_text, f_hdr, (252, 252, 248))

    # Brightly backlit product showcase window
    win_bg = (242, 250, 255) if mode == "cold" else (255, 248, 236)
    draw.rectangle([30, 150, w - 30, 654], fill=win_bg, outline=(52, 62, 74), width=5)

    if mode == "cold":
        palettes = [
            [(36, 156, 228), (226, 54, 52), (48, 178, 108), (242, 186, 46), (62, 118, 212), (242, 128, 48), (44, 186, 182)],
            [(58, 168, 94), (218, 62, 86), (42, 136, 218), (244, 168, 42), (126, 78, 186), (52, 176, 148), (232, 82, 54)],
            [(148, 86, 48), (232, 146, 44), (48, 118, 188), (196, 62, 56), (62, 148, 92), (178, 112, 54), (96, 62, 46)],
        ]
    else:
        palettes = [
            [(168, 84, 42), (228, 142, 46), (208, 56, 48), (112, 64, 42), (242, 194, 62), (76, 148, 82), (186, 98, 48)],
            [(238, 182, 58), (142, 76, 44), (222, 78, 58), (94, 58, 42), (236, 136, 52), (174, 108, 56), (62, 136, 96)],
            [(198, 68, 48), (244, 196, 64), (128, 72, 44), (224, 118, 46), (156, 86, 48), (82, 134, 84), (212, 86, 54)],
        ]

    for row in range(3):
        shelf_y = 290 + row * 165
        draw.rectangle([38, shelf_y, w - 38, shelf_y + 12], fill=(192, 198, 206))
        draw.rectangle([38, shelf_y + 12, w - 38, shelf_y + 42], fill=(34, 42, 52))
        for ci in range(7):
            cx = 76 + ci * 81
            dc = palettes[row][ci]
            if row < 2 and mode == "cold":
                draw.rounded_rectangle([cx - 22, shelf_y - 98, cx + 22, shelf_y - 2], radius=8, fill=dc, outline=(36, 40, 46), width=2)
                draw.rectangle([cx - 9, shelf_y - 114, cx + 9, shelf_y - 96], fill=(244, 248, 252))
                draw.rectangle([cx - 20, shelf_y - 68, cx + 20, shelf_y - 36], fill=(250, 250, 246))
            else:
                draw.rounded_rectangle([cx - 22, shelf_y - 82, cx + 22, shelf_y - 2], radius=6, fill=dc, outline=(36, 36, 40), width=2)
                draw.rectangle([cx - 20, shelf_y - 56, cx + 20, shelf_y - 30], fill=(252, 236, 192))
            is_hot = (mode == "hot") or (row == 2)
            btn_col = (242, 72, 54) if is_hot else (42, 162, 248)
            draw.rounded_rectangle([cx - 19, shelf_y + 18, cx + 19, shelf_y + 36], radius=4, fill=btn_col)

    # Promo decal panel on lower left
    draw.rounded_rectangle([40, 682, 344, 808], radius=10, fill=accent_col, outline=(42, 48, 56), width=3)
    f_ad = load_font(34)
    draw_centered_text(draw, 192, 704, poster_l1, f_ad, (255, 252, 242))
    draw_centered_text(draw, 192, 752, poster_l2, f_ad, (255, 224, 124))

    # Coin/QR payment control console
    draw.rounded_rectangle([368, 682, w - 40, 808], radius=10, fill=(44, 52, 62), outline=(24, 28, 34), width=3)
    draw.rectangle([388, 702, 488, 738], fill=(16, 28, 26))
    draw.text((402, 706), "¥ 5.0", font=f_small, fill=(84, 252, 168))
    draw.ellipse([516, 704, 562, 750], fill=(168, 178, 188), outline=(72, 80, 88), width=3)
    draw.rectangle([388, 756, 562, 788], fill=(24, 30, 36))

    # Illuminated pickup slot
    draw.rounded_rectangle([42, 834, w - 42, 976], radius=14, fill=(32, 38, 46), outline=(128, 136, 146), width=4)
    draw.rectangle([66, 862, w - 66, 948], fill=(18, 22, 28))

    add_subtle_grain(img, strength=3, seed=seed)
    img.save(os.path.join(OUT_DIR, filename))


def make_cooler_drinks():
    """Interior glowing refrigerated beverage showcase wall."""
    w, h = 1200, 900
    img = Image.new("RGB", (w, h), (235, 248, 255))
    draw = ImageDraw.Draw(img)

    # Top glowing blue-green cooler header
    draw.rectangle([0, 0, w, 74], fill=(18, 128, 152))
    f_hdr = load_font(40)
    draw_centered_text(draw, w * 0.5, 16, "冷饮精选  ·  BEVERAGES & CRAFT DRINKS", f_hdr, (248, 255, 255))

    rng = random.Random(512)
    colors = [
        (228, 56, 52), (42, 154, 226), (48, 178, 102), (244, 178, 42),
        (242, 118, 46), (138, 86, 198), (242, 240, 232), (62, 194, 182),
        (188, 72, 96), (72, 112, 198),
    ]
    rows = 5
    row_h = (h - 90) // rows
    for r in range(rows):
        sy = 74 + (r + 1) * row_h - 14
        # Bright under-shelf LED glow
        draw.rectangle([10, 74 + r * row_h, w - 10, 74 + r * row_h + 12], fill=(255, 255, 255))
        # Metal shelf bar + price rail
        draw.rectangle([0, sy, w, sy + 14], fill=(180, 194, 204))
        draw.rectangle([0, sy + 10, w, sy + 18], fill=(242, 96, 46) if r % 2 == 0 else (20, 152, 96))
        for c in range(20):
            bx = 24 + c * 58
            col = colors[(r * 5 + c) % len(colors)]
            bh = rng.randint(86, 114)
            bw = 42
            # Bottle or carton
            if r == 0 or r == 1:
                draw.rounded_rectangle([bx, sy - bh, bx + bw, sy - 2], radius=8, fill=col, outline=(48, 56, 62), width=2)
                draw.rectangle([bx + 12, sy - bh - 12, bx + bw - 12, sy - bh + 2], fill=(245, 245, 245))
                draw.rectangle([bx + 4, sy - int(bh * 0.65), bx + bw - 4, sy - int(bh * 0.32)], fill=(252, 250, 244))
            else:
                draw.rounded_rectangle([bx + 2, sy - bh + 12, bx + bw - 2, sy - 2], radius=5, fill=col, outline=(46, 52, 58), width=2)
                draw.rectangle([bx + 5, sy - int(bh * 0.58), bx + bw - 5, sy - int(bh * 0.28)], fill=(252, 246, 224))

    # Vertical cooler glass door mullions
    for mx in (300, 600, 900):
        draw.rectangle([mx - 8, 74, mx + 8, h], fill=(56, 68, 78))
        draw.rectangle([mx + 12, h // 2 - 70, mx + 22, h // 2 + 70], fill=(210, 222, 230))

    img.save(os.path.join(OUT_DIR, "cooler_drinks.png"))


def make_highway_sign():
    """Authentic green overhead highway viaduct directional sign."""
    w, h = 1000, 360
    img = Image.new("RGB", (w, h), (16, 108, 68))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([14, 14, w - 14, h - 14], radius=20, outline=(246, 250, 248), width=8)

    # Left exit route shield badge
    draw.rounded_rectangle([46, 56, 212, 160], radius=14, fill=(242, 186, 42), outline=(246, 250, 248), width=4)
    f_rt = load_font(56, latin=True)
    draw_centered_text(draw, 129, 76, "S24", f_rt, (22, 32, 26))

    # Up-left arrow graphic below badge
    arrow = [(129, 192), (176, 248), (146, 248), (146, 314), (112, 314), (112, 248), (82, 248)]
    draw.polygon(arrow, fill=(248, 252, 248))

    f_cn = load_font(64)
    f_en = load_font(38, latin=True)
    draw.text((254, 72), "东环高架 · 出口 200m", font=f_cn, fill=(250, 254, 250))
    draw.line([(254, 186), (w - 48, 186)], fill=(198, 232, 212), width=4)
    draw.text((256, 216), "EAST VIADUCT   EXIT 200m", font=f_en, fill=(236, 248, 240))

    add_subtle_grain(img, strength=4, seed=401)
    img.save(os.path.join(OUT_DIR, "highway_sign.png"))


def make_clearance_sign():
    """Yellow-and-black striped viaduct bridge clearance sign: 限高 4.5m."""
    w, h = 560, 220
    img = Image.new("RGB", (w, h), (242, 194, 38))
    draw = ImageDraw.Draw(img)
    # Diagonal black hazard stripes on left & right borders
    for x in range(-h, w + h, 44):
        if x < 90 or x > w - 120:
            draw.polygon([(x, 0), (x + 22, 0), (x - 58, h), (x - 80, h)], fill=(24, 26, 28))
    draw.rectangle([92, 16, w - 92, h - 16], fill=(246, 202, 46), outline=(22, 24, 26), width=8)
    f_main = load_font(74)
    draw_centered_text(draw, w * 0.5, 62, "限高 4.5m", f_main, (22, 24, 26))
    add_subtle_grain(img, strength=5, seed=402)
    img.save(os.path.join(OUT_DIR, "clearance_sign.png"))


def make_store_poster():
    """Warm convenience store window promo poster: 深夜关东煮."""
    w, h = 480, 680
    img = Image.new("RGB", (w, h), (252, 242, 218))
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 16, w - 16, h - 16], outline=(232, 86, 42), width=8)
    draw.rectangle([16, 16, w - 16, 138], fill=(232, 86, 42))
    f_top = load_font(52)
    f_mid = load_font(44)
    f_sub = load_font(32)
    draw_centered_text(draw, w * 0.5, 42, "深夜暖心热食", f_top, (255, 252, 240))
    draw.ellipse([90, 174, 390, 474], fill=(252, 212, 118), outline=(218, 92, 38), width=6)
    draw_oden_icon(draw, w * 0.5, 326, scale=2.45)
    draw_centered_text(draw, w * 0.5, 510, "关东煮 · 现煮热饮", f_mid, (36, 42, 38))
    draw_centered_text(draw, w * 0.5, 588, "24H 全天候供应", f_sub, (18, 132, 82))
    add_subtle_grain(img, strength=4, seed=403)
    img.save(os.path.join(OUT_DIR, "store_poster.png"))


def make_phone_sign():
    """Glowing payphone booth header plaque."""
    w, h = 480, 160
    img = Image.new("RGB", (w, h), (16, 152, 114))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([12, 12, w - 12, h - 12], radius=14, outline=(244, 254, 248), width=6)
    f = load_font(56)
    draw_centered_text(draw, w * 0.5, 46, "公用电话 · TEL", f, (252, 255, 252))
    img.save(os.path.join(OUT_DIR, "phone_sign.png"))


def main():
    make_fascia_signboard(
        "signboard_main.png",
        "24H 便利店 · 深夜食堂",
        "OPEN 24 HOURS   ·   HOT ODEN  &  FRESH COFFEE",
        icon_mode="main",
    )
    make_fascia_signboard(
        "signboard_side.png",
        "24H 便利店 · 关东煮 · 热咖啡",
        "RAINY NIGHT SANCTUARY   ·   SNACKS  &  DRINKS",
        icon_mode="side",
    )
    make_neon_vertical()
    make_vending_machine(
        "vending_cold.png",
        "冷热饮品 · DRINKS",
        header_col=(24, 118, 186),
        accent_col=(18, 136, 102),
        poster_l1="雨夜特饮",
        poster_l2="冰爽苏打 · 热茶",
        mode="cold",
        seed=301,
    )
    make_vending_machine(
        "vending_hot.png",
        "现磨咖啡 · 热饮",
        header_col=(214, 68, 46),
        accent_col=(224, 114, 38),
        poster_l1="深夜暖手",
        poster_l2="热拿铁 · 玉米浓汤",
        mode="hot",
        seed=302,
    )
    make_cooler_drinks()
    make_highway_sign()
    make_clearance_sign()
    make_store_poster()
    make_phone_sign()
    print("Generated all 10 PNG textures in:", OUT_DIR)


if __name__ == "__main__":
    main()
