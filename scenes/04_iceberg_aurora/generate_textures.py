"""Generate crisp PIL textures for Diorama #15: Inverted Glacial Iceberg & Aurora Station.

Run with host Python (which has Pillow installed) BEFORE invoking Blender:
    python generate_textures.py

Outputs in textures/:
  - station_sign.png   : "ARCTIC-09 · 极光观测站" metallic expedition plaque (zero tofu boxes!)
  - crate_stencil.png  : Orange expedition cargo crate with dark stencil markings
  - monitor_screen.png : Glowing aurora & sonar telemetry screen inside the research cabin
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
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
FONT_EN_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_ZH_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Required font not found: {path}")
    return ImageFont.truetype(path, size=size)


def _draw_mixed_line(
    draw: ImageDraw.ImageDraw,
    segments: list[tuple[str, ImageFont.FreeTypeFont, tuple[int, int, int]]],
    center_x: float,
    baseline_y: float,
) -> None:
    """Measure and draw mixed Latin + CJK segments cleanly centered horizontally."""
    widths: list[float] = []
    bboxes: list[tuple[int, int, int, int]] = []
    for text, font, _ in segments:
        bbox = draw.textbbox((0, 0), text, font=font)
        bboxes.append(bbox)
        widths.append(bbox[2] - bbox[0])
    total_w = sum(widths)
    x = center_x - total_w / 2.0
    for (text, font, color), w, bbox in zip(segments, widths, bboxes):
        h = bbox[3] - bbox[1]
        y = baseline_y - h / 2.0 - bbox[1]
        draw.text((x - bbox[0], y), text, font=font, fill=color)
        x += w


def generate_station_sign() -> str:
    w, h = 1024, 384
    img = Image.new("RGB", (w, h), (18, 30, 48))
    draw = ImageDraw.Draw(img)

    # Subtle brushed dark navy metal vertical gradient
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(16 + 10 * (1.0 - t))
        g = int(28 + 18 * (1.0 - t))
        b = int(46 + 24 * (1.0 - t))
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Crisp international-orange expedition accent header bar & frame
    draw.rectangle([16, 16, w - 16, h - 16], outline=(238, 124, 34), width=8)
    draw.rectangle([30, 30, w - 30, h - 30], outline=(110, 195, 225), width=2)

    # Top accent stripes (international orange + icy cyan)
    draw.rectangle([36, 36, w - 36, 56], fill=(235, 108, 28))
    draw.rectangle([36, 58, w - 36, 64], fill=(82, 218, 232))

    # Corner steel rivets
    for rx in (44, w - 44):
        for ry in (44, h - 44):
            draw.ellipse([rx - 9, ry - 9, rx + 9, ry + 9], fill=(160, 178, 195), outline=(45, 58, 72), width=2)
            draw.ellipse([rx - 4, ry - 4, rx + 2, ry + 2], fill=(225, 236, 245))

    # Left-side polar compass / aurora crest emblem
    cx, cy, rad = 112, 212, 54
    draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(12, 34, 56), outline=(88, 225, 220), width=4)
    draw.ellipse([cx - rad + 9, cy - rad + 9, cx + rad - 9, cy + rad - 9], outline=(235, 118, 34), width=2)
    # 4-point compass star
    pts_outer = []
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        rr = (rad - 12) if i % 2 == 0 else 13
        pts_outer.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
    draw.polygon(pts_outer, fill=(92, 238, 206), outline=(240, 250, 255))
    draw.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(245, 128, 38))

    # Main title: "ARCTIC-09 · 极光观测站" (clean breathing room right of emblem)
    f_en_big = _load_font(FONT_EN_BOLD, 64)
    f_zh_big = _load_font(FONT_ZH_BOLD, 60)
    f_dot = _load_font(FONT_EN_BOLD, 62)
    title_cx = 582
    _draw_mixed_line(
        draw,
        [
            ("ARCTIC-09", f_en_big, (255, 246, 230)),
            (" · ", f_dot, (88, 232, 212)),
            ("极光观测站", f_zh_big, (255, 218, 128)),
        ],
        center_x=title_cx,
        baseline_y=166,
    )

    # Divider line
    draw.line([(230, 234), (924, 234)], fill=(76, 178, 205), width=3)

    # Sub-line: "POLAR ICEBERG RESEARCH STATION  |  78°55'N"
    f_en_sub = _load_font(FONT_EN_BOLD, 30)
    f_zh_sub = _load_font(FONT_ZH_BOLD, 28)
    _draw_mixed_line(
        draw,
        [
            ("POLAR RESEARCH LAB", f_en_sub, (165, 224, 242)),
            ("   |   ", f_en_sub, (238, 124, 34)),
            ("78°55'N  11°56'E", f_en_sub, (226, 240, 248)),
        ],
        center_x=title_cx,
        baseline_y=276,
    )

    _draw_mixed_line(
        draw,
        [
            ("冰下蓝鲸生态与极地冰川监测计划", f_zh_sub, (124, 232, 198)),
        ],
        center_x=title_cx,
        baseline_y=326,
    )

    out_path = os.path.join(OUT_DIR, "station_sign.png")
    img.save(out_path)
    return out_path


def generate_crate_stencil() -> str:
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (222, 86, 22))
    draw = ImageDraw.Draw(img)

    # Subtle weathered metal panel lines
    for y in range(0, h, 4):
        shade = int(4 * math.sin(y * 0.12))
        draw.line([(0, y), (w, y)], fill=(max(0, 222 + shade), max(0, 86 + shade // 2), max(0, 22 + shade // 3)))

    # Recessed dark steel border
    draw.rectangle([18, 18, w - 18, h - 18], outline=(38, 34, 34), width=10)
    draw.rectangle([38, 38, w - 38, h - 38], outline=(248, 175, 88), width=3)

    # Top hazard chevron bar
    draw.rectangle([42, 46, w - 42, 102], fill=(28, 30, 34))
    for x in range(-40, w, 46):
        pts = [(x, 102), (x + 22, 102), (x + 48, 46), (x + 26, 46)]
        draw.polygon(pts, fill=(242, 182, 34))
    draw.rectangle([0, 0, 42, h], fill=(222, 86, 22))
    draw.rectangle([w - 42, 0, w, h], fill=(222, 86, 22))
    draw.rectangle([18, 18, w - 18, h - 18], outline=(38, 34, 34), width=10)

    f_en_big = _load_font(FONT_EN_BOLD, 64)
    f_zh_mid = _load_font(FONT_ZH_BOLD, 48)
    f_en_sm = _load_font(FONT_EN_BOLD, 30)

    _draw_mixed_line(draw, [("ARCTIC-09", f_en_big, (26, 28, 34))], center_x=w / 2, baseline_y=188)
    draw.line([(66, 240), (w - 66, 240)], fill=(26, 28, 34), width=5)
    _draw_mixed_line(draw, [("极地科考物资", f_zh_mid, (250, 244, 232))], center_x=w / 2, baseline_y=295)
    _draw_mixed_line(draw, [("ICE CORE · THERMAL UNIT", f_en_sm, (26, 28, 34))], center_x=w / 2, baseline_y=366)
    _draw_mixed_line(draw, [("GROSS WT 85 KG  //  FRAGILE", f_en_sm, (252, 214, 130))], center_x=w / 2, baseline_y=428)

    out_path = os.path.join(OUT_DIR, "crate_stencil.png")
    img.save(out_path)
    return out_path


def generate_monitor_screen() -> str:
    w, h = 512, 320
    img = Image.new("RGB", (w, h), (6, 22, 34))
    draw = ImageDraw.Draw(img)

    # Grid lines
    for x in range(24, w - 24, 32):
        draw.line([(x, 48), (x, h - 24)], fill=(12, 52, 72), width=1)
    for y in range(48, h - 24, 28):
        draw.line([(24, y), (w - 24, y)], fill=(12, 52, 72), width=1)

    draw.rectangle([12, 12, w - 12, h - 12], outline=(55, 220, 200), width=3)
    draw.rectangle([16, 16, w - 16, 46], fill=(16, 68, 86))

    f_en = _load_font(FONT_EN_BOLD, 20)
    f_zh = _load_font(FONT_ZH_BOLD, 20)
    _draw_mixed_line(
        draw,
        [("AURORA & SONAR TELEMETRY · ", f_en, (140, 255, 225)), ("实时监测", f_zh, (255, 210, 110))],
        center_x=w / 2,
        baseline_y=31,
    )

    # Glowing emerald aurora wave graph on left
    pts_a = []
    for x in range(30, 290, 4):
        t = (x - 30) / 260.0
        y = 148 - int(46 * math.sin(t * 14.0) * math.sin(t * math.pi) + 18 * math.cos(t * 27.0))
        pts_a.append((x, y))
    draw.line(pts_a, fill=(64, 255, 165), width=4)

    # Glowing cyan underwater sonar rings on right
    scx, scy = 394, 178
    for r in (26, 52, 78):
        draw.ellipse([scx - r, scy - r, scx + r, scy + r], outline=(55, 215, 245), width=2)
    draw.line([(scx - 82, scy), (scx + 82, scy)], fill=(35, 140, 170), width=1)
    draw.line([(scx, scy - 82), (scx, scy + 82)], fill=(35, 140, 170), width=1)
    # Whale acoustic contact blip
    draw.ellipse([scx - 28, scy + 12, scx - 10, scy + 30], fill=(255, 180, 60), outline=(255, 240, 180), width=2)

    # Bottom status bars
    draw.rectangle([30, 238, 282, 260], outline=(80, 220, 210), width=2)
    draw.rectangle([34, 242, 228, 256], fill=(64, 245, 160))
    draw.text((30, 268), "KP INDEX: 6.8   ICE DEPTH: -7.8m", font=f_en, fill=(195, 242, 255))

    out_path = os.path.join(OUT_DIR, "monitor_screen.png")
    img.save(out_path)
    return out_path


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    p1 = generate_station_sign()
    p2 = generate_crate_stencil()
    p3 = generate_monitor_screen()
    print("Generated textures:")
    for p in (p1, p2, p3):
        print(" -", p)


if __name__ == "__main__":
    main()
