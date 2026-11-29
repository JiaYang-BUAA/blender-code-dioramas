"""Winter Props & Botanical Magic for Diorama #7: Snow Onsen Ryokan.
Includes:
- Floating wooden sake tray (木托盘 + 清酒壶 + 2 陶瓷杯) on hot-spring surface
- Wooden bath bucket (木桶 + 铜箍 + 木勺) & folded towel resting on flat poolside boulder
- Bamboo Shishi-Odoshi (惊鹿 / 竹筒流水) pouring glistening clear arc into mossy stone Tsukubai basin
- Traditional snow-capped Yukimi-dōrō stone lantern (雪见石灯笼) with glowing candle firebox + path lantern
- Split-bamboo privacy fence (建仁寺垣) with snow rail & hemp ties
- Snow-laden emerald bamboo grove (挂雪青竹林) bending under snow
- Sculpted snow-dusted crimson winter maple (雪中红枫) arching over pool + compact snow-capped garden pine (庭院黑松)
- ~210 delicate frozen falling snowflakes suspended across the midnight sky
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

from terrain_pool import ensure_collection, link_obj, terrain_height, pool_sdf, WATER_Z


def _add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, rot_x=0.0, rot_y=0.0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    mat = (
        Matrix.Translation((cx, cy, cz))
        @ Matrix.Rotation(rot_z, 4, "Z")
        @ Matrix.Rotation(rot_y, 4, "Y")
        @ Matrix.Rotation(rot_x, 4, "X")
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    for v in ret["verts"]:
        v.co = mat @ v.co


def _add_cyl(bm, p0, p1, r0, r1=None, segs=10, cap_ends=True):
    if r1 is None:
        r1 = r0
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    if dv.length < 1e-5:
        return
    z_ax = dv.normalized()
    up = Vector((0, 0, 1)) if abs(z_ax.z) < 0.95 else Vector((1, 0, 0))
    x_ax = up.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    ring0, ring1 = [], []
    for i in range(segs):
        a = (i / segs) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        ring0.append(bm.verts.new(v0 + (x_ax * ca + y_ax * sa) * r0))
        ring1.append(bm.verts.new(v1 + (x_ax * ca + y_ax * sa) * r1))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((ring0[i], ring0[inext], ring1[inext], ring1[i]))
    if cap_ends:
        bm.faces.new(list(reversed(ring0)))
        bm.faces.new(ring1)


def _add_lathe(bm, center, profile_rz, segs=18):
    """Revolve list of (r, z) points around vertical axis through center."""
    cx, cy, cz = center
    rings = []
    for r, z in profile_rz:
        ring = []
        for i in range(segs):
            a = (i / segs) * math.tau
            ring.append(bm.verts.new((cx + math.cos(a) * r, cy + math.sin(a) * r, cz + z)))
        rings.append(ring)
    for ir in range(len(rings) - 1):
        for i in range(segs):
            inext = (i + 1) % segs
            bm.faces.new((rings[ir][i], rings[ir][inext], rings[ir + 1][inext], rings[ir + 1][i]))
    if profile_rz[0][0] > 1e-4:
        bm.faces.new(list(reversed(rings[0])))
    if profile_rz[-1][0] > 1e-4:
        bm.faces.new(rings[-1])


def _build_floating_sake_tray(col, mats):
    """Wooden floating sake tray (浮木酒盘 + 清酒壶 + 2 陶瓷杯) floating cleanly on the hot-spring surface."""
    tx, ty = -1.62, -2.28
    tz = WATER_Z + 0.008
    yaw = math.radians(24.0)
    rot = Matrix.Rotation(yaw, 4, "Z")

    def to_w(lx, ly, lz):
        p = rot @ Vector((lx, ly, lz))
        return (tx + p.x, ty + p.y, tz + p.z)

    # Slatted Hinoki cypress floating tray with raised side rails
    bm_wood = bmesh.new()
    # Base slatted planks
    for i in range(5):
        ly = -0.125 + i * 0.0625
        p = to_w(0, ly, 0.008)
        _add_box(bm_wood, p[0], p[1], p[2], 0.42, 0.056, 0.022, rot_z=yaw)
    # Raised perimeter frame rails
    for lx in (-0.205, 0.205):
        p = to_w(lx, 0, 0.026)
        _add_box(bm_wood, p[0], p[1], p[2], 0.022, 0.315, 0.036, rot_z=yaw)
    for ly in (-0.152, 0.152):
        p = to_w(0, ly, 0.026)
        _add_box(bm_wood, p[0], p[1], p[2], 0.432, 0.022, 0.036, rot_z=yaw)
    link_obj(col, "Floating_Sake_Tray", bm_wood, mat=mats["hinoki_wood"], smooth=False)

    # Glazed indigo ceramic Tokkuri sake flask (德利)
    bm_flask = bmesh.new()
    fp = to_w(-0.075, 0.015, 0.019)
    profile_tokkuri = [
        (0.036, 0.000), (0.048, 0.025), (0.056, 0.068), (0.052, 0.108),
        (0.028, 0.140), (0.019, 0.165), (0.021, 0.190), (0.028, 0.208),
        (0.022, 0.208), (0.015, 0.185),
    ]
    _add_lathe(bm_flask, fp, profile_tokkuri, segs=20)
    link_obj(col, "Floating_Sake_Tokkuri", bm_flask, mat=mats["ceramic_indigo"], smooth=True)

    # Decorative crimson cord tie around Tokkuri neck
    bm_tie = bmesh.new()
    _add_cyl(bm_tie, (fp[0], fp[1], fp[2] + 0.152), (fp[0], fp[1], fp[2] + 0.166), 0.023, 0.023, segs=14)
    link_obj(col, "Floating_Sake_Ribbon", bm_tie, mat=mats["crimson_lacquer"], smooth=True)

    # Two delicate cream ceramic Ochoko sake cups (猪口) + golden sake inside!
    bm_cups = bmesh.new()
    bm_sake = bmesh.new()
    for lx, ly in [(0.075, -0.052), (0.105, 0.058)]:
        cp = to_w(lx, ly, 0.019)
        profile_cup = [
            (0.022, 0.000), (0.026, 0.012), (0.036, 0.044),
            (0.038, 0.052), (0.033, 0.052), (0.028, 0.022), (0.016, 0.014),
        ]
        _add_lathe(bm_cups, cp, profile_cup, segs=16)
        _add_cyl(bm_sake, (cp[0], cp[1], cp[2] + 0.038), (cp[0], cp[1], cp[2] + 0.042), 0.031, 0.031, segs=14)
    link_obj(col, "Floating_Sake_Cups", bm_cups, mat=mats["ceramic_cream"], smooth=True)
    link_obj(col, "Floating_Sake_Liquid", bm_sake, mat=mats["sake_liquid"], smooth=True)


def _build_bath_bucket_and_towel(col, mats, flat_rock_xyz):
    """Wooden coopered bath bucket (木桶 + 铜箍), wooden ladle & folded white towel on flat poolside rock."""
    rx, ry, rz = flat_rock_xyz

    # 1. Hinoki wooden stave bath bucket (at offset -0.14, 0.05 on flat boulder)
    bx, by, bz = rx - 0.14, ry + 0.05, rz - 0.006
    bm_bkt = bmesh.new()
    profile_bucket = [
        (0.132, 0.000), (0.148, 0.165), (0.134, 0.165), (0.120, 0.022), (0.001, 0.022)
    ]
    _add_lathe(bm_bkt, (bx, by, bz), profile_bucket, segs=22)

    # Long-handled wooden ladle (木勺) resting diagonally across the bucket rim!
    lx0, ly0, lz0 = bx - 0.04, by + 0.02, bz + 0.155
    _add_cyl(bm_bkt, (lx0, ly0, lz0 - 0.03), (lx0, ly0, lz0 + 0.035), 0.048, 0.052, segs=14)
    _add_cyl(bm_bkt, (lx0 + 0.04, ly0 - 0.02, lz0 + 0.015), (lx0 + 0.30, ly0 - 0.14, lz0 + 0.068), 0.011, 0.010, segs=8)
    link_obj(col, "Poolside_Bath_Bucket", bm_bkt, mat=mats["hinoki_wood"], smooth=True)

    # Gleaming twin copper hoops around bath bucket + glistening warm water inside bucket
    bm_hoop = bmesh.new()
    for hz, hr in [(0.042, 0.138), (0.124, 0.146)]:
        _add_cyl(bm_hoop, (bx, by, bz + hz), (bx, by, bz + hz + 0.014), hr, hr + 0.001, segs=22, cap_ends=False)
    link_obj(col, "Poolside_Bucket_Hoops", bm_hoop, mat=mats["copper"], smooth=True)

    bm_bw = bmesh.new()
    _add_cyl(bm_bw, (bx, by, bz + 0.115), (bx, by, bz + 0.125), 0.126, 0.126, segs=18)
    link_obj(col, "Poolside_Bucket_Water", bm_bw, mat=mats["onsen_water"], smooth=True)

    # 2. Neatly folded soft cream onsen towel sitting beside bucket on the flat rock
    tx, ty, tz = rx + 0.18, ry - 0.08, rz - 0.004
    yaw_t = math.radians(-26.0)
    rot_t = Matrix.Rotation(yaw_t, 4, "Z")
    bm_twl = bmesh.new()
    for layer in range(2):
        ret = bmesh.ops.create_icosphere(bm_twl, subdivisions=3, radius=1.0)
        for v in ret["verts"]:
            p = v.co
            sx = math.copysign(abs(p.x) ** 0.65, p.x) * 0.135
            sy = math.copysign(abs(p.y) ** 0.65, p.y) * 0.095
            sz = p.z * 0.022
            q = rot_t @ Vector((sx, sy, sz))
            v.co = q + Vector((tx, ty, tz + 0.020 + layer * 0.034))
    link_obj(col, "Poolside_Folded_Towel", bm_twl, mat=mats["towel_cream"], smooth=True)

    # Flush woven indigo stripe nested cleanly inside top fold contour (zero overhang!)
    bm_st = bmesh.new()
    p_st = rot_t @ Vector((0.055, 0.0, 0.0))
    _add_box(bm_st, tx + p_st.x, ty + p_st.y, tz + 0.074, 0.024, 0.142, 0.004, rot_z=yaw_t)
    link_obj(col, "Poolside_Towel_Stripe", bm_st, mat=mats["zabuton_indigo"], smooth=False)


def _build_shishi_odoshi(col, mats):
    """Bamboo Shishi-Odoshi (惊鹿 / 竹筒流水) pouring a glistening clear stream into a mossy stone basin!"""
    # Nestled cleanly at the northwest cove of the hot spring: (-3.45, -0.78)
    # Oriented facing southeast (+X, -Y) straight into the steaming pool!
    bx, by = -3.42, -0.82
    base_z = WATER_Z - 0.12
    yaw = math.radians(-38.0)
    rot = Matrix.Rotation(yaw, 4, "Z")

    def to_w(lx, ly, lz):
        p = rot @ Vector((lx, ly, lz))
        return Vector((bx + p.x, by + p.y, base_z + lz))

    # 1. Mossy Hollowed Granite Stone Tsukubai Basin (蹲踞)
    bm_stone = bmesh.new()
    basin_c = to_w(0.18, 0.0, 0.0)
    profile_basin = [
        (0.30, 0.00), (0.36, 0.12), (0.37, 0.34), (0.32, 0.42),
        (0.24, 0.42), (0.21, 0.24), (0.01, 0.22),
    ]
    _add_lathe(bm_stone, basin_c, profile_basin, segs=18)

    # Dark striker stone (敲石) underneath back end of tilting bamboo arm
    strike_p = to_w(-0.34, 0.0, 0.16)
    ret = bmesh.ops.create_icosphere(bm_stone, subdivisions=2, radius=1.0)
    for v in ret["verts"]:
        v.co = Vector((v.co.x * 0.14, v.co.y * 0.12, v.co.z * 0.10)) + strike_p
    link_obj(col, "ShishiOdoshi_Stone_Basin", bm_stone, mat=mats["granite"], smooth=True)

    # Shimmering water disc inside the stone basin
    bm_bw = bmesh.new()
    _add_cyl(bm_bw, basin_c + Vector((0, 0, 0.34)), basin_c + Vector((0, 0, 0.365)), 0.23, 0.23, segs=18)
    link_obj(col, "ShishiOdoshi_Basin_Water", bm_bw, mat=mats["onsen_water"], smooth=True)

    # 2. Emerald Green Bamboo Water Spout + Twin Pivoting Supports + Tilting Beveled Clapper Tube
    bm_bam = bmesh.new()
    bm_rope = bmesh.new()

    # Vertical feed pipe (立竹)
    p_feed_b = to_w(-0.46, 0.0, -0.05)
    p_feed_t = to_w(-0.46, 0.0, 0.96)
    _add_cyl(bm_bam, p_feed_b, p_feed_t, 0.044, 0.042, segs=12)
    # Nodal rings on vertical feed pipe
    for nz in (0.26, 0.58, 0.88):
        _add_cyl(bm_bam, to_w(-0.46, 0, nz), to_w(-0.46, 0, nz + 0.022), 0.049, 0.049, segs=12)

    # Horizontal spout bamboo tube pouring forward toward the tilting tube!
    p_sp0 = to_w(-0.48, 0.0, 0.84)
    p_sp1 = to_w(-0.02, 0.0, 0.78)
    _add_cyl(bm_bam, p_sp0, p_sp1, 0.030, 0.027, segs=12)
    # Hemp twine lashing at T-joint
    _add_cyl(bm_rope, to_w(-0.46, 0, 0.79), to_w(-0.46, 0, 0.89), 0.050, 0.050, segs=12)

    # Twin vertical bamboo pivot support posts
    for sy in (-0.11, 0.11):
        _add_cyl(bm_bam, to_w(-0.14, sy, -0.04), to_w(-0.14, sy, 0.56), 0.026, 0.024, segs=10)
    # Horizontal bamboo pivot axle pin
    _add_cyl(bm_bam, to_w(-0.14, -0.14, 0.48), to_w(-0.14, 0.14, 0.48), 0.011, 0.011, segs=8)

    # Pivoting beveled bamboo clapper tube (惊鹿竹筒) tilted slightly downward ready to pour into basin!
    p_cl_back = to_w(-0.38, 0.0, 0.36)
    p_cl_front = to_w(0.14, 0.0, 0.56)
    _add_cyl(bm_bam, p_cl_back, p_cl_front, 0.036, 0.035, segs=12)
    # Hemp ties near pivot
    _add_cyl(bm_rope, to_w(-0.14, -0.11, 0.44), to_w(-0.14, -0.11, 0.52), 0.030, 0.030, segs=8)
    _add_cyl(bm_rope, to_w(-0.14,  0.11, 0.44), to_w(-0.14,  0.11, 0.52), 0.030, 0.030, segs=8)

    link_obj(col, "ShishiOdoshi_Bamboo", bm_bam, mat=mats["bamboo_green"], smooth=True)
    link_obj(col, "ShishiOdoshi_HempTies", bm_rope, mat=mats["hemp_rope"], smooth=True)

    # 3. Glistening Clear Parabolic Water Streams (Spout -> Clapper -> Stone Basin -> Pool overflow!)
    bm_stream = bmesh.new()

    def add_water_arc(p_start, p_end, arch_drop, r_start, r_end, steps=14):
        pts = []
        for k in range(steps + 1):
            t = k / steps
            p = p_start.lerp(p_end, t)
            # Smooth gravity parabola
            p.z += arch_drop * (t - t * t) * 4.0
            pts.append(p)
        for k in range(steps):
            ra = r_start + (r_end - r_start) * (k / steps)
            rb = r_start + (r_end - r_start) * ((k + 1) / steps)
            _add_cyl(bm_stream, pts[k], pts[k + 1], ra, rb, segs=10, cap_ends=(k == 0 or k == steps - 1))

    # Primary stream: Spout tip -> Straight into stone basin water (curving cleanly past clapper mouth!)
    p_arc1_s = p_sp1
    p_arc1_e = basin_c + Vector((0.0, 0.0, 0.35))
    add_water_arc(p_arc1_s, p_arc1_e, arch_drop=0.075, r_start=0.017, r_end=0.014, steps=16)

    # Secondary gentle overflow cascade: Stone Basin rim -> Hot spring pool water!
    p_arc2_s = to_w(0.46, 0.0, 0.37)
    p_arc2_e = to_w(0.76, 0.0, 0.11)
    add_water_arc(p_arc2_s, p_arc2_e, arch_drop=0.045, r_start=0.020, r_end=0.016, steps=12)
    link_obj(col, "ShishiOdoshi_Water_Stream", bm_stream, mat=mats["water_stream"], smooth=True)

    # Delicate aerated splash foam rings where streams hit water!
    bm_foam = bmesh.new()
    for fcenter, r_in, r_out in [(p_arc1_e + Vector((0, 0, 0.012)), 0.025, 0.075),
                                 (Vector((p_arc2_e.x, p_arc2_e.y, WATER_Z + 0.012)), 0.045, 0.135)]:
        segs = 18
        ri_v, ro_v = [], []
        for i in range(segs):
            a = (i / segs) * math.tau
            ri_v.append(bm_foam.verts.new(fcenter + Vector((math.cos(a) * r_in, math.sin(a) * r_in, 0.0))))
            ro_v.append(bm_foam.verts.new(fcenter + Vector((math.cos(a) * r_out, math.sin(a) * r_out, 0.0))))
        for i in range(segs):
            inext = (i + 1) % segs
            bm_foam.faces.new((ri_v[i], ro_v[i], ro_v[inext], ri_v[inext]))
    link_obj(col, "ShishiOdoshi_Splash_Foam", bm_foam, mat=mats["water_foam"], smooth=True)


def _build_stone_lantern(col, mats, name, loc, scale=1.0, yukimi=True):
    """Traditional Japanese Stone Lantern (Yukimi-dōrō snow-viewing lantern / Kasuga lantern)
    with carved open firebox, glowing candle core, and sculpted white snow umbrella cap!
    """
    lx, ly = loc
    gz = terrain_height(lx, ly)
    s = scale
    bm_st = bmesh.new()
    bm_sn = bmesh.new()
    bm_fl = bmesh.new()

    if yukimi:
        # 1. Curved tripod stone legs (三脚雪见灯笼) rooted cleanly into snow
        for k in range(3):
            a = (k / 3.0) * math.tau + 0.35
            p_foot = Vector((lx + math.cos(a) * 0.28 * s, ly + math.sin(a) * 0.28 * s, gz - 0.08))
            p_knee = Vector((lx + math.cos(a) * 0.21 * s, ly + math.sin(a) * 0.21 * s, gz + 0.24 * s))
            p_top = Vector((lx + math.cos(a) * 0.10 * s, ly + math.sin(a) * 0.10 * s, gz + 0.44 * s))
            _add_cyl(bm_st, p_foot, p_knee, 0.062 * s, 0.056 * s, segs=8)
            _add_cyl(bm_st, p_knee, p_top, 0.056 * s, 0.068 * s, segs=8)
        plat_z = gz + 0.44 * s
    else:
        # Classic single-column Kasuga garden lantern pedestal
        _add_lathe(bm_st, (lx, ly, gz - 0.08), [
            (0.24 * s, 0.0), (0.21 * s, 0.12 * s), (0.11 * s, 0.18 * s),
            (0.095 * s, 0.48 * s), (0.14 * s, 0.54 * s),
        ], segs=6)
        plat_z = gz + 0.46 * s

    # 2. Hexagonal Lotus Middle Platform (中台)
    _add_lathe(bm_st, (lx, ly, plat_z), [
        (0.14 * s, 0.0), (0.26 * s, 0.07 * s), (0.28 * s, 0.12 * s), (0.24 * s, 0.14 * s),
    ], segs=6)

    # 3. Carved Open Hexagonal Firebox (火袋 — 6 crisp corner mullions so warm candle light floods out!)
    fb_z0 = plat_z + 0.14 * s
    fb_h = 0.26 * s
    fb_r = 0.175 * s
    for k in range(6):
        a = (k / 6.0) * math.tau
        px = lx + math.cos(a) * fb_r
        py = ly + math.sin(a) * fb_r
        _add_cyl(bm_st, (px, py, fb_z0), (px, py, fb_z0 + fb_h), 0.024 * s, 0.024 * s, segs=6)
    # Upper firebox ring
    _add_lathe(bm_st, (lx, ly, fb_z0 + fb_h), [(0.21 * s, 0.0), (0.22 * s, 0.04 * s)], segs=6)

    # Glowing warm candle core inside firebox!
    candle_z = fb_z0 + fb_h * 0.48
    _add_cyl(bm_fl, (lx, ly, fb_z0 + 0.02), (lx, ly, candle_z - 0.02), 0.022 * s, 0.022 * s, segs=8)
    ret_f = bmesh.ops.create_icosphere(bm_fl, subdivisions=2, radius=1.0)
    for v in ret_f["verts"]:
        v.co = Vector((lx + v.co.x * 0.042 * s, ly + v.co.y * 0.042 * s, candle_z + v.co.z * 0.072 * s))

    # 4. Wide Curved Hexagonal Umbrella Stone Roof (笠) + Lotus Finial (宝珠)
    roof_z = fb_z0 + fb_h + 0.04 * s
    r_umb = (0.48 if yukimi else 0.36) * s
    _add_lathe(bm_st, (lx, ly, roof_z), [
        (0.22 * s, 0.0), (r_umb, 0.02 * s), (r_umb * 0.94, 0.08 * s),
        (r_umb * 0.56, 0.19 * s), (0.14 * s, 0.27 * s),
        (0.08 * s, 0.31 * s), (0.095 * s, 0.36 * s), (0.015 * s, 0.44 * s),
    ], segs=6)

    # 5. Thick Plush Sculpted Snow Pillow Blanket draped over the umbrella stone roof!
    ret_s = bmesh.ops.create_icosphere(bm_sn, subdivisions=3, radius=1.0)
    for v in ret_s["verts"]:
        p = v.co
        # Dome hug shaped like wide hexagonal umbrella cap
        rad_xy = math.hypot(p.x, p.y)
        z_dome = 0.22 * s * (1.0 - rad_xy ** 1.35)
        thick = 0.075 * s * (0.4 if p.z < 0 else 1.0)
        v.co = Vector((
            lx + p.x * (r_umb * 0.96),
            ly + p.y * (r_umb * 0.96),
            roof_z + 0.09 * s + z_dome + p.z * thick,
        ))

    link_obj(col, f"{name}_Stone", bm_st, mat=mats["granite"], smooth=False)
    link_obj(col, f"{name}_SnowCap", bm_sn, mat=mats["snow"], smooth=True)
    link_obj(col, f"{name}_CandleGlow", bm_fl, mat=mats["candle_flame"], smooth=True)
    return Vector((lx, ly, candle_z))


def _build_bamboo_privacy_fence(col, mats):
    """Split-bamboo Japanese Kenninji-gaki privacy fence (建仁寺垣) with snow rail along back-left perimeter."""
    bm_dry = bmesh.new()
    bm_rope = bmesh.new()
    bm_snow = bmesh.new()

    # Two neat fence runs framing the secluded open-air bath without blocking hero or alt cameras:
    # Run A: Left edge behind pool (-5.58, -2.55) -> (-5.58, 1.35)
    # Run B: Back edge behind bamboo (-5.45, 5.52) -> (-0.25, 5.52)
    runs = [
        ((-5.56, -2.45), (-5.56, 1.35), 1.38),
        ((-5.42,  5.52), (-0.15, 5.52), 1.48),
    ]

    for p0_xy, p1_xy, fh in runs:
        p0, p1 = Vector((p0_xy[0], p0_xy[1], 0)), Vector((p1_xy[0], p1_xy[1], 0))
        dv = p1 - p0
        length = dv.length
        tang = dv.normalized()
        nrm = Vector((-tang.y, tang.x, 0))

        # Vertical split-bamboo slats
        n_slats = int(length / 0.078)
        for i in range(n_slats + 1):
            t = i / max(1, n_slats)
            xy = p0.lerp(p1, t)
            gz = terrain_height(xy.x, xy.y)
            _add_cyl(bm_dry, (xy.x, xy.y, gz - 0.12), (xy.x, xy.y, gz + fh), 0.036, 0.036, segs=6)

        # Horizontal structural bamboo rails + top capping pole + snow strip on top!
        for rz_frac in (0.28, 0.65, 1.0):
            pts = []
            for k in range(12):
                t = k / 11.0
                xy = p0.lerp(p1, t)
                gz = terrain_height(xy.x, xy.y)
                off = nrm * (0.045 if rz_frac < 0.99 else 0.0)
                pts.append(Vector((xy.x + off.x, xy.y + off.y, gz + fh * rz_frac)))
            rad = 0.048 if rz_frac > 0.99 else 0.032
            for k in range(len(pts) - 1):
                _add_cyl(bm_dry, pts[k], pts[k + 1], rad, rad, segs=8)
                if rz_frac > 0.99:
                    # Fluffy snow strip resting on top bamboo rail!
                    mid = pts[k].lerp(pts[k + 1], 0.5) + Vector((0, 0, 0.055))
                    ret = bmesh.ops.create_icosphere(bm_snow, subdivisions=2, radius=1.0)
                    seg_len = (pts[k + 1] - pts[k]).length
                    yaw = math.atan2(tang.y, tang.x)
                    rot_s = Matrix.Rotation(yaw, 4, "Z")
                    for v in ret["verts"]:
                        q = rot_s @ Vector((v.co.x * seg_len * 0.56, v.co.y * 0.068, v.co.z * 0.052))
                        v.co = q + mid

        # Decorative black hemp twine lashings (棕绳结) spaced neatly along rails
        n_ties = max(4, int(length / 0.72))
        for it in range(1, n_ties):
            t = it / n_ties
            xy = p0.lerp(p1, t)
            gz = terrain_height(xy.x, xy.y)
            for rz_frac in (0.28, 0.65, 1.0):
                c = Vector((xy.x, xy.y, gz + fh * rz_frac))
                _add_cyl(bm_rope, c - nrm * 0.055, c + nrm * 0.068, 0.022, 0.022, segs=6)

    link_obj(col, "Fence_SplitBamboo", bm_dry, mat=mats["bamboo_dry"], smooth=True)
    link_obj(col, "Fence_HempTies", bm_rope, mat=mats["hemp_rope"], smooth=True)
    link_obj(col, "Fence_SnowRail", bm_snow, mat=mats["snow"], smooth=True)


def _build_bamboo_grove(col, mats):
    """Snow-laden emerald bamboo grove (挂雪青竹林) clustered gracefully behind the hot spring!"""
    bm_stalk = bmesh.new()
    bm_node = bmesh.new()
    bm_leaf = bmesh.new()
    bm_snow = bmesh.new()
    rng = random.Random(515)

    # Hand-curated organic clusters in back-left bamboo hillside (X in [-5.4, -0.8], Y in [0.9, 5.2])
    # keeping clear of Ryokan walls (X < 0.25 or Y > 5.05) and hot spring water!
    stalks = [
        # Back-left dense grove
        (-5.15, 4.95, 6.4, 0.055,  0.14, -0.10),
        (-4.65, 5.10, 6.8, 0.058,  0.12, -0.14),
        (-4.15, 4.65, 5.9, 0.050,  0.16, -0.12),
        (-3.65, 5.05, 6.5, 0.054,  0.10, -0.16),
        (-3.05, 4.75, 5.8, 0.048,  0.08, -0.15),
        (-2.45, 5.08, 6.2, 0.052,  0.06, -0.16),
        (-1.85, 4.72, 5.4, 0.046,  0.04, -0.14),
        (-1.25, 5.02, 5.6, 0.048, -0.05, -0.14),
        (-0.68, 4.95, 4.8, 0.042, -0.08, -0.12),
        # Mid bamboo grove behind pool & Shishi-Odoshi
        (-5.25, 3.85, 5.8, 0.052,  0.18, -0.08),
        (-4.72, 3.45, 5.2, 0.046,  0.16, -0.14),
        (-4.12, 3.82, 6.1, 0.052,  0.15, -0.16),
        (-3.45, 3.55, 5.5, 0.048,  0.12, -0.18),
        (-2.82, 3.88, 5.9, 0.050,  0.08, -0.15),
        (-2.18, 3.35, 4.9, 0.044,  0.06, -0.16),
        (-1.55, 3.72, 5.2, 0.045, -0.02, -0.14),
        (-0.95, 3.65, 4.5, 0.040, -0.08, -0.12),
        # Closer poolside grove framing the steaming bath
        (-5.18, 2.55, 5.0, 0.046,  0.22, -0.12),
        (-4.58, 2.15, 4.4, 0.042,  0.20, -0.16),
        (-3.82, 2.48, 4.8, 0.044,  0.14, -0.18),
        (-3.12, 2.02, 4.2, 0.040,  0.10, -0.20),
        (-2.35, 2.28, 4.5, 0.042,  0.05, -0.18),
        (-1.62, 1.88, 3.8, 0.038, -0.04, -0.16),
        (-2.85, 1.18, 3.6, 0.036,  0.08, -0.20),
        (-1.95, 1.05, 3.4, 0.035,  0.02, -0.18),
        # Graceful single cluster near far left behind fence
        (-5.25, -0.45, 4.6, 0.044,  0.22,  0.05),
        (-5.32, -1.35, 4.1, 0.040,  0.20,  0.08),
    ]

    for idx, (bx, by, height, r_base, lean_x, lean_y) in enumerate(stalks):
        gz = terrain_height(bx, by)
        n_segs = max(8, int(height / 0.44))
        pts = []
        for k in range(n_segs + 1):
            t = k / n_segs
            # Natural snow-laden bamboo bow curve (stiff bottom, gentle arching top!)
            bend = t ** 2.15
            px = bx + lean_x * height * bend
            py = by + lean_y * height * bend
            pz = gz - 0.12 + height * (t - 0.05 * bend)
            pts.append(Vector((px, py, pz)))

        for k in range(n_segs):
            t0 = k / n_segs
            t1 = (k + 1) / n_segs
            r0 = r_base * (1.0 - 0.58 * t0)
            r1 = r_base * (1.0 - 0.58 * t1)
            _add_cyl(bm_stalk, pts[k], pts[k + 1], r0, r1, segs=8, cap_ends=(k == n_segs - 1))

            # Distinct raised bamboo nodal ring (竹节)
            if k > 0:
                tang = (pts[k + 1] - pts[k]).normalized()
                _add_cyl(bm_node, pts[k] - tang * 0.012, pts[k] + tang * 0.014, r0 * 1.18, r0 * 1.18, segs=8)

            # Delicate branching side twigs & lance-shaped bamboo leaf sprays on upper 55% of stalk!
            if t1 > 0.40:
                n_twigs = 2 if t1 < 0.72 else 3
                for it in range(n_twigs):
                    ang = rng.uniform(0, math.tau)
                    twig_len = rng.uniform(0.32, 0.62) * (1.2 - 0.4 * t1)
                    dir_v = Vector((math.cos(ang), math.sin(ang), rng.uniform(0.18, 0.52))).normalized()
                    p_tw0 = pts[k + 1]
                    p_tw1 = p_tw0 + dir_v * twig_len
                    _add_cyl(bm_stalk, p_tw0, p_tw1, 0.008, 0.004, segs=4)

                    # Fan of 5 elongated pointed bamboo leaves at twig tip
                    n_leaves = 5
                    for il in range(n_leaves):
                        la = ang + (il - 2.0) * 0.46 + rng.uniform(-0.12, 0.12)
                        ll = rng.uniform(0.18, 0.30)
                        lw = rng.uniform(0.026, 0.042)
                        droop = rng.uniform(-0.08, -0.02)
                        ldir = Vector((math.cos(la), math.sin(la), droop)).normalized()
                        side = Vector((-math.sin(la), math.cos(la), 0.0)) * lw
                        p_a = p_tw1
                        p_m1 = p_a + ldir * (ll * 0.42) + side + Vector((0, 0, 0.012))
                        p_m2 = p_a + ldir * (ll * 0.42) - side + Vector((0, 0, 0.012))
                        p_tip = p_a + ldir * ll + Vector((0, 0, -0.035))
                        va = bm_leaf.verts.new(p_a)
                        vm1 = bm_leaf.verts.new(p_m1)
                        vm2 = bm_leaf.verts.new(p_m2)
                        vt = bm_leaf.verts.new(p_tip)
                        bm_leaf.faces.new((va, vm1, vt, vm2))

                    # Delicate slender frost-dusted snow wisps perched naturally on ~36% of leaf sprays (airy & poetic!)
                    if rng.random() < 0.36:
                        sc = p_tw1 + dir_v * 0.08 + Vector((0, 0, 0.016))
                        ret_s = bmesh.ops.create_icosphere(bm_snow, subdivisions=1, radius=1.0)
                        srx = rng.uniform(0.055, 0.095)
                        sry = rng.uniform(0.035, 0.065)
                        srz = rng.uniform(0.014, 0.024)
                        rot_sn = Matrix.Rotation(ang, 3, "Z")
                        for v in ret_s["verts"]:
                            q = rot_sn @ Vector((v.co.x * srx, v.co.y * sry, v.co.z * srz))
                            v.co = sc + q

    link_obj(col, "Bamboo_Grove_Stalks", bm_stalk, mat=mats["bamboo_green"], smooth=True)
    link_obj(col, "Bamboo_Grove_Nodes", bm_node, mat=mats["bamboo_node"], smooth=True)
    link_obj(col, "Bamboo_Grove_Leaves", bm_leaf, mat=mats["bamboo_leaf"], smooth=False)
    link_obj(col, "Bamboo_Grove_SnowTufts", bm_snow, mat=mats["snow"], smooth=True)


def _build_winter_maple_and_pine(col, mats):
    """1) Sculpted Snow-Dusted Crimson Winter Maple arching over the steaming hot spring from (-4.68, 0.72).
       2) Compact Sculpted Snow-Capped Japanese Garden Black Pine (庭院黑松) at front-right (4.68, -3.28).
    """
    # --- A. HERO SNOW-DUSTED CRIMSON WINTER MAPLE (雪中红枫) ---
    bm_bark = bmesh.new()
    bm_mleaf = bmesh.new()
    bm_msnow = bmesh.new()
    rng = random.Random(616)

    mx, my = -4.65, 0.72
    mgz = terrain_height(mx, my)

    # Graceful gnarled curved Japanese maple trunk leaning out over the pool!
    trunk_pts = [
        Vector((mx, my, mgz - 0.15)),
        Vector((mx + 0.14, my - 0.08, mgz + 0.55)),
        Vector((mx + 0.42, my - 0.25, mgz + 1.18)),
        Vector((mx + 0.85, my - 0.52, mgz + 1.82)),
        Vector((mx + 1.32, my - 0.85, mgz + 2.38)),
    ]
    trunk_rads = [0.16, 0.135, 0.115, 0.092, 0.068]
    for k in range(len(trunk_pts) - 1):
        _add_cyl(bm_bark, trunk_pts[k], trunk_pts[k + 1], trunk_rads[k], trunk_rads[k + 1], segs=10)

    # Sculpted spreading primary & secondary boughs arching dramatically over the steaming pool!
    boughs = [
        # (start_idx, mid_offset, tip_offset, r0, pad_rx, pad_ry, pad_rz)
        (2, Vector((0.45, -0.58, 0.35)), Vector((1.12, -1.15, 0.42)), 0.068, 0.62, 0.52, 0.22),
        (3, Vector((0.68, -0.25, 0.48)), Vector((1.42, -0.45, 0.68)), 0.062, 0.68, 0.54, 0.24),
        (3, Vector((-0.25, -0.55, 0.42)), Vector((-0.52, -1.18, 0.55)), 0.056, 0.54, 0.46, 0.20),
        (4, Vector((0.52, -0.48, 0.42)), Vector((1.08, -0.88, 0.64)), 0.055, 0.66, 0.54, 0.24),
        (4, Vector((0.18,  0.35, 0.55)), Vector((0.42,  0.72, 0.88)), 0.050, 0.58, 0.48, 0.22),
        (4, Vector((-0.38,  0.12, 0.48)), Vector((-0.78,  0.22, 0.72)), 0.048, 0.52, 0.45, 0.20),
    ]

    for s_idx, mid_off, tip_off, br0, prx, pry, prz in boughs:
        p0 = trunk_pts[s_idx]
        p1 = p0 + mid_off
        p2 = p0 + tip_off
        _add_cyl(bm_bark, p0, p1, br0, br0 * 0.68, segs=8)
        _add_cyl(bm_bark, p1, p2, br0 * 0.68, br0 * 0.34, segs=7)

        # Dense rich crimson winter maple foliage clusters + organic snow frost tufts nestled RIGHT INTO leaves!
        for sub in range(5):
            sc = p2 + Vector((rng.uniform(-0.34, 0.34), rng.uniform(-0.30, 0.30), rng.uniform(-0.10, 0.14)))
            # Rich overlapping crimson maple leaf blades
            for il in range(44):
                ang = rng.uniform(0, math.tau)
                rad = rng.uniform(0.04, 1.0) ** 0.55
                lx = sc.x + math.cos(ang) * prx * 0.68 * rad
                ly = sc.y + math.sin(ang) * pry * 0.68 * rad
                lz = sc.z + rng.uniform(-prz * 0.65, prz * 0.65) * (1.0 - 0.45 * rad)
                ls = rng.uniform(0.09, 0.155)
                ya = rng.uniform(0, math.tau)
                pi = rng.uniform(-0.48, 0.48)
                rot_l = Matrix.Rotation(ya, 3, "Z") @ Matrix.Rotation(pi, 3, "X")
                pts_l = [
                    Vector((0, -ls * 0.52, 0)),
                    Vector((ls * 0.58, 0.05 * ls, 0.016)),
                    Vector((0, ls * 0.68, -0.012)),
                    Vector((-ls * 0.58, 0.05 * ls, 0.016)),
                ]
                verts_l = [bm_mleaf.verts.new(Vector((lx, ly, lz)) + (rot_l @ pt)) for pt in pts_l]
                bm_mleaf.faces.new(verts_l)

            # Organic multi-tuft snow dusting nestled tightly INSIDE upper crimson leaf crown (zero floating UFOs!)
            for it in range(2):
                tc = sc + Vector((rng.uniform(-0.14, 0.14), rng.uniform(-0.12, 0.12), prz * 0.34))
                ret_sn = bmesh.ops.create_icosphere(bm_msnow, subdivisions=2, radius=1.0)
                for v in ret_sn["verts"]:
                    p = v.co
                    w = 1.0 + 0.22 * math.sin(p.x * 5.0 + sub + it) * math.cos(p.y * 5.0 - it)
                    v.co = Vector((
                        tc.x + p.x * prx * 0.28 * w,
                        tc.y + p.y * pry * 0.28 * w,
                        tc.z + p.z * 0.042 * (0.45 if p.z < 0 else 1.0),
                    ))

    # --- B. COMPACT SCULPTED SNOW-CAPPED JAPANESE GARDEN PINE (庭院黑松) at front-right (4.72, -3.28) ---
    bm_pine = bmesh.new()
    px, py = 4.72, -3.28
    pgz = terrain_height(px, py)

    # Artistic S-curved bonsai-style Japanese Niwaki pine trunk (height ~1.7m, never blocks ryokan!)
    p_trunk = [
        Vector((px, py, pgz - 0.14)),
        Vector((px - 0.12, py + 0.08, pgz + 0.42)),
        Vector((px + 0.08, py + 0.18, pgz + 0.92)),
        Vector((px - 0.18, py + 0.06, pgz + 1.38)),
    ]
    p_rads = [0.13, 0.105, 0.082, 0.058]
    for k in range(len(p_trunk) - 1):
        _add_cyl(bm_bark, p_trunk[k], p_trunk[k + 1], p_rads[k], p_rads[k + 1], segs=9)

    pine_pads = [
        (1, Vector((-0.62, -0.25, 0.22)), 0.48, 0.40, 0.18),
        (2, Vector(( 0.48, -0.32, 0.18)), 0.44, 0.36, 0.16),
        (2, Vector((-0.38,  0.46, 0.25)), 0.46, 0.38, 0.17),
        (3, Vector(( 0.24,  0.22, 0.24)), 0.42, 0.36, 0.16),
        (3, Vector((-0.14, -0.08, 0.36)), 0.52, 0.44, 0.19),
    ]
    for s_idx, off, prx, pry, prz in pine_pads:
        p0 = p_trunk[s_idx]
        pc = p0 + off
        _add_cyl(bm_bark, p0, pc - Vector((0, 0, 0.05)), 0.048, 0.024, segs=7)

        # Cloud-pruned pine needle cushion (cluster of bumpy dark evergreen tufts + tightly-hugged organic snow!)
        for it in range(6):
            tc = pc + Vector((rng.uniform(-0.20, 0.20), rng.uniform(-0.18, 0.18), rng.uniform(-0.04, 0.04)))
            ret_p = bmesh.ops.create_icosphere(bm_pine, subdivisions=2, radius=1.0)
            for v in ret_p["verts"]:
                u = v.co
                jit = 1.0 + 0.22 * math.sin(u.x * 7.5 + it) * math.cos(u.y * 7.5 - it)
                v.co = Vector((tc.x + u.x * prx * 0.58 * jit, tc.y + u.y * pry * 0.58 * jit, tc.z + u.z * prz * jit))

            # Organic multi-lobed snow puff hugging each individual needle cluster tightly!
            ret_sn = bmesh.ops.create_icosphere(bm_msnow, subdivisions=2, radius=1.0)
            for v in ret_sn["verts"]:
                p = v.co
                w = 1.0 + 0.18 * math.sin(p.x * 5.0 + it) * math.cos(p.y * 5.0)
                v.co = Vector((
                    tc.x + p.x * prx * 0.46 * w,
                    tc.y + p.y * pry * 0.46 * w,
                    tc.z + prz * 0.72 + p.z * 0.055 * (0.45 if p.z < 0 else 1.0),
                ))

    link_obj(col, "Winter_Trees_Bark", bm_bark, mat=mats["bark"], smooth=True)
    link_obj(col, "Winter_Maple_CrimsonLeaves", bm_mleaf, mat=mats["maple_leaf"], smooth=False)
    link_obj(col, "Winter_Garden_PineNeedles", bm_pine, mat=mats["pine_needle"], smooth=True)
    link_obj(col, "Winter_Trees_SnowCaps", bm_msnow, mat=mats["snow"], smooth=True)


def _build_falling_snowflakes(col, mats):
    """~210 delicate luminous tiny falling snowflakes suspended across the dark midnight winter air!"""
    bm = bmesh.new()
    rng = random.Random(2026)

    count = 0
    attempts = 0
    # Keep clear of close-up camera sightline cones so zero giant blurry bokeh dots appear in close1/close2!
    close_cams = [Vector((-0.55, -8.25, 3.38)), Vector((1.25, -7.35, 3.05))]
    while count < 210 and attempts < 1800:
        attempts += 1
        x = rng.uniform(-5.7, 5.7)
        y = rng.uniform(-5.7, 5.7)
        z = rng.uniform(0.95, 7.65)
        # Exclude interior of the Ryokan building so snow never falls indoors!
        if 0.45 < x < 5.10 and 0.70 < y < 4.95 and z < 6.55:
            continue
        # Keep clear of lower foreground zone right in front of close-up camera lenses!
        if y < -3.6 and z < 3.6:
            continue
        pt = Vector((x, y, z))
        if any((pt - cc).length < 3.6 for cc in close_cams):
            continue
        # Keep clear directly inside steam core right on water surface
        if z < 1.05 and pool_sdf(x, y) < 0.0:
            continue

        rad = rng.uniform(0.014, 0.028)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad)
        rot = Matrix.Rotation(rng.uniform(0, math.tau), 3, "Z") @ Matrix.Rotation(rng.uniform(0, math.pi), 3, "X")
        for v in ret["verts"]:
            # Slightly flattened crystalline snow flake disc
            p = Vector((v.co.x, v.co.y, v.co.z * 0.45))
            v.co = (rot @ p) + Vector((x, y, z))
        count += 1

    obj = link_obj(col, "Winter_Falling_Snowflakes", bm, mat=mats["snowflake"], smooth=True)
    # Disable shadow casting on floating snowflakes so they never cast noisy polka-dot shadows!
    try:
        obj.visible_shadow = False
    except Exception:
        pass
    return obj


def build_winter_props_and_flora(mats, terrain_info):
    col = ensure_collection("03_Winter_Props_And_Flora")
    _build_floating_sake_tray(col, mats)
    _build_bath_bucket_and_towel(col, mats, terrain_info["flat_rock"])
    _build_shishi_odoshi(col, mats)

    # Hero Yukimi-dōrō stone lantern right beside stepping-stone path & steaming pool!
    l1_pos = _build_stone_lantern(col, mats, "StoneLantern_Yukimi_Hero", (0.72, -3.52), scale=1.08, yukimi=True)
    # Secondary Kasuga garden path stone lantern framing the right entrance path!
    l2_pos = _build_stone_lantern(col, mats, "StoneLantern_Path_Right", (4.32, -1.78), scale=0.86, yukimi=False)

    _build_bamboo_privacy_fence(col, mats)
    _build_bamboo_grove(col, mats)
    _build_winter_maple_and_pine(col, mats)
    _build_falling_snowflakes(col, mats)

    return {
        "stone_lantern_lights": [l1_pos, l2_pos],
    }
