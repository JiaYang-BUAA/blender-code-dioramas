"""Generate crisp high-resolution PIL textures for Diorama #10: 深海玻璃穹顶观测站.

Run with host Python (has Pillow installed):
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
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
FONT_PATH = r"C:\Windows\Fonts\msyhbd.ttc"


def load_font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATH, size=size)


def draw_bolt(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int) -> None:
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(68, 80, 92), outline=(140, 165, 185), width=3)
    draw.ellipse((cx - r // 2, cy - r // 2, cx + r // 2, cy + r // 2), fill=(36, 44, 54))
    draw.line((cx - r + 6, cy, cx + r - 6, cy), fill=(110, 130, 148), width=3)


def make_station_badge() -> str:
    """Exterior illuminated brushed-titanium nameplate: 深海观测站 · ABYSS-04."""
    w, h = 1600, 440
    img = Image.new("RGBA", (w, h), (16, 26, 38, 255))
    draw = ImageDraw.Draw(img)

    # Brushed titanium subtle horizontal grain
    for y in range(0, h, 3):
        delta = int(6 * math.sin(y * 0.27))
        col = (20 + delta, 32 + delta, 46 + delta, 255)
        draw.line((0, y, w, y), fill=col, width=2)

    # Outer titanium bevel border + luminous cyan accent frame
    draw.rounded_rectangle((14, 14, w - 14, h - 14), radius=28, fill=(14, 24, 36, 255), outline=(120, 155, 178, 255), width=8)
    draw.rounded_rectangle((34, 34, w - 34, h - 34), radius=20, outline=(46, 224, 246, 255), width=7)
    draw.rounded_rectangle((46, 46, w - 46, h - 46), radius=14, outline=(24, 120, 148, 255), width=3)

    # Corner machined hex bolts
    for bx, by in [(78, 78), (w - 78, 78), (78, h - 78), (w - 78, h - 78)]:
        draw_bolt(draw, bx, by, 18)

    # Left circular dome emblem icon
    ex, ey, er = 210, h // 2, 92
    draw.ellipse((ex - er, ey - er, ex + er, ey + er), fill=(10, 42, 62), outline=(66, 238, 255), width=6)
    draw.arc((ex - 64, ey - 58, ex + 64, ey + 70), start=180, end=360, fill=(255, 212, 112), width=7)
    draw.line((ex - 68, ey + 14, ex + 68, ey + 14), fill=(66, 238, 255), width=5)
    # Wave ripples under dome icon
    for wy in (ey + 34, ey + 52):
        pts = [(ex - 54 + i * 12, wy + int(6 * math.sin(i * 1.1))) for i in range(10)]
        draw.line(pts, fill=(92, 242, 255), width=4)
    # Center warm glow dot
    draw.ellipse((ex - 16, ey - 28, ex + 16, ey + 4), fill=(255, 206, 94))

    # Main Title: 深海观测站 · ABYSS-04
    f_main = load_font(104)
    f_sub = load_font(38)
    title = "深海观测站 · ABYSS-04"
    bbox = draw.textbbox((0, 0), title, font=f_main)
    tw = bbox[2] - bbox[0]
    tx = 335 + ((w - 420) - tw) // 2
    ty = 100
    # Subtle glow shadow + crisp bright white-cyan text
    draw.text((tx + 4, ty + 4), title, font=f_main, fill=(10, 88, 118))
    draw.text((tx, ty), title, font=f_main, fill=(238, 252, 255))

    # Accent divider line
    draw.rectangle((355, 256, w - 115, 263), fill=(255, 196, 78))

    # Subtitle
    sub = "ABYSSAL OBSERVATORY  |  DEPTH 2,840M  |  SECTOR 04"
    sb = draw.textbbox((0, 0), sub, font=f_sub)
    sw = sb[2] - sb[0]
    sx = 335 + ((w - 420) - sw) // 2
    draw.text((sx, 294), sub, font=f_sub, fill=(115, 236, 250))

    path = os.path.join(OUT_DIR, "station_badge.png")
    img.save(path)
    return path


def make_sonar_console_main() -> str:
    """1F wet-lab main telemetry screen: 深度 2,840m · DEPTH SONAR."""
    w, h = 1280, 760
    img = Image.new("RGBA", (w, h), (6, 20, 32, 255))
    draw = ImageDraw.Draw(img)

    # Subtle grid lines
    for x in range(0, w, 40):
        draw.line((x, 0, x, h), fill=(12, 42, 60), width=1)
    for y in range(0, h, 40):
        draw.line((0, y, w, y), fill=(12, 42, 60), width=1)

    # Header bar
    draw.rectangle((0, 0, w, 96), fill=(10, 38, 58))
    draw.line((0, 96, w, 96), fill=(52, 234, 255), width=4)
    f_hdr = load_font(50)
    f_med = load_font(36)
    f_sm = load_font(28)
    f_big = load_font(68)
    draw.text((34, 18), "深度 2,840m · DEPTH SONAR", font=f_hdr, fill=(140, 248, 255))
    draw.rounded_rectangle((w - 280, 20, w - 26, 76), radius=10, fill=(22, 118, 86), outline=(80, 255, 190), width=3)
    draw.text((w - 252, 26), "ONLINE OK", font=f_med, fill=(220, 255, 240))

    # Left circular sonar scope
    cx, cy, R = 360, 425, 265
    draw.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(4, 28, 42), outline=(64, 236, 255), width=5)
    for frac in (0.25, 0.5, 0.75):
        rr = int(R * frac)
        draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(24, 116, 146), width=2)
    draw.line((cx - R, cy, cx + R, cy), fill=(24, 116, 146), width=2)
    draw.line((cx, cy - R, cx, cy + R), fill=(24, 116, 146), width=2)

    # Sonar sweep wedge
    for deg in range(-58, -12, 2):
        rad = math.radians(deg)
        alpha = int(18 + (deg + 58) * 3.5)
        col = (30, min(255, 160 + alpha // 2), min(255, 195 + alpha // 2))
        draw.line((cx, cy, cx + int(R * math.cos(rad)), cy + int(R * math.sin(rad))), fill=col, width=4)
    rad0 = math.radians(-12)
    draw.line((cx, cy, cx + int(R * math.cos(rad0)), cy + int(R * math.sin(rad0))), fill=(170, 255, 255), width=5)

    # Blips (NEMO-02 sub + jellyfish cluster + thermal vent)
    blips = [
        (cx - 125, cy + 95, (255, 214, 66), "NEMO-02"),
        (cx + 115, cy - 120, (120, 248, 255), "BIO-01"),
        (cx - 88, cy - 135, (214, 130, 255), "BIO-02"),
        (cx + 95, cy + 125, (255, 128, 62), "VENT-A"),
    ]
    for bx, by, bcol, label in blips:
        draw.ellipse((bx - 20, by - 20, bx + 20, by + 20), outline=bcol, width=3)
        draw.ellipse((bx - 8, by - 8, bx + 8, by + 8), fill=bcol)
        draw.text((bx + 18, by - 16), label, font=f_sm, fill=bcol)

    # Right telemetry cards
    px = 685
    draw.rounded_rectangle((px, 130, w - 36, 300), radius=14, fill=(10, 34, 52), outline=(48, 190, 220), width=3)
    draw.text((px + 24, 146), "当前海深 / CURRENT DEPTH", font=f_sm, fill=(116, 212, 232))
    draw.text((px + 24, 192), "2,840.6 m", font=f_big, fill=(255, 214, 96))

    draw.rounded_rectangle((px, 326, w - 36, 515), radius=14, fill=(10, 34, 52), outline=(48, 190, 220), width=3)
    draw.text((px + 24, 344), "耐压舱监测 / HULL TELEMETRY", font=f_sm, fill=(116, 212, 232))
    metrics = [
        ("水压 PRESS", "28.6 MPa", (92, 242, 255)),
        ("水温 TEMP", "2.1 C", (110, 255, 198)),
        ("舱内 O2", "21.4 %", (255, 218, 108)),
    ]
    for idx, (k, v, c) in enumerate(metrics):
        yy = 392 + idx * 38
        draw.text((px + 24, yy), k, font=f_sm, fill=(180, 220, 236))
        draw.text((px + 280, yy), v, font=f_sm, fill=c)

    # Bottom depth terrain profile graph
    draw.rounded_rectangle((px, 540, w - 36, 718), radius=14, fill=(10, 34, 52), outline=(48, 190, 220), width=3)
    draw.text((px + 24, 554), "海底地形剖面 / SEABED PROFILE", font=f_sm, fill=(116, 212, 232))
    pts = []
    for k in range(28):
        gx = px + 24 + k * 19
        gy = 668 - int(36 * math.sin(k * 0.35) + 18 * math.cos(k * 0.72) + 14)
        pts.append((gx, gy))
    draw.line(pts, fill=(76, 245, 255), width=5)
    for gx, gy in pts[::4]:
        draw.ellipse((gx - 5, gy - 5, gx + 5, gy + 5), fill=(255, 216, 104))

    path = os.path.join(OUT_DIR, "sonar_console_main.png")
    img.save(path)
    return path


def make_sonar_console_bio() -> str:
    """Secondary wet-lab monitor: 生物荧光监测 · BIO-SCAN."""
    w, h = 1024, 720
    img = Image.new("RGBA", (w, h), (10, 16, 34, 255))
    draw = ImageDraw.Draw(img)

    draw.rectangle((0, 0, w, 86), fill=(22, 28, 62))
    draw.line((0, 86, w, 86), fill=(196, 118, 255), width=4)
    f_hdr = load_font(44)
    f_sm = load_font(28)
    draw.text((28, 18), "生物荧光光谱 · BIO-SCAN", font=f_hdr, fill=(232, 182, 255))

    # Stylized glowing jellyfish scan diagram on left
    jx, jy = 260, 300
    draw.rounded_rectangle((36, 118, 484, 680), radius=16, fill=(12, 24, 48), outline=(92, 212, 255), width=3)
    # Jellyfish bell
    draw.pieslice((jx - 115, jy - 110, jx + 115, jy + 90), start=180, end=360, fill=(32, 148, 205), outline=(140, 248, 255), width=6)
    draw.arc((jx - 82, jy - 82, jx + 82, jy + 58), start=190, end=350, fill=(225, 140, 255), width=5)
    # Flowing tentacles
    for t in range(-3, 4):
        pts = []
        for s in range(16):
            tx = jx + t * 24 + int(16 * math.sin(s * 0.5 + t))
            ty = jy - 6 + s * 20
            pts.append((tx, ty))
        col = (95, 242, 255) if t % 2 == 0 else (238, 128, 255)
        draw.line(pts, fill=col, width=4)
    draw.text((78, 622), "SPECIMEN: AURELIA-09", font=f_sm, fill=(142, 242, 255))

    # Spectral waveforms on right
    draw.rounded_rectangle((516, 118, w - 36, 405), radius=16, fill=(12, 24, 48), outline=(185, 125, 255), width=3)
    draw.text((542, 136), "荧光波长 / LUMINESCENCE", font=f_sm, fill=(225, 188, 255))
    wave_specs = [
        ((76, 242, 255), 0.28, 0.0, 260),
        ((216, 122, 255), 0.36, 1.4, 305),
        ((255, 136, 168), 0.24, 2.7, 350),
    ]
    for col, freq, phase, base_y in wave_specs:
        pts = [(544 + k * 14, base_y - int(32 * math.sin(k * freq + phase) * math.exp(-((k - 15) ** 2) / 110.0))) for k in range(31)]
        draw.line(pts, fill=col, width=5)

    # Bar gauges bottom right
    draw.rounded_rectangle((516, 432, w - 36, 680), radius=16, fill=(12, 24, 48), outline=(72, 224, 232), width=3)
    draw.text((542, 450), "生态活跃度 / REEF ACTIVITY", font=f_sm, fill=(138, 242, 250))
    bars = [
        ("水母群 JELLY", 0.86, (94, 240, 255)),
        ("珊瑚礁 CORAL", 0.78, (255, 138, 186)),
        ("热液口 VENT", 0.92, (255, 178, 76)),
    ]
    for idx, (lbl, val, col) in enumerate(bars):
        yy = 502 + idx * 54
        draw.text((542, yy), lbl, font=f_sm, fill=(215, 235, 250))
        draw.rounded_rectangle((746, yy + 6, w - 62, yy + 32), radius=8, fill=(22, 42, 68))
        bw = int((w - 62 - 746) * val)
        draw.rounded_rectangle((746, yy + 6, 746 + bw, yy + 32), radius=8, fill=col)

    path = os.path.join(OUT_DIR, "sonar_console_bio.png")
    img.save(path)
    return path


def make_specimen_poster() -> str:
    """Warm cream-and-indigo vintage scientific marine poster for 1F study wall."""
    w, h = 760, 1024
    img = Image.new("RGBA", (w, h), (236, 224, 198, 255))
    draw = ImageDraw.Draw(img)

    draw.rectangle((22, 22, w - 22, h - 22), outline=(36, 56, 78), width=8)
    draw.rectangle((38, 38, w - 38, h - 38), outline=(146, 108, 62), width=3)

    f_title = load_font(64)
    f_sub = load_font(32)
    f_cap = load_font(26)

    title = "深渊生物图鉴"
    tb = draw.textbbox((0, 0), title, font=f_title)
    draw.text(((w - (tb[2] - tb[0])) // 2, 62), title, font=f_title, fill=(24, 44, 68))
    sub = "ABYSSAL BIOLUMINESCENCE ATLAS"
    sb = draw.textbbox((0, 0), sub, font=f_sub)
    draw.text(((w - (sb[2] - sb[0])) // 2, 146), sub, font=f_sub, fill=(138, 86, 46))
    draw.line((90, 198, w - 90, 198), fill=(36, 56, 78), width=3)

    # Dark navy plate frame inside poster
    draw.rounded_rectangle((80, 228, w - 80, 790), radius=14, fill=(16, 38, 62), outline=(156, 120, 68), width=5)

    # Draw 2 glowing scientific jellyfish illustrations
    for jx, jy, jr, c1, c2 in [
        (285, 415, 105, (64, 218, 240), (186, 250, 255)),
        (495, 520, 82, (236, 128, 186), (255, 214, 232)),
    ]:
        draw.pieslice((jx - jr, jy - jr, jx + jr, jy + int(jr * 0.7)), start=180, end=360, fill=c1, outline=c2, width=5)
        for k in range(-3, 4):
            pts = [(jx + k * (jr // 4) + int(12 * math.sin(s * 0.6 + k)), jy - 4 + s * 22) for s in range(11)]
            draw.line(pts, fill=c2, width=3)

    draw.text((100, 825), "FIG.1  发光海月水母  2,800m", font=f_cap, fill=(28, 46, 68))
    draw.text((100, 875), "FIG.2  深海热液珊瑚群落", font=f_cap, fill=(28, 46, 68))
    draw.text((100, 925), "ABYSS-04 RESEARCH ARCHIVE", font=f_cap, fill=(124, 82, 46))

    path = os.path.join(OUT_DIR, "specimen_poster.png")
    img.save(path)
    return path


def make_sub_stencil() -> str:
    """Canary-yellow & navy hull decal for mini-submersible: 探测潜艇 · NEMO-02."""
    w, h = 1200, 460
    img = Image.new("RGBA", (w, h), (242, 188, 28, 255))
    draw = ImageDraw.Draw(img)

    # Top & bottom white/navy racing stripes
    draw.rectangle((0, 0, w, 54), fill=(24, 38, 56))
    draw.rectangle((0, h - 54, w, h), fill=(244, 246, 248))
    draw.rectangle((0, h - 70, w, h - 54), fill=(24, 38, 56))

    # Diagonal hazard stripes on left end
    for i in range(-2, 7):
        x0 = 28 + i * 44
        poly = [(x0, 54), (x0 + 22, 54), (x0 - 44, h - 70), (x0 - 66, h - 70)]
        draw.polygon(poly, fill=(24, 34, 48))
    draw.rectangle((210, 54, w, h - 70), fill=(242, 188, 28))

    # Crisp dark navy stencil typography
    f_big = load_font(120)
    f_sm = load_font(48)
    draw.text((255, 102), "NEMO-02", font=f_big, fill=(18, 30, 46))
    draw.text((262, 256), "探测潜艇  |  MAX 4000M", font=f_sm, fill=(28, 46, 68))

    # Right rescue circle insignia
    cx, cy = 1040, 216
    draw.ellipse((cx - 82, cy - 82, cx + 82, cy + 82), fill=(246, 248, 250), outline=(22, 36, 54), width=8)
    draw.ellipse((cx - 48, cy - 48, cx + 48, cy + 48), fill=(232, 72, 42))
    draw.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(246, 248, 250))

    path = os.path.join(OUT_DIR, "sub_stencil.png")
    img.save(path)
    return path


def make_sub_cockpit_dash() -> str:
    """Warm-cyan miniature pilot dashboard inside the submarine acrylic nose."""
    w, h = 1000, 480
    img = Image.new("RGBA", (w, h), (12, 22, 34, 255))
    draw = ImageDraw.Draw(img)

    f_sm = load_font(34)
    f_num = load_font(50)
    draw.rounded_rectangle((16, 16, w - 16, h - 16), radius=18, outline=(72, 220, 240), width=5)

    # Left artificial horizon
    cx, cy, r = 210, 240, 140
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(18, 62, 92), outline=(255, 198, 72), width=6)
    draw.pieslice((cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6), start=0, end=180, fill=(36, 98, 128))
    draw.line((cx - r + 18, cy, cx + r - 18, cy), fill=(255, 212, 88), width=6)
    draw.text((130, 396), "姿态 PITCH", font=f_sm, fill=(255, 214, 108))

    # Center depth & heading display
    draw.rounded_rectangle((390, 66, 700, 232), radius=14, fill=(10, 42, 62), outline=(74, 240, 255), width=4)
    draw.text((418, 82), "DEPTH 深度", font=f_sm, fill=(112, 236, 252))
    draw.text((418, 134), "2,832 m", font=f_num, fill=(255, 218, 96))

    draw.rounded_rectangle((390, 260, 700, 412), radius=14, fill=(10, 42, 62), outline=(74, 240, 255), width=4)
    draw.text((418, 276), "BATTERY 电量", font=f_sm, fill=(112, 236, 252))
    draw.rounded_rectangle((418, 336, 666, 378), radius=8, fill=(24, 58, 76))
    draw.rounded_rectangle((418, 336, 636, 378), radius=8, fill=(92, 255, 178))

    # Right thruster & light status LEDs
    for idx, (lbl, col) in enumerate([("LIGHT", (255, 238, 140)), ("SONAR", (80, 245, 255)), ("ARMS", (255, 152, 72))]):
        yy = 94 + idx * 110
        draw.ellipse((748, yy, 804, yy + 56), fill=col, outline=(235, 248, 255), width=3)
        draw.text((824, yy + 8), lbl, font=f_sm, fill=col)

    path = os.path.join(OUT_DIR, "sub_cockpit_dash.png")
    img.save(path)
    return path


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    outputs = [
        make_station_badge(),
        make_sonar_console_main(),
        make_sonar_console_bio(),
        make_specimen_poster(),
        make_sub_stencil(),
        make_sub_cockpit_dash(),
    ]
    for p in outputs:
        print(f"Generated: {p}")


if __name__ == "__main__":
    main()
