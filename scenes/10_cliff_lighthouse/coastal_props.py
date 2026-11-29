"""Coastal storytelling props: timber pier, sailboat, winding cliff staircase, windswept pines, flora & seagulls."""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler

from ocean_cliff import (
    HALF_SIZE,
    LIGHTHOUSE_POS,
    COTTAGE_POS,
    OBSERVATORY_POS,
    PIER_LANDING_POS,
    PIER_Z,
    get_terrain_height,
    get_wave_height,
    add_foam_ring,
)


def _link_obj(name: str, mesh: bpy.types.Mesh, col: bpy.types.Collection) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _add_box(
    bm: bmesh.types.BMesh,
    center: Vector,
    size: tuple[float, float, float],
    mat_idx: int = 0,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list:
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    sx, sy, sz = size
    rot_m = Euler(rot_euler, "XYZ").to_matrix()
    for v in verts:
        v.co = rot_m @ Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) + center
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = False
    return verts


def _add_cylinder(
    bm: bmesh.types.BMesh,
    base_center: Vector,
    r_bot: float,
    r_top: float,
    height: float,
    segs: int = 12,
    mat_idx: int = 0,
    smooth: bool = True,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list:
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_bot, radius2=r_top, depth=height
    )
    verts = res["verts"]
    rot_m = Euler(rot_euler, "XYZ").to_matrix()
    offset = rot_m @ Vector((0.0, 0.0, height * 0.5))
    for v in verts:
        v.co = rot_m @ v.co + base_center + offset
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = smooth if abs(f.normal.z) < 0.85 else False
    return verts


def _add_catenary_rope(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    sag: float = 0.12,
    radius: float = 0.018,
    segs: int = 10,
    mat_idx: int = 0,
) -> None:
    """Build a smoothly sagging rope tube between two world anchor points."""
    pts = []
    for i in range(segs + 1):
        t = i / segs
        p = p0.lerp(p1, t)
        p.z -= sag * 4.0 * t * (1.0 - t)
        pts.append(p)

    sides = 6
    prev_ring = None
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
        side_a = tang.cross(up).normalized()
        side_b = tang.cross(side_a).normalized()
        ring = []
        for k in range(sides):
            ang = math.tau * k / sides
            v = p + (side_a * math.cos(ang) + side_b * math.sin(ang)) * radius
            ring.append(bm.verts.new(v))
        if prev_ring is not None:
            for k in range(sides):
                kn = (k + 1) % sides
                f = bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
                f.material_index = mat_idx
                f.smooth = True
        prev_ring = ring


def _add_uv_plane(
    name: str,
    width: float,
    height: float,
    location: Vector,
    rot_euler: tuple[float, float, float],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = _link_obj(name, mesh, col)
    obj.location = location
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    return obj


# ---------------------------------------------------------------------------
# 1. TIMBER BOAT PIER, PILINGS, LANTERN POST & WOODEN SIGNPOST
# ---------------------------------------------------------------------------
def build_pier_and_signpost(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[tuple[float, float]]:
    """Build the weathered wooden pier jutting into the turquoise bay; returns piling XY positions for foam."""
    bm = bmesh.new()
    # Material slots:
    # 0: weathered_timber, 1: cottage_wood, 2: dark_iron, 3: brass, 4: window_glow, 5: rope
    mat_keys = ["weathered_timber", "cottage_wood", "dark_iron", "brass", "window_glow", "rope"]

    x_start = PIER_LANDING_POS[0] + 0.15  # -1.30 (embedded solidly into rocky cove shelf)
    x_end = -4.08
    y_c = PIER_LANDING_POS[1]             # 0.25
    pier_w = 1.14
    z_deck = PIER_Z                       # 0.42

    # 1. 10 sturdy round timber pilings driven all the way into the sandy seabed!
    piling_xs = [-1.52, -2.14, -2.76, -3.38, -3.98]
    piling_coords: list[tuple[float, float]] = []
    for idx, px in enumerate(piling_xs):
        for sy in (-1, 1):
            py = y_c + sy * (pier_w * 0.45)
            z_bed = get_terrain_height(px, py) - 0.35
            top_extra = 0.34 if (idx in (1, 4)) else 0.12  # Tall mooring bollards at outer end & mid
            h_pile = (z_deck + top_extra) - z_bed
            _add_cylinder(bm, Vector((px, py, z_bed)), 0.095, 0.082, h_pile, segs=12, mat_idx=0, smooth=True)
            # Iron bollard band ring
            if top_extra > 0.20:
                _add_cylinder(bm, Vector((px, py, z_deck + top_extra - 0.07)), 0.088, 0.088, 0.04, segs=12, mat_idx=2, smooth=True)
            if get_terrain_height(px, py) < 0.02:
                piling_coords.append((px, py))

        # Horizontal timber cross-beam & X-bracing between paired pilings
        _add_box(bm, Vector((px, y_c, z_deck - 0.12)), (0.12, pier_w + 0.08, 0.12), 0)

    # 2. Longitudinal stringer joists under planks
    pier_len = x_start - x_end
    pier_mid_x = 0.5 * (x_start + x_end)
    for sy in (-0.42, 0.0, 0.42):
        _add_box(bm, Vector((pier_mid_x, y_c + sy, z_deck - 0.05)), (pier_len, 0.10, 0.10), 0)

    # 3. Individual weathered deck planks with slight organic Ghibli handcrafted variation
    rng = random.Random(212)
    n_planks = 24
    pw = pier_len / n_planks
    for k in range(n_planks):
        px = x_start - (k + 0.5) * pw
        w_var = pier_w + rng.uniform(-0.04, 0.04)
        z_var = z_deck + rng.uniform(-0.008, 0.008)
        tilt = rng.uniform(-0.015, 0.015)
        _add_box(bm, Vector((px, y_c + rng.uniform(-0.015, 0.015), z_var)), (pw * 0.84, w_var, 0.05), 0, (tilt, 0, rng.uniform(-0.01, 0.01)))

    # 4. Pier Storytelling Props: Wooden Shipping Crate, Oak Barrel, Coiled Rope & Pier Tip Lantern Post
    # Wooden crate & oak barrel near inner-north side of pier
    _add_box(bm, Vector((-2.35, y_c + 0.34, z_deck + 0.19)), (0.34, 0.34, 0.32), 1, (0, 0, 0.18))
    _add_box(bm, Vector((-2.35, y_c + 0.34, z_deck + 0.19)), (0.36, 0.36, 0.04), 0, (0, 0, 0.18))
    # Oak fish barrel
    _add_cylinder(bm, Vector((-2.72, y_c + 0.35, z_deck + 0.02)), 0.15, 0.17, 0.22, segs=14, mat_idx=1, smooth=True)
    _add_cylinder(bm, Vector((-2.72, y_c + 0.35, z_deck + 0.24)), 0.17, 0.15, 0.22, segs=14, mat_idx=1, smooth=True)
    _add_cylinder(bm, Vector((-2.72, y_c + 0.35, z_deck + 0.12)), 0.168, 0.168, 0.03, segs=14, mat_idx=2, smooth=True)
    _add_cylinder(bm, Vector((-2.72, y_c + 0.35, z_deck + 0.34)), 0.168, 0.168, 0.03, segs=14, mat_idx=2, smooth=True)

    # Coiled mooring rope resting neatly on pier planks
    for r_i, rad_c in enumerate([0.14, 0.10, 0.065]):
        segs_r = 16
        for s in range(segs_r):
            a0 = math.tau * s / segs_r
            a1 = math.tau * ((s + 1) % segs_r) / segs_r
            p0 = Vector((-3.55 + rad_c * math.cos(a0), y_c + 0.24 + rad_c * math.sin(a0), z_deck + 0.042 + r_i * 0.012))
            p1 = Vector((-3.55 + rad_c * math.cos(a1), y_c + 0.24 + rad_c * math.sin(a1), z_deck + 0.042 + r_i * 0.012))
            mid = 0.5 * (p0 + p1)
            _add_box(bm, mid, ((p1 - p0).length + 0.01, 0.028, 0.026), 5, (0, 0, math.atan2(p1.y - p0.y, p1.x - p0.x)))

    # Tall Timber Lantern Post at outer north-west pier corner (-3.98, y_c + 0.51)
    lpx, lpy = -3.98, y_c + 0.51
    _add_cylinder(bm, Vector((lpx, lpy, z_deck + 0.30)), 0.065, 0.048, 1.38, segs=10, mat_idx=0, smooth=True)
    # Curved iron overhanging lantern bracket arm
    _add_box(bm, Vector((lpx - 0.16, lpy - 0.08, z_deck + 1.62)), (0.42, 0.04, 0.04), 2, (0, 0, 0.35))
    _add_box(bm, Vector((lpx - 0.10, lpy - 0.05, z_deck + 1.48)), (0.28, 0.03, 0.03), 2, (0, math.radians(-42), 0.35))
    # Hanging glowing brass nautical pier lantern
    lan_pos = Vector((lpx - 0.32, lpy - 0.14, z_deck + 1.38))
    _add_cylinder(bm, lan_pos, 0.09, 0.105, 0.19, segs=6, mat_idx=4, smooth=False)
    _add_cylinder(bm, lan_pos + Vector((0, 0, 0.19)), 0.135, 0.025, 0.09, segs=6, mat_idx=3, smooth=False)
    _add_cylinder(bm, lan_pos + Vector((0, 0, -0.04)), 0.065, 0.095, 0.045, segs=6, mat_idx=2, smooth=False)

    # 5. Weathered Timber Signpost Frame perched cleanly beside the pier entry (-2.48, y_c + 0.88) — 100% unobstructed!
    sign_pos = Vector((-2.48, y_c + 0.88, z_deck + 1.02))
    sign_rot_z = math.radians(-38.0)
    s_rm = Euler((0, 0, sign_rot_z), "XYZ").to_matrix()
    sign_w, sign_h = 1.02, 0.51
    # Twin sturdy cedar signboard posts anchored straight down into cliff rock / seabed
    for sx in (-0.38, 0.38):
        p_world = sign_pos + s_rm @ Vector((sx, 0.0, 0.0))
        z_bot_p = min(z_deck - 0.15, get_terrain_height(p_world.x, p_world.y) - 0.25)
        h_p = (sign_pos.z + sign_h * 0.5 + 0.08) - z_bot_p
        _add_cylinder(bm, Vector((p_world.x, p_world.y, z_bot_p)), 0.052, 0.046, h_p, segs=10, mat_idx=1, smooth=True)
    # Backing timber board & protective little shingled roof cap above the sign!
    _add_box(bm, sign_pos, (sign_w + 0.08, 0.065, sign_h + 0.07), 1, (0, 0, sign_rot_z))
    _add_box(bm, sign_pos + s_rm @ Vector((0, -0.02, sign_h * 0.5 + 0.075)), (sign_w + 0.18, 0.22, 0.045), 0, (math.radians(14), 0, sign_rot_z))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("TimberBoatPier")
    bm.to_mesh(mesh)
    bm.free()
    for key in mat_keys:
        mesh.materials.append(mats[key])
    _link_obj("Timber_Boat_Pier", mesh, col)

    # Mount the crisp PIL Signboard Texture (`星海灯塔 / STARLIGHT CAPE`) onto the front (-Y) face!
    sign_front = sign_pos + s_rm @ Vector((0.0, -0.036, 0.0))
    _add_uv_plane(
        "Pier_Signboard_Face",
        width=sign_w,
        height=sign_h,
        location=sign_front,
        rot_euler=(0.0, 0.0, sign_rot_z),
        mat=mats["pier_sign"],
        col=col,
    )

    # Warm Point Light inside pier tip lantern reflecting golden gleam across the turquoise bay!
    pl_data = bpy.data.lights.new("Pier_Lantern_Glow", type="POINT")
    pl_data.energy = 68.0
    pl_data.color = (1.0, 0.72, 0.32)
    pl_data.shadow_soft_size = 0.20
    pl_obj = bpy.data.objects.new("Pier_Lantern_Glow", pl_data)
    pl_obj.location = lan_pos + Vector((0, 0, 0.08))
    col.objects.link(pl_obj)

    return piling_coords


# ---------------------------------------------------------------------------
# 2. STYLIZED GHIBLI WOODEN SAILBOAT MOORED IN TURQUOISE BAY
# ---------------------------------------------------------------------------
def build_sailboat(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> tuple[float, float, float]:
    """Build a lovingly crafted wooden coastal sailboat with billowing cream sails & mooring line."""
    bx, by = -2.58, -2.02
    bz = get_wave_height(bx, by) - 0.085
    # Bow (+X local) points gracefully seaward-left (+146 deg) for iconic 3/4 broadside in hero & close1!
    yaw = math.radians(146.0)
    roll = math.radians(4.5)   # Subtle gentle breeze heel!
    pitch = math.radians(-1.5)

    bm = bmesh.new()
    # Material slots:
    # 0: boat_navy, 1: boat_cream, 2: boat_red, 3: cottage_wood,
    # 4: sail_canvas, 5: rope, 6: brass, 7: window_glow, 8: weathered_timber
    mat_keys = [
        "boat_navy",
        "boat_cream",
        "boat_red",
        "cottage_wood",
        "sail_canvas",
        "rope",
        "brass",
        "window_glow",
        "weathered_timber",
    ]

    # 1. Lofted Curved Boat Hull (local X: -1.12 stern to +1.28 pointed bow, beam 0.94m)
    # 13 cross-section stations along X
    stations = [
        (-1.10, 0.34, -0.18, 0.24),
        (-0.92, 0.40, -0.24, 0.22),
        (-0.65, 0.45, -0.30, 0.20),
        (-0.32, 0.48, -0.33, 0.19),
        (0.00, 0.48, -0.34, 0.20),
        (0.32, 0.45, -0.32, 0.22),
        (0.62, 0.38, -0.28, 0.25),
        (0.88, 0.27, -0.22, 0.29),
        (1.08, 0.14, -0.14, 0.34),
        (1.24, 0.02, -0.02, 0.40),
    ]
    # Profile angles around lower hull (from starboard gunwale -> keel -> port gunwale)
    n_prof = 12  # 13 verts across section
    rings = []
    for x, half_b, z_keel, z_sheer in stations:
        ring = []
        for k in range(n_prof + 1):
            u = k / n_prof  # 0 = port sheer, 0.5 = keel, 1.0 = starboard sheer
            ang = (u - 0.5) * math.pi  # -pi/2 .. +pi/2
            py = half_b * math.sin(ang)
            # Graceful wineglass hull cross-section
            pz = z_sheer - (z_sheer - z_keel) * (math.cos(ang) ** 0.72)
            ring.append(bm.verts.new((x, py, pz)))
        rings.append(ring)

    # Stitch hull outer planking with deep navy lower hull, crimson waterline boot stripe, cream upper hull!
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_prof):
            f = bm.faces.new((r0[k], r1[k], r1[k + 1], r0[k + 1]))
            f.smooth = True
            avg_z = 0.25 * (r0[k].co.z + r1[k].co.z + r1[k + 1].co.z + r0[k + 1].co.z)
            if avg_z < -0.02:
                f.material_index = 0  # boat_navy lower hull
            elif avg_z < 0.05:
                f.material_index = 2  # boat_red crimson waterline stripe
            else:
                f.material_index = 1  # boat_cream upper hull

    # Stern transom closure
    stern_ring = rings[0]
    for k in range(n_prof // 2):
        i_a, i_b, i_c, i_d = k, k + 1, n_prof - 1 - k, n_prof - k
        if i_b == i_c:
            f = bm.faces.new((stern_ring[i_a], stern_ring[i_b], stern_ring[i_d]))
        else:
            f = bm.faces.new((stern_ring[i_a], stern_ring[i_b], stern_ring[i_c], stern_ring[i_d]))
        f.material_index = 1
        f.smooth = False

    # Teak Deck & Cockpit Bench + Coaming Trim
    for i in range(len(rings) - 1):
        p0_l, p0_r = rings[i][0], rings[i][-1]
        p1_l, p1_r = rings[i + 1][0], rings[i + 1][-1]
        # Inset slightly lower deck plane
        d0_l = bm.verts.new((p0_l.co.x, p0_l.co.y * 0.96, p0_l.co.z - 0.04))
        d0_r = bm.verts.new((p0_r.co.x, p0_r.co.y * 0.96, p0_r.co.z - 0.04))
        d1_l = bm.verts.new((p1_l.co.x, p1_l.co.y * 0.96, p1_l.co.z - 0.04))
        d1_r = bm.verts.new((p1_r.co.x, p1_r.co.y * 0.96, p1_r.co.z - 0.04))
        fd = bm.faces.new((d0_l, d0_r, d1_r, d1_l))
        fd.material_index = 3  # warm honey teak deck
        fd.smooth = False
        # Gunwale rub-rail along port & starboard sheer edges
        for va, vb in [(p0_l, p1_l), (p0_r, p1_r)]:
            mid = 0.5 * (va.co + vb.co) + Vector((0, 0, 0.02))
            dv = vb.co - va.co
            _add_box(bm, mid, (dv.length + 0.02, 0.055, 0.05), 3, (0, -math.atan2(dv.z, math.hypot(dv.x, dv.y)), math.atan2(dv.y, dv.x)))

    # Cozy forward wooden cabin trunk + tiny glowing brass cabin portholes + rudder & tiller!
    _add_box(bm, Vector((0.28, 0.0, 0.28)), (0.72, 0.52, 0.24), 1)
    _add_box(bm, Vector((0.28, 0.0, 0.41)), (0.76, 0.56, 0.045), 3)  # Teak cabin roof
    for sy in (-1, 1):
        _add_cylinder(bm, Vector((0.30, sy * 0.25, 0.29)), 0.055, 0.055, 0.04, segs=12, mat_idx=6, smooth=True, rot_euler=(math.pi * 0.5, 0, 0))
        _add_cylinder(bm, Vector((0.30, sy * 0.265, 0.29)), 0.038, 0.038, 0.03, segs=12, mat_idx=7, smooth=True, rot_euler=(math.pi * 0.5, 0, 0))
    # Cockpit thwart benches & stern tiller rudder
    _add_box(bm, Vector((-0.55, 0.0, 0.21)), (0.20, 0.72, 0.045), 3)
    _add_box(bm, Vector((-0.92, 0.0, 0.24)), (0.24, 0.60, 0.045), 3)
    _add_box(bm, Vector((-1.16, 0.0, -0.04)), (0.14, 0.04, 0.42), 3)  # Rudder blade
    _add_box(bm, Vector((-0.90, 0.0, 0.30)), (0.48, 0.035, 0.035), 3, (0, math.radians(-8), 0))  # Tiller handle
    # Red-and-white life preserver ring resting on cabin roof!
    for k in range(12):
        a0 = math.tau * k / 12.0
        a1 = math.tau * ((k + 1) % 12) / 12.0
        r_lr = 0.13
        p0 = Vector((0.42 + r_lr * math.cos(a0), r_lr * math.sin(a0), 0.455))
        p1 = Vector((0.42 + r_lr * math.cos(a1), r_lr * math.sin(a1), 0.455))
        mid = 0.5 * (p0 + p1)
        _add_box(bm, mid, ((p1 - p0).length + 0.015, 0.045, 0.042), 2 if (k % 3 == 0) else 1, (0, 0, math.atan2(p1.y - p0.y, p1.x - p0.x)))

    # 2. Tall Tapered Wooden Mast, Horizontal Boom & Bowsprit!
    mast_x = 0.22
    mast_h = 2.68
    _add_cylinder(bm, Vector((mast_x, 0.0, 0.22)), 0.048, 0.024, mast_h, segs=12, mat_idx=3, smooth=True)
    # Boom angled slightly to port (-Y) filled by evening breeze!
    boom_z = 0.74
    boom_len = 1.38
    boom_yaw = math.radians(-16.0)
    boom_dir = Vector((-math.cos(boom_yaw), math.sin(boom_yaw), 0.04)).normalized()
    boom_end = Vector((mast_x, 0.0, boom_z)) + boom_dir * boom_len
    _add_cylinder(
        bm,
        Vector((mast_x, 0.0, boom_z)),
        0.030,
        0.022,
        boom_len,
        segs=10,
        mat_idx=3,
        smooth=True,
        rot_euler=Vector((0, 0, 1)).rotation_difference(boom_dir).to_euler("XYZ"),
    )
    # Bowsprit jutting forward from bow
    bow_tip = Vector((1.58, 0.0, 0.48))
    bs_dir = (bow_tip - Vector((1.02, 0.0, 0.34))).normalized()
    _add_cylinder(
        bm,
        Vector((1.02, 0.0, 0.34)),
        0.032,
        0.020,
        0.58,
        segs=10,
        mat_idx=3,
        smooth=True,
        rot_euler=Vector((0, 0, 1)).rotation_difference(bs_dir).to_euler("XYZ"),
    )

    # 3. Billowing Curved Cream-Canvas Mainsail & Foresail Jib!
    def build_sail(p_tack: Vector, p_clew: Vector, p_head: Vector, belly: float, belly_dir: Vector) -> None:
        nu, nv = 10, 14
        grid = []
        for iv in range(nv + 1):
            v = iv / nv  # 0 at foot, 1 at head
            row = []
            for iu in range(nu + 1):
                u = iu / nu  # 0 at luff, 1 at leech
                # Triangular barycentric parameterization
                p_luff = p_tack.lerp(p_head, v)
                p_leech = p_clew.lerp(p_head, v)
                p = p_luff.lerp(p_leech, u)
                # Parabolic wind-filled sail billowing curve!
                billow = math.sin(u * math.pi) * math.sin(v * math.pi) * (1.0 - 0.35 * v)
                p += belly_dir * (belly * billow)
                row.append(bm.verts.new(p))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                f.material_index = 4  # sail_canvas
                f.smooth = True

    sail_belly_dir = Vector((-math.sin(boom_yaw), -math.cos(boom_yaw), 0.0)).normalized()
    # Mainsail
    build_sail(
        Vector((mast_x - 0.04, 0.0, boom_z + 0.04)),
        boom_end + Vector((0, 0, 0.04)),
        Vector((mast_x - 0.02, 0.0, 0.22 + mast_h - 0.14)),
        belly=0.28,
        belly_dir=sail_belly_dir,
    )
    # Jib foresail
    build_sail(
        bow_tip + Vector((-0.04, 0.0, 0.03)),
        Vector((mast_x + 0.18, -0.14, 0.62)),
        Vector((mast_x + 0.03, 0.0, 0.22 + mast_h - 0.36)),
        belly=0.18,
        belly_dir=sail_belly_dir,
    )

    # Standing rigging stays (forestay, backstay, shrouds)
    mast_top = Vector((mast_x, 0.0, 0.22 + mast_h - 0.12))
    _add_catenary_rope(bm, mast_top, bow_tip, sag=0.01, radius=0.009, segs=6, mat_idx=5)
    _add_catenary_rope(bm, mast_top, Vector((-1.05, 0.0, 0.26)), sag=0.02, radius=0.009, segs=6, mat_idx=5)
    _add_catenary_rope(bm, mast_top - Vector((0, 0, 0.22)), Vector((mast_x - 0.06, 0.44, 0.22)), sag=0.01, radius=0.009, segs=6, mat_idx=5)
    _add_catenary_rope(bm, mast_top - Vector((0, 0, 0.22)), Vector((mast_x - 0.06, -0.44, 0.22)), sag=0.01, radius=0.009, segs=6, mat_idx=5)

    # Tiny warm brass deck lantern hanging gently below the boom!
    bl_pos = boom_end.lerp(Vector((mast_x, 0.0, boom_z)), 0.38) + Vector((0, 0, -0.18))
    _add_cylinder(bm, bl_pos, 0.055, 0.065, 0.12, segs=6, mat_idx=7, smooth=False)
    _add_cylinder(bm, bl_pos + Vector((0, 0, 0.12)), 0.085, 0.02, 0.06, segs=6, mat_idx=6, smooth=False)

    # Small crimson pennant flag fluttering from masthead!
    for k in range(5):
        t0, t1 = k / 5.0, (k + 1) / 5.0
        p0 = Vector((mast_x - 0.03 - t0 * 0.44, -0.05 * math.sin(t0 * 5.0), 0.22 + mast_h - 0.04))
        p1 = Vector((mast_x - 0.03 - t1 * 0.44, -0.05 * math.sin(t1 * 5.0), 0.22 + mast_h - 0.04))
        h0, h1 = 0.09 * (1.0 - t0 * 0.85), 0.09 * (1.0 - t1 * 0.85)
        v0 = bm.verts.new(p0 + Vector((0, 0, -h0 * 0.5)))
        v1 = bm.verts.new(p1 + Vector((0, 0, -h1 * 0.5)))
        v2 = bm.verts.new(p1 + Vector((0, 0, h1 * 0.5)))
        v3 = bm.verts.new(p0 + Vector((0, 0, h0 * 0.5)))
        f = bm.faces.new((v0, v1, v2, v3))
        f.material_index = 2  # crimson pennant

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("CoastalSailboat")
    bm.to_mesh(mesh)
    bm.free()
    for key in mat_keys:
        mesh.materials.append(mats[key])

    boat_obj = _link_obj("Coastal_Sailboat", mesh, col)
    boat_obj.location = Vector((bx, by, bz))
    boat_obj.rotation_euler = Euler((roll, pitch, yaw), "XYZ")

    # Warm Point Light inside sailboat deck lantern
    rot_b = Euler((roll, pitch, yaw), "XYZ").to_matrix()
    bl_world = Vector((bx, by, bz)) + rot_b @ (bl_pos + Vector((0, 0, 0.05)))
    sl_data = bpy.data.lights.new("Sailboat_Lantern_Glow", type="POINT")
    sl_data.energy = 32.0
    sl_data.color = (1.0, 0.72, 0.30)
    sl_data.shadow_soft_size = 0.14
    sl_obj = bpy.data.objects.new("Sailboat_Lantern_Glow", sl_data)
    sl_obj.location = bl_world
    col.objects.link(sl_obj)

    # Mooring line from sailboat bow cleat cleanly tied to outer pier bollard (-3.98, -0.26, PIER_Z + 0.24)
    bow_cleat_w = Vector((bx, by, bz)) + rot_b @ Vector((1.12, 0.0, 0.36))
    pier_bollard_w = Vector((-3.98, PIER_LANDING_POS[1] - 0.51, PIER_Z + 0.24))
    bm_m = bmesh.new()
    _add_catenary_rope(bm_m, bow_cleat_w, pier_bollard_w, sag=0.18, radius=0.020, segs=12, mat_idx=0)
    m_moor = bpy.data.meshes.new("SailboatMooringLine")
    bm_m.to_mesh(m_moor)
    bm_m.free()
    m_moor.materials.append(mats["rope"])
    _link_obj("Sailboat_Mooring_Line", m_moor, col)

    return bx, by, yaw


# ---------------------------------------------------------------------------
# 3. FLOATING CHANNEL BUOY + WATERLINE FOAM COLLARS FOR PIER, BOAT & BUOY
# ---------------------------------------------------------------------------
def build_buoy_and_prop_foam(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    piling_coords: list[tuple[float, float]],
    boat_info: tuple[float, float, float],
) -> None:
    buoy_x, buoy_y = -3.95, -3.72
    buoy_z = get_wave_height(buoy_x, buoy_y)

    bm = bmesh.new()
    # 0: lighthouse_red, 1: lighthouse_white, 2: dark_iron, 3: window_glow
    mat_keys = ["lighthouse_red", "lighthouse_white", "dark_iron", "window_glow"]

    # Cylindrical striped navigation float + submerged ballast skirt
    _add_cylinder(bm, Vector((0, 0, -0.24)), 0.24, 0.28, 0.32, segs=18, mat_idx=0, smooth=True)
    _add_cylinder(bm, Vector((0, 0, 0.08)), 0.28, 0.26, 0.16, segs=18, mat_idx=1, smooth=True)
    _add_cylinder(bm, Vector((0, 0, 0.24)), 0.26, 0.16, 0.14, segs=18, mat_idx=0, smooth=True)
    # Iron lattice beacon tower on buoy
    for k in range(4):
        ang = math.tau * k / 4.0 + 0.4
        p0 = Vector((0.15 * math.cos(ang), 0.15 * math.sin(ang), 0.34))
        p1 = Vector((0.06 * math.cos(ang), 0.06 * math.sin(ang), 0.86))
        dv = p1 - p0
        _add_cylinder(bm, p0, 0.014, 0.012, dv.length, segs=6, mat_idx=2, smooth=True,
                      rot_euler=Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_euler("XYZ"))
    _add_cylinder(bm, Vector((0, 0, 0.84)), 0.09, 0.09, 0.04, segs=12, mat_idx=2, smooth=False)
    _add_cylinder(bm, Vector((0, 0, 0.88)), 0.065, 0.065, 0.12, segs=10, mat_idx=3, smooth=True)
    _add_cylinder(bm, Vector((0, 0, 1.00)), 0.085, 0.015, 0.05, segs=10, mat_idx=0, smooth=False)

    mesh = bpy.data.meshes.new("FloatingBuoy")
    bm.to_mesh(mesh)
    bm.free()
    for key in mat_keys:
        mesh.materials.append(mats[key])
    b_obj = _link_obj("Floating_Channel_Buoy", mesh, col)
    b_obj.location = Vector((buoy_x, buoy_y, buoy_z))
    b_obj.rotation_euler = Euler((math.radians(7.0), math.radians(-5.0), 0.4), "XYZ")

    # Hanging iron anchor chain descending visibly through the turquoise water to seabed!
    bm_ch = bmesh.new()
    z_bed = get_terrain_height(buoy_x + 0.12, buoy_y - 0.10)
    _add_catenary_rope(
        bm_ch,
        Vector((buoy_x, buoy_y, buoy_z - 0.24)),
        Vector((buoy_x + 0.15, buoy_y - 0.12, z_bed)),
        sag=0.10,
        radius=0.018,
        segs=10,
        mat_idx=0,
    )
    m_ch = bpy.data.meshes.new("BuoyAnchorChain")
    bm_ch.to_mesh(m_ch)
    bm_ch.free()
    m_ch.materials.append(mats["dark_iron"])
    _link_obj("Buoy_Anchor_Chain", m_ch, col)

    # Stylized White Seafoam Collars around Pier Pilings, Sailboat Hull & Floating Buoy!
    bm_f = bmesh.new()
    for idx, (px, py) in enumerate(piling_coords):
        add_foam_ring(bm_f, px, py, 0.10, 0.10, width=0.085, segs=28, seed=40 + idx * 5)
    bx, by, byaw = boat_info
    add_foam_ring(bm_f, bx, by, 1.16, 0.46, rot_z=byaw, width=0.14, segs=52, seed=99)
    add_foam_ring(bm_f, buoy_x, buoy_y, 0.26, 0.26, width=0.11, segs=36, seed=131)
    m_f = bpy.data.meshes.new("PropSeafoamRings")
    bm_f.to_mesh(m_f)
    bm_f.free()
    m_f.materials.append(mats["seafoam"])
    _link_obj("Prop_Seafoam_Rings", m_f, col)


# ---------------------------------------------------------------------------
# 4. WINDING STONE CLIFF STAIRCASE, ROPE-POST RAILING & FLAGSTONE PATHS
# ---------------------------------------------------------------------------
def build_winding_staircase_and_paths(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build winding embedded stone steps climbing from pier to cottage/lighthouse/observatory + rope railing."""
    bm = bmesh.new()
    # 0: stone_masonry, 1: weathered_timber, 2: rope, 3: dark_iron, 4: brass, 5: window_glow
    mat_keys = ["stone_masonry", "weathered_timber", "rope", "dark_iron", "brass", "window_glow"]

    # Control polyline climbing organically along the front cliff terrace from pier (-1.30, 0.25) -> cottage deck entrance (1.72, -1.05)
    stair_ctrl = [
        Vector((-1.32, 0.25, PIER_Z + 0.02)),
        Vector((-0.85, -0.05, 0.85)),
        Vector((-0.32, -0.48, 1.42)),
        Vector((0.28, -0.92, 2.02)),
        Vector((0.92, -1.16, 2.65)),
        Vector((1.55, -1.02, 3.16)),
        Vector((1.88, -0.78, 3.26)),
    ]

    # Resample smoothly into 24 stone steps
    def sample_poly(pts: list[Vector], n_steps: int) -> list[tuple[Vector, Vector]]:
        seg_lens = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
        tot = sum(seg_lens)
        out = []
        for s in range(n_steps):
            target = (s / max(1, n_steps - 1)) * tot
            acc = 0.0
            for i, sl in enumerate(seg_lens):
                if acc + sl >= target - 1e-6 or i == len(seg_lens) - 1:
                    lt = max(0.0, min(1.0, (target - acc) / max(1e-5, sl)))
                    pos = pts[i].lerp(pts[i + 1], lt)
                    tang = (pts[i + 1] - pts[i]).normalized()
                    out.append((pos, tang))
                    break
                acc += sl
        return out

    steps = sample_poly(stair_ctrl, 24)
    post_tops: list[Vector] = []
    rng = random.Random(515)

    for idx, (pos, tang) in enumerate(steps):
        # Ensure step top sits cleanly ABOVE local terrain surface (never buried or floating!)
        t_h = get_terrain_height(pos.x, pos.y)
        step_z = max(pos.z, t_h + 0.08)
        az = math.atan2(tang.y, tang.x)
        # Chunky sculpted stone step block with deep 0.85m embedded foundation skirt!
        sw = 0.72 + rng.uniform(-0.04, 0.04)
        sd = 0.34 + rng.uniform(-0.02, 0.02)
        skirt_h = 0.90
        _add_box(bm, Vector((pos.x, pos.y, step_z - skirt_h * 0.5)), (sd, sw, skirt_h), 0, (0, 0, az))
        # Slightly overhanging cap tread slab
        _add_box(bm, Vector((pos.x, pos.y, step_z + 0.03)), (sd + 0.04, sw + 0.05, 0.075), 0, (0, 0, az))

        # Weathered timber rope-railing posts along outer seaward side (-normal to tang, pointing -X/-Y)
        if idx % 3 == 0 and idx < len(steps) - 1:
            sea_side = Vector((tang.y, -tang.x, 0.0)).normalized()
            post_xy = Vector((pos.x, pos.y, 0.0)) + sea_side * (sw * 0.48)
            post_z_base = step_z - 0.35
            post_h = 0.98
            _add_cylinder(bm, Vector((post_xy.x, post_xy.y, post_z_base)), 0.050, 0.042, post_h, segs=8, mat_idx=1, smooth=True)
            post_tops.append(Vector((post_xy.x, post_xy.y, post_z_base + post_h - 0.08)))

            # Add 2 warm coastal trail post lanterns along the climb (at steps 6 and 15!)
            if idx in (6, 15):
                lt_pos = Vector((post_xy.x, post_xy.y, post_z_base + post_h + 0.02))
                _add_cylinder(bm, lt_pos, 0.055, 0.068, 0.13, segs=6, mat_idx=5, smooth=False)
                _add_cylinder(bm, lt_pos + Vector((0, 0, 0.13)), 0.095, 0.02, 0.065, segs=6, mat_idx=4, smooth=False)

    # Twisted sagging hemp ropes strung smoothly between all staircase posts!
    for i in range(len(post_tops) - 1):
        _add_catenary_rope(bm, post_tops[i], post_tops[i + 1], sag=0.11, radius=0.022, segs=8, mat_idx=2)
        _add_catenary_rope(bm, post_tops[i] - Vector((0, 0, 0.28)), post_tops[i + 1] - Vector((0, 0, 0.28)), sag=0.09, radius=0.016, segs=8, mat_idx=2)

    # 2. Upper Flagstone Stepping Paths connecting Cottage Terrace -> Lighthouse Door & Observatory Door!
    upper_paths = [
        # Cottage terrace up to Lighthouse doorway
        [Vector((1.75, -0.45, 3.25)), Vector((1.25, 0.35, 3.58)), Vector((0.95, 1.05, 3.92)), Vector((1.18, 1.48, 4.18))],
        # Mid terrace across to Observatory entrance door
        [Vector((1.05, 0.95, 3.82)), Vector((0.52, 1.78, 3.68)), Vector((0.15, 2.42, 3.45)), Vector((-0.08, 2.82, 3.36))],
    ]
    for path_pts in upper_paths:
        stones = sample_poly(path_pts, 11)
        for s_pos, s_tang in stones:
            zh = get_terrain_height(s_pos.x, s_pos.y)
            az = math.atan2(s_tang.y, s_tang.x) + rng.uniform(-0.25, 0.25)
            rx = rng.uniform(0.24, 0.34)
            ry = rng.uniform(0.32, 0.44)
            _add_cylinder(bm, Vector((s_pos.x, s_pos.y, zh - 0.14)), rx, ry * 0.85, 0.20, segs=7, mat_idx=0, smooth=False, rot_euler=(0, 0, az))

    # Low rustic coastal stone garden wall edging the summit ridge between lighthouse & cottage
    wall_pts = [Vector((2.75, 0.68, 0.0)), Vector((3.25, 0.88, 0.0)), Vector((3.72, 0.98, 0.0))]
    for wp, wt in sample_poly(wall_pts, 8):
        zh = get_terrain_height(wp.x, wp.y)
        _add_box(bm, Vector((wp.x, wp.y, zh + 0.14)), (0.34, 0.24, 0.42), 0, (0, 0, math.atan2(wt.y, wt.x)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("CliffStaircaseAndPaths")
    bm.to_mesh(mesh)
    bm.free()
    for key in mat_keys:
        mesh.materials.append(mats[key])
    _link_obj("Cliff_Staircase_And_Paths", mesh, col)


# ---------------------------------------------------------------------------
# 5. WINDSWEPT COASTAL PINES, GRASS TUFTS, WILDFLOWERS & SOARING SEAGULLS
# ---------------------------------------------------------------------------
def _add_pine_foliage_pad(
    bm: bmesh.types.BMesh,
    center: Vector,
    rx: float,
    ry: float,
    rz: float,
    mat_idx: int,
    seed: int,
) -> None:
    """Sculpt a layered, ruffled flat-bottomed Ghibli coastal pine foliage pad (NOT a sphere!)."""
    rng = random.Random(seed)
    # Build cluster of 5-7 overlapping scalloped needle sub-pads forming an iconic wind-carved tier
    n_lobes = rng.randint(5, 7)
    for k in range(n_lobes):
        ang = math.tau * k / n_lobes + rng.uniform(-0.3, 0.3)
        dist = 0.0 if k == 0 else rng.uniform(0.32, 0.58)
        off = Vector((rx * dist * math.cos(ang), ry * dist * math.sin(ang), rng.uniform(-0.04, 0.07)))
        l_rx = rx * rng.uniform(0.46, 0.64)
        l_ry = ry * rng.uniform(0.46, 0.64)
        l_rz = rz * rng.uniform(0.65, 1.05)

        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        verts = res["verts"]
        for v in verts:
            p = v.co.copy()
            # Organic ruffled pine-needle silhouette
            az = math.atan2(p.y, p.x)
            ruffle = 1.0 + 0.18 * math.sin(5.0 * az + seed + k) + 0.11 * math.cos(8.0 * az - k * 1.7)
            p.x *= l_rx * ruffle
            p.y *= l_ry * ruffle
            # Flat-bottomed, domed-top Ghibli cloud-pine silhouette!
            if p.z < 0.0:
                p.z *= l_rz * 0.42
            else:
                p.z *= l_rz * (0.95 + 0.14 * math.sin(az * 4.0 + k))
            w = center + off + p
            # Keep safely inside diorama bounds
            w.x = max(-HALF_SIZE + 0.12, min(HALF_SIZE - 0.12, w.x))
            w.y = max(-HALF_SIZE + 0.12, min(HALF_SIZE - 0.12, w.y))
            v.co = w
        vset = set(verts)
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mat_idx
                f.smooth = True


def _add_windswept_pine(
    bm: bmesh.types.BMesh,
    base_xy: tuple[float, float],
    height: float,
    lean_dir: Vector,
    lean_amt: float,
    seed: int,
) -> None:
    """Build a gnarled windswept coastal cypress/pine tree with sculpted curved trunk & layered foliage pads."""
    rng = random.Random(seed)
    bx, by = base_xy
    bz = get_terrain_height(bx, by) - 0.18  # Rooted solidly into cliff turf!
    ld = Vector((lean_dir.x, lean_dir.y, 0.0)).normalized()
    perp = Vector((-ld.y, ld.x, 0.0))

    # Gnarled curved main trunk (8 tapered segments)
    n_segs = 8
    r_base = 0.14 * (height / 2.6)
    pts = []
    for s in range(n_segs + 1):
        t = s / n_segs
        # Windswept S-bend trunk leaning gracefully inland
        bend = lean_amt * (t ** 1.45) + 0.14 * math.sin(t * math.pi * 1.6 + seed)
        side_wob = 0.08 * math.sin(t * math.pi * 2.0 + seed * 1.3)
        p = Vector((bx, by, bz + height * t)) + ld * bend + perp * side_wob
        pts.append(p)

    # Loft trunk tube
    sides = 8
    prev_ring = None
    for s, p in enumerate(pts):
        t = s / n_segs
        rad = r_base * (1.0 - 0.72 * t)
        if s == 0:
            rad *= 1.35  # Root flare!
        ring = []
        for k in range(sides):
            ang = math.tau * k / sides
            ring.append(bm.verts.new((p.x + rad * math.cos(ang), p.y + rad * math.sin(ang), p.z)))
        if prev_ring is not None:
            for k in range(sides):
                kn = (k + 1) % sides
                f = bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
                f.material_index = 0  # pine_bark
                f.smooth = True
        prev_ring = ring

    # 4-5 windswept lateral limbs carrying sculpted layered pine foliage pads!
    limb_specs = [
        (0.46, 0.25, 0.72, 0.68, 0.56, 0.24),
        (0.60, -1.15, 0.68, 0.64, 0.54, 0.22),
        (0.72, 0.85, 0.65, 0.62, 0.52, 0.22),
        (0.84, -0.35, 0.58, 0.58, 0.48, 0.20),
        (0.98, 0.10, 0.36, 0.72, 0.58, 0.26),  # Wind-swept crown canopy pad
    ]
    for l_idx, (ht, ang_off, reach, prx, pry, prz) in enumerate(limb_specs):
        p_idx = min(n_segs - 1, int(ht * n_segs))
        p_start = pts[p_idx]
        # Limbs swept heavily downwind (+ld)!
        b_dir = (ld * math.cos(ang_off * 0.6) + perp * math.sin(ang_off * 0.6) + Vector((0, 0, 0.22))).normalized()
        p_tip = p_start + b_dir * (reach * (height / 2.5))
        # Tapered branch segment
        dv = p_tip - p_start
        _add_cylinder(
            bm,
            p_start,
            r_base * 0.36 * (1.0 - ht * 0.5),
            r_base * 0.14,
            dv.length,
            segs=6,
            mat_idx=0,
            smooth=True,
            rot_euler=Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_euler("XYZ"),
        )
        # Sculpted flat-bottomed foliage pad crowning each branch tip
        sc = height / 2.6
        _add_pine_foliage_pad(bm, p_tip + Vector((0, 0, 0.08 * sc)), prx * sc, pry * sc, prz * sc, mat_idx=1, seed=seed + l_idx * 19)


def build_coastal_flora_and_seagulls(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    # 1. Windswept Coastal Cypress / Pine Trees framing the cliff skyline!
    bm_trees = bmesh.new()
    wind = Vector((0.76, 0.65, 0.0)).normalized()  # Sea breeze blowing inland from (-X, -Y) toward (+X, +Y)!
    tree_specs = [
        # (x, y, height, lean_amount, seed)
        ((4.25, 1.55), 3.10, 0.78, 101),   # Tall sentinel pine behind cottage & lighthouse
        ((0.68, 4.55), 2.65, 0.66, 202),   # Sculptural pine between lighthouse & observatory
        ((4.52, -1.92), 1.95, 0.55, 303),  # Coastal pine framing cottage right cliff shoulder
        ((-1.62, 4.42), 1.72, 0.52, 404),  # Gnarled wind-sculpted pine beside observatory
        ((4.15, 3.85), 2.85, 0.72, 505),   # Back ridge pine completing lush Ghibli silhouette
    ]
    for xy, h, lean, sd in tree_specs:
        _add_windswept_pine(bm_trees, xy, h, wind, lean, sd)

    m_trees = bpy.data.meshes.new("WindsweptCoastalPines")
    bm_trees.to_mesh(m_trees)
    bm_trees.free()
    m_trees.materials.append(mats["pine_bark"])
    m_trees.materials.append(mats["pine_foliage"])
    _link_obj("Windswept_Coastal_Pines", m_trees, col)

    # 2. Lush Coastal Grass Tufts & Tiny Cliffside Wildflowers
    bm_gf = bmesh.new()
    # 0: grass_blade, 1: flower_yellow, 2: flower_coral, 3: flower_white
    rng = random.Random(616)

    def is_clear_for_flora(x: float, y: float) -> bool:
        if abs(x) > HALF_SIZE - 0.35 or abs(y) > HALF_SIZE - 0.35:
            return False
        zh = get_terrain_height(x, y)
        if zh < 2.65:
            return False
        # Strictly place grass tufts & wildflowers on gentle grassy summit ledges (NEVER sheer vertical cliffs!)
        slope_x = abs(get_terrain_height(x + 0.16, y) - get_terrain_height(x - 0.16, y)) / 0.32
        slope_y = abs(get_terrain_height(x, y + 0.16) - get_terrain_height(x, y - 0.16)) / 0.32
        if math.hypot(slope_x, slope_y) > 0.58:
            return False
        # Avoid inside building footprints
        if math.hypot(x - LIGHTHOUSE_POS[0], y - LIGHTHOUSE_POS[1]) < 1.48:
            return False
        if math.hypot(x - COTTAGE_POS[0], y - COTTAGE_POS[1]) < 1.72:
            return False
        if math.hypot(x - OBSERVATORY_POS[0], y - OBSERVATORY_POS[1]) < 1.26:
            return False
        return True

    placed = 0
    attempts = 0
    while placed < 85 and attempts < 600:
        attempts += 1
        gx = rng.uniform(-2.0, 5.1)
        gy = rng.uniform(-2.4, 5.1)
        if not is_clear_for_flora(gx, gy):
            continue
        gz = get_terrain_height(gx, gy) - 0.03
        # Add tuft of 5 curved tapered grass blades leaning subtly with sea breeze
        for b in range(5):
            ang = math.tau * b / 5.0 + rng.uniform(-0.3, 0.3)
            bh = rng.uniform(0.18, 0.34)
            bw = rng.uniform(0.035, 0.055)
            lean_x = 0.08 * math.cos(ang) + 0.05
            lean_y = 0.08 * math.sin(ang) + 0.04
            bx0, by0 = gx + rng.uniform(-0.07, 0.07), gy + rng.uniform(-0.07, 0.07)
            dx, dy = -math.sin(ang) * bw * 0.5, math.cos(ang) * bw * 0.5
            v0 = bm_gf.verts.new((bx0 - dx, by0 - dy, gz))
            v1 = bm_gf.verts.new((bx0 + dx, by0 + dy, gz))
            v2 = bm_gf.verts.new((bx0 + lean_x * 0.45 + dx * 0.55, by0 + lean_y * 0.45 + dy * 0.55, gz + bh * 0.55))
            v3 = bm_gf.verts.new((bx0 + lean_x * 0.45 - dx * 0.55, by0 + lean_y * 0.45 - dy * 0.55, gz + bh * 0.55))
            v4 = bm_gf.verts.new((bx0 + lean_x, by0 + lean_y, gz + bh))
            f1 = bm_gf.faces.new((v0, v1, v2, v3))
            f2 = bm_gf.faces.new((v3, v2, v4))
            f1.material_index = 0
            f2.material_index = 0
            f1.smooth = True
            f2.smooth = True

        # 45% of grass tufts bloom with 2-3 bright coastal wildflowers!
        if rng.random() < 0.48:
            f_mat = rng.choice([1, 2, 3])
            for _ in range(rng.randint(2, 3)):
                fx = gx + rng.uniform(-0.14, 0.14)
                fy = gy + rng.uniform(-0.14, 0.14)
                fz = get_terrain_height(fx, fy) + rng.uniform(0.14, 0.25)
                res_fl = bmesh.ops.create_icosphere(bm_gf, subdivisions=1, radius=rng.uniform(0.036, 0.052))
                for v in res_fl["verts"]:
                    v.co += Vector((fx, fy, fz))
                vset = set(res_fl["verts"])
                for f in bm_gf.faces:
                    if all(v in vset for v in f.verts):
                        f.material_index = f_mat
                        f.smooth = True
        placed += 1

    m_gf = bpy.data.meshes.new("CoastalGrassAndWildflowers")
    bm_gf.to_mesh(m_gf)
    bm_gf.free()
    for key in ["grass_blade", "flower_yellow", "flower_coral", "flower_white"]:
        m_gf.materials.append(mats[key])
    _link_obj("Coastal_Grass_And_Wildflowers", m_gf, col)

    # 3. 4 Stylized Soaring White Seagulls gliding gracefully near the lighthouse top & over the bay!
    bm_gulls = bmesh.new()
    # 0: seagull_white, 1: seagull_tip, 2: seagull_beak
    gull_specs = [
        # (pos, yaw, bank_roll, scale)
        (Vector((-1.55, 0.15, 7.85)), math.radians(-35), math.radians(18), 0.56),
        (Vector((-0.35, -2.15, 7.15)), math.radians(15), math.radians(-16), 0.50),
        (Vector((0.75, 0.35, 9.25)), math.radians(-62), math.radians(22), 0.52),
        (Vector((3.55, -2.55, 6.65)), math.radians(145), math.radians(14), 0.48),
    ]
    for gpos, gyaw, gbank, gsc in gull_specs:
        rot_g = Euler((gbank, math.radians(-6), gyaw), "XYZ").to_matrix()

        def xform(p: Vector) -> Vector:
            return gpos + rot_g @ (p * gsc)

        # Streamlined gull body
        res_b = bmesh.ops.create_icosphere(bm_gulls, subdivisions=1, radius=1.0)
        for v in res_b["verts"]:
            v.co = xform(Vector((v.co.x * 0.34, v.co.y * 0.11, v.co.z * 0.10)))
        vset = set(res_b["verts"])
        for f in bm_gulls.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 0
                f.smooth = True

        # Orange beak at front (+X)
        res_bk = bmesh.ops.create_cone(bm_gulls, cap_ends=True, segments=6, radius1=0.045, radius2=0.005, depth=0.14)
        rot_bk = Euler((0, math.pi * 0.5, 0), "XYZ").to_matrix()
        for v in res_bk["verts"]:
            p = rot_bk @ v.co + Vector((0.38, 0.0, -0.01))
            v.co = xform(p)
        vset_bk = set(res_bk["verts"])
        for f in bm_gulls.faces:
            if all(v in vset_bk for v in f.verts):
                f.material_index = 2
                f.smooth = True

        # Fanned white tail
        t_pts = [Vector((-0.26, -0.04, 0.01)), Vector((-0.26, 0.04, 0.01)), Vector((-0.52, 0.12, 0.03)), Vector((-0.52, -0.12, 0.03))]
        ft = bm_gulls.faces.new([bm_gulls.verts.new(xform(p)) for p in t_pts])
        ft.material_index = 0

        # Graceful cambered M-arched gull wings (inner white + outer dark slate wingtips!)
        for side in (-1, 1):
            # Wing stations from root (0) -> elbow (0.45) -> wrist (0.82) -> tip (1.15)
            w_stations = [
                (0.06, 0.02, 0.09, -0.14, 0.02),
                (0.45, 0.14, 0.06, -0.16, 0.16),
                (0.84, 0.10, -0.04, -0.18, 0.06),
                (1.16, 0.02, -0.12, -0.16, -0.04),
            ]
            w_rows = []
            for y_d, z_off, x_lead, x_trail, _ in w_stations:
                vl = bm_gulls.verts.new(xform(Vector((x_lead, side * y_d, z_off))))
                vt = bm_gulls.verts.new(xform(Vector((x_trail, side * y_d, z_off - 0.015))))
                w_rows.append((vl, vt))
            for k in range(len(w_rows) - 1):
                a0, b0 = w_rows[k]
                a1, b1 = w_rows[k + 1]
                verts_f = (a0, a1, b1, b0) if side > 0 else (a0, b0, b1, a1)
                fw = bm_gulls.faces.new(verts_f)
                fw.material_index = 1 if (k == len(w_rows) - 2) else 0  # Dark slate wingtips!
                fw.smooth = True

    m_gulls = bpy.data.meshes.new("SoaringSeagulls")
    bm_gulls.to_mesh(m_gulls)
    bm_gulls.free()
    for key in ["seagull_white", "seagull_tip", "seagull_beak"]:
        m_gulls.materials.append(mats[key])
    _link_obj("Soaring_Seagulls", m_gulls, col)
