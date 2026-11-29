"""Generate crisp PIL textures for Diorama #11: European Clocktower & Vintage Tram."""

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
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(OUT_DIR, exist_ok=True)

FONT_SERIF_BOLD = r"C:\Windows\Fonts\georgiab.ttf"
FONT_SERIF_REG = r"C:\Windows\Fonts\georgia.ttf"
FONT_SERIF_ITALIC = r"C:\Windows\Fonts\georgiai.ttf"
FONT_ZH_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def draw_centered_text(draw, xy, text, font, fill, shadow=None, shadow_offset=(3, 3)):
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = xy[0] - w / 2 - bbox[0]
    y = xy[1] - h / 2 - bbox[1]
    if shadow is not None:
        draw.text((x + shadow_offset[0], y + shadow_offset[1]), text, font=font, fill=shadow)
    draw.text((x, y), text, font=font, fill=fill)


def make_clock_dial():
    size = 1024
    img = Image.new("RGBA", (size, size), (242, 206, 132, 255))
    cx, cy = size // 2, size // 2

    # Warm backlit radial gradient (cream-gold center -> rich honey-amber edge)
    px = img.load()
    max_r = size * 0.5
    for y in range(size):
        dy = y - cy
        for x in range(size):
            dx = x - cx
            r = math.hypot(dx, dy) / max_r
            t = min(1.0, max(0.0, r))
            # Warm sunlit opal glass glow
            rr = int(255 - 32 * (t ** 1.6))
            gg = int(236 - 68 * (t ** 1.45))
            bb = int(176 - 92 * (t ** 1.35))
            # Subtle outer vignette inside bezel
            if t > 0.88:
                v = (t - 0.88) / 0.12
                rr = int(rr * (1 - 0.22 * v))
                gg = int(gg * (1 - 0.25 * v))
                bb = int(bb * (1 - 0.28 * v))
            px[x, y] = (rr, gg, bb, 255)

    draw = ImageDraw.Draw(img)

    ink = (22, 18, 15, 255)
    brass = (128, 86, 28, 255)
    soft_gold = (176, 128, 52, 255)

    # Outer decorative rings and railroad minute track
    r_outer = 472
    r_track_out = 452
    r_track_in = 422
    r_inner_ring = 294

    draw.ellipse((cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer), outline=ink, width=10)
    draw.ellipse((cx - r_track_out, cy - r_track_out, cx + r_track_out, cy + r_track_out), outline=ink, width=6)
    draw.ellipse((cx - r_track_in, cy - r_track_in, cx + r_track_in, cy + r_track_in), outline=ink, width=5)
    draw.ellipse((cx - r_inner_ring, cy - r_inner_ring, cx + r_inner_ring, cy + r_inner_ring), outline=brass, width=6)
    draw.ellipse((cx - (r_inner_ring - 16), cy - (r_inner_ring - 16),
                  cx + (r_inner_ring - 16), cy + (r_inner_ring - 16)), outline=soft_gold, width=3)

    # 60 minute ticks + 12 bold hour diamonds
    for i in range(60):
        ang = math.radians(i * 6 - 90)
        ca, sa = math.cos(ang), math.sin(ang)
        if i % 5 == 0:
            x1, y1 = cx + ca * (r_track_in - 6), cy + sa * (r_track_in - 6)
            x2, y2 = cx + ca * (r_track_out + 4), cy + sa * (r_track_out + 4)
            draw.line((x1, y1, x2, y2), fill=ink, width=11)
        else:
            x1, y1 = cx + ca * r_track_in, cy + sa * r_track_in
            x2, y2 = cx + ca * r_track_out, cy + sa * r_track_out
            draw.line((x1, y1, x2, y2), fill=ink, width=4)

    # Central Victorian sunburst rosette
    for i in range(24):
        ang = math.radians(i * 15)
        r_len = 248 if i % 2 == 0 else 190
        ca, sa = math.cos(ang), math.sin(ang)
        perp_x, perp_y = -sa * 12, ca * 12
        poly = [
            (cx, cy),
            (cx + ca * 56 + perp_x, cy + sa * 56 + perp_y),
            (cx + ca * r_len, cy + sa * r_len),
            (cx + ca * 56 - perp_x, cy + sa * 56 - perp_y),
        ]
        draw.polygon(poly, fill=(214, 166, 86, 130), outline=soft_gold)

    draw.ellipse((cx - 86, cy - 86, cx + 86, cy + 86), fill=(248, 224, 158, 255), outline=brass, width=6)
    draw.ellipse((cx - 54, cy - 54, cx + 54, cy + 54), outline=soft_gold, width=3)

    # Crisp upright Roman numerals around chapter ring
    numerals = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    font_rom = load_font(FONT_SERIF_BOLD, 84)
    r_num = 356
    for idx, num in enumerate(numerals):
        ang = math.radians(idx * 30 - 90)
        nx = cx + math.cos(ang) * r_num
        ny = cy + math.sin(ang) * r_num
        # Render onto small canvas to rotate cleanly around dial (classic tower clock orientation)
        tile = Image.new("RGBA", (220, 140), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        draw_centered_text(td, (110, 70), num, font_rom, ink)
        rot_deg = -(idx * 30)
        # Keep bottom numerals readable or classic radial; radial with IV/V/VI/VII/VIII rotated looks authentic
        rotated = tile.rotate(rot_deg, resample=Image.BICUBIC, expand=True)
        rx = int(nx - rotated.width / 2)
        ry = int(ny - rotated.height / 2)
        img.alpha_composite(rotated, (rx, ry))

    # Subtle center pin mark
    draw.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=ink)

    out_path = os.path.join(OUT_DIR, "clock_dial.png")
    img.convert("RGB").save(out_path, "PNG")
    print("Saved:", out_path)


def make_bakery_sign():
    w, h = 1536, 384
    img = Image.new("RGBA", (w, h), (18, 52, 40, 255))
    px = img.load()
    # Deep heritage forest-emerald vertical subtle gradient
    for y in range(h):
        t = y / (h - 1)
        rr = int(14 + 12 * (1 - abs(t - 0.5) * 1.4))
        gg = int(46 + 18 * (1 - abs(t - 0.5) * 1.4))
        bb = int(35 + 12 * (1 - abs(t - 0.5) * 1.4))
        for x in range(w):
            px[x, y] = (rr, gg, bb, 255)

    draw = ImageDraw.Draw(img)
    gold = (242, 204, 114, 255)
    cream = (252, 238, 198, 255)
    dark_gold = (164, 122, 52, 255)
    shadow = (8, 22, 16, 255)

    # Ornate double gold frame
    draw.rounded_rectangle((18, 18, w - 18, h - 18), radius=14, outline=gold, width=7)
    draw.rounded_rectangle((34, 34, w - 34, h - 34), radius=8, outline=dark_gold, width=3)

    # Corner gold rosettes
    for cx, cy in [(58, 58), (w - 58, 58), (58, h - 58), (w - 58, h - 58)]:
        draw.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=gold)
        draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(20, 54, 42, 255))

    # Decorative wheat / diamond side ornaments
    for side in (-1, 1):
        ox = w // 2 + side * 595
        oy = h // 2
        pts = [(ox, oy - 22), (ox + 18, oy), (ox, oy + 22), (ox - 18, oy)]
        draw.polygon(pts, fill=gold)
        draw.line((ox - side * 55, oy, ox - side * 24, oy), fill=gold, width=4)

    font_main = load_font(FONT_SERIF_BOLD, 112)
    font_sub = load_font(FONT_ZH_BOLD, 66)

    draw_centered_text(draw, (w // 2, 128), "BOULANGERIE", font_main, gold, shadow=shadow, shadow_offset=(4, 5))
    # Thin horizontal divider
    draw.line((320, 212, w - 320, 212), fill=dark_gold, width=3)
    draw.ellipse((w // 2 - 7, 205, w // 2 + 7, 219), fill=gold)

    draw_centered_text(draw, (w // 2, 282), "时光烘焙 · 欧式手作咖啡", font_sub, cream, shadow=shadow, shadow_offset=(3, 4))

    out_path = os.path.join(OUT_DIR, "bakery_sign.png")
    img.convert("RGB").save(out_path, "PNG")
    print("Saved:", out_path)


def make_tram_route_front():
    w, h = 1024, 256
    img = Image.new("RGBA", (w, h), (26, 20, 14, 255))
    draw = ImageDraw.Draw(img)

    # Warm illuminated inner glass window panel
    draw.rounded_rectangle((14, 14, w - 14, h - 14), radius=12, fill=(38, 28, 18, 255), outline=(228, 186, 98, 255), width=8)

    # Left route number illuminated amber box
    draw.rounded_rectangle((34, 34, 246, h - 34), radius=10, fill=(246, 188, 72, 255), outline=(255, 224, 140, 255), width=4)
    font_num = load_font(FONT_SERIF_BOLD, 124)
    draw_centered_text(draw, (140, h // 2 - 4), "09", font_num, (22, 34, 24, 255))

    # Right backlit glowing cream-gold lettering
    font_top = load_font(FONT_SERIF_BOLD, 66)
    font_bot = load_font(FONT_ZH_BOLD, 46)
    draw_centered_text(draw, (620, 88), "CLOCKTOWER SQ.", font_top, (255, 226, 148, 255))
    draw.line((290, 140, w - 54, 140), fill=(198, 152, 74, 255), width=3)
    draw_centered_text(draw, (620, 184), "LINE 09 · 钟楼广场环线", font_bot, (246, 212, 134, 255))

    out_path = os.path.join(OUT_DIR, "tram_route_front.png")
    img.convert("RGB").save(out_path, "PNG")
    print("Saved:", out_path)


def make_tram_side_plate():
    w, h = 1024, 224
    img = Image.new("RGBA", (w, h), (238, 224, 190, 255))
    draw = ImageDraw.Draw(img)
    green = (20, 66, 46, 255)
    gold = (176, 132, 48, 255)

    draw.rectangle((10, 10, w - 10, h - 10), outline=green, width=10)
    draw.rectangle((24, 24, w - 24, h - 24), outline=gold, width=4)

    font_main = load_font(FONT_SERIF_BOLD, 46)
    font_sub = load_font(FONT_ZH_BOLD, 40)
    draw_centered_text(draw, (w // 2, 82), "09  OLD TOWN · CLOCKTOWER", font_main, green)
    draw_centered_text(draw, (w // 2, 152), "旧城古街 — 钟楼广场", font_sub, (72, 52, 30, 255))

    out_path = os.path.join(OUT_DIR, "tram_side_plate.png")
    img.convert("RGB").save(out_path, "PNG")
    print("Saved:", out_path)


def make_cafe_chalkboard():
    w, h = 768, 1024
    img = Image.new("RGBA", (w, h), (30, 34, 36, 255))
    px = img.load()
    # Subtle dusty slate texture
    for y in range(h):
        for x in range(w):
            v = ((x * 37 + y * 17) ^ (x * 13 - y * 29)) & 15
            n = int((v - 7) * 0.7)
            px[x, y] = (30 + n, 34 + n, 36 + n, 255)

    draw = ImageDraw.Draw(img)
    chalk_w = (242, 238, 224, 255)
    chalk_y = (248, 212, 118, 255)
    chalk_r = (232, 146, 112, 255)

    draw.rounded_rectangle((32, 32, w - 32, h - 32), radius=16, outline=chalk_w, width=5)
    draw.rounded_rectangle((46, 46, w - 46, h - 46), radius=10, outline=(140, 142, 136, 255), width=2)

    f_title = load_font(FONT_SERIF_BOLD, 64)
    f_sub = load_font(FONT_SERIF_BOLD, 52)
    f_zh = load_font(FONT_ZH_BOLD, 48)
    f_item = load_font(FONT_SERIF_REG, 38)
    f_small = load_font(FONT_SERIF_ITALIC, 34)

    draw_centered_text(draw, (w // 2, 118), "TODAY'S MENU", f_title, chalk_y)
    draw.line((110, 170, w - 110, 170), fill=chalk_w, width=4)

    draw_centered_text(draw, (w // 2, 238), "FRESH CROISSANTS", f_sub, chalk_w)
    draw_centered_text(draw, (w // 2, 304), "& ESPRESSO", f_sub, chalk_r)
    draw_centered_text(draw, (w // 2, 380), "现烤牛角包 · 意式浓缩", f_zh, chalk_y)

    # Chalk coffee cup icon
    cx, cy = w // 2, 502
    draw.arc((cx - 72, cy - 35, cx + 72, cy + 55), start=0, end=180, fill=chalk_w, width=7)
    draw.line((cx - 72, cy + 10, cx + 72, cy + 10), fill=chalk_w, width=6)
    draw.arc((cx + 55, cy - 10, cx + 98, cy + 32), start=-90, end=90, fill=chalk_w, width=6)
    draw.line((cx - 94, cy + 62, cx + 94, cy + 62), fill=chalk_y, width=6)
    # Steam curls
    for sx in (-30, 0, 30):
        draw.arc((cx + sx - 12, cy - 75, cx + sx + 12, cy - 22), start=90, end=270, fill=chalk_y, width=4)

    draw.line((120, 602, w - 120, 602), fill=(150, 152, 146, 255), width=3)

    items = [
        ("Butter Croissant", "3.50"),
        ("Artisan Baguette", "2.80"),
        ("Cappuccino / Latte", "4.20"),
        ("Apple Cinnamon Tart", "4.80"),
    ]
    y0 = 642
    for name, price in items:
        draw.text((92, y0), name, font=f_item, fill=chalk_w)
        draw.text((w - 188, y0), price, font=f_item, fill=chalk_y)
        y0 += 58

    draw.line((150, 892, w - 150, 892), fill=(120, 122, 118, 255), width=2)
    draw_centered_text(draw, (w // 2, 936), "Open Daily · 07:00 - 21:00", f_small, chalk_r)

    out_path = os.path.join(OUT_DIR, "cafe_chalkboard.png")
    img.convert("RGB").save(out_path, "PNG")
    print("Saved:", out_path)


def make_kiosk_poster():
    w, h = 768, 1024
    img = Image.new("RGBA", (w, h), (236, 218, 182, 255))
    draw = ImageDraw.Draw(img)

    navy = (32, 42, 66, 255)
    terra = (172, 68, 46, 255)
    gold = (224, 168, 64, 255)
    cream = (246, 232, 198, 255)

    draw.rectangle((24, 24, w - 24, h - 24), fill=cream, outline=navy, width=10)
    draw.rectangle((42, 42, w - 42, h - 42), outline=terra, width=4)

    # Top banner
    draw.rectangle((64, 66, w - 64, 224), fill=navy)
    f_hdr = load_font(FONT_SERIF_BOLD, 60)
    f_zh = load_font(FONT_ZH_BOLD, 44)
    draw_centered_text(draw, (w // 2, 120), "AUTUMN CONCERT", f_hdr, gold)
    draw_centered_text(draw, (w // 2, 184), "老城黄昏室内乐 · 钟楼音乐季", f_zh, cream)

    # Mid stylized golden dusk art-deco illustration
    draw.rectangle((64, 250, w - 64, 740), fill=(52, 54, 82, 255))
    # Setting sun disc
    draw.ellipse((w // 2 - 155, 310, w // 2 + 155, 620), fill=gold)
    # Stylized clocktower spire silhouette
    draw.polygon([(w // 2, 278), (w // 2 - 58, 445), (w // 2 + 58, 445)], fill=navy)
    draw.rectangle((w // 2 - 72, 445, w // 2 + 72, 740), fill=terra)
    draw.ellipse((w // 2 - 36, 488, w // 2 + 36, 560), fill=cream, outline=navy, width=5)
    # Stylized roofs
    draw.polygon([(64, 620), (260, 560), (320, 740), (64, 740)], fill=navy)
    draw.polygon([(450, 600), (704, 540), (704, 740), (450, 740)], fill=navy)

    # Bottom typography
    f_bot = load_font(FONT_SERIF_BOLD, 44)
    f_sub = load_font(FONT_SERIF_REG, 36)
    draw_centered_text(draw, (w // 2, 814), "CLOCKTOWER SQUARE", f_bot, navy)
    draw_centered_text(draw, (w // 2, 878), "EVERY FRIDAY · 18:00", f_sub, terra)
    draw_centered_text(draw, (w // 2, 932), "LINE 09 TRAM STOP", f_sub, navy)

    out_path = os.path.join(OUT_DIR, "kiosk_poster.png")
    img.convert("RGB").save(out_path, "PNG")
    print("Saved:", out_path)


def make_tram_stop_sign():
    size = 512
    img = Image.new("RGBA", (size, size), (242, 232, 206, 255))
    draw = ImageDraw.Draw(img)
    green = (22, 72, 50, 255)
    gold = (226, 176, 68, 255)
    cream = (248, 240, 218, 255)

    draw.ellipse((16, 16, size - 16, size - 16), fill=green, outline=gold, width=16)
    draw.ellipse((44, 44, size - 44, size - 44), outline=cream, width=5)

    f_big = load_font(FONT_SERIF_BOLD, 148)
    f_mid = load_font(FONT_SERIF_BOLD, 54)
    f_sm = load_font(FONT_ZH_BOLD, 42)
    draw_centered_text(draw, (size // 2, 162), "09", f_big, gold)
    draw_centered_text(draw, (size // 2, 290), "TRAM STOP", f_mid, cream)
    draw_centered_text(draw, (size // 2, 362), "钟楼广场站", f_sm, gold)

    out_path = os.path.join(OUT_DIR, "tram_stop_sign.png")
    img.convert("RGB").save(out_path, "PNG")
    print("Saved:", out_path)


if __name__ == "__main__":
    make_clock_dial()
    make_bakery_sign()
    make_tram_route_front()
    make_tram_side_plate()
    make_cafe_chalkboard()
    make_kiosk_poster()
    make_tram_stop_sign()
    print("All textures generated successfully.")
