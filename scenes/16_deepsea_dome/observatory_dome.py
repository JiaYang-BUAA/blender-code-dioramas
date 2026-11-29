"""Hero #1: Two-Story Reinforced Titanium & Acrylic Glass Deep-Sea Observatory Dome (深海观测站 · ABYSS-04).

Centered at DOME_CENTER = (0.65, 0.85), Z = 0.35 .. 6.18.
Includes heavy bolted titanium foundation, 4 hydraulic seabed anchor legs, yellow-black airlock docking tunnel,
crystal-clear panoramic bathysphere pressure dome, illuminated exterior badge, 1F cozy wet-lab & study
(sonar consoles, glowing specimen tanks, bookshelves, desk & lamp), and 2F spiral steel staircase & panoramic
upper loft (armchair, brass binocular telescope, pendant globe lamp).
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

from seabed_ocean import DOME_CENTER, get_seabed_height

CX, CY = DOME_CENTER
Z_BASE = 1.00
Z_EQUATOR = 2.75
Z_TOP = 5.35
R_EQUATOR = 2.60
Z_1F = 1.05
Z_2F = 3.08


def dome_radius(z: float) -> float:
    """Smooth bathysphere-bell radius profile from Z_BASE (1.00) to Z_TOP (5.35)."""
    if z <= Z_EQUATOR:
        u = max(0.0, min(1.0, (z - Z_BASE) / (Z_EQUATOR - Z_BASE)))
        return 2.48 + (R_EQUATOR - 2.48) * math.sin(u * math.pi * 0.5)
    dz = min(R_EQUATOR - 1e-4, max(0.0, z - Z_EQUATOR))
    return math.sqrt(max(0.0, R_EQUATOR * R_EQUATOR - dz * dz))


def _link_obj(name: str, mesh: bpy.types.Mesh, col: bpy.types.Collection) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _w(x: float, y: float, z: float) -> Vector:
    return Vector((CX + x, CY + y, z))


def _add_box(bm: bmesh.types.BMesh, center: Vector, size: tuple[float, float, float], rot_z: float = 0.0, mat_idx: int = 0) -> None:
    mat = (
        Matrix.Translation(center)
        @ Matrix.Rotation(rot_z, 4, "Z")
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
            f.smooth = False


def _add_cyl(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float | None = None,
    segs: int = 20,
    mat_idx: int = 0,
    cap: bool = True,
) -> None:
    if r1 is None:
        r1 = r0
    vec = p1 - p0
    length = vec.length
    if length < 1e-5:
        return
    mid = (p0 + p1) * 0.5
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
    mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length, matrix=mat
    )
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True


def _add_torus(
    bm: bmesh.types.BMesh,
    center: Vector,
    major_r: float,
    minor_r: float,
    maj_segs: int = 48,
    min_segs: int = 12,
    mat_idx: int = 0,
    rot_mat: Matrix | None = None,
) -> None:
    rings = []
    for i in range(maj_segs):
        theta = 2.0 * math.pi * i / maj_segs
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(min_segs):
            phi = 2.0 * math.pi * j / min_segs
            r = major_r + minor_r * math.cos(phi)
            local = Vector((r * ct, r * st, minor_r * math.sin(phi)))
            if rot_mat is not None:
                local = rot_mat @ local
            ring.append(bm.verts.new(center + local))
        rings.append(ring)
    for i in range(maj_segs):
        inext = (i + 1) % maj_segs
        for j in range(min_segs):
            jnext = (j + 1) % min_segs
            f = bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]))
            f.material_index = mat_idx
            f.smooth = True


def _create_uv_quad_obj(
    name: str,
    center: Vector,
    right_vec: Vector,
    up_vec: Vector,
    width: float,
    height: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Create a cleanly UV-mapped single quad panel (right-hand outward normal = right x up)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new(center - right_vec * hw - up_vec * hh)
    v1 = bm.verts.new(center + right_vec * hw - up_vec * hh)
    v2 = bm.verts.new(center + right_vec * hw + up_vec * hh)
    v3 = bm.verts.new(center - right_vec * hw + up_vec * hh)
    f = bm.faces.new((v0, v1, v2, v3))
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    return _link_obj(name, mesh, col)


def _build_foundation_legs_and_airlock(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build heavy circular bolted titanium foundation ring, 4 hydraulic seabed anchor legs, and airlock tunnel."""
    bm = bmesh.new()
    # Material slots: 0=titanium, 1=titanium_dark, 2=chrome, 3=sub_yellow, 4=hazard_stripe, 5=cyan_led, 6=amber_led, 7=lamp_warm

    # Stepped circular titanium pressure foundation drum (Z = 0.28 .. 1.04)
    _add_cyl(bm, _w(0, 0, 0.25), _w(0, 0, 0.72), 2.78, 2.72, segs=48, mat_idx=1)
    _add_cyl(bm, _w(0, 0, 0.70), _w(0, 0, 1.04), 2.66, 2.58, segs=48, mat_idx=0)
    # Bolted foundation collar flange ring
    _add_torus(bm, _w(0, 0, 1.00), 2.58, 0.075, maj_segs=48, min_segs=12, mat_idx=0)
    _add_torus(bm, _w(0, 0, 0.76), 2.70, 0.055, maj_segs=48, min_segs=10, mat_idx=1)
    # Subtle glowing cyan perimeter accent band recessed in lower hull
    _add_torus(bm, _w(0, 0, 0.86), 2.64, 0.022, maj_segs=48, min_segs=8, mat_idx=5)

    # 32 machined hex bolt heads around base collar
    for k in range(32):
        ang = 2.0 * math.pi * k / 32.0
        bx, by = math.cos(ang) * 2.63, math.sin(ang) * 2.63
        _add_cyl(bm, _w(bx, by, 0.99), _w(bx, by, 1.08), 0.036, 0.032, segs=6, mat_idx=1)

    # 4 Heavy Hydraulic Seabed Anchor Legs at 0, 90, 180, 270 deg (wide open clearance for -135 badge & -42 airlock!)
    for deg in (0.0, 90.0, 180.0, 270.0):
        ang = math.radians(deg)
        ux, uy = math.cos(ang), math.sin(ang)
        tx, ty = -uy, ux

        # Upper shoulder bracket welded to foundation drum
        p_hip = _w(ux * 2.56, uy * 2.56, 0.94)
        p_knee = _w(ux * 3.16, uy * 3.16, 0.88)
        foot_x, foot_y = CX + ux * 3.65, CY + uy * 3.65
        foot_z = get_seabed_height(foot_x, foot_y)
        p_ankle = Vector((foot_x, foot_y, foot_z + 0.14))
        p_pad_bot = Vector((foot_x, foot_y, foot_z - 0.18))

        # Thick dark titanium structural shoulder housing
        _add_cyl(bm, _w(ux * 2.40, uy * 2.40, 0.94), p_knee, 0.20, 0.17, segs=16, mat_idx=1)
        # Yellow safety knee joint hub
        _add_cyl(bm, p_knee - Vector((tx, ty, 0)) * 0.22, p_knee + Vector((tx, ty, 0)) * 0.22, 0.16, 0.16, segs=16, mat_idx=3)
        # Main slanted titanium leg strut down to seabed
        _add_cyl(bm, p_knee, p_ankle, 0.15, 0.18, segs=16, mat_idx=0)
        # Twin gleaming chrome hydraulic actuator pistons flanking the leg!
        for side in (-1.0, 1.0):
            off = Vector((tx * 0.19 * side, ty * 0.19 * side, 0.0))
            p_top = _w(ux * 2.66, uy * 2.66, 1.24) + off
            p_mid = (p_top + p_ankle + off) * 0.52
            _add_cyl(bm, p_top, p_mid, 0.062, 0.062, segs=12, mat_idx=3)
            _add_cyl(bm, p_mid, p_ankle + off * 0.85 + Vector((0, 0, 0.12)), 0.036, 0.036, segs=12, mat_idx=2)

        # Wide heavy bolted basalt anchor footpad embedded into seabed
        _add_cyl(bm, p_pad_bot, p_ankle + Vector((0, 0, 0.04)), 0.44, 0.34, segs=8, mat_idx=1)
        _add_cyl(bm, p_ankle, p_ankle + Vector((0, 0, 0.10)), 0.28, 0.22, segs=8, mat_idx=3)

    # Yellow-and-Dark-Titanium Airlock Docking Hatch Tunnel extending SE (-42 deg)
    air_ang = math.radians(-42.0)
    ax, ay = math.cos(air_ang), math.sin(air_ang)
    p_a0 = _w(ax * 2.28, ay * 2.28, 1.56)
    p_a1 = _w(ax * 3.62, ay * 3.62, 1.56)
    p_a2 = _w(ax * 3.76, ay * 3.76, 1.56)

    # Outer ribbed titanium corridor
    _add_cyl(bm, p_a0, p_a1, 0.78, 0.76, segs=28, mat_idx=0)
    # Reinforcement pressure rings along tunnel
    for frac in (0.28, 0.58, 0.88):
        pm = p_a0.lerp(p_a1, frac)
        _add_cyl(bm, pm - Vector((ax, ay, 0)) * 0.06, pm + Vector((ax, ay, 0)) * 0.06, 0.84, 0.84, segs=28, mat_idx=1)
    # Yellow-black hazard-striped docking collar!
    _add_cyl(bm, p_a1 - Vector((ax, ay, 0)) * 0.04, p_a2, 0.86, 0.82, segs=28, mat_idx=4)
    # Recessed circular yellow pressure bulkhead hatch door
    _add_cyl(bm, p_a2 - Vector((ax, ay, 0)) * 0.02, p_a2 + Vector((ax, ay, 0)) * 0.08, 0.66, 0.62, segs=24, mat_idx=3)
    # Glowing warm amber porthole in center of airlock hatch!
    _add_cyl(bm, p_a2 + Vector((ax, ay, 0)) * 0.07, p_a2 + Vector((ax, ay, 0)) * 0.11, 0.24, 0.22, segs=20, mat_idx=7)
    _add_cyl(bm, p_a2 + Vector((ax, ay, 0)) * 0.06, p_a2 + Vector((ax, ay, 0)) * 0.10, 0.29, 0.28, segs=20, mat_idx=1)
    # Spoked steel locking wheel offset beside porthole
    wheel_c = p_a2 + Vector((ax, ay, 0)) * 0.13 + Vector((-ay * 0.34, ax * 0.34, -0.18))
    q_air = Vector((0, 0, 1)).rotation_difference(Vector((ax, ay, 0)))
    _add_torus(bm, wheel_c, 0.12, 0.022, maj_segs=18, min_segs=8, mat_idx=1, rot_mat=q_air.to_matrix().to_4x4())
    # Support stanchion beneath airlock down to seabed
    air_mid_xy = (p_a0 + p_a1) * 0.5
    gz_air = get_seabed_height(air_mid_xy.x, air_mid_xy.y)
    _add_cyl(bm, Vector((air_mid_xy.x, air_mid_xy.y, gz_air - 0.15)), Vector((air_mid_xy.x, air_mid_xy.y, 0.92)), 0.24, 0.18, segs=12, mat_idx=1)
    # Glowing amber docking beacon on top of airlock tunnel
    p_bcn = p_a1 + Vector((0, 0, 0.86))
    _add_cyl(bm, p_bcn - Vector((0, 0, 0.08)), p_bcn + Vector((0, 0, 0.08)), 0.10, 0.08, segs=12, mat_idx=1)
    _add_cyl(bm, p_bcn + Vector((0, 0, 0.08)), p_bcn + Vector((0, 0, 0.22)), 0.075, 0.055, segs=14, mat_idx=6)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("DomeFoundationAndAirlock")
    bm.to_mesh(mesh)
    bm.free()
    for key in ["titanium", "titanium_dark", "chrome", "sub_yellow", "hazard_stripe", "cyan_led", "amber_led", "lamp_warm"]:
        mesh.materials.append(mats[key])
    _link_obj("Dome_Foundation_And_Airlock", mesh, col)


def _build_pressure_dome_shell_and_ribs(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build giant crystal-clear acrylic pressure dome, brushed-titanium geodesic ribs, crown cupola, badge & floodlights."""
    # 1. Crystal-Clear Acrylic Pressure Dome Shell (separate mesh so clean glass shading!)
    bm_g = bmesh.new()
    segs = 64
    z_levels = 28
    rows = []
    for k in range(z_levels):
        t = k / (z_levels - 1)
        z = Z_BASE + t * (5.16 - Z_BASE)
        r = dome_radius(z)
        row = [bm_g.verts.new(_w(math.cos(2 * math.pi * s / segs) * r, math.sin(2 * math.pi * s / segs) * r, z)) for s in range(segs)]
        rows.append(row)
    for k in range(z_levels - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm_g.faces.new((rows[k][s], rows[k][sn], rows[k + 1][sn], rows[k + 1][s]))
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    m_g = bpy.data.meshes.new("ObservatoryAcrylicDome")
    bm_g.to_mesh(m_g)
    bm_g.free()
    m_g.materials.append(mats["dome_glass"])
    dome_glass_obj = _link_obj("Observatory_Acrylic_Dome", m_g, col)
    dome_glass_obj.visible_shadow = False

    # 2. Sleek Brushed-Titanium Structural Ribs, Horizontal Rings, Crown Cupola & Yellow External Floodlights
    bm = bmesh.new()
    # Slots: 0=titanium, 1=titanium_dark, 2=sub_yellow, 3=floodlight_lens, 4=cyan_led, 5=amber_led, 6=brass

    # 8 curved meridian titanium ribs offset by 22.5 deg so front-left (-135) and front-right (-45) views are WIDE OPEN!
    for rib_i in range(8):
        ang = math.radians(22.5 + rib_i * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for k in range(22):
            t = k / 21.0
            z = Z_BASE + t * (5.16 - Z_BASE)
            r = dome_radius(z) + 0.028
            pts.append(_w(ca * r, sa * r, z))
        for k in range(len(pts) - 1):
            _add_cyl(bm, pts[k], pts[k + 1], 0.056, 0.056, segs=10, mat_idx=0, cap=False)

    # 3 crisp machined horizontal pressure rings (equatorial mezzanine belt hides 2F slab cleanly!)
    for z_ring, minor_r, m_idx in [
        (Z_2F, 0.082, 0),       # equatorial structural pressure belt
        (4.35, 0.048, 0),       # upper geodesic tension ring
        (5.14, 0.095, 1),       # upper crown flange ring
    ]:
        rr = dome_radius(z_ring) + 0.035
        _add_torus(bm, _w(0, 0, z_ring), rr, minor_r, maj_segs=56, min_segs=12, mat_idx=m_idx)

    # Upper Crown Titanium Sensor Cupola, Sonar Array Ring & Mast (Z = 5.10 .. 6.22)
    r_crown = dome_radius(5.14)
    _add_cyl(bm, _w(0, 0, 5.06), _w(0, 0, 5.36), r_crown + 0.06, r_crown * 0.88, segs=32, mat_idx=0)
    _add_cyl(bm, _w(0, 0, 5.34), _w(0, 0, 5.58), r_crown * 0.84, r_crown * 0.56, segs=32, mat_idx=1)
    # Glowing cyan crown telemetry ring
    _add_torus(bm, _w(0, 0, 5.36), r_crown * 0.86, 0.032, maj_segs=36, min_segs=8, mat_idx=4)
    # Top brass/titanium acoustic beacon mast
    _add_cyl(bm, _w(0, 0, 5.55), _w(0, 0, 6.08), 0.055, 0.028, segs=12, mat_idx=0)
    _add_cyl(bm, _w(0, 0, 5.75), _w(0, 0, 5.82), 0.24, 0.24, segs=20, mat_idx=6)
    _add_cyl(bm, _w(0, 0, 6.06), _w(0, 0, 6.20), 0.075, 0.045, segs=14, mat_idx=5)
    # 2 slanted secondary hydrophone antennas on crown
    for aang in (math.radians(40), math.radians(215)):
        p0 = _w(math.cos(aang) * 0.45, math.sin(aang) * 0.45, 5.45)
        p1 = _w(math.cos(aang) * 0.72, math.sin(aang) * 0.72, 6.02)
        _add_cyl(bm, p0, p1, 0.022, 0.012, segs=8, mat_idx=0)

    # 4 Yellow External Floodlight Pods mounted on the equatorial belt ring angling down/outward!
    for deg in (198.0, 252.0, 305.0, 355.0):
        ang = math.radians(deg)
        ux, uy = math.cos(ang), math.sin(ang)
        r_eq = dome_radius(Z_2F) + 0.06
        p_mount = _w(ux * r_eq, uy * r_eq, Z_2F)
        p_pod_back = _w(ux * (r_eq + 0.14), uy * (r_eq + 0.14), Z_2F + 0.04)
        p_pod_front = _w(ux * (r_eq + 0.34), uy * (r_eq + 0.34), Z_2F - 0.10)
        _add_cyl(bm, p_mount, p_pod_back, 0.045, 0.045, segs=10, mat_idx=1)
        _add_cyl(bm, p_pod_back, p_pod_front, 0.095, 0.135, segs=16, mat_idx=2)
        _add_cyl(bm, p_pod_front - (p_pod_front - p_pod_back).normalized() * 0.02, p_pod_front + (p_pod_front - p_pod_back).normalized() * 0.02, 0.115, 0.115, segs=16, mat_idx=3)

    # Exterior Illuminated Titanium Badge Mounting Frame at azimuth 234 deg (-126 deg, crisp in both Hero & Close1!)
    b_ang = math.radians(234.0)
    b_out = Vector((math.cos(b_ang), math.sin(b_ang), 0.0))
    b_right = Vector((-b_out.y, b_out.x, 0.0))  # pointing right as viewed from front-left!
    b_tilt = math.radians(15.0)
    b_normal = (b_out * math.cos(b_tilt) + Vector((0, 0, 1)) * math.sin(b_tilt)).normalized()
    b_up = b_normal.cross(b_right).normalized()
    # Note: verify right x up == normal!
    if b_right.cross(b_up).dot(b_normal) < 0:
        b_right = -b_right

    badge_center = _w(b_out.x * 2.86, b_out.y * 2.86, 1.18)
    badge_w, badge_h = 1.82, 0.50

    # Sleek titanium backing plate + twin bracket struts to base ring
    for side in (-0.62, 0.62):
        p_ring = _w(b_out.x * 2.58 + b_right.x * side, b_out.y * 2.58 + b_right.y * side, 1.05)
        p_bk = badge_center + b_right * side - b_normal * 0.04
        _add_cyl(bm, p_ring, p_bk, 0.048, 0.042, segs=10, mat_idx=1)

    # Create thick beveled backing slab aligned with badge_right, badge_up, badge_normal
    rot_badge = Matrix((
        (b_right.x, b_up.x, b_normal.x, 0.0),
        (b_right.y, b_up.y, b_normal.y, 0.0),
        (b_right.z, b_up.z, b_normal.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    mat_bk = Matrix.Translation(badge_center - b_normal * 0.04) @ rot_badge @ Matrix.Diagonal((badge_w + 0.08, badge_h + 0.08, 0.075, 1.0))
    res_bk = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_bk)
    v_bk = set(res_bk["verts"])
    for f in bm.faces:
        if all(v in v_bk for v in f.verts):
            f.material_index = 1
            f.smooth = False

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_frame = bpy.data.meshes.new("ObservatoryDomeFrame")
    bm.to_mesh(m_frame)
    bm.free()
    for key in ["titanium", "titanium_dark", "sub_yellow", "floodlight_lens", "cyan_led", "amber_led", "brass"]:
        m_frame.materials.append(mats[key])
    _link_obj("Observatory_Dome_Frame", m_frame, col)

    # Crisp UV-mapped PIL Illuminated Station Badge Face (offset +0.004 in front of backing plate)
    _create_uv_quad_obj(
        "Station_Badge_Sign",
        badge_center + b_normal * 0.004,
        b_right,
        b_up,
        badge_w,
        badge_h,
        mats["tex_station_badge"],
        col,
    )


def _build_1f_wetlab_and_study(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build 1F Cozy Wet-Lab & Study: warm oak floor, rug, sonar telemetry console, specimen tanks, bookshelf & desk."""
    bm = bmesh.new()
    # Slots:
    # 0=oak_floor, 1=walnut, 2=rug_teal, 3=titanium_dark, 4=titanium, 5=brass,
    # 6=leather, 7=cream_paper, 8=lamp_warm, 9=cyan_led, 10=amber_led, 11=specimen_fluid,
    # 12=coral_cyan, 13=coral_magenta, 14=book_red, 15=book_navy, 16=book_ochre, 17=book_teal, 18=book_cream

    # 1. Warm honey-oak circular floor + brass inlay ring + cozy teal circular rug
    _add_cyl(bm, _w(0, 0, Z_1F - 0.06), _w(0, 0, Z_1F), 2.45, 2.45, segs=48, mat_idx=0)
    _add_torus(bm, _w(0, 0, Z_1F + 0.004), 2.38, 0.018, maj_segs=48, min_segs=8, mat_idx=5)
    _add_cyl(bm, _w(-0.18, -0.18, Z_1F), _w(-0.18, -0.18, Z_1F + 0.022), 1.18, 1.16, segs=36, mat_idx=2)

    # 2. Curved Dark-Steel Sonar & Depth Telemetry Console along NW arc (facing -135 deg straight toward Hero & Close1!)
    # Place 3 angled console bays along radius 1.72..2.18, angles 100..162 deg
    bay_angles = [math.radians(110.0), math.radians(135.0), math.radians(160.0)]
    for b_idx, ang in enumerate(bay_angles):
        ux, uy = math.cos(ang), math.sin(ang)
        # Console faces inward toward center (angle + pi)
        face_rot = ang + math.pi
        c_pos = _w(ux * 1.78, uy * 1.78, Z_1F + 0.42)
        _add_box(bm, c_pos, (0.58, 0.84, 0.84), rot_z=face_rot, mat_idx=3)
        # Angled titanium desktop lip
        lip_pos = _w(ux * 1.62, uy * 1.62, Z_1F + 0.85)
        _add_box(bm, lip_pos, (0.42, 0.86, 0.06), rot_z=face_rot, mat_idx=4)
        # Glowing cyan/amber tactile console buttons along desk ledge
        tx, ty = -uy, ux
        for btn_i in range(-3, 4):
            bp = _w(ux * 1.56 + tx * btn_i * 0.095, uy * 1.56 + ty * btn_i * 0.095, Z_1F + 0.895)
            _add_box(bm, bp, (0.045, 0.048, 0.026), rot_z=face_rot, mat_idx=9 if (btn_i + b_idx) % 2 == 0 else 10)
        # Upper monitor bezel housing
        mon_pos = _w(ux * 1.88, uy * 1.88, Z_1F + 1.24)
        _add_box(bm, mon_pos, (0.14, 0.82, 0.62), rot_z=face_rot, mat_idx=3)

    # Brass control throttle levers on center console desk
    for side in (-0.08, 0.08):
        ang_c = math.radians(135.0)
        ux, uy = math.cos(ang_c), math.sin(ang_c)
        tx, ty = -uy, ux
        p0 = _w(ux * 1.52 + tx * side, uy * 1.52 + ty * side, Z_1F + 0.88)
        p1 = _w(ux * 1.44 + tx * side, uy * 1.44 + ty * side, Z_1F + 1.05)
        _add_cyl(bm, p0, p1, 0.015, 0.014, segs=8, mat_idx=5)
        _add_cyl(bm, p1 - Vector((tx, ty, 0)) * 0.04, p1 + Vector((tx, ty, 0)) * 0.04, 0.025, 0.025, segs=10, mat_idx=10)

    # Swiveling leather-and-brass wet-lab stool in front of sonar console
    st_c = _w(-0.78, 0.78, Z_1F)
    _add_cyl(bm, st_c, st_c + Vector((0, 0, 0.05)), 0.24, 0.20, segs=16, mat_idx=5)
    _add_cyl(bm, st_c + Vector((0, 0, 0.05)), st_c + Vector((0, 0, 0.56)), 0.042, 0.038, segs=12, mat_idx=5)
    _add_torus(bm, st_c + Vector((0, 0, 0.22)), 0.16, 0.016, maj_segs=18, min_segs=8, mat_idx=5)
    _add_cyl(bm, st_c + Vector((0, 0, 0.54)), st_c + Vector((0, 0, 0.64)), 0.22, 0.21, segs=18, mat_idx=6)

    # 3. Curved Dark-Walnut Bookshelf along North/Back arc (angles 50..88 deg, facing front-left!)
    shelf_ang = math.radians(68.0)
    su_x, su_y = math.cos(shelf_ang), math.sin(shelf_ang)
    st_x, st_y = -su_y, su_x
    sh_face = shelf_ang + math.pi
    sh_c = _w(su_x * 1.92, su_y * 1.92, Z_1F + 0.88)
    # Backboard + side cheeks
    _add_box(bm, _w(su_x * 2.10, su_y * 2.10, Z_1F + 0.88), (0.06, 1.38, 1.76), rot_z=sh_face, mat_idx=1)
    for side in (-0.67, 0.67):
        _add_box(bm, sh_c + Vector((st_x * side, st_y * side, 0.0)), (0.38, 0.055, 1.76), rot_z=sh_face, mat_idx=1)
    # 5 horizontal shelves packed with colorful oceanography books!
    rng = random.Random(101)
    book_mats = [14, 15, 16, 17, 18]
    for s_idx, sz in enumerate([0.05, 0.44, 0.84, 1.24, 1.68]):
        _add_box(bm, _w(su_x * 1.92, su_y * 1.92, Z_1F + sz), (0.38, 1.36, 0.045), rot_z=sh_face, mat_idx=1)
        if s_idx < 4:
            cur = -0.58
            while cur < 0.56:
                bw = rng.uniform(0.042, 0.072)
                bh = rng.uniform(0.24, 0.33)
                bd = rng.uniform(0.20, 0.27)
                if cur + bw > 0.60:
                    break
                bm_idx = rng.choice(book_mats)
                bp = _w(su_x * 1.92 + st_x * (cur + bw * 0.5), su_y * 1.92 + st_y * (cur + bw * 0.5), Z_1F + sz + 0.024 + bh * 0.5)
                _add_box(bm, bp, (bd, bw * 0.92, bh), rot_z=sh_face, mat_idx=bm_idx)
                cur += bw + rng.uniform(0.004, 0.015)

    # Brass antique diving helmet trophy sitting on top of bookshelf!
    dh_c = _w(su_x * 1.88 + st_x * 0.25, su_y * 1.88 + st_y * 0.25, Z_1F + 1.88)
    res_dh = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.16, matrix=Matrix.Translation(dh_c))
    for f in bm.faces:
        if all(v in set(res_dh["verts"]) for v in f.verts):
            f.material_index = 5
            f.smooth = True
    _add_cyl(bm, dh_c - Vector((0, 0, 0.16)), dh_c - Vector((0, 0, 0.10)), 0.18, 0.15, segs=16, mat_idx=5)

    # 4. Two Tall Glowing Cylindrical Bio-Specimen Tanks on East-NE arc (clear of spiral stairs at (+1.15, +0.25)!)
    tank_spots = [
        _w(1.86, 0.88, Z_1F),
        _w(1.94, -0.55, Z_1F),
    ]
    bm_tg = bmesh.new()
    for t_idx, tc in enumerate(tank_spots):
        # Brass pedestal & top cap
        _add_cyl(bm, tc, tc + Vector((0, 0, 0.24)), 0.32, 0.30, segs=24, mat_idx=5)
        _add_cyl(bm, tc + Vector((0, 0, 1.58)), tc + Vector((0, 0, 1.72)), 0.32, 0.26, segs=24, mat_idx=5)
        # Glowing aqua liquid core inside tank
        _add_cyl(bm, tc + Vector((0, 0, 0.25)), tc + Vector((0, 0, 1.56)), 0.24, 0.24, segs=24, mat_idx=11)
        # Sculpted glowing miniature specimen inside each tank
        sp_mat = 12 if t_idx == 0 else 13
        for b_i in range(4):
            bang = b_i * 1.55 + t_idx
            p0 = tc + Vector((0, 0, 0.34))
            p1 = tc + Vector((math.cos(bang) * 0.12, math.sin(bang) * 0.12, 0.85 + 0.18 * (b_i % 2)))
            p2 = p1 + Vector((math.cos(bang + 0.5) * 0.08, math.sin(bang + 0.5) * 0.08, 0.34))
            _add_cyl(bm, p0, p1, 0.032, 0.022, segs=8, mat_idx=sp_mat)
            _add_cyl(bm, p1, p2, 0.022, 0.012, segs=8, mat_idx=sp_mat)
        # Outer glass cylinder shell
        _add_cyl(bm_tg, tc + Vector((0, 0, 0.24)), tc + Vector((0, 0, 1.58)), 0.28, 0.28, segs=28, mat_idx=0, cap=False)

    # 5. Cozy Reading & Lab Desk + Glowing Brass Desk Lamp in SE/Front-Right interior
    desk_c = _w(0.75, -1.28, Z_1F)
    desk_rot = math.radians(34.0)
    cd, sd = math.cos(desk_rot), math.sin(desk_rot)
    # Walnut desk tabletop & 4 legs
    _add_box(bm, desk_c + Vector((0, 0, 0.74)), (0.68, 1.24, 0.06), rot_z=desk_rot, mat_idx=1)
    for lx in (-0.28, 0.28):
        for ly in (-0.54, 0.54):
            wx = desk_c.x + lx * cd - ly * sd
            wy = desk_c.y + lx * sd + ly * cd
            _add_cyl(bm, Vector((wx, wy, Z_1F)), Vector((wx, wy, Z_1F + 0.72)), 0.028, 0.024, segs=10, mat_idx=1)
    # Open notebook & cream journal pages on desk
    _add_box(bm, desk_c + Vector((0, 0, 0.785)), (0.28, 0.40, 0.024), rot_z=desk_rot + 0.12, mat_idx=7)
    # Warm Brass Banker's/Dome Desk Lamp on corner of desk!
    lamp_xy = Vector((desk_c.x + (-0.12) * cd - (0.42) * sd, desk_c.y + (-0.12) * sd + (0.42) * cd, Z_1F + 0.77))
    _add_cyl(bm, lamp_xy, lamp_xy + Vector((0, 0, 0.04)), 0.10, 0.08, segs=16, mat_idx=5)
    _add_cyl(bm, lamp_xy + Vector((0, 0, 0.04)), lamp_xy + Vector((0, 0, 0.36)), 0.018, 0.016, segs=10, mat_idx=5)
    _add_cyl(bm, lamp_xy + Vector((0, 0, 0.32)), lamp_xy + Vector((0, 0, 0.44)), 0.16, 0.06, segs=18, mat_idx=5)
    # Glowing warm bulb under brass dome shade
    res_b = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.075, matrix=Matrix.Translation(lamp_xy + Vector((0, 0, 0.30))))
    for f in bm.faces:
        if all(v in set(res_b["verts"]) for v in f.verts):
            f.material_index = 8
            f.smooth = True

    # Brass microscope beside journal
    mic_xy = Vector((desk_c.x + (0.05) * cd - (-0.34) * sd, desk_c.y + (0.05) * sd + (-0.34) * cd, Z_1F + 0.77))
    _add_cyl(bm, mic_xy, mic_xy + Vector((0, 0, 0.03)), 0.075, 0.07, segs=14, mat_idx=3)
    _add_cyl(bm, mic_xy + Vector((0, 0, 0.03)), mic_xy + Vector((0, 0, 0.24)), 0.022, 0.020, segs=10, mat_idx=5)
    _add_cyl(bm, mic_xy + Vector((0, 0, 0.15)), mic_xy + Vector((-0.08 * cd, -0.08 * sd, 0.34)), 0.024, 0.018, segs=10, mat_idx=5)

    # Cozy oak chair tucked cleanly in front of desk
    ch_c = desk_c + Vector((-0.58 * cd, -0.58 * sd, 0.0))
    _add_box(bm, ch_c + Vector((0, 0, 0.46)), (0.42, 0.44, 0.05), rot_z=desk_rot, mat_idx=0)
    _add_box(bm, ch_c + Vector((-0.18 * cd, -0.18 * sd, 0.72)), (0.05, 0.42, 0.48), rot_z=desk_rot, mat_idx=0)
    for lx in (-0.17, 0.17):
        for ly in (-0.18, 0.18):
            wx = ch_c.x + lx * cd - ly * sd
            wy = ch_c.y + lx * sd + ly * cd
            _add_cyl(bm, Vector((wx, wy, Z_1F)), Vector((wx, wy, Z_1F + 0.45)), 0.020, 0.018, segs=8, mat_idx=0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_1f = bpy.data.meshes.new("Observatory1FWetLab")
    bm.to_mesh(m_1f)
    bm.free()
    for key in [
        "oak_floor", "walnut", "rug_teal", "titanium_dark", "titanium", "brass",
        "leather", "cream_paper", "lamp_warm", "cyan_led", "amber_led", "specimen_fluid",
        "coral_cyan", "coral_magenta", "book_red", "book_navy", "book_ochre", "book_teal", "book_cream",
    ]:
        m_1f.materials.append(mats[key])
    _link_obj("Observatory_1F_WetLab", m_1f, col)

    # Specimen cylinder outer glass shells
    bmesh.ops.recalc_face_normals(bm_tg, faces=bm_tg.faces)
    m_tg = bpy.data.meshes.new("SpecimenTankGlass")
    bm_tg.to_mesh(m_tg)
    bm_tg.free()
    m_tg.materials.append(mats["specimen_glass"])
    tg_obj = _link_obj("Specimen_Tank_Glass", m_tg, col)
    tg_obj.visible_shadow = False

    # Crisp UV-Mapped PIL Sonar Telemetry Screens on the 3 Console Bays (facing inward toward center / Hero camera!)
    for idx, (ang_deg, tex_key) in enumerate([(135.0, "tex_sonar_main"), (110.0, "tex_sonar_bio"), (160.0, "tex_sonar_bio")]):
        ang = math.radians(ang_deg)
        inward = Vector((-math.cos(ang), -math.sin(ang), 0.0)).normalized()
        up = Vector((0.0, 0.0, 1.0))
        right = up.cross(inward).normalized()
        if right.cross(up).dot(inward) < 0:
            right = -right
        sc_pos = _w(math.cos(ang) * 1.80, math.sin(ang) * 1.80, Z_1F + 1.24)
        _create_uv_quad_obj(
            f"Sonar_Screen_{idx}",
            sc_pos,
            right,
            up,
            0.76,
            0.54,
            mats[tex_key],
            col,
        )

    # Framed Marine Specimen Poster mounted along the side of the walnut bookshelf facing front-left!
    p_ang = math.radians(92.0)
    p_in = Vector((-math.cos(p_ang), -math.sin(p_ang), 0.0)).normalized()
    p_up = Vector((0.0, 0.0, 1.0))
    p_right = p_up.cross(p_in).normalized()
    if p_right.cross(p_up).dot(p_in) < 0:
        p_right = -p_right
    _create_uv_quad_obj(
        "Specimen_Poster_Wall",
        _w(math.cos(p_ang) * 2.02, math.sin(p_ang) * 2.02, Z_1F + 1.38),
        p_right,
        p_up,
        0.52,
        0.68,
        mats["tex_specimen_poster"],
        col,
    )


def _build_2f_spiral_stair_and_loft(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build 2F open circular mezzanine deck, spiral steel-and-oak staircase, armchair, binocular scope & pendant lamp."""
    bm = bmesh.new()
    # Slots: 0=oak_floor, 1=titanium, 2=titanium_dark, 3=brass, 4=mustard_fabric, 5=walnut, 6=cream_paper, 7=plant_leaf, 8=lamp_warm, 9=strip_warm

    # 1. Open Circular Mezzanine Deck (Z = 3.02 .. 3.10) with sculpted inner light-well & stairwell cutout!
    # Build annular deck with wider cozy lounge on back/left (-180..+120 deg) and stairwell opening around (+1.15, +0.25)
    segs = 64
    outer_r = 2.46
    top_outer, bot_outer = [], []
    top_inner, bot_inner = [], []

    for s in range(segs):
        ang = 2.0 * math.pi * s / segs
        ca, sa = math.cos(ang), math.sin(ang)
        # Inner cutout: eccentric open light-well on front-right / stair side so light floods between floors AND
        # front-left balcony stays spacious for the binocular observatory scope & armchair!
        # Inner radius varies smoothly from 0.65m (wide deck in back/left) to 1.48m (open atrium/stair on east/SE)
        ang_stair = math.atan2(0.15, 1.15)  # ~7 deg (east side)
        diff = math.atan2(math.sin(ang - ang_stair), math.cos(ang - ang_stair))
        open_fac = math.exp(-(diff * diff) / 0.85)
        r_in = 0.72 + 1.08 * open_fac  # max 1.80m cutout at stair, 0.72m central atrium everywhere else!

        top_outer.append(bm.verts.new(_w(ca * outer_r, sa * outer_r, Z_2F + 0.04)))
        bot_outer.append(bm.verts.new(_w(ca * outer_r, sa * outer_r, Z_2F - 0.06)))
        top_inner.append(bm.verts.new(_w(ca * r_in, sa * r_in, Z_2F + 0.04)))
        bot_inner.append(bm.verts.new(_w(ca * r_in, sa * r_in, Z_2F - 0.06)))

    for s in range(segs):
        sn = (s + 1) % segs
        ft = bm.faces.new((top_inner[s], top_outer[s], top_outer[sn], top_inner[sn]))
        ft.material_index = 0  # warm oak deck
        fb = bm.faces.new((bot_outer[s], bot_inner[s], bot_inner[sn], bot_outer[sn]))
        fb.material_index = 1  # titanium underside
        fi = bm.faces.new((bot_inner[s], top_inner[s], top_inner[sn], bot_inner[sn]))
        fi.material_index = 3  # gleaming brass atrium trim
        fo = bm.faces.new((top_outer[s], bot_outer[s], bot_outer[sn], top_outer[sn]))
        fo.material_index = 2

    # Warm glowing underside cove LED strip rim around inner atrium
    for s in range(0, segs, 2):
        sn = (s + 2) % segs
        p0 = bot_inner[s].co + Vector((0, 0, -0.015))
        p1 = bot_inner[sn].co + Vector((0, 0, -0.015))
        _add_cyl(bm, p0, p1, 0.018, 0.018, segs=6, mat_idx=9)

    # Gleaming Brass Mezzanine Handrail lining the inner atrium cutout (leaving clean stair entry gap around ang = 45..70 deg)
    rail_h = 0.82
    rail_pts = []
    for s in range(segs):
        ang = 2.0 * math.pi * s / segs
        deg = math.degrees(ang) % 360.0
        # Leave stair landing entrance open around 34..68 deg
        if 34.0 <= deg <= 68.0:
            rail_pts.append(None)
            continue
        p_base = top_inner[s].co.copy()
        p_top = p_base + Vector((0, 0, rail_h))
        rail_pts.append(p_top)
        if s % 4 == 0:
            _add_cyl(bm, p_base, p_top, 0.018, 0.018, segs=8, mat_idx=3)
    for s in range(segs):
        sn = (s + 1) % segs
        if rail_pts[s] is not None and rail_pts[sn] is not None:
            _add_cyl(bm, rail_pts[s], rail_pts[sn], 0.026, 0.026, segs=10, mat_idx=3)
            _add_cyl(bm, rail_pts[s] - Vector((0, 0, 0.40)), rail_pts[sn] - Vector((0, 0, 0.40)), 0.012, 0.012, segs=6, mat_idx=3)

    # 2. Spiral Steel-and-Oak Staircase climbing cleanly from 1F (Z=1.05) to 2F (Z=3.08) around pole at local (+1.12, +0.18)!
    st_cx, st_cy = 1.12, 0.18
    _add_cyl(bm, _w(st_cx, st_cy, Z_1F), _w(st_cx, st_cy, Z_2F + 0.92), 0.062, 0.062, segs=16, mat_idx=2)
    _add_cyl(bm, _w(st_cx, st_cy, Z_2F + 0.90), _w(st_cx, st_cy, Z_2F + 0.98), 0.085, 0.055, segs=16, mat_idx=3)

    n_steps = 14
    r_step = 0.72
    ang_start = math.radians(-145.0)
    ang_end = math.radians(92.0)
    handrail_pts = []
    for k in range(n_steps):
        t = (k + 0.5) / n_steps
        z_s = Z_1F + t * (Z_2F + 0.02 - Z_1F)
        ang = ang_start + t * (ang_end - ang_start)
        ca, sa = math.cos(ang), math.sin(ang)
        # Oak tread wedge box + dark steel underside bracket
        step_mid = _w(st_cx + ca * (r_step * 0.52), st_cy + sa * (r_step * 0.52), z_s)
        _add_box(bm, step_mid, (r_step * 0.90, 0.28, 0.042), rot_z=ang, mat_idx=0)
        _add_box(bm, step_mid - Vector((0, 0, 0.032)), (r_step * 0.84, 0.14, 0.032), rot_z=ang, mat_idx=2)
        # Outer brass handrail post
        p_out = _w(st_cx + ca * (r_step * 0.92), st_cy + sa * (r_step * 0.92), z_s)
        p_hr = p_out + Vector((0, 0, 0.80))
        _add_cyl(bm, p_out, p_hr, 0.015, 0.015, segs=8, mat_idx=3)
        handrail_pts.append(p_hr)
    for k in range(len(handrail_pts) - 1):
        _add_cyl(bm, handrail_pts[k], handrail_pts[k + 1], 0.024, 0.024, segs=10, mat_idx=3)

    # 3. Cozy Mustard-Gold Tufted Armchair on 2F Panoramic Loft facing front-left (-135 deg)
    ac_c = _w(-1.12, 0.88, Z_2F + 0.04)
    ac_rot = math.radians(-130.0)
    ca, sa = math.cos(ac_rot), math.sin(ac_rot)
    # 4 tapered walnut feet
    for fx in (-0.28, 0.28):
        for fy in (-0.30, 0.30):
            wx = ac_c.x + fx * ca - fy * sa
            wy = ac_c.y + fx * sa + fy * ca
            _add_cyl(bm, Vector((wx, wy, Z_2F + 0.04)), Vector((wx, wy, Z_2F + 0.20)), 0.024, 0.034, segs=10, mat_idx=5)
    # Plush beveled mustard seat cushion, backrest & curved armrests + cozy throw pillow!
    def _add_plush_box(center: Vector, size: tuple[float, float, float], rot_z: float, mat_idx: int, bev: float = 0.045) -> None:
        bm_tmp = bmesh.new()
        bmesh.ops.create_cube(bm_tmp, size=1.0)
        for v in bm_tmp.verts:
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        bmesh.ops.bevel(bm_tmp, geom=bm_tmp.edges[:], offset=bev, segments=3, affect="EDGES")
        xf = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z")
        bmesh.ops.transform(bm_tmp, matrix=xf, verts=bm_tmp.verts)
        vmap = [bm.verts.new(v.co) for v in bm_tmp.verts]
        for f in bm_tmp.faces:
            nf = bm.faces.new([vmap[v.index] for v in f.verts])
            nf.material_index = mat_idx
            nf.smooth = True
        bm_tmp.free()

    _add_plush_box(ac_c + Vector((0, 0, 0.30)), (0.72, 0.76, 0.22), ac_rot, 4, bev=0.055)
    _add_plush_box(ac_c + Vector((-0.28 * ca, -0.28 * sa, 0.68)), (0.22, 0.76, 0.64), ac_rot, 4, bev=0.055)
    for side in (-0.34, 0.34):
        _add_plush_box(ac_c + Vector((-0.02 * ca - side * sa, -0.02 * sa + side * ca, 0.50)), (0.68, 0.16, 0.28), ac_rot, 4, bev=0.045)
    # Cozy cream throw pillow nestled on armchair seat
    _add_plush_box(ac_c + Vector((-0.10 * ca + 0.10 * sa, -0.10 * sa - 0.10 * ca, 0.50)), (0.18, 0.32, 0.28), ac_rot + 0.22, 6, bev=0.05)

    # Round Walnut Side Table + Cream Coffee Mug beside armchair
    tb_c = _w(-0.34, 1.48, Z_2F + 0.04)
    _add_cyl(bm, tb_c, tb_c + Vector((0, 0, 0.04)), 0.16, 0.12, segs=16, mat_idx=3)
    _add_cyl(bm, tb_c + Vector((0, 0, 0.04)), tb_c + Vector((0, 0, 0.50)), 0.032, 0.028, segs=12, mat_idx=3)
    _add_cyl(bm, tb_c + Vector((0, 0, 0.48)), tb_c + Vector((0, 0, 0.53)), 0.28, 0.28, segs=22, mat_idx=5)
    _add_cyl(bm, tb_c + Vector((0.06, -0.05, 0.53)), tb_c + Vector((0.06, -0.05, 0.63)), 0.045, 0.048, segs=14, mat_idx=6)

    # Lush Potted Conservatory Fern on Brass Stand near back loft
    pf_c = _w(0.38, 1.62, Z_2F + 0.04)
    _add_cyl(bm, pf_c, pf_c + Vector((0, 0, 0.34)), 0.15, 0.19, segs=18, mat_idx=3)
    for fi in range(11):
        fang = 2.0 * math.pi * fi / 11.0
        tilt = 0.38 + 0.22 * (fi % 3)
        p0 = pf_c + Vector((0, 0, 0.32))
        p1 = p0 + Vector((math.cos(fang) * 0.22 * tilt, math.sin(fang) * 0.22 * tilt, 0.32))
        p2 = p1 + Vector((math.cos(fang) * 0.26 * tilt, math.sin(fang) * 0.26 * tilt, 0.08))
        _add_cyl(bm, p0, p1, 0.024, 0.042, segs=6, mat_idx=7)
        _add_cyl(bm, p1, p2, 0.042, 0.010, segs=6, mat_idx=7)

    # 4. Brass-Mounted Dual-Barrel Binocular Observatory Scope on Wooden Tripod pointing out at the jellyfish!
    sc_c = _w(-1.42, -0.82, Z_2F + 0.04)
    sc_aim = Vector((-0.78, -0.58, 0.24)).normalized()  # angled smoothly out front-left toward drifting jellyfish & sub!
    sc_top = sc_c + Vector((0, 0, 0.96))
    # 3 wooden tripod legs with brass foot ferrules
    for k in range(3):
        lang = math.radians(30 + k * 120)
        p_foot = sc_c + Vector((math.cos(lang) * 0.36, math.sin(lang) * 0.36, 0.0))
        _add_cyl(bm, p_foot, sc_top, 0.024, 0.028, segs=10, mat_idx=5)
        _add_cyl(bm, p_foot, p_foot.lerp(sc_top, 0.14), 0.028, 0.028, segs=10, mat_idx=3)
    # Brass yoke gimbal head + twin gleaming brass optical barrels!
    _add_cyl(bm, sc_top - Vector((0, 0, 0.04)), sc_top + Vector((0, 0, 0.10)), 0.068, 0.056, segs=14, mat_idx=3)
    sc_right = sc_aim.cross(Vector((0, 0, 1))).normalized()
    for side in (-0.075, 0.075):
        b_mid = sc_top + Vector((0, 0, 0.14)) + sc_right * side
        p_eye = b_mid - sc_aim * 0.26
        p_obj = b_mid + sc_aim * 0.56
        _add_cyl(bm, p_eye, p_obj, 0.045, 0.072, segs=18, mat_idx=3)
        _add_cyl(bm, p_obj, p_obj + sc_aim * 0.06, 0.082, 0.082, segs=18, mat_idx=2)

    # 5. Warm Hanging Glass Pendant Globe Lamp suspended from dome crown!
    p_apex = _w(-0.12, -0.08, 5.12)
    p_globe = _w(-0.12, -0.08, 4.42)
    _add_cyl(bm, p_apex, p_apex - Vector((0, 0, 0.08)), 0.16, 0.10, segs=18, mat_idx=3)
    _add_cyl(bm, p_apex - Vector((0, 0, 0.06)), p_globe + Vector((0, 0, 0.24)), 0.022, 0.022, segs=10, mat_idx=3)
    _add_cyl(bm, p_globe + Vector((0, 0, 0.20)), p_globe + Vector((0, 0, 0.28)), 0.14, 0.06, segs=18, mat_idx=3)
    res_gl = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.23, matrix=Matrix.Translation(p_globe))
    v_gl = set(res_gl["verts"])
    for f in bm.faces:
        if all(v in v_gl for v in f.verts):
            f.material_index = 8
            f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_2f = bpy.data.meshes.new("Observatory2FLoftAndStair")
    bm.to_mesh(m_2f)
    bm.free()
    for key in ["oak_floor", "titanium", "titanium_dark", "brass", "mustard_fabric", "walnut", "cream_paper", "plant_leaf", "lamp_warm", "strip_warm"]:
        m_2f.materials.append(mats[key])
    _link_obj("Observatory_2F_Loft_And_Stair", m_2f, col)


def _add_dome_interior_lights(col: bpy.types.Collection) -> None:
    """Add cozy golden-amber 1F & 2F sanctuary lights (invisible to camera/transmission so ZERO floating white orbs!)."""
    lights = [
        ("Dome_2F_Pendant_Light", _w(-0.12, -0.08, 4.35), 1350.0, (1.0, 0.64, 0.24), 0.36),
        ("Dome_1F_Main_WarmLight", _w(-0.15, -0.10, 2.68), 1180.0, (1.0, 0.62, 0.22), 0.42),
        ("Dome_1F_DeskLamp_Light", _w(0.55, -0.92, 2.08), 260.0, (1.0, 0.60, 0.20), 0.16),
        ("Dome_1F_Sonar_CyanFill", _w(-0.98, 0.98, 2.25), 105.0, (0.20, 0.90, 1.0), 0.30),
        ("Dome_1F_Specimens_Glow", _w(1.55, 0.20, 2.05), 95.0, (0.18, 0.94, 0.98), 0.30),
    ]
    for name, loc, energy, color, radius in lights:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.energy = energy
        ld.color = color
        ld.shadow_soft_size = radius
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.visible_camera = False
        lo.visible_glossy = False
        lo.visible_transmission = False
        col.objects.link(lo)


def build_observatory_dome(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Master builder for Hero #1: Two-Story Deep-Sea Observatory Dome (深海观测站 · ABYSS-04)."""
    _build_foundation_legs_and_airlock(col, mats)
    _build_pressure_dome_shell_and_ribs(col, mats)
    _build_1f_wetlab_and_study(col, mats)
    _build_2f_spiral_stair_and_loft(col, mats)
    _add_dome_interior_lights(col)
