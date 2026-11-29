"""Generate crisp high-resolution PIL textures for Diorama #7: Snow Onsen Ryokan.
Uses C:\\Windows\\Fonts\\msyhbd.ttc (zero tofu boxes for Simplified Chinese + Hiragana).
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
os.makedirs(OUT_DIR, exist_ok=True)

FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"


def load_font(size, bold=True):
    path = FONT_BOLD if bold and os.path.exists(FONT_BOLD) else FONT_REG
    return ImageFont.truetype(path, size)


def draw_wood_grain(img, base_rgb, streak_rgb, horizontal=True, seed=42):
    rng = random.Random(seed)
    w, h = img.size
    px = img.load()
    # Precompute smooth wood grain bands
    if horizontal:
        row_offs = [rng.uniform(-1.0, 1.0) for _ in range(h)]
        # Smooth rows
        for _ in range(3):
            row_offs = [
                0.25 * row_offs[(i - 1) % h] + 0.5 * row_offs[i] + 0.25 * row_offs[(i + 1) % h]
                for i in range(h)
            ]
        for y in range(h):
            wave = math.sin(y * 0.08 + row_offs[y] * 2.4) * 0.5 + 0.5
            fine = math.sin(y * 0.42 + row_offs[y] * 5.0) * 0.25
            t_base = max(0.0, min(1.0, wave * 0.72 + fine * 0.28))
            for x in range(w):
                drift = math.sin(x * 0.012 + y * 0.03) * 0.14
                noise = rng.uniform(-0.04, 0.04)
                t = max(0.0, min(1.0, t_base + drift + noise))
                r = int(base_rgb[0] * (1 - t) + streak_rgb[0] * t)
                g = int(base_rgb[1] * (1 - t) + streak_rgb[1] * t)
                b = int(base_rgb[2] * (1 - t) + streak_rgb[2] * t)
                px[x, y] = (r, g, b, 255)
    else:
        col_offs = [rng.uniform(-1.0, 1.0) for _ in range(w)]
        for _ in range(3):
            col_offs = [
                0.25 * col_offs[(i - 1) % w] + 0.5 * col_offs[i] + 0.25 * col_offs[(i + 1) % w]
                for i in range(w)
            ]
        for x in range(w):
            wave = math.sin(x * 0.09 + col_offs[x] * 2.5) * 0.5 + 0.5
            fine = math.sin(x * 0.44 + col_offs[x] * 5.2) * 0.25
            t_base = max(0.0, min(1.0, wave * 0.72 + fine * 0.28))
            for y in range(h):
                drift = math.sin(y * 0.012 + x * 0.03) * 0.14
                noise = rng.uniform(-0.04, 0.04)
                t = max(0.0, min(1.0, t_base + drift + noise))
                r = int(base_rgb[0] * (1 - t) + streak_rgb[0] * t)
                g = int(base_rgb[1] * (1 - t) + streak_rgb[1] * t)
                b = int(base_rgb[2] * (1 - t) + streak_rgb[2] * t)
                px[x, y] = (r, g, b, 255)


def center_text(draw, text, cx, cy, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1]), text, font=font, fill=fill)


def make_sign_snow_onsen():
    """Carved wooden ryokan signboard: '雪见温泉 · SNOW ONSEN' + red seal stamp."""
    w, h = 1024, 384
    img = Image.new("RGBA", (w, h), (38, 24, 15, 255))
    draw_wood_grain(img, (44, 27, 17), (26, 15, 9), horizontal=True, seed=101)
    draw = ImageDraw.Draw(img)

    # Subtle outer frame & carved gold-ochre inner hairline border
    draw.rectangle([10, 10, w - 11, h - 11], outline=(18, 10, 6, 255), width=8)
    draw.rectangle([26, 26, w - 27, h - 27], outline=(218, 178, 102, 230), width=4)
    draw.rectangle([38, 38, w - 39, h - 39], outline=(156, 120, 62, 165), width=2)

    # Corner brass-like ornaments
    for cx, cy in [(46, 46), (w - 46, 46), (46, h - 46), (w - 46, h - 46)]:
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(212, 172, 92, 255), outline=(85, 58, 25, 255), width=2)

    # Subtle drop shadow + main crisp warm ivory-gold text
    f_main = load_font(132, bold=True)
    f_sub = load_font(40, bold=True)
    f_seal = load_font(44, bold=True)

    main_txt = "雪见温泉"
    center_text(draw, main_txt, w * 0.455 + 4, h * 0.40 + 4, f_main, (14, 7, 4, 210))
    center_text(draw, main_txt, w * 0.455, h * 0.40, f_main, (248, 232, 192, 255))

    # Divider line under main title
    draw.line([(120, int(h * 0.67)), (w - 220, int(h * 0.67))], fill=(214, 174, 98, 210), width=3)

    # Subtitle
    sub_txt = "SNOW ONSEN  ·  露天风吕"
    center_text(draw, sub_txt, w * 0.455 + 2, h * 0.80 + 2, f_sub, (12, 6, 3, 200))
    center_text(draw, sub_txt, w * 0.455, h * 0.80, f_sub, (236, 206, 146, 255))

    # Traditional vermilion square hanko seal stamp on right
    sx1, sy1, sx2, sy2 = w - 165, 112, w - 75, 202
    draw.rounded_rectangle([sx1, sy1, sx2, sy2], radius=8, fill=(178, 36, 30, 240), outline=(228, 88, 72, 240), width=3)
    center_text(draw, "汤", (sx1 + sx2) / 2, (sy1 + sy2) / 2, f_seal, (250, 236, 215, 255))

    # Subtle snowflake accent dots
    for cx, cy in [(86, 130), (96, 168), (w - 118, 258)]:
        draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(235, 212, 165, 170))

    out_path = os.path.join(OUT_DIR, "sign_snow_onsen.png")
    img.save(out_path)
    print("Saved:", out_path)


def make_noren_onsen():
    """3-panel Onsen Noren fabric curtain: deep crimson-vermilion linen with white crest '温 | ゆ | 泉'."""
    w, h = 1024, 512
    img = Image.new("RGBA", (w, h), (138, 28, 30, 255))
    rng = random.Random(202)
    px = img.load()

    # Woven linen fabric texture with rich crimson-burgundy dye variation
    for y in range(h):
        horiz_weave = math.sin(y * 1.45) * 5.0
        v_grad = (y / h) * 18.0  # slightly deeper near bottom
        for x in range(w):
            vert_weave = math.sin(x * 1.35) * 4.5
            # Soft vertical drapery fold shading across 3 panels
            panel_u = (x % (w / 3.0)) / (w / 3.0)
            fold = math.sin(panel_u * math.pi) * 14.0 - 7.0
            noise = rng.uniform(-4.5, 4.5)
            d = horiz_weave + vert_weave + fold + noise - v_grad * 0.45
            r = max(0, min(255, int(146 + d)))
            g = max(0, min(255, int(28 + d * 0.28)))
            b = max(0, min(255, int(32 + d * 0.30)))
            px[x, y] = (r, g, b, 255)

    draw = ImageDraw.Draw(img)

    # Top dark rod hem band
    draw.rectangle([0, 0, w, 46], fill=(96, 18, 22, 255))
    draw.line([(0, 46), (w, 46)], fill=(65, 12, 15, 255), width=4)

    # Subtle bottom wave border bands across each panel
    draw.line([(0, h - 42), (w, h - 42)], fill=(238, 226, 206, 210), width=5)
    draw.line([(0, h - 28), (w, h - 28)], fill=(238, 226, 206, 155), width=2)

    # Panel centers (3 equal panels: Left='温', Center=Circle+'ゆ', Right='泉')
    pw = w / 3.0
    cream = (246, 238, 222, 245)

    f_side = load_font(150, bold=True)
    f_yu = load_font(168, bold=True)
    f_small = load_font(34, bold=True)

    # Center panel iconic circular hot-spring emblem with 'ゆ' + steam wisps
    cx_mid = pw * 1.5
    cy_mid = h * 0.50
    rad = 132
    draw.ellipse([cx_mid - rad, cy_mid - rad, cx_mid + rad, cy_mid + rad], outline=cream, width=12)
    draw.ellipse([cx_mid - rad + 16, cy_mid - rad + 16, cx_mid + rad - 16, cy_mid + rad - 16], outline=(240, 225, 202, 145), width=3)
    center_text(draw, "ゆ", cx_mid, cy_mid - 4, f_yu, cream)

    # Left panel '温' + tiny label
    cx_left = pw * 0.5
    center_text(draw, "温", cx_left, h * 0.45, f_side, cream)
    center_text(draw, "雪见", cx_left, h * 0.77, f_small, (242, 226, 200, 220))

    # Right panel '泉' + tiny label
    cx_right = pw * 2.5
    center_text(draw, "泉", cx_right, h * 0.45, f_side, cream)
    center_text(draw, "风吕", cx_right, h * 0.77, f_small, (242, 226, 200, 220))

    # Subtle fabric seams at panel boundaries (helps even if UV touches boundary)
    for sx in (int(pw), int(pw * 2)):
        draw.line([(sx, 46), (sx, h)], fill=(70, 12, 14, 255), width=4)

    out_path = os.path.join(OUT_DIR, "noren_onsen.png")
    img.save(out_path)
    print("Saved:", out_path)


def make_lantern_washi():
    """Warm handmade Japanese washi paper texture for glowing hanging lanterns."""
    w, h = 512, 512
    img = Image.new("RGBA", (w, h), (252, 232, 186, 255))
    rng = random.Random(303)
    px = img.load()

    # Warm translucent parchment + fine organic mulberry paper fibers
    for y in range(h):
        # Slightly warmer deeper amber near top/bottom, bright cream in middle
        edge_d = abs((y / h) - 0.5) * 2.0
        warm_shift = edge_d * 28.0
        for x in range(w):
            n = rng.uniform(-7.0, 7.0)
            r = max(0, min(255, int(252 - warm_shift * 0.15 + n)))
            g = max(0, min(255, int(226 - warm_shift * 0.55 + n)))
            b = max(0, min(255, int(166 - warm_shift * 0.95 + n)))
            px[x, y] = (r, g, b, 255)

    draw = ImageDraw.Draw(img)

    # Organic mulberry fibers
    for _ in range(180):
        x0 = rng.randint(0, w)
        y0 = rng.randint(0, h)
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(10, 32)
        draw.line([(x0, y0), (x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln)],
                  fill=(228, 195, 138, 105), width=1)

    # Horizontal bamboo lantern rib lines
    for i in range(1, 12):
        ry = int(h * i / 12.0)
        draw.line([(0, ry), (w, ry)], fill=(142, 92, 42, 150), width=3)

    # Bold ink calligraphy on front and back (equirectangular/cylindrical UV wrap at U=0.25 & U=0.75)
    f_kanji = load_font(126, bold=True)
    f_sub = load_font(44, bold=True)
    ink = (36, 22, 14, 240)
    red_accent = (182, 34, 28, 225)

    for cx in (int(w * 0.25), int(w * 0.75)):
        center_text(draw, "汤", cx, int(h * 0.44), f_kanji, ink)
        center_text(draw, "温泉", cx, int(h * 0.72), f_sub, red_accent)

    # Top and bottom dark trim bands
    draw.rectangle([0, 0, w, 24], fill=(42, 26, 16, 255))
    draw.rectangle([0, h - 24, w, h], fill=(42, 26, 16, 255))

    out_path = os.path.join(OUT_DIR, "lantern_washi.png")
    img.save(out_path)
    print("Saved:", out_path)


def make_ryokan_plaque():
    """Vertical cedar wood entrance pillar plaque: '露天风吕 · 营业中'."""
    w, h = 384, 896
    img = Image.new("RGBA", (w, h), (168, 124, 76, 255))
    draw_wood_grain(img, (186, 142, 92), (144, 102, 58), horizontal=False, seed=404)
    draw = ImageDraw.Draw(img)

    # Dark charred edge bevel & inner dark line frame
    draw.rectangle([8, 8, w - 9, h - 9], outline=(52, 32, 18, 255), width=10)
    draw.rectangle([26, 26, w - 27, h - 27], outline=(72, 44, 24, 220), width=4)

    f_char = load_font(120, bold=True)
    f_tag = load_font(44, bold=True)
    ink = (28, 17, 10, 245)

    # Vertical characters '露 天 风 吕'
    chars = ["露", "天", "风", "吕"]
    ys = [155, 305, 455, 605]
    for ch, cy in zip(chars, ys):
        center_text(draw, ch, w / 2, cy, f_char, ink)

    # Vermilion seal + small open status
    sx1, sy1, sx2, sy2 = w // 2 - 42, 695, w // 2 + 42, 779
    draw.rounded_rectangle([sx1, sy1, sx2, sy2], radius=8, fill=(178, 36, 30, 235))
    center_text(draw, "秘汤", w / 2, (sy1 + sy2) / 2, load_font(34, bold=True), (250, 238, 218, 255))
    center_text(draw, "营业中", w / 2, 825, f_tag, (66, 34, 18, 240))

    out_path = os.path.join(OUT_DIR, "ryokan_plaque.png")
    img.save(out_path)
    print("Saved:", out_path)


if __name__ == "__main__":
    make_sign_snow_onsen()
    make_noren_onsen()
    make_lantern_washi()
    make_ryokan_plaque()
    print("All 4 PIL textures generated successfully.")
