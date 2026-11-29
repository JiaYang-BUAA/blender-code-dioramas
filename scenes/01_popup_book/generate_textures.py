"""Generate high-resolution PIL textures for Diorama #12: Open Pop-Up Antique Book (Round 2 Refined)."""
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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

FONT_SERIF = r"C:\Windows\Fonts\georgia.ttf"
FONT_SERIF_BOLD = r"C:\Windows\Fonts\georgiab.ttf"
FONT_SERIF_ITALIC = r"C:\Windows\Fonts\georgiai.ttf"
FONT_CN_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_SANS_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def make_parchment_base(w, h, seed=42, warm_shift=0):
    """Smooth fine-grained antique vellum paper with delicate warm edge aging."""
    rng = random.Random(seed)
    # Multi-scale smooth vellum clouds (finer & subtler than Round 1!)
    low_w, low_h = w // 24, h // 24
    low = Image.new("RGB", (low_w, low_h))
    px = low.load()
    for y in range(low_h):
        for x in range(low_w):
            v = rng.randint(-7, 7)
            nx = abs((x / max(1, low_w - 1)) * 2.0 - 1.0)
            ny = abs((y / max(1, low_h - 1)) * 2.0 - 1.0)
            edge = max(nx, ny) ** 2.8
            dark = int(edge * 38)
            r = max(0, min(255, 242 + warm_shift + v - dark))
            g = max(0, min(255, 226 + warm_shift // 2 + int(v * 0.9) - int(dark * 1.15)))
            b = max(0, min(255, 190 + int(v * 0.75) - int(dark * 1.38)))
            px[x, y] = (r, g, b)
    base = low.resize((w, h), Image.Resampling.BICUBIC)
    base = base.filter(ImageFilter.GaussianBlur(radius=3.5))

    # Fine delicate paper fibers & faint antique foxing
    draw = ImageDraw.Draw(base, "RGBA")
    for _ in range(int(w * h / 520)):
        x = rng.randint(0, w - 1)
        y = rng.randint(0, h - 1)
        length = rng.randint(6, 22)
        ang = rng.uniform(0, math.pi * 2)
        x2 = x + int(math.cos(ang) * length)
        y2 = y + int(math.sin(ang) * length)
        alpha = rng.randint(6, 16)
        col = (152, 124, 82, alpha) if rng.random() < 0.7 else (255, 249, 236, alpha)
        draw.line((x, y, x2, y2), fill=col, width=1)
    for _ in range(28):
        cx = rng.randint(60, w - 60)
        cy = rng.randint(60, h - 60)
        rad = rng.randint(12, 54)
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(176, 138, 86, rng.randint(5, 14)))
    return base


def draw_ornate_border(draw, w, h, margin=86, ink=(86, 56, 30), gold=(180, 134, 46), crimson=(144, 38, 34)):
    """Double antique illuminated-manuscript border with filigree corner medallions."""
    draw.rectangle((margin, margin, w - margin, h - margin), outline=ink, width=5)
    m2 = margin + 16
    draw.rectangle((m2, m2, w - m2, h - m2), outline=gold, width=4)
    m3 = margin + 30
    draw.rectangle((m3, m3, w - m3, h - m3), outline=ink, width=2)

    # Subtle filigree tick pattern along border rail
    for x in range(margin + 70, w - margin - 70, 56):
        draw.line((x, margin + 4, x, margin + 14), fill=gold, width=2)
        draw.line((x, h - margin - 14, x, h - margin - 4), fill=gold, width=2)
    for y in range(margin + 70, h - margin - 70, 56):
        draw.line((margin + 4, y, margin + 14, y), fill=gold, width=2)
        draw.line((w - margin - 14, y, w - margin - 4, y), fill=gold, width=2)

    corners = [
        (margin + 15, margin + 15),
        (w - margin - 15, margin + 15),
        (margin + 15, h - margin - 15),
        (w - margin - 15, h - margin - 15),
    ]
    for cx, cy in corners:
        r = 30
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(238, 222, 184), outline=ink, width=3)
        r2 = 18
        draw.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=crimson, outline=gold, width=2)
        draw.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=gold)

    mids = [
        (w // 2, margin + 9),
        (w // 2, h - margin - 9),
        (margin + 9, h // 2),
        (w - margin - 9, h // 2),
    ]
    for mx, my in mids:
        pts = [(mx, my - 18), (mx + 22, my), (mx, my + 18), (mx - 22, my)]
        draw.polygon(pts, fill=gold, outline=ink)


def draw_botanical_vignette(draw, cx, cy, scale=1.0):
    """Engraved antique botanical compass rose & oak-leaf wreath illustration."""
    ink = (72, 48, 24)
    green = (48, 86, 48)
    gold = (176, 130, 44)
    crimson = (146, 40, 34)

    r_out = int(192 * scale)
    r_mid = int(172 * scale)
    r_in = int(118 * scale)
    draw.ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), outline=ink, width=3)
    draw.ellipse((cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid), outline=gold, width=2)
    draw.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), outline=ink, width=2)

    # 16 engraved laurel/oak leaves circling the wreath band cleanly!
    for i in range(16):
        a = i * math.pi * 2.0 / 16.0
        tx = cx + math.cos(a) * (145 * scale)
        ty = cy + math.sin(a) * (145 * scale)
        tang = a + math.pi * 0.5
        llen = 28 * scale
        lwid = 11 * scale
        p0 = (tx - math.cos(tang) * llen, ty - math.sin(tang) * llen)
        p1 = (tx + math.cos(a) * lwid, ty + math.sin(a) * lwid)
        p2 = (tx + math.cos(tang) * llen, ty + math.sin(tang) * llen)
        p3 = (tx - math.cos(a) * lwid, ty - math.sin(a) * lwid)
        draw.polygon([p0, p1, p2, p3], fill=green if i % 2 == 0 else gold, outline=ink)

    # 8-point engraved cartographer's compass star inside wreath
    for i in range(8):
        a = i * math.pi / 4.0
        r_tip = (112 if i % 2 == 0 else 80) * scale
        a_l = a - 0.19
        a_r = a + 0.19
        p_tip = (cx + math.cos(a) * r_tip, cy + math.sin(a) * r_tip)
        p_l = (cx + math.cos(a_l) * 28 * scale, cy + math.sin(a_l) * 28 * scale)
        p_r = (cx + math.cos(a_r) * 28 * scale, cy + math.sin(a_r) * 28 * scale)
        draw.polygon([(cx, cy), p_l, p_tip], fill=ink if i % 2 == 0 else gold, outline=ink)
        draw.polygon([(cx, cy), p_tip, p_r], fill=(238, 220, 178), outline=ink)

    cr = int(26 * scale)
    draw.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=crimson, outline=gold, width=3)
    draw.ellipse((cx - int(9 * scale), cy - int(9 * scale), cx + int(9 * scale), cy + int(9 * scale)), fill=gold)


def draw_celestial_astrolabe(draw, cx, cy, scale=1.0):
    """Engraved antique celestial astrolabe, zodiac rings & lunar phases."""
    ink = (60, 42, 26)
    navy = (32, 52, 92)
    gold = (182, 136, 46)
    crimson = (146, 42, 36)

    radii = [222, 198, 162, 118, 66]
    for idx, rr in enumerate(radii):
        r = int(rr * scale)
        col = navy if idx in (0, 2) else (gold if idx == 1 else ink)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=4 if idx == 0 else 2)

    for i in range(72):
        a = i * math.pi * 2 / 72.0
        r0 = int((162 if i % 6 == 0 else 198) * scale)
        r1 = int(222 * scale)
        draw.line(
            (cx + int(math.cos(a) * r0), cy + int(math.sin(a) * r0),
             cx + int(math.cos(a) * r1), cy + int(math.sin(a) * r1)),
            fill=ink if i % 6 == 0 else gold, width=3 if i % 6 == 0 else 1
        )

    ec_cx = cx + int(22 * scale)
    ec_cy = cy - int(26 * scale)
    ec_r = int(124 * scale)
    draw.ellipse((ec_cx - ec_r, ec_cy - ec_r, ec_cx + ec_r, ec_cy + ec_r), outline=crimson, width=4)

    pts = []
    for i in range(16):
        a = i * math.pi / 8.0
        rr = int((56 if i % 2 == 0 else 24) * scale)
        pts.append((cx + int(math.cos(a) * rr), cy + int(math.sin(a) * rr)))
    draw.polygon(pts, fill=gold, outline=ink)
    draw.ellipse((cx - int(18 * scale), cy - int(18 * scale), cx + int(18 * scale), cy + int(18 * scale)),
                 fill=crimson, outline=ink, width=2)

    for dx, dy, phase in [(-242, -172, 0), (242, -172, 1), (-242, 172, 2), (242, 172, 3)]:
        mx = cx + int(dx * scale)
        my = cy + int(dy * scale)
        mr = int(24 * scale)
        draw.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=navy, outline=gold, width=2)
        if phase in (0, 2):
            draw.ellipse((mx - mr + 10, my - mr, mx + mr + 10, my + mr), fill=(238, 222, 184))
        elif phase == 1:
            draw.ellipse((mx - mr + 4, my - mr + 4, mx + mr - 4, my + mr - 4), fill=gold)


def draw_manuscript_text_block(draw, x, y, lines, font, fill=(62, 40, 22), line_h=45):
    cy = y
    for line in lines:
        draw.text((x, cy), line, font=font, fill=fill)
        cy += line_h


def generate_left_page():
    w, h = 2048, 2048
    img = make_parchment_base(w, h, seed=101, warm_shift=2)
    draw = ImageDraw.Draw(img, "RGBA")
    ink = (58, 38, 20)
    crimson = (142, 36, 30)
    gold = (176, 130, 44)

    draw_ornate_border(draw, w, h)

    f_title = load_font(FONT_SERIF_BOLD, 66)
    f_sub = load_font(FONT_SERIF_ITALIC, 40)
    f_body = load_font(FONT_SERIF, 33)
    f_drop = load_font(FONT_SERIF_BOLD, 148)

    draw.text((220, 155), "CODEX SYLVAE ET FOLIORUM", font=f_title, fill=crimson)
    draw.text((225, 236), "Capitulum IV — De Quercu Antiqua et Domo Ramorum", font=f_sub, fill=ink)
    draw.line((210, 296, w - 210, 296), fill=gold, width=4)

    # Left upper column + illuminated drop-cap
    draw.rectangle((210, 336, 400, 526), fill=crimson, outline=gold, width=6)
    draw.rectangle((224, 350, 386, 512), outline=(244, 224, 174), width=3)
    draw.text((250, 350), "Q", font=f_drop, fill=(246, 226, 154))

    upper_left = [
        "uercus magna ex paginis",
        "vetustis surgit, radicibus",
        "aureis chartam amplectens.",
        "Inter ramos casa lucet,",
    ]
    draw_manuscript_text_block(draw, 424, 344, upper_left, f_body, fill=ink, line_h=46)

    mid_left = [
        "Per rivum caeruleum in spina codicis",
        "pons ligneus funibus extenditur.",
        "Folia viva in aerem ascendunt,",
        "quasi aves papyraceae sub luna.",
        "Sub umbra frondium lector sedet,",
        "historias stellarum meditans.",
        "Hic verba antiqua radices agunt.",
    ]
    draw_manuscript_text_block(draw, 215, 560, mid_left, f_body, fill=ink, line_h=46)

    # Right upper column (authentic two-column medieval folio!)
    draw.line((1024, 335, 1024, 1025), fill=gold, width=2)
    upper_right = [
        "De Domo Inter Ramos:",
        "Gradus lignei circum truncum",
        "ascendunt usque ad solarium.",
        "Per fenestras vitreas lucerna",
        "aenea codices pictos illuminat.",
        "",
        "De Radicibus Aureis:",
        "Per marginem chartae radices",
        "serpunt et folium curvatum",
        "firmiter tenent. Muscus viridis",
        "et fungi rubri ripas ornant,",
        "ubi aqua lucida per spinam",
        "libri leniter susurrat.",
    ]
    draw_manuscript_text_block(draw, 1075, 344, upper_right, f_body, fill=ink, line_h=46)

    # Lower-front foreground area (highly visible in hero & close1!)
    draw.line((210, 1055, w - 210, 1055), fill=gold, width=3)
    draw.text((220, 1088), "FIGURA I. RADICES QUERCUS ET FLUMEN SPINAE", font=f_sub, fill=crimson)

    draw_botanical_vignette(draw, 545, 1495, scale=1.36)

    front_lines = [
        "De Ponto et Rivo Lucido:",
        "Aqua smaragdina ex medullis",
        "libri manat, lapides muscosos",
        "lavans usque ad marginem.",
        "Viator qui pontem transit",
        "inter silvam et turrim",
        "stellarum iter inveniet.",
        "",
        "~ Folium CXXVIII ~",
        "Scriptum sub lumine lunae",
        "Anno Mirabili M·DC·XLII",
    ]
    draw_manuscript_text_block(draw, 995, 1215, front_lines, f_body, fill=ink, line_h=52)

    path = os.path.join(TEX_DIR, "left_page_manuscript.png")
    img.save(path)
    print("Saved", path)


def generate_right_page():
    w, h = 2048, 2048
    img = make_parchment_base(w, h, seed=202, warm_shift=-2)
    draw = ImageDraw.Draw(img, "RGBA")
    ink = (56, 38, 20)
    crimson = (142, 36, 30)
    gold = (178, 134, 44)
    navy = (32, 52, 92)

    draw_ornate_border(draw, w, h)

    f_title = load_font(FONT_SERIF_BOLD, 64)
    f_sub = load_font(FONT_SERIF_ITALIC, 40)
    f_body = load_font(FONT_SERIF, 33)
    f_drop = load_font(FONT_SERIF_BOLD, 148)

    draw.text((220, 155), "LIBRIS OBSERVATORIUM CAELI", font=f_title, fill=navy)
    draw.text((225, 236), "Capitulum V — De Turri Stellarum et Sphaera Armillari", font=f_sub, fill=crimson)
    draw.line((210, 296, w - 210, 296), fill=gold, width=4)

    # Left upper column
    draw.rectangle((210, 336, 400, 526), fill=navy, outline=gold, width=6)
    draw.rectangle((224, 350, 386, 512), outline=(244, 224, 174), width=3)
    draw.text((256, 350), "S", font=f_drop, fill=(246, 226, 154))

    upper_left = [
        "phaera armillaris ex",
        "orichalco fulget ante",
        "portam bibliothecae.",
        "Per fenestras altas",
    ]
    draw_manuscript_text_block(draw, 424, 344, upper_left, f_body, fill=ink, line_h=46)

    mid_left = [
        "ordines codicum aureo lumine",
        "noctem quietam illustrant.",
        "Gradus lapidei circum turrim",
        "ascendunt ad speculum aereum.",
        "Hinc astronomi motus stellarum",
        "et planetarum observant,",
        "dum chartae volantes ascendunt.",
    ]
    draw_manuscript_text_block(draw, 215, 560, mid_left, f_body, fill=ink, line_h=46)

    # Right upper column (authentic two-column layout!)
    draw.line((1024, 335, 1024, 1000), fill=gold, width=2)
    upper_right = [
        "De Culmine Caeruleo:",
        "Tectum conicum ex tegulis",
        "nocturnis ad astra inclinatur,",
        "corona lunae aureae ornatum.",
        "Telescopium aereum per fenestram",
        "superiorem caelum scrutatur.",
        "",
        "Tabula Declinationum:",
        "Aries     +11° 30'   Stella I",
        "Taurus    +20° 15'   Stella II",
        "Orion     +07° 24'   Betelgeuse",
        "Lyra      +38° 47'   Vega Clara",
    ]
    draw_manuscript_text_block(draw, 1075, 344, upper_right, f_body, fill=ink, line_h=46)

    # Lower-front foreground area
    draw.line((210, 1020, w - 210, 1020), fill=gold, width=3)
    draw.text((220, 1054), "TABULA II. SPHAERA CAELESTIS ET MOTUS ASTRORUM", font=f_sub, fill=navy)

    draw_celestial_astrolabe(draw, 1345, 1465, scale=1.42)

    front_left = [
        "De Specula Astrorum:",
        "Orbes aenei inclinati",
        "cursum solis et lunae",
        "fideliter demonstrant.",
        "Sub tecto caeruleo",
        "telescopium aereum ad",
        "stellas boreales spectat.",
        "",
        "Latitudo: XLVIII° N",
        "Declinatio: XXIII° XXVII'",
        "~ Folium CXXIX ~",
    ]
    draw_manuscript_text_block(draw, 220, 1185, front_left, f_body, fill=ink, line_h=52)

    path = os.path.join(TEX_DIR, "right_page_manuscript.png")
    img.save(path)
    print("Saved", path)


def generate_floating_page():
    w, h = 1024, 1024
    img = make_parchment_base(w, h, seed=303, warm_shift=6)
    draw = ImageDraw.Draw(img, "RGBA")
    ink = (60, 40, 22)
    crimson = (142, 36, 30)
    gold = (178, 132, 44)
    navy = (34, 56, 94)

    draw.rectangle((48, 48, w - 48, h - 48), outline=ink, width=4)
    draw.rectangle((64, 64, w - 64, h - 64), outline=gold, width=2)

    f_hdr = load_font(FONT_SERIF_BOLD, 42)
    f_body = load_font(FONT_SERIF, 28)

    draw.text((115, 96), "FRAGMENTUM STELLARE", font=f_hdr, fill=crimson)
    draw.line((100, 158, w - 100, 158), fill=gold, width=3)

    lines = [
        "Folia ex codice antiquo vento",
        "nocturno levata ad astra volant.",
        "Quisque versus luce aurea micat",
        "inter ramos quercus et turrim.",
        "Legitur historia caeli in charta",
        "vetusta sub lumine lunae plenae.",
    ]
    draw_manuscript_text_block(draw, 110, 190, lines, f_body, fill=ink, line_h=44)
    draw_celestial_astrolabe(draw, w // 2, 710, scale=0.82)

    for sx, sy in [(200, 620), (820, 620), (200, 820), (820, 820)]:
        draw.ellipse((sx - 8, sy - 8, sx + 8, sy + 8), fill=navy, outline=gold, width=2)

    path = os.path.join(TEX_DIR, "floating_page_tex.png")
    img.save(path)
    print("Saved", path)


def generate_marbled_endpaper():
    w, h = 1024, 1024
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        ny = y / h * 6.0
        for x in range(w):
            nx = x / w * 6.0
            wx = nx + 0.85 * math.sin(ny * 1.7 + 0.6 * math.cos(nx * 2.1))
            wy = ny + 0.85 * math.cos(nx * 1.6 + 0.6 * math.sin(ny * 2.2))
            v = math.sin(wx * 3.2 + math.sin(wy * 2.5) * 1.4)
            v2 = math.cos(wy * 4.5 - math.sin(wx * 2.8) * 1.2)
            t = 0.5 + 0.5 * v
            r = int(12 + 24 * t)
            g = int(42 + 52 * t)
            b = int(38 + 34 * t)
            if abs(v2) > 0.90:
                k = (abs(v2) - 0.90) / 0.10
                r = int(r * (1 - k) + 204 * k)
                g = int(g * (1 - k) + 158 * k)
                b = int(b * (1 - k) + 64 * k)
            elif v < -0.68:
                k = (-0.68 - v) / 0.32
                r = int(r * (1 - k) + 84 * k)
                g = int(g * (1 - k) + 20 * k)
                b = int(b * (1 - k) + 28 * k)
            px[x, y] = (r, g, b)
    path = os.path.join(TEX_DIR, "marbled_endpaper.png")
    img.save(path)
    print("Saved", path)


def generate_page_edges():
    w, h = 1024, 512
    rng = random.Random(505)
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)
    y = 0
    while y < h:
        thickness = rng.randint(4, 10)
        shade = rng.randint(-22, 16)
        r = max(0, min(255, 224 + shade))
        g = max(0, min(255, 200 + shade))
        b = max(0, min(255, 156 + int(shade * 0.9)))
        draw.rectangle((0, y, w, min(h, y + thickness)), fill=(r, g, b))
        draw.line((0, y, w, y), fill=(max(0, r - 66), max(0, g - 66), max(0, b - 56)), width=1)
        if rng.random() < 0.28:
            draw.line((0, y + 1, w, y + 1), fill=(214, 176, 102), width=1)
        y += thickness
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    path = os.path.join(TEX_DIR, "page_edges_tex.png")
    img.save(path)
    print("Saved", path)


def generate_signboard_plaque():
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (28, 18, 12))
    draw = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(707)
    for y in range(0, h, 3):
        dv = int(6 * math.sin(y * 0.08)) + rng.randint(-3, 3)
        draw.line((0, y, w, y), fill=(34 + dv, 22 + dv // 2, 14 + dv // 3), width=3)

    gold = (234, 192, 96)
    gold_dim = (176, 134, 56)
    cream = (254, 242, 206)

    draw.rectangle((22, 22, w - 22, h - 22), outline=gold, width=8)
    draw.rectangle((42, 42, w - 42, h - 42), outline=gold_dim, width=3)
    for cx, cy in [(56, 56), (w - 56, 56), (56, h - 56), (w - 56, h - 56)]:
        draw.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=gold)

    cx_top, cy_top = w // 2, 84
    draw.ellipse((cx_top - 22, cy_top - 22, cx_top + 22, cy_top + 22), fill=gold)
    draw.ellipse((cx_top - 10, cy_top - 24, cx_top + 30, cy_top + 16), fill=(32, 20, 12))
    for dx in (-110, -70, 70, 110):
        draw.polygon([(cx_top + dx, cy_top - 10), (cx_top + dx + 8, cy_top),
                      (cx_top + dx, cy_top + 10), (cx_top + dx - 8, cy_top)], fill=gold)

    f_cn = load_font(FONT_CN_BOLD, 144)
    title_cn = "星页书馆"
    bbox = draw.textbbox((0, 0), title_cn, font=f_cn)
    tw = bbox[2] - bbox[0]
    tx = (w - tw) // 2 - bbox[0]
    ty = 124
    draw.text((tx + 4, ty + 5), title_cn, font=f_cn, fill=(8, 4, 2))
    draw.text((tx, ty), title_cn, font=f_cn, fill=cream)

    draw.line((130, 326, w - 130, 326), fill=gold, width=4)
    draw.polygon([(w // 2, 314), (w // 2 + 16, 326), (w // 2, 338), (w // 2 - 16, 326)], fill=gold)

    f_en = load_font(FONT_SANS_BOLD, 56)
    sub_en = "LIBRIS OBSERVATORY"
    bbox2 = draw.textbbox((0, 0), sub_en, font=f_en)
    sw = bbox2[2] - bbox2[0]
    sx = (w - sw) // 2 - bbox2[0]
    sy = 358
    draw.text((sx + 3, sy + 3), sub_en, font=f_en, fill=(8, 4, 2))
    draw.text((sx, sy), sub_en, font=f_en, fill=gold)

    path = os.path.join(TEX_DIR, "signboard_plaque.png")
    img.save(path)
    print("Saved", path)


if __name__ == "__main__":
    generate_left_page()
    generate_right_page()
    generate_floating_page()
    generate_marbled_endpaper()
    generate_page_edges()
    generate_signboard_plaque()
    print("All Round 2 PIL textures generated successfully.")
