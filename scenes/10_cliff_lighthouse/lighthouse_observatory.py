"""Refined summit architecture: Red-White Lighthouse (smooth dome ribs & dramatic beam), Cottage + Deck & Smooth-Slit Copper Observatory."""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler

from ocean_cliff import (
    LIGHTHOUSE_POS,
    LIGHTHOUSE_Z,
    COTTAGE_POS,
    COTTAGE_Z,
    OBSERVATORY_POS,
    OBSERVATORY_Z,
)

COTTAGE_YAW = math.radians(-38.0)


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
    smooth: bool = False,
) -> list:
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    sx, sy, sz = size
    rot_m = Euler(rot_euler, "XYZ").to_matrix()
    for v in verts:
        p = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        v.co = rot_m @ p + center
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = smooth
    return verts


def _add_cylinder(
    bm: bmesh.types.BMesh,
    base_center: Vector,
    r_bot: float,
    r_top: float,
    height: float,
    segs: int = 24,
    mat_idx: int = 0,
    cap_ends: bool = True,
    smooth: bool = True,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list:
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segs,
        radius1=r_bot,
        radius2=r_top,
        depth=height,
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


def _add_lofted_tube(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    radius: float,
    sides: int = 8,
    mat_idx: int = 0,
    smooth: bool = True,
) -> None:
    """Smooth continuous lofted tube along a 3D curve (zero jagged box-steps!)."""
    prev_ring = None
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
        sa = tang.cross(up).normalized()
        sb = tang.cross(sa).normalized()
        ring = [bm.verts.new(p + (sa * math.cos(math.tau * k / sides) + sb * math.sin(math.tau * k / sides)) * radius) for k in range(sides)]
        if prev_ring is not None:
            for k in range(sides):
                kn = (k + 1) % sides
                f = bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
                f.material_index = mat_idx
                f.smooth = smooth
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


def _add_wall_sconce(
    bm: bmesh.types.BMesh,
    pos: Vector,
    out_dir: Vector,
    idx_iron: int,
    idx_brass: int,
    idx_glow: int,
    scale: float = 1.0,
) -> None:
    d = out_dir.normalized()
    az = math.atan2(d.y, d.x)
    _add_box(bm, pos + d * (0.03 * scale), (0.06 * scale, 0.08 * scale, 0.14 * scale), idx_iron, (0, 0, az))
    _add_box(bm, pos + d * (0.10 * scale) + Vector((0, 0, 0.04 * scale)), (0.16 * scale, 0.03 * scale, 0.03 * scale), idx_iron, (0, 0, az))
    l_pos = pos + d * (0.16 * scale)
    _add_cylinder(bm, l_pos + Vector((0, 0, -0.09 * scale)), 0.065 * scale, 0.055 * scale, 0.13 * scale, segs=8, mat_idx=idx_glow, smooth=False)
    _add_cylinder(bm, l_pos + Vector((0, 0, 0.04 * scale)), 0.09 * scale, 0.02 * scale, 0.07 * scale, segs=8, mat_idx=idx_brass, smooth=False)
    _add_cylinder(bm, l_pos + Vector((0, 0, -0.12 * scale)), 0.05 * scale, 0.07 * scale, 0.035 * scale, segs=8, mat_idx=idx_iron, smooth=False)


# ---------------------------------------------------------------------------
# 1. ICONIC RED-AND-WHITE STRIPED LIGHTHOUSE
# ---------------------------------------------------------------------------
def build_lighthouse(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    lx, ly = LIGHTHOUSE_POS
    z0 = LIGHTHOUSE_Z

    bm = bmesh.new()
    mat_keys = [
        "lighthouse_white",
        "lighthouse_red",
        "stone_masonry",
        "dark_iron",
        "brass",
        "lighthouse_dome_red",
        "fresnel_glow",
        "window_glow",
        "cottage_wood",
    ]

    # 1. Stone foundation plinth embedded deep into summit rock
    _add_cylinder(bm, Vector((lx, ly, z0 - 0.65)), 1.38, 1.24, 1.05, segs=28, mat_idx=2, smooth=False)
    _add_cylinder(bm, Vector((lx, ly, z0 + 0.40)), 1.28, 1.15, 0.18, segs=28, mat_idx=2, smooth=False)

    # 2. Tapered cylindrical tower with 5 crisp alternating White / Crimson-Red bands
    z_bot = z0 + 0.55
    z_top = z0 + 4.25
    r_base = 1.08
    r_head = 0.74
    n_bands = 5
    band_h = (z_top - z_bot) / n_bands
    for b in range(n_bands):
        zb0 = z_bot + b * band_h
        t0, t1 = b / n_bands, (b + 1) / n_bands
        rb0 = r_base + (r_head - r_base) * t0
        rb1 = r_base + (r_head - r_base) * t1
        mat_idx = 0 if (b % 2 == 0) else 1
        _add_cylinder(bm, Vector((lx, ly, zb0)), rb0, rb1, band_h + 0.004, segs=40, mat_idx=mat_idx, smooth=True)
        if b > 0:
            _add_cylinder(bm, Vector((lx, ly, zb0 - 0.022)), rb0 + 0.022, rb0 + 0.022, 0.044, segs=40, mat_idx=0, smooth=True)

    # 3. Arched stone entrance doorway facing approach (-132 deg)
    door_az = math.radians(-132.0)
    d_dir = Vector((math.cos(door_az), math.sin(door_az), 0.0))
    d_pos = Vector((lx, ly, z0 + 0.55)) + d_dir * 1.06
    _add_box(bm, d_pos + Vector((0, 0, 0.48)), (0.34, 0.62, 1.02), 2, (0, 0, door_az))
    _add_box(bm, d_pos + d_dir * 0.06 + Vector((0, 0, 0.96)), (0.38, 0.72, 0.14), 2, (0, 0, door_az))
    _add_box(bm, d_pos + d_dir * 0.14 + Vector((0, 0, 0.44)), (0.08, 0.44, 0.88), 8, (0, 0, door_az))
    _add_box(bm, d_pos + d_dir * 0.16 + Vector((0, 0, 0.74)), (0.05, 0.24, 0.16), 7, (0, 0, door_az))
    _add_box(bm, d_pos + d_dir * 0.30 + Vector((0, 0, -0.08)), (0.34, 0.76, 0.26), 2, (0, 0, door_az))
    _add_box(bm, d_pos + d_dir * 0.56 + Vector((0, 0, -0.26)), (0.34, 0.84, 0.28), 2, (0, 0, door_az))
    _add_wall_sconce(bm, d_pos + d_dir * 0.18 + Vector((0, 0, 1.10)), d_dir, 3, 4, 7, scale=0.95)

    # 4. Recessed glowing brass-framed circular porthole windows
    portholes = [
        (z_bot + 1.15, math.radians(-132.0)),
        (z_bot + 2.15, math.radians(-132.0)),
        (z_bot + 3.05, math.radians(-132.0)),
        (z_bot + 1.55, math.radians(-62.0)),
        (z_bot + 2.75, math.radians(-62.0)),
        (z_bot + 2.10, math.radians(155.0)),
    ]
    for pz, paz in portholes:
        frac = (pz - z_bot) / (z_top - z_bot)
        r_wall = r_base + (r_head - r_base) * frac
        pdir = Vector((math.cos(paz), math.sin(paz), 0.0))
        ppos = Vector((lx, ly, pz)) + pdir * (r_wall - 0.03)
        rot_p = (0.0, math.pi * 0.5, paz)
        _add_cylinder(bm, ppos, 0.17, 0.17, 0.11, segs=20, mat_idx=4, smooth=True, rot_euler=rot_p)
        _add_cylinder(bm, ppos + pdir * 0.02, 0.125, 0.125, 0.10, segs=20, mat_idx=7, smooth=True, rot_euler=rot_p)
        _add_box(bm, ppos + pdir * 0.115, (0.02, 0.25, 0.022), 3, (0, 0, paz))
        _add_box(bm, ppos + pdir * 0.115, (0.02, 0.022, 0.25), 3, (0, 0, paz))

    # 5. Cantilevered Dark-Iron Gallery Catwalk + Corbel Brackets + Ornate Railing
    z_gal = z_top
    _add_cylinder(bm, Vector((lx, ly, z_gal - 0.16)), 0.78, 1.02, 0.16, segs=40, mat_idx=2, smooth=False)
    _add_cylinder(bm, Vector((lx, ly, z_gal)), 1.14, 1.14, 0.12, segs=40, mat_idx=3, smooth=False)
    for k in range(16):
        ang = math.tau * k / 16.0
        bdir = Vector((math.cos(ang), math.sin(ang), 0.0))
        bpos = Vector((lx, ly, z_gal - 0.16)) + bdir * 0.88
        _add_box(bm, bpos, (0.34, 0.06, 0.26), 3, (0.0, math.radians(-28.0), ang))

    r_rail = 1.07
    z_rail_bot = z_gal + 0.12
    z_rail_top = z_gal + 0.76
    n_posts = 24
    for k in range(n_posts):
        ang = math.tau * k / n_posts
        px = lx + r_rail * math.cos(ang)
        py = ly + r_rail * math.sin(ang)
        rad_p = 0.026 if (k % 3 == 0) else 0.015
        _add_cylinder(bm, Vector((px, py, z_rail_bot)), rad_p, rad_p, z_rail_top - z_rail_bot, segs=8, mat_idx=3, smooth=True)
        if k % 3 == 0:
            res_b = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.036)
            for v in res_b["verts"]:
                v.co += Vector((px, py, z_rail_top + 0.03))
            vset = set(res_b["verts"])
            for f in bm.faces:
                if all(v in vset for v in f.verts):
                    f.material_index = 4
                    f.smooth = True

    for z_ring, r_tube in [(z_rail_top, 0.022), (z_rail_bot + 0.34, 0.015)]:
        ring_pts = [Vector((lx + r_rail * math.cos(math.tau * k / 36.0), ly + r_rail * math.sin(math.tau * k / 36.0), z_ring)) for k in range(37)]
        _add_lofted_tube(bm, ring_pts, r_tube, sides=8, mat_idx=3, smooth=True)

    # 6. Multi-Pane Lantern Room + Gleaming Brass Fresnel Lens Core
    z_lan0 = z_gal + 0.12
    z_parapet_top = z_lan0 + 0.36
    z_lan_top = z_lan0 + 1.18
    r_lan = 0.68

    _add_cylinder(bm, Vector((lx, ly, z_lan0)), r_lan + 0.03, r_lan + 0.02, 0.36, segs=36, mat_idx=1, smooth=True)
    _add_cylinder(bm, Vector((lx, ly, z_lan_top - 0.04)), r_lan + 0.05, r_lan + 0.08, 0.08, segs=36, mat_idx=4, smooth=True)

    n_mul = 12
    for k in range(n_mul):
        ang = math.tau * k / n_mul
        mx = lx + r_lan * math.cos(ang)
        my = ly + r_lan * math.sin(ang)
        _add_cylinder(bm, Vector((mx, my, z_parapet_top)), 0.022, 0.022, z_lan_top - z_parapet_top, segs=8, mat_idx=3, smooth=True)
    z_mid_g = 0.5 * (z_parapet_top + z_lan_top)
    mid_ring = [Vector((lx + r_lan * math.cos(math.tau * k / 36.0), ly + r_lan * math.sin(math.tau * k / 36.0), z_mid_g)) for k in range(37)]
    _add_lofted_tube(bm, mid_ring, 0.016, sides=8, mat_idx=3, smooth=True)

    z_fres_c = 0.5 * (z_parapet_top + z_lan_top)
    _add_cylinder(bm, Vector((lx, ly, z_parapet_top)), 0.24, 0.28, 0.14, segs=20, mat_idx=4, smooth=True)
    fres_steps = [
        (-0.22, 0.28, 0.34, 0.10),
        (-0.12, 0.34, 0.39, 0.11),
        (-0.01, 0.40, 0.40, 0.12),
        (0.11, 0.39, 0.34, 0.11),
        (0.22, 0.34, 0.26, 0.10),
    ]
    for dz, r0, r1, h in fres_steps:
        _add_cylinder(bm, Vector((lx, ly, z_fres_c + dz)), r0, r1, h, segs=28, mat_idx=6, smooth=True)
        _add_cylinder(bm, Vector((lx, ly, z_fres_c + dz + h - 0.012)), r1 + 0.016, r1 + 0.016, 0.022, segs=28, mat_idx=4, smooth=True)
    for k in range(4):
        ang = math.tau * k / 4.0 + 0.4
        _add_cylinder(bm, Vector((lx + 0.40 * math.cos(ang), ly + 0.40 * math.sin(ang), z_fres_c - 0.22)), 0.020, 0.020, 0.52, segs=8, mat_idx=4, smooth=True)

    # 7. Smooth Crimson-Copper Ribbed Dome Roof (smooth lofted meridian ribs -> ZERO spikes!)
    z_dome0 = z_lan_top
    dome_r = 0.77
    dome_h = 0.64
    rings = 14
    segs_d = 36
    ring_verts = []
    for r_i in range(rings + 1):
        t = r_i / rings
        ang_lat = t * (math.pi * 0.5)
        rr = dome_r * (math.cos(ang_lat) ** 0.88)
        zz = z_dome0 + dome_h * (math.sin(ang_lat) ** 1.05)
        if r_i == rings:
            ring_verts.append([bm.verts.new((lx, ly, z_dome0 + dome_h))])
        else:
            ring_verts.append([bm.verts.new((lx + rr * math.cos(math.tau * s / segs_d), ly + rr * math.sin(math.tau * s / segs_d), zz)) for s in range(segs_d)])
    for r_i in range(rings):
        cur, nxt = ring_verts[r_i], ring_verts[r_i + 1]
        if len(nxt) == 1:
            for s in range(segs_d):
                f = bm.faces.new((cur[s], cur[(s + 1) % segs_d], nxt[0]))
                f.material_index = 5
                f.smooth = True
        else:
            for s in range(segs_d):
                sn = (s + 1) % segs_d
                f = bm.faces.new((cur[s], cur[sn], nxt[sn], nxt[s]))
                f.material_index = 5
                f.smooth = True

    # Smooth continuous lofted brass standing-seam ribs hugging the dome curvature!
    for k in range(8):
        az = math.tau * k / 8.0
        rib_pts = []
        for r_i in range(15):
            a = (r_i / 14.0) * (math.pi * 0.46)
            rr = dome_r * (math.cos(a) ** 0.88) + 0.012
            zz = z_dome0 + dome_h * (math.sin(a) ** 1.05)
            rib_pts.append(Vector((lx + rr * math.cos(az), ly + rr * math.sin(az), zz)))
        _add_lofted_tube(bm, rib_pts, 0.014, sides=6, mat_idx=4, smooth=True)

    # Brass ventilator ball, lightning finial & directional weather vane
    z_apex = z_dome0 + dome_h
    _add_cylinder(bm, Vector((lx, ly, z_apex - 0.04)), 0.14, 0.10, 0.10, segs=18, mat_idx=4, smooth=True)
    res_sp = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.12)
    for v in res_sp["verts"]:
        v.co += Vector((lx, ly, z_apex + 0.14))
    vset = set(res_sp["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = 4
            f.smooth = True
    _add_cylinder(bm, Vector((lx, ly, z_apex + 0.22)), 0.024, 0.008, 0.56, segs=12, mat_idx=4, smooth=True)
    vane_z = z_apex + 0.50
    vane_az = math.radians(-165.0)
    _add_box(bm, Vector((lx, ly, vane_z)), (0.76, 0.018, 0.018), 4, (0, 0, vane_az))
    _add_cylinder(bm, Vector((lx, ly, vane_z)) + Vector((math.cos(vane_az), math.sin(vane_az), 0)) * 0.36,
                  0.055, 0.003, 0.14, segs=4, mat_idx=4, smooth=False, rot_euler=(0, math.pi * 0.5, vane_az))
    _add_box(bm, Vector((lx, ly, vane_z)) - Vector((math.cos(vane_az), math.sin(vane_az), 0)) * 0.34,
             (0.18, 0.014, 0.11), 4, (0, 0, vane_az))
    _add_box(bm, Vector((lx, ly, vane_z - 0.12)), (0.34, 0.016, 0.016), 3, (0, 0, 0))
    _add_box(bm, Vector((lx, ly, vane_z - 0.12)), (0.016, 0.34, 0.016), 3, (0, 0, 0))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("LighthouseTower")
    bm.to_mesh(mesh)
    bm.free()
    for key in mat_keys:
        mesh.materials.append(mats[key])
    _link_obj("Lighthouse_Tower", mesh, col)

    bm_g = bmesh.new()
    _add_cylinder(bm_g, Vector((lx, ly, z_parapet_top)), r_lan - 0.015, r_lan - 0.015, z_lan_top - z_parapet_top, segs=40, mat_idx=0, cap_ends=False, smooth=True)
    m_glass = bpy.data.meshes.new("LighthouseLanternGlass")
    bm_g.to_mesh(m_glass)
    bm_g.free()
    m_glass.materials.append(mats["lantern_glass"])
    _link_obj("Lighthouse_Lantern_Glass", m_glass, col)

    # 8. Sweeping Golden Lighthouse Light Beam aimed poetically across the twilight sky (-X / seaward-left!)
    # Sweeping sideways (~65 deg to hero camera) makes the luminous mist cone breathtaking in hero, close2 AND alt!
    beam_origin = Vector((lx, ly, z_fres_c))
    beam_target = Vector((-4.8, 1.5, 7.6))
    beam_dir = (beam_target - beam_origin).normalized()
    rot_quat = Vector((0.0, 0.0, 1.0)).rotation_difference(beam_dir)

    for idx, (r0, r1, length) in enumerate([(0.24, 1.25, 6.8), (0.34, 2.05, 6.0)]):
        bm_b = bmesh.new()
        segs_b = 48
        rings_b = 12
        rverts = []
        for ri in range(rings_b + 1):
            t = ri / rings_b
            rr = r0 + (r1 - r0) * t
            zz = length * t
            rverts.append([bm_b.verts.new((rr * math.cos(math.tau * s / segs_b), rr * math.sin(math.tau * s / segs_b), zz)) for s in range(segs_b)])
        for ri in range(rings_b):
            for s in range(segs_b):
                sn = (s + 1) % segs_b
                f = bm_b.faces.new((rverts[ri][s], rverts[ri][sn], rverts[ri + 1][sn], rverts[ri + 1][s]))
                f.smooth = True
        m_beam = bpy.data.meshes.new(f"LighthouseBeamCone_{idx}")
        bm_b.to_mesh(m_beam)
        bm_b.free()
        m_beam.materials.append(mats["light_beam"])
        b_obj = _link_obj(f"Lighthouse_Light_Beam_{idx}", m_beam, col)
        b_obj.location = beam_origin + beam_dir * 0.54
        b_obj.rotation_mode = "QUATERNION"
        b_obj.rotation_quaternion = rot_quat
        b_obj.visible_shadow = False

    pt_data = bpy.data.lights.new("Lighthouse_Lantern_Glow", type="POINT")
    pt_data.energy = 320.0
    pt_data.color = (1.0, 0.74, 0.32)
    pt_data.shadow_soft_size = 0.28
    pt_obj = bpy.data.objects.new("Lighthouse_Lantern_Glow", pt_data)
    pt_obj.location = beam_origin
    col.objects.link(pt_obj)

    sp_data = bpy.data.lights.new("Lighthouse_Spot_Beam", type="SPOT")
    sp_data.energy = 900.0
    sp_data.color = (1.0, 0.78, 0.38)
    sp_data.spot_size = math.radians(34.0)
    sp_data.spot_blend = 0.65
    sp_data.shadow_soft_size = 0.35
    sp_obj = bpy.data.objects.new("Lighthouse_Spot_Beam", sp_data)
    sp_obj.location = beam_origin + beam_dir * 0.78
    sp_obj.rotation_mode = "QUATERNION"
    sp_obj.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(beam_dir)
    col.objects.link(sp_obj)


# ---------------------------------------------------------------------------
# 2. COZY COASTAL KEEPER'S COTTAGE + CANTILEVERED VIEWING DECK
# ---------------------------------------------------------------------------
def build_keepers_cottage(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    cx, cy = COTTAGE_POS
    z0 = COTTAGE_Z
    yaw = COTTAGE_YAW

    bm = bmesh.new()
    mat_keys = [
        "cottage_plaster",
        "stone_masonry",
        "roof_terracotta",
        "cottage_wood",
        "shutter_blue",
        "window_glow",
        "dark_iron",
        "brass",
        "weathered_timber",
        "flower_coral",
        "flower_yellow",
        "pine_foliage",
    ]

    W, D, H = 2.25, 1.72, 1.72
    hw, hd = W * 0.5, D * 0.5

    _add_box(bm, Vector((0, 0, -0.74)), (W + 0.14, D + 0.14, 1.82), 1)
    _add_box(bm, Vector((0, 0, H * 0.5)), (W, D, H), 0)

    for sx in (-1, 1):
        for sy in (-1, 1):
            for q in range(6):
                qz = 0.24 + q * 0.24
                qw = 0.22 if (q % 2 == 0) else 0.16
                qd = 0.16 if (q % 2 == 0) else 0.22
                _add_box(bm, Vector((sx * (hw - qw * 0.42), sy * (hd - qd * 0.42), qz)), (qw, qd, 0.20), 1)

    roof_rise = 1.16
    for sx in (-1, 1):
        gx = sx * (hw - 0.04)
        v_fl = bm.verts.new((gx - sx * 0.05, -hd, H - 0.02))
        v_fr = bm.verts.new((gx - sx * 0.05, hd, H - 0.02))
        v_fa = bm.verts.new((gx - sx * 0.05, 0.0, H + roof_rise))
        v_bl = bm.verts.new((gx + sx * 0.05, -hd, H - 0.02))
        v_br = bm.verts.new((gx + sx * 0.05, hd, H - 0.02))
        v_ba = bm.verts.new((gx + sx * 0.05, 0.0, H + roof_rise))
        for f in [
            bm.faces.new((v_fl, v_fr, v_fa)),
            bm.faces.new((v_br, v_bl, v_ba)),
            bm.faces.new((v_fl, v_bl, v_ba, v_fa)),
            bm.faces.new((v_fr, v_fa, v_ba, v_br)),
        ]:
            f.material_index = 0
            f.smooth = False

    roof_w = W + 0.50
    eave_over = 0.34
    slope_run = hd + eave_over
    slope_len = math.hypot(slope_run, roof_rise)
    slope_ang = math.atan2(roof_rise, slope_run)
    for side in (-1, 1):
        mid_y = side * (slope_run * 0.5)
        mid_z = H + roof_rise - (roof_rise * 0.5) - 0.06
        _add_box(bm, Vector((0, mid_y, mid_z - 0.05)), (roof_w - 0.04, slope_len, 0.08), 3, (-side * slope_ang, 0, 0))
        n_courses = 9
        course_len = slope_len / n_courses
        for c in range(n_courses):
            t = (c + 0.5) / n_courses
            cy_c = side * (slope_run * (1.0 - t))
            cz_c = H + roof_rise * t - 0.01
            _add_box(bm, Vector((0, cy_c, cz_c)), (roof_w, course_len * 1.18, 0.065), 2, (-side * (slope_ang - 0.07), 0, 0))
    _add_cylinder(bm, Vector((-roof_w * 0.5, 0, H + roof_rise + 0.02)), 0.09, 0.09, roof_w, segs=10, mat_idx=2, smooth=False, rot_euler=(0, math.pi * 0.5, 0))
    for sx in (-1, 1):
        for side in (-1, 1):
            mid_y = side * (slope_run * 0.5)
            mid_z = H + roof_rise * 0.5 - 0.07
            _add_box(bm, Vector((sx * (roof_w * 0.5 - 0.02), mid_y, mid_z)), (0.06, slope_len + 0.04, 0.14), 3, (-side * slope_ang, 0, 0))

    # Front Dormer Window
    dorm_z = H + 0.36
    _add_box(bm, Vector((0.36, -hd * 0.72, dorm_z)), (0.64, 0.62, 0.58), 0)
    _add_box(bm, Vector((0.36, -hd * 0.72 - 0.31, dorm_z - 0.02)), (0.42, 0.05, 0.38), 5)
    _add_box(bm, Vector((0.36, -hd * 0.72 - 0.33, dorm_z - 0.22)), (0.50, 0.10, 0.05), 3)
    _add_box(bm, Vector((0.36, -hd * 0.72 - 0.33, dorm_z - 0.02)), (0.03, 0.04, 0.38), 3)
    _add_box(bm, Vector((0.36, -hd * 0.72 - 0.33, dorm_z - 0.02)), (0.42, 0.04, 0.03), 3)
    for dside in (-1, 1):
        _add_box(bm, Vector((0.36 + dside * 0.22, -hd * 0.72 - 0.06, dorm_z + 0.38)), (0.48, 0.78, 0.06), 2, (0, dside * math.radians(34.0), 0))

    def add_window(pos: Vector, rot_z: float, w_win: float = 0.58, h_win: float = 0.64, flower_box: bool = True) -> None:
        rm = Euler((0, 0, rot_z), "XYZ").to_matrix()
        out = rm @ Vector((0, -1, 0))
        right = rm @ Vector((1, 0, 0))
        _add_box(bm, pos + out * 0.03, (w_win + 0.10, 0.08, h_win + 0.10), 3, (0, 0, rot_z))
        _add_box(bm, pos + out * 0.06, (w_win, 0.04, h_win), 5, (0, 0, rot_z))
        _add_box(bm, pos + out * 0.085, (0.032, 0.03, h_win), 3, (0, 0, rot_z))
        _add_box(bm, pos + out * 0.085, (w_win, 0.03, 0.032), 3, (0, 0, rot_z))
        _add_box(bm, pos + out * 0.08 + Vector((0, 0, -h_win * 0.5 - 0.05)), (w_win + 0.18, 0.14, 0.06), 3, (0, 0, rot_z))
        for sh_s in (-1, 1):
            sh_p = pos + right * (sh_s * (w_win * 0.5 + 0.17)) + out * 0.05
            _add_box(bm, sh_p, (0.22, 0.04, h_win + 0.04), 4, (0, 0, rot_z))
        if flower_box:
            fb_p = pos + out * 0.14 + Vector((0, 0, -h_win * 0.5 - 0.13))
            _add_box(bm, fb_p, (w_win + 0.08, 0.16, 0.14), 3, (0, 0, rot_z))
            rng_f = random.Random(int((pos.x + pos.y) * 100))
            for k in range(7):
                t = (k / 6.0 - 0.5) * w_win
                fp = fb_p + right * t + Vector((0, 0, 0.10))
                res_l = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.065)
                for v in res_l["verts"]:
                    v.co += fp
                vset = set(res_l["verts"])
                for f in bm.faces:
                    if all(v in vset for v in f.verts):
                        f.material_index = 11
                        f.smooth = True
                res_fl = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.034)
                fl_off = fp + Vector((rng_f.uniform(-0.02, 0.02), rng_f.uniform(-0.02, 0.02), 0.055))
                for v in res_fl["verts"]:
                    v.co += fl_off
                vset2 = set(res_fl["verts"])
                f_mat = 9 if (k % 2 == 0) else 10
                for f in bm.faces:
                    if all(v in vset2 for v in f.verts):
                        f.material_index = f_mat
                        f.smooth = True

    add_window(Vector((0.46, -hd, 0.96)), 0.0, 0.62, 0.64, flower_box=True)
    add_window(Vector((-hw, 0.02, 0.96)), -math.pi * 0.5, 0.56, 0.62, flower_box=True)
    add_window(Vector((hw, -0.15, 0.96)), math.pi * 0.5, 0.52, 0.58, flower_box=False)

    door_x = -0.48
    _add_box(bm, Vector((door_x, -hd - 0.03, 0.66)), (0.62, 0.10, 1.32), 3)
    _add_box(bm, Vector((door_x, -hd - 0.06, 0.64)), (0.50, 0.06, 1.24), 4)
    _add_box(bm, Vector((door_x, -hd - 0.08, 0.96)), (0.28, 0.04, 0.28), 5)
    _add_box(bm, Vector((door_x + 0.18, -hd - 0.10, 0.60)), (0.04, 0.05, 0.04), 7)
    _add_box(bm, Vector((door_x, -hd - 0.26, 1.44)), (0.94, 0.52, 0.06), 2, (math.radians(18.0), 0, 0))
    for bs in (-1, 1):
        _add_box(bm, Vector((door_x + bs * 0.36, -hd - 0.20, 1.24)), (0.06, 0.34, 0.06), 3, (math.radians(-40.0), 0, 0))
    _add_wall_sconce(bm, Vector((door_x + 0.44, -hd, 1.22)), Vector((0, -1, 0)), 6, 7, 5, scale=0.85)

    # Stone Chimney on uphill corner
    chim_x, chim_y = hw - 0.24, 0.32
    _add_box(bm, Vector((chim_x, chim_y, 1.45)), (0.46, 0.46, 3.30), 1)
    _add_box(bm, Vector((chim_x, chim_y, 3.12)), (0.54, 0.54, 0.12), 1)
    _add_cylinder(bm, Vector((chim_x, chim_y, 3.16)), 0.14, 0.11, 0.32, segs=14, mat_idx=2, smooth=True)

    # Cantilevered Wooden Coastal Viewing Deck with Clean Diagonal Timber Truss Bracing (NO ugly dangling sticks!)
    deck_w = W + 0.55
    deck_d = 1.38
    deck_y0 = -hd
    deck_y1 = -hd - deck_d
    _add_box(bm, Vector((0, deck_y1 + 0.06, -0.09)), (deck_w, 0.13, 0.18), 3)
    # Continuous timber horizontal brace beam underneath deck
    _add_box(bm, Vector((0, deck_y1 + 0.18, -0.46)), (deck_w - 0.16, 0.11, 0.11), 3)
    for jx in (-1.22, -0.42, 0.42, 1.22):
        _add_box(bm, Vector((jx, 0.5 * (deck_y0 + deck_y1), -0.09)), (0.11, deck_d, 0.16), 3)
        # Heavy angled cantilever timber knee-braces anchored cleanly back into the stone cottage foundation!
        _add_box(bm, Vector((jx, deck_y0 - 0.62, -0.58)), (0.12, 1.48, 0.12), 3, (math.radians(-40.0), 0, 0))
        # Short stone corbel footing pad at foundation wall
        _add_box(bm, Vector((jx, deck_y0 - 0.06, -1.04)), (0.24, 0.26, 0.32), 1)

    n_planks = 12
    plank_d = deck_d / n_planks
    for p in range(n_planks):
        py = deck_y0 - (p + 0.5) * plank_d
        _add_box(bm, Vector((0, py, 0.02)), (deck_w, plank_d * 0.86, 0.055), 8)

    rail_h = 0.68
    rail_posts = [
        (-deck_w * 0.5 + 0.06, deck_y1 + 0.06),
        (-deck_w * 0.18, deck_y1 + 0.06),
        (deck_w * 0.18, deck_y1 + 0.06),
        (deck_w * 0.5 - 0.06, deck_y1 + 0.06),
        (deck_w * 0.5 - 0.06, 0.5 * (deck_y0 + deck_y1)),
        (deck_w * 0.5 - 0.06, deck_y0 - 0.06),
    ]
    for rpx, rpy in rail_posts:
        _add_box(bm, Vector((rpx, rpy, rail_h * 0.5 + 0.04)), (0.09, 0.09, rail_h + 0.08), 3)
    _add_box(bm, Vector((0, deck_y1 + 0.06, rail_h + 0.04)), (deck_w, 0.11, 0.065), 3)
    _add_box(bm, Vector((0, deck_y1 + 0.06, 0.18)), (deck_w - 0.08, 0.06, 0.05), 3)
    _add_box(bm, Vector((deck_w * 0.5 - 0.06, 0.5 * (deck_y0 + deck_y1), rail_h + 0.04)), (0.11, deck_d, 0.065), 3)
    _add_box(bm, Vector((deck_w * 0.5 - 0.06, 0.5 * (deck_y0 + deck_y1), 0.18)), (0.06, deck_d - 0.08, 0.05), 3)
    for k in range(15):
        tx = -deck_w * 0.45 + k * (deck_w * 0.90 / 14.0)
        _add_box(bm, Vector((tx, deck_y1 + 0.06, 0.44)), (0.036, 0.036, 0.50), 8)
    for k in range(7):
        ty = deck_y1 + 0.18 + k * ((deck_d - 0.30) / 6.0)
        _add_box(bm, Vector((deck_w * 0.5 - 0.06, ty, 0.44)), (0.036, 0.036, 0.50), 8)

    for lpx in (-deck_w * 0.5 + 0.06, deck_w * 0.5 - 0.06):
        lp_base = Vector((lpx, deck_y1 + 0.06, rail_h + 0.08))
        _add_cylinder(bm, lp_base, 0.055, 0.055, 0.04, segs=8, mat_idx=6, smooth=False)
        _add_cylinder(bm, lp_base + Vector((0, 0, 0.04)), 0.068, 0.078, 0.15, segs=6, mat_idx=5, smooth=False)
        _add_cylinder(bm, lp_base + Vector((0, 0, 0.19)), 0.105, 0.02, 0.08, segs=6, mat_idx=7, smooth=False)

    bx, by = 0.52, deck_y0 - 0.34
    _add_box(bm, Vector((bx, by, 0.34)), (0.88, 0.34, 0.055), 3)
    _add_box(bm, Vector((bx, by + 0.14, 0.58)), (0.88, 0.05, 0.30), 3, (math.radians(-10.0), 0, 0))
    for sx in (-0.36, 0.36):
        _add_box(bm, Vector((bx + sx, by, 0.18)), (0.06, 0.32, 0.34), 3)

    tx, ty = -0.58, deck_y1 + 0.42
    _add_cylinder(bm, Vector((tx, ty, 0.78)), 0.045, 0.045, 0.06, segs=10, mat_idx=7, smooth=True)
    for k in range(3):
        ang = math.tau * k / 3.0 + 0.3
        leg_top = Vector((tx, ty, 0.78))
        leg_bot = Vector((tx + 0.24 * math.cos(ang), ty + 0.24 * math.sin(ang), 0.04))
        dv = leg_top - leg_bot
        _add_cylinder(bm, leg_bot, 0.018, 0.022, dv.length, segs=8, mat_idx=3, smooth=True,
                      rot_euler=(0, math.atan2(math.hypot(dv.x, dv.y), dv.z), math.atan2(dv.y, dv.x)))
    _add_cylinder(bm, Vector((tx, ty, 0.86)), 0.032, 0.054, 0.52, segs=14, mat_idx=7, smooth=True,
                  rot_euler=(math.radians(78.0), 0.0, math.radians(-12.0)))

    # Wooden frame on sheltered front wall for Star-Chart Poster
    _add_box(bm, Vector((0.02, -hd - 0.025, 1.04)), (0.36, 0.035, 0.46), 3)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("KeepersCottage")
    bm.to_mesh(mesh)
    bm.free()
    for key in mat_keys:
        mesh.materials.append(mats[key])

    cot_obj = _link_obj("Keepers_Cottage_And_Deck", mesh, col)
    cot_obj.location = Vector((cx, cy, z0))
    cot_obj.rotation_euler = Euler((0.0, 0.0, yaw), "XYZ")

    rot_m = Euler((0.0, 0.0, yaw), "XYZ").to_matrix()
    poster_world = Vector((cx, cy, z0)) + rot_m @ Vector((0.02, -hd - 0.046, 1.04))
    _add_uv_plane(
        "Cottage_StarChart_Poster",
        width=0.31,
        height=0.41,
        location=poster_world,
        rot_euler=(0.0, 0.0, yaw),
        mat=mats["star_chart"],
        col=col,
    )

    deck_light_pos = Vector((cx, cy, z0)) + rot_m @ Vector((0.0, deck_y1 + 0.55, 1.15))
    dl_data = bpy.data.lights.new("Cottage_Deck_WarmGlow", type="POINT")
    dl_data.energy = 135.0
    dl_data.color = (1.0, 0.66, 0.28)
    dl_data.shadow_soft_size = 0.45
    dl_obj = bpy.data.objects.new("Cottage_Deck_WarmGlow", dl_data)
    dl_obj.location = deck_light_pos
    col.objects.link(dl_obj)

    # Soft multi-lobed organic Ghibli chimney smoke clouds curling gracefully downwind (NOT a straight pearl necklace!)
    bm_sm = bmesh.new()
    chim_world = Vector((cx, cy, z0)) + rot_m @ Vector((chim_x, chim_y, 3.55))
    wind_dir = Vector((0.86, 0.51, 0.0)).normalized()
    perp = Vector((-wind_dir.y, wind_dir.x, 0.0))
    rng_s = random.Random(313)
    cloud_centers = [
        (0.08, 0.16, 0.13),
        (0.32, 0.42, 0.18),
        (0.68, 0.72, 0.24),
        (1.12, 0.96, 0.29),
        (1.62, 1.16, 0.34),
        (2.15, 1.30, 0.30),
    ]
    for idx, (dw, dz, rad) in enumerate(cloud_centers):
        c0 = chim_world + wind_dir * dw + perp * (0.14 * math.sin(idx * 1.15)) + Vector((0, 0, dz))
        # Multi-lobe fluffy cloud cluster per puff!
        n_sub = 2 if idx < 2 else 3
        for s in range(n_sub):
            off = Vector((rng_s.uniform(-0.45, 0.45) * rad, rng_s.uniform(-0.45, 0.45) * rad, rng_s.uniform(-0.22, 0.28) * rad)) if s > 0 else Vector()
            r_sub = rad * (1.0 if s == 0 else rng_s.uniform(0.62, 0.82))
            res_p = bmesh.ops.create_icosphere(bm_sm, subdivisions=2, radius=r_sub)
            for v in res_p["verts"]:
                v.co = Vector((v.co.x * 1.18, v.co.y * 1.08, v.co.z * 0.76)) + c0 + off
    for f in bm_sm.faces:
        f.smooth = True
    m_sm = bpy.data.meshes.new("ChimneySmokePuffs")
    bm_sm.to_mesh(m_sm)
    bm_sm.free()
    m_sm.materials.append(mats["chimney_smoke"])
    sm_obj = _link_obj("Cottage_Chimney_Smoke", m_sm, col)
    sm_obj.visible_shadow = False


# ---------------------------------------------------------------------------
# 3. PATINATED VERDIGRIS-COPPER OBSERVATORY WITH RAZOR-CLEAN CURVED SLIT & OPEN DEW SHIELD!
# ---------------------------------------------------------------------------
def build_observatory(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    ox, oy = OBSERVATORY_POS
    z0 = OBSERVATORY_Z

    bm = bmesh.new()
    mat_keys = [
        "stone_masonry",
        "verdigris_copper",
        "brass",
        "dark_iron",
        "telescope_white",
        "telescope_lens",
        "cottage_wood",
        "window_glow",
    ]

    r_drum = 1.04
    h_drum = 1.62
    z_dome = z0 + h_drum

    # 1. Circular cut-stone observatory drum tower
    _add_cylinder(bm, Vector((ox, oy, z0 - 1.55)), r_drum + 0.14, r_drum + 0.10, 1.72, segs=32, mat_idx=0, smooth=False)
    _add_cylinder(bm, Vector((ox, oy, z0 + 0.15)), r_drum, r_drum, h_drum - 0.15, segs=32, mat_idx=0, smooth=True)
    _add_cylinder(bm, Vector((ox, oy, z_dome - 0.12)), r_drum + 0.04, r_drum + 0.11, 0.13, segs=36, mat_idx=0, smooth=False)
    _add_cylinder(bm, Vector((ox, oy, z_dome)), r_drum + 0.10, r_drum + 0.10, 0.07, segs=40, mat_idx=2, smooth=True)
    _add_cylinder(bm, Vector((ox, oy, z_dome - 0.25)), r_drum - 0.08, r_drum - 0.08, 0.08, segs=28, mat_idx=3, smooth=False)

    # Entrance door facing central summit terrace (-48 deg)
    door_az = math.radians(-48.0)
    ddir = Vector((math.cos(door_az), math.sin(door_az), 0.0))
    dpos = Vector((ox, oy, z0 + 0.05)) + ddir * (r_drum - 0.02)
    _add_box(bm, dpos + Vector((0, 0, 0.56)), (0.28, 0.62, 1.14), 0, (0, 0, door_az))
    _add_box(bm, dpos + ddir * 0.10 + Vector((0, 0, 0.52)), (0.08, 0.46, 1.02), 6, (0, 0, door_az))
    _add_box(bm, dpos + ddir * 0.13 + Vector((0, 0, 0.80)), (0.04, 0.22, 0.22), 7, (0, 0, door_az))
    _add_box(bm, dpos + ddir * 0.26 + Vector((0, 0, 0.04)), (0.34, 0.74, 0.16), 0, (0, 0, door_az))
    _add_wall_sconce(bm, dpos + ddir * 0.14 + Vector((0, 0, 1.14)), ddir, 3, 2, 7, scale=0.85)

    for w_az in [math.radians(-152.0), math.radians(-108.0)]:
        wdir = Vector((math.cos(w_az), math.sin(w_az), 0.0))
        wpos = Vector((ox, oy, z0 + 0.88)) + wdir * (r_drum - 0.02)
        _add_box(bm, wpos + wdir * 0.04, (0.14, 0.44, 0.62), 0, (0, 0, w_az))
        _add_box(bm, wpos + wdir * 0.09, (0.05, 0.34, 0.52), 7, (0, 0, w_az))
        _add_box(bm, wpos + wdir * 0.115, (0.03, 0.03, 0.52), 3, (0, 0, w_az))
        _add_box(bm, wpos + wdir * 0.115, (0.03, 0.34, 0.03), 3, (0, 0, w_az))

    # Stone pedestal mounting frame for Engraved Brass Observatory Plaque facing front (-128 deg)
    plaque_az = math.radians(-128.0)
    pdir = Vector((math.cos(plaque_az), math.sin(plaque_az), 0.0))
    p_base = Vector((ox, oy, z0 + 0.44)) + pdir * (r_drum + 0.08)
    _add_box(bm, p_base, (0.08, 0.48, 0.27), 0, (0, 0, plaque_az))

    # 2. RAZOR-SMOOTH PATINATED VERDIGRIS-COPPER HEMISPHERICAL DOME WITH EXACT ANALYTICAL SLIT!
    # Parameterize dome in (Y_local, theta_arc) coordinates:
    #   For any constant slice y in [-R, R], the dome cross-section is a PERFECT semicircle of radius r_slice = sqrt(R^2 - y^2)
    #   with x = r_slice * cos(alpha), z = r_slice * sin(alpha), alpha in [0, pi]!
    #   - Left dome shell:  y in [-R, -slit_w], alpha in [0, pi]
    #   - Right dome shell: y in [+slit_w, +R], alpha in [0, pi]
    #   - Back bridge behind the slit: y in [-slit_w, +slit_w], alpha in [alpha_slit_top, pi] (behind zenith!)
    # Result: 100% RAZOR-STRAIGHT, SMOOTH, ARCHITECTURAL ASTRONOMICAL DOME SLIT WITH ZERO STAIR-STEPS!!
    slit_az = math.radians(-132.0)
    rot_slit = Euler((0, 0, slit_az), "XYZ").to_matrix()
    dome_origin = Vector((ox, oy, z_dome + 0.04))
    R_out = 1.10
    R_in = 1.035
    slit_w = 0.27

    def to_world(p_loc: Vector) -> Vector:
        return dome_origin + rot_slit @ p_loc

    def build_dome_patch(y_vals: list[float], alpha_vals: list[float], mat_out: int = 1, mat_in: int = 3) -> None:
        ny, na = len(y_vals), len(alpha_vals)
        v_out = [[None] * na for _ in range(ny)]
        v_in = [[None] * na for _ in range(ny)]
        for iy, y in enumerate(y_vals):
            r_o = math.sqrt(max(0.0, R_out * R_out - y * y))
            r_i = math.sqrt(max(0.0, R_in * R_in - min(abs(y), R_in) ** 2))
            for ia, a in enumerate(alpha_vals):
                v_out[iy][ia] = bm.verts.new(to_world(Vector((r_o * math.cos(a), y, r_o * math.sin(a)))))
                v_in[iy][ia] = bm.verts.new(to_world(Vector((r_i * math.cos(a), y * (R_in / R_out), r_i * math.sin(a)))))
        for iy in range(ny - 1):
            for ia in range(na - 1):
                fo = bm.faces.new((v_out[iy][ia], v_out[iy + 1][ia], v_out[iy + 1][ia + 1], v_out[iy][ia + 1]))
                fo.material_index = mat_out
                fo.smooth = True
                fi = bm.faces.new((v_in[iy][ia], v_in[iy][ia + 1], v_in[iy + 1][ia + 1], v_in[iy + 1][ia]))
                fi.material_index = mat_in
                fi.smooth = True
        # Seal slit rim edges cleanly with dark bronze/brass edge faces!
        for iy in (0, ny - 1):
            for ia in range(na - 1):
                f = bm.faces.new((v_out[iy][ia], v_out[iy][ia + 1], v_in[iy][ia + 1], v_in[iy][ia]))
                f.material_index = 2
                f.smooth = False
        for ia in (0, na - 1):
            for iy in range(ny - 1):
                f = bm.faces.new((v_out[iy][ia], v_in[iy][ia], v_in[iy + 1][ia], v_out[iy + 1][ia]))
                f.material_index = 2
                f.smooth = False

    alphas_full = [math.pi * k / 24.0 for k in range(25)]
    # Cosine-clustered y spacing near poles so hemispheres stay super smooth!
    def y_span(y0: float, y1: float, n: int) -> list[float]:
        return [y0 + (y1 - y0) * (k / n) for k in range(n + 1)]

    # Left hemisphere shell (y from -R_out to -slit_w)
    y_left = [-R_out * math.cos(0.5 * math.pi * (k / 12.0)) for k in range(13)]
    y_left = [y for y in y_left if y < -slit_w - 0.01] + [-slit_w]
    build_dome_patch(y_left, alphas_full)

    # Right hemisphere shell (y from +slit_w to +R_out)
    y_right = [-y for y in reversed(y_left)]
    build_dome_patch(y_right, alphas_full)

    # Back-side dome bridge behind the slit (alpha from 102 deg to 180 deg) + tiny front sill (alpha 0..7 deg)
    y_mid = y_span(-slit_w, slit_w, 6)
    alphas_back = [math.radians(102.0) + (math.pi - math.radians(102.0)) * (k / 12.0) for k in range(13)]
    build_dome_patch(y_mid, alphas_back)
    alphas_sill = [math.radians(0.0) + math.radians(7.0) * (k / 2.0) for k in range(3)]
    build_dome_patch(y_mid, alphas_sill)

    # Smooth continuous lofted brass standing-seam ribs curving cleanly over left & right dome shells!
    for y_rib in [-0.94, -0.74, -0.52, -0.34, 0.34, 0.52, 0.74, 0.94]:
        r_arc = math.sqrt(max(0.01, (R_out + 0.014) ** 2 - y_rib * y_rib))
        pts_rib = [to_world(Vector((r_arc * math.cos(math.pi * k / 24.0), y_rib, r_arc * math.sin(math.pi * k / 24.0)))) for k in range(25)]
        _add_lofted_tube(bm, pts_rib, 0.015, sides=6, mat_idx=2, smooth=True)

    # Smooth Twin Brass Slit Arch Rails + Continuous Rolled-Back Curved Copper Shutter Doors!
    for side in (-1, 1):
        # Brass slit frame arch rail hugging y = ±slit_w
        y_rail = side * (slit_w + 0.012)
        r_rail = math.sqrt((R_out + 0.025) ** 2 - y_rail * y_rail)
        rail_pts = [to_world(Vector((r_rail * math.cos(math.radians(4 + k * 9.8)), y_rail, r_rail * math.sin(math.radians(4 + k * 9.8))))) for k in range(11)]
        _add_lofted_tube(bm, rail_pts, 0.024, sides=8, mat_idx=2, smooth=True)

        # Continuous smooth curved rolled-back copper shutter panel flanking each slit edge!
        y_d0 = side * (slit_w + 0.04)
        y_d1 = side * (slit_w + 0.24)
        ys_door = [y_d0, y_d1] if side > 0 else [y_d1, y_d0]
        alphas_door = [math.radians(5.0) + math.radians(96.0) * (k / 16.0) for k in range(17)]
        v_do = [[None] * len(alphas_door) for _ in range(2)]
        for iy, yd in enumerate(ys_door):
            r_d = math.sqrt(max(0.02, (R_out + 0.048) ** 2 - yd * yd))
            for ia, a in enumerate(alphas_door):
                v_do[iy][ia] = bm.verts.new(to_world(Vector((r_d * math.cos(a), yd, r_d * math.sin(a)))))
        for ia in range(len(alphas_door) - 1):
            f = bm.faces.new((v_do[0][ia], v_do[1][ia], v_do[1][ia + 1], v_do[0][ia + 1]))
            f.material_index = 1
            f.smooth = True

    # 3. Sleek Brass & Enameled-White Refractor Telescope with OPEN HOLLOW DEW SHIELD & GLINTING SAPPHIRE LENS!
    tel_elev = math.radians(34.0)
    tel_dir = (rot_slit @ Vector((math.cos(tel_elev), 0.0, math.sin(tel_elev)))).normalized()
    tel_pivot = Vector((ox, oy, z_dome + 0.34))

    _add_cylinder(bm, Vector((ox, oy, z_dome - 0.25)), 0.20, 0.14, 0.58, segs=14, mat_idx=3, smooth=True)
    _add_cylinder(bm, tel_pivot - Vector((0, 0, 0.06)), 0.12, 0.12, 0.12, segs=14, mat_idx=2, smooth=True)

    q_tel = Vector((0.0, 0.0, 1.0)).rotation_difference(tel_dir)
    e_tel = q_tel.to_euler("XYZ")
    tel_up = (q_tel @ Vector((0.0, 1.0, 0.0))).normalized()

    tube_start = tel_pivot - tel_dir * 0.42
    _add_cylinder(bm, tube_start - tel_dir * 0.24, 0.045, 0.065, 0.26, segs=16, mat_idx=2, smooth=True, rot_euler=e_tel)
    _add_cylinder(bm, tube_start, 0.115, 0.128, 1.54, segs=28, mat_idx=4, smooth=True, rot_euler=e_tel)
    for dist in [0.18, 0.65, 1.15, 1.48]:
        _add_cylinder(bm, tube_start + tel_dir * dist, 0.136, 0.136, 0.055, segs=28, mat_idx=2, smooth=True, rot_euler=e_tel)

    # Open hollow brass dew shield (thick-walled open tube!) revealing deep sapphire glass objective lens inside!
    tip_base = tube_start + tel_dir * 1.53
    # Deep sapphire convex glass objective lens seated slightly recessed inside dew shield
    _add_cylinder(bm, tip_base + tel_dir * 0.06, 0.126, 0.126, 0.04, segs=28, mat_idx=5, smooth=True, rot_euler=e_tel)
    # Open hollow cylindrical brass dew shield wrapping around the lens!
    segs_ds = 28
    r_ds_out, r_ds_in, len_ds = 0.144, 0.126, 0.30
    rot_ds = q_tel.to_matrix()
    ring_bo, ring_to, ring_bi, ring_ti = [], [], [], []
    for k in range(segs_ds):
        a = math.tau * k / segs_ds
        ca, sa = math.cos(a), math.sin(a)
        ring_bo.append(bm.verts.new(tip_base + rot_ds @ Vector((r_ds_out * ca, r_ds_out * sa, 0.0))))
        ring_to.append(bm.verts.new(tip_base + rot_ds @ Vector((r_ds_out * ca, r_ds_out * sa, len_ds))))
        ring_bi.append(bm.verts.new(tip_base + rot_ds @ Vector((r_ds_in * ca, r_ds_in * sa, 0.0))))
        ring_ti.append(bm.verts.new(tip_base + rot_ds @ Vector((r_ds_in * ca, r_ds_in * sa, len_ds))))
    for k in range(segs_ds):
        kn = (k + 1) % segs_ds
        for verts_f, sm in [
            ((ring_bo[k], ring_bo[kn], ring_to[kn], ring_to[k]), True),
            ((ring_bi[kn], ring_bi[k], ring_ti[k], ring_ti[kn]), True),
            ((ring_to[k], ring_to[kn], ring_ti[kn], ring_ti[k]), False),
        ]:
            f = bm.faces.new(verts_f)
            f.material_index = 2
            f.smooth = sm

    # Parallel brass finder scope mounted cleanly on top of the main optical tube
    f_start = tube_start + tel_dir * 0.35 + tel_up * 0.18
    _add_cylinder(bm, f_start, 0.032, 0.038, 0.72, segs=14, mat_idx=2, smooth=True, rot_euler=e_tel)
    for d_br in [0.14, 0.56]:
        _add_box(bm, tube_start + tel_dir * (0.35 + d_br) + tel_up * 0.11, (0.03, 0.12, 0.03), 2, e_tel)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("CopperObservatory")
    bm.to_mesh(mesh)
    bm.free()
    for key in mat_keys:
        mesh.materials.append(mats[key])
    _link_obj("Copper_Astronomy_Observatory", mesh, col)

    plaque_pos = p_base + pdir * 0.046
    _add_uv_plane(
        "Observatory_Brass_Plaque",
        width=0.42,
        height=0.21,
        location=plaque_pos,
        rot_euler=(0.0, 0.0, plaque_az + math.pi * 0.5),
        mat=mats["obs_plaque"],
        col=col,
    )

    obs_l = bpy.data.lights.new("Observatory_Interior_Glow", type="POINT")
    obs_l.energy = 75.0
    obs_l.color = (1.0, 0.70, 0.30)
    obs_l.shadow_soft_size = 0.28
    obs_obj = bpy.data.objects.new("Observatory_Interior_Glow", obs_l)
    obs_obj.location = Vector((ox, oy, z_dome + 0.12))
    col.objects.link(obs_obj)
