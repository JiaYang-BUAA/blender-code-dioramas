"""Structural Innovation B: 1950s Hinged Open Vintage Leather Travel Suitcase Shell.

Zero flat square plinth! The diorama container itself IS an authentic caramel-tan stitched
leather suitcase opened cleanly at ~98 degrees, with:
- Lower horizontal leather basin (10.6m x 6.8m x 1.72m) with softly rounded beveled corners,
  4 brass feet, piped dark-leather trim, saddle stitching, riveted polished brass corner
  protectors, twin vertical leather belting straps with brass buckles, twin front brass
  flip-latches, and a sculptural arched leather carry handle centered on the front face.
- Raised vertical hinged lid (10.6m wide x 6.45m tall, tilted back 8 deg along rear hinge),
  3 rear brass knuckle hinges, interior cream-and-sage striped luggage lining frame, recessed
  painted Mediterranean sunset sky arch, and twin articulated gleaming brass folding stay-arms
  connecting the lower basin rim to the open vertical lid.
- 5 PIL-generated retro travel luggage stickers cleanly mounted on the front & side leather panels.
"""

from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Matrix, Vector

# === SHARED SUITCASE DIMENSIONS (IMPORTED BY COVE & CLIFF MODULES) ===
HALF_W = 5.30
HALF_D = 3.40
BASE_Z0 = 0.08
BASE_Z1 = 1.78
WALL_T = 0.24
CORNER_R = 0.44

INNER_HALF_W = HALF_W - WALL_T  # 5.06
INNER_HALF_D = HALF_D - WALL_T  # 3.16
INNER_FLOOR_Z = 0.28

HINGE_Y = HALF_D - 0.04  # +3.36
HINGE_Z = BASE_Z1        # 1.78
LID_TILT = math.radians(8.0)  # tilted back 8 deg past vertical -> 98 deg open!
LID_H = 6.45
LID_DEPTH = 0.88
LID_RECESS = 0.62

LID_UP = Vector((0.0, math.sin(LID_TILT), math.cos(LID_TILT)))
LID_FWD = Vector((0.0, -math.cos(LID_TILT), math.sin(LID_TILT)))
LID_BACK = -LID_FWD


def lid_point(x: float, u: float, d_fwd: float = 0.0) -> Vector:
    """Convert local open-lid coordinates (x, height u along lid, forward offset d_fwd) to world XYZ."""
    return Vector((x, HINGE_Y, HINGE_Z)) + u * LID_UP + d_fwd * LID_FWD


def lid_basis_matrix(origin: Vector) -> Matrix:
    """4x4 transform whose local +X is world +X, local +Y is LID_UP, local +Z is LID_FWD."""
    m = Matrix.Identity(4)
    m[0][0], m[1][0], m[2][0] = 1.0, 0.0, 0.0
    m[0][1], m[1][1], m[2][1] = LID_UP.x, LID_UP.y, LID_UP.z
    m[0][2], m[1][2], m[2][2] = LID_FWD.x, LID_FWD.y, LID_FWD.z
    m[0][3], m[1][3], m[2][3] = origin.x, origin.y, origin.z
    return m


def _rounded_rect_pts(hw: float, hd: float, r: float, segs_per_corner: int = 8) -> list[tuple[float, float]]:
    """CCW 2D rounded rectangle perimeter points centered at (0, 0)."""
    r = min(r, hw * 0.48, hd * 0.48)
    corners = [
        (hw - r, -hd + r, -math.pi / 2, 0.0),
        (hw - r,  hd - r, 0.0, math.pi / 2),
        (-hw + r, hd - r, math.pi / 2, math.pi),
        (-hw + r, -hd + r, math.pi, 3 * math.pi / 2),
    ]
    pts: list[tuple[float, float]] = []
    for cx, cy, a0, a1 in corners:
        for i in range(segs_per_corner):
            a = a0 + (a1 - a0) * (i / segs_per_corner)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def _finish_obj(name: str, bm: bmesh.types.BMesh, col: bpy.types.Collection, mat: bpy.types.Material | list[bpy.types.Material], smooth: bool = True) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    if isinstance(mat, list):
        for m in mat:
            obj.data.materials.append(m)
    else:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def _add_box(bm: bmesh.types.BMesh, center: Vector, size: tuple[float, float, float], rot_mat: Matrix | None = None, mat_idx: int = 0, bevel_w: float = 0.0) -> None:
    sx, sy, sz = size
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=verts)
    if bevel_w > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        ret_b = bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
        seed_verts = ret_b["verts"]
        seen = set(seed_verts)
        stack = list(seed_verts)
        while stack:
            cur = stack.pop()
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov not in seen:
                    seen.add(ov)
                    stack.append(ov)
        verts = list(seen)
    if rot_mat is not None:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot_mat.to_3x3(), verts=verts)
    bmesh.ops.translate(bm, vec=center, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx


def _add_tube_along_points(bm: bmesh.types.BMesh, pts: list[Vector], rx: float, ry: float, segs: int = 12, mat_idx: int = 0, closed_ends: bool = True) -> None:
    """Sweep an elliptical/rectangular cross-section smoothly along a 3D polyline."""
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        up_ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        bx = t.cross(up_ref).normalized()
        by = bx.cross(t).normalized()
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            v = bm.verts.new(p + bx * (math.cos(a) * rx) + by * (math.sin(a) * ry))
            ring.append(v)
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
    if closed_ends and len(rings) >= 2:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_idx
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_idx


def _build_lower_basin(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Rounded-corner caramel pebbled leather lower suitcase tray + interior fabric rim + brass rim + feet."""
    # 1. Outer leather basin shell + recessed inner cavity
    bm = bmesh.new()
    outer_2d = _rounded_rect_pts(HALF_W, HALF_D, CORNER_R, segs_per_corner=8)
    inner_2d = _rounded_rect_pts(INNER_HALF_W, INNER_HALF_D, 0.24, segs_per_corner=8)
    n = len(outer_2d)

    # Vertical profile rings for crisp softly beveled suitcase exterior & interior cavity:
    # mat 0: leather_caramel, mat 1: lid_fabric (upper inner lining), mat 2: brass_polished (rim bead)
    # Rings along cross-section loop:
    # bottom-flat-inset -> bottom-bevel -> lower-wall -> upper-wall -> outer-rim-bevel -> top-lip-outer -> top-lip-inner -> inner-wall -> inner-floor
    profile = [
        (outer_2d, BASE_Z0,       0.985, 0),
        (outer_2d, BASE_Z0 + 0.07, 1.000, 0),
        (outer_2d, BASE_Z1 - 0.06, 1.000, 0),
        (outer_2d, BASE_Z1,       0.992, 2),  # brass top mating rim outer edge
        (inner_2d, BASE_Z1,       1.004, 2),  # brass top mating rim inner edge
        (inner_2d, BASE_Z1 - 0.05, 1.000, 1), # inner striped fabric lining band
        (inner_2d, INNER_FLOOR_Z, 1.000, 1),  # down to interior basin floor
    ]

    rings = []
    for pts2d, z, scl, _ in profile:
        ring = [bm.verts.new((x * scl, y * scl, z)) for (x, y) in pts2d]
        rings.append(ring)

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        mat_idx = profile[k + 1][3] if k >= 2 else 0
        if k == 2:
            mat_idx = 0
        elif k == 3:
            mat_idx = 2  # brass lip
        elif k == 4:
            mat_idx = 2
        elif k >= 5:
            mat_idx = 1  # interior striped fabric
        for i in range(n):
            inext = (i + 1) % n
            f = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            f.material_index = mat_idx

    # Cap bottom exterior & inner floor
    fb = bm.faces.new(list(reversed(rings[0])))
    fb.material_index = 0
    fi = bm.faces.new(rings[-1])
    fi.material_index = 1

    # Add UV projection for interior fabric lining faces
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for loop in f.loops:
            co = loop.vert.co
            loop[uv_layer].uv = ((co.x + co.y) * 0.45, co.z * 0.45)

    _finish_obj("Suitcase_Lower_Basin", bm, col, [mats["leather_caramel"], mats["lid_fabric"], mats["brass_polished"]], smooth=True)

    # 2. Piped dark-leather perimeter trim beads + cream saddle-stitch lines around lower basin
    bm_trim = bmesh.new()
    for z_pip, rad in [(BASE_Z0 + 0.09, 0.038), (BASE_Z1 - 0.075, 0.036)]:
        pts3 = [Vector((x * 1.004, y * 1.004, z_pip)) for (x, y) in outer_2d]
        pts3.append(pts3[0])
        _add_tube_along_points(bm_trim, pts3, rad, rad, segs=8, mat_idx=0, closed_ends=False)

    # Delicate saddle-stitch dashes just below top piping and above bottom piping on front & side walls
    for z_st in (BASE_Z0 + 0.17, BASE_Z1 - 0.16):
        # Front face stitches
        for x in [v * 0.16 for v in range(-29, 30)]:
            _add_box(bm_trim, Vector((x, -HALF_D - 0.008, z_st)), (0.075, 0.016, 0.016), mat_idx=1)
        # Left & right side stitches
        for side in (-1.0, 1.0):
            for y in [v * 0.16 for v in range(-17, 18)]:
                _add_box(bm_trim, Vector((side * (HALF_W + 0.008), y, z_st)), (0.016, 0.075, 0.016), mat_idx=1)

    _finish_obj("Suitcase_Lower_Trim_Stitch", bm_trim, col, [mats["leather_strap"], mats["stitch_cream"]], smooth=True)

    # 3. Four solid brass protective feet underneath the lower suitcase
    bm_feet = bmesh.new()
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            ret = bmesh.ops.create_cone(
                bm_feet, cap_ends=True, cap_tris=False, segments=16,
                radius1=0.22, radius2=0.17, depth=0.09,
            )
            bmesh.ops.translate(bm_feet, vec=(sx * (HALF_W - 0.72), sy * (HALF_D - 0.62), 0.045), verts=ret["verts"])
    _finish_obj("Suitcase_Brass_Feet", bm_feet, col, mats["brass_aged"], smooth=True)


def _add_brass_corner_protector(bm: bmesh.types.BMesh, corner_center: Vector, sx: float, sy: float, sz: float, radius: float = 0.48, height: float = 0.46) -> None:
    """Wrap a gleaming riveted brass corner guard cleanly onto a rounded suitcase corner."""
    # Quarter-cylinder shell slightly proud of leather corner + top/bottom triangular cap + 3 brass rivets!
    segs = 8
    a0 = math.atan2(sy, sx) - math.pi / 4.0
    a1 = a0 + math.pi / 2.0
    r_in = CORNER_R + 0.006
    r_out = CORNER_R + 0.036

    # Build arc wrap from corner_center (the center of the corner rounding arc)
    z0 = corner_center.z if sz > 0 else corner_center.z - height
    z1 = corner_center.z + height if sz > 0 else corner_center.z
    # Curved wrap
    ring_bo, ring_to, ring_bi, ring_ti = [], [], [], []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        ring_bo.append(bm.verts.new((corner_center.x + ca * r_out, corner_center.y + sa * r_out, z0)))
        ring_to.append(bm.verts.new((corner_center.x + ca * r_out, corner_center.y + sa * r_out, z1)))
        ring_bi.append(bm.verts.new((corner_center.x + ca * r_in,  corner_center.y + sa * r_in,  z0)))
        ring_ti.append(bm.verts.new((corner_center.x + ca * r_in,  corner_center.y + sa * r_in,  z1)))
    for i in range(segs):
        bm.faces.new((ring_bo[i], ring_bo[i + 1], ring_to[i + 1], ring_to[i]))
        bm.faces.new((ring_ti[i], ring_ti[i + 1], ring_bi[i + 1], ring_bi[i]))
        bm.faces.new((ring_to[i], ring_to[i + 1], ring_ti[i + 1], ring_ti[i]))
        bm.faces.new((ring_bi[i], ring_bi[i + 1], ring_bo[i + 1], ring_bo[i]))
    bm.faces.new((ring_bi[0], ring_bo[0], ring_to[0], ring_ti[0]))
    bm.faces.new((ring_bo[-1], ring_bi[-1], ring_ti[-1], ring_to[-1]))

    # Side extension wings + dome rivets
    for side_ang, off_z in [(a0 + 0.14, 0.28), (a1 - 0.14, 0.28), ((a0 + a1) * 0.5, 0.72)]:
        rz = z0 + height * off_z
        rc = Vector((corner_center.x + math.cos(side_ang) * (r_out + 0.012), corner_center.y + math.sin(side_ang) * (r_out + 0.012), rz))
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.032)
        bmesh.ops.translate(bm, vec=rc, verts=ret["verts"])


def _build_lower_hardware_and_straps(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Brass corner protectors, twin stitched leather belting straps + buckles, front flip-latches, and arched leather handle."""
    # 1. Brass Corner Protectors (all 4 bottom corners & 4 upper lip corners of lower basin)
    bm_brass = bmesh.new()
    cx_off = HALF_W - CORNER_R
    cy_off = HALF_D - CORNER_R
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # Bottom corner protector
            _add_brass_corner_protector(bm_brass, Vector((sx * cx_off, sy * cy_off, BASE_Z0 + 0.03)), sx, sy, +1.0, height=0.44)
            # Top corner protector
            _add_brass_corner_protector(bm_brass, Vector((sx * cx_off, sy * cy_off, BASE_Z1 - 0.02)), sx, sy, -1.0, height=0.36)

    # 2. Twin Front Brass Flip-Latches (at X = -3.72 and +3.72, Y = -HALF_D)
    for lx in (-3.72, +3.72):
        # Backplate escutcheon
        _add_box(bm_brass, Vector((lx, -HALF_D - 0.025, BASE_Z1 - 0.24)), (0.52, 0.055, 0.50), bevel_w=0.015)
        # Raised hinged drawbolt tongue
        _add_box(bm_brass, Vector((lx, -HALF_D - 0.068, BASE_Z1 - 0.14)), (0.30, 0.065, 0.34), bevel_w=0.015)
        # Top clasp hook lip reaching over the suitcase seam
        _add_box(bm_brass, Vector((lx, -HALF_D - 0.045, BASE_Z1 + 0.01)), (0.28, 0.10, 0.065), bevel_w=0.012)
        # Keyhole boss button
        ret = bmesh.ops.create_cone(bm_brass, cap_ends=True, cap_tris=False, segments=14, radius1=0.075, radius2=0.065, depth=0.045)
        bmesh.ops.rotate(bm_brass, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=ret["verts"])
        bmesh.ops.translate(bm_brass, vec=(lx, -HALF_D - 0.075, BASE_Z1 - 0.36), verts=ret["verts"])
        # 4 corner rivets on escutcheon
        for rx in (-0.19, 0.19):
            for rz in (-0.18, 0.18):
                rv = bmesh.ops.create_icosphere(bm_brass, subdivisions=1, radius=0.024)
                bmesh.ops.translate(bm_brass, vec=(lx + rx, -HALF_D - 0.056, BASE_Z1 - 0.24 + rz), verts=rv["verts"])

    # 3. Sculptural Stitched Front Leather Carry Handle + Brass D-Ring Anchor Plates!
    bm_handle = bmesh.new()
    # Twin riveted brass anchor brackets on front face at X = -1.00, +1.00, Z = 0.94 (generous clearance from flanking stickers!)
    for hx in (-1.00, +1.00):
        # Brass mounting plate
        _add_box(bm_brass, Vector((hx, -HALF_D - 0.024, 0.94)), (0.32, 0.048, 0.32), bevel_w=0.012)
        # Brass saddle arch loop holding handle
        _add_box(bm_brass, Vector((hx, -HALF_D - 0.09, 0.94)), (0.14, 0.14, 0.22), bevel_w=0.02)
        # 4 rivets per bracket
        for rx in (-0.10, 0.10):
            for rz in (-0.10, 0.10):
                rv = bmesh.ops.create_icosphere(bm_brass, subdivisions=1, radius=0.023)
                bmesh.ops.translate(bm_brass, vec=(hx + rx, -HALF_D - 0.052, 0.94 + rz), verts=rv["verts"])

    # Sculptural arched leather grip curving smoothly out to Y = -HALF_D - 0.64
    h_pts = []
    n_h = 22
    for i in range(n_h + 1):
        t = i / n_h
        ang = math.pi * (1.0 - t)
        x = 1.00 * math.cos(ang)
        s = math.sin(ang)
        y = -HALF_D - 0.09 - 0.55 * (s ** 0.62)
        z = 0.94 + 0.04 * s
        h_pts.append(Vector((x, y, z)))
    _add_tube_along_points(bm_handle, h_pts, rx=0.092, ry=0.130, segs=14, mat_idx=0, closed_ends=True)

    # Cream stitch accents along the top of the leather carry handle
    for i in range(2, n_h - 1):
        p = h_pts[i] + Vector((0, 0, 0.108))
        _add_box(bm_handle, p, (0.06, 0.024, 0.02), mat_idx=1)

    _finish_obj("Suitcase_Leather_Handle", bm_handle, col, [mats["leather_strap"], mats["stitch_cream"]], smooth=True)

    # 4. Twin Vertical Stitched Leather Belting Straps with Brass Roller Buckles!
    bm_straps = bmesh.new()
    for bx in (-2.74, +2.74):
        # Front vertical strap from bottom bevel up to lip (stopping cleanly at brass lip so interior stays open)
        _add_box(bm_straps, Vector((bx, -HALF_D - 0.026, 0.93)), (0.36, 0.052, 1.66), bevel_w=0.012, mat_idx=0)
        # Bottom underside wrap
        _add_box(bm_straps, Vector((bx, 0.0, BASE_Z0 - 0.022)), (0.36, HALF_D * 1.98, 0.048), bevel_w=0.010, mat_idx=0)
        # Rear vertical strap on lower basin back
        _add_box(bm_straps, Vector((bx, +HALF_D + 0.026, 0.93)), (0.36, 0.052, 1.66), bevel_w=0.012, mat_idx=0)
        # Leather keeper loop just below front buckle
        _add_box(bm_straps, Vector((bx, -HALF_D - 0.048, 0.62)), (0.42, 0.075, 0.13), bevel_w=0.012, mat_idx=0)
        # Cream twin stitch lines running down front strap
        for sx in (-0.12, +0.12):
            for sz in [0.20 + k * 0.12 for k in range(13)]:
                _add_box(bm_straps, Vector((bx + sx, -HALF_D - 0.055, sz)), (0.016, 0.014, 0.058), mat_idx=1)

        # Gleaming Brass Roller Buckle centered on front strap at Z = 0.94!
        # Rectangular hollow frame built from 4 bars + tongue prong
        bz = 0.94
        by = -HALF_D - 0.068
        _add_box(bm_brass, Vector((bx - 0.20, by, bz)), (0.055, 0.065, 0.34), bevel_w=0.01)
        _add_box(bm_brass, Vector((bx + 0.20, by, bz)), (0.055, 0.065, 0.34), bevel_w=0.01)
        _add_box(bm_brass, Vector((bx, by, bz + 0.15)), (0.45, 0.065, 0.055), bevel_w=0.01)
        _add_box(bm_brass, Vector((bx, by, bz - 0.15)), (0.45, 0.065, 0.055), bevel_w=0.01)
        # Center prong
        _add_box(bm_brass, Vector((bx, by - 0.015, bz + 0.02)), (0.038, 0.045, 0.24), bevel_w=0.008)

        # Matching leather straps running UP the exterior back of the open vertical lid & over the top edge!
        p_back_mid = lid_point(bx, LID_H * 0.50, -LID_DEPTH - 0.025)
        rot_lid = lid_basis_matrix(Vector((0, 0, 0)))
        _add_box(bm_straps, p_back_mid, (0.36, LID_H * 0.98, 0.052), rot_mat=rot_lid, bevel_w=0.012, mat_idx=0)
        p_top_mid = lid_point(bx, LID_H + 0.022, -LID_DEPTH * 0.50)
        _add_box(bm_straps, p_top_mid, (0.36, 0.052, LID_DEPTH * 0.96), rot_mat=rot_lid, bevel_w=0.012, mat_idx=0)

    _finish_obj("Suitcase_Leather_Straps", bm_straps, col, [mats["leather_strap"], mats["stitch_cream"]], smooth=True)
    _finish_obj("Suitcase_Brass_Hardware", bm_brass, col, mats["brass_polished"], smooth=True)


def _build_raised_vertical_lid(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Raised vertical open suitcase lid tilted back 8 deg, cream-sage striped lining, painted sunset sky arch, brass hinges & folding stay-arms!"""
    # Build lid shell in local coordinates:
    # local X in [-HALF_W, +HALF_W], local Y = u in [0, LID_H], local Z = d_fwd in [-LID_DEPTH, 0]
    # Then transform cleanly to world via lid_basis_matrix(Vector((0, HINGE_Y, HINGE_Z)))!
    bm = bmesh.new()
    # Rounded rectangle in (x, u) plane centered at (0, LID_H/2)
    outer_xu = _rounded_rect_pts(HALF_W, LID_H * 0.5, CORNER_R, segs_per_corner=8)
    inner_xu = _rounded_rect_pts(INNER_HALF_W, LID_H * 0.5 - WALL_T, 0.24, segs_per_corner=8)
    outer_xu = [(x, y + LID_H * 0.5) for (x, y) in outer_xu]
    inner_xu = [(x, y + LID_H * 0.5) for (x, y) in inner_xu]
    n = len(outer_xu)

    # Profile along local Z = d_fwd (from back leather shell -LID_DEPTH to front brass rim 0.0, then recessed into -LID_RECESS):
    # mat 0: leather_caramel, mat 1: lid_fabric, mat 2: brass_polished
    prof = [
        (outer_xu, -LID_DEPTH,        0.985, 0),
        (outer_xu, -LID_DEPTH + 0.08, 1.000, 0),
        (outer_xu, -0.06,             1.000, 0),
        (outer_xu,  0.00,             0.994, 2),  # brass front lip
        (inner_xu,  0.00,             1.004, 2),  # brass inner lip
        (inner_xu, -0.05,             1.000, 1),  # striped lining side walls
        (inner_xu, -LID_RECESS,       1.000, 1),  # recessed back lining plane
    ]

    # Map scaled around lid center (0, LID_H/2)
    rings = []
    cy_mid = LID_H * 0.5
    for pts2, z_loc, scl, _ in prof:
        ring = []
        for x, u in pts2:
            xs = x * scl
            us = cy_mid + (u - cy_mid) * scl
            ring.append(bm.verts.new(lid_point(xs, us, z_loc)))
        rings.append(ring)

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if k <= 2:
            m_idx = 0
        elif k in (3, 4):
            m_idx = 2
        else:
            m_idx = 1
        for i in range(n):
            inext = (i + 1) % n
            f = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            f.material_index = m_idx

    # Back exterior leather cap & inner recessed fabric back wall
    fb = bm.faces.new(list(reversed(rings[0])))
    fb.material_index = 0
    fi = bm.faces.new(rings[-1])
    fi.material_index = 1

    # Crisp planar UVs for the vintage cream-and-sage vertical striped lid fabric!
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for loop in f.loops:
            p = loop.vert.co
            loop[uv_layer].uv = (p.x * 0.52, p.z * 0.52)

    _finish_obj("Suitcase_Upper_Lid", bm, col, [mats["leather_caramel"], mats["lid_fabric"], mats["brass_polished"]], smooth=True)

    # 2. Lid piped dark-leather trim & upper brass corner protectors + rear knuckle hinges + mating lid latch catches
    bm_ltrim = bmesh.new()
    for d_loc in (-LID_DEPTH + 0.08, -0.07):
        pts3 = [lid_point(x * 1.004, cy_mid + (u - cy_mid) * 1.004, d_loc) for (x, u) in outer_xu]
        pts3.append(pts3[0])
        _add_tube_along_points(bm_ltrim, pts3, 0.036, 0.036, segs=8, mat_idx=0, closed_ends=False)
    _finish_obj("Suitcase_Lid_Trim", bm_ltrim, col, mats["leather_strap"], smooth=True)

    # Upper lid brass hardware (4 upper corner protectors, 3 rear knuckle hinges, 2 top inner latch tongues)
    bm_lb = bmesh.new()
    rot_lid = lid_basis_matrix(Vector((0, 0, 0)))

    # Top-left & top-right brass corner guards wrapping the open lid's upper silhouette!
    for sx in (-1.0, 1.0):
        # Corner block curving around top outer lid corner
        p_c = lid_point(sx * (HALF_W - 0.18), LID_H - 0.18, -LID_DEPTH * 0.50)
        _add_box(bm_lb, p_c, (0.46, 0.46, LID_DEPTH + 0.05), rot_mat=rot_lid, bevel_w=0.06)
        # Brass rivets on front rim edge of corner guard
        for off_x, off_u in [(-0.14 * sx, -0.04), (-0.04 * sx, -0.14)]:
            rv = bmesh.ops.create_icosphere(bm_lb, subdivisions=1, radius=0.028)
            bmesh.ops.translate(bm_lb, vec=lid_point(sx * (HALF_W - 0.06) + off_x, LID_H - 0.06 + off_u, 0.02), verts=rv["verts"])

    # 3 heavy-duty rear brass knuckle hinges along back seam (X = -3.45, 0.0, +3.45)
    for hx in (-3.45, 0.0, +3.45):
        # Hinge barrel cylinder along X
        ret = bmesh.ops.create_cone(bm_lb, cap_ends=True, cap_tris=False, segments=14, radius1=0.09, radius2=0.09, depth=0.62)
        bmesh.ops.rotate(bm_lb, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=ret["verts"])
        bmesh.ops.translate(bm_lb, vec=(hx, HALF_D + 0.05, BASE_Z1), verts=ret["verts"])
        # Lower leaf plate
        _add_box(bm_lb, Vector((hx, HALF_D + 0.03, BASE_Z1 - 0.22)), (0.56, 0.05, 0.36), bevel_w=0.01)
        # Upper leaf plate on lid back
        _add_box(bm_lb, lid_point(hx, 0.22, -0.04), (0.56, 0.36, 0.06), rot_mat=rot_lid, bevel_w=0.01)

    # Twin mating brass latch catches at the very top inner lip of the open lid (mirroring lower front latches!)
    for lx in (-3.72, +3.72):
        _add_box(bm_lb, lid_point(lx, LID_H - 0.08, -0.04), (0.34, 0.22, 0.14), rot_mat=rot_lid, bevel_w=0.015)

    # Twin Gleaming Brass Folding Stay-Arms (left X = -4.96 & right X = +4.96 interior rims!)
    for sx in (-1.0, 1.0):
        x_arm = sx * (INNER_HALF_W - 0.07)
        p_low = Vector((x_arm, +0.95, BASE_Z1 - 0.22))      # lower anchor on basin interior side wall
        p_mid = Vector((x_arm, +2.38, BASE_Z1 + 1.24))      # articulated central knee rivet pivot
        p_top = lid_point(x_arm, 2.55, -0.22)               # upper anchor on vertical lid interior side wall

        # Wall anchor brackets
        _add_box(bm_lb, p_low + Vector((sx * 0.04, 0, 0)), (0.07, 0.26, 0.20), bevel_w=0.012)
        _add_box(bm_lb, p_top + Vector((sx * 0.04, 0, 0)), (0.07, 0.24, 0.24), rot_mat=rot_lid, bevel_w=0.012)

        # Lower articulated brass bar (p_low -> p_mid)
        for p0, p1, dx_off in [(p_low, p_mid, -sx * 0.022), (p_mid, p_top, -sx * 0.052)]:
            vec = p1 - p0
            length = vec.length
            mid = (p0 + p1) * 0.5 + Vector((dx_off, 0, 0))
            dir_n = vec.normalized()
            rot_q = Vector((0, 1, 0)).rotation_difference(dir_n).to_matrix().to_4x4()
            _add_box(bm_lb, mid, (0.036, length + 0.12, 0.105), rot_mat=rot_q, bevel_w=0.008)

        # Gleaming pivot rivet pins at p_low, p_mid, p_top
        for pp in (p_low, p_mid, p_top):
            ret = bmesh.ops.create_cone(bm_lb, cap_ends=True, cap_tris=False, segments=14, radius1=0.068, radius2=0.068, depth=0.12)
            bmesh.ops.rotate(bm_lb, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=ret["verts"])
            bmesh.ops.translate(bm_lb, vec=pp + Vector((-sx * 0.035, 0, 0)), verts=ret["verts"])

    _finish_obj("Lid_Brass_Stays_And_Hinges", bm_lb, col, mats["brass_polished"], smooth=True)

    # 3. Recessed Painted Sunset Mediterranean Sky Arch inside upper lid interior + thin brass arch frame!
    bm_sky = bmesh.new()
    # Curved top arch spanning x in [-4.74, +4.74], u from 2.45 up to arched crown u = 6.04!
    n_arch = 36
    x_span = INNER_HALF_W - 0.30  # 4.76
    u_bot = 2.50
    u_spring = 4.65
    u_crown = LID_H - WALL_T - 0.16  # ~6.05
    d_sky = -LID_RECESS + 0.04

    sky_top_pts = []
    sky_bot_pts = []
    for i in range(n_arch + 1):
        t = i / n_arch
        x = -x_span + 2.0 * x_span * t
        # Smooth flattened elliptical arch across upper lid
        xn = (x / x_span)
        u_top = u_spring + (u_crown - u_spring) * math.sqrt(max(0.0, 1.0 - xn * xn * 0.92))
        sky_bot_pts.append((x, u_bot))
        sky_top_pts.append((x, u_top))

    uv_sky = bm_sky.loops.layers.uv.verify()
    v_bot = [bm_sky.verts.new(lid_point(x, u, d_sky)) for (x, u) in sky_bot_pts]
    v_top = [bm_sky.verts.new(lid_point(x, u, d_sky)) for (x, u) in sky_top_pts]
    for i in range(n_arch):
        f = bm_sky.faces.new((v_bot[i], v_bot[i + 1], v_top[i + 1], v_top[i]))
        f.material_index = 0
        u0 = i / n_arch
        u1 = (i + 1) / n_arch
        v0 = 0.0
        v1 = (sky_top_pts[i][1] - u_bot) / (u_crown - u_bot)
        v1n = (sky_top_pts[i + 1][1] - u_bot) / (u_crown - u_bot)
        f.loops[0][uv_sky].uv = (u0, v0)
        f.loops[1][uv_sky].uv = (u1, v0)
        f.loops[2][uv_sky].uv = (u1, v1n)
        f.loops[3][uv_sky].uv = (u0, v1)

    _finish_obj("Lid_Painted_Sky_Arch", bm_sky, col, mats["painted_sky"], smooth=True)

    # Delicate brass arch trim molding framing the recessed sunset sky arch
    bm_arch_trim = bmesh.new()
    arch_3d = [lid_point(x, u, d_sky + 0.025) for (x, u) in sky_top_pts]
    _add_tube_along_points(bm_arch_trim, arch_3d, rx=0.045, ry=0.045, segs=10, mat_idx=0, closed_ends=True)
    _finish_obj("Lid_Sky_Arch_BrassTrim", bm_arch_trim, col, mats["brass_polished"], smooth=True)


def _create_sticker_patch(
    name: str,
    center: Vector,
    u_axis: Vector,
    v_axis: Vector,
    width: float,
    height: float,
    tilt_deg: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Create a crisp slightly-thickened UV-mapped vintage paper luggage sticker cleanly proud of the leather shell."""
    bm = bmesh.new()
    rad = math.radians(tilt_deg)
    c, s = math.cos(rad), math.sin(rad)
    ur = u_axis * c + v_axis * s
    vr = -u_axis * s + v_axis * c
    normal = ur.cross(vr).normalized()

    hw, hh = width * 0.5, height * 0.5
    thick = 0.012
    # Front face slightly curved/proud with tiny paper thickness
    p_front = [
        center - ur * hw - vr * hh + normal * thick,
        center + ur * hw - vr * hh + normal * thick,
        center + ur * hw + vr * hh + normal * thick,
        center - ur * hw + vr * hh + normal * thick,
    ]
    p_back = [p - normal * thick for p in p_front]

    vf = [bm.verts.new(p) for p in p_front]
    vb = [bm.verts.new(p) for p in p_back]

    f_front = bm.faces.new((vf[0], vf[1], vf[2], vf[3]))
    bm.faces.new((vb[3], vb[2], vb[1], vb[0]))
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((vb[i], vb[inext], vf[inext], vf[i]))

    uv = bm.loops.layers.uv.verify()
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv_pt in zip(f_front.loops, uvs):
        loop[uv].uv = uv_pt

    _finish_obj(name, bm, col, mat, smooth=False)


def _build_luggage_stickers(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Mount 5+ colorful PIL retro travel luggage stickers cleanly onto front, left & right leather panels."""
    # Front face (Y = -HALF_D, normal points -Y, so u_axis = +X, v_axis = +Z -> u x v = -Y!)
    # Check: (1,0,0) x (0,0,1) = (0,-1,0) = -Y! Correct!
    u_front = Vector((1.0, 0.0, 0.0))
    v_front = Vector((0.0, 0.0, 1.0))
    y_front = -HALF_D - 0.008

    # 1. Front-left: AMALFI (cleanly centered between left corner & left strap at X = -3.96, below left flip-latch!)
    _create_sticker_patch("Sticker_Front_Amalfi", Vector((-3.96, y_front, 0.72)), u_front, v_front, 1.14, 0.85, -6.5, mats["sticker_amalfi"], col)

    # 2. Front-left-center: CAPRI · ITALIA (generous leather margin between left strap X=-2.74 and handle bracket X=-1.00!)
    _create_sticker_patch("Sticker_Front_Capri", Vector((-1.88, y_front, 0.94)), u_front, v_front, 0.90, 0.68, +6.5, mats["sticker_capri"], col)

    # 3. Front-right-center: 地中海假期 (ZERO overlap with right handle bracket X=+1.00 or right strap X=+2.74!)
    _create_sticker_patch("Sticker_Front_MedCN", Vector((+1.88, y_front, 0.92)), u_front, v_front, 0.92, 0.70, -5.5, mats["sticker_cn"], col)

    # 4. Front-right: HOTEL SOLE (cleanly centered between right strap X=+2.74 and right corner, below right flip-latch)
    _create_sticker_patch("Sticker_Front_HotelSole", Vector((+3.96, y_front, 0.72)), u_front, v_front, 1.14, 0.85, +6.5, mats["sticker_sole"], col)

    # Left side panel (X = -HALF_W, normal points -X: u_axis = (0, -1, 0), v_axis = (0, 0, 1) -> u x v = (-1, 0, 0) = -X!)
    # Check: viewer looking at left side from -X sees +Y on left and -Y on right -> u_axis = (0, -1, 0) goes left-to-right! YES!
    u_left = Vector((0.0, -1.0, 0.0))
    v_left = Vector((0.0, 0.0, 1.0))
    x_left = -HALF_W - 0.008

    # 5. Left side hero sticker: POSTA AEREA + secondary HOTEL SOLE
    _create_sticker_patch("Sticker_Left_PostaAerea", Vector((x_left, -1.15, 0.96)), u_left, v_left, 1.48, 0.92, +6.0, mats["sticker_posta"], col)
    _create_sticker_patch("Sticker_Left_MedCN", Vector((x_left, +1.05, 0.86)), u_left, v_left, 1.18, 0.88, -9.0, mats["sticker_cn"], col)

    # Right side panel (X = +HALF_W, normal points +X: u_axis = (0, +1, 0), v_axis = (0, 0, 1) -> u x v = (+1, 0, 0) = +X!)
    # Check: viewer looking at right side from +X sees -Y on left and +Y on right -> u_axis = (0, +1, 0) goes left-to-right! YES!
    u_right = Vector((0.0, 1.0, 0.0))
    v_right = Vector((0.0, 0.0, 1.0))
    x_right = +HALF_W + 0.008

    # Right side stickers (shining in `alt` front-right 3/4 camera!)
    _create_sticker_patch("Sticker_Right_Amalfi", Vector((x_right, -1.10, 0.96)), u_right, v_right, 1.32, 0.98, -7.0, mats["sticker_amalfi"], col)
    _create_sticker_patch("Sticker_Right_PostaAerea", Vector((x_right, +1.05, 0.88)), u_right, v_right, 1.42, 0.88, +8.0, mats["sticker_posta"], col)

    # Upper lid exterior side panels (subtle travel stamp on left/right lid outer wall)
    _create_sticker_patch(
        "Sticker_LidLeft_Capri",
        lid_point(-HALF_W - 0.008, 3.60, -LID_DEPTH * 0.50),
        -LID_FWD, LID_UP, 0.66, 0.86, 5.0, mats["sticker_capri"], col,
    )
    _create_sticker_patch(
        "Sticker_LidRight_Sole",
        lid_point(+HALF_W + 0.008, 3.60, -LID_DEPTH * 0.50),
        LID_FWD, LID_UP, 0.66, 0.86, -6.0, mats["sticker_sole"], col,
    )


def build_suitcase_shell(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    _build_lower_basin(col, mats)
    _build_lower_hardware_and_straps(col, mats)
    _build_raised_vertical_lid(col, mats)
    _build_luggage_stickers(col, mats)
