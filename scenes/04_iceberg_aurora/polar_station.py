"""Cozy Above-Water Arctic Research Station, Expedition Vehicles, Moored Zodiac & Standing Penguins.

Round 2 Refinements:
- Relocated trail flags cleanly to cove flanks so ZERO poles obstruct dome entrance, Snowcat, or penguins!
- Shifted Camp Lantern Post neatly left of cabin stairs so access steps are 100% unobstructed!
- Upgraded Snowcat cockpit with recessed dark interior, glowing amber instrument dash & tinted glass panes
  (eliminates flat glowing white windshield rectangle!).
- Upgraded Polar Research Cabin right wall (+X, hero element in `alt`!) with technical polar cladding ribs,
  asymmetric observation window + porthole, insulated heat-exchanger locker with copper pipes & roof ladder!
- Boosted cozy 2500K warm amber tungsten lights spilling richly onto the snow around the dome, stairs & Snowcat!
"""

from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

from iceberg_mass import get_snow_height


def _finish_bm(
    name: str,
    bm: bmesh.types.BMesh,
    col: bpy.types.Collection,
    mats: list[bpy.types.Material],
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    smooth: bool = False,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler((0.0, 0.0, rotation_z), "XYZ")
    col.objects.link(obj)
    return obj


def _add_box(bm: bmesh.types.BMesh, center: Vector, size: Vector, mat_idx: int = 0, rot: Matrix | None = None) -> list[bmesh.types.BMFace]:
    m = Matrix.Translation(center)
    if rot is not None:
        m = m @ rot
    m = m @ Matrix.Diagonal((size.x, size.y, size.z, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    faces = list({f for v in res["verts"] for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
    return faces


def _add_cyl(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float | None = None,
    segs: int = 12,
    mat_idx: int = 0,
    cap: bool = True,
) -> None:
    if r1 is None:
        r1 = r0
    vec = p1 - p0
    length = vec.length
    if length < 1e-6:
        return
    mid = (p0 + p1) * 0.5
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
    m = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=m,
    )
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def _add_uv_quad(
    bm: bmesh.types.BMesh,
    uv_layer,
    p0: Vector,
    p1: Vector,
    p2: Vector,
    p3: Vector,
    mat_idx: int,
) -> None:
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    v2 = bm.verts.new(p2)
    v3 = bm.verts.new(p3)
    f = bm.faces.new((v0, v1, v2, v3))
    f.material_index = mat_idx
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv


def _add_warm_point_light(
    col: bpy.types.Collection,
    name: str,
    loc: Vector,
    energy: float,
    color: tuple[float, float, float] = (1.0, 0.52, 0.14),
    radius: float = 0.24,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.visible_camera = False
    lo.visible_transmission = False
    lo.visible_glossy = False
    col.objects.link(lo)
    return lo


# ==============================================================================
# 1. INTERNATIONAL-ORANGE GEODESIC EXPEDITION DOME TENT
# ==============================================================================
def build_geodesic_dome_tent(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    cx, cy = -1.62, 0.72
    yaw = math.radians(-24.0)
    z0 = get_snow_height(cx, cy) - 0.04
    radius = 1.05

    bm = bmesh.new()
    # Materials: 0=dome_orange, 1=dome_strut, 2=timber, 3=warm_window_glow, 4=interior_warm, 5=window_glass
    _add_cyl(bm, Vector((0, 0, -0.10)), Vector((0, 0, 0.10)), radius + 0.12, radius + 0.08, segs=12, mat_idx=2)
    _add_cyl(bm, Vector((0, 0, 0.08)), Vector((0, 0, 0.14)), radius + 0.04, radius + 0.04, segs=12, mat_idx=1)

    bm_ico = bmesh.new()
    bmesh.ops.create_icosphere(bm_ico, subdivisions=2, radius=radius)
    to_del = [v for v in bm_ico.verts if v.co.z < -0.32]
    bmesh.ops.delete(bm_ico, geom=to_del, context="VERTS")
    for v in bm_ico.verts:
        if v.co.z < 0.02:
            v.co.z = 0.0
            xy_l = math.hypot(v.co.x, v.co.y)
            if xy_l > 1e-4:
                v.co.x *= radius / xy_l
                v.co.y *= radius / xy_l
        v.co.z += 0.12

    vert_map = {}
    for v in bm_ico.verts:
        vert_map[v.index] = bm.verts.new(v.co)
    bm_ico.verts.ensure_lookup_table()
    strut_edges = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm_ico.edges]

    for f in bm_ico.faces:
        nf = bm.faces.new([vert_map[v.index] for v in f.verts])
        fc = f.calc_center_median()
        ang = math.atan2(fc.y, fc.x)
        is_window = (0.36 < fc.z < 0.86) and (
            abs(ang + math.pi * 0.5) < 0.48
            or abs(ang + math.pi * 0.18) < 0.26
            or abs(ang + math.pi * 0.84) < 0.25
        )
        nf.material_index = 3 if is_window else 0
    bm_ico.free()

    for p0, p1 in strut_edges:
        out_dir = ((p0 + p1) * 0.5 - Vector((0, 0, 0.12))).normalized()
        _add_cyl(bm, p0 + out_dir * 0.015, p1 + out_dir * 0.015, 0.017, 0.017, segs=6, mat_idx=1)

    _add_cyl(bm, Vector((0, 0, radius + 0.10)), Vector((0, 0, radius + 0.20)), 0.22, 0.14, segs=10, mat_idx=1)

    # Zippered Expedition Vestibule Tunnel with recessed cozy warm interior!
    vest_y0, vest_y1 = -0.78, -1.42
    arch_pts = [
        (-0.36, 0.12),
        (-0.34, 0.48),
        (-0.22, 0.74),
        (0.0, 0.84),
        (0.22, 0.74),
        (0.34, 0.48),
        (0.36, 0.12),
    ]
    r_back = [bm.verts.new((px, vest_y0, pz)) for px, pz in arch_pts]
    r_front = [bm.verts.new((px * 0.90, vest_y1, pz * 0.94)) for px, pz in arch_pts]
    for i in range(len(arch_pts) - 1):
        bm.faces.new((r_back[i], r_front[i], r_front[i + 1], r_back[i + 1])).material_index = 0
    for yy, sc in ((vest_y1, 0.91), (0.5 * (vest_y0 + vest_y1), 0.96)):
        for i in range(len(arch_pts) - 1):
            p0 = Vector((arch_pts[i][0] * sc, yy, arch_pts[i][1] * (0.95 if yy == vest_y1 else 0.98)))
            p1 = Vector((arch_pts[i + 1][0] * sc, yy, arch_pts[i + 1][1] * (0.95 if yy == vest_y1 else 0.98)))
            _add_cyl(bm, p0, p1, 0.020, 0.020, segs=6, mat_idx=1)

    # Recessed warm timber interior + cozy glowing amber lantern inside vestibule doorway (rich honey-gold, NOT white!)
    door_in = [bm.verts.new((px * 0.80, vest_y1 + 0.26, pz * 0.86)) for px, pz in arch_pts]
    bm.faces.new(door_in).material_index = 4
    # Hanging amber lantern bulb inside vestibule arch
    _add_cyl(bm, Vector((0.0, vest_y1 + 0.12, 0.76)), Vector((0.0, vest_y1 + 0.12, 0.62)), 0.012, 0.012, segs=6, mat_idx=1)
    _add_cyl(bm, Vector((0.0, vest_y1 + 0.12, 0.62)), Vector((0.0, vest_y1 + 0.12, 0.48)), 0.068, 0.058, segs=10, mat_idx=3)
    # Rolled dark zipper flaps
    _add_cyl(bm, Vector((-0.31, vest_y1 - 0.02, 0.14)), Vector((-0.26, vest_y1 - 0.02, 0.68)), 0.044, 0.036, segs=8, mat_idx=1)
    _add_cyl(bm, Vector((0.31, vest_y1 - 0.02, 0.14)), Vector((0.26, vest_y1 - 0.02, 0.68)), 0.044, 0.036, segs=8, mat_idx=1)
    _add_box(bm, Vector((0.0, vest_y1 - 0.06, 0.08)), Vector((0.76, 0.24, 0.10)), mat_idx=2)

    dome_obj = _finish_bm(
        "Expedition_Geodesic_Dome",
        bm,
        col,
        [
            mats["dome_orange"],
            mats["dome_strut"],
            mats["timber"],
            mats["warm_window_glow"],
            mats["interior_warm"],
            mats["window_glass"],
        ],
        location=(cx, cy, z0),
        rotation_z=yaw,
        smooth=False,
    )

    rot_m = Matrix.Rotation(yaw, 4, "Z")
    vest_world = Vector((cx, cy, z0)) + (rot_m @ Vector((0.0, vest_y1 - 0.22, 0.48)))
    _add_warm_point_light(col, "Dome_Vestibule_WarmLight", vest_world, energy=125.0, color=(1.0, 0.50, 0.12), radius=0.28)
    dome_halo = Vector((cx, cy, z0)) + (rot_m @ Vector((-0.30, -0.60, 0.85)))
    _add_warm_point_light(col, "Dome_Glow_WarmLight", dome_halo, energy=62.0, color=(1.0, 0.42, 0.08), radius=0.50)

    return dome_obj


# ==============================================================================
# 2. ELEVATED YELLOW-AND-WHITE MODULAR POLAR RESEARCH CABIN + SOLAR + SIGN
# ==============================================================================
def build_polar_research_cabin(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    cx, cy = 1.05, 0.88
    yaw = math.radians(-38.0)
    rot_m = Matrix.Rotation(yaw, 4, "Z")
    z_base = get_snow_height(cx, cy)
    deck_z = 0.66

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Materials:
    # 0=cabin_yellow, 1=cabin_white, 2=steel_dark, 3=steel_galv, 4=timber,
    # 5=interior_warm, 6=window_glass, 7=warm_lamp, 8=red_beacon, 9=solar_panel,
    # 10=station_sign, 11=monitor_emit, 12=warm_window_glow, 13=copper_pipe
    mat_list = [
        mats["cabin_yellow"],
        mats["cabin_white"],
        mats["steel_dark"],
        mats["steel_galv"],
        mats["timber"],
        mats["interior_warm"],
        mats["window_glass"],
        mats["warm_lamp"],
        mats["red_beacon"],
        mats["solar_panel"],
        mats["station_sign"],
        mats["monitor_emit"],
        mats["warm_window_glow"],
        mats["copper_pipe"],
    ]

    w, d, h = 2.48, 1.80, 1.48

    # 1. Steel Stilts & Bracing
    stilt_xy = [(-1.05, -0.78), (1.05, -0.78), (-1.05, 0.78), (1.05, 0.78), (0.0, -0.78), (0.0, 0.78)]
    for sx, sy in stilt_xy:
        wpos = Vector((cx, cy, 0.0)) + (rot_m @ Vector((sx, sy, 0.0)))
        foot_z = get_snow_height(wpos.x, wpos.y) - z_base
        _add_cyl(bm, Vector((sx, sy, foot_z - 0.25)), Vector((sx, sy, deck_z)), 0.068, 0.068, segs=8, mat_idx=2)
        _add_box(bm, Vector((sx, sy, foot_z + 0.03)), Vector((0.26, 0.26, 0.08)), mat_idx=3)

    brace_pairs = [
        (Vector((-1.05, -0.78, 0.06)), Vector((0.0, -0.78, deck_z - 0.04))),
        (Vector((0.0, -0.78, 0.06)), Vector((1.05, -0.78, deck_z - 0.04))),
        (Vector((-1.05, -0.78, 0.06)), Vector((-1.05, 0.78, deck_z - 0.04))),
        (Vector((1.05, -0.78, 0.06)), Vector((1.05, 0.78, deck_z - 0.04))),
    ]
    for bp0, bp1 in brace_pairs:
        _add_cyl(bm, bp0, bp1, 0.026, 0.026, segs=6, mat_idx=3)

    _add_box(bm, Vector((0.0, 0.0, deck_z - 0.05)), Vector((w + 0.14, d + 0.16, 0.14)), mat_idx=2)

    # 2. Front Timber Deck Landing & Unobstructed Access Stairs
    deck_y = -d * 0.5 - 0.34
    _add_box(bm, Vector((-0.55, deck_y, deck_z - 0.02)), Vector((1.38, 0.68, 0.08)), mat_idx=4)
    for dx in (-1.18, 0.08):
        wpos = Vector((cx, cy, 0.0)) + (rot_m @ Vector((dx, deck_y - 0.26, 0.0)))
        fz = get_snow_height(wpos.x, wpos.y) - z_base
        _add_cyl(bm, Vector((dx, deck_y - 0.26, fz - 0.22)), Vector((dx, deck_y - 0.26, deck_z)), 0.048, 0.048, segs=8, mat_idx=2)
    for dx in (-1.20, 0.10):
        _add_cyl(bm, Vector((dx, deck_y - 0.28, deck_z)), Vector((dx, deck_y - 0.28, deck_z + 0.64)), 0.024, 0.024, segs=6, mat_idx=3)
    _add_cyl(bm, Vector((-1.20, deck_y - 0.28, deck_z + 0.64)), Vector((-1.20, -d * 0.5, deck_z + 0.64)), 0.024, 0.024, segs=6, mat_idx=3)
    _add_cyl(bm, Vector((0.10, deck_y - 0.28, deck_z + 0.64)), Vector((0.10, -d * 0.5, deck_z + 0.64)), 0.024, 0.024, segs=6, mat_idx=3)
    _add_cyl(bm, Vector((-1.20, deck_y - 0.28, deck_z + 0.64)), Vector((-0.68, deck_y - 0.28, deck_z + 0.64)), 0.024, 0.024, segs=6, mat_idx=3)

    n_steps = 5
    stair_x = -0.30
    stair_w = 0.72
    w_bot = Vector((cx, cy, 0.0)) + (rot_m @ Vector((stair_x, deck_y - 1.05, 0.0)))
    z_stair_bot = get_snow_height(w_bot.x, w_bot.y) - z_base
    for si in range(n_steps):
        t = (si + 0.5) / n_steps
        sy = (deck_y - 0.34) - t * 0.78
        sz = deck_z * (1.0 - t) + z_stair_bot * t
        _add_box(bm, Vector((stair_x, sy, sz)), Vector((stair_w, 0.20, 0.05)), mat_idx=4)
    for sx in (stair_x - stair_w * 0.5, stair_x + stair_w * 0.5):
        p_top = Vector((sx, deck_y - 0.28, deck_z))
        p_bot = Vector((sx, deck_y - 1.12, z_stair_bot - 0.05))
        _add_cyl(bm, p_top, p_bot, 0.030, 0.030, segs=6, mat_idx=2)
        _add_cyl(bm, p_top + Vector((0, 0, 0.64)), p_bot + Vector((0, 0, 0.64)), 0.022, 0.022, segs=6, mat_idx=3)
        _add_cyl(bm, p_bot, p_bot + Vector((0, 0, 0.64)), 0.022, 0.022, segs=6, mat_idx=3)

    # 3. Main Polar Research Cabin Shell
    z_bot = deck_z + 0.02
    z_mid = z_bot + 0.68
    z_top = z_bot + h

    _add_box(bm, Vector((0.0, 0.0, z_bot + 0.05)), Vector((w - 0.16, d - 0.16, 0.10)), mat_idx=4)
    _add_box(bm, Vector((0.0, d * 0.5 - 0.10, z_bot + h * 0.5)), Vector((w - 0.12, 0.14, h - 0.08)), mat_idx=5)
    _add_box(bm, Vector((-w * 0.5 + 0.08, 0.0, z_bot + h * 0.5)), Vector((0.14, d - 0.12, h - 0.08)), mat_idx=5)
    _add_box(bm, Vector((w * 0.5 - 0.08, 0.0, z_bot + h * 0.5)), Vector((0.14, d - 0.12, h - 0.08)), mat_idx=5)
    _add_box(bm, Vector((0.0, 0.0, z_top - 0.08)), Vector((w - 0.08, d - 0.08, 0.16)), mat_idx=1)

    _add_box(bm, Vector((0.0, 0.0, z_bot + 0.34)), Vector((w, d, 0.66)), mat_idx=0)
    upper_h = h - 0.66
    upper_zc = z_mid + upper_h * 0.5
    _add_box(bm, Vector((0.0, d * 0.5 - 0.06, upper_zc)), Vector((w, 0.14, upper_h)), mat_idx=1)
    _add_box(bm, Vector((-w * 0.5 + 0.06, 0.0, upper_zc)), Vector((0.14, d, upper_h)), mat_idx=1)
    _add_box(bm, Vector((w * 0.5 - 0.06, 0.0, upper_zc)), Vector((0.14, d, upper_h)), mat_idx=1)
    _add_box(bm, Vector((0.0, -d * 0.5 + 0.06, z_top - 0.14)), Vector((w, 0.16, 0.28)), mat_idx=1)
    _add_box(bm, Vector((-w * 0.5 + 0.14, -d * 0.5 + 0.06, upper_zc)), Vector((0.28, 0.16, upper_h)), mat_idx=1)
    _add_box(bm, Vector((-0.08, -d * 0.5 + 0.06, upper_zc)), Vector((0.26, 0.16, upper_h)), mat_idx=1)
    _add_box(bm, Vector((w * 0.5 - 0.14, -d * 0.5 + 0.06, upper_zc)), Vector((0.28, 0.16, upper_h)), mat_idx=1)

    for sx in (-w * 0.5 - 0.02, w * 0.5 + 0.02):
        for sy in (-d * 0.5 - 0.02, d * 0.5 + 0.02):
            _add_box(bm, Vector((sx, sy, z_bot + h * 0.5)), Vector((0.10, 0.10, h + 0.06)), mat_idx=2)
    _add_box(bm, Vector((0.0, 0.0, z_mid)), Vector((w + 0.06, d + 0.06, 0.07)), mat_idx=2)
    # Architectural modular cladding seam ribs along lower hull
    for rz in (z_bot + 0.18, z_bot + 0.44):
        _add_box(bm, Vector((0.0, 0.0, rz)), Vector((w + 0.03, d + 0.03, 0.026)), mat_idx=2)

    _add_box(bm, Vector((0.0, 0.0, z_top + 0.05)), Vector((w + 0.08, d + 0.10, 0.10)), mat_idx=1)
    _add_box(bm, Vector((0.0, 0.0, z_top + 0.12)), Vector((w - 0.24, d - 0.24, 0.08)), mat_idx=0)

    # 4. Airlock Door on front-left
    door_x = -0.64
    _add_box(bm, Vector((door_x, -d * 0.5 - 0.01, z_bot + 0.64)), Vector((0.68, 0.09, 1.24)), mat_idx=2)
    _add_box(bm, Vector((door_x, -d * 0.5 - 0.03, z_bot + 0.64)), Vector((0.58, 0.06, 1.14)), mat_idx=0)
    _add_cyl(bm, Vector((door_x, -d * 0.5 - 0.07, z_bot + 0.88)), Vector((door_x, -d * 0.5 - 0.02, z_bot + 0.88)), 0.17, 0.17, segs=16, mat_idx=2)
    _add_cyl(bm, Vector((door_x, -d * 0.5 - 0.08, z_bot + 0.88)), Vector((door_x, -d * 0.5 - 0.05, z_bot + 0.88)), 0.13, 0.13, segs=16, mat_idx=12)
    _add_box(bm, Vector((door_x, -d * 0.5 - 0.08, z_top - 0.16)), Vector((0.24, 0.12, 0.09)), mat_idx=2)
    _add_box(bm, Vector((door_x, -d * 0.5 - 0.09, z_top - 0.20)), Vector((0.18, 0.08, 0.06)), mat_idx=7)

    # 5. Panoramic Observation Window & Interior Research Desk + Telemetry Monitor
    win_x, win_w, win_h = 0.52, 0.94, 0.52
    win_zc = z_mid + 0.30
    _add_box(bm, Vector((win_x, -d * 0.5 - 0.02, win_zc + win_h * 0.5)), Vector((win_w + 0.10, 0.12, 0.06)), mat_idx=2)
    _add_box(bm, Vector((win_x, -d * 0.5 - 0.02, win_zc - win_h * 0.5)), Vector((win_w + 0.10, 0.12, 0.06)), mat_idx=2)
    _add_box(bm, Vector((win_x - win_w * 0.5, -d * 0.5 - 0.02, win_zc)), Vector((0.06, 0.12, win_h + 0.06)), mat_idx=2)
    _add_box(bm, Vector((win_x + win_w * 0.5, -d * 0.5 - 0.02, win_zc)), Vector((0.06, 0.12, win_h + 0.06)), mat_idx=2)
    _add_box(bm, Vector((win_x, -d * 0.5 + 0.02, win_zc)), Vector((win_w - 0.04, 0.02, win_h - 0.04)), mat_idx=6)

    _add_box(bm, Vector((0.46, -0.35, z_mid + 0.02)), Vector((1.15, 0.55, 0.06)), mat_idx=4)
    mon_cx, mon_cy, mon_cz = 0.52, -0.18, z_mid + 0.28
    _add_box(bm, Vector((mon_cx, mon_cy + 0.03, mon_cz)), Vector((0.56, 0.05, 0.36)), mat_idx=2)
    _add_uv_quad(
        bm,
        uv_layer,
        Vector((mon_cx - 0.25, mon_cy, mon_cz - 0.15)),
        Vector((mon_cx + 0.25, mon_cy, mon_cz - 0.15)),
        Vector((mon_cx + 0.25, mon_cy, mon_cz + 0.15)),
        Vector((mon_cx - 0.25, mon_cy, mon_cz + 0.15)),
        mat_idx=11,
    )
    _add_box(bm, Vector((0.35, -0.25, z_top - 0.19)), Vector((0.72, 0.14, 0.05)), mat_idx=7)

    # 5b. Detailed Technical Polar Engineering on Right Wall (+X, hero face in `alt`!)
    # Replace symmetric "two-eye" portholes with an asymmetric rectangular lab window with snow hood +
    # insulated heat-exchanger equipment box + copper thermal conduits + vertical steel roof-access ladder!
    rx_w = w * 0.5 + 0.02
    # Rectangular multi-pane warm lab window on forward-right wall (y = -0.26)
    _add_box(bm, Vector((rx_w, -0.26, win_zc)), Vector((0.09, 0.78, 0.44)), mat_idx=2)
    _add_box(bm, Vector((rx_w + 0.02, -0.26, win_zc)), Vector((0.05, 0.68, 0.34)), mat_idx=12)
    _add_box(bm, Vector((rx_w + 0.03, -0.26, win_zc)), Vector((0.05, 0.04, 0.36)), mat_idx=2)  # center mullion
    # Sloped storm-snow hood over right window
    _add_box(bm, Vector((rx_w + 0.08, -0.26, win_zc + 0.26)), Vector((0.18, 0.84, 0.035)), mat_idx=2, rot=Matrix.Rotation(math.radians(16.0), 4, "Y"))
    # Insulated technical heat-exchanger unit & copper conduits on lower right wall
    _add_box(bm, Vector((rx_w + 0.10, -0.28, z_bot + 0.34)), Vector((0.20, 0.56, 0.42)), mat_idx=3)
    for gy in (-0.44, -0.28, -0.12):
        _add_box(bm, Vector((rx_w + 0.205, gy, z_bot + 0.34)), Vector((0.02, 0.09, 0.30)), mat_idx=2)
    for py_c in (0.04, 0.14):
        _add_cyl(bm, Vector((rx_w + 0.08, py_c, z_bot + 0.16)), Vector((rx_w + 0.08, py_c, z_top - 0.12)), 0.022, 0.022, segs=8, mat_idx=13)
    # Steel roof-access ladder mounted vertically along rear-right corner (+X, y = +0.52)
    for ly in (0.36, 0.68):
        _add_cyl(bm, Vector((rx_w + 0.11, ly, z_bot - 0.06)), Vector((rx_w + 0.11, ly, z_top + 0.18)), 0.018, 0.018, segs=6, mat_idx=3)
    for rung_i in range(6):
        rz = z_bot + 0.12 + rung_i * 0.24
        _add_cyl(bm, Vector((rx_w + 0.11, 0.36, rz)), Vector((rx_w + 0.11, 0.68, rz)), 0.013, 0.013, segs=6, mat_idx=3)
    # Left wall (-X) warm porthole window
    lx_w = -w * 0.5 - 0.02
    _add_cyl(bm, Vector((lx_w - 0.03, -0.10, win_zc)), Vector((lx_w + 0.04, -0.10, win_zc)), 0.22, 0.22, segs=16, mat_idx=2)
    _add_cyl(bm, Vector((lx_w - 0.04, -0.10, win_zc)), Vector((lx_w + 0.02, -0.10, win_zc)), 0.16, 0.16, segs=16, mat_idx=12)

    # 6. Crisp PIL Station Plaque ("ARCTIC-09 · 极光观测站")
    plaque_w, plaque_h = 1.38, 0.52
    plaque_cx, plaque_y, plaque_z = 0.22, -d * 0.5 - 0.08, z_top + 0.24
    _add_box(bm, Vector((plaque_cx, plaque_y + 0.04, plaque_z)), Vector((plaque_w + 0.08, 0.07, plaque_h + 0.07)), mat_idx=2)
    _add_cyl(bm, Vector((plaque_cx - 0.48, plaque_y + 0.06, z_top)), Vector((plaque_cx - 0.48, plaque_y + 0.06, plaque_z - 0.10)), 0.028, 0.028, segs=6, mat_idx=2)
    _add_cyl(bm, Vector((plaque_cx + 0.48, plaque_y + 0.06, z_top)), Vector((plaque_cx + 0.48, plaque_y + 0.06, plaque_z - 0.10)), 0.028, 0.028, segs=6, mat_idx=2)
    _add_uv_quad(
        bm,
        uv_layer,
        Vector((plaque_cx - plaque_w * 0.5, plaque_y, plaque_z - plaque_h * 0.5)),
        Vector((plaque_cx + plaque_w * 0.5, plaque_y, plaque_z - plaque_h * 0.5)),
        Vector((plaque_cx + plaque_w * 0.5, plaque_y, plaque_z + plaque_h * 0.5)),
        Vector((plaque_cx - plaque_w * 0.5, plaque_y, plaque_z + plaque_h * 0.5)),
        mat_idx=10,
    )
    _add_box(bm, Vector((plaque_cx, plaque_y - 0.08, plaque_z + plaque_h * 0.5 + 0.04)), Vector((plaque_w * 0.82, 0.14, 0.03)), mat_idx=2)
    _add_box(bm, Vector((plaque_cx, plaque_y - 0.08, plaque_z + plaque_h * 0.5 + 0.02)), Vector((plaque_w * 0.72, 0.06, 0.02)), mat_idx=7)

    # 7. Angled Roof Solar Panel Array, Exhaust Chimney & Red Beacon
    sp_rot = Matrix.Rotation(math.radians(-26.0), 4, "X")
    for sx in (-0.56, 0.36):
        panel_c = Vector((sx, 0.28, z_top + 0.32))
        _add_cyl(bm, Vector((sx - 0.25, 0.14, z_top + 0.10)), Vector((sx - 0.25, 0.14, z_top + 0.24)), 0.022, 0.022, segs=6, mat_idx=3)
        _add_cyl(bm, Vector((sx + 0.25, 0.44, z_top + 0.10)), Vector((sx + 0.25, 0.44, z_top + 0.38)), 0.022, 0.022, segs=6, mat_idx=3)
        _add_box(bm, panel_c, Vector((0.84, 0.68, 0.045)), mat_idx=3, rot=sp_rot)
        hw, hd = 0.39, 0.31
        pts = [
            panel_c + (sp_rot @ Vector((-hw, -hd, 0.026))),
            panel_c + (sp_rot @ Vector((hw, -hd, 0.026))),
            panel_c + (sp_rot @ Vector((hw, hd, 0.026))),
            panel_c + (sp_rot @ Vector((-hw, hd, 0.026))),
        ]
        _add_uv_quad(bm, uv_layer, pts[0], pts[1], pts[2], pts[3], mat_idx=9)

    _add_cyl(bm, Vector((-0.96, 0.45, z_top + 0.06)), Vector((-0.96, 0.45, z_top + 0.62)), 0.068, 0.062, segs=12, mat_idx=3)
    _add_cyl(bm, Vector((-0.96, 0.45, z_top + 0.62)), Vector((-0.96, 0.45, z_top + 0.72)), 0.12, 0.04, segs=12, mat_idx=2)

    _add_cyl(bm, Vector((1.05, -0.58, z_top + 0.08)), Vector((1.05, -0.58, z_top + 0.28)), 0.026, 0.026, segs=8, mat_idx=2)
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.068, matrix=Matrix.Translation(Vector((1.05, -0.58, z_top + 0.33))))
    for v in bm.verts[-98:]:
        for f in v.link_faces:
            f.material_index = 8

    cabin_obj = _finish_bm("Polar_Research_Cabin", bm, col, mat_list, location=(cx, cy, z_base), rotation_z=yaw, smooth=False)

    # Rich 2500K cozy amber interior, porch & right-side warm spill lights!
    in_light_w = Vector((cx, cy, z_base)) + (rot_m @ Vector((0.40, -0.35, z_mid + 0.35)))
    _add_warm_point_light(col, "Cabin_Interior_WarmLight", in_light_w, energy=165.0, color=(1.0, 0.56, 0.16), radius=0.28)
    porch_light_w = Vector((cx, cy, z_base)) + (rot_m @ Vector((-0.55, -d * 0.5 - 0.32, z_top - 0.22)))
    _add_warm_point_light(col, "Cabin_Porch_WarmLight", porch_light_w, energy=95.0, color=(1.0, 0.52, 0.14), radius=0.20)
    right_win_w = Vector((cx, cy, z_base)) + (rot_m @ Vector((w * 0.5 + 0.35, -0.26, win_zc)))
    _add_warm_point_light(col, "Cabin_RightWindow_WarmLight", right_win_w, energy=68.0, color=(1.0, 0.52, 0.14), radius=0.24)

    return cabin_obj


# ==============================================================================
# 3. TALL METEOROLOGICAL MAST + SATELLITE DISH + SEPARATE `Weather_Anemometer`
# ==============================================================================
def build_weather_mast_and_anemometer(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    mx, my = 2.65, 1.48
    z0 = get_snow_height(mx, my)
    mast_h = 2.68

    bm = bmesh.new()
    _add_box(bm, Vector((0, 0, -0.05)), Vector((0.52, 0.52, 0.24)), mat_idx=1)

    leg_r = 0.13
    legs = [(leg_r * math.cos(math.radians(a)), leg_r * math.sin(math.radians(a))) for a in (0, 120, 240)]
    for lx, ly in legs:
        _add_cyl(bm, Vector((lx, ly, 0.0)), Vector((lx * 0.55, ly * 0.55, mast_h)), 0.018, 0.014, segs=6, mat_idx=0)

    n_bays = 7
    for bi in range(n_bays):
        t0, t1 = bi / n_bays, (bi + 1) / n_bays
        s0, s1 = 1.0 - 0.45 * t0, 1.0 - 0.45 * t1
        z_a, z_b = t0 * mast_h, t1 * mast_h
        for k in range(3):
            nk = (k + 1) % 3
            p0 = Vector((legs[k][0] * s0, legs[k][1] * s0, z_a))
            p1 = Vector((legs[nk][0] * s0, legs[nk][1] * s0, z_a))
            p2 = Vector((legs[nk][0] * s1, legs[nk][1] * s1, z_b))
            _add_cyl(bm, p0, p1, 0.011, 0.011, segs=5, mat_idx=0)
            _add_cyl(bm, p0, p2, 0.009, 0.009, segs=5, mat_idx=0)

    _add_cyl(bm, Vector((0, 0, mast_h - 0.12)), Vector((0, 0, mast_h + 0.36)), 0.020, 0.016, segs=8, mat_idx=1)

    # White Parabolic Satellite Dish angled nicely so visible in BOTH `hero`/`close1` AND `alt`!
    dish_pos = Vector((-0.24, -0.26, 1.72))
    _add_cyl(bm, Vector((0, 0, 1.72)), dish_pos, 0.022, 0.022, segs=6, mat_idx=1)
    dish_dir = Vector((-0.55, -0.68, 0.48)).normalized()
    dish_q = Vector((0, 0, 1)).rotation_difference(dish_dir).to_matrix().to_4x4()
    dish_m = Matrix.Translation(dish_pos) @ dish_q

    n_u = 18
    dish_r = 0.44
    d_rings = []
    for ir in range(5):
        fr = ir / 4.0
        rr = max(0.03, dish_r * fr)
        zz = 0.14 * (fr * fr)
        d_rings.append([bm.verts.new(dish_m @ Vector((math.cos(2.0 * math.pi * iu / n_u) * rr, math.sin(2.0 * math.pi * iu / n_u) * rr, zz))) for iu in range(n_u)])
    for ir in range(len(d_rings) - 1):
        for iu in range(n_u):
            ni = (iu + 1) % n_u
            f = bm.faces.new((d_rings[ir][iu], d_rings[ir + 1][iu], d_rings[ir + 1][ni], d_rings[ir][ni]))
            f.material_index = 2
            f.smooth = True
    horn_tip = dish_m @ Vector((0, 0, 0.35))
    for k in range(3):
        a = math.radians(k * 120 + 25)
        base_p = dish_m @ Vector((math.cos(a) * dish_r * 0.85, math.sin(a) * dish_r * 0.85, 0.10))
        _add_cyl(bm, base_p, horn_tip, 0.008, 0.006, segs=5, mat_idx=1)
    _add_cyl(bm, horn_tip, dish_m @ Vector((0, 0, 0.28)), 0.036, 0.024, segs=8, mat_idx=1)

    _add_cyl(bm, Vector((-0.34, 0, 2.30)), Vector((0.34, 0, 2.30)), 0.014, 0.014, segs=6, mat_idx=0)
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.054, matrix=Matrix.Translation(Vector((0.34, 0, 2.36))))
    for v in bm.verts[-62:]:
        for f in v.link_faces:
            f.material_index = 3

    for a_deg in (30, 155, 275):
        a = math.radians(a_deg)
        gx, gy = math.cos(a) * 0.92, math.sin(a) * 0.92
        gz = get_snow_height(mx + gx, my + gy) - z0
        _add_cyl(bm, Vector((0, 0, 1.95)), Vector((gx, gy, gz - 0.04)), 0.006, 0.006, segs=4, mat_idx=1)

    mast_obj = _finish_bm("Polar_Meteorological_Mast", bm, col, [mats["steel_galv"], mats["steel_dark"], mats["dish_white"], mats["red_beacon"]], location=(mx, my, z0), smooth=False)

    bm_an = bmesh.new()
    _add_cyl(bm_an, Vector((0, 0, -0.05)), Vector((0, 0, 0.08)), 0.036, 0.030, segs=10, mat_idx=1)
    for k in range(3):
        a = math.radians(k * 120.0)
        ca, sa = math.cos(a), math.sin(a)
        tip = Vector((ca * 0.28, sa * 0.28, 0.02))
        _add_cyl(bm_an, Vector((0, 0, 0.02)), tip, 0.010, 0.010, segs=6, mat_idx=0)
        tang = Vector((-sa, ca, 0.0))
        cq = Vector((0, 0, 1)).rotation_difference(tang).to_matrix().to_4x4()
        bmesh.ops.create_uvsphere(bm_an, u_segments=10, v_segments=6, radius=0.068, matrix=Matrix.Translation(tip) @ cq @ Matrix.Diagonal((1.0, 1.0, 0.62, 1.0)))
    for f in bm_an.faces:
        if f.material_index == 0:
            f.material_index = 2
    anem_obj = _finish_bm("Weather_Anemometer", bm_an, col, [mats["steel_galv"], mats["steel_dark"], mats["flag_orange"]], location=(mx, my, z0 + mast_h + 0.36), smooth=True)
    return mast_obj, anem_obj


# ==============================================================================
# 4. RED-AND-BLACK TRACKED POLAR SNOWCAT (REAL RECESSED COCKPIT + AMBER DASH!)
# ==============================================================================
def build_polar_snowcat(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    sx, sy = 0.42, -1.25
    yaw = math.radians(-50.0)
    rot_m = Matrix.Rotation(yaw, 4, "Z")
    z0 = get_snow_height(sx, sy) - 0.02

    bm = bmesh.new()
    # Materials: 0=snowcat_red, 1=rubber_black, 2=steel_dark, 3=steel_galv,
    #            4=cab_glass, 5=headlight_emit, 6=warm_window_glow, 7=flag_orange, 8=interior_warm
    mat_list = [
        mats["snowcat_red"],
        mats["rubber_black"],
        mats["steel_dark"],
        mats["steel_galv"],
        mats["cab_glass"],
        mats["headlight_emit"],
        mats["warm_window_glow"],
        mats["flag_orange"],
        mats["interior_warm"],
    ]

    for side in (-1.0, 1.0):
        tx = side * 0.46
        pts_2d = [(-0.82, 0.24), (-0.62, 0.02), (0.64, 0.02), (0.84, 0.22), (0.76, 0.36), (-0.74, 0.36)]
        tw = 0.26
        left_v = [bm.verts.new((tx - tw * 0.5, py, pz)) for py, pz in pts_2d]
        right_v = [bm.verts.new((tx + tw * 0.5, py, pz)) for py, pz in pts_2d]
        bm.faces.new(left_v).material_index = 1
        bm.faces.new(list(reversed(right_v))).material_index = 1
        for i in range(len(pts_2d)):
            ni = (i + 1) % len(pts_2d)
            bm.faces.new((left_v[i], right_v[i], right_v[ni], left_v[ni])).material_index = 1
        for cy in (-0.68, -0.44, -0.20, 0.04, 0.28, 0.52, 0.72):
            _add_box(bm, Vector((tx, cy, 0.37)), Vector((tw + 0.03, 0.045, 0.025)), mat_idx=2)
        for wy, wr in ((-0.68, 0.12), (-0.34, 0.11), (0.02, 0.11), (0.38, 0.11), (0.70, 0.12)):
            _add_cyl(bm, Vector((tx - tw * 0.54, wy, 0.18)), Vector((tx + tw * 0.54, wy, 0.18)), wr, wr, segs=10, mat_idx=2)
            _add_cyl(bm, Vector((tx - tw * 0.56, wy, 0.18)), Vector((tx + tw * 0.56, wy, 0.18)), wr * 0.45, wr * 0.45, segs=8, mat_idx=0)

    _add_box(bm, Vector((0.0, 0.0, 0.34)), Vector((0.88, 1.56, 0.18)), mat_idx=2)
    _add_box(bm, Vector((0.0, 0.02, 0.54)), Vector((0.92, 1.50, 0.28)), mat_idx=0)
    _add_box(bm, Vector((0.0, -0.64, 0.52)), Vector((0.86, 0.34, 0.22)), mat_idx=0, rot=Matrix.Rotation(math.radians(18.0), 4, "X"))

    # Real hollowed polar cab greenhouse: dark steel A/B/C pillars, recessed warm dash & seat, tinted windshield + wipers!
    _add_box(bm, Vector((0.0, 0.10, 1.04)), Vector((0.88, 1.08, 0.07)), mat_idx=0)  # red roof
    _add_box(bm, Vector((0.0, 0.58, 0.84)), Vector((0.84, 0.08, 0.38)), mat_idx=0)  # rear cab wall
    # Corner A & B pillars
    for sx_p in (-0.39, 0.39):
        _add_cyl(bm, Vector((sx_p, -0.50, 0.66)), Vector((sx_p, -0.36, 1.03)), 0.032, 0.032, segs=6, mat_idx=2)
        _add_cyl(bm, Vector((sx_p, 0.06, 0.66)), Vector((sx_p, 0.06, 1.03)), 0.030, 0.030, segs=6, mat_idx=2)
        _add_cyl(bm, Vector((sx_p, 0.56, 0.66)), Vector((sx_p, 0.56, 1.03)), 0.032, 0.032, segs=6, mat_idx=2)
    # Recessed dark cockpit interior + glowing amber instrument console & driver seat
    _add_box(bm, Vector((0.0, -0.26, 0.72)), Vector((0.68, 0.20, 0.12)), mat_idx=2)  # dash shelf
    _add_box(bm, Vector((-0.14, -0.24, 0.79)), Vector((0.28, 0.04, 0.08)), mat_idx=6)  # warm amber instrument cluster!
    _add_box(bm, Vector((0.0, 0.26, 0.80)), Vector((0.52, 0.12, 0.26)), mat_idx=8)  # warm interior backing
    # Slanted tinted windshield glass + center divider bar + windshield wipers
    ws_rot = Matrix.Rotation(math.radians(-22.0), 4, "X")
    _add_box(bm, Vector((0.0, -0.43, 0.84)), Vector((0.76, 0.02, 0.35)), mat_idx=4, rot=ws_rot)
    _add_box(bm, Vector((0.0, -0.44, 0.84)), Vector((0.035, 0.03, 0.36)), mat_idx=2, rot=ws_rot)
    # Tinted side window glass
    for side in (-1.0, 1.0):
        _add_box(bm, Vector((side * 0.40, 0.08, 0.84)), Vector((0.02, 0.92, 0.30)), mat_idx=4)

    # Front Heavy Steel Bull-Bar & Twin Warm LED Headlights
    _add_cyl(bm, Vector((-0.44, -0.86, 0.42)), Vector((0.44, -0.86, 0.42)), 0.026, 0.026, segs=8, mat_idx=2)
    _add_cyl(bm, Vector((-0.38, -0.86, 0.58)), Vector((0.38, -0.86, 0.58)), 0.022, 0.022, segs=8, mat_idx=2)
    for bx in (-0.34, 0.34):
        _add_cyl(bm, Vector((bx, -0.86, 0.38)), Vector((bx, -0.86, 0.60)), 0.022, 0.022, segs=8, mat_idx=2)
    for hx in (-0.28, 0.28):
        _add_cyl(bm, Vector((hx, -0.78, 0.56)), Vector((hx, -0.84, 0.56)), 0.075, 0.075, segs=12, mat_idx=2)
        _add_cyl(bm, Vector((hx, -0.83, 0.56)), Vector((hx, -0.86, 0.56)), 0.058, 0.058, segs=12, mat_idx=5)

    # Roof Expedition Cargo Rack + Amber Beacon + Gear
    _add_box(bm, Vector((0.0, 0.22, 1.12)), Vector((0.76, 0.78, 0.03)), mat_idx=2)
    for rx in (-0.36, 0.36):
        _add_cyl(bm, Vector((rx, -0.14, 1.16)), Vector((rx, 0.58, 1.16)), 0.016, 0.016, segs=6, mat_idx=3)
    _add_box(bm, Vector((-0.14, 0.26, 1.20)), Vector((0.34, 0.48, 0.16)), mat_idx=7)
    _add_cyl(bm, Vector((0.20, -0.06, 1.20)), Vector((0.20, 0.56, 1.20)), 0.055, 0.055, segs=8, mat_idx=3)
    _add_cyl(bm, Vector((0.0, -0.32, 1.07)), Vector((0.0, -0.32, 1.17)), 0.052, 0.044, segs=10, mat_idx=5)
    _add_box(bm, Vector((0.0, 0.72, 0.68)), Vector((0.82, 0.28, 0.26)), mat_idx=2)
    _add_box(bm, Vector((-0.20, 0.74, 0.84)), Vector((0.22, 0.16, 0.24)), mat_idx=7)

    snowcat_obj = _finish_bm("Polar_Snowcat", bm, col, mat_list, location=(sx, sy, z0), rotation_z=yaw, smooth=False)

    # Warm Snowcat Headlight Spotlight sweeping across front snow toward cove!
    sp_d = bpy.data.lights.new("Snowcat_Headlight_Spot", type="SPOT")
    sp_d.energy = 260.0
    sp_d.color = (1.0, 0.72, 0.30)
    sp_d.spot_size = math.radians(56.0)
    sp_d.spot_blend = 0.55
    sp_d.shadow_soft_size = 0.14
    sp_o = bpy.data.objects.new("Snowcat_Headlight_Spot", sp_d)
    head_pos = Vector((sx, sy, z0)) + (rot_m @ Vector((0.0, -0.92, 0.56)))
    head_tgt = Vector((sx, sy, z0)) + (rot_m @ Vector((0.0, -3.20, -0.08)))
    sp_o.location = head_pos
    sp_o.rotation_mode = "QUATERNION"
    sp_o.rotation_quaternion = Vector((0, 0, -1)).rotation_difference((head_tgt - head_pos).normalized())
    sp_o.visible_camera = False
    sp_o.visible_transmission = False
    sp_o.visible_glossy = False
    col.objects.link(sp_o)

    # Subtle cozy warm glow inside Snowcat cockpit
    cab_light_w = Vector((sx, sy, z0)) + (rot_m @ Vector((0.0, 0.02, 0.88)))
    _add_warm_point_light(col, "Snowcat_Cab_WarmLight", cab_light_w, energy=16.0, color=(1.0, 0.56, 0.16), radius=0.14)

    return snowcat_obj


# ==============================================================================
# 5. EXPEDITION PROPS (UNOBSTRUCTED LANTERN POST, FLANK TRAIL FLAGS, CRATES, DRUMS)
# ==============================================================================
def build_expedition_props(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    mat_list = [
        mats["crate_decal"],
        mats["steel_dark"],
        mats["fuel_drum_blue"],
        mats["snowcat_red"],
        mats["warm_lamp"],
        mats["flag_orange"],
        mats["steel_galv"],
        mats["cabin_yellow"],
    ]

    def _add_decal_crate(cx: float, cy: float, z_off: float, sz: float, yaw: float):
        z_g = get_snow_height(cx, cy) + z_off
        rot = Matrix.Rotation(yaw, 4, "Z")
        base_c = Vector((cx, cy, z_g + sz * 0.5))
        _add_box(bm, base_c, Vector((sz, sz, sz)), mat_idx=1, rot=rot)
        hs, off = sz * 0.45, sz * 0.506
        side_defs = [
            (Vector((-hs, -off, -hs)), Vector((hs, -off, -hs)), Vector((hs, -off, hs)), Vector((-hs, -off, hs))),
            (Vector((hs, off, -hs)), Vector((-hs, off, -hs)), Vector((-hs, off, hs)), Vector((hs, off, hs))),
            (Vector((off, -hs, -hs)), Vector((off, hs, -hs)), Vector((off, hs, hs)), Vector((off, -hs, hs))),
            (Vector((-off, hs, -hs)), Vector((-off, -hs, -hs)), Vector((-off, -hs, hs)), Vector((-off, hs, hs))),
            (Vector((-hs, -hs, off)), Vector((hs, -hs, off)), Vector((hs, hs, off)), Vector((-hs, hs, off))),
        ]
        for q0, q1, q2, q3 in side_defs:
            _add_uv_quad(bm, uv_layer, base_c + (rot @ q0), base_c + (rot @ q1), base_c + (rot @ q2), base_c + (rot @ q3), mat_idx=0)

    _add_decal_crate(-0.42, 1.52, -0.02, 0.46, math.radians(-18.0))
    _add_decal_crate(-0.46, 1.54, 0.43, 0.36, math.radians(12.0))
    _add_decal_crate(-0.92, 1.66, -0.02, 0.42, math.radians(-35.0))
    _add_decal_crate(1.92, -0.45, -0.02, 0.44, math.radians(-42.0))
    # Extra crate beside dome left flank (adds expedition storytelling!)
    _add_decal_crate(-2.78, -0.05, -0.02, 0.42, math.radians(18.0))

    for dx, dy, midx in ((2.22, 0.12, 2), (2.50, -0.15, 3), (2.05, 0.46, 7)):
        zg = get_snow_height(dx, dy) - 0.03
        _add_cyl(bm, Vector((dx, dy, zg)), Vector((dx, dy, zg + 0.56)), 0.17, 0.17, segs=14, mat_idx=midx)
        for rz in (0.16, 0.40, 0.55):
            _add_cyl(bm, Vector((dx, dy, zg + rz - 0.015)), Vector((dx, dy, zg + rz + 0.015)), 0.182, 0.182, segs=14, mat_idx=1)

    # Camp Lantern Post shifted cleanly BETWEEN dome and stairs (-0.72, -0.25) so stairs are 100% unobstructed!
    lx, ly = -0.78, -0.12
    lz = get_snow_height(lx, ly) - 0.05
    _add_cyl(bm, Vector((lx, ly, lz)), Vector((lx, ly, lz + 1.42)), 0.032, 0.026, segs=8, mat_idx=1)
    _add_cyl(bm, Vector((lx, ly, lz + 1.40)), Vector((lx + 0.16, ly - 0.14, lz + 1.40)), 0.018, 0.018, segs=6, mat_idx=1)
    l_pos = Vector((lx + 0.16, ly - 0.14, lz + 1.28))
    _add_cyl(bm, l_pos + Vector((0, 0, 0.10)), l_pos + Vector((0, 0, 0.14)), 0.11, 0.04, segs=10, mat_idx=1)
    _add_cyl(bm, l_pos - Vector((0, 0, 0.08)), l_pos + Vector((0, 0, 0.09)), 0.058, 0.058, segs=10, mat_idx=4)
    _add_warm_point_light(col, "Camp_Lantern_WarmLight", l_pos, energy=135.0, color=(1.0, 0.54, 0.14), radius=0.18)

    # Trail Marker Flags tucked cleanly at OUTER perimeter flanks (100% clear of dome, Snowcat & penguins!)
    flag_pts = [
        (-3.55, -0.42, -0.3),
        (-3.12, -1.25, -0.15),
        (3.18, -1.58, -0.4),
    ]
    for fx, fy, fyaw in flag_pts:
        fz = get_snow_height(fx, fy) - 0.06
        _add_cyl(bm, Vector((fx, fy, fz)), Vector((fx, fy, fz + 0.80)), 0.014, 0.011, segs=6, mat_idx=6)
        rot = Matrix.Rotation(fyaw, 4, "Z")
        p0 = Vector((fx, fy, fz + 0.78))
        p1 = Vector((fx, fy, fz + 0.60))
        p2 = Vector((fx, fy, fz + 0.69)) + (rot @ Vector((0.26, 0.04, 0.0)))
        bm.faces.new((bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2))).material_index = 5

    mx, my = -1.78, -1.60
    mz = get_snow_height(mx, my)
    _add_cyl(bm, Vector((mx, my, mz - 0.12)), Vector((mx, my, mz + 0.24)), 0.028, 0.024, segs=8, mat_idx=1)

    return _finish_bm("Expedition_Camp_Props", bm, col, mat_list, smooth=False)


# ==============================================================================
# 6. MOORED RED-AND-WHITE ARCTIC INFLATABLE ZODIAC BOAT (`Research_Zodiac_Boat`)
# ==============================================================================
def build_research_zodiac_boat(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    bx, by, bz = -2.42, -2.32, 0.03
    yaw = math.radians(34.0)

    bm = bmesh.new()
    mat_list = [mats["zodiac_red"], mats["zodiac_white"], mats["steel_dark"], mats["timber"], mats["cabin_yellow"], mats["rope"]]

    tube_pts = [
        Vector((-0.34, -0.66, 0.14)),
        Vector((-0.36, -0.20, 0.14)),
        Vector((-0.34, 0.24, 0.15)),
        Vector((-0.22, 0.56, 0.18)),
        Vector((0.0, 0.72, 0.21)),
        Vector((0.22, 0.56, 0.18)),
        Vector((0.34, 0.24, 0.15)),
        Vector((0.36, -0.20, 0.14)),
        Vector((0.34, -0.66, 0.14)),
    ]
    n_c = 12
    tube_r = 0.145
    t_rings = []
    for i, p in enumerate(tube_pts):
        tang = (tube_pts[1] - p).normalized() if i == 0 else ((p - tube_pts[i - 1]).normalized() if i == len(tube_pts) - 1 else (tube_pts[i + 1] - tube_pts[i - 1]).normalized())
        up = Vector((0, 0, 1))
        right = tang.cross(up).normalized()
        up_o = right.cross(tang).normalized()
        t_rings.append([bm.verts.new(p + right * (math.cos(2.0 * math.pi * k / n_c) * tube_r) + up_o * (math.sin(2.0 * math.pi * k / n_c) * tube_r)) for k in range(n_c)])

    for i in range(len(t_rings) - 1):
        for k in range(n_c):
            nk = (k + 1) % n_c
            f = bm.faces.new((t_rings[i][k], t_rings[i + 1][k], t_rings[i + 1][nk], t_rings[i][nk]))
            f.material_index = 1 if k in (0, 11) else 0
            f.smooth = True

    for side_idx, end_p in ((0, Vector((-0.34, -0.84, 0.14))), (-1, Vector((0.34, -0.84, 0.14)))):
        tip = bm.verts.new(end_p)
        ring = t_rings[side_idx]
        for k in range(n_c):
            nk = (k + 1) % n_c
            verts_f = (ring[k], ring[nk], tip) if side_idx == -1 else (ring[nk], ring[k], tip)
            f = bm.faces.new(verts_f)
            f.material_index = 2
            f.smooth = True

    _add_box(bm, Vector((0.0, -0.05, 0.05)), Vector((0.54, 1.12, 0.04)), mat_idx=3)
    _add_box(bm, Vector((0.0, 0.08, 0.19)), Vector((0.64, 0.18, 0.035)), mat_idx=3)
    _add_box(bm, Vector((0.0, -0.56, 0.18)), Vector((0.54, 0.05, 0.24)), mat_idx=2)
    _add_box(bm, Vector((0.0, -0.68, 0.34)), Vector((0.18, 0.24, 0.22)), mat_idx=2)
    _add_cyl(bm, Vector((0.0, -0.66, 0.24)), Vector((0.0, -0.66, -0.10)), 0.032, 0.026, segs=8, mat_idx=2)
    _add_cyl(bm, Vector((0.0, -0.62, 0.30)), Vector((0.0, -0.28, 0.36)), 0.016, 0.014, segs=6, mat_idx=2)
    _add_box(bm, Vector((0.0, 0.34, 0.14)), Vector((0.30, 0.22, 0.14)), mat_idx=4)

    zodiac_obj = _finish_bm("Research_Zodiac_Boat", bm, col, mat_list, location=(bx, by, bz), rotation_z=yaw, smooth=True)

    rot_m = Matrix.Rotation(yaw, 4, "Z")
    p_bow = Vector((bx, by, bz)) + (rot_m @ Vector((0.0, 0.84, 0.21)))
    p_stake = Vector((-1.78, -1.60, get_snow_height(-1.78, -1.60) + 0.18))
    bm_rope = bmesh.new()
    segs = 10
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        a = p_stake.lerp(p_bow, t0) - Vector((0, 0, 0.14 * math.sin(t0 * math.pi)))
        b = p_stake.lerp(p_bow, t1) - Vector((0, 0, 0.14 * math.sin(t1 * math.pi)))
        _add_cyl(bm_rope, a, b, 0.012, 0.012, segs=6, mat_idx=0)
    rope_obj = _finish_bm("Zodiac_Mooring_Rope", bm_rope, col, [mats["rope"]], smooth=True)

    return zodiac_obj, rope_obj


# ==============================================================================
# 7. 3 CHARMING STANDING EMPEROR PENGUINS
# ==============================================================================
def _add_standing_penguin(
    bm: bmesh.types.BMesh,
    pos: Vector,
    yaw: float,
    scale: float,
    head_turn: float = 0.0,
    flipper_spread: float = 0.25,
) -> None:
    xf = Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(scale, 4)
    n_u = 16
    profile = [
        (0.05, 0.10, 0.11, 0.00),
        (0.16, 0.16, 0.17, 0.01),
        (0.32, 0.18, 0.19, 0.02),
        (0.48, 0.15, 0.16, 0.01),
        (0.62, 0.11, 0.12, 0.00),
        (0.71, 0.09, 0.095, -0.01),
    ]
    rings = []
    for z, rx, ry, y_off in profile:
        rings.append([bm.verts.new(xf @ Vector((math.cos(2.0 * math.pi * iu / n_u) * rx, math.sin(2.0 * math.pi * iu / n_u) * ry + y_off, z))) for iu in range(n_u)])

    for ir in range(len(rings) - 1):
        z_mid = 0.5 * (profile[ir][0] + profile[ir + 1][0])
        for iu in range(n_u):
            ni = (iu + 1) % n_u
            a_mid = 2.0 * math.pi * (iu + 0.5) / n_u
            f = bm.faces.new((rings[ir][iu], rings[ir][ni], rings[ir + 1][ni], rings[ir + 1][iu]))
            if math.sin(a_mid) < -0.12:
                f.material_index = 2 if (z_mid > 0.54 and abs(math.cos(a_mid)) > 0.35) else 1
            else:
                f.material_index = 2 if (z_mid > 0.58 and abs(math.sin(a_mid)) < 0.35) else 0
            f.smooth = True

    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0
    bm.faces.new([
        bm.verts.new(xf @ Vector((-0.05, 0.13, 0.09))),
        bm.verts.new(xf @ Vector((0.05, 0.13, 0.09))),
        bm.verts.new(xf @ Vector((0.0, 0.25, 0.03))),
    ]).material_index = 0

    h_xf = xf @ Matrix.Translation(Vector((0.0, -0.02, 0.77))) @ Matrix.Rotation(head_turn, 4, "Z")
    res_h = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0, matrix=h_xf @ Matrix.Diagonal((0.092, 0.105, 0.096, 1.0)))
    for v in res_h["verts"]:
        for f in v.link_faces:
            fc = h_xf.inverted() @ f.calc_center_median()
            f.material_index = 2 if (abs(fc.x) > 0.055 and -0.05 < fc.z < 0.02 and fc.y < 0.03) else 0
            f.smooth = True

    _add_cyl(bm, h_xf @ Vector((0.0, -0.08, -0.005)), h_xf @ Vector((0.0, -0.21, -0.035)), 0.024, 0.004, segs=8, mat_idx=3)

    for side in (-1.0, 1.0):
        f_rot = Matrix.Rotation(side * flipper_spread, 4, "Y") @ Matrix.Rotation(side * -0.15, 4, "Z")
        f_xf = xf @ Matrix.Translation(Vector((side * 0.155, 0.0, 0.52))) @ f_rot
        res_f = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0, matrix=f_xf @ Matrix.Translation(Vector((side * 0.04, 0.0, -0.15))) @ Matrix.Diagonal((0.026, 0.068, 0.185, 1.0)))
        for v in res_f["verts"]:
            for f in v.link_faces:
                f.material_index = 0
                f.smooth = True

    for side in (-1.0, 1.0):
        foot_c = xf @ Vector((side * 0.065, -0.04, 0.025))
        _add_box(bm, foot_c, Vector((0.062 * scale, 0.11 * scale, 0.036 * scale)), mat_idx=0, rot=Matrix.Rotation(yaw + side * 0.22, 4, "Z"))


def build_standing_penguins(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    bm = bmesh.new()
    specs = [
        (2.12, -1.78, math.radians(-38.0), 0.78, math.radians(-18.0), 0.28),
        (2.58, -1.42, math.radians(-58.0), 0.74, math.radians(15.0), 0.36),
        (1.75, -2.22, math.radians(-22.0), 0.62, math.radians(24.0), 0.44),
    ]
    for px, py, yaw, sc, hturn, spread in specs:
        pz = get_snow_height(px, py) - 0.015
        _add_standing_penguin(bm, Vector((px, py, pz)), yaw, sc, head_turn=hturn, flipper_spread=spread)

    return _finish_bm("Standing_Emperor_Penguins", bm, col, [mats["penguin_black"], mats["penguin_white"], mats["penguin_gold"], mats["penguin_beak"]], smooth=True)
