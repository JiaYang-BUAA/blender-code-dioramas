"""Generate crisp PIL textures for Diorama #13: Open Vintage Leather Suitcase Amalfi Coast.

Run with host Python (Pillow installed):
    python generate_textures.py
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
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

FONT_CN_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_EN_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SERIF_BOLD = r"C:\Windows\Fonts\georgiab.ttf"
FONT_SERIF_ITAL = r"C:\Windows\Fonts\georgiai.ttf"


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size=size)


def _draw_centered_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    cx: float,
    cy: float,
    font: ImageFont.FreeTypeFont,
    fill: tuple,
    stroke_width: int = 0,
    stroke_fill: tuple | None = None,
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = cx - w / 2 - bbox[0]
    y = cy - h / 2 - bbox[1]
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)


def _add_paper_grain(img: Image.Image, strength: int = 12, seed: int = 42) -> Image.Image:
    rng = random.Random(seed)
    rgb = img.convert("RGB")
    px = rgb.load()
    w, h = rgb.size
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            d = rng.randint(-strength, strength)
            r, g, b = px[x, y]
            nr = max(0, min(255, r + d))
            ng = max(0, min(255, g + d))
            nb = max(0, min(255, b + d))
            px[x, y] = (nr, ng, nb)
            if x + 1 < w:
                px[x + 1, y] = (nr, ng, nb)
            if y + 1 < h:
                px[x, y + 1] = (nr, ng, nb)
            if x + 1 < w and y + 1 < h:
                px[x + 1, y + 1] = (nr, ng, nb)
    if img.mode == "RGBA":
        out = rgb.convert("RGBA")
        out.putalpha(img.getchannel("A"))
        return out
    return rgb


def _draw_star(draw: ImageDraw.ImageDraw, cx: float, cy: float, r_outer: float, r_inner: float, fill: tuple) -> None:
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        r = r_outer if (k % 2 == 0) else r_inner
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(pts, fill=fill)


def _draw_vintage_border(draw: ImageDraw.ImageDraw, w: int, h: int, pad: int, col_outer: tuple, col_inner: tuple) -> None:
    draw.rounded_rectangle([pad, pad, w - pad, h - pad], radius=38, outline=col_outer, width=16)
    draw.rounded_rectangle([pad + 26, pad + 26, w - pad - 26, h - pad - 26], radius=24, outline=col_inner, width=6)


def make_sticker_amalfi() -> None:
    """1. Retro Italian 'AMALFI' sunlit cliff & sea travel luggage label."""
    w, h = 1024, 768
    img = Image.new("RGB", (w, h), (247, 236, 212))
    d = ImageDraw.Draw(img)

    # Outer cream stamp margin & rich cobalt-navy border
    d.rounded_rectangle([24, 24, w - 24, h - 24], radius=40, fill=(247, 236, 212), outline=(28, 66, 118), width=18)

    # Inner sunset coastal scene banner (upper 56%)
    box = [68, 68, w - 68, 465]
    # Sunset gradient sky inside box
    for y in range(box[1], box[3]):
        t = (y - box[1]) / max(1, (box[3] - box[1]))
        r = int(242 * (1 - t) + 250 * t)
        g = int(146 * (1 - t) + 206 * t)
        b = int(76 * (1 - t) + 124 * t)
        d.line([(box[0], y), (box[2], y)], fill=(r, g, b))

    # Golden sun disk + rays clipped cleanly inside box
    cx, cy = 512, 236
    for ang in range(-165, 5, 18):
        rad = math.radians(ang)
        x1 = cx + math.cos(rad) * 124
        y1 = cy + math.sin(rad) * 124
        # Clip length so rays never escape the top box edge y = box[1] + 6
        max_len = 230.0
        dy = math.sin(rad)
        if dy < -1e-4:
            max_len = min(max_len, (box[1] + 8 - cy) / dy)
        x2 = cx + math.cos(rad) * max_len
        y2 = cy + math.sin(rad) * max_len
        d.line([(x1, y1), (x2, y2)], fill=(255, 234, 150), width=8)
    d.ellipse([cx - 110, cy - 110, cx + 110, cy + 110], fill=(255, 224, 108))

    # Turquoise sea band at bottom of illustration
    d.rectangle([box[0], 348, box[2], box[3]], fill=(24, 134, 168))
    for wy in (372, 404, 436):
        pts = []
        for wx in range(box[0] + 10, box[2] - 10, 16):
            pts.append((wx, wy + int(6 * math.sin(wx * 0.045 + wy))))
        d.line(pts, fill=(145, 226, 236), width=6)

    # Cliff silhouette + cute pastel Amalfi houses on right
    cliff = [(580, 355), (650, 285), (725, 245), (815, 205), (956, 175), (956, 355)]
    d.polygon(cliff, fill=(182, 128, 86))
    # Tiny cliffside colorful houses
    houses = [
        (680, 230, 745, 288, (226, 112, 68)),
        (750, 196, 825, 260, (248, 212, 108)),
        (830, 170, 912, 245, (238, 148, 126)),
    ]
    for x0, y0, x1, y1, col in houses:
        d.rectangle([x0, y0, x1, y1], fill=col, outline=(72, 45, 32), width=4)
        d.polygon([(x0 - 6, y0), ((x0 + x1) // 2, y0 - 24), (x1 + 6, y0)], fill=(176, 62, 40))

    # White sailboat on left turquoise water
    d.polygon([(200, 352), (345, 352), (320, 384), (222, 384)], fill=(250, 246, 236), outline=(28, 66, 118), width=4)
    d.polygon([(274, 344), (274, 215), (342, 336)], fill=(252, 248, 240))
    d.polygon([(264, 344), (264, 245), (212, 336)], fill=(240, 222, 182))

    # Crisp inner frame around illustration
    d.rectangle(box, outline=(28, 66, 118), width=10)

    # Bold typography below
    _draw_centered_text(d, "AMALFI", w / 2, 562, _font(FONT_SERIF_BOLD, 146), fill=(198, 64, 42), stroke_width=3, stroke_fill=(28, 66, 118))
    _draw_centered_text(d, "COSTA DIVINA · ITALIA", w / 2, 672, _font(FONT_EN_BOLD, 46), fill=(28, 66, 118))

    # Decorative lemon dots
    for lx in (140, w - 140):
        d.ellipse([lx - 26, 650, lx + 26, 694], fill=(246, 206, 48), outline=(38, 108, 62), width=5)

    img = _add_paper_grain(img, strength=10, seed=101)
    img.save(os.path.join(TEX_DIR, "sticker_amalfi.png"))


def make_sticker_capri() -> None:
    """2. Retro 'CAPRI · ITALIA' Riviera oval-framed turquoise & cobalt hotel badge."""
    w, h = 1024, 768
    img = Image.new("RGB", (w, h), (22, 74, 134))
    d = ImageDraw.Draw(img)

    # Outer cream scalloped band + terracotta stripe
    d.rounded_rectangle([24, 24, w - 24, h - 24], radius=120, fill=(248, 239, 218), outline=(22, 74, 134), width=16)
    d.rounded_rectangle([54, 54, w - 54, h - 54], radius=96, fill=(22, 74, 134), outline=(218, 92, 58), width=12)

    # Inner sunny medallion
    d.rounded_rectangle([94, 94, w - 94, h - 94], radius=72, fill=(249, 242, 224))

    # Turquoise sea arch inside medallion
    d.pieslice([150, 210, w - 150, 660], 180, 360, fill=(44, 168, 192))
    # Faraglioni twin sea stacks
    d.polygon([(310, 435), (370, 275), (435, 315), (465, 435)], fill=(198, 152, 108), outline=(66, 52, 42), width=5)
    d.polygon([(535, 435), (585, 250), (675, 290), (705, 435)], fill=(182, 136, 94), outline=(66, 52, 42), width=5)
    # Sea arch hole in right stack
    d.pieslice([590, 385, 650, 485], 180, 360, fill=(44, 168, 192))
    # Golden sun behind stacks
    d.ellipse([446, 220, 546, 320], fill=(252, 206, 64))
    # Water shimmer band
    d.rectangle([140, 432, w - 140, 474], fill=(24, 118, 162))

    # Crisp retro typography
    _draw_centered_text(d, "ISOLA DI", w / 2, 156, _font(FONT_EN_BOLD, 44), fill=(212, 78, 48))
    _draw_centered_text(d, "CAPRI · ITALIA", w / 2, 558, _font(FONT_SERIF_BOLD, 104), fill=(22, 74, 134))
    _draw_centered_text(d, "GRAND HOTEL RIVIERA", w / 2, 636, _font(FONT_EN_BOLD, 34), fill=(198, 80, 48))

    img = _add_paper_grain(img, strength=10, seed=102)
    img.save(os.path.join(TEX_DIR, "sticker_capri.png"))


def make_sticker_posta_aerea() -> None:
    """3. Classic vintage Italian 'POSTA AEREA' airmail wing stamp."""
    w, h = 1024, 640
    img = Image.new("RGB", (w, h), (24, 72, 148))
    d = ImageDraw.Draw(img)

    # Diagonal red/white/blue airmail barber border!
    stripe_w = 56
    for x in range(-h, w + h, stripe_w * 2):
        d.polygon([(x, 0), (x + stripe_w, 0), (x + stripe_w - h, h), (x - h, h)], fill=(214, 58, 52))
    d.rounded_rectangle([38, 38, w - 38, h - 38], radius=24, fill=(248, 240, 220), outline=(24, 72, 148), width=12)

    # Inner deep royal blue banner
    d.rounded_rectangle([68, 68, w - 68, h - 68], radius=14, fill=(28, 86, 166))

    # Stylized vintage aviation wings
    cx, cy = w // 2, 215
    for side in (-1, 1):
        for k, (lx, ly, lw) in enumerate([(260, -28, 28), (225, 4, 24), (180, 34, 20)]):
            d.polygon([
                (cx + side * 46, cy + ly - lw // 2),
                (cx + side * (46 + lx), cy + ly - lw),
                (cx + side * (36 + lx - 26), cy + ly + lw // 2),
                (cx + side * 46, cy + ly + lw // 2),
            ], fill=(248, 238, 204))
    d.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], fill=(224, 66, 54), outline=(248, 238, 204), width=10)
    _draw_star(d, cx, cy, 34, 14, fill=(252, 236, 174))

    _draw_centered_text(d, "POSTA AEREA", w / 2, 378, _font(FONT_EN_BOLD, 114), fill=(252, 244, 224))
    d.line([(120, 458), (w - 120, 458)], fill=(238, 198, 92), width=6)
    _draw_centered_text(d, "PAR AVION · EXPRESSO · NAPOLI", w / 2, 514, _font(FONT_EN_BOLD, 40), fill=(246, 218, 134))

    img = _add_paper_grain(img, strength=10, seed=103)
    img.save(os.path.join(TEX_DIR, "sticker_posta_aerea.png"))


def make_sticker_mediterranean_cn() -> None:
    """4. Warm retro Chinese-Italian '地中海假期' travel crest with lemon & waves."""
    w, h = 1024, 768
    img = Image.new("RGB", (w, h), (222, 86, 56))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([24, 24, w - 24, h - 24], radius=46, fill=(248, 236, 208), outline=(196, 62, 42), width=18)
    _draw_vintage_border(d, w, h, 46, (30, 92, 132), (222, 166, 48))

    # Top terracotta ribbon band
    d.rounded_rectangle([108, 108, w - 108, 224], radius=22, fill=(208, 74, 48))
    _draw_centered_text(d, "MEDITERRANEAN HOLIDAY", w / 2, 166, _font(FONT_EN_BOLD, 44), fill=(252, 242, 216))

    # Center emblem: bright Amalfi lemon with green leaves over turquoise waves
    # Left & right leaves
    d.ellipse([280, 265, 455, 360], fill=(42, 128, 72), outline=(22, 76, 44), width=6)
    d.ellipse([569, 265, 744, 360], fill=(42, 128, 72), outline=(22, 76, 44), width=6)
    # Plump sunny lemon
    d.ellipse([416, 250, 608, 390], fill=(250, 212, 42), outline=(196, 136, 24), width=8)
    d.ellipse([402, 304, 434, 336], fill=(250, 212, 42))
    d.ellipse([590, 304, 622, 336], fill=(250, 212, 42))
    # Specular highlight on lemon
    d.arc([450, 274, 570, 356], 200, 320, fill=(255, 246, 180), width=10)

    # Turquoise wave stripe behind text divider
    for wy in (418, 438):
        pts = [(x, wy + int(6 * math.sin(x * 0.05))) for x in range(130, w - 130, 14)]
        d.line(pts, fill=(32, 152, 178), width=7)

    # Bold Chinese title using Microsoft YaHei Bold!
    _draw_centered_text(d, "地中海假期", w / 2, 548, _font(FONT_CN_BOLD, 142), fill=(28, 72, 118), stroke_width=3, stroke_fill=(248, 236, 208))
    _draw_centered_text(d, "阳光 · 柠檬 · 悬崖海岸", w / 2, 666, _font(FONT_CN_BOLD, 44), fill=(198, 68, 42))

    img = _add_paper_grain(img, strength=10, seed=104)
    img.save(os.path.join(TEX_DIR, "sticker_mediterranean_cn.png"))


def make_sticker_hotel_sole() -> None:
    """5. Sunny ochre & cobalt 'HOTEL SOLE' grand European luggage label."""
    w, h = 1024, 768
    img = Image.new("RGB", (w, h), (238, 178, 52))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([24, 24, w - 24, h - 24], radius=36, fill=(246, 194, 66), outline=(28, 56, 108), width=18)
    d.rounded_rectangle([58, 58, w - 58, h - 58], radius=22, fill=(250, 240, 214), outline=(212, 84, 44), width=10)

    # Radiating sunburst semicircle at top
    cx, cy = w // 2, 345
    d.pieslice([140, 110, w - 140, 580], 180, 360, fill=(246, 176, 52))
    for ang in range(188, 355, 16):
        rad = math.radians(ang)
        d.line([(cx, cy), (cx + math.cos(rad) * 340, cy + math.sin(rad) * 215)], fill=(252, 224, 118), width=14)
    d.pieslice([cx - 125, cy - 125, cx + 125, cy + 125], 180, 360, fill=(224, 82, 46))

    # Deep cobalt bottom band
    d.rectangle([68, 345, w - 68, h - 68], fill=(26, 62, 116))
    d.line([(68, 345), (w - 68, 345)], fill=(248, 224, 134), width=10)

    _draw_centered_text(d, "HOTEL SOLE", w / 2, 464, _font(FONT_SERIF_BOLD, 122), fill=(252, 232, 152))
    _draw_centered_text(d, "POSITANO · AMALFI COAST", w / 2, 622, _font(FONT_EN_BOLD, 42), fill=(248, 242, 226))
    for sx in (362, 437, 512, 587, 662):
        _draw_star(d, sx, 558, 20, 8.5, fill=(248, 208, 72))

    img = _add_paper_grain(img, strength=10, seed=105)
    img.save(os.path.join(TEX_DIR, "sticker_hotel_sole.png"))


def make_sign_gelato() -> None:
    """Crisp ceramic-bordered coastal kiosk signboard: 'GELATO · 柠檬海岸'."""
    w, h = 1536, 460
    img = Image.new("RGB", (w, h), (250, 244, 228))
    d = ImageDraw.Draw(img)

    # Outer Amalfi cobalt-blue & golden Majolica tile border
    d.rectangle([0, 0, w, h], fill=(24, 72, 136))
    # Checker ceramic mosaic dots around perimeter
    tile = 34
    for x in range(12, w - 12, tile):
        col = (246, 206, 54) if ((x // tile) % 2 == 0) else (62, 172, 196)
        d.rectangle([x, 12, x + tile - 8, 36], fill=col)
        d.rectangle([x, h - 36, x + tile - 8, h - 12], fill=col)
    for y in range(44, h - 44, tile):
        col = (246, 206, 54) if ((y // tile) % 2 == 0) else (62, 172, 196)
        d.rectangle([12, y, 36, y + tile - 8], fill=col)
        d.rectangle([w - 36, y, w - 12, y + tile - 8], fill=col)

    # Cream painted wood panel interior
    d.rounded_rectangle([46, 46, w - 46, h - 46], radius=22, fill=(252, 246, 232), outline=(218, 166, 44), width=8)

    # Decorative lemon illustrations on left & right ends
    for lx in (148, w - 148):
        # Green leaves
        d.ellipse([lx - 58, 145, lx + 8, 210], fill=(48, 136, 76))
        d.ellipse([lx - 8, 145, lx + 58, 210], fill=(48, 136, 76))
        # Sunny lemon
        d.ellipse([lx - 48, 185, lx + 48, 305], fill=(248, 208, 44), outline=(196, 134, 22), width=6)
        d.arc([lx - 30, 202, lx + 26, 272], 200, 320, fill=(255, 248, 196), width=8)

    # Main bilingual headline: crisp English 'GELATO' + dot + Chinese '柠檬海岸'
    # Draw manually centered horizontally so English & Chinese align harmoniously
    f_en = _font(FONT_EN_BOLD, 128)
    f_cn = _font(FONT_CN_BOLD, 118)
    t_en = "GELATO · "
    t_cn = "柠檬海岸"
    b_en = d.textbbox((0, 0), t_en, font=f_en)
    b_cn = d.textbbox((0, 0), t_cn, font=f_cn)
    w_en = b_en[2] - b_en[0]
    w_cn = b_cn[2] - b_cn[0]
    total_w = w_en + w_cn
    x0 = (w - total_w) / 2.0
    cy_main = 186

    d.text((x0 - b_en[0], cy_main - (b_en[3] - b_en[1]) / 2 - b_en[1]), t_en, font=f_en, fill=(24, 72, 136))
    d.text((x0 + w_en - b_cn[0], cy_main - (b_cn[3] - b_cn[1]) / 2 - b_cn[1] - 4), t_cn, font=f_cn, fill=(208, 72, 44))

    # Subtitle line
    d.line([(255, 286), (w - 255, 286)], fill=(44, 152, 178), width=5)
    _draw_centered_text(d, "ARTIGIANALE · ESPRESSO · LIMONCELLO", w / 2, 344, _font(FONT_EN_BOLD, 42), fill=(42, 108, 132))

    img = _add_paper_grain(img, strength=7, seed=106)
    img.save(os.path.join(TEX_DIR, "sign_gelato.png"))


def make_lid_fabric_striped() -> None:
    """Vintage cream-and-sage-green striped woven luggage lining fabric."""
    w, h = 1024, 1024
    img = Image.new("RGB", (w, h), (238, 229, 206))
    d = ImageDraw.Draw(img)

    stripe_period = 64
    for x in range(0, w, stripe_period):
        # Wide soft sage stripe
        d.rectangle([x, 0, x + 22, h], fill=(162, 184, 156))
        # Fine gold pinstripe flanking
        d.rectangle([x + 25, 0, x + 28, h], fill=(196, 172, 122))
        d.rectangle([x + 58, 0, x + 61, h], fill=(196, 172, 122))

    # Subtle woven textile crosshatch
    px = img.load()
    for y in range(h):
        wy = 4 if (y % 4 < 2) else -4
        for x in range(w):
            wx = 3 if ((x + y) % 6 < 3) else -3
            r, g, b = px[x, y]
            px[x, y] = (
                max(0, min(255, r + wy + wx)),
                max(0, min(255, g + wy + wx)),
                max(0, min(255, b + wy + wx)),
            )
    img.save(os.path.join(TEX_DIR, "lid_fabric_striped.png"))


def make_majolica_dome() -> None:
    """Glazed Amalfi / Positano yellow-and-cobalt Majolica diamond tile texture."""
    w, h = 1024, 1024
    img = Image.new("RGB", (w, h), (242, 198, 42))
    d = ImageDraw.Draw(img)

    # Diagonal grid of glazed yellow, cobalt, turquoise & ivory ceramic diamond scales
    nx, ny = 16, 16
    dx = w / nx
    dy = h / ny
    for j in range(-1, ny + 2):
        for i in range(-1, nx + 2):
            cx = (i + (0.5 if j % 2 else 0.0)) * dx
            cy = j * dy
            # Classic Positano Santa Maria Assunta yellow + emerald-turquoise + cobalt bands
            band = (j // 2) % 4
            if band == 0:
                col = (244, 198, 42) if (i % 2 == 0) else (250, 218, 76)
            elif band == 1:
                col = (26, 86, 166) if (i % 2 == 0) else (42, 146, 168)
            elif band == 2:
                col = (244, 198, 42) if (i % 2 == 0) else (44, 138, 96)
            else:
                col = (246, 238, 214) if (i % 2 == 0) else (24, 78, 152)

            pts = [
                (cx, cy - dy * 0.54),
                (cx + dx * 0.52, cy),
                (cx, cy + dy * 0.54),
                (cx - dx * 0.52, cy),
            ]
            d.polygon(pts, fill=col, outline=(228, 222, 206), width=3)
            # Small glazed specular highlight dot
            d.ellipse([cx - 5, cy - 12, cx + 5, cy - 2], fill=(255, 252, 236))

    img.save(os.path.join(TEX_DIR, "majolica_dome.png"))


def make_painted_sky_arch() -> None:
    """Soft painterly golden-hour Mediterranean sunset sky for the recessed upper lid interior."""
    w, h = 2048, 1024
    img = Image.new("RGB", (w, h), (246, 214, 174))
    px = img.load()

    # Smooth painterly vertical gradient: warm apricot-gold horizon -> soft rose-peach -> airy Mediterranean cerulean zenith
    for y in range(h):
        t = 1.0 - (y / (h - 1))  # 0 at bottom (horizon), 1 at top (zenith)
        if t < 0.36:
            k = t / 0.36
            r = 252 * (1 - k) + 248 * k
            g = 204 * (1 - k) + 186 * k
            b = 136 * (1 - k) + 152 * k
        elif t < 0.70:
            k = (t - 0.36) / 0.34
            r = 248 * (1 - k) + 162 * k
            g = 186 * (1 - k) + 198 * k
            b = 152 * (1 - k) + 228 * k
        else:
            k = (t - 0.70) / 0.30
            r = 162 * (1 - k) + 104 * k
            g = 198 * (1 - k) + 162 * k
            b = 228 * (1 - k) + 216 * k
        ri, gi, bi = int(r), int(g), int(b)
        for x in range(w):
            px[x, y] = (ri, gi, bi)

    # Soft glowing low afternoon sun halo + clean warm clouds (no black-edge alpha bleed!)
    # Blur separate alpha masks and composite pure warm colors!
    sun_mask = Image.new("L", (w, h), 0)
    sd = ImageDraw.Draw(sun_mask)
    sx, sy = int(w * 0.26), int(h * 0.56)
    for rad, val in [(390, 42), (270, 75), (170, 125), (95, 190), (50, 245)]:
        sd.ellipse([sx - rad, sy - rad, sx + rad, sy + rad], fill=val)
    sun_mask = sun_mask.filter(ImageFilter.GaussianBlur(radius=42))
    sun_layer = Image.new("RGBA", (w, h), (255, 240, 186, 255))
    sun_layer.putalpha(sun_mask)
    out = Image.alpha_composite(img.convert("RGBA"), sun_layer)

    cloud_mask = Image.new("L", (w, h), 0)
    cd = ImageDraw.Draw(cloud_mask)
    clouds = [
        (420, 310, 300, 44, 120),
        (590, 285, 210, 38, 105),
        (1140, 235, 360, 52, 130),
        (1350, 260, 240, 42, 110),
        (1660, 355, 270, 42, 105),
        (830, 430, 250, 34, 85),
    ]
    for cx, cy, rx, ry, a in clouds:
        cd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=a)
        cd.ellipse([cx - int(rx * 0.6), cy - int(ry * 1.25), cx + int(rx * 0.5), cy + int(ry * 0.65)], fill=a)
    cloud_mask = cloud_mask.filter(ImageFilter.GaussianBlur(radius=28))
    cloud_layer = Image.new("RGBA", (w, h), (255, 246, 232, 255))
    cloud_layer.putalpha(cloud_mask)
    out = Image.alpha_composite(out, cloud_layer).convert("RGB")
    out = _add_paper_grain(out, strength=4, seed=108)
    out.save(os.path.join(TEX_DIR, "painted_sky_arch.png"))


def make_awning_stripes() -> None:
    """Terracotta-coral & warm cream canvas stripes for coastal kiosk awning."""
    w, h = 1024, 1024
    img = Image.new("RGB", (w, h), (248, 240, 220))
    d = ImageDraw.Draw(img)
    stripe = 128
    for x in range(0, w, stripe * 2):
        d.rectangle([x, 0, x + stripe, h], fill=(212, 84, 56))
    img = _add_paper_grain(img, strength=7, seed=109)
    img.save(os.path.join(TEX_DIR, "awning_stripes.png"))


def main() -> None:
    make_sticker_amalfi()
    make_sticker_capri()
    make_sticker_posta_aerea()
    make_sticker_mediterranean_cn()
    make_sticker_hotel_sole()
    make_sign_gelato()
    make_lid_fabric_striped()
    make_majolica_dome()
    make_painted_sky_arch()
    make_awning_stripes()
    print(f"Generated 10 textures cleanly in: {TEX_DIR}")


if __name__ == "__main__":
    main()
