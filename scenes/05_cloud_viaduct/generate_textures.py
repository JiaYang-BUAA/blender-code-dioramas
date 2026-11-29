"""Generate crisp high-resolution PIL signage plaques for Diorama #16:
Wide Horizontal Hollow Twin-Cliff Arch Viaduct ("云海峡谷蒸汽火车石拱桥与桥墩驿站").

Run with host Python (which has Pillow installed) BEFORE running Blender 5.2:
    python generate_textures.py

Produces (in textures/):
1. plaque_viaduct_03.png  - "云海拱桥 · VIADUCT 03" (Signalman's Cabin signboard)
2. plaque_tunnel_no3.png  - "云崖隧道 · NO.3"       (Carved stone tunnel keystone plaque)
3. plaque_loco_no03.png   - "NO.03"                 (Vintage crimson & brass locomotive plate)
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

import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

FONT_ZH = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_EN = r"C:\Windows\Fonts\segoeuib.ttf"


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Required font missing: {path}")
    return ImageFont.truetype(path, size)


def _draw_mixed_centered(
    draw: ImageDraw.ImageDraw,
    y_center: int,
    x_center: int,
    segments: list[tuple[str, ImageFont.FreeTypeFont, tuple[int, int, int, int]]],
    spacing: int = 16,
    shadow_offset: tuple[int, int] | None = (4, 5),
    shadow_color: tuple[int, int, int, int] = (18, 12, 8, 200),
) -> None:
    """Render mixed Chinese + English text segments perfectly centered horizontally & vertically."""
    boxes = [draw.textbbox((0, 0), txt, font=fnt) for txt, fnt, _ in segments]
    widths = [b[2] - b[0] for b in boxes]
    total_w = sum(widths) + spacing * max(0, len(segments) - 1)
    cursor_x = x_center - total_w // 2

    for (txt, fnt, col), box, w in zip(segments, boxes, widths):
        h = box[3] - box[1]
        draw_x = cursor_x - box[0]
        draw_y = y_center - h // 2 - box[1]
        if shadow_offset is not None:
            draw.text((draw_x + shadow_offset[0], draw_y + shadow_offset[1]), txt, font=fnt, fill=shadow_color)
        draw.text((draw_x, draw_y), txt, font=fnt, fill=col)
        cursor_x += w + spacing


def make_plaque_viaduct_03() -> str:
    """Heritage alpine railway signboard: '云海拱桥 · VIADUCT 03'
    Deep slate-forest enamel face, warm antique gold-brass inner frame & corner rivets,
    crisp ivory-gold typography for maximum legibility at both hero and close2 distances.
    """
    w, h = 1600, 460
    img = Image.new("RGBA", (w, h), (22, 34, 30, 255))
    rng = random.Random(1601)

    # Subtle brushed enamel / timber grain background gradient
    px = img.load()
    for y in range(h):
        v = y / float(h - 1)
        shade = 1.0 - 0.18 * abs(v - 0.5) * 2.0
        for x in range(w):
            u = x / float(w - 1)
            vign = 1.0 - 0.14 * ((u - 0.5) * 2.0) ** 2
            n = rng.randint(-4, 4)
            r = max(10, min(255, int(24 * shade * vign) + n))
            g = max(14, min(255, int(46 * shade * vign) + n))
            b = max(12, min(255, int(38 * shade * vign) + n))
            px[x, y] = (r, g, b, 255)

    draw = ImageDraw.Draw(img)

    # Outer dark iron lip & recessed antique brass double border
    draw.rectangle([10, 10, w - 11, h - 11], outline=(16, 20, 18, 255), width=12)
    draw.rectangle([28, 28, w - 29, h - 29], outline=(214, 174, 96, 255), width=9)
    draw.rectangle([48, 48, w - 49, h - 49], outline=(156, 120, 58, 255), width=4)

    # Decorative notched inner corner accents & brass rivets
    rivets = [(68, 68), (w - 68, 68), (68, h - 68), (w - 68, h - 68)]
    for rx, ry in rivets:
        draw.ellipse([rx - 15, ry - 15, rx + 15, ry + 15], fill=(95, 68, 28, 255))
        draw.ellipse([rx - 11, ry - 11, rx + 11, ry + 11], fill=(226, 188, 108, 255))
        draw.ellipse([rx - 6, ry - 6, rx + 2, ry + 2], fill=(252, 234, 174, 255))

    # Top & bottom miniature railway heraldic accent rules
    draw.line([(210, 86), (w - 210, 86)], fill=(192, 152, 78, 170), width=3)
    draw.line([(210, h - 86), (w - 210, h - 86)], fill=(192, 152, 78, 170), width=3)

    # Small diamond ornament at center of top/bottom rules
    for cy in (86, h - 86):
        draw.polygon([(w // 2, cy - 9), (w // 2 + 12, cy), (w // 2, cy + 9), (w // 2 - 12, cy)], fill=(230, 192, 112, 255))

    # Main single-line bold title: "云海拱桥 · VIADUCT 03"
    f_zh = _load_font(FONT_ZH, 146)
    f_dot = _load_font(FONT_ZH, 118)
    f_en = _load_font(FONT_EN, 122)

    gold_cream = (252, 240, 206, 255)
    brass_dot = (232, 186, 94, 255)
    _draw_mixed_centered(
        draw,
        y_center=h // 2 - 4,
        x_center=w // 2,
        segments=[
            ("云海拱桥", f_zh, gold_cream),
            ("·", f_dot, brass_dot),
            ("VIADUCT 03", f_en, gold_cream),
        ],
        spacing=26,
        shadow_offset=(5, 6),
        shadow_color=(8, 14, 11, 225),
    )

    out_path = os.path.join(TEX_DIR, "plaque_viaduct_03.png")
    img.save(out_path)
    return out_path


def make_plaque_tunnel_no3() -> str:
    """Carved alpine granite keystone plaque: '云崖隧道 · NO.3'
    Chiseled warm dressed granite block with recessed stone border, weathered lichen specks,
    and deeply engraved dark bronze-charcoal + subtle bevel highlight lettering.
    """
    w, h = 1500, 480
    img = Image.new("RGBA", (w, h), (186, 176, 158, 255))
    rng = random.Random(1602)

    # Granite mineral speckle texture
    px = img.load()
    for y in range(h):
        v = y / float(h - 1)
        top_light = 1.05 - 0.14 * v
        for x in range(w):
            u = x / float(w - 1)
            edge_vign = 1.0 - 0.12 * ((u - 0.5) * 2.0) ** 2
            speck = rng.randint(-14, 12)
            mica = 18 if rng.random() < 0.015 else (-20 if rng.random() < 0.025 else 0)
            r = max(40, min(250, int(194 * top_light * edge_vign) + speck + mica))
            g = max(38, min(245, int(184 * top_light * edge_vign) + speck + mica))
            b = max(35, min(238, int(166 * top_light * edge_vign) + speck + mica))
            px[x, y] = (r, g, b, 255)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    draw = ImageDraw.Draw(img)

    # Chiseled bevel border (light top-left, shadowed bottom-right)
    draw.rectangle([16, 16, w - 17, h - 17], outline=(96, 86, 74, 255), width=14)
    draw.line([(26, 26), (w - 26, 26)], fill=(230, 222, 206, 230), width=5)
    draw.line([(26, 26), (26, h - 26)], fill=(230, 222, 206, 230), width=5)
    draw.rectangle([46, 46, w - 47, h - 47], outline=(76, 66, 56, 255), width=7)
    draw.rectangle([56, 56, w - 57, h - 57], outline=(228, 220, 204, 185), width=3)

    # Corner carved rosette blocks
    for cx, cy in [(82, 82), (w - 82, 82), (82, h - 82), (w - 82, h - 82)]:
        draw.rectangle([cx - 14, cy - 14, cx + 14, cy + 14], fill=(118, 108, 94, 255), outline=(66, 58, 48, 255), width=3)

    f_zh = _load_font(FONT_ZH, 154)
    f_dot = _load_font(FONT_ZH, 126)
    f_en = _load_font(FONT_EN, 138)

    # Chiseled highlight underneath + deep dark bronze-iron recessed engraving
    deep_ink = (42, 34, 28, 255)
    bronze_dot = (108, 72, 36, 255)
    _draw_mixed_centered(
        draw,
        y_center=h // 2 - 2,
        x_center=w // 2,
        segments=[
            ("云崖隧道", f_zh, deep_ink),
            ("·", f_dot, bronze_dot),
            ("NO.3", f_en, deep_ink),
        ],
        spacing=28,
        shadow_offset=(3, 4),
        shadow_color=(236, 228, 212, 210),
    )

    out_path = os.path.join(TEX_DIR, "plaque_tunnel_no3.png")
    img.save(out_path)
    return out_path


def make_plaque_loco_no03() -> str:
    """Vintage crimson-enamel & polished-brass locomotive numberplate: 'NO.03'."""
    w, h = 900, 420
    img = Image.new("RGBA", (w, h), (138, 20, 20, 255))
    draw = ImageDraw.Draw(img)

    # Rich deep heritage crimson plate with bright brass raised rim
    draw.rounded_rectangle([14, 14, w - 15, h - 15], radius=48, fill=(134, 20, 22, 255), outline=(232, 188, 92, 255), width=18)
    draw.rounded_rectangle([40, 40, w - 41, h - 41], radius=34, outline=(182, 136, 54, 255), width=5)

    # Side mounting brass bolts
    for bx in (84, w - 84):
        draw.ellipse([bx - 16, h // 2 - 16, bx + 16, h // 2 + 16], fill=(238, 198, 108, 255), outline=(92, 62, 22, 255), width=4)

    f_en = _load_font(FONT_EN, 188)
    _draw_mixed_centered(
        draw,
        y_center=h // 2 - 6,
        x_center=w // 2,
        segments=[("NO.03", f_en, (246, 206, 114, 255))],
        spacing=0,
        shadow_offset=(5, 6),
        shadow_color=(48, 8, 8, 235),
    )

    out_path = os.path.join(TEX_DIR, "plaque_loco_no03.png")
    img.save(out_path)
    return out_path


def main() -> None:
    p1 = make_plaque_viaduct_03()
    p2 = make_plaque_tunnel_no3()
    p3 = make_plaque_loco_no03()
    print("Generated PIL plaques:")
    for p in (p1, p2, p3):
        print("  -", p)


if __name__ == "__main__":
    main()
