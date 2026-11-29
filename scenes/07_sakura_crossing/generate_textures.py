"""Generate crisp stylized PNG textures (zero tofu boxes) for Diorama #6: Sakura Railway Crossing & Retro Tram."""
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
from PIL import Image, ImageDraw, ImageFont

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


CJK_BOLD = ["msyhbd.ttc", "Noto Sans SC Bold (TrueType).otf", "simhei.ttf"]
LATIN_BOLD = ["segoeuib.ttf", "NotoSans-Bold.ttf", "arialbd.ttf"]


def draw_sakura_icon(draw, cx, cy, r, fill, center_col=(236, 178, 86)):
    """Draw a crisp 5-petal notched cherry blossom emblem."""
    for i in range(5):
        ang = math.radians(-90 + i * 72)
        pts = [(cx, cy)]
        for k in range(11):
            t = k / 10.0
            a = ang + math.radians(-26 + t * 52)
            rad = r * (0.96 if abs(t - 0.5) > 0.14 else 0.72)
            pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
        draw.polygon(pts, fill=fill)
    draw.ellipse([cx - r * 0.22, cy - r * 0.22, cx + r * 0.22, cy + r * 0.22], fill=center_col)


def add_grain(img, strength=5, seed=601):
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            d = rng.randint(-strength, strength)
            r, g, b = px[x, y][:3]
            c = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)))
            for dy in range(min(2, h - y)):
                for dx in range(min(2, w - x)):
                    px[x + dx, y + dy] = c
    return img


def make_station_sign():
    w, h = 1400, 440
    img = Image.new("RGB", (w, h), (246, 244, 236))
    draw = ImageDraw.Draw(img)

    # Outer retro dark-emerald enamel border
    draw.rectangle([14, 14, w - 15, h - 15], outline=(24, 78, 56), width=10)
    # Horizontal Enoden-style emerald & sakura-pink stripe bar across bottom third
    draw.rectangle([24, 290, w - 25, 344], fill=(24, 92, 64))
    draw.rectangle([24, 344, w - 25, 358], fill=(238, 138, 164))

    # Sakura icons flanking station name
    draw_sakura_icon(draw, 145, 146, 56, (242, 152, 178))
    draw_sakura_icon(draw, w - 145, 146, 56, (242, 152, 178))

    f_main = load_font(CJK_BOLD, 112)
    f_en = load_font(LATIN_BOLD, 42)
    f_nav = load_font(CJK_BOLD, 34)

    title = "樱花丘站"
    bb = draw.textbbox((0, 0), title, font=f_main)
    draw.text(((w - (bb[2] - bb[0])) // 2, 42), title, font=f_main, fill=(26, 42, 36))

    en = "SAKURA  HILL  STATION"
    eb = draw.textbbox((0, 0), en, font=f_en)
    draw.text(((w - (eb[2] - eb[0])) // 2, 196), en, font=f_en, fill=(42, 102, 76))

    # Prev / Next stations on the green bar with crisp vector arrows (zero missing glyphs!)
    draw.polygon([(56, 317), (78, 303), (78, 331)], fill=(246, 244, 236))
    draw.text((92, 294), "汐见海岸", font=f_nav, fill=(246, 244, 236))
    nxt = "紫阳花坡"
    nb = draw.textbbox((0, 0), nxt, font=f_nav)
    draw.text((w - (nb[2] - nb[0]) - 92, 294), nxt, font=f_nav, fill=(246, 244, 236))
    draw.polygon([(w - 56, 317), (w - 78, 303), (w - 78, 331)], fill=(246, 244, 236))

    # Line code badge centered in bottom margin
    line_txt = "春风电铁 · SHUNPU LINE  04"
    lb = draw.textbbox((0, 0), line_txt, font=load_font(CJK_BOLD, 28))
    draw.text(((w - (lb[2] - lb[0])) // 2, 372), line_txt, font=load_font(CJK_BOLD, 28), fill=(72, 86, 80))

    add_grain(img, 4, 601)
    img.save(os.path.join(OUT_DIR, "station_sign.png"))


def make_tram_headsign():
    w, h = 760, 220
    img = Image.new("RGB", (w, h), (22, 32, 30))
    draw = ImageDraw.Draw(img)
    draw.rectangle([12, 12, w - 13, h - 13], outline=(235, 212, 146), width=4)
    # Left badge "普通"
    draw.rounded_rectangle([32, 36, 178, h - 36], radius=12, fill=(38, 126, 86))
    f_tag = load_font(CJK_BOLD, 54)
    draw.text((50, 70), "普通", font=f_tag, fill=(252, 248, 236))

    f_dest = load_font(CJK_BOLD, 74)
    f_en = load_font(LATIN_BOLD, 30)
    draw.text((216, 36), "樱花丘  海滨", font=f_dest, fill=(254, 246, 224))
    draw.text((222, 142), "SAKURA HILL  -  SEASIDE", font=f_en, fill=(242, 176, 192))
    img.save(os.path.join(OUT_DIR, "tram_headsign.png"))


def make_crossing_sign():
    w, h = 640, 260
    img = Image.new("RGB", (w, h), (244, 196, 38))
    draw = ImageDraw.Draw(img)
    draw.rectangle([12, 12, w - 13, h - 13], outline=(22, 22, 22), width=10)
    f_zh = load_font(CJK_BOLD, 88)
    f_en = load_font(LATIN_BOLD, 34)
    t1 = "注意电车"
    b1 = draw.textbbox((0, 0), t1, font=f_zh)
    draw.text(((w - (b1[2] - b1[0])) // 2, 38), t1, font=f_zh, fill=(20, 20, 20))
    t2 = "RAILWAY CROSSING"
    b2 = draw.textbbox((0, 0), t2, font=f_en)
    draw.text(((w - (b2[2] - b2[0])) // 2, 168), t2, font=f_en, fill=(32, 32, 32))
    add_grain(img, 4, 602)
    img.save(os.path.join(OUT_DIR, "crossing_sign.png"))


def make_vending_sakura():
    w, h = 640, 1024
    img = Image.new("RGB", (w, h), (244, 242, 240))
    draw = ImageDraw.Draw(img)

    # Pastel spring sky-blue header banner
    draw.rectangle([26, 26, w - 26, 134], fill=(82, 152, 204), outline=(48, 98, 142), width=4)
    draw_sakura_icon(draw, 84, 80, 34, (252, 212, 224))
    f_hdr = load_font(CJK_BOLD, 42)
    draw.text((134, 52), "春日限定 · 樱花饮品", font=f_hdr, fill=(252, 250, 246))

    # Lit display window
    draw.rectangle([34, 152, w - 34, 646], fill=(252, 250, 246), outline=(102, 114, 122), width=4)
    palettes = [
        [(242, 154, 182), (246, 186, 202), (96, 178, 226), (112, 186, 128), (248, 212, 92), (236, 118, 128), (132, 198, 188)],
        [(106, 176, 116), (244, 152, 178), (82, 152, 216), (246, 196, 98), (192, 132, 188), (238, 144, 96), (92, 172, 168)],
        [(136, 92, 62), (76, 138, 86), (234, 138, 166), (218, 152, 68), (86, 134, 192), (192, 82, 86), (118, 168, 108)],
    ]
    for row in range(3):
        sy = 288 + row * 162
        draw.rectangle([42, sy, w - 42, sy + 12], fill=(198, 200, 204))
        draw.rectangle([42, sy + 12, w - 42, sy + 38], fill=(56, 66, 74))
        for col_i in range(7):
            cx = 76 + col_i * 80
            dc = palettes[row][col_i]
            if row < 2:
                draw.rounded_rectangle([cx - 21, sy - 92, cx + 21, sy - 2], radius=8, fill=dc, outline=(62, 68, 72), width=2)
                draw.rectangle([cx - 8, sy - 108, cx + 8, sy - 90], fill=(246, 246, 246))
                draw.rectangle([cx - 19, sy - 66, cx + 19, sy - 34], fill=(252, 248, 244))
            else:
                draw.rounded_rectangle([cx - 21, sy - 76, cx + 21, sy - 2], radius=5, fill=dc, outline=(56, 56, 56), width=2)
                draw.rectangle([cx - 19, sy - 52, cx + 19, sy - 28], fill=(248, 236, 214))
            bcol = (232, 92, 102) if row == 2 else (78, 164, 228)
            draw.rounded_rectangle([cx - 17, sy + 16, cx + 17, sy + 33], radius=4, fill=bcol)

    # Lower sakura promo banner & coin panel
    draw.rectangle([42, 680, 350, 804], fill=(248, 212, 224), outline=(218, 132, 158), width=3)
    draw_sakura_icon(draw, 102, 742, 40, (238, 114, 152))
    f_ad = load_font(CJK_BOLD, 30)
    draw.text((152, 702), "樱花白桃汽水", font=f_ad, fill=(88, 42, 56))
    draw.text((152, 746), "抹茶拿铁特供", font=f_ad, fill=(56, 98, 72))

    draw.rectangle([376, 680, w - 42, 804], fill=(64, 72, 78), outline=(42, 48, 54), width=3)
    draw.rectangle([396, 700, 488, 734], fill=(26, 36, 38))
    draw.text((406, 704), "140", font=load_font(LATIN_BOLD, 24), fill=(118, 242, 186))
    draw.ellipse([518, 706, 558, 746], fill=(182, 188, 192), outline=(88, 94, 98), width=3)
    draw.rectangle([396, 756, 558, 784], fill=(34, 38, 42))

    # Pickup slot
    draw.rounded_rectangle([46, 836, w - 46, 972], radius=14, fill=(44, 50, 56), outline=(146, 152, 156), width=4)
    draw.rectangle([68, 864, w - 68, 944], fill=(26, 30, 34))
    add_grain(img, 3, 603)
    img.save(os.path.join(OUT_DIR, "vending_sakura.png"))


def make_timetable_board():
    w, h = 600, 420
    img = Image.new("RGB", (w, h), (246, 244, 236))
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, w - 11, h - 11], outline=(36, 84, 62), width=6)
    draw.rectangle([16, 16, w - 17, 86], fill=(36, 98, 70))
    f_hdr = load_font(CJK_BOLD, 34)
    f_row = load_font(LATIN_BOLD, 22)
    draw.text((34, 30), "春风电铁 · 时刻表", font=f_hdr, fill=(250, 248, 240))

    # Route strip diagram
    y_r = 126
    draw.line([(66, y_r), (w - 66, y_r)], fill=(48, 134, 96), width=8)
    stops = ["海滨", "汐见", "樱花丘", "紫阳花", "古都"]
    f_st = load_font(CJK_BOLD, 20)
    for i, st in enumerate(stops):
        sx = 66 + i * ((w - 132) // 4)
        col = (238, 118, 152) if i == 2 else (246, 244, 236)
        draw.ellipse([sx - 13, y_r - 13, sx + 13, y_r + 13], fill=col, outline=(28, 76, 56), width=4)
        bb = draw.textbbox((0, 0), st, font=f_st)
        draw.text((sx - (bb[2] - bb[0]) // 2, y_r + 20), st, font=f_st, fill=(38, 52, 46))

    # Timetable rows
    hours = [
        ("08", "05   18   32   47   58"),
        ("12", "10   25   40   55"),
        ("16", "04   15   28   42   54"),
        ("18", "08   22   36   50"),
    ]
    y_t = 204
    for hr, mins in hours:
        draw.rectangle([32, y_t, 92, y_t + 36], fill=(42, 102, 74))
        draw.text((48, y_t + 5), hr, font=f_row, fill=(250, 248, 242))
        draw.rectangle([94, y_t, w - 32, y_t + 36], fill=(236, 234, 226), outline=(196, 198, 192), width=1)
        draw.text((112, y_t + 5), mins, font=f_row, fill=(38, 46, 44))
        y_t += 46

    add_grain(img, 3, 604)
    img.save(os.path.join(OUT_DIR, "timetable_board.png"))


def make_station_clock():
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (248, 245, 236))
    draw = ImageDraw.Draw(img)
    cx, cy = w // 2, h // 2
    draw.ellipse([18, 18, w - 18, h - 18], fill=(250, 247, 238), outline=(34, 62, 52), width=18)
    for i in range(12):
        a = math.radians(i * 30 - 90)
        r0 = 178 if i % 3 == 0 else 192
        r1 = 216
        w_l = 10 if i % 3 == 0 else 5
        draw.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], fill=(30, 42, 38), width=w_l)
    # Hands at 16:15 (4:15 PM spring afternoon!)
    a_hr = math.radians(127.5 - 90)
    a_mn = math.radians(90 - 90)
    draw.line([(cx, cy), (cx + 112 * math.cos(a_hr), cy + 112 * math.sin(a_hr))], fill=(26, 36, 32), width=14)
    draw.line([(cx, cy), (cx + 162 * math.cos(a_mn), cy + 162 * math.sin(a_mn))], fill=(26, 36, 32), width=9)
    draw.line([(cx - 24, cy + 28), (cx + 130, cy - 110)], fill=(214, 72, 82), width=4)
    draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(208, 166, 62))
    img.save(os.path.join(OUT_DIR, "station_clock.png"))


def make_hazard_stripe():
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (242, 192, 32))
    draw = ImageDraw.Draw(img)
    step = 64
    for offset in range(-h, w + h, step * 2):
        pts = [(offset, 0), (offset + step, 0), (offset + step - h, h), (offset - h, h)]
        draw.polygon(pts, fill=(24, 24, 26))
    add_grain(img, 5, 605)
    img.save(os.path.join(OUT_DIR, "hazard_stripe.png"))


def make_ticket_machine():
    w, h = 512, 768
    img = Image.new("RGB", (w, h), (222, 228, 232))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, w - 20, 118], fill=(34, 96, 70), outline=(22, 62, 46), width=4)
    draw.text((92, 44), "自动售票机 · TICKET", font=load_font(CJK_BOLD, 36), fill=(250, 248, 240))
    # Fare map top
    draw.rectangle([36, 138, w - 36, 286], fill=(248, 246, 238), outline=(72, 82, 86), width=3)
    draw.line([(68, 212), (w - 68, 212)], fill=(42, 128, 92), width=6)
    for i, fare in enumerate(["180", "220", "260", "300"]):
        sx = 92 + i * 110
        draw.ellipse([sx - 12, 200, sx + 12, 224], fill=(238, 128, 158), outline=(32, 72, 56), width=3)
        draw.text((sx - 20, 236), fare, font=load_font(LATIN_BOLD, 22), fill=(36, 46, 42))
    # Touchscreen
    draw.rectangle([42, 316, 336, 536], fill=(54, 132, 186), outline=(36, 44, 52), width=5)
    for r in range(2):
        for c in range(2):
            bx = 64 + c * 128
            by = 344 + r * 86
            draw.rounded_rectangle([bx, by, bx + 112, by + 68], radius=8, fill=(246, 248, 250))
            draw.text((bx + 24, by + 18), f"¥{180 + (r*2+c)*40}", font=load_font(LATIN_BOLD, 26), fill=(26, 62, 92))
    # Coin / IC tap side
    draw.rounded_rectangle([358, 324, w - 42, 434], radius=12, fill=(44, 114, 172), outline=(220, 236, 248), width=3)
    draw.text((388, 360), "IC", font=load_font(LATIN_BOLD, 38), fill=(248, 250, 252))
    draw.rectangle([364, 462, w - 48, 532], fill=(44, 48, 54))
    # Ticket pickup tray
    draw.rounded_rectangle([54, 592, w - 54, 706], radius=12, fill=(38, 42, 48), outline=(130, 136, 142), width=4)
    img.save(os.path.join(OUT_DIR, "ticket_machine.png"))


def main():
    make_station_sign()
    make_tram_headsign()
    make_crossing_sign()
    make_vending_sakura()
    make_timetable_board()
    make_station_clock()
    make_hazard_stripe()
    make_ticket_machine()
    print("Generated all Sakura Crossing textures in:", OUT_DIR)


if __name__ == "__main__":
    main()
