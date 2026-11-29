"""
Canal Base, Cutaway Water-Town Embankments, Wet Flagstone Streets,
Descending Stone Water Steps & Hero #1: Sculpted Mossy Jiangnan Stone Arch Bridge.
Pure bmesh + bpy.data.meshes.new + bpy.data.objects.new (Blender 5.2 LTS).
"""

import math
import random
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# Shared spatial constants
PLINTH_HALF = 6.0
CANAL_Y_SOUTH = -4.60
CANAL_Y_NORTH = -0.40
WATER_Z = -0.06
STREET_Z = 0.42
RIVERBED_Z = -1.08

BRIDGE_CX = -1.90
BRIDGE_CY = -2.50


def _link_obj(name, bm, mat, collection):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    # Smooth shading only when explicitly called; flat beveled stones look crisp!
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    collection.objects.link(obj)
    return obj


def _set_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def _add_beveled_box(bm, center, size, bevel_w=0.012, rot_euler=(0.0, 0.0, 0.0)):
    sx, sy, sz = size
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    mat_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
    mat_rot = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    mat_trans = Matrix.Translation(center)
    bmesh.ops.transform(bm, matrix=mat_trans @ mat_rot @ mat_scale, verts=verts)
    if bevel_w > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel_w,
            offset_type="OFFSET",
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    return verts


def _add_prism_from_2d(bm, pts_yz, x0, x1, bevel_w=0.008):
    """Extrude a 2D polygon in (Y, Z) along X from x0 to x1."""
    n = len(pts_yz)
    v_left = [bm.verts.new((x0, y, z)) for (y, z) in pts_yz]
    v_right = [bm.verts.new((x1, y, z)) for (y, z) in pts_yz]
    try:
        bm.faces.new(list(reversed(v_left)))
        bm.faces.new(v_right)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([v_left[i], v_left[j], v_right[j], v_right[i]])
    except ValueError:
        pass
    if bevel_w > 0.0:
        all_v = v_left + v_right
        edges = list({e for v in all_v for e in v.link_edges})
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel_w,
            offset_type="OFFSET",
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )


def build_canal_and_plinth(mats, col):
    rng = random.Random(808)

    # 1. Museum Dark Charcoal Plinth Trim Base (Z = -1.68 .. -1.35)
    bm_plinth = bmesh.new()
    _add_beveled_box(bm_plinth, (0.0, 0.0, -1.52), (12.14, 12.14, 0.34), bevel_w=0.03)
    _add_beveled_box(bm_plinth, (0.0, 0.0, -1.36), (12.04, 12.04, 0.06), bevel_w=0.015)
    _link_obj("Plinth_Base_Skirt", bm_plinth, mats["plinth_slate"], col)

    # 2. Cutaway Earth / Substructure Blocks (North Bank, South Bank, Canal Floor)
    bm_earth = bmesh.new()
    # South bank solid earth (Y in [-6.0, -4.60])
    _add_beveled_box(bm_earth, (0.0, -5.30, -0.50), (12.0, 1.40, 1.72), bevel_w=0.015)
    # North bank solid earth (Y in [-0.40, +6.0]) — recessed notch for water steps X in [-0.52, +0.92], Y in [-0.40, +0.58]
    # Build North bank in 3 clean boxes around the water-step recess so steps cut cleanly down into the bank!
    # Left of steps: X in [-6.0, -0.52], Y in [-0.40, 6.0]
    _add_beveled_box(bm_earth, (-3.26, 2.80, -0.50), (5.48, 6.40, 1.72), bevel_w=0.012)
    # Right of steps: X in [+0.92, +6.0], Y in [-0.40, 6.0]
    _add_beveled_box(bm_earth, (3.46, 2.80, -0.50), (5.08, 6.40, 1.72), bevel_w=0.012)
    # Behind steps: X in [-0.52, +0.92], Y in [+0.58, +6.0]
    _add_beveled_box(bm_earth, (0.20, 3.29, -0.50), (1.44, 5.42, 1.72), bevel_w=0.012)
    # Under steps support base: X in [-0.52, +0.92], Y in [-0.40, +0.58], Z in [-1.36, -0.35]
    _add_beveled_box(bm_earth, (0.20, 0.09, -0.86), (1.44, 0.98, 1.00), bevel_w=0.01)
    # Canal riverbed base slab (Z in [-1.36, -1.04])
    _add_beveled_box(bm_earth, (0.0, -2.50, -1.20), (12.0, 4.24, 0.32), bevel_w=0.01)
    _link_obj("Cutaway_Earth_Substructure", bm_earth, mats["cutaway_earth"], col)

    # 3. Sculpted Organic Riverbed Silt + Mossy River Cobbles (shallow enough to shimmer through jade water!)
    bm_bed = bmesh.new()
    nx, ny = 48, 20
    verts_grid = []
    for ix in range(nx + 1):
        row = []
        x = -5.96 + 11.92 * (ix / nx)
        for iy in range(ny + 1):
            y = CANAL_Y_SOUTH + (CANAL_Y_NORTH - CANAL_Y_SOUTH) * (iy / ny)
            # Deeper in the middle (-0.82), shallower near both banks (-0.60) so cobbles glow through jade water!
            v_norm = (y - CANAL_Y_SOUTH) / (CANAL_Y_NORTH - CANAL_Y_SOUTH)
            trough = math.sin(v_norm * math.pi)
            z = -0.60 - 0.22 * trough + 0.03 * math.sin(x * 1.4 + y * 2.1) + 0.02 * math.cos(x * 3.1 - y * 1.8)
            row.append(bm_bed.verts.new((x, y, z)))
        verts_grid.append(row)
    for ix in range(nx):
        for iy in range(ny):
            bm_bed.faces.new([
                verts_grid[ix][iy],
                verts_grid[ix + 1][iy],
                verts_grid[ix + 1][iy + 1],
                verts_grid[ix][iy + 1],
            ])
    bed_obj = _link_obj("Canal_Riverbed_Silt", bm_bed, mats["riverbed_silt"], col)
    _set_smooth(bed_obj)

    # Riverbed cobbles (luminous mossy stones clearly visible through translucent emerald-jade water!)
    bm_cob = bmesh.new()
    for _ in range(260):
        cx = rng.uniform(-5.78, 5.78)
        cy = rng.uniform(CANAL_Y_SOUTH + 0.16, CANAL_Y_NORTH - 0.16)
        v_norm = (cy - CANAL_Y_SOUTH) / (CANAL_Y_NORTH - CANAL_Y_SOUTH)
        cz = -0.60 - 0.22 * math.sin(v_norm * math.pi) + rng.uniform(0.02, 0.06)
        rad = rng.uniform(0.07, 0.21)
        ret = bmesh.ops.create_icosphere(bm_cob, subdivisions=2, radius=rad)
        vs = ret["verts"]
        sx = rng.uniform(0.85, 1.45)
        sy = rng.uniform(0.75, 1.25)
        sz = rng.uniform(0.38, 0.62)
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.transform(bm_cob, matrix=m, verts=vs)
    cob_obj = _link_obj("Canal_Riverbed_Cobbles", bm_cob, mats["river_cobble"], col)
    _set_smooth(cob_obj)

    # Raise canal solid earth base right beneath sculpted riverbed (-1.36 .. -0.62)
    bm_bed_sub = bmesh.new()
    _add_beveled_box(bm_bed_sub, (0.0, -2.50, -1.06), (11.98, 4.22, 0.58), bevel_w=0.01)
    _link_obj("Canal_Bed_Subbase", bm_bed_sub, mats["cutaway_earth"], col)

    # 4. Ashlar Cut-Stone Canal Embankment Walls (青石驳岸) + Coping Slabs (压顶石)
    bm_wall = bmesh.new()
    course_zs = [-0.95, -0.71, -0.47, -0.23, 0.01, 0.24]
    course_h = 0.235
    for bank_side, y_wall in (("north", CANAL_Y_NORTH), ("south", CANAL_Y_SOUTH)):
        out_dir = -1.0 if bank_side == "north" else 1.0
        for ci, cz in enumerate(course_zs):
            x_cur = -5.98
            stagger = 0.28 if (ci % 2 == 1) else 0.0
            x_cur += stagger * 0.0
            idx = 0
            while x_cur < 5.96:
                bw = rng.uniform(0.46, 0.72) if idx > 0 or ci % 2 == 0 else 0.34
                if x_cur + bw > 5.98:
                    bw = 5.98 - x_cur
                if bw < 0.10:
                    break
                xc = x_cur + bw * 0.5
                # Skip recessed water-steps gap on north bank (X in [-0.52, +0.92], above Z = -0.35)
                if bank_side == "north" and (-0.50 < xc < 0.90) and (cz > -0.35):
                    x_cur += bw + 0.008
                    idx += 1
                    continue
                depth = 0.24
                yc = y_wall - out_dir * (depth * 0.5 - 0.04) + out_dir * rng.uniform(-0.008, 0.012)
                _add_beveled_box(bm_wall, (xc, yc, cz), (bw - 0.008, depth, course_h - 0.006), bevel_w=0.011)
                x_cur += bw + 0.006
                idx += 1

        # Overhanging Coping Slabs (压顶石) at Z = 0.39..0.46
        x_cur = -5.98
        while x_cur < 5.96:
            bw = rng.uniform(0.68, 0.92)
            if x_cur + bw > 5.98:
                bw = 5.98 - x_cur
            xc = x_cur + bw * 0.5
            if bank_side == "north" and (-0.54 < xc < 0.94):
                x_cur += bw + 0.008
                continue
            yc = y_wall - out_dir * 0.14
            _add_beveled_box(bm_wall, (xc, yc, STREET_Z - 0.005), (bw - 0.008, 0.38, 0.085), bevel_w=0.012)
            x_cur += bw + 0.006

    # Recessed Descending Stone Water Steps (河埠头) at X in [-0.50, +0.90], Y in [-0.42, +0.58]
    # 5 wide wet stone steps descending from Z = 0.38 down to Z = -0.22
    num_wsteps = 5
    for i in range(num_wsteps):
        y_step = 0.48 - i * 0.205
        z_top = 0.34 - i * 0.135
        h_step = 0.15
        _add_beveled_box(bm_wall, (0.20, y_step, z_top - h_step * 0.5), (1.38, 0.22, h_step), bevel_w=0.010)
    # Cheek stone side-curbs framing the water steps
    for sx in (-0.52, 0.92):
        _add_beveled_box(bm_wall, (sx, 0.09, 0.08), (0.14, 1.04, 0.72), bevel_w=0.012)

    _link_obj("Canal_Embankment_Stonework", bm_wall, mats["bridge_stone"], col)

    # Brass mooring rings set into stone embankment (by the water steps & front-right dock)
    bm_brass = bmesh.new()
    for (rx, ry, rz) in [(0.92, -0.44, 0.18), (-0.52, -0.44, 0.18), (3.85, -4.56, 0.18)]:
        # Backplate
        _add_beveled_box(bm_brass, (rx, ry, rz), (0.09, 0.03, 0.09), bevel_w=0.005)
        # Hanging iron/brass torus ring
        n_seg = 16
        r_maj = 0.065
        r_min = 0.012
        dir_y = -1.0 if ry > -2.0 else 1.0
        ring_cy = ry + dir_y * 0.025
        ring_cz = rz - 0.055
        rings = []
        for i in range(n_seg):
            a = 2 * math.pi * i / n_seg
            cx_r = rx + r_maj * math.cos(a)
            cz_r = ring_cz + r_maj * math.sin(a)
            radial = Vector((math.cos(a), 0.0, math.sin(a)))
            t_ring = []
            for j in range(8):
                b = 2 * math.pi * j / 8
                pt = Vector((cx_r, ring_cy, cz_r)) + radial * (r_min * math.cos(b)) + Vector((0.0, r_min * math.sin(b), 0.0))
                t_ring.append(bm_brass.verts.new(pt))
            rings.append(t_ring)
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            for j in range(8):
                nj = (j + 1) % 8
                bm_brass.faces.new([rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]])
    br_obj = _link_obj("Embankment_Mooring_Rings", bm_brass, mats["brass"], col)
    _set_smooth(br_obj)

    # 5. Individual Wet Bluestone Flagstones (青石板街) across North & South Banks
    bm_flag = bmesh.new()
    slab_thick = 0.068

    def lay_flagstone_zone(x_min, x_max, y_min, y_max, skip_fn=None):
        y_cur = y_min
        row_idx = 0
        while y_cur < y_max - 0.08:
            row_d = rng.uniform(0.36, 0.48)
            if y_cur + row_d > y_max:
                row_d = y_max - y_cur
            yc = y_cur + row_d * 0.5
            x_cur = x_min + (0.24 if row_idx % 2 == 1 else 0.0)
            if row_idx % 2 == 1:
                # Leading partial slab
                xc0 = x_min + 0.12
                if skip_fn is None or not skip_fn(xc0, yc):
                    dz = rng.uniform(-0.004, 0.004)
                    _add_beveled_box(
                        bm_flag,
                        (xc0, yc, STREET_Z - slab_thick * 0.5 + dz),
                        (0.232, row_d - 0.010, slab_thick),
                        bevel_w=0.008,
                        rot_euler=(rng.uniform(-0.006, 0.006), rng.uniform(-0.006, 0.006), 0.0),
                    )
            while x_cur < x_max - 0.08:
                sw = rng.uniform(0.46, 0.72)
                if x_cur + sw > x_max:
                    sw = x_max - x_cur
                xc = x_cur + sw * 0.5
                if skip_fn is None or not skip_fn(xc, yc):
                    dz = rng.uniform(-0.0045, 0.0045)
                    _add_beveled_box(
                        bm_flag,
                        (xc, yc, STREET_Z - slab_thick * 0.5 + dz),
                        (sw - 0.010, row_d - 0.010, slab_thick),
                        bevel_w=0.008,
                        rot_euler=(rng.uniform(-0.006, 0.006), rng.uniform(-0.006, 0.006), 0.0),
                    )
                x_cur += sw
            y_cur += row_d
            row_idx += 1

    # Skip inside water steps recess and inside teahouse main plinth footprint (X in [1.18, 5.12], Y in [0.44, 4.62])
    def north_skip(x, y):
        if -0.56 < x < 0.96 and y < 0.62:
            return True
        if 1.22 < x < 5.08 and 0.48 < y < 4.58:
            return True
        return False

    lay_flagstone_zone(-5.96, 5.96, -0.08, 5.96, skip_fn=north_skip)
    lay_flagstone_zone(-5.96, 5.96, -5.96, -4.92, skip_fn=None)
    _link_obj("Bluestone_Flagstones", bm_flag, mats["bluestone_wet"], col)

    # 6. Translucent Jade-Green Canal Water Volume (watertight cutaway block with sculpted ripples!)
    bm_water = bmesh.new()
    wx0, wx1 = -5.98, 5.98
    wy0, wy1 = CANAL_Y_SOUTH - 0.01, CANAL_Y_NORTH + 0.01
    wz0 = -0.84
    nx_w, ny_w = 96, 40

    # Raindrop ripple centers for poetic rain rings on the calm water surface
    ripple_pts = [
        (-4.6, -2.1, 0.0055, 14.0),
        (-0.2, -1.6, 0.0050, 16.0),
        (0.6, -3.7, 0.0055, 15.0),
        (3.8, -3.5, 0.0050, 14.0),
        (4.8, -1.8, 0.0045, 16.0),
        (-3.6, -3.4, 0.0045, 15.0),
    ]

    top_grid = []
    for ix in range(nx_w + 1):
        row = []
        x = wx0 + (wx1 - wx0) * (ix / nx_w)
        for iy in range(ny_w + 1):
            y = wy0 + (wy1 - wy0) * (iy / ny_w)
            # Soft flowing canal swell + delicate concentric raindrop ripples
            dz = 0.0038 * math.sin(x * 2.1 + y * 1.4) * math.cos(y * 2.3 - x * 0.8)
            for rx, ry, amp, freq in ripple_pts:
                d = math.hypot(x - rx, y - ry)
                if d < 0.85:
                    env = math.exp(-d * 3.2) * (1.0 - d / 0.85)
                    dz += amp * env * math.sin(d * freq * math.pi)
            # Subtle wake ripple around Wupeng boat center (2.78, -3.02)
            db = math.hypot((x - 2.78) * 0.55, (y + 3.02) * 1.15)
            if 0.45 < db < 1.35:
                dz += 0.0035 * math.exp(-(db - 0.45) * 2.5) * math.sin(db * 22.0)
            row.append(bm_water.verts.new((x, y, WATER_Z + dz)))
        top_grid.append(row)

    # Top surface faces
    for ix in range(nx_w):
        for iy in range(ny_w):
            bm_water.faces.new([
                top_grid[ix][iy],
                top_grid[ix + 1][iy],
                top_grid[ix + 1][iy + 1],
                top_grid[ix][iy + 1],
            ])

    # Bottom corner ring matching perimeter so volume is 100% watertight for Cycles Volume Absorption
    bot_s = [bm_water.verts.new((wx0 + (wx1 - wx0) * (ix / nx_w), wy0, wz0)) for ix in range(nx_w + 1)]
    bot_n = [bm_water.verts.new((wx0 + (wx1 - wx0) * (ix / nx_w), wy1, wz0)) for ix in range(nx_w + 1)]
    bot_w = [bot_s[0]] + [bm_water.verts.new((wx0, wy0 + (wy1 - wy0) * (iy / ny_w), wz0)) for iy in range(1, ny_w)] + [bot_n[0]]
    bot_e = [bot_s[-1]] + [bm_water.verts.new((wx1, wy0 + (wy1 - wy0) * (iy / ny_w), wz0)) for iy in range(1, ny_w)] + [bot_n[-1]]

    # 4 vertical sides (outward normals)
    for ix in range(nx_w):
        bm_water.faces.new([bot_s[ix], bot_s[ix + 1], top_grid[ix + 1][0], top_grid[ix][0]])
        bm_water.faces.new([bot_n[ix + 1], bot_n[ix], top_grid[ix][ny_w], top_grid[ix + 1][ny_w]])
    for iy in range(ny_w):
        bm_water.faces.new([bot_w[iy + 1], bot_w[iy], top_grid[0][iy], top_grid[0][iy + 1]])
        bm_water.faces.new([bot_e[iy], bot_e[iy + 1], top_grid[nx_w][iy + 1], top_grid[nx_w][iy]])

    # Bottom cap (single quad fan or simple strip)
    bm_water.faces.new([bot_s[0], bot_n[0], bot_n[-1], bot_s[-1]])
    bmesh.ops.recalc_face_normals(bm_water, faces=bm_water.faces)
    water_obj = _link_obj("Canal_Jade_Water", bm_water, mats["canal_water"], col)
    _set_smooth(water_obj)


def _bridge_deck_z(y):
    """Graceful classic Jiangnan humpback arch profile along Y centered at BRIDGE_CY = -2.50."""
    dy = abs(y - BRIDGE_CY)
    half_span = 2.86
    if dy >= half_span:
        return STREET_Z
    # Smooth cosine arch rising from STREET_Z (0.42) to crown Z = 1.98
    t = dy / half_span
    return STREET_Z + 1.56 * (0.5 * (1.0 + math.cos(t * math.pi))) ** 0.88


def build_stone_arch_bridge(mats, col):
    """Hero #1: Sculpted Mossy Jiangnan Single-Arch Stone Bridge (青石单孔拱桥)."""
    rng = random.Random(108)
    bm_stone = bmesh.new()
    bm_moss = bmesh.new()

    cx = BRIDGE_CX       # -1.90
    cy = BRIDGE_CY       # -2.50
    half_w = 1.08        # outer stone spandrel half-width -> X in [-2.98, -0.82]
    x0, x1 = cx - half_w, cx + half_w

    # Arch geometry: true semicircular stone arch springing right near water so reflection forms a full circle!
    z_spring = 0.04
    r_in = 1.56          # clear opening Y in [-4.06, -0.94], crown intrados Z = 1.60
    r_out = 1.84         # crown extrados Z = 1.88

    # 1. Solid Stone Bridge Abutments (桥台) extending down to riverbed
    for side in (-1, 1):
        # Inner edge at y = cy + side * r_in, outer into bank
        y_a0 = cy + side * (r_in - 0.02)
        y_a1 = cy + side * 2.22
        ym = 0.5 * (y_a0 + y_a1)
        yl = abs(y_a1 - y_a0)
        _add_beveled_box(bm_stone, (cx, ym, -0.52), (half_w * 2.0 + 0.14, yl, 1.18), bevel_w=0.015)
        # Stepped waterline stone footing (protects abutment & catches moss!)
        y_foot = cy + side * (r_in + 0.12)
        _add_beveled_box(bm_stone, (cx, y_foot, -0.26), (half_w * 2.22, 0.52, 0.62), bevel_w=0.014)

    # 2. 21 Individual Sculpted Wedge Voussoir Stones (拱券石) + Central Protruding Keystone
    n_vous = 21
    for i in range(n_vous):
        a0 = math.pi * (i / n_vous)
        a1 = math.pi * ((i + 1) / n_vous)
        is_key = (i == n_vous // 2)
        ro = r_out + (0.045 if is_key else 0.0)
        ri = r_in
        # Outer decorative face voussoir stones on BOTH west (x0) and east (x1) faces, plus recessed barrel-vault center
        pts = [
            (cy - ri * math.cos(a0), z_spring + ri * math.sin(a0)),
            (cy - ro * math.cos(a0), z_spring + ro * math.sin(a0)),
            (cy - ro * math.cos(a1), z_spring + ro * math.sin(a1)),
            (cy - ri * math.cos(a1), z_spring + ri * math.sin(a1)),
        ]
        # Full-width voussoir arch stone with slight proud projection on exterior faces
        pad_x = 0.032 if is_key else 0.016
        _add_prism_from_2d(bm_stone, pts, x0 - pad_x, x1 + pad_x, bevel_w=0.009)

    # 3. Spandrel Fill Masonry Walls (桥侧石墙) on both sides between arch extrados & curved deck
    # Slice along Y into crisp vertical ashlar courses matching the curved bridge profile!
    n_cols = 28
    y_start = cy - 2.86
    y_end = cy + 2.86
    dy_step = (y_end - y_start) / n_cols
    for k in range(n_cols):
        ya = y_start + k * dy_step
        yb = ya + dy_step
        ym = 0.5 * (ya + yb)
        z_top_a = _bridge_deck_z(ya) - 0.06
        z_top_b = _bridge_deck_z(yb) - 0.06

        # Determine bottom of spandrel at ya and yb (either arch extrados or embankment top)
        def spandrel_bot(yv):
            d = abs(yv - cy)
            if d < r_out - 0.02:
                return z_spring + math.sqrt(max(0.0, (r_out - 0.02) ** 2 - d ** 2))
            return STREET_Z - 0.36

        z_bot_a = spandrel_bot(ya)
        z_bot_b = spandrel_bot(yb)

        if max(z_top_a - z_bot_a, z_top_b - z_bot_b) > 0.03:
            pts = [
                (ya, min(z_bot_a, z_top_a - 0.02)),
                (yb, min(z_bot_b, z_top_b - 0.02)),
                (yb, z_top_b),
                (ya, z_top_a),
            ]
            _add_prism_from_2d(bm_stone, pts, x0 + 0.01, x1 - 0.01, bevel_w=0.006)

    # 4. Graceful Curved Projecting Stone Cornice Stringcourse (桥身弧形腰线石) along both sides
    n_corn = 30
    for k in range(n_corn):
        ya = y_start + (y_end - y_start) * (k / n_corn)
        yb = y_start + (y_end - y_start) * ((k + 1) / n_corn)
        za = _bridge_deck_z(ya)
        zb = _bridge_deck_z(yb)
        pts = [
            (ya, za - 0.12),
            (yb, zb - 0.12),
            (yb, zb + 0.01),
            (ya, za + 0.01),
        ]
        _add_prism_from_2d(bm_stone, pts, x0 - 0.055, x1 + 0.055, bevel_w=0.008)

    # 5. Curved Stone Steps (阶梯桥面) + Wide Central Summit Slab
    # Summit slab: Y in [cy - 0.34, cy + 0.34]
    z_crown = _bridge_deck_z(cy)
    _add_beveled_box(bm_stone, (cx, cy, z_crown - 0.045), (half_w * 2.0 - 0.16, 0.70, 0.11), bevel_w=0.010)

    # 9 crisp beveled bluestone steps descending symmetrically on South (-Y) and North (+Y)
    n_steps = 9
    for side in (-1, 1):
        for s in range(n_steps):
            # y progresses from 0.34 out to 2.86
            d0 = 0.34 + s * (2.52 / n_steps)
            d1 = 0.34 + (s + 1) * (2.52 / n_steps)
            dm = 0.5 * (d0 + d1)
            ys = cy + side * dm
            z_step_top = _bridge_deck_z(cy + side * (d0 + 0.06))
            z_next = _bridge_deck_z(cy + side * d1)
            step_h = max(0.14, z_step_top - z_next + 0.08)
            _add_beveled_box(
                bm_stone,
                (cx, ys, z_step_top - step_h * 0.5),
                (half_w * 2.0 - 0.16, (d1 - d0) + 0.03, step_h),
                bevel_w=0.009,
            )

    # 6. Carved Stone Balustrades (石栏板 + 寻杖 + 望柱 + 莲花柱头 + 抱鼓石) along both edges
    post_ys = [cy - 2.82, cy - 1.92, cy - 0.96, cy, cy + 0.96, cy + 1.92, cy + 2.82]
    rail_h = 0.68

    for side_x in (x0 + 0.08, x1 - 0.08):
        # 7 Carved Newel Posts (望柱) with double-ring collar & sculpted lotus-bud finial (莲花柱头)
        for py in post_ys:
            pz = _bridge_deck_z(py)
            # Square base plinth
            _add_beveled_box(bm_stone, (side_x, py, pz + 0.06), (0.18, 0.18, 0.14), bevel_w=0.010)
            # Tapered square post shaft
            _add_beveled_box(bm_stone, (side_x, py, pz + rail_h * 0.52), (0.145, 0.145, rail_h * 0.88), bevel_w=0.010)
            # Collar molding below finial
            _add_beveled_box(bm_stone, (side_x, py, pz + rail_h + 0.03), (0.175, 0.175, 0.055), bevel_w=0.008)
            # Sculpted Lotus-Bud Finial (莲花柱头 — faceted octagonal bud!)
            ret_f = bmesh.ops.create_uvsphere(bm_stone, u_segments=10, v_segments=8, radius=0.078)
            fverts = ret_f["verts"]
            for v in fverts:
                # Taper top into lotus bud point!
                if v.co.z > 0:
                    t_bud = v.co.z / 0.078
                    scale_xy = 1.0 - 0.45 * (t_bud ** 1.4)
                    v.co.x *= scale_xy
                    v.co.y *= scale_xy
                    v.co.z *= 1.48
                else:
                    v.co.z *= 0.85
                v.co += Vector((side_x, py, pz + rail_h + 0.13))

        # Carved Stone Parapet Panels (石栏板) & Rounded Stone Handrail (寻杖) between every post pair
        for idx in range(len(post_ys) - 1):
            ya = post_ys[idx] + 0.07
            yb = post_ys[idx + 1] - 0.07
            za = _bridge_deck_z(ya)
            zb = _bridge_deck_z(yb)

            # Main recessed panel wall
            pts_panel = [
                (ya, za + 0.04),
                (yb, zb + 0.04),
                (yb, zb + rail_h - 0.07),
                (ya, za + rail_h - 0.07),
            ]
            _add_prism_from_2d(bm_stone, pts_panel, side_x - 0.048, side_x + 0.048, bevel_w=0.006)

            # Outer carved relief frame molding (border bead around recessed stone panel)
            pts_trim_bot = [
                (ya, za + 0.02),
                (yb, zb + 0.02),
                (yb, zb + 0.14),
                (ya, za + 0.14),
            ]
            _add_prism_from_2d(bm_stone, pts_trim_bot, side_x - 0.068, side_x + 0.068, bevel_w=0.007)

            # Rounded top stone handrail beam (寻杖)
            pts_rail = [
                (ya - 0.02, za + rail_h - 0.09),
                (yb + 0.02, zb + rail_h - 0.09),
                (yb + 0.02, zb + rail_h + 0.03),
                (ya - 0.02, za + rail_h + 0.03),
            ]
            _add_prism_from_2d(bm_stone, pts_rail, side_x - 0.082, side_x + 0.082, bevel_w=0.015)

        # Traditional Swept Scroll Drum-Stones (抱鼓石) flanking both bridge entrances
        for end_dir in (-1, 1):
            ey = cy + end_dir * 3.04
            ez = STREET_Z
            # Swept base pedestal
            _add_beveled_box(bm_stone, (side_x, ey, ez + 0.16), (0.18, 0.34, 0.34), bevel_w=0.015)
            # Carved circular stone drum wheel on end!
            ret_d = bmesh.ops.create_cone(
                bm_stone,
                cap_ends=True,
                cap_tris=False,
                segments=16,
                radius1=0.145,
                radius2=0.145,
                depth=0.14,
            )
            m_d = Matrix.Translation((side_x, ey + end_dir * 0.05, ez + 0.28)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            bmesh.ops.transform(bm_stone, matrix=m_d, verts=ret_d["verts"])

    _link_obj("Hero_Stone_Arch_Bridge", bm_stone, mats["bridge_stone"], col)

    # 7. Organic Damp Moss Cushions hugging bridge waterline, arch springing & canal walls
    moss_spots = []
    # Bridge abutments & springing lines
    for sx in (x0 - 0.04, x1 + 0.04):
        for side in (-1, 1):
            for k in range(10):
                my = cy + side * (r_in - 0.03 + k * 0.08)
                mz = rng.uniform(0.01, 0.32)
                moss_spots.append((sx + rng.uniform(-0.04, 0.04), my, mz, rng.uniform(0.06, 0.14)))
    # Along both canal embankment waterlines
    for bank_y in (CANAL_Y_NORTH - 0.02, CANAL_Y_SOUTH + 0.02):
        for _ in range(42):
            mx = rng.uniform(-5.7, 5.7)
            if bank_y > -1.0 and (-0.55 < mx < 0.95):
                continue
            mz = rng.uniform(-0.02, 0.24)
            moss_spots.append((mx, bank_y, mz, rng.uniform(0.06, 0.16)))
    # Subtle moss tufts along bridge step outer edges
    for sx in (x0 + 0.18, x1 - 0.18):
        for k in range(14):
            my = rng.uniform(cy - 2.75, cy + 2.75)
            mz = _bridge_deck_z(my) + 0.01
            moss_spots.append((sx, my, mz, rng.uniform(0.04, 0.085)))

    for (mx, my, mz, rad) in moss_spots:
        ret = bmesh.ops.create_icosphere(bm_moss, subdivisions=2, radius=rad)
        vs = ret["verts"]
        for v in vs:
            v.co.x *= rng.uniform(0.85, 1.45)
            v.co.y *= rng.uniform(0.85, 1.45)
            v.co.z *= rng.uniform(0.32, 0.55)
            v.co += Vector((mx, my, mz))
    moss_obj = _link_obj("Bridge_And_Canal_Moss", bm_moss, mats["moss_velvet"], col)
    _set_smooth(moss_obj)
