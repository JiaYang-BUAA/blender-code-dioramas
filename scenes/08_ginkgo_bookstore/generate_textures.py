"""Generate crisp stylized PNG textures for the Ginkgo Bookstore diorama."""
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

FONT_DIR = r"C:\Windows\Fonts"


def load_font(candidates, size):
    for name in candidates:
        path = os.path.join(FONT_DIR, name)
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


CJK_SERIF = ["Source Han Serif SC Heavy (TrueType).ttf", "NotoSerifSC-VF.ttf", "simsun.ttc", "msyhbd.ttc"]
CJK_SANS = ["msyhbd.ttc", "Noto Sans SC Bold (TrueType).otf", "SourceHanSansCN-Normal.ttf", "simhei.ttf"]
LATIN_SERIF = ["georgiab.ttf", "georgia.ttf", "NotoSerif-Bold.ttf", "arialbd.ttf"]
LATIN_SANS = ["NotoSans-Bold.ttf", "segoeuib.ttf", "arialbd.ttf"]


def draw_ginkgo_icon(draw, cx, cy, r, fill, stem_color=None):
    """Draw a clean minimalist fan-shaped bilobed ginkgo leaf emblem."""
    pts = []
    # Left lobe
    for i in range(18):
        t = i / 17.0
        ang = math.radians(150 - t * 56)
        rad = r * (0.94 + 0.08 * math.sin(t * math.pi))
        pts.append((cx + math.cos(ang) * rad, cy - math.sin(ang) * rad))
    # Center notch
    pts.append((cx, cy - r * 0.62))
    # Right lobe
    for i in range(18):
        t = i / 17.0
        ang = math.radians(86 - t * 56)
        rad = r * (0.94 + 0.08 * math.sin(t * math.pi))
        pts.append((cx + math.cos(ang) * rad, cy - math.sin(ang) * rad))
    pts.append((cx, cy))
    draw.polygon(pts, fill=fill)
    # Stem
    sc = stem_color or fill
    draw.line([(cx, cy), (cx + r * 0.08, cy + r * 0.45)], fill=sc, width=max(2, int(r * 0.1)))


def add_subtle_grain(img, strength=8, seed=42):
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


def make_main_signboard():
    w, h = 1600, 320
    img = Image.new("RGB", (w, h), (33, 78, 67))
    draw = ImageDraw.Draw(img)

    # Subtle weathered vertical tonal bands
    for x in range(0, w, 4):
        shade = int(4 * math.sin(x * 0.025) + 3 * math.cos(x * 0.07))
        c = (max(0, 31 + shade), max(0, 76 + shade), max(0, 65 + shade))
        draw.line([(x, 0), (x, h)], fill=c, width=4)

    # Inner brass border
    draw.rectangle([16, 16, w - 17, h - 17], outline=(228, 198, 122), width=5)
    draw.rectangle([26, 26, w - 27, h - 27], outline=(168, 146, 92), width=2)

    # Ginkgo emblems on both sides
    draw_ginkgo_icon(draw, 135, 175, 76, (242, 196, 68), (214, 168, 52))
    draw_ginkgo_icon(draw, w - 135, 175, 76, (242, 196, 68), (214, 168, 52))

    # Main title
    f_main = load_font(CJK_SERIF, 118)
    f_sub = load_font(LATIN_SERIF, 34)
    title = "银杏书屋"
    bbox = draw.textbbox((0, 0), title, font=f_main)
    tw = bbox[2] - bbox[0]
    tx = (w - tw) // 2
    ty = 46
    draw.text((tx + 4, ty + 4), title, font=f_main, fill=(18, 42, 36))
    draw.text((tx, ty), title, font=f_main, fill=(249, 241, 214))

    sub = "GINKGO  BOOKS  &  COFFEE   ·   EST. 1998"
    sb = draw.textbbox((0, 0), sub, font=f_sub)
    sw = sb[2] - sb[0]
    draw.text(((w - sw) // 2, 218), sub, font=f_sub, fill=(232, 200, 118))

    add_subtle_grain(img, strength=6, seed=101)
    img.save(os.path.join(OUT_DIR, "signboard_main.png"))


def make_side_signboard():
    w, h = 900, 260
    img = Image.new("RGB", (w, h), (33, 78, 67))
    draw = ImageDraw.Draw(img)
    draw.rectangle([14, 14, w - 15, h - 15], outline=(228, 198, 122), width=4)
    draw_ginkgo_icon(draw, 105, 145, 58, (242, 196, 68))

    f_main = load_font(CJK_SERIF, 74)
    f_sub = load_font(LATIN_SANS, 28)
    draw.text((200, 52), "银杏咖啡", font=f_main, fill=(248, 240, 212))
    draw.ellipse([524, 92, 540, 108], fill=(238, 196, 86))
    draw.text((560, 52), "书店", font=f_main, fill=(248, 240, 212))
    draw.text((202, 168), "HAND-DRIP  COFFEE  &  RARE  BOOKS", font=f_sub, fill=(228, 195, 112))
    add_subtle_grain(img, strength=5, seed=102)
    img.save(os.path.join(OUT_DIR, "signboard_side.png"))


def make_awning_fabric():
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (38, 92, 77))
    draw = ImageDraw.Draw(img)
    stripe_w = 64
    for i in range(w // stripe_w):
        x0 = i * stripe_w
        if i % 2 == 0:
            col = (34, 86, 72)
        else:
            col = (46, 104, 86)
        draw.rectangle([x0, 0, x0 + stripe_w - 1, h], fill=col)
        # Subtle cream pinstripe
        draw.rectangle([x0 + stripe_w - 4, 0, x0 + stripe_w - 2, h], fill=(196, 186, 148))

    # Darker weathered edge near bottom overhang
    for y in range(h - 90, h):
        t = (y - (h - 90)) / 90.0
        for x in range(0, w, 4):
            r, g, b = img.getpixel((x, y))
            f = 1.0 - 0.18 * t
            draw.line([(x, y), (x + 3, y)], fill=(int(r * f), int(g * f), int(b * f)))

    add_subtle_grain(img, strength=7, seed=103)
    img.save(os.path.join(OUT_DIR, "awning_fabric.png"))


def make_vending_machine():
    w, h = 640, 1024
    img = Image.new("RGB", (w, h), (238, 232, 218))
    draw = ImageDraw.Draw(img)

    # Top header banner
    draw.rectangle([28, 28, w - 28, 130], fill=(42, 105, 92), outline=(26, 66, 58), width=4)
    f_hdr = load_font(CJK_SANS, 44)
    f_small = load_font(LATIN_SANS, 22)
    draw.text((92, 48), "冷热饮品 · COFFEE", font=f_hdr, fill=(252, 245, 224))

    # Lit display window background
    draw.rectangle([34, 150, w - 34, 650], fill=(252, 249, 238), outline=(72, 78, 76), width=5)

    drink_palettes = [
        [(214, 72, 62), (242, 178, 52), (56, 148, 102), (62, 128, 198), (168, 92, 54), (232, 132, 58), (82, 166, 144)],
        [(235, 194, 66), (76, 138, 92), (192, 68, 72), (54, 102, 166), (222, 146, 52), (118, 82, 56), (74, 154, 168)],
        [(136, 78, 48), (186, 114, 58), (58, 128, 86), (224, 174, 58), (196, 72, 62), (66, 116, 176), (92, 144, 74)],
    ]

    for row in range(3):
        shelf_y = 290 + row * 165
        # Shelf bar
        draw.rectangle([42, shelf_y, w - 42, shelf_y + 12], fill=(185, 182, 174))
        # Button strip
        draw.rectangle([42, shelf_y + 12, w - 42, shelf_y + 40], fill=(46, 54, 58))
        for col_idx in range(7):
            cx = 76 + col_idx * 80
            dc = drink_palettes[row][col_idx]
            # Bottle or can
            if row < 2:
                # Bottle
                draw.rounded_rectangle([cx - 22, shelf_y - 94, cx + 22, shelf_y - 2], radius=8, fill=dc, outline=(45, 45, 45), width=2)
                draw.rectangle([cx - 9, shelf_y - 110, cx + 9, shelf_y - 92], fill=(235, 235, 232))
                draw.rectangle([cx - 20, shelf_y - 68, cx + 20, shelf_y - 36], fill=(248, 244, 234))
            else:
                # Hot coffee can
                draw.rounded_rectangle([cx - 22, shelf_y - 78, cx + 22, shelf_y - 2], radius=5, fill=dc, outline=(40, 40, 40), width=2)
                draw.rectangle([cx - 20, shelf_y - 54, cx + 20, shelf_y - 30], fill=(242, 224, 174))
            # Hot/cold tag + glow button
            tag_col = (218, 68, 56) if row == 2 else (56, 142, 212)
            draw.rounded_rectangle([cx - 18, shelf_y + 17, cx + 18, shelf_y + 34], radius=4, fill=tag_col)

    # Control panel (coin slot + card reader + bill acceptor)
    draw.rectangle([380, 685, w - 44, 805], fill=(56, 62, 66), outline=(34, 38, 42), width=3)
    draw.rectangle([400, 705, 490, 738], fill=(28, 36, 34))
    draw.text((408, 710), "130", font=f_small, fill=(104, 238, 168))
    draw.ellipse([520, 710, 560, 750], fill=(168, 172, 176), outline=(80, 84, 88), width=3)
    draw.rectangle([400, 756, 560, 785], fill=(32, 36, 40))

    # Side autumn poster decal on lower left
    draw.rectangle([44, 685, 340, 805], fill=(242, 194, 72), outline=(168, 122, 34), width=3)
    draw_ginkgo_icon(draw, 102, 754, 38, (198, 92, 36))
    f_ad = load_font(CJK_SANS, 30)
    draw.text((146, 708), "秋日限定", font=f_ad, fill=(58, 36, 20))
    draw.text((148, 750), "热拿铁上市", font=f_ad, fill=(138, 54, 26))

    # Pickup slot
    draw.rounded_rectangle([46, 835, w - 46, 972], radius=14, fill=(38, 42, 46), outline=(120, 122, 118), width=4)
    draw.rectangle([68, 862, w - 68, 944], fill=(24, 26, 30))

    add_subtle_grain(img, strength=4, seed=104)
    img.save(os.path.join(OUT_DIR, "vending_front.png"))


def make_menu_chalkboard():
    w, h = 512, 720
    img = Image.new("RGB", (w, h), (38, 44, 42))
    draw = ImageDraw.Draw(img)

    # Chalk border
    draw.rounded_rectangle([24, 24, w - 24, h - 24], radius=12, outline=(224, 212, 178), width=4)
    draw_ginkgo_icon(draw, w // 2, 112, 52, (242, 198, 74))

    f_title = load_font(CJK_SERIF, 50)
    f_item = load_font(CJK_SANS, 32)
    f_en = load_font(LATIN_SERIF, 24)

    t = "秋日特调"
    tb = draw.textbbox((0, 0), t, font=f_title)
    draw.text(((w - (tb[2] - tb[0])) // 2, 165), t, font=f_title, fill=(246, 212, 104))
    draw.line([(72, 238), (w - 72, 238)], fill=(192, 184, 160), width=2)

    items = [
        ("桂花银杏拿铁", "¥ 32"),
        ("手冲耶加雪菲", "¥ 38"),
        ("焦糖烤栗子蛋糕", "¥ 28"),
        ("旧书交换 · 咖啡9折", ""),
    ]
    y = 272
    for name, price in items:
        draw.text((58, y), name, font=f_item, fill=(242, 238, 224))
        if price:
            draw.text((374, y), price, font=f_item, fill=(242, 196, 86))
        y += 84

    draw.text((112, 622), "OPEN  09:00 - 21:30", font=f_en, fill=(198, 216, 196))
    add_subtle_grain(img, strength=7, seed=105)
    img.save(os.path.join(OUT_DIR, "menu_chalkboard.png"))


def make_bus_stop_sign():
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (242, 238, 226))
    draw = ImageDraw.Draw(img)
    # Outer teal ring
    draw.ellipse([20, 20, w - 20, h - 20], fill=(42, 108, 92))
    draw.ellipse([46, 46, w - 46, h - 46], fill=(246, 242, 230))
    # Top clean chord cap
    draw.chord([46, 46, w - 46, h - 46], start=202, end=338, fill=(228, 172, 46))
    f_top = load_font(LATIN_SANS, 46)
    f_mid = load_font(CJK_SANS, 68)
    f_sub = load_font(LATIN_SANS, 34)
    for txt, fn, yy, col in [
        ("BUS", f_top, 92, (44, 34, 18)),
        ("银杏通前", f_mid, 212, (32, 64, 56)),
        ("Ginkgo Ave.", f_sub, 318, (78, 88, 84)),
    ]:
        bb = draw.textbbox((0, 0), txt, font=fn)
        draw.text(((w - (bb[2] - bb[0])) // 2, yy), txt, font=fn, fill=col)
    add_subtle_grain(img, strength=4, seed=106)
    img.save(os.path.join(OUT_DIR, "bus_stop_sign.png"))


def make_window_posters():
    # Poster 1: Autumn Piano & Reading Night
    w, h = 420, 600
    img = Image.new("RGB", (w, h), (244, 234, 208))
    draw = ImageDraw.Draw(img)
    draw.rectangle([18, 18, w - 18, h - 18], outline=(52, 82, 72), width=5)
    draw.ellipse([80, 90, 340, 350], fill=(234, 178, 56))
    draw_ginkgo_icon(draw, 210, 248, 88, (44, 88, 74))
    f1 = load_font(CJK_SERIF, 46)
    f2 = load_font(LATIN_SERIF, 24)
    draw.text((76, 392), "秋日读书会", font=f1, fill=(40, 56, 50))
    draw.text((88, 464), "AUTUMN READING", font=f2, fill=(142, 82, 34))
    draw.text((112, 502), "& PIANO SALON", font=f2, fill=(142, 82, 34))
    add_subtle_grain(img, strength=5, seed=107)
    img.save(os.path.join(OUT_DIR, "poster_autumn.png"))

    # Poster 2: Vinyl & Coffee
    img2 = Image.new("RGB", (w, h), (42, 76, 70))
    draw2 = ImageDraw.Draw(img2)
    draw2.rectangle([18, 18, w - 18, h - 18], outline=(238, 198, 102), width=4)
    draw2.ellipse([90, 100, 330, 340], fill=(28, 30, 34), outline=(180, 166, 128), width=3)
    draw2.ellipse([172, 182, 248, 258], fill=(228, 146, 52))
    draw2.ellipse([204, 214, 216, 226], fill=(244, 238, 222))
    draw2.text((84, 392), "午后黑胶角", font=f1, fill=(248, 238, 210))
    draw2.text((92, 466), "2F  VINYL  LOUNGE", font=f2, fill=(238, 196, 98))
    add_subtle_grain(img2, strength=5, seed=108)
    img2.save(os.path.join(OUT_DIR, "poster_vinyl.png"))


def make_stall_sign():
    w, h = 800, 220
    img = Image.new("RGB", (w, h), (186, 134, 76))
    draw = ImageDraw.Draw(img)
    for y in range(0, h, 8):
        shade = int(8 * math.sin(y * 0.15))
        draw.line([(0, y), (w, y)], fill=(178 + shade, 126 + shade, 68 + shade), width=8)
    draw.rectangle([14, 14, w - 14, h - 14], outline=(78, 48, 26), width=5)
    f1 = load_font(CJK_SERIF, 68)
    f2 = load_font(LATIN_SANS, 26)
    draw.text((146, 40), "旧书", font=f1, fill=(54, 34, 18))
    draw.ellipse([306, 76, 322, 92], fill=(92, 56, 26))
    draw.text((344, 40), "花束小摊", font=f1, fill=(54, 34, 18))
    s_s = "SECOND-HAND BOOKS & FLOWERS"
    sb = draw.textbbox((0, 0), s_s, font=f2)
    draw.text(((w - (sb[2] - sb[0])) // 2, 142), s_s, font=f2, fill=(88, 54, 28))
    add_subtle_grain(img, strength=6, seed=109)
    img.save(os.path.join(OUT_DIR, "stall_sign.png"))


def main():
    make_main_signboard()
    make_side_signboard()
    make_awning_fabric()
    make_vending_machine()
    make_menu_chalkboard()
    make_bus_stop_sign()
    make_window_posters()
    make_stall_sign()
    print("Generated all textures in:", OUT_DIR)


if __name__ == "__main__":
    main()
