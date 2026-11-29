"""Generate crisp PIL textures for Diorama #4: Coastal Cliff Lighthouse & Observatory.

Uses C:\\Windows\\Fonts\\msyhbd.ttc for Simplified Chinese / mixed text and
C:\\Windows\\Fonts\\georgiab.ttf for classic maritime Latin lettering.
"""

from __future__ import annotations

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
FONT_CN = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_LATIN_BOLD = r"C:\Windows\Fonts\georgiab.ttf"
FONT_LATIN_REG = r"C:\Windows\Fonts\georgia.ttf"


def _draw_wood_grain(
    img: Image.Image,
    base_rgb: tuple[int, int, int],
    grain_rgb: tuple[int, int, int],
    plank_rows: int = 3,
    seed: int = 42,
) -> None:
    rng = random.Random(seed)
    w, h = img.size
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rectangle([0, 0, w, h], fill=base_rgb)

    # Subtle plank tonal variation
    plank_h = h // plank_rows
    for row in range(plank_rows):
        y0 = row * plank_h
        y1 = h if row == plank_rows - 1 else (row + 1) * plank_h
        delta = rng.randint(-8, 8)
        c = tuple(max(0, min(255, ch + delta)) for ch in base_rgb)
        draw.rectangle([0, y0, w, y1], fill=c)

    # Horizontal wavy grain lines
    for _ in range(260):
        y_base = rng.uniform(0, h)
        amp = rng.uniform(1.0, 5.0)
        freq = rng.uniform(0.004, 0.015)
        phase = rng.uniform(0, math.tau)
        alpha = rng.randint(14, 42)
        width = rng.choice([1, 1, 2])
        pts = []
        for x in range(0, w + 16, 16):
            y = y_base + amp * math.sin(x * freq + phase)
            pts.append((x, y))
        draw.line(pts, fill=(*grain_rgb, alpha), width=width)

    # Plank seams
    for row in range(1, plank_rows):
        y = row * plank_h
        draw.line([(0, y), (w, y)], fill=(12, 18, 26, 170), width=4)
        draw.line([(0, y + 3), (w, y + 3)], fill=(255, 245, 225, 28), width=2)


def _draw_compass_star(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r_outer: float,
    r_inner: float,
    fill_main: tuple[int, int, int, int],
    fill_alt: tuple[int, int, int, int],
) -> None:
    # 4 cardinal points + 4 intercardinal points
    for k in range(8):
        ang = k * math.pi / 4.0 - math.pi / 2.0
        r_tip = r_outer if k % 2 == 0 else r_outer * 0.62
        ang_l = ang - math.pi / 8.0
        ang_r = ang + math.pi / 8.0
        tip = (cx + r_tip * math.cos(ang), cy + r_tip * math.sin(ang))
        mid_l = (cx + r_inner * math.cos(ang_l), cy + r_inner * math.sin(ang_l))
        mid_r = (cx + r_inner * math.cos(ang_r), cy + r_inner * math.sin(ang_r))
        draw.polygon([(cx, cy), tip, mid_l], fill=fill_main)
        draw.polygon([(cx, cy), tip, mid_r], fill=fill_alt)
    draw.ellipse(
        [cx - r_inner * 0.45, cy - r_inner * 0.45, cx + r_inner * 0.45, cy + r_inner * 0.45],
        fill=fill_main,
    )


def make_pier_signboard() -> str:
    """Weathered maritime navy-slate timber signboard for the pier landing."""
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (30, 52, 70))
    _draw_wood_grain(img, (32, 56, 76), (16, 30, 44), plank_rows=3, seed=101)
    draw = ImageDraw.Draw(img, "RGBA")

    # Sun-bleached coastal edge wear
    rng = random.Random(202)
    for _ in range(120):
        x = rng.randint(0, w)
        y = rng.randint(0, h)
        r = rng.randint(6, 26)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(195, 205, 200, rng.randint(4, 12)))

    # Double decorative cream & gold border
    pad = 26
    draw.rounded_rectangle(
        [pad, pad, w - pad, h - pad], radius=16, outline=(238, 224, 192, 235), width=7
    )
    draw.rounded_rectangle(
        [pad + 14, pad + 14, w - pad - 14, h - pad - 14],
        radius=10,
        outline=(230, 176, 86, 200),
        width=3,
    )

    # Corner iron/brass bolt heads
    for bx, by in [(56, 56), (w - 56, 56), (56, h - 56), (w - 56, h - 56)]:
        draw.ellipse([bx - 11, by - 11, bx + 11, by + 11], fill=(22, 30, 38, 230))
        draw.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=(182, 142, 78, 240))
        draw.ellipse([bx - 4, by - 5, bx + 1, by], fill=(242, 218, 155, 220))

    # Left-side stylized lighthouse + beacon icon
    icx, icy = 178, 256
    draw.ellipse([icx - 98, icy - 98, icx + 98, icy + 98], fill=(20, 36, 52, 190), outline=(230, 176, 86, 230), width=4)
    # Beacon rays
    draw.polygon([(icx + 12, icy - 48), (icx + 92, icy - 76), (icx + 92, icy - 26)], fill=(246, 204, 108, 150))
    draw.polygon([(icx - 12, icy - 48), (icx - 92, icy - 76), (icx - 92, icy - 26)], fill=(246, 204, 108, 150))
    # Waves at bottom of medallion
    draw.arc([icx - 74, icy + 42, icx - 14, icy + 76], 190, 350, fill=(130, 220, 224, 230), width=5)
    draw.arc([icx - 24, icy + 44, icx + 36, icy + 78], 190, 350, fill=(130, 220, 224, 230), width=5)
    draw.arc([icx + 22, icy + 42, icx + 76, icy + 76], 190, 350, fill=(130, 220, 224, 230), width=5)
    # Red & white striped tower icon
    draw.polygon([(icx - 26, icy + 56), (icx + 26, icy + 56), (icx + 16, icy - 34), (icx - 16, icy - 34)], fill=(248, 242, 228, 255))
    draw.polygon([(icx - 23, icy + 34), (icx + 23, icy + 34), (icx + 20, icy + 10), (icx - 20, icy + 10)], fill=(205, 68, 56, 255))
    draw.polygon([(icx - 19, icy - 8), (icx + 19, icy - 8), (icx + 17, icy - 28), (icx - 17, icy - 28)], fill=(205, 68, 56, 255))
    # Lantern room + red dome
    draw.rectangle([icx - 15, icy - 56, icx + 15, icy - 34], fill=(252, 214, 118, 255), outline=(238, 224, 192, 255), width=2)
    draw.pieslice([icx - 19, icy - 76, icx + 19, icy - 38], 180, 360, fill=(205, 68, 56, 255))
    draw.line([(icx, icy - 76), (icx, icy - 88)], fill=(238, 224, 192, 255), width=3)

    # Main typography on the right side
    font_cn_big = ImageFont.truetype(FONT_CN, 108)
    font_en_main = ImageFont.truetype(FONT_LATIN_BOLD, 54)
    font_en_sub = ImageFont.truetype(FONT_LATIN_REG, 30)

    tx_center = 618
    # Drop shadow + crisp cream Chinese title
    title_cn = "星海灯塔"
    bbox = draw.textbbox((0, 0), title_cn, font=font_cn_big)
    tw = bbox[2] - bbox[0]
    draw.text((tx_center - tw / 2 + 4, 88 + 4), title_cn, font=font_cn_big, fill=(12, 20, 28, 200))
    draw.text((tx_center - tw / 2, 88), title_cn, font=font_cn_big, fill=(248, 241, 224, 255))

    # Ornamental divider rule + small diamond
    dy = 234
    draw.line([(335, dy), (tx_center - 32, dy)], fill=(230, 176, 86, 230), width=4)
    draw.line([(tx_center + 32, dy), (900, dy)], fill=(230, 176, 86, 230), width=4)
    draw.polygon(
        [(tx_center, dy - 13), (tx_center + 15, dy), (tx_center, dy + 13), (tx_center - 15, dy)],
        fill=(230, 176, 86, 245),
    )

    # English main title
    title_en = "STARLIGHT CAPE"
    bbox_en = draw.textbbox((0, 0), title_en, font=font_en_main)
    ew = bbox_en[2] - bbox_en[0]
    draw.text((tx_center - ew / 2 + 3, 266 + 3), title_en, font=font_en_main, fill=(12, 20, 28, 190))
    draw.text((tx_center - ew / 2, 266), title_en, font=font_en_main, fill=(242, 196, 104, 255))

    # Sub-line with right-pointing directional arrow to stairs
    sub_text = "OBSERVATORY  &  CLIFF TRAIL"
    bbox_sub = draw.textbbox((0, 0), sub_text, font=font_en_sub)
    sw = bbox_sub[2] - bbox_sub[0]
    draw.text((tx_center - sw / 2, 352), sub_text, font=font_en_sub, fill=(214, 228, 228, 235))

    # Up-right trail arrow bar at bottom
    ay = 418
    draw.line([(435, ay), (775, ay)], fill=(238, 224, 192, 230), width=5)
    draw.polygon([(798, ay), (766, ay - 15), (766, ay + 15)], fill=(238, 224, 192, 230))

    path = os.path.join(OUT_DIR, "pier_signboard.png")
    img.save(path)
    return path


def make_observatory_plaque() -> str:
    """Patinated antique brass plaque for the stone astronomy observatory."""
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (180, 138, 68))
    draw = ImageDraw.Draw(img, "RGBA")

    # Warm brushed brass horizontal gradient + metallic sheen
    rng = random.Random(303)
    for y in range(h):
        t = y / (h - 1)
        sheen = math.sin(t * math.pi) * 28
        r = int(max(0, min(255, 166 + sheen)))
        g = int(max(0, min(255, 126 + sheen * 0.85)))
        b = int(max(0, min(255, 58 + sheen * 0.45)))
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    for _ in range(380):
        y = rng.randint(0, h - 1)
        x0 = rng.randint(0, w // 2)
        x1 = rng.randint(x0 + 60, w)
        tone = rng.choice([(240, 212, 138, 22), (90, 62, 24, 24)])
        draw.line([(x0, y), (x1, y)], fill=tone, width=1)

    # Subtle verdigris patina kiss along outer border corners
    for cx, cy in [(0, 0), (w, 0), (0, h), (w, h)]:
        for r in range(140, 20, -20):
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(66, 132, 118, 12))

    # Engraved dark bronze double border
    draw.rounded_rectangle([22, 22, w - 22, h - 22], radius=14, outline=(52, 34, 14, 235), width=8)
    draw.rounded_rectangle([38, 38, w - 38, h - 38], radius=8, outline=(72, 48, 20, 200), width=3)

    # Corner domed brass rivets
    for bx, by in [(68, 68), (w - 68, 68), (68, h - 68), (w - 68, h - 68)]:
        draw.ellipse([bx - 16, by - 16, bx + 16, by + 16], fill=(58, 38, 16, 220))
        draw.ellipse([bx - 12, by - 12, bx + 12, by + 12], fill=(208, 168, 86, 255))
        draw.ellipse([bx - 7, by - 8, bx + 2, by + 1], fill=(248, 228, 164, 230))

    # Astronomical star emblem at top center
    _draw_compass_star(
        draw, w / 2, 108, 42, 13, (48, 30, 12, 245), (96, 66, 28, 235)
    )
    draw.line([(210, 108), (w / 2 - 64, 108)], fill=(58, 38, 16, 210), width=4)
    draw.line([(w / 2 + 64, 108), (w - 210, 108)], fill=(58, 38, 16, 210), width=4)

    # Engraved Chinese title (subtle bright lower bevel + deep dark bronze fill)
    font_cn = ImageFont.truetype(FONT_CN, 104)
    font_en = ImageFont.truetype(FONT_LATIN_BOLD, 44)
    font_est = ImageFont.truetype(FONT_LATIN_REG, 30)

    cn_text = "星海天文台"
    bb = draw.textbbox((0, 0), cn_text, font=font_cn)
    cw = bb[2] - bb[0]
    draw.text((w / 2 - cw / 2 + 2, 166 + 3), cn_text, font=font_cn, fill=(242, 214, 140, 170))
    draw.text((w / 2 - cw / 2, 166), cn_text, font=font_cn, fill=(44, 28, 12, 250))

    en_text = "STARLIGHT OBSERVATORY"
    bb2 = draw.textbbox((0, 0), en_text, font=font_en)
    ew = bb2[2] - bb2[0]
    draw.text((w / 2 - ew / 2 + 2, 316 + 2), en_text, font=font_en, fill=(242, 214, 140, 150))
    draw.text((w / 2 - ew / 2, 316), en_text, font=font_en, fill=(48, 30, 14, 245))

    est_text = "COASTAL MERIDIAN  -  EST. 1928"
    bb3 = draw.textbbox((0, 0), est_text, font=font_est)
    sw = bb3[2] - bb3[0]
    draw.text((w / 2 - sw / 2, 390), est_text, font=font_est, fill=(64, 42, 18, 225))

    path = os.path.join(OUT_DIR, "observatory_plaque.png")
    img.save(path)
    return path


def make_star_chart_poster() -> str:
    """Vintage indigo & gold celestial star-chart poster for the cottage viewing porch."""
    w, h = 768, 1024
    img = Image.new("RGB", (w, h), (22, 38, 62))
    draw = ImageDraw.Draw(img, "RGBA")

    # Aged parchment outer border
    draw.rectangle([0, 0, w, h], fill=(230, 214, 178))
    draw.rectangle([28, 28, w - 28, h - 28], fill=(19, 34, 56), outline=(176, 138, 72), width=6)
    draw.rectangle([42, 42, w - 42, h - 42], outline=(228, 192, 114, 200), width=2)

    # Subtle radial celestial vignette
    cx, cy = w // 2, 540
    for r in range(340, 20, -18):
        alpha = int(18 * (1.0 - r / 340.0))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(48, 96, 136, alpha))

    # Fine golden celestial coordinate rings and meridians
    for r in [95, 185, 275, 315]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(218, 182, 108, 135), width=2)
    draw.ellipse([cx - 325, cy - 325, cx + 325, cy + 325], outline=(235, 202, 128, 210), width=4)

    for deg in range(0, 360, 30):
        rad = math.radians(deg)
        x1 = cx + 315 * math.cos(rad)
        y1 = cy + 315 * math.sin(rad)
        draw.line([(cx, cy), (x1, y1)], fill=(208, 176, 108, 75), width=1)

    # Tick marks along outer celestial ring
    for deg in range(0, 360, 5):
        rad = math.radians(deg)
        r0 = 315 if deg % 15 == 0 else 320
        draw.line(
            [(cx + r0 * math.cos(rad), cy + r0 * math.sin(rad)), (cx + 325 * math.cos(rad), cy + 325 * math.sin(rad))],
            fill=(238, 208, 136, 200),
            width=2,
        )

    # Tilted ecliptic dashed ellipse
    pts_ecl = []
    for deg in range(0, 365, 5):
        rad = math.radians(deg)
        ex = 250 * math.cos(rad)
        ey = 155 * math.sin(rad)
        rot = math.radians(-22)
        rx = cx + ex * math.cos(rot) - ey * math.sin(rot)
        ry = cy + ex * math.sin(rot) + ey * math.cos(rot)
        pts_ecl.append((rx, ry))
    draw.line(pts_ecl, fill=(242, 184, 96, 175), width=3)

    # Background starfield inside circle
    rng = random.Random(404)
    for _ in range(180):
        ang = rng.uniform(0, math.tau)
        dist = math.sqrt(rng.uniform(0, 1)) * 304
        sx = cx + dist * math.cos(ang)
        sy = cy + dist * math.sin(ang)
        sr = rng.choice([1.2, 1.5, 2.0, 2.6])
        draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(252, 242, 210, rng.randint(120, 240)))

    # Constellations (stylized Big Dipper, Cassiopeia, Orion-like, Lyra)
    constellations = [
        # Big Dipper
        [(cx - 190, cy - 110), (cx - 135, cy - 125), (cx - 88, cy - 102), (cx - 42, cy - 82),
         (cx - 28, cy - 28), (cx + 32, cy - 42), (cx + 22, cy - 95), (cx - 42, cy - 82)],
        # Cassiopeia
        [(cx + 95, cy - 195), (cx + 135, cy - 155), (cx + 178, cy - 178), (cx + 215, cy - 135), (cx + 250, cy - 165)],
        # Southern sea constellation
        [(cx - 160, cy + 125), (cx - 95, cy + 158), (cx - 20, cy + 130), (cx + 45, cy + 185), (cx + 125, cy + 148)],
        # Eastern diamond
        [(cx + 115, cy + 25), (cx + 178, cy - 12), (cx + 220, cy + 48), (cx + 155, cy + 82), (cx + 115, cy + 25)],
    ]
    for poly in constellations:
        draw.line(poly, fill=(248, 224, 152, 210), width=3)
        for sx, sy in poly:
            draw.ellipse([sx - 8, sy - 8, sx + 8, sy + 8], fill=(252, 222, 130, 95))
            draw.ellipse([sx - 4.5, sy - 4.5, sx + 4.5, sy + 4.5], fill=(255, 249, 226, 255))

    # Bright Polaris star at center
    _draw_compass_star(draw, cx, cy, 24, 7, (255, 244, 196, 255), (228, 178, 86, 245))

    # Top title banner
    font_cn = ImageFont.truetype(FONT_CN, 64)
    font_en = ImageFont.truetype(FONT_LATIN_BOLD, 28)
    font_sm = ImageFont.truetype(FONT_LATIN_REG, 22)

    cn_title = "星海天象图"
    bb = draw.textbbox((0, 0), cn_title, font=font_cn)
    cw = bb[2] - bb[0]
    draw.text((w / 2 - cw / 2, 68), cn_title, font=font_cn, fill=(248, 236, 202, 255))

    en_sub = "CELESTIAL CHART  -  STARLIGHT CAPE"
    bb2 = draw.textbbox((0, 0), en_sub, font=font_en)
    ew = bb2[2] - bb2[0]
    draw.text((w / 2 - ew / 2, 154), en_sub, font=font_en, fill=(228, 188, 108, 245))

    # Bottom footer & mini compass rose
    _draw_compass_star(draw, 140, 916, 44, 14, (242, 208, 128, 240), (176, 136, 64, 230))
    footer1 = "LAT. 36 N   LONG. 122 E"
    footer2 = "AUTUMN TWILIGHT EQUINOX"
    draw.text((225, 886), footer1, font=font_en, fill=(238, 224, 188, 240))
    draw.text((225, 926), footer2, font=font_sm, fill=(182, 204, 218, 220))

    path = os.path.join(OUT_DIR, "star_chart_poster.png")
    img.save(path)
    return path


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    paths = [
        make_pier_signboard(),
        make_observatory_plaque(),
        make_star_chart_poster(),
    ]
    for p in paths:
        print(f"Generated texture: {p}")


if __name__ == "__main__":
    main()
