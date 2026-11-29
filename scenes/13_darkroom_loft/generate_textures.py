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

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(TEX_DIR, exist_ok=True)

FONT_CN = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_CN_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_MONO = r"C:\Windows\Fonts\consolab.ttf"
FONT_MONO_REG = r"C:\Windows\Fonts\consola.ttf"
FONT_SANS = r"C:\Windows\Fonts\segoeuib.ttf"


def get_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.truetype(FONT_CN, size)


def lerp_color(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(len(c1)))


def draw_vertical_gradient(img, box, top_col, bot_col):
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(img)
    h = max(1, y1 - y0)
    for y in range(y0, y1):
        t = (y - y0) / float(h)
        draw.line([(x0, y), (x1, y)], fill=lerp_color(top_col, bot_col, t))


def draw_mountain_landscape(img, box, palette="twilight", seed=42):
    """Draw a rich stylized photographic mountain/lake twilight or B&W landscape inside box."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw = ImageDraw.Draw(img)

    if palette == "twilight":
        sky_top = (14, 24, 54)
        sky_mid = (52, 68, 118)
        sky_hor = (232, 134, 78)
        mtn1 = (38, 46, 78)
        mtn2 = (22, 29, 52)
        mtn3 = (12, 16, 30)
        snow = (242, 198, 165)
        water_top = (180, 108, 72)
        water_bot = (12, 22, 46)
        glow_col = (255, 206, 128)
    elif palette == "alpenglow":
        sky_top = (18, 32, 72)
        sky_mid = (76, 86, 136)
        sky_hor = (246, 152, 116)
        mtn1 = (78, 56, 84)
        mtn2 = (44, 34, 58)
        mtn3 = (20, 18, 34)
        snow = (255, 192, 168)
        water_top = (196, 118, 102)
        water_bot = (18, 24, 54)
        glow_col = (255, 214, 160)
    else:  # bw_mountain
        sky_top = (28, 28, 30)
        sky_mid = (84, 84, 88)
        sky_hor = (212, 210, 204)
        mtn1 = (118, 118, 122)
        mtn2 = (68, 68, 72)
        mtn3 = (26, 26, 28)
        snow = (238, 236, 230)
        water_top = (158, 156, 150)
        water_bot = (24, 24, 26)
        glow_col = (245, 244, 240)

    horizon = y0 + int(h * 0.62)
    # Sky gradient (2-stage)
    mid_y = y0 + int(h * 0.36)
    draw_vertical_gradient(img, (x0, y0, x1, mid_y), sky_top, sky_mid)
    draw_vertical_gradient(img, (x0, mid_y, x1, horizon), sky_mid, sky_hor)

    # Stars / subtle clouds
    for _ in range(45):
        sx = rng.randint(x0 + 4, x1 - 4)
        sy = rng.randint(y0 + 4, mid_y)
        r = rng.choice([1, 1, 2])
        draw.ellipse((sx - r, sy - r, sx + r, sy + r), fill=glow_col)

    # Setting sun / moon glow
    sun_x = x0 + int(w * 0.62)
    sun_y = horizon - int(h * 0.14)
    for r in range(int(w * 0.16), 4, -4):
        t = 1.0 - r / (w * 0.16)
        c = lerp_color(sky_hor, glow_col, t * 0.7)
        draw.ellipse((sun_x - r, sun_y - r, sun_x + r, sun_y + r), fill=c)

    # Mountain ridge helper
    def ridge(base_y, amp, freq, phase, col, snow_cap=False):
        pts = [(x0, horizon)]
        ridge_top = []
        for i in range(0, w + 4, 4):
            px = x0 + i
            nx = i / float(w)
            val = (
                math.sin(nx * freq + phase) * 0.52
                + math.sin(nx * freq * 2.3 + phase * 1.7) * 0.28
                + math.cos(nx * freq * 4.7 + phase * 0.6) * 0.14
            )
            py = int(base_y - abs(val) * amp)
            py = min(horizon, py)
            pts.append((px, py))
            ridge_top.append((px, py))
        pts.append((x1, horizon))
        draw.polygon(pts, fill=col)
        if snow_cap:
            # Smooth sunlit ridge rim glow along peaks
            rim_pts = list(ridge_top) + [(px, min(horizon, py + max(4, int(h * 0.025)))) for px, py in reversed(ridge_top)]
            draw.polygon(rim_pts, fill=lerp_color(col, snow, 0.55))

    ridge(horizon - int(h * 0.05), h * 0.38, 4.2, 0.8, mtn1, snow_cap=True)
    ridge(horizon - int(h * 0.02), h * 0.26, 5.8, 2.3, mtn2, snow_cap=False)
    ridge(horizon + int(h * 0.02), h * 0.16, 7.1, 4.1, mtn3, snow_cap=False)

    # Lake reflection
    draw_vertical_gradient(img, (x0, horizon, x1, y1), water_top, water_bot)
    # Horizontal ripples
    for ry in range(horizon + 4, y1 - 2, 5):
        t = (ry - horizon) / float(max(1, y1 - horizon))
        rw = int(w * (0.28 * (1.0 - t) + 0.06))
        cx = sun_x + rng.randint(-12, 12)
        c = lerp_color(glow_col, water_bot, t * 0.65)
        draw.line([(cx - rw, ry), (cx + rw, ry)], fill=c, width=2)

    # Foreground pine tree silhouettes on left & right banks
    for bank in range(2):
        bx_start = x0 if bank == 0 else x0 + int(w * 0.78)
        bx_end = x0 + int(w * 0.22) if bank == 0 else x1
        for tx in range(bx_start, bx_end, max(8, w // 38)):
            th = rng.randint(int(h * 0.12), int(h * 0.26))
            ty = y1 - rng.randint(0, int(h * 0.14))
            draw.polygon([(tx, ty - th), (tx - 9, ty), (tx + 9, ty)], fill=mtn3)

    # Cozy cabin warm pinpoint lights near right shore (for twilight)
    if palette == "twilight":
        cx = x0 + int(w * 0.28)
        cy = horizon + int(h * 0.02)
        draw.rectangle((cx - 10, cy - 10, cx + 10, cy), fill=(18, 16, 22))
        draw.polygon([(cx - 13, cy - 10), (cx, cy - 19), (cx + 13, cy - 10)], fill=(12, 12, 16))
        draw.rectangle((cx - 4, cy - 7, cx + 4, cy - 2), fill=(255, 200, 90))
        # Reflection streak
        for k in range(6):
            draw.line([(cx - 3, cy + 5 + k * 5), (cx + 3, cy + 5 + k * 5)], fill=(255, 175, 70), width=2)


def make_lightroom_screen():
    W, H = 1600, 960
    img = Image.new("RGB", (W, H), (22, 23, 27))
    draw = ImageDraw.Draw(img)

    f_title = get_font(FONT_CN, 22)
    f_tab = get_font(FONT_CN, 20)
    f_lbl = get_font(FONT_CN, 17)
    f_sm = get_font(FONT_MONO, 15)
    f_xs = get_font(FONT_MONO_REG, 13)

    # Top header bar
    draw.rectangle((0, 0, W, 56), fill=(30, 32, 38))
    draw.line([(0, 56), (W, 56)], fill=(48, 52, 60), width=2)
    # Brand badge
    draw.rounded_rectangle((18, 10, 62, 46), radius=6, fill=(24, 58, 96), outline=(72, 160, 240), width=2)
    draw.text((28, 15), "Lr", font=get_font(FONT_SANS, 22), fill=(120, 205, 255))
    draw.text((78, 15), "暗房与后期工作站  |  RAW 调色", font=f_title, fill=(228, 232, 240))

    tabs = ["图库", "修改照片", "胶片模拟", "打印输出"]
    tx = 1040
    for idx, t in enumerate(tabs):
        active = (idx == 1)
        col = (255, 186, 86) if active else (155, 162, 175)
        draw.text((tx, 16), t, font=f_tab, fill=col)
        if active:
            draw.rectangle((tx - 4, 51, tx + 86, 55), fill=(255, 176, 72))
        tx += 126

    # Left navigator & presets panel
    draw.rectangle((0, 58, 260, H - 150), fill=(28, 30, 35))
    draw.line([(260, 58), (260, H - 150)], fill=(46, 50, 58), width=2)
    draw.text((18, 72), "导航器  NAVIGATOR", font=f_lbl, fill=(195, 202, 214))
    draw_mountain_landscape(img, (18, 104, 242, 246), palette="twilight", seed=42)
    draw.rectangle((18, 104, 242, 246), outline=(80, 86, 98), width=2)

    draw.text((18, 268), "胶片预设  PRESETS", font=f_lbl, fill=(195, 202, 214))
    presets = [
        ("Kodak Portra 400 暖调", True),
        ("CineStill 800T 夜景", False),
        ("Ilford HP5 黑白高反差", False),
        ("Fuji Velvia 50 反转片", False),
        ("Tri-X 400 暗房银盐", False),
        ("暮光蓝金电影感 LUT", False),
    ]
    py = 304
    for name, sel in presets:
        if sel:
            draw.rounded_rectangle((12, py - 4, 248, py + 28), radius=5, fill=(58, 50, 38), outline=(232, 158, 64), width=1)
            draw.text((22, py), name, font=get_font(FONT_CN, 15), fill=(255, 210, 128))
        else:
            draw.text((22, py), name, font=get_font(FONT_CN_REG, 15), fill=(168, 174, 184))
        py += 40

    # Metadata block
    draw.line([(16, 570), (244, 570)], fill=(50, 54, 62), width=1)
    draw.text((18, 586), "拍摄参数  EXIF", font=f_lbl, fill=(195, 202, 214))
    exif_lines = [
        "NIKON Z8 + 50mm f/1.4",
        "1/250s  f/2.0  ISO 100",
        "RAW 14-bit  8256x5504",
        "WB: 5400K  Tint +6",
    ]
    ey = 620
    for line in exif_lines:
        draw.text((18, ey), line, font=f_xs, fill=(142, 152, 168))
        ey += 26

    # Main central photo canvas
    canvas_box = (290, 84, 1188, 760)
    draw.rectangle((276, 70, 1202, 774), fill=(15, 16, 19), outline=(54, 58, 66), width=2)
    draw_mountain_landscape(img, canvas_box, palette="twilight", seed=42)
    # Subtle rule-of-thirds crop grid overlay
    cx0, cy0, cx1, cy1 = canvas_box
    for k in [1, 2]:
        gx = cx0 + (cx1 - cx0) * k // 3
        gy = cy0 + (cy1 - cy0) * k // 3
        draw.line([(gx, cy0), (gx, cy1)], fill=(255, 255, 255), width=1)
        draw.line([(cx0, gy), (cx1, gy)], fill=(255, 255, 255), width=1)
    # Bottom canvas metadata strip
    draw.text((294, 782), "DSC_4821.NEF  (100%)   |   AgX 电影色彩空间   |   暖金高光 / 暮蓝阴影", font=get_font(FONT_CN_REG, 15), fill=(170, 178, 190))

    # Right Develop panel (Histogram + Sliders + Color Grading)
    rx0 = 1220
    draw.rectangle((rx0, 58, W, H - 150), fill=(28, 30, 35))
    draw.line([(rx0, 58), (rx0, H - 150)], fill=(46, 50, 58), width=2)
    draw.text((rx0 + 18, 72), "直方图  HISTOGRAM", font=f_lbl, fill=(210, 216, 226))

    # Histogram box
    hx0, hy0, hx1, hy1 = rx0 + 18, 102, W - 18, 224
    draw.rectangle((hx0, hy0, hx1, hy1), fill=(18, 20, 24), outline=(56, 60, 68), width=1)
    hw = hx1 - hx0
    hh = hy1 - hy0
    # Draw overlapping RGB curves
    for col, mu1, s1, mu2, s2 in [
        ((235, 76, 72), 0.34, 0.14, 0.72, 0.12),
        ((72, 205, 118), 0.44, 0.16, 0.64, 0.15),
        ((76, 154, 245), 0.25, 0.13, 0.56, 0.16),
    ]:
        pts = [(hx0, hy1)]
        for i in range(0, hw, 3):
            u = i / float(hw)
            v = math.exp(-((u - mu1) ** 2) / (2 * s1 * s1)) * 0.78 + math.exp(-((u - mu2) ** 2) / (2 * s2 * s2)) * 0.62
            pts.append((hx0 + i, int(hy1 - min(0.94, v) * hh)))
        pts.append((hx1, hy1))
        draw.line(pts[1:-1], fill=col, width=3)
        # semi-filled vertical ticks
        for px, py in pts[1:-1:2]:
            draw.line([(px, py), (px, hy1)], fill=tuple(c // 2 for c in col), width=1)

    draw.text((hx0 + 4, hy1 + 8), "ISO 100    50 mm    f/2.0    1/250 s", font=f_sm, fill=(162, 170, 184))

    # Basic sliders
    draw.text((rx0 + 18, 264), "基本调节  BASIC", font=f_lbl, fill=(228, 232, 240))
    sliders = [
        ("色温 Temp", 0.68, "+5400K", (82, 148, 240), (248, 186, 72)),
        ("曝光 Exposure", 0.58, "+0.45", (70, 76, 88), (236, 236, 240)),
        ("对比度 Contrast", 0.64, "+24", (70, 76, 88), (236, 236, 240)),
        ("高光 Highlights", 0.36, "-38", (70, 76, 88), (236, 236, 240)),
        ("阴影 Shadows", 0.72, "+46", (70, 76, 88), (236, 236, 240)),
        ("鲜艳度 Vibrance", 0.62, "+18", (90, 96, 110), (242, 148, 68)),
        ("胶片颗粒 Grain", 0.42, "+22", (70, 76, 88), (220, 210, 190)),
    ]
    sy = 298
    for label, frac, val_str, c_left, c_right in sliders:
        draw.text((rx0 + 18, sy), label, font=get_font(FONT_CN_REG, 15), fill=(188, 194, 206))
        draw.text((W - 86, sy), val_str, font=f_xs, fill=(235, 198, 128))
        bx0, bx1, by = rx0 + 18, W - 22, sy + 28
        # Gradient track
        steps = 24
        for s in range(steps):
            t0, t1 = s / steps, (s + 1) / steps
            sx0 = int(bx0 + (bx1 - bx0) * t0)
            sx1 = int(bx0 + (bx1 - bx0) * t1)
            draw.rectangle((sx0, by - 3, sx1, by + 3), fill=lerp_color(c_left, c_right, t0))
        kx = int(bx0 + (bx1 - bx0) * frac)
        draw.ellipse((kx - 7, by - 7, kx + 7, by + 7), fill=(246, 246, 250), outline=(255, 178, 72), width=2)
        sy += 48

    # Color Grading 3 wheels
    draw.text((rx0 + 18, 646), "色彩分级  COLOR GRADING", font=f_lbl, fill=(228, 232, 240))
    wheel_cols = [(72, 134, 235), (244, 186, 110), (248, 142, 74)]
    wheel_names = ["阴影", "中间调", "高光"]
    for idx in range(3):
        cx = rx0 + 72 + idx * 114
        cy = 724
        r = 38
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(36, 39, 46), outline=wheel_cols[idx], width=3)
        draw.line([(cx - r + 6, cy), (cx + r - 6, cy)], fill=(65, 70, 80), width=1)
        draw.line([(cx, cy - r + 6), (cx, cy + r - 6)], fill=(65, 70, 80), width=1)
        dx = -10 if idx == 0 else (12 if idx == 2 else 6)
        dy = 8 if idx == 0 else -10
        draw.ellipse((cx + dx - 6, cy + dy - 6, cx + dx + 6, cy + dy + 6), fill=wheel_cols[idx], outline=(255, 255, 255), width=2)
        draw.text((cx - 18, cy + r + 8), wheel_names[idx], font=get_font(FONT_CN_REG, 14), fill=(176, 182, 194))

    # Bottom filmstrip
    draw.rectangle((0, H - 148, W, H), fill=(20, 22, 26))
    draw.line([(0, H - 148), (W, H - 148)], fill=(54, 58, 66), width=2)
    palettes = ["bw_mountain", "alpenglow", "twilight", "bw_mountain", "alpenglow", "twilight", "bw_mountain"]
    for i, pal in enumerate(palettes):
        fx0 = 24 + i * 222
        fx1 = fx0 + 202
        fy0, fy1 = H - 134, H - 20
        is_sel = (i == 2)
        draw_mountain_landscape(img, (fx0 + 4, fy0 + 4, fx1 - 4, fy1 - 4), palette=pal, seed=10 + i * 7)
        draw.rectangle(
            (fx0, fy0, fx1, fy1),
            outline=(255, 180, 68) if is_sel else (66, 70, 78),
            width=4 if is_sel else 2,
        )

    out_path = os.path.join(TEX_DIR, "screen_lightroom.png")
    img.save(out_path)
    return out_path


def make_code_3d_screen():
    W, H = 760, 1280
    img = Image.new("RGB", (W, H), (18, 21, 28))
    draw = ImageDraw.Draw(img)

    f_hdr = get_font(FONT_CN, 22)
    f_mono = get_font(FONT_MONO, 17)
    f_sm = get_font(FONT_MONO_REG, 15)

    # Top title bar
    draw.rectangle((0, 0, W, 52), fill=(26, 30, 40))
    draw.ellipse((18, 18, 32, 32), fill=(238, 92, 86))
    draw.ellipse((42, 18, 56, 32), fill=(244, 188, 64))
    draw.ellipse((66, 18, 80, 32), fill=(86, 206, 108))
    draw.text((104, 12), "film_halide_sim.py  —  光学与胶片渲染监测", font=f_hdr, fill=(214, 224, 240))

    # Upper Half: 3D Optical Wireframe / Lens Element Viewport
    vx0, vy0, vx1, vy1 = 22, 68, W - 22, 570
    draw.rectangle((vx0, vy0, vx1, vy1), fill=(12, 16, 24), outline=(56, 72, 96), width=2)

    # Perspective wireframe grid
    cx, cy = (vx0 + vx1) // 2, vy0 + 280
    for gx in range(-6, 7):
        x_top = cx + gx * 48
        x_bot = cx + gx * 92
        draw.line([(x_top, vy0 + 290), (x_bot, vy1 - 16)], fill=(28, 46, 68), width=1)
    for gy in range(0, 7):
        yy = vy0 + 290 + int((gy / 6.0) ** 1.45 * (vy1 - 16 - (vy0 + 290)))
        draw.line([(vx0 + 18, yy), (vx1 - 18, yy)], fill=(28, 46, 68), width=1)

    # Optical lens rings (wireframe 3D coaxial lens elements in cyan & warm amber)
    lens_cx, lens_cy = cx, vy0 + 215
    for idx, (ox, rx, ry, col) in enumerate([
        (-180, 46, 118, (64, 198, 255)),
        (-110, 40, 102, (82, 214, 255)),
        (-40, 34, 86, (255, 178, 72)),
        (35, 38, 96, (255, 194, 92)),
        (115, 44, 110, (82, 214, 255)),
        (185, 32, 82, (112, 232, 184)),
    ]):
        draw.ellipse((lens_cx + ox - rx, lens_cy - ry, lens_cx + ox + rx, lens_cy + ry), outline=col, width=3)
        draw.ellipse((lens_cx + ox - rx // 2, lens_cy - ry // 2, lens_cx + ox + rx // 2, lens_cy + ry // 2), outline=tuple(c // 2 for c in col), width=1)

    # Tracing optical rays through lens stack
    for dy_in, col in [(-90, (255, 168, 64)), (-45, (255, 206, 98)), (0, (96, 224, 255)), (45, (255, 206, 98)), (90, (255, 168, 64))]:
        pts = [
            (vx0 + 24, lens_cy + dy_in),
            (lens_cx - 180, lens_cy + dy_in),
            (lens_cx - 40, lens_cy + int(dy_in * 0.58)),
            (lens_cx + 115, lens_cy + int(dy_in * 0.35)),
            (vx1 - 36, lens_cy),
        ]
        draw.line(pts, fill=col, width=2)

    # HUD overlay telemetry
    draw.text((vx0 + 18, vy0 + 14), "OPTICAL WIREFRAME  |  50mm f/1.4 APO", font=f_mono, fill=(104, 216, 255))
    draw.text((vx0 + 18, vy0 + 40), "MTF50: 94.6 lp/mm   CA: 0.012mm", font=f_sm, fill=(255, 198, 108))
    draw.text((vx1 - 196, vy0 + 14), "FPS: 120.0", font=f_mono, fill=(116, 232, 146))
    draw.text((vx1 - 196, vy0 + 40), "RTX 5070Ti: 54C", font=f_sm, fill=(168, 184, 204))

    # Lower Half: Code Editor
    cx0, cy0, cx1, cy1 = 22, 592, W - 22, 1086
    draw.rectangle((cx0, cy0, cx1, cy1), fill=(20, 23, 31), outline=(48, 54, 68), width=2)
    draw.rectangle((cx0, cy0, cx0 + 54, cy1), fill=(25, 28, 38))

    code_lines = [
        ("01", [("import ", (206, 132, 245)), ("numpy ", (118, 214, 255)), ("as ", (206, 132, 245)), ("np", (226, 232, 242))]),
        ("02", [("from ", (206, 132, 245)), ("halide ", (118, 214, 255)), ("import ", (206, 132, 245)), ("AgXCurve, Halation", (255, 202, 108))]),
        ("03", []),
        ("04", [("def ", (206, 132, 245)), ("develop_negative", (108, 194, 255)), ("(raw_img, iso=", (220, 226, 238)), ("400", (248, 168, 96)), ("):", (220, 226, 238))]),
        ("05", [("    # Silver halide density curve (D-76 1+1)", (110, 124, 148))]),
        ("06", [("    gamma = ", (220, 226, 238)), ("0.68 ", (248, 168, 96)), ("if ", (206, 132, 245)), ("iso <= ", (220, 226, 238)), ("400 ", (248, 168, 96)), ("else ", (206, 132, 245)), ("0.78", (248, 168, 96))]),
        ("07", [("    log_e = np.log10(np.clip(raw_img, ", (220, 226, 238)), ("1e-4", (248, 168, 96)), (", ", (220, 226, 238)), ("16.0", (248, 168, 96)), ("))", (220, 226, 238))]),
        ("08", [("    density = ", (220, 226, 238)), ("AgXCurve", (255, 202, 108)), ("(toe=", (220, 226, 238)), ("0.14", (248, 168, 96)), (", shoulder=", (220, 226, 238)), ("2.85", (248, 168, 96)), (")(log_e)", (220, 226, 238))]),
        ("09", [("    grain = np.random.normal(", (220, 226, 238)), ("0.0", (248, 168, 96)), (", ", (220, 226, 238)), ("0.018", (248, 168, 96)), (", raw_img.shape)", (220, 226, 238))]),
        ("10", [("    halation = ", (220, 226, 238)), ("Halation", (255, 202, 108)), ("(radius=", (220, 226, 238)), ("14.0", (248, 168, 96)), (", tint=", (220, 226, 238)), ("'crimson'", (138, 224, 132)), (")", (220, 226, 238))]),
        ("11", [("    return ", (206, 132, 245)), ("halation.apply(density * gamma + grain)", (220, 226, 238))]),
        ("12", []),
        ("13", [("if ", (206, 132, 245)), ("__name__ == ", (220, 226, 238)), ("'__main__'", (138, 224, 132)), (":", (220, 226, 238))]),
        ("14", [("    print(", (108, 194, 255)), ("'>> Render Pipeline Ready [OPTIX]'", (138, 224, 132)), (")", (108, 194, 255))]),
    ]

    ly = cy0 + 18
    for ln, tokens in code_lines:
        draw.text((cx0 + 14, ly), ln, font=f_sm, fill=(92, 102, 122))
        tx = cx0 + 70
        for txt, col in tokens:
            draw.text((tx, ly), txt, font=f_mono, fill=col)
            bbox = draw.textbbox((0, 0), txt, font=f_mono)
            tx += (bbox[2] - bbox[0])
        ly += 32

    # Terminal pane at bottom
    ty0 = 1104
    draw.rectangle((22, ty0, W - 22, H - 22), fill=(14, 16, 22), outline=(48, 54, 68), width=2)
    draw.text((38, ty0 + 12), "TERMINAL  |  PS D:\\Studio\\ColorLab>", font=f_sm, fill=(255, 186, 86))
    draw.text((38, ty0 + 44), "[OK] Loaded 36 frames from Roll #042 (Kodak Tri-X 400)", font=f_sm, fill=(116, 232, 146))
    draw.text((38, ty0 + 74), "[OK] Exported 16-bit TIFF + ICC Profile  |  0.42s", font=f_sm, fill=(116, 232, 146))
    draw.text((38, ty0 + 104), ">> Ready for darkroom enlarger calibration _", font=f_sm, fill=(118, 210, 255))

    out_path = os.path.join(TEX_DIR, "screen_code_3d.png")
    img.save(out_path)
    return out_path


def make_darkroom_prints():
    """Create 6 high-contrast B&W and sepia darkroom photographic prints with clean white borders."""
    paths = []

    # 1. Dramatic B&W misty mountain peaks
    img = Image.new("RGB", (512, 640), (242, 238, 230))
    draw_mountain_landscape(img, (34, 38, 478, 566), palette="bw_mountain", seed=101)
    p1 = os.path.join(TEX_DIR, "print_bw_01.png")
    img.save(p1)
    paths.append(p1)

    # 2. Rainy night street alley with glowing streetlamp & lone umbrella silhouette
    img = Image.new("RGB", (512, 640), (242, 238, 230))
    draw = ImageDraw.Draw(img)
    bx0, by0, bx1, by1 = 34, 38, 478, 566
    draw_vertical_gradient(img, (bx0, by0, bx1, by1), (20, 20, 22), (46, 46, 48))
    # Perspective alley buildings
    draw.polygon([(bx0, by0), (bx0 + 150, by0 + 150), (bx0 + 150, by0 + 370), (bx0, by1)], fill=(14, 14, 16))
    draw.polygon([(bx1, by0), (bx1 - 150, by0 + 150), (bx1 - 150, by0 + 370), (bx1, by1)], fill=(18, 18, 20))
    # Glowing misty streetlamp halo
    lx, ly = (bx0 + bx1) // 2 + 24, by0 + 175
    for r in range(95, 4, -5):
        v = int(28 + (1.0 - r / 95.0) * 215)
        draw.ellipse((lx - r, ly - r, lx + r, ly + r), fill=(v, v, v))
    draw.line([(lx, ly), (lx, by0 + 380)], fill=(12, 12, 14), width=5)
    # Wet street reflections
    for ry in range(by0 + 375, by1 - 6, 8):
        t = (ry - (by0 + 375)) / 150.0
        v = int(210 * (1.0 - t * 0.65))
        draw.line([(lx - 26, ry), (lx + 26, ry)], fill=(v, v, v), width=3)
    # Silhouette person with umbrella
    px, py = (bx0 + bx1) // 2 - 22, by0 + 395
    draw.chord((px - 36, py - 92, px + 36, py - 42), 180, 360, fill=(10, 10, 12))
    draw.rectangle((px - 11, py - 62, px + 11, py + 12), fill=(10, 10, 12))
    draw.line([(px - 5, py + 12), (px - 10, py + 48)], fill=(10, 10, 12), width=5)
    draw.line([(px + 5, py + 12), (px + 10, py + 48)], fill=(10, 10, 12), width=5)
    p2 = os.path.join(TEX_DIR, "print_bw_02.png")
    img.save(p2)
    paths.append(p2)

    # 3. Sepia geometric spiral architecture
    img = Image.new("RGB", (512, 640), (240, 232, 218))
    draw = ImageDraw.Draw(img)
    draw.rectangle((bx0, by0, bx1, by1), fill=(36, 28, 22))
    cx, cy = (bx0 + bx1) // 2, (by0 + by1) // 2
    for i in range(16, 0, -1):
        r = i * 18
        ang_off = i * 0.32
        ox = int(math.cos(ang_off) * (16 - i) * 3)
        oy = int(math.sin(ang_off) * (16 - i) * 3)
        shade = int(42 + (16 - i) * 12)
        col = (min(255, shade + 24), min(255, shade + 6), max(0, shade - 14))
        draw.ellipse((cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r), fill=col, outline=(28, 20, 15), width=4)
    p3 = os.path.join(TEX_DIR, "print_bw_03.png")
    img.save(p3)
    paths.append(p3)

    # 4. B&W Coastal Lighthouse & Dramatic Sea
    img = Image.new("RGB", (512, 640), (242, 238, 230))
    draw = ImageDraw.Draw(img)
    hor = by0 + 340
    draw_vertical_gradient(img, (bx0, by0, bx1, hor), (32, 32, 34), (192, 192, 190))
    draw_vertical_gradient(img, (bx0, hor, bx1, by1), (86, 86, 88), (22, 22, 24))
    # Rocky cliff
    draw.polygon([(bx0, by1), (bx0, hor + 12), (bx0 + 185, hor - 10), (bx0 + 245, hor + 48), (bx0 + 270, by1)], fill=(20, 20, 22))
    # Lighthouse tower
    lx = bx0 + 150
    draw.polygon([(lx - 18, hor - 8), (lx - 11, hor - 155), (lx + 11, hor - 155), (lx + 18, hor - 8)], fill=(232, 232, 228))
    draw.rectangle((lx - 15, hor - 172, lx + 15, hor - 152), fill=(26, 26, 28))
    draw.polygon([(lx - 18, hor - 172), (lx, hor - 196), (lx + 18, hor - 172)], fill=(18, 18, 20))
    # Beam of light
    draw.polygon([(lx + 12, hor - 162), (bx1, hor - 240), (bx1, hor - 110)], fill=(224, 224, 220))
    # Ocean wave foam streaks
    for yw in range(hor + 14, by1 - 8, 12):
        draw.line([(bx0 + 230, yw), (bx1 - 12, yw)], fill=(195, 195, 192), width=2)
    p4 = os.path.join(TEX_DIR, "print_bw_04.png")
    img.save(p4)
    paths.append(p4)

    # 5. B&W Suspension Bridge & Reflection
    img = Image.new("RGB", (512, 640), (242, 238, 230))
    draw = ImageDraw.Draw(img)
    hor = by0 + 320
    draw_vertical_gradient(img, (bx0, by0, bx1, hor), (44, 44, 46), (222, 220, 216))
    draw_vertical_gradient(img, (bx0, hor, bx1, by1), (168, 166, 162), (30, 30, 32))
    # Bridge towers
    for tx in [bx0 + 135, bx1 - 135]:
        draw.rectangle((tx - 10, by0 + 96, tx + 10, hor + 10), fill=(24, 24, 26))
        draw.rectangle((tx - 10, hor + 10, tx + 10, by1 - 50), fill=(72, 72, 74))
    draw.rectangle((bx0, hor - 24, bx1, hor - 12), fill=(20, 20, 22))
    # Suspension catenary cables
    pts_c = []
    for x in range(bx0, bx1 + 1, 8):
        dx = (x - (bx0 + bx1) / 2.0) / 110.0
        cy_val = int(hor - 34 - 165 * (dx * dx))
        cy_val = max(by0 + 105, cy_val)
        pts_c.append((x, cy_val))
        if x % 16 == 0:
            draw.line([(x, cy_val), (x, hor - 20)], fill=(40, 40, 42), width=1)
    draw.line(pts_c, fill=(18, 18, 20), width=4)
    p5 = os.path.join(TEX_DIR, "print_bw_05.png")
    img.save(p5)
    paths.append(p5)

    # 6. Horizontal B&W Portrait / Window Silhouette
    img = Image.new("RGB", (640, 512), (242, 238, 230))
    draw = ImageDraw.Draw(img)
    hx0, hy0, hx1, hy1 = 38, 34, 602, 460
    draw_vertical_gradient(img, (hx0, hy0, hx1, hy1), (22, 22, 24), (62, 62, 64))
    # Sunlit diagonal window panes
    draw.polygon([(hx0 + 90, hy0 + 40), (hx0 + 340, hy0 + 40), (hx0 + 450, hy1 - 30), (hx0 + 190, hy1 - 30)], fill=(224, 222, 216))
    draw.line([(hx0 + 215, hy0 + 40), (hx0 + 320, hy1 - 30)], fill=(28, 28, 30), width=12)
    draw.line([(hx0 + 135, (hy0 + hy1) // 2), (hx0 + 410, (hy0 + hy1) // 2)], fill=(28, 28, 30), width=12)
    # Cyclist / figure silhouette on bright background
    draw.ellipse((hx0 + 275, hy0 + 180, hx0 + 335, hy0 + 240), fill=(18, 18, 20))
    draw.polygon([(hx0 + 260, hy1 - 30), (hx0 + 282, hy0 + 245), (hx0 + 332, hy0 + 245), (hx0 + 360, hy1 - 30)], fill=(18, 18, 20))
    p6 = os.path.join(TEX_DIR, "print_bw_06.png")
    img.save(p6)
    paths.append(p6)

    return paths


def make_film_negative_strip():
    W, H = 256, 1024
    img = Image.new("RGBA", (W, H), (72, 42, 24, 225))
    draw = ImageDraw.Draw(img)
    f_edge = get_font(FONT_MONO, 12)

    # Clear transparent sprocket holes on left & right borders
    for y in range(18, H - 18, 36):
        draw.rounded_rectangle((10, y, 32, y + 20), radius=4, fill=(0, 0, 0, 0))
        draw.rounded_rectangle((W - 32, y, W - 10, y + 20), radius=4, fill=(0, 0, 0, 0))

    # 5 inverted negative frames
    for idx in range(5):
        fy0 = 24 + idx * 198
        fy1 = fy0 + 174
        fx0, fx1 = 44, W - 44
        # Semi-translucent dark-amber negative base
        draw.rectangle((fx0, fy0, fx1, fy1), fill=(44, 26, 16, 210), outline=(120, 74, 42, 240), width=2)
        # Inverted high-contrast scene (bright highlights -> dark, shadows -> pale amber)
        draw.rectangle((fx0 + 6, fy0 + 6, fx1 - 6, fy0 + 92), fill=(26, 14, 10, 235))
        draw.polygon(
            [(fx0 + 6, fy0 + 92), (fx0 + 54, fy0 + 38 + idx * 6), (fx0 + 114, fy0 + 64), (fx1 - 6, fy0 + 28), (fx1 - 6, fy1 - 6), (fx0 + 6, fy1 - 6)],
            fill=(164, 118, 78, 180),
        )
        draw.ellipse((fx0 + 40 + idx * 16, fy0 + 22, fx0 + 68 + idx * 16, fy0 + 50), fill=(18, 10, 8, 240))
        # Edge frame numbers
        draw.text((48, fy0 - 16), f"KODAK 400TX   {14 + idx}A", font=f_edge, fill=(235, 178, 92, 245))

    out_path = os.path.join(TEX_DIR, "film_negative_strip.png")
    img.save(out_path)
    return out_path


def make_gallery_prints():
    paths = []
    # Gallery 1: Warm golden-hour twilight street / tram glow
    img = Image.new("RGB", (768, 960), (246, 242, 235))
    draw = ImageDraw.Draw(img)
    bx0, by0, bx1, by1 = 54, 54, 714, 868
    draw_vertical_gradient(img, (bx0, by0, bx1, by0 + 480), (20, 32, 68), (236, 134, 74))
    draw_vertical_gradient(img, (bx0, by0 + 480, bx1, by1), (62, 46, 56), (22, 20, 28))
    # Flanking warm-lit city buildings
    draw.polygon([(bx0, by0 + 60), (bx0 + 220, by0 + 240), (bx0 + 220, by0 + 540), (bx0, by1)], fill=(28, 26, 38))
    draw.polygon([(bx1, by0 + 40), (bx1 - 210, by0 + 230), (bx1 - 210, by0 + 540), (bx1, by1)], fill=(32, 28, 42))
    # Glowing amber windows
    for wy in range(by0 + 260, by0 + 500, 44):
        draw.rectangle((bx0 + 46, wy, bx0 + 82, wy + 24), fill=(255, 198, 96))
        draw.rectangle((bx0 + 114, wy + 12, bx0 + 144, wy + 34), fill=(255, 176, 78))
        draw.rectangle((bx1 - 92, wy, bx1 - 54, wy + 24), fill=(255, 192, 88))
    # Sun orb down the street canyon
    sx, sy = (bx0 + bx1) // 2, by0 + 420
    for r in range(74, 6, -6):
        c = lerp_color((236, 134, 74), (255, 244, 196), 1.0 - r / 74.0)
        draw.ellipse((sx - r, sy - r, sx + r, sy + r), fill=c)
    # Streetcar silhouette + headlights
    draw.rounded_rectangle((sx - 56, sy + 18, sx + 56, sy + 160), radius=10, fill=(24, 24, 34))
    draw.rectangle((sx - 44, sy + 36, sx + 44, sy + 88), fill=(255, 208, 114))
    draw.ellipse((sx - 42, sy + 116, sx - 20, sy + 138), fill=(255, 248, 210))
    draw.ellipse((sx + 20, sy + 116, sx + 42, sy + 138), fill=(255, 248, 210))
    # Tram tracks
    draw.line([(sx - 28, sy + 160), (bx0 + 140, by1)], fill=(215, 152, 92), width=4)
    draw.line([(sx + 28, sy + 160), (bx1 - 140, by1)], fill=(215, 152, 92), width=4)
    g1 = os.path.join(TEX_DIR, "gallery_01.png")
    img.save(g1)
    paths.append(g1)

    # Gallery 2: Horizontal Alpenglow Mountains
    img = Image.new("RGB", (960, 768), (246, 242, 235))
    draw_mountain_landscape(img, (54, 54, 906, 686), palette="alpenglow", seed=77)
    g2 = os.path.join(TEX_DIR, "gallery_02.png")
    img.save(g2)
    paths.append(g2)

    # Gallery 3: Minimalist Architectural Geometry (warm sandstone & deep shadow)
    img = Image.new("RGB", (768, 960), (246, 242, 235))
    draw = ImageDraw.Draw(img)
    bx0, by0, bx1, by1 = 54, 54, 714, 868
    draw_vertical_gradient(img, (bx0, by0, bx1, by1), (42, 72, 116), (112, 154, 196))
    # Terracotta brutalist sunlit block
    draw.polygon([(bx0 + 80, by1), (bx0 + 80, by0 + 180), (bx0 + 440, by0 + 270), (bx0 + 440, by1)], fill=(216, 146, 98))
    draw.polygon([(bx0 + 440, by1), (bx0 + 440, by0 + 270), (bx1 - 50, by0 + 360), (bx1 - 50, by1)], fill=(96, 56, 42))
    # Geometric arch cutout
    draw.pieslice((bx0 + 160, by0 + 420, bx0 + 360, by0 + 620), 180, 360, fill=(32, 34, 48))
    draw.rectangle((bx0 + 160, by0 + 520, bx0 + 360, by1), fill=(32, 34, 48))
    g3 = os.path.join(TEX_DIR, "gallery_03.png")
    img.save(g3)
    paths.append(g3)

    # Gallery 4: Square Sunset Road & Cyclist
    img = Image.new("RGB", (768, 768), (246, 242, 235))
    draw = ImageDraw.Draw(img)
    sx0, sy0, sx1, sy1 = 52, 52, 716, 716
    hor = sy0 + 360
    draw_vertical_gradient(img, (sx0, sy0, sx1, hor), (32, 36, 78), (244, 138, 76))
    draw_vertical_gradient(img, (sx0, hor, sx1, sy1), (78, 52, 48), (28, 22, 26))
    # Big amber sun
    draw.ellipse((sx0 + 240, hor - 120, sx0 + 424, hor + 64), fill=(255, 206, 112))
    # Perspective road
    draw.polygon([(sx0 + 300, hor), (sx0 + 364, hor), (sx1 - 60, sy1), (sx0 + 60, sy1)], fill=(30, 28, 34))
    draw.line([(sx0 + 332, hor + 10), (sx0 + 332, sy1 - 10)], fill=(242, 186, 86), width=5)
    # Cyclist silhouette
    cx, cy = sx0 + 332, hor + 95
    draw.ellipse((cx - 38, cy, cx - 8, cy + 30), outline=(14, 12, 16), width=4)
    draw.ellipse((cx + 8, cy, cx + 38, cy + 30), outline=(14, 12, 16), width=4)
    draw.line([(cx - 22, cy + 15), (cx, cy - 16), (cx + 22, cy + 15)], fill=(14, 12, 16), width=4)
    draw.ellipse((cx - 6, cy - 38, cx + 10, cy - 22), fill=(14, 12, 16))
    g4 = os.path.join(TEX_DIR, "gallery_04.png")
    img.save(g4)
    paths.append(g4)

    return paths


def make_vinyl_covers():
    paths = []
    specs = [
        ("vinyl_01.png", (24, 34, 52), (232, 116, 62), (244, 226, 188), "MIDNIGHT", "EXPOSURE"),
        ("vinyl_02.png", (184, 72, 48), (244, 188, 78), (28, 30, 38), "ANALOG", "SESSIONS"),
        ("vinyl_03.png", (28, 74, 78), (238, 164, 78), (246, 238, 220), "NOCTURNE", "35MM LP"),
    ]
    f_big = get_font(FONT_SANS, 56)
    f_sub = get_font(FONT_MONO, 26)
    for fname, bg, acc1, acc2, t1, t2 in specs:
        img = Image.new("RGB", (512, 512), bg)
        draw = ImageDraw.Draw(img)
        if "01" in fname:
            # Bold Bauhaus circles & stripes
            draw.ellipse((86, 130, 426, 470), fill=acc1)
            draw.pieslice((126, 170, 386, 430), 210, 30, fill=acc2)
            draw.rectangle((42, 340, 470, 360), fill=bg)
        elif "02" in fname:
            # Concentric modernist arcs
            for r, col in [(220, acc1), (170, bg), (125, acc2), (76, acc1)]:
                draw.ellipse((256 - r, 290 - r, 256 + r, 290 + r), fill=col)
        else:
            # Retro sunset waves
            draw.ellipse((116, 150, 396, 430), fill=acc1)
            for y in range(280, 440, 24):
                draw.rectangle((80, y, 432, y + 10), fill=bg)
        draw.text((38, 28), t1, font=f_big, fill=acc2)
        draw.text((40, 94), t2, font=f_sub, fill=acc1 if "02" not in fname else (246, 234, 212))
        p = os.path.join(TEX_DIR, fname)
        img.save(p)
        paths.append(p)
    return paths


def make_woven_rug():
    W, H = 1024, 1536
    cream = (228, 214, 192)
    terra = (176, 82, 54)
    navy = (34, 48, 72)
    ochre = (206, 152, 68)
    charcoal = (44, 42, 46)

    img = Image.new("RGB", (W, H), cream)
    draw = ImageDraw.Draw(img)

    # Outer navy & terracotta border frames
    draw.rectangle((26, 26, W - 26, H - 26), outline=navy, width=28)
    draw.rectangle((66, 66, W - 66, H - 66), outline=terra, width=18)
    draw.rectangle((96, 96, W - 96, H - 96), outline=ochre, width=8)

    # Repeating Kilim horizontal bands and geometric diamonds
    cy_list = [280, 560, 768, 976, 1256]
    # Top and bottom chevron bands
    for by in [160, H - 180]:
        draw.rectangle((112, by - 36, W - 112, by + 36), fill=navy)
        for x in range(124, W - 136, 64):
            draw.polygon([(x, by + 26), (x + 32, by - 26), (x + 64, by + 26)], fill=ochre)
            draw.polygon([(x + 14, by + 26), (x + 32, by - 4), (x + 50, by + 26)], fill=terra)

    # Central Kilim stepped medallions
    for idx, cy in enumerate([440, 768, 1096]):
        cx = W // 2
        rx = 260 if idx == 1 else 210
        ry = 148 if idx == 1 else 120
        draw.polygon([(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)], fill=terra)
        draw.polygon([(cx, cy - int(ry * 0.72)), (cx + int(rx * 0.72), cy), (cx, cy + int(ry * 0.72)), (cx - int(rx * 0.72), cy)], fill=cream)
        draw.polygon([(cx, cy - int(ry * 0.48)), (cx + int(rx * 0.48), cy), (cx, cy + int(ry * 0.48)), (cx - int(rx * 0.48), cy)], fill=navy)
        draw.polygon([(cx, cy - int(ry * 0.24)), (cx + int(rx * 0.24), cy), (cx, cy + int(ry * 0.24)), (cx - int(rx * 0.24), cy)], fill=ochre)
        # Flanking side triangles
        for side in [-1, 1]:
            sx = cx + side * 340
            draw.polygon([(sx, cy - 60), (sx + side * 46, cy), (sx, cy + 60), (sx - side * 46, cy)], fill=navy)
            draw.polygon([(sx, cy - 26), (sx + side * 20, cy), (sx, cy + 26), (sx - side * 20, cy)], fill=ochre)

    # Geometric divider bars
    for by in [268, 600, 936, 1268]:
        draw.rectangle((112, by - 10, W - 112, by + 10), fill=charcoal)
        for x in range(132, W - 132, 48):
            draw.rectangle((x, by - 5, x + 22, by + 5), fill=cream)

    # Subtle horizontal woven wool grain
    rng = random.Random(99)
    px = img.load()
    for y in range(0, H, 2):
        delta = rng.randint(-12, 12)
        for x in range(0, W, 2):
            r, g, b = px[x, y]
            px[x, y] = (max(0, min(255, r + delta)), max(0, min(255, g + delta)), max(0, min(255, b + delta)))

    out_path = os.path.join(TEX_DIR, "woven_rug.png")
    img.save(out_path)
    return out_path


def make_dry_cabinet_lcd():
    W, H = 512, 160
    img = Image.new("RGB", (W, H), (8, 12, 18))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((6, 6, W - 6, H - 6), radius=10, fill=(10, 16, 24), outline=(42, 74, 102), width=3)

    f_big = get_font(FONT_MONO, 72)
    f_med = get_font(FONT_MONO, 40)
    f_cn = get_font(FONT_CN, 22)

    draw.text((28, 22), "45%", font=f_big, fill=(76, 224, 255))
    draw.text((178, 56), "RH", font=f_med, fill=(68, 186, 232))
    draw.line([(260, 22), (260, H - 22)], fill=(38, 62, 84), width=2)
    draw.text((284, 26), "22.5°C", font=f_med, fill=(255, 198, 92))
    draw.text((284, 90), "电子防潮  AUTO", font=f_cn, fill=(112, 232, 164))
    draw.text((32, 108), "HUMIDITY CONTROL", font=get_font(FONT_MONO_REG, 16), fill=(116, 154, 182))

    out_path = os.path.join(TEX_DIR, "dry_cabinet_lcd.png")
    img.save(out_path)
    return out_path


def make_darkroom_timer():
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (20, 22, 24))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((14, 14, W - 14, H - 14), radius=18, fill=(26, 28, 30), outline=(72, 76, 82), width=4)

    cx, cy = W // 2, H // 2 + 12
    R = 192
    draw.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(12, 14, 16), outline=(92, 196, 118), width=4)

    phos = (146, 255, 152)
    f_num = get_font(FONT_MONO, 26)
    for i in range(60):
        ang = math.radians(i * 6 - 90)
        r_out = R - 10
        r_in = R - (24 if i % 5 == 0 else 16)
        draw.line(
            [(cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in), (cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out)],
            fill=phos,
            width=4 if i % 5 == 0 else 2,
        )
        if i % 5 == 0:
            val = 60 if i == 0 else i
            rt = R - 46
            tx = cx + math.cos(ang) * rt - 14
            ty = cy + math.sin(ang) * rt - 13
            draw.text((tx, ty), f"{val:02d}", font=f_num, fill=phos)

    # Luminous timer hands
    ang_m = math.radians(18 * 6 - 90)
    ang_s = math.radians(42 * 6 - 90)
    draw.line([(cx, cy), (cx + math.cos(ang_m) * 110, cy + math.sin(ang_m) * 110)], fill=(230, 255, 220), width=10)
    draw.line([(cx, cy), (cx + math.cos(ang_s) * 150, cy + math.sin(ang_s) * 150)], fill=(255, 92, 72), width=5)
    draw.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(210, 215, 220))

    draw.text((138, 28), "暗房定时  GRALAB 300", font=get_font(FONT_CN, 22), fill=(198, 228, 200))

    out_path = os.path.join(TEX_DIR, "darkroom_timer.png")
    img.save(out_path)
    return out_path


def make_chemical_labels():
    paths = []
    specs = [
        ("label_dev.png", (236, 224, 198), (186, 48, 36), "D-76", "显影液  DEVELOPER", "1+1  20°C  9m30s"),
        ("label_stop.png", (236, 226, 202), (204, 134, 34), "STOP", "停显液  INDICATOR", "1.5%  20°C  60s"),
        ("label_fix.png", (234, 228, 212), (42, 78, 128), "FIXER", "定影液  RAPID FIX", "1+4  20°C  5m00s"),
    ]
    for fname, bg, band, code, cn_sub, specs_txt in specs:
        img = Image.new("RGB", (512, 320), bg)
        draw = ImageDraw.Draw(img)
        draw.rectangle((14, 14, 498, 306), outline=(42, 38, 34), width=5)
        draw.rectangle((18, 18, 494, 118), fill=band)
        draw.text((42, 28), code, font=get_font(FONT_SANS, 68), fill=(250, 246, 238))
        draw.text((42, 146), cn_sub, font=get_font(FONT_CN, 34), fill=(32, 28, 24))
        draw.line([(42, 208), (470, 208)], fill=(120, 112, 102), width=3)
        draw.text((42, 228), specs_txt, font=get_font(FONT_MONO, 28), fill=(62, 56, 50))
        p = os.path.join(TEX_DIR, fname)
        img.save(p)
        paths.append(p)
    return paths


if __name__ == "__main__":
    created = []
    created.append(make_lightroom_screen())
    created.append(make_code_3d_screen())
    created.extend(make_darkroom_prints())
    created.append(make_film_negative_strip())
    created.extend(make_gallery_prints())
    created.extend(make_vinyl_covers())
    created.append(make_woven_rug())
    created.append(make_dry_cabinet_lcd())
    created.append(make_darkroom_timer())
    created.extend(make_chemical_labels())
    print(f"Generated {len(created)} textures in {TEX_DIR}:")
    for p in created:
        print(" -", os.path.basename(p))
