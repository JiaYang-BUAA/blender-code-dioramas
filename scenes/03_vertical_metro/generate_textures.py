"""Generate high-DPI Simplified Chinese signboards, metro wayfinding, and neon signs.

Uses Microsoft YaHei Bold (msyhbd.ttc) and Segoe UI Bold (segoeuib.ttf).
All arrows are drawn geometrically as polygons (ZERO Unicode arrows / tofu boxes).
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
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
FONT_ZH = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_EN = r"C:\Windows\Fonts\segoeuib.ttf"


def zh(size):
    return ImageFont.truetype(FONT_ZH, size)


def en(size):
    return ImageFont.truetype(FONT_EN, size)


def draw_centered_text(draw, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    tx = x0 + (x1 - x0 - tw) / 2 - bb[0]
    ty = y0 + (y1 - y0 - th) / 2 - bb[1]
    draw.text((tx, ty), text, font=font, fill=fill)


def draw_left_text(draw, x, yc, text, font, fill):
    bb = draw.textbbox((0, 0), text, font=font)
    th = bb[3] - bb[1]
    ty = yc - th / 2 - bb[1]
    draw.text((x - bb[0], ty), text, font=font, fill=fill)
    return bb[2] - bb[0]


def draw_arrow_left(draw, cx, cy, size, fill):
    s = size
    pts = [
        (cx - s * 0.55, cy),
        (cx - s * 0.02, cy - s * 0.44),
        (cx - s * 0.02, cy - s * 0.19),
        (cx + s * 0.55, cy - s * 0.19),
        (cx + s * 0.55, cy + s * 0.19),
        (cx - s * 0.02, cy + s * 0.19),
        (cx - s * 0.02, cy + s * 0.44),
    ]
    draw.polygon(pts, fill=fill)


def draw_arrow_up_right(draw, cx, cy, size, fill):
    # Clean 45-degree diagonal arrow pointing upper-right (toward escalator)
    import math
    s = size * 0.52
    # Define shaft & head pointing right (+x), then rotate -45 deg (screen y down)
    raw = [
        (1.0, 0.0),
        (0.05, -0.82),
        (0.05, -0.34),
        (-0.95, -0.34),
        (-0.95, 0.34),
        (0.05, 0.34),
        (0.05, 0.82),
    ]
    ang = -math.pi / 4.0
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(cx + (x * ca - y * sa) * s, cy + (x * sa + y * ca) * s) for x, y in raw]
    draw.polygon(pts, fill=fill)


def add_glow_layer(base_img, draw_fn, blur_radius=12, passes=2):
    glow = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    draw_fn(gd)
    for _ in range(passes):
        glow = glow.filter(ImageFilter.GaussianBlur(blur_radius))
    return Image.alpha_composite(base_img, glow)


def make_metro_header():
    """Main station header: 山城地铁 · 2号线"""
    w, h = 1536, 320
    img = Image.new("RGBA", (w, h), (16, 28, 46, 255))
    d = ImageDraw.Draw(img)

    # Top emerald accent bar (Chongqing Line 2 signature green)
    d.rectangle([0, 0, w, 24], fill=(16, 168, 118, 255))
    d.rectangle([0, h - 14, w, h], fill=(32, 54, 82, 255))
    # Inner sleek border
    d.rectangle([10, 34, w - 10, h - 24], outline=(70, 110, 148, 255), width=3)

    # Line 2 emerald pill badge on left
    bx0, by0, bx1, by1 = 56, 62, 252, 258
    d.ellipse([bx0, by0, bx1, by1], fill=(18, 176, 124, 255), outline=(220, 255, 244, 255), width=7)
    draw_centered_text(d, (bx0, by0 - 6, bx1, by1 - 6), "2", en(134), (255, 255, 255, 255))

    # Main Chinese station title
    draw_left_text(d, 305, 134, "山城地铁 · 2号线", zh(114), (245, 252, 255, 255))
    # Subtle English subtitle
    draw_left_text(d, 310, 242, "SHANCHENG METRO   LINE 2   UNDERGROUND STATION", en(34), (146, 212, 216, 255))

    path = os.path.join(OUT_DIR, "sign_metro_header.png")
    img.convert("RGB").save(path)
    return path


def make_metro_wayfinding():
    """Hanging directional sign: [<-] 2号线 · 往江北  |  出口 EXIT [↗]"""
    w, h = 1408, 300
    img = Image.new("RGBA", (w, h), (14, 26, 44, 255))
    d = ImageDraw.Draw(img)

    # Left half: dark navy with emerald stripe; Right half: bright amber-gold exit zone
    split = 830
    d.rectangle([0, 0, split, 20], fill=(18, 178, 124, 255))
    d.rectangle([split, 0, w, h], fill=(232, 168, 22, 255))
    d.rectangle([split, 0, w, 20], fill=(255, 220, 96, 255))
    # Crisp dark separator
    d.rectangle([split - 5, 0, split + 5, h], fill=(8, 14, 24, 255))

    # Left arrow polygon
    draw_arrow_left(d, 92, 152, 118, (240, 252, 255, 255))

    # Line 2 badge
    d.ellipse([166, 86, 286, 206], fill=(18, 176, 124, 255), outline=(235, 255, 248, 255), width=5)
    draw_centered_text(d, (166, 82, 286, 202), "2", en(82), (255, 255, 255, 255))

    # Left text
    draw_left_text(d, 314, 124, "2号线 · 往江北", zh(68), (246, 252, 255, 255))
    draw_left_text(d, 318, 212, "TO JIANGBEI   PLATFORM 1", en(30), (140, 208, 214, 255))

    # Right half: 出口 EXIT + up-right arrow
    draw_left_text(d, split + 44, 112, "出口", zh(88), (18, 24, 34, 255))
    draw_left_text(d, split + 48, 214, "EXIT  ESCALATOR", en(36), (26, 32, 42, 255))
    draw_arrow_up_right(d, w - 102, 148, 132, (18, 24, 34, 255))

    path = os.path.join(OUT_DIR, "sign_metro_wayfinding.png")
    img.convert("RGB").save(path)
    return path


def make_metro_map():
    """Illuminated Line 2 route map strip for platform lightbox and PSD header."""
    w, h = 1536, 360
    img = Image.new("RGBA", (w, h), (236, 244, 248, 255))
    d = ImageDraw.Draw(img)

    # Top header band
    d.rectangle([0, 0, w, 78], fill=(16, 46, 68, 255))
    d.rectangle([0, 78, w, 90], fill=(18, 176, 124, 255))
    draw_left_text(d, 36, 38, "山城轨道交通 2号线 线路图", zh(44), (245, 252, 255, 255))
    draw_left_text(d, 960, 40, "LINE 2  ROUTE MAP", en(34), (156, 224, 206, 255))

    # Horizontal emerald route line
    ly = 212
    d.rectangle([90, ly - 10, w - 90, ly + 10], fill=(18, 174, 120, 255))

    stations = [
        ("较场口", "Jiaochaokou", False),
        ("临江门", "Linjiangmen", False),
        ("曾家岩", "Zengjiayan", False),
        ("李子坝", "Liziba", True),
        ("佛图关", "Fotuguan", False),
        ("大坪", "Daping", False),
        ("江北城", "Jiangbei", False),
    ]
    n = len(stations)
    for i, (cn, en_name, current) in enumerate(stations):
        cx = int(128 + i * (w - 256) / (n - 1))
        if current:
            d.ellipse([cx - 28, ly - 28, cx + 28, ly + 28], fill=(232, 64, 44, 255), outline=(255, 255, 255, 255), width=6)
            d.ellipse([cx - 10, ly - 10, cx + 10, ly + 10], fill=(255, 245, 210, 255))
            # Current pill tag above
            d.rounded_rectangle([cx - 88, 102, cx + 88, 148], radius=14, fill=(224, 58, 40, 255))
            draw_centered_text(d, (cx - 88, 100, cx + 88, 146), "本站", zh(30), (255, 255, 255, 255))
            draw_centered_text(d, (cx - 95, 252, cx + 95, 304), cn, zh(42), (196, 38, 24, 255))
        else:
            d.ellipse([cx - 19, ly - 19, cx + 19, ly + 19], fill=(255, 255, 255, 255), outline=(14, 148, 104, 255), width=6)
            draw_centered_text(d, (cx - 95, 254, cx + 95, 302), cn, zh(36), (20, 34, 48, 255))
        draw_centered_text(d, (cx - 95, 308, cx + 95, 342), en_name, en(22), (76, 98, 114, 255))

    path = os.path.join(OUT_DIR, "sign_metro_map.png")
    img.convert("RGB").save(path)
    return path


def make_metro_exit():
    """Metro canopy fascia sign: 地铁口 · METRO"""
    w, h = 1280, 280
    img = Image.new("RGBA", (w, h), (18, 30, 44, 255))
    d = ImageDraw.Draw(img)

    # Top & bottom emerald-teal luminous accent bars
    d.rectangle([0, 0, w, 20], fill=(22, 198, 148, 255))
    d.rectangle([0, h - 18, w, h], fill=(22, 198, 148, 255))

    # Stylized Metro M emblem badge on left
    d.rounded_rectangle([44, 48, 224, 232], radius=28, fill=(20, 186, 136, 255))
    draw_centered_text(d, (44, 42, 224, 228), "M", en(134), (255, 255, 255, 255))

    # Main bilingual text
    draw_left_text(d, 268, 136, "地铁口 · METRO", zh(102), (245, 255, 252, 255))

    # Line 2 small badge on right
    d.ellipse([1104, 72, 1232, 200], fill=(242, 168, 28, 255), outline=(255, 252, 235, 255), width=5)
    draw_centered_text(d, (1104, 68, 1232, 196), "2", en(88), (22, 26, 34, 255))

    path = os.path.join(OUT_DIR, "sign_metro_exit.png")
    img.convert("RGB").save(path)
    return path


def make_noodle_main():
    """Warm traditional Chongqing noodle shop signboard: 老山城小面"""
    w, h = 1280, 320
    img = Image.new("RGBA", (w, h), (138, 22, 18, 255))
    d = ImageDraw.Draw(img)

    # Subtle warm vignette border & traditional double gold frame
    d.rectangle([14, 14, w - 14, h - 14], outline=(245, 196, 86, 255), width=8)
    d.rectangle([30, 30, w - 30, h - 30], outline=(228, 168, 62, 255), width=3)

    # Traditional corner squares
    for cx, cy in [(46, 46), (w - 66, 46), (46, h - 66), (w - 66, h - 66)]:
        d.rectangle([cx, cy, cx + 20, cy + 20], fill=(245, 196, 86, 255))

    # Red stamp seal on left
    d.rounded_rectangle([84, 76, 210, 244], radius=14, fill=(182, 34, 24, 255), outline=(248, 206, 108, 255), width=5)
    draw_centered_text(d, (84, 82, 210, 162), "重", zh(56), (255, 234, 174, 255))
    draw_centered_text(d, (84, 156, 210, 236), "庆", zh(56), (255, 234, 174, 255))

    # Main bold warm-gold title
    draw_centered_text(d, (236, 44, w - 70, 216), "老山城小面", zh(134), (255, 236, 178, 255))
    draw_centered_text(d, (236, 218, w - 70, 278), "麻辣鲜香 · 地道山城味 · 手工碱水面", zh(36), (252, 198, 114, 255))

    path = os.path.join(OUT_DIR, "sign_noodle_main.png")
    img.convert("RGB").save(path)
    return path


def make_noodle_menu():
    """Backlit interior stall menu board."""
    w, h = 1024, 448
    img = Image.new("RGBA", (w, h), (252, 236, 204, 255))
    d = ImageDraw.Draw(img)

    # Top crimson header banner
    d.rectangle([0, 0, w, 104], fill=(156, 26, 20, 255))
    d.rectangle([12, 12, w - 12, h - 12], outline=(156, 26, 20, 255), width=6)
    draw_centered_text(d, (0, 6, w, 98), "老山城小面 · 价目表", zh(56), (255, 234, 176, 255))

    items = [
        ("招牌豌杂面", "14元", "红烧牛肉面", "20元"),
        ("麻辣小面", "10元", "手工酸辣粉", "12元"),
        ("红油抄手", "14元", "红糖冰粉", "6元"),
    ]
    for idx, (n1, p1, n2, p2) in enumerate(items):
        y = 166 + idx * 96
        if idx > 0:
            d.line([(42, y - 48), (w - 42, y - 48)], fill=(214, 182, 134, 255), width=2)
        draw_left_text(d, 56, y, n1, zh(46), (48, 22, 16, 255))
        draw_left_text(d, 352, y, p1, zh(44), (186, 32, 22, 255))
        draw_left_text(d, 544, y, n2, zh(46), (48, 22, 16, 255))
        draw_left_text(d, 840, y, p2, zh(44), (186, 32, 22, 255))

    path = os.path.join(OUT_DIR, "sign_noodle_menu.png")
    img.convert("RGB").save(path)
    return path


def make_vertical_neon(filename, chars, border_color, glow_color, text_color, bg_color, footer_en, size=(448, 1408)):
    """Create a rich dark-backed vertical neon signboard with soft baked bloom."""
    w, h = size
    img = Image.new("RGBA", (w, h), (*bg_color, 255))

    # Glow pass for border & text
    font_main = zh(int(w * 0.54))
    top_pad = 78
    bot_pad = 150
    step_y = (h - top_pad - bot_pad) / len(chars)

    def draw_neon_elements(dr, thick_scale=1.0, use_glow=False):
        bcol = (*glow_color, 255) if use_glow else (*border_color, 255)
        tcol = (*glow_color, 255) if use_glow else (*text_color, 255)
        bw = int(12 * thick_scale)
        dr.rounded_rectangle([24, 24, w - 24, h - 24], radius=34, outline=bcol, width=bw)
        dr.rounded_rectangle([46, 46, w - 46, h - 46], radius=22, outline=bcol, width=max(3, bw // 3))
        for i, ch in enumerate(chars):
            y0 = top_pad + i * step_y
            y1 = y0 + step_y
            draw_centered_text(dr, (44, y0, w - 44, y1), ch, font_main, tcol)

    img = add_glow_layer(img, lambda dr: draw_neon_elements(dr, 1.8, True), blur_radius=18, passes=2)
    img = add_glow_layer(img, lambda dr: draw_neon_elements(dr, 1.15, True), blur_radius=7, passes=1)

    d = ImageDraw.Draw(img)
    draw_neon_elements(d, 1.0, False)

    # Crisp neon footer badge
    d.rounded_rectangle([58, h - 126, w - 58, h - 62], radius=14, fill=(*border_color, 255))
    draw_centered_text(d, (58, h - 128, w - 58, h - 64), footer_en, en(34), (16, 14, 24, 255))

    path = os.path.join(OUT_DIR, filename)
    img.convert("RGB").save(path)
    return path


def make_neon_nightmarket():
    """Vertical neon sign: 24H 夜市"""
    w, h = 448, 1088
    img = Image.new("RGBA", (w, h), (22, 12, 28, 255))

    def draw_elems(dr, glow=False):
        bcol = (255, 72, 118, 255) if glow else (255, 118, 148, 255)
        hcol = (255, 186, 42, 255) if glow else (255, 240, 178, 255)
        tcol = (255, 68, 102, 255) if glow else (255, 224, 232, 255)
        bw = 20 if glow else 11
        dr.rounded_rectangle([24, 24, w - 24, h - 24], radius=34, outline=bcol, width=bw)
        # 24H glowing top banner
        dr.rounded_rectangle([58, 66, w - 58, 230], radius=24, outline=hcol, width=10 if glow else 6)
        draw_centered_text(dr, (58, 60, w - 58, 226), "24H", en(124), hcol)
        # 夜市 stacked bold Chinese
        draw_centered_text(dr, (44, 260, w - 44, 600), "夜", zh(248), tcol)
        draw_centered_text(dr, (44, 600, w - 44, 940), "市", zh(248), tcol)

    img = add_glow_layer(img, lambda dr: draw_elems(dr, True), blur_radius=18, passes=2)
    img = add_glow_layer(img, lambda dr: draw_elems(dr, True), blur_radius=7, passes=1)
    d = ImageDraw.Draw(img)
    draw_elems(d, False)

    d.rounded_rectangle([64, h - 118, w - 64, h - 58], radius=12, fill=(255, 188, 56, 255))
    draw_centered_text(d, (64, h - 120, w - 64, h - 60), "NIGHT MARKET", en(32), (24, 14, 24, 255))

    path = os.path.join(OUT_DIR, "sign_neon_nightmarket.png")
    img.convert("RGB").save(path)
    return path


def make_train_dest():
    """Glowing LED train destination display: 2号线 · 李子坝"""
    w, h = 640, 144
    img = Image.new("RGBA", (w, h), (10, 14, 18, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([6, 6, w - 6, h - 6], outline=(38, 62, 72, 255), width=4)
    # Amber-emerald crisp LED display
    d.rounded_rectangle([20, 22, 114, 122], radius=16, fill=(22, 198, 138, 255))
    draw_centered_text(d, (20, 18, 114, 118), "2", en(78), (12, 18, 22, 255))
    draw_left_text(d, 136, 70, "2号线 · 李子坝", zh(68), (255, 196, 56, 255))
    path = os.path.join(OUT_DIR, "sign_train_dest.png")
    img.convert("RGB").save(path)
    return path


def build_contact_sheet(paths):
    """Assemble all generated signboards into a single contact sheet for fast visual QA."""
    sheet = Image.new("RGB", (2048, 1536), (26, 30, 38))
    d = ImageDraw.Draw(sheet)

    # Layout horizontal signs on left (X=20..1240), vertical neon signs on right (X=1270..2028)
    horizontals = [
        ("sign_metro_header.png", (20, 24, 1220, 260)),
        ("sign_metro_wayfinding.png", (20, 284, 1220, 520)),
        ("sign_metro_map.png", (20, 544, 1220, 816)),
        ("sign_metro_exit.png", (20, 840, 1220, 1080)),
        ("sign_noodle_main.png", (20, 1104, 1220, 1344)),
        ("sign_train_dest.png", (20, 1368, 600, 1508)),
        ("sign_noodle_menu.png", (624, 1260, 1220, 1516)),
    ]
    # Fix overlap between noodle_main and noodle_menu:
    horizontals = [
        ("sign_metro_header.png", (20, 20, 1210, 240)),
        ("sign_metro_wayfinding.png", (20, 260, 1210, 480)),
        ("sign_metro_map.png", (20, 500, 1210, 760)),
        ("sign_metro_exit.png", (20, 780, 1210, 1000)),
        ("sign_noodle_main.png", (20, 1020, 1210, 1240)),
        ("sign_noodle_menu.png", (20, 1260, 680, 1516)),
        ("sign_train_dest.png", (710, 1320, 1210, 1456)),
    ]
    verticals = [
        ("sign_neon_monorail.png", (1250, 24, 1490, 780)),
        ("sign_neon_teahouse.png", (1520, 24, 1760, 760)),
        ("sign_neon_nightmarket.png", (1790, 24, 2028, 640)),
    ]

    for name, box in horizontals + verticals:
        p = os.path.join(OUT_DIR, name)
        im = Image.open(p)
        bw, bh = box[2] - box[0], box[3] - box[1]
        im.thumbnail((bw, bh), Image.Resampling.LANCZOS)
        ox = box[0] + (bw - im.width) // 2
        oy = box[1] + (bh - im.height) // 2
        sheet.paste(im, (ox, oy))
        d.rectangle([ox - 2, oy - 2, ox + im.width + 2, oy + im.height + 2], outline=(90, 100, 120), width=2)

    out_path = os.path.join(OUT_DIR, "textures_preview.png")
    sheet.save(out_path)
    return out_path


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    paths = [
        make_metro_header(),
        make_metro_wayfinding(),
        make_metro_map(),
        make_metro_exit(),
        make_noodle_main(),
        make_noodle_menu(),
        make_vertical_neon(
            "sign_neon_monorail.png",
            list("轻轨穿楼"),
            border_color=(255, 76, 62),
            glow_color=(255, 52, 42),
            text_color=(255, 242, 232),
            bg_color=(24, 12, 16),
            footer_en="LIZIBA MONORAIL",
            size=(448, 1408),
        ),
        make_vertical_neon(
            "sign_neon_teahouse.png",
            list("山城茶馆"),
            border_color=(28, 232, 194),
            glow_color=(16, 212, 176),
            text_color=(236, 255, 250),
            bg_color=(10, 24, 30),
            footer_en="TEA HOUSE",
            size=(416, 1320),
        ),
        make_neon_nightmarket(),
        make_train_dest(),
    ]
    preview = build_contact_sheet(paths)
    print(f"Generated {len(paths)} sign textures + preview: {preview}")


if __name__ == "__main__":
    main()
