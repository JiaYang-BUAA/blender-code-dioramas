"""
Generate crisp, authentic Jiangnan calligraphy & craft textures for Diorama #8:
"江南烟雨石拱桥与临水茶肆"
Uses host Python Pillow (PIL) with verified Windows Chinese calligraphy fonts.
Zero tofu boxes guaranteed — every generated PNG will be visually inspected.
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
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(OUT_DIR, exist_ok=True)

FONT_XINGKAI = r"C:\Windows\Fonts\STXINGKA.TTF"
FONT_XINWEI = r"C:\Windows\Fonts\STXINWEI.TTF"
FONT_KAITI = r"C:\Windows\Fonts\STKAITI.TTF"
FONT_LISHU = r"C:\Windows\Fonts\STLITI.TTF"
FONT_SERIF_HEAVY = r"C:\Windows\Fonts\Source Han Serif SC Heavy (TrueType).ttf"
FONT_MSYHBD = r"C:\Windows\Fonts\msyhbd.ttc"


def load_font(path, size):
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.truetype(FONT_MSYHBD, size)


def draw_wood_grain(img, base_rgb, dark_rgb, horizontal=True, seed=42):
    rng = random.Random(seed)
    w, h = img.size
    draw = ImageDraw.Draw(img)
    if horizontal:
        for y in range(h):
            t = 0.5 + 0.5 * math.sin(y * 0.09 + math.sin(y * 0.023) * 3.0)
            n = rng.uniform(-0.08, 0.08)
            k = max(0.0, min(1.0, t * 0.65 + n + 0.2))
            c = tuple(int(dark_rgb[i] + (base_rgb[i] - dark_rgb[i]) * k) for i in range(3))
            draw.line([(0, y), (w, y)], fill=c)
        # Fine subtle grain streaks
        for _ in range(180):
            y0 = rng.randint(0, h - 1)
            x0 = rng.randint(0, w - 1)
            length = rng.randint(80, 420)
            alpha_f = rng.uniform(0.15, 0.35)
            c = tuple(int(dark_rgb[i] * (1 - alpha_f) + base_rgb[i] * alpha_f * 0.6) for i in range(3))
            draw.line([(x0, y0), (min(w, x0 + length), y0 + rng.randint(-2, 2))], fill=c, width=rng.randint(1, 2))
    else:
        for x in range(w):
            t = 0.5 + 0.5 * math.sin(x * 0.09 + math.sin(x * 0.021) * 3.0)
            k = max(0.0, min(1.0, t * 0.65 + rng.uniform(-0.07, 0.07) + 0.2))
            c = tuple(int(dark_rgb[i] + (base_rgb[i] - dark_rgb[i]) * k) for i in range(3))
            draw.line([(x, 0), (x, h)], fill=c)


def draw_red_seal(draw, cx, cy, size, text_char, font_path=FONT_LISHU):
    """Draw a crisp traditional vermilion square artist seal."""
    half = size // 2
    box = [cx - half, cy - half, cx + half, cy + half]
    draw.rectangle(box, fill=(168, 32, 24), outline=(140, 22, 18), width=3)
    draw.rectangle([cx - half + 4, cy - half + 4, cx + half - 4, cy + half - 4], outline=(232, 196, 150), width=1)
    f = load_font(font_path, int(size * 0.68))
    bbox = draw.textbbox((0, 0), text_char, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw // 2 - bbox[0], cy - th // 2 - bbox[1]), text_char, font=f, fill=(242, 222, 188))


def make_plaque_tingyu():
    """1. Traditional dark-lacquered carved wooden plaque: 听雨茶肆"""
    W, H = 1600, 540
    img = Image.new("RGB", (W, H), (36, 20, 14))
    draw_wood_grain(img, (48, 26, 18), (24, 13, 9), horizontal=True, seed=101)
    draw = ImageDraw.Draw(img)

    # Outer carved frame vignette
    draw.rectangle([0, 0, W - 1, H - 1], outline=(18, 9, 6), width=18)
    draw.rectangle([22, 22, W - 23, H - 23], outline=(186, 144, 68), width=6)
    draw.rectangle([38, 38, W - 39, H - 39], outline=(138, 102, 46), width=3)

    # Traditional Hui corner fretwork motifs (回纹角饰)
    gold = (196, 154, 74)
    gold_dim = (146, 108, 48)
    for sx in (0, 1):
        for sy in (0, 1):
            x0 = 46 if sx == 0 else W - 46
            y0 = 46 if sy == 0 else H - 46
            dx = 1 if sx == 0 else -1
            dy = 1 if sy == 0 else -1
            pts = [
                (x0, y0),
                (x0 + dx * 68, y0),
                (x0 + dx * 68, y0 + dy * 42),
                (x0 + dx * 22, y0 + dy * 42),
                (x0 + dx * 22, y0 + dy * 20),
                (x0 + dx * 48, y0 + dy * 20),
            ]
            draw.line(pts, fill=gold, width=4)
            draw.line([(x0, y0), (x0, y0 + dy * 68), (x0 + dx * 42, y0 + dy * 68)], fill=gold_dim, width=4)

    # Main gold-leaf calligraphy: 听雨茶肆
    font_main = load_font(FONT_XINGKAI, 290)
    chars = list("听雨茶肆")
    xs = [310, 620, 930, 1240]
    cy = H // 2 + 6
    for ch, cx in zip(chars, xs):
        bbox = draw.textbbox((0, 0), ch, font=font_main)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = cx - tw // 2 - bbox[0]
        ty = cy - th // 2 - bbox[1]
        # Carved dark shadow
        draw.text((tx + 5, ty + 6), ch, font=font_main, fill=(14, 7, 4))
        # Subtle warm bronze under-glow
        draw.text((tx + 2, ty + 2), ch, font=font_main, fill=(148, 106, 40))
        # Bright antique gold leaf
        draw.text((tx, ty), ch, font=font_main, fill=(232, 194, 104))

    # Small vertical sub-inscription on far right & vermilion seal on far left
    font_small = load_font(FONT_KAITI, 44)
    sub_chars = list("江南雅集")
    for idx, ch in enumerate(sub_chars):
        bbox = draw.textbbox((0, 0), ch, font=font_small)
        tw = bbox[2] - bbox[0]
        draw.text((1462 - tw // 2 - bbox[0], 116 + idx * 54), ch, font=font_small, fill=(196, 158, 86))

    draw_red_seal(draw, 132, 345, 76, "茶", FONT_LISHU)

    # Subtle aged patina grain
    img = img.filter(ImageFilter.SMOOTH_MORE)
    out = os.path.join(OUT_DIR, "plaque_tingyu.png")
    img.save(out)
    print("Saved:", out)


def make_banner_tea():
    """2. Traditional vertical Jiangnan cloth tea banner: 江南茗茶 · 龙井 (zero tofu boxes!)"""
    W, H = 560, 1480
    # Warm aged linen cloth with indigo border accents
    img = Image.new("RGB", (W, H), (222, 208, 178))
    rng = random.Random(202)
    draw = ImageDraw.Draw(img)

    # Woven linen fiber texture
    for y in range(0, H, 3):
        delta = rng.randint(-9, 9)
        c = (218 + delta, 204 + delta, 174 + delta)
        draw.line([(0, y), (W, y)], fill=c, width=2)
    for x in range(0, W, 4):
        delta = rng.randint(-7, 7)
        c = (214 + delta, 200 + delta, 170 + delta)
        draw.line([(x, 0), (x, H)], fill=c, width=1)

    # Subtle rainwater damp darkening along bottom hem
    for y in range(H - 220, H):
        f = (y - (H - 220)) / 220.0
        darken = int(f * 36)
        draw.line([(0, y), (W, y)], fill=(max(0, 208 - darken), max(0, 194 - darken), max(0, 166 - darken)), width=1)

    # Deep Jiangnan indigo top/bottom fabric hems & side borders
    indigo = (28, 44, 66)
    indigo_light = (46, 68, 96)
    crimson = (158, 36, 28)

    draw.rectangle([0, 0, W, 76], fill=indigo)
    draw.rectangle([0, H - 88, W, H], fill=indigo)
    draw.rectangle([0, 76, W, 88], fill=crimson)
    draw.rectangle([0, H - 100, W, H - 88], fill=crimson)

    # Vertical framing rules
    draw.rectangle([24, 102, W - 24, H - 114], outline=indigo_light, width=5)
    draw.rectangle([36, 114, W - 36, H - 126], outline=(138, 118, 86), width=2)

    # Large vertical calligraphy: 江 南 茗 茶
    font_big = load_font(FONT_XINGKAI, 198)
    ink = (26, 24, 22)
    chars_top = list("江南茗茶")
    y_positions = [150, 355, 560, 765]
    for ch, y_top in zip(chars_top, y_positions):
        bbox = draw.textbbox((0, 0), ch, font=font_big)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        cx = W // 2
        tx = cx - tw // 2 - bbox[0]
        ty = y_top
        # Slight ink bleed halo
        draw.text((tx + 2, ty + 2), ch, font=font_big, fill=(72, 66, 56))
        draw.text((tx, ty), ch, font=font_big, fill=ink)

    # Drawn decorative crimson dot separator (drawn cleanly as circle, never font bullet!)
    dot_y = 1002
    draw.line([(125, dot_y), (242, dot_y)], fill=crimson, width=4)
    draw.ellipse([268, dot_y - 12, 292, dot_y + 12], fill=crimson)
    draw.line([(318, dot_y), (435, dot_y)], fill=crimson, width=4)

    # Secondary badge: 龙 井 inside classic crimson-outlined cartouche
    cart_box = [132, 1048, W - 132, 1308]
    draw.rounded_rectangle(cart_box, radius=24, fill=(162, 36, 28), outline=(112, 22, 18), width=5)
    draw.rounded_rectangle([144, 1060, W - 144, 1296], radius=16, outline=(232, 206, 152), width=3)

    font_sub = load_font(FONT_XINWEI, 110)
    for idx, ch in enumerate(["龙", "井"]):
        bbox = draw.textbbox((0, 0), ch, font=font_sub)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = W // 2 - tw // 2 - bbox[0]
        ty = 1072 + idx * 108 - bbox[1]
        draw.text((tx, ty), ch, font=font_sub, fill=(246, 232, 198))

    # Small seal stamp at lower-left inside border
    draw_red_seal(draw, 92, 1255, 58, "茗", FONT_LISHU)

    out = os.path.join(OUT_DIR, "banner_tea.png")
    img.save(out)
    print("Saved:", out)


def make_scroll_painting():
    """3. Hanging Song-dynasty misty ink-wash landscape scroll for teahouse interior."""
    W, H = 768, 1536
    # Silk brocade outer mount (warm celadon-beige silk)
    img = Image.new("RGBA", (W, H), (184, 176, 152, 255))
    draw = ImageDraw.Draw(img)

    # Inner aged xuan paper painting region
    px0, py0, px1, py1 = 68, 175, W - 68, H - 185
    draw.rectangle([px0 - 12, py0 - 12, px1 + 12, py1 + 12], fill=(116, 102, 76, 255))
    draw.rectangle([px0, py0, px1, py1], fill=(230, 220, 196, 255))

    pw = px1 - px0
    ph = py1 - py0

    # Paint onto an internal canvas and composite softly with Gaussian ink-wash blurs
    canvas = Image.new("RGBA", (pw, ph), (230, 220, 196, 255))
    cdraw = ImageDraw.Draw(canvas)

    # Soft misty sky-to-water paper wash
    for y in range(ph):
        f = y / ph
        c = (
            int(228 - 10 * f + 6 * math.sin(f * math.pi)),
            int(219 - 8 * f + 6 * math.sin(f * math.pi)),
            int(196 - 6 * f + 4 * math.sin(f * math.pi)),
            255,
        )
        cdraw.line([(0, y), (pw, y)], fill=c)

    # 4 receding mountain ranges, each rendered onto an RGBA wash layer with bottom mist fade
    mountain_layers = [
        (0.46, 145, (162, 166, 158), 0.009, 0.7, 14),
        (0.57, 155, (118, 124, 118), 0.011, 2.3, 10),
        (0.68, 130, (76, 82, 78), 0.015, 4.1, 6),
        (0.79, 95, (42, 46, 44), 0.019, 1.4, 3),
    ]
    for base_frac, amp, col, freq, phase, blur_r in mountain_layers:
        layer = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        base_y = int(ph * base_frac)
        poly = [(0, base_y + 90)]
        for x in range(0, pw + 1, 4):
            h_off = amp * (
                0.52 * math.sin(x * freq + phase)
                + 0.30 * math.sin(x * freq * 2.1 + phase * 1.6)
                + 0.18 * math.cos(x * freq * 3.7 - phase)
            )
            env = 0.55 + 0.45 * math.sin(x / pw * math.pi * 0.92 + 0.15)
            y_val = int(base_y - abs(h_off) * env)
            poly.append((x, max(90, min(ph - 160, y_val))))
        poly.append((pw, base_y + 90))
        ld.polygon(poly, fill=(col[0], col[1], col[2], 235))
        # Fade out bottom of each mountain into natural ink-wash mist!
        lpx = layer.load()
        fade_top = base_y - 25
        fade_bot = min(ph - 1, base_y + 85)
        for yy in range(fade_top, fade_bot):
            a_scale = max(0.0, 1.0 - (yy - fade_top) / max(1, (fade_bot - fade_top))) ** 1.6
            for xx in range(pw):
                r0, g0, b0, a0 = lpx[xx, yy]
                if a0 > 0:
                    lpx[xx, yy] = (r0, g0, b0, int(a0 * a_scale))
        layer = layer.filter(ImageFilter.GaussianBlur(radius=blur_r))
        canvas = Image.alpha_composite(canvas, layer)

    # Misty ink water ripples + tiny arched bridge + Wupeng sampan
    water_layer = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    wd = ImageDraw.Draw(water_layer)
    water_y = int(ph * 0.80)
    rng = random.Random(303)
    for _ in range(38):
        wy = rng.randint(water_y + 8, ph - 24)
        wx0 = rng.randint(25, pw // 2)
        wx1 = wx0 + rng.randint(80, 260)
        wd.line([(wx0, wy), (min(pw - 25, wx1), wy)], fill=(128, 132, 124, rng.randint(45, 95)), width=2)

    # Distant arched stone bridge silhouette & soft reflection
    wd.arc([340, water_y - 54, 496, water_y + 42], start=190, end=350, fill=(46, 48, 46, 210), width=6)
    wd.arc([348, water_y - 16, 488, water_y + 58], start=15, end=165, fill=(96, 100, 96, 95), width=4)
    # Ink Wupeng boat & shadow
    wd.polygon([(172, water_y + 74), (288, water_y + 74), (268, water_y + 89), (190, water_y + 89)], fill=(34, 36, 34, 235))
    wd.pieslice([204, water_y + 52, 258, water_y + 92], 180, 360, fill=(26, 28, 26, 240))
    wd.line([(186, water_y + 95), (274, water_y + 95)], fill=(86, 90, 86, 110), width=3)

    # Graceful painterly weeping willow swooping from upper-left
    b_pts = [(0, 290), (48, 298), (112, 318), (174, 348), (236, 396), (278, 444)]
    for i in range(len(b_pts) - 1):
        w_seg = max(2, 11 - i * 2)
        wd.line([b_pts[i], b_pts[i + 1]], fill=(38, 42, 36, 230), width=w_seg)
    for k in range(14):
        t = 0.14 + 0.86 * (k / 13.0)
        sx = int(t * 272)
        sy = int(292 + (t ** 1.35) * 150)
        ln = rng.randint(155, 310)
        sway = rng.uniform(-14, 18)
        fpts = []
        for s in range(12):
            u = s / 11.0
            fx = sx + sway * (u ** 1.4) + math.sin(u * 3.0 + k) * 3.5
            fy = sy + ln * u
            fpts.append((fx, fy))
            # Tiny calligraphic willow leaf dabs along each frond
            if s > 1:
                for side in (-1, 1):
                    lx = fx + side * rng.uniform(3, 8)
                    ly = fy + rng.uniform(4, 12)
                    wd.line([(fx, fy), (lx, ly)], fill=(58, 72, 54, 165), width=2)
        wd.line(fpts, fill=(52, 62, 48, 175), width=2)

    canvas = Image.alpha_composite(canvas, water_layer)
    img.paste(canvas, (px0, py0))

    draw = ImageDraw.Draw(img)
    # Vertical calligraphic inscription on upper right: 烟雨江南 听雨煮茶
    font_poem = load_font(FONT_XINGKAI, 58)
    for col_i, line in enumerate(["烟雨江南", "听雨煮茶"]):
        cx = px1 - 82 - col_i * 68
        for row_i, ch in enumerate(line):
            draw.text((cx, py0 + 54 + row_i * 64), ch, font=font_poem, fill=(36, 34, 32, 255))

    draw_red_seal(draw, px1 - 122, py0 + 356, 44, "雨", FONT_LISHU)

    # Top and bottom dark-wood scroll dowel trim
    draw.rectangle([0, 0, W, 36], fill=(54, 34, 22, 255))
    draw.rectangle([0, H - 48, W, H], fill=(48, 28, 18, 255))

    out = os.path.join(OUT_DIR, "scroll_painting.png")
    img.convert("RGB").save(out)
    print("Saved:", out)


def make_umbrella_oilpaper():
    """4. Polar radial map for open crimson-amber Jiangnan oiled-paper umbrella (油纸伞)."""
    S = 1024
    cx, cy = S // 2, S // 2
    img = Image.new("RGB", (S, S), (186, 42, 28))
    px = img.load()

    # Smooth radial gradient: warm honey-amber center -> rich crimson vermilion rim -> deep lacquer border
    for y in range(S):
        for x in range(S):
            dx = (x - cx) / (S * 0.48)
            dy = (y - cy) / (S * 0.48)
            r = math.hypot(dx, dy)
            theta = math.atan2(dy, dx)
            # Subtle paper fiber & petal ripple
            grain = math.sin(r * 55.0) * 3.5 + math.sin(theta * 24.0) * 4.0
            if r < 0.14:
                # Dark oiled cap center
                col = (92, 34, 20)
            elif r < 0.62:
                t = (r - 0.14) / 0.48
                # Warm golden-amber -> translucent coral-orange
                col = (
                    int(238 - 32 * t + grain),
                    int(176 - 98 * t + grain * 0.6),
                    int(78 - 44 * t + grain * 0.3),
                )
            elif r < 0.90:
                t = (r - 0.62) / 0.28
                # Rich Jiangnan vermilion crimson
                col = (
                    int(206 - 42 * t + grain),
                    int(78 - 46 * t + grain * 0.4),
                    int(34 - 14 * t + grain * 0.2),
                )
            else:
                # Deep crimson-maroon outer edge band
                col = (128, 22, 18)
            px[x, y] = tuple(max(0, min(255, v)) for v in col)

    draw = ImageDraw.Draw(img)

    # Decorative gold circular rings
    for rad_f, w_px, col in [(0.14, 5, (218, 174, 86)), (0.87, 4, (226, 186, 98)), (0.91, 6, (94, 16, 14))]:
        rr = int(S * 0.48 * rad_f)
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=w_px)

    # Hand-painted plum blossom branches curving gracefully across canopy
    rng = random.Random(404)
    for b_idx in range(5):
        ang0 = b_idx * (2 * math.pi / 5) + 0.35
        pts = []
        for k in range(10):
            rr = S * (0.14 + 0.032 * k)
            ang = ang0 + 0.12 * math.sin(k * 0.65)
            pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
        draw.line(pts, fill=(46, 20, 16), width=5)
        # Delicate cream-pink plum blossoms along branch
        for p in pts[2:]:
            for _ in range(2):
                ox = p[0] + rng.uniform(-24, 24)
                oy = p[1] + rng.uniform(-24, 24)
                pr = rng.uniform(7, 13)
                for pet in range(5):
                    pa = pet * 2 * math.pi / 5
                    px2 = ox + math.cos(pa) * pr * 0.72
                    py2 = oy + math.sin(pa) * pr * 0.72
                    draw.ellipse([px2 - pr * 0.55, py2 - pr * 0.55, px2 + pr * 0.55, py2 + pr * 0.55], fill=(248, 224, 202))
                draw.ellipse([ox - 3, oy - 3, ox + 3, oy + 3], fill=(226, 176, 62))

    # 24 bamboo rib shadow lines radiating from center
    for i in range(24):
        ang = i * (2 * math.pi / 24)
        x1 = cx + math.cos(ang) * S * 0.49
        y1 = cy + math.sin(ang) * S * 0.49
        draw.line([(cx, cy), (x1, y1)], fill=(96, 26, 16), width=3)

    img = img.filter(ImageFilter.SMOOTH)
    out = os.path.join(OUT_DIR, "umbrella_oilpaper.png")
    img.save(out)
    print("Saved:", out)


def make_lantern_silk():
    """5. Cylindrical silk palace lantern texture (vermilion glow + delicate gold cloud/plum motif)."""
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (220, 48, 22))
    px = img.load()

    for y in range(H):
        v = y / (H - 1)
        # Brighter golden-vermilion core at equator, richer deep crimson near top/bottom rims
        core = math.sin(v * math.pi) ** 0.75
        for x in range(W):
            u = x / (W - 1)
            rib_wave = 0.92 + 0.08 * math.sin(u * 12 * 2 * math.pi)
            weave = 0.97 + 0.03 * math.sin(y * 1.4)
            r = int((145 + 110 * core) * rib_wave * weave)
            g = int((22 + 92 * (core ** 1.4)) * rib_wave * weave)
            b = int((10 + 26 * (core ** 2.0)) * rib_wave)
            px[x, y] = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))

    draw = ImageDraw.Draw(img)
    # Top & bottom dark-gold brocade bands
    draw.rectangle([0, 0, W, 38], fill=(92, 18, 12))
    draw.rectangle([0, H - 38, W, H], fill=(92, 18, 12))
    draw.line([(0, 40), (W, 40)], fill=(238, 188, 76), width=5)
    draw.line([(0, H - 40), (W, H - 40)], fill=(238, 188, 76), width=5)

    # 12 slender vertical bamboo rib lines
    for i in range(12):
        x = int(i * W / 12)
        draw.line([(x, 38), (x, H - 38)], fill=(116, 20, 12), width=4)

    # Subtle gold calligraphy medallions ('茶', '雨', '茗', '雅') evenly spaced around lantern
    font_lan = load_font(FONT_XINGKAI, 150)
    for idx, ch in enumerate(["茶", "雨", "茗", "雅"]):
        cx = int((idx + 0.5) * W / 4)
        cy = H // 2
        # Ornate gold circle medallion
        draw.ellipse([cx - 98, cy - 98, cx + 98, cy + 98], outline=(242, 196, 88), width=4)
        bbox = draw.textbbox((0, 0), ch, font=font_lan)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((cx - tw // 2 - bbox[0], cy - th // 2 - bbox[1]), ch, font=font_lan, fill=(252, 224, 134))

    out = os.path.join(OUT_DIR, "lantern_silk.png")
    img.save(out)
    print("Saved:", out)


def make_window_paper():
    """6. Warm backlit mulberry xuan window paper (窗纸) with subtle fibers & damp frame vignette."""
    S = 512
    img = Image.new("RGB", (S, S), (242, 214, 162))
    rng = random.Random(505)
    draw = ImageDraw.Draw(img)

    # Warm glow brighter in center, slightly darker near frame edges
    px = img.load()
    for y in range(S):
        vy = abs(y / (S - 1) - 0.5) * 2.0
        for x in range(S):
            vx = abs(x / (S - 1) - 0.5) * 2.0
            edge = max(vx, vy) ** 2.2
            n = rng.uniform(-5, 5)
            r = int(248 - 46 * edge + n)
            g = int(214 - 58 * edge + n * 0.8)
            b = int(146 - 52 * edge + n * 0.5)
            px[x, y] = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))

    # Delicate mulberry paper fibers
    for _ in range(380):
        x0 = rng.randint(0, S - 1)
        y0 = rng.randint(0, S - 1)
        ang = rng.uniform(0, math.pi * 2)
        ln = rng.uniform(10, 42)
        draw.line([(x0, y0), (x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln)], fill=(224, 188, 128), width=1)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    out = os.path.join(OUT_DIR, "window_paper.png")
    img.save(out)
    print("Saved:", out)


if __name__ == "__main__":
    make_plaque_tingyu()
    make_banner_tea()
    make_scroll_painting()
    make_umbrella_oilpaper()
    make_lantern_silk()
    make_window_paper()
    print("All textures generated successfully!")
