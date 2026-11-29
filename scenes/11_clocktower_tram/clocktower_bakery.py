"""Hero #1: Red-Brick Illuminated Clocktower & Hero #2: Arched Bakery Cafe with Autumn Ivy."""

import math
import random
import bmesh
import bpy
from mathutils import Vector, Matrix

from cobble_base import SIDEWALK_Z, make_mesh_obj, add_box, add_beveled_box


def add_cylinder(bm, center, radius, height, segs=16, rot_x=0.0, rot_y=0.0, rot_z=0.0, r_top=None):
    rt = radius if r_top is None else r_top
    mat = (Matrix.Translation(center)
           @ Matrix.Rotation(rot_z, 4, "Z")
           @ Matrix.Rotation(rot_y, 4, "Y")
           @ Matrix.Rotation(rot_x, 4, "X"))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=radius, radius2=rt, depth=height, matrix=mat)


def add_uv_quad(name, center, normal, width, height, mat, col, up_hint=Vector((0, 0, 1)), smooth=False):
    """Create a properly UV-mapped front-facing quad (never mirrored from viewer outside)."""
    n = Vector(normal).normalized()
    up = Vector(up_hint).normalized()
    right = up.cross(n).normalized()
    up_ortho = n.cross(right).normalized()

    c = Vector(center)
    hw, hh = width * 0.5, height * 0.5
    p_bl = c - right * hw - up_ortho * hh
    p_br = c + right * hw - up_ortho * hh
    p_tr = c + right * hw + up_ortho * hh
    p_tl = c - right * hw + up_ortho * hh

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v0 = bm.verts.new(p_bl)
    v1 = bm.verts.new(p_br)
    v2 = bm.verts.new(p_tr)
    v3 = bm.verts.new(p_tl)
    f = bm.faces.new([v0, v1, v2, v3])
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    return make_mesh_obj(name, bm, mat, col, smooth=smooth)


def add_uv_disc(name, center, normal, radius, mat, col, segs=48):
    """Create a front-facing UV-mapped circular disc for clock faces."""
    n = Vector(normal).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(n).normalized()
    up_o = n.cross(right).normalized()
    c = Vector(center)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vc = bm.verts.new(c)
    ring = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        p = c + right * (radius * ca) + up_o * (radius * sa)
        ring.append((bm.verts.new(p), 0.5 + 0.5 * ca, 0.5 + 0.5 * sa))

    for i in range(segs):
        v_a, ua, va = ring[i]
        v_b, ub, vb = ring[(i + 1) % segs]
        f = bm.faces.new([vc, v_a, v_b])
        f.loops[0][uv_layer].uv = (0.5, 0.5)
        f.loops[1][uv_layer].uv = (ua, va)
        f.loops[2][uv_layer].uv = (ub, vb)
    return make_mesh_obj(name, bm, mat, col, smooth=False)


def _add_arch_ring(bm, center, normal, r_in, r_out, depth, segs=18, start_ang=0.0, end_ang=math.pi):
    """Add an extruded semicircular/full stone arch ring around center in plane perpendicular to normal."""
    n = Vector(normal).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(n).normalized()
    up_o = n.cross(right).normalized()
    c = Vector(center)
    hd = depth * 0.5

    pts_f_in, pts_f_out = [], []
    pts_b_in, pts_b_out = [], []
    for i in range(segs + 1):
        ang = start_ang + (end_ang - start_ang) * (i / segs)
        ca, sa = math.cos(ang), math.sin(ang)
        dir_v = right * ca + up_o * sa
        pts_f_in.append(bm.verts.new(c + dir_v * r_in + n * hd))
        pts_f_out.append(bm.verts.new(c + dir_v * r_out + n * hd))
        pts_b_in.append(bm.verts.new(c + dir_v * r_in - n * hd))
        pts_b_out.append(bm.verts.new(c + dir_v * r_out - n * hd))

    for i in range(segs):
        bm.faces.new([pts_f_in[i], pts_f_out[i], pts_f_out[i + 1], pts_f_in[i + 1]])
        bm.faces.new([pts_b_out[i], pts_b_in[i], pts_b_in[i + 1], pts_b_out[i + 1]])
        bm.faces.new([pts_f_out[i], pts_b_out[i], pts_b_out[i + 1], pts_f_out[i + 1]])
        bm.faces.new([pts_b_in[i], pts_f_in[i], pts_f_in[i + 1], pts_b_in[i + 1]])
    if abs((end_ang - start_ang) - 2.0 * math.pi) > 1e-3:
        bm.faces.new([pts_b_in[0], pts_b_out[0], pts_f_out[0], pts_f_in[0]])
        bm.faces.new([pts_f_in[-1], pts_f_out[-1], pts_b_out[-1], pts_b_in[-1]])


def _add_arched_wall_panel(bm, center, normal, wall_w, wall_h, thickness,
                           open_w, open_bot, open_spring_h, segs=16):
    """Build a genuine solid wall panel with an actual arched cutout (for real open bakery windows!)."""
    n = Vector(normal).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(n).normalized()
    up_o = n.cross(right).normalized()
    c = Vector(center)  # bottom-center of wall panel
    ht = thickness * 0.5
    hw = wall_w * 0.5
    ohw = open_w * 0.5
    arch_r = ohw

    def quad_3d(u0, z0, u1, z1):
        # Extruded solid quad slab along normal [-ht, +ht]
        p0 = c + right * u0 + up_o * z0
        p1 = c + right * u1 + up_o * z0
        p2 = c + right * u1 + up_o * z1
        p3 = c + right * u0 + up_o * z1
        vf = [bm.verts.new(p + n * ht) for p in (p0, p1, p2, p3)]
        vb = [bm.verts.new(p - n * ht) for p in (p0, p1, p2, p3)]
        bm.faces.new(vf)
        bm.faces.new(list(reversed(vb)))
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([vf[k], vb[k], vb[kn], vf[kn]])

    # Sill strip below opening
    if open_bot > 0.005:
        quad_3d(-hw, 0.0, hw, open_bot)
    # Left & right piers from open_bot up to wall_h
    quad_3d(-hw, open_bot, -ohw, wall_h)
    quad_3d(ohw, open_bot, hw, wall_h)
    # Spandrel above the arch from open_spring_h + arch_r to wall_h, plus curved arch spandrel wedges
    arch_top = open_spring_h + arch_r
    if wall_h > arch_top + 0.005:
        quad_3d(-ohw, arch_top, ohw, wall_h)

    # Curved spandrel segments connecting arch curve to horizontal top line z = arch_top
    for i in range(segs):
        a0 = math.pi * (i / segs)
        a1 = math.pi * ((i + 1) / segs)
        u0, z0 = math.cos(a0) * arch_r, open_spring_h + math.sin(a0) * arch_r
        u1, z1 = math.cos(a1) * arch_r, open_spring_h + math.sin(a1) * arch_r
        # Note a0 goes from 0 (+ohw) to pi (-ohw); order CCW looking from +n
        pts = [
            c + right * u1 + up_o * z1,
            c + right * u0 + up_o * z0,
            c + right * u0 + up_o * arch_top,
            c + right * u1 + up_o * arch_top,
        ]
        vf = [bm.verts.new(p + n * ht) for p in pts]
        vb = [bm.verts.new(p - n * ht) for p in pts]
        try:
            bm.faces.new(vf)
            bm.faces.new(list(reversed(vb)))
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([vf[k], vb[k], vb[kn], vf[kn]])
        except ValueError:
            pass


def _add_arched_glass_pane(bm, center, normal, width, z_bot, spring_h, segs=16):
    """Create thin flat arched glass polygon inside an opening."""
    n = Vector(normal).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(n).normalized()
    c = Vector(center)
    hw = width * 0.5
    pts = [c - right * hw + up * z_bot, c + right * hw + up * z_bot]
    for i in range(segs + 1):
        ang = math.pi * (i / segs)
        pts.append(c + right * (math.cos(ang) * hw) + up * (spring_h + math.sin(ang) * hw))
    verts = [bm.verts.new(p) for p in pts]
    bm.faces.new(verts)


def _add_clock_hands_3d(bm_dark, bm_brass, center, normal, radius):
    """Sculpt physical 3D clock hands showing 17:40 (hour ~170 deg CW, minute 240 deg CW)."""
    n = Vector(normal).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(n).normalized()
    c = Vector(center) + n * 0.032

    def make_hand(ang_deg, length, tail, width, z_off):
        rad = math.radians(ang_deg)
        d = right * math.sin(rad) + up * math.cos(rad)
        perp = right * math.cos(rad) - up * math.sin(rad)
        base_c = c + n * z_off
        # Tapered Victorian spade/lancet hand polygon extruded in depth
        poly_2d = [
            -d * tail - perp * (width * 0.45),
            -d * tail + perp * (width * 0.45),
            d * (length * 0.72) + perp * (width * 0.60),
            d * (length * 0.80) + perp * (width * 1.15),
            d * length,
            d * (length * 0.80) - perp * (width * 1.15),
            d * (length * 0.72) - perp * (width * 0.60),
        ]
        vf = [bm_dark.verts.new(base_c + p + n * 0.014) for p in poly_2d]
        vb = [bm_dark.verts.new(base_c + p - n * 0.008) for p in poly_2d]
        bm_dark.faces.new(vf)
        bm_dark.faces.new(list(reversed(vb)))
        m = len(poly_2d)
        for k in range(m):
            kn = (k + 1) % m
            bm_dark.faces.new([vf[k], vb[k], vb[kn], vf[kn]])
        # Thin gleaming brass spine highlight along hand center
        sp = [
            -d * (tail * 0.5) - perp * (width * 0.16),
            -d * (tail * 0.5) + perp * (width * 0.16),
            d * (length * 0.78) + perp * (width * 0.14),
            d * (length * 0.78) - perp * (width * 0.16),
        ]
        vs = [bm_brass.verts.new(base_c + p + n * 0.017) for p in sp]
        bm_brass.faces.new(vs)

    # 17:40 -> Hour hand at 5 + 40/60 = 5.667 hrs (170 deg CW from 12); Minute at 40m (240 deg CW)
    make_hand(170.0, radius * 0.56, radius * 0.14, radius * 0.055, 0.000)
    make_hand(240.0, radius * 0.82, radius * 0.18, radius * 0.042, 0.022)

    # Central sculpted brass hub cap
    rot_mat = Matrix((right, up, n)).transposed().to_4x4()
    hub_mat = Matrix.Translation(c + n * 0.032) @ rot_mat
    bmesh.ops.create_cone(bm_brass, cap_ends=True, cap_tris=False, segments=18,
                          radius1=radius * 0.085, radius2=radius * 0.045, depth=0.05, matrix=hub_mat)


def build_clocktower(mats, parent_col):
    col = bpy.data.collections.new("02_Clocktower")
    parent_col.children.link(col)

    tx, ty = 3.00, 3.00
    w = 3.40
    hw = w * 0.5
    z0 = SIDEWALK_Z

    bm_brick = bmesh.new()
    bm_stone = bmesh.new()
    bm_stone_dk = bmesh.new()
    bm_copper = bmesh.new()
    bm_slate = bmesh.new()
    bm_brass = bmesh.new()
    bm_hand = bmesh.new()
    bm_iron = bmesh.new()
    bm_oak = bmesh.new()
    bm_glow = bmesh.new()
    bm_bell = bmesh.new()

    # 1. Stepped Rusticated Limestone Plinth (Z = 0.16 .. 1.62)
    add_beveled_box(bm_stone_dk, (tx, ty, z0 + 0.20), (w + 0.36, w + 0.36, 0.40), bevel=0.02)
    add_beveled_box(bm_stone, (tx, ty, z0 + 0.88), (w + 0.20, w + 0.20, 0.98), bevel=0.02)
    # Chamfered drip water-table molding (Z = 1.54 .. 1.68)
    add_beveled_box(bm_stone, (tx, ty, 1.62), (w + 0.28, w + 0.28, 0.15), bevel=0.03)

    # 2. Main Weathered Red-Brick Tower Shaft (Z = 1.62 .. 8.30)
    add_box(bm_brick, (tx, ty, 4.96), (w, w, 6.68))

    # 3. Crisp Alternating Long-and-Short Cream-Limestone Corner Quoins (Z = 1.72 .. 8.05)
    z_q = 1.74
    idx_q = 0
    while z_q < 8.00:
        qh = 0.24
        long_x = (idx_q % 2 == 0)
        qx = 0.42 if long_x else 0.24
        qy = 0.24 if long_x else 0.42
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx = tx + sx * (hw + 0.045 - qx * 0.5)
                cy = ty + sy * (hw + 0.045 - qy * 0.5)
                add_beveled_box(bm_stone, (cx, cy, z_q + qh * 0.5), (qx, qy, qh - 0.02), bevel=0.012)
        z_q += qh
        idx_q += 1

    # 4. Horizontal Limestone Stringcourses & Corbel Tables (Z = 3.55, 5.75, 8.28)
    for zs, pad, sh in [(3.55, 0.20, 0.14), (5.75, 0.24, 0.16)]:
        add_beveled_box(bm_stone, (tx, ty, zs), (w + pad, w + pad, sh), bevel=0.018)
        # Small dentil corbel blocks beneath stringcourse
        for side in (-1, 1):
            for k in range(-6, 7):
                add_box(bm_stone, (tx + k * 0.24, ty + side * (hw + 0.06), zs - 0.11), (0.09, 0.11, 0.10))
                add_box(bm_stone, (tx + side * (hw + 0.06), ty + k * 0.24, zs - 0.11), (0.11, 0.09, 0.10))

    # Grand projecting upper clock-stage cornice & machicolated corbel table (Z = 8.08 .. 8.44)
    add_beveled_box(bm_stone, (tx, ty, 8.20), (w + 0.34, w + 0.34, 0.16), bevel=0.02)
    add_beveled_box(bm_stone, (tx, ty, 8.36), (w + 0.50, w + 0.50, 0.18), bevel=0.025)
    for side in (-1, 1):
        for k in range(-7, 8):
            add_beveled_box(bm_stone_dk, (tx + k * 0.22, ty + side * (hw + 0.10), 8.04), (0.09, 0.18, 0.18), bevel=0.01)
            add_beveled_box(bm_stone_dk, (tx + side * (hw + 0.10), ty + k * 0.22, 8.04), (0.18, 0.09, 0.18), bevel=0.01)
    # Stone parapet coping wall framing the belfry deck
    for side in (-1, 1):
        add_beveled_box(bm_stone, (tx, ty + side * (hw + 0.10), 8.58), (w + 0.28, 0.18, 0.28), bevel=0.015)
        add_beveled_box(bm_stone, (tx + side * (hw + 0.10), ty, 8.58), (0.18, w + 0.28, 0.28), bevel=0.015)

    # 5. Front (-Y) Romanesque Arched Portal Doorway & Stone Steps (cleanly proud of plinth!)
    py = ty - hw - 0.18   # Plinth front face sits at ty - hw - 0.18 (1.12); portal projects gracefully in front!
    # 2 granite/limestone threshold steps
    add_beveled_box(bm_stone_dk, (tx, py - 0.36, z0 + 0.06), (1.96, 0.44, 0.12), bevel=0.015)
    add_beveled_box(bm_stone, (tx, py - 0.18, z0 + 0.16), (1.68, 0.30, 0.12), bevel=0.015)
    # Deep projecting arched Romanesque stone portal surround
    portal_spring = 1.98
    portal_r = 0.60
    for px_s in (-1, 1):
        add_beveled_box(bm_stone, (tx + px_s * 0.72, py - 0.08, 1.18), (0.26, 0.36, 1.72), bevel=0.015)
        add_beveled_box(bm_stone, (tx + px_s * 0.89, py - 0.02, 1.18), (0.16, 0.24, 1.72), bevel=0.012)
        add_beveled_box(bm_stone, (tx + px_s * 0.72, py - 0.10, portal_spring), (0.32, 0.40, 0.11), bevel=0.015)
    _add_arch_ring(bm_stone, (tx, py - 0.10, portal_spring), (0, -1, 0), portal_r, portal_r + 0.24, 0.34, segs=22)
    _add_arch_ring(bm_stone_dk, (tx, py - 0.04, portal_spring), (0, -1, 0), portal_r + 0.22, portal_r + 0.36, 0.24, segs=22)
    # Carved keystone & tympanum header
    add_beveled_box(bm_stone, (tx, py - 0.18, portal_spring + portal_r + 0.18), (0.22, 0.30, 0.32), bevel=0.015)
    # Heavy recessed double oak doors cleanly in front of plinth face (zero limestone clipping!)
    door_y = py - 0.04
    add_box(bm_oak, (tx, door_y, 1.18), (1.24, 0.08, 1.66))
    _add_arched_glass_pane(bm_oak, (tx, door_y - 0.04, 0.0), (0, -1, 0), 1.22, 0.36, portal_spring, segs=18)
    # Warm arched leaded-glass fanlight transom window above the oak double doors!
    _add_arched_glass_pane(bm_glow, (tx, door_y - 0.052, 0.0), (0, -1, 0), 1.06, portal_spring + 0.02, portal_spring + 0.02, segs=18)
    add_box(bm_iron, (tx, door_y - 0.056, portal_spring + 0.02), (1.14, 0.03, 0.045))
    # Vertical oak door plank molding, wrought-iron strap hinges & brass ring handles
    add_box(bm_iron, (tx, door_y - 0.052, 1.18), (0.04, 0.03, 1.66))
    for zh in (0.68, 1.28, 1.82):
        for sx in (-1, 1):
            add_box(bm_iron, (tx + sx * 0.34, door_y - 0.058, zh), (0.48, 0.024, 0.045))
    for sx in (-1, 1):
        add_cylinder(bm_brass, (tx + sx * 0.14, door_y - 0.082, 1.18), 0.048, 0.022, segs=14, rot_x=math.pi / 2)
    # Twin warm brass wall-mounted sconce lanterns flanking portal
    for sx in (-1, 1):
        lx, ly, lz = tx + sx * 1.14, py - 0.14, 2.22
        add_box(bm_iron, (lx, py + 0.02, lz - 0.05), (0.06, 0.34, 0.06))
        add_cylinder(bm_iron, (lx, ly, lz - 0.16), 0.08, 0.06, segs=6, r_top=0.11)
        add_cylinder(bm_glow, (lx, ly, lz), 0.085, 0.24, segs=6, r_top=0.105)
        add_cylinder(bm_iron, (lx, ly, lz + 0.17), 0.13, 0.12, segs=6, r_top=0.02)

    # 6. Gothic/Romanesque Lancet Windows on Free Faces (-Y upper, +X, +Y)
    def add_lancet_pair(face_c, normal, z_bot, height, sep_u=0.46):
        n = Vector(normal).normalized()
        up = Vector((0, 0, 1))
        right = up.cross(n).normalized()
        fc = Vector(face_c)
        # Shared stone sill & drip cornice
        sill_mat = Matrix.Translation(fc + up * (z_bot - 0.06) + n * 0.08) @ Matrix((right, n, up)).transposed().to_4x4()
        bmesh.ops.create_cube(bm_stone, size=1.0, matrix=sill_mat @ Matrix.Diagonal((sep_u * 2 + 0.68, 0.22, 0.12, 1.0)))
        for du in (-sep_u, sep_u):
            wc = fc + right * du
            win_w = 0.42
            spring_z = z_bot + height - win_w * 0.5
            # Limestone jambs + arch surround
            for su in (-1, 1):
                jm = Matrix.Translation(wc + right * (su * (win_w * 0.5 + 0.055)) + up * ((z_bot + spring_z) * 0.5) + n * 0.05)
                jm = jm @ Matrix((right, n, up)).transposed().to_4x4()
                bmesh.ops.create_cube(bm_stone, size=1.0, matrix=jm @ Matrix.Diagonal((0.11, 0.14, spring_z - z_bot, 1.0)))
            _add_arch_ring(bm_stone, wc + up * spring_z + n * 0.05, n, win_w * 0.5, win_w * 0.5 + 0.11, 0.14, segs=14)
            # Warm glowing amber leaded glass
            _add_arched_glass_pane(bm_glow, wc + n * 0.02, n, win_w, z_bot, spring_z, segs=14)
            # Dark iron mullion crossbars
            for mz in (z_bot + 0.45, z_bot + 0.90, spring_z):
                mm = Matrix.Translation(wc + up * mz + n * 0.035) @ Matrix((right, n, up)).transposed().to_4x4()
                bmesh.ops.create_cube(bm_iron, size=1.0, matrix=mm @ Matrix.Diagonal((win_w, 0.025, 0.025, 1.0)))
            vm = Matrix.Translation(wc + up * ((z_bot + spring_z + 0.12) * 0.5) + n * 0.035) @ Matrix((right, n, up)).transposed().to_4x4()
            bmesh.ops.create_cube(bm_iron, size=1.0, matrix=vm @ Matrix.Diagonal((0.025, 0.025, spring_z - z_bot + 0.16, 1.0)))

    # Front (-Y) upper paired lancets above doorway (Z = 3.85 .. 5.38)
    add_lancet_pair((tx, ty - hw, 0.0), (0, -1, 0), 3.88, 1.48, sep_u=0.48)
    # Right (+X) lower & upper paired lancets for rich 'alt' view!
    add_lancet_pair((tx + hw, ty, 0.0), (1, 0, 0), 1.95, 1.32, sep_u=0.48)
    add_lancet_pair((tx + hw, ty, 0.0), (1, 0, 0), 3.88, 1.48, sep_u=0.48)
    # Back (+Y) upper paired lancets
    add_lancet_pair((tx, ty + hw, 0.0), (0, 1, 0), 3.88, 1.48, sep_u=0.48)

    # 7. FOUR Illuminated Golden Clock Faces (Z = 7.02, radius = 0.92m -> completely above bakery roof 5.88m!)
    clock_z = 7.02
    clock_r = 0.90
    faces_spec = [
        ("ClockDial_Front", (tx, ty - hw - 0.05, clock_z), (0, -1, 0)),
        ("ClockDial_Left",  (tx - hw - 0.05, ty, clock_z), (-1, 0, 0)),
        ("ClockDial_Right", (tx + hw + 0.05, ty, clock_z), (1, 0, 0)),
        ("ClockDial_Back",  (tx, ty + hw + 0.05, clock_z), (0, 1, 0)),
    ]
    for cname, cpos, cnorm in faces_spec:
        n = Vector(cnorm)
        # Multi-stepped carved cream-limestone outer surround ring
        _add_arch_ring(bm_stone, cpos, cnorm, clock_r + 0.02, clock_r + 0.17, 0.18,
                       segs=36, start_ang=0.0, end_ang=2.0 * math.pi)
        _add_arch_ring(bm_stone_dk, Vector(cpos) + n * 0.05, cnorm, clock_r + 0.01, clock_r + 0.08, 0.10,
                       segs=36, start_ang=0.0, end_ang=2.0 * math.pi)
        # Gilded brass inner bezel frame
        _add_arch_ring(bm_brass, Vector(cpos) + n * 0.04, cnorm, clock_r - 0.03, clock_r + 0.02, 0.08,
                       segs=36, start_ang=0.0, end_ang=2.0 * math.pi)
        # Glowing backlit PIL Roman-numeral dial
        add_uv_disc(cname, Vector(cpos) + n * 0.02, cnorm, clock_r, mats["clock_dial"], col, segs=48)
        # Physical 3D dark-bronze + gilded brass clock hands at 17:40!
        _add_clock_hands_3d(bm_hand, bm_brass, Vector(cpos) + n * 0.02, cnorm, clock_r)

    # 8. Four Gothic Corner Pinnacles / Turrets on Tower Parapet (Prague Old Town Hall silhouette!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = tx + sx * (hw - 0.16)
            py_t = ty + sy * (hw - 0.16)
            add_cylinder(bm_stone, (px, py_t, 8.76), 0.28, 0.64, segs=8)
            add_cylinder(bm_stone, (px, py_t, 9.10), 0.32, 0.08, segs=8)
            add_cylinder(bm_slate, (px, py_t, 9.52), 0.31, 0.78, segs=8, r_top=0.02)
            add_cylinder(bm_brass, (px, py_t, 9.96), 0.025, 0.24, segs=8, r_top=0.006)
            bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.05,
                                       matrix=Matrix.Translation((px, py_t, 9.93)))

    # 9. Tall Open Octagonal Belfry Gallery (Z = 8.42 .. 9.86) with Clearly Visible Hanging Bronze Bell!
    belfry_r = 1.22
    # Octagonal stone base plinth inside parapet
    add_cylinder(bm_stone, (tx, ty, 8.58), belfry_r + 0.06, 0.34, segs=8, rot_z=math.pi / 8)
    # 8 slender arched stone belfry columns (taller so bell is prominently visible above parapet!)
    for i in range(8):
        ang = (2.0 * math.pi * i / 8.0) + math.pi / 8.0
        cx = tx + math.cos(ang) * (belfry_r - 0.08)
        cy = ty + math.sin(ang) * (belfry_r - 0.08)
        add_cylinder(bm_stone, (cx, cy, 9.26), 0.105, 1.12, segs=10)
        add_cylinder(bm_stone, (cx, cy, 9.78), 0.15, 0.09, segs=10)
        # Arched stone spandrel connecting adjacent belfry columns
        ang_n = (2.0 * math.pi * ((i + 1) % 8) / 8.0) + math.pi / 8.0
        ang_m = 0.5 * (ang + ang_n)
        mx = tx + math.cos(ang_m) * (belfry_r - 0.14)
        my = ty + math.sin(ang_m) * (belfry_r - 0.14)
        _add_arch_ring(bm_stone, (mx, my, 9.48), (math.cos(ang_m), math.sin(ang_m), 0.0),
                       0.32, 0.44, 0.16, segs=10, start_ang=0.0, end_ang=math.pi)
    # Upper octagonal limestone entablature cornice supporting the steep copper spire
    add_cylinder(bm_stone, (tx, ty, 9.90), belfry_r + 0.14, 0.18, segs=8, rot_z=math.pi / 8)

    # Dark oak bell timber beam & Sculpted Cast-Bronze Church Bell hanging prominently at Z = 8.95..9.58!
    add_box(bm_oak, (tx, ty, 9.66), (1.82, 0.15, 0.15))
    bell_z = 8.96
    add_cylinder(bm_bell, (tx, ty, bell_z + 0.08), 0.44, 0.14, segs=28, r_top=0.31)
    add_cylinder(bm_bell, (tx, ty, bell_z + 0.27), 0.31, 0.25, segs=28, r_top=0.23)
    add_cylinder(bm_bell, (tx, ty, bell_z + 0.46), 0.23, 0.15, segs=28, r_top=0.15)
    add_cylinder(bm_bell, (tx, ty, bell_z + 0.58), 0.15, 0.09, segs=18, r_top=0.08)
    # Bell clapper
    add_cylinder(bm_brass, (tx, ty, bell_z + 0.04), 0.028, 0.42, segs=10)
    bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.082,
                               matrix=Matrix.Translation((tx, ty, bell_z - 0.05)))

    # 10. Dramatic Tall Steep Patinated Verdigris-Copper Octagonal Spire Roof (Z = 9.95 .. 12.25)
    add_cylinder(bm_copper, (tx, ty, 10.22), belfry_r + 0.26, 0.54, segs=8, rot_z=math.pi / 8, r_top=0.92)
    add_cylinder(bm_copper, (tx, ty, 11.36), 0.92, 1.82, segs=8, rot_z=math.pi / 8, r_top=0.042)
    # 8 raised standing-seam copper ribs along spire ridges
    for i in range(8):
        ang = (2.0 * math.pi * i / 8.0) + math.pi / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        p0 = Vector((tx + ca * 0.93, ty + sa * 0.93, 10.48))
        p1 = Vector((tx + ca * 0.045, ty + sa * 0.045, 12.27))
        mid = (p0 + p1) * 0.5
        dv = p1 - p0
        rot_q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_copper, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.032, radius2=0.014, depth=dv.length,
                              matrix=Matrix.Translation(mid) @ rot_q)

    # 4 Miniature Copper Gabled Dormer Louver Windows around spire skirt (slatted dark louvers + warm peek!)
    for ang_deg in (0, 90, 180, 270):
        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        dx = tx + ca * 0.95
        dy = ty + sa * 0.95
        add_box(bm_copper, (dx, dy, 10.42), (0.34, 0.34, 0.44), rot_z=rad)
        add_cylinder(bm_copper, (dx, dy, 10.76), 0.27, 0.30, segs=4, rot_z=rad + math.pi / 4, r_top=0.02)
        add_box(bm_glow, (tx + ca * 1.12, ty + sa * 1.12, 10.40), (0.03, 0.18, 0.24), rot_z=rad)
        # Authentic horizontal dark louver slats across dormer opening
        for lz in (-0.08, -0.02, 0.04, 0.10):
            add_box(bm_iron, (tx + ca * 1.14, ty + sa * 1.14, 10.40 + lz), (0.03, 0.20, 0.022), rot_z=rad)

    # Gilded Brass Finial Orb, Needle & Star Weathervane (Z = 12.28 .. 12.92)
    bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.115, matrix=Matrix.Translation((tx, ty, 12.32)))
    add_cylinder(bm_brass, (tx, ty, 12.60), 0.025, 0.62, segs=10, r_top=0.008)
    add_box(bm_brass, (tx, ty, 12.66), (0.48, 0.026, 0.06))
    add_box(bm_brass, (tx, ty, 12.66), (0.026, 0.48, 0.06))
    bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.065, matrix=Matrix.Translation((tx, ty, 12.92)))

    make_mesh_obj("Clocktower_RedBrick", bm_brick, mats["red_brick"], col)
    make_mesh_obj("Clocktower_Limestone", bm_stone, mats["limestone"], col)
    make_mesh_obj("Clocktower_LimestoneDark", bm_stone_dk, mats["limestone_dark"], col)
    make_mesh_obj("Clocktower_CopperSpire", bm_copper, mats["verdigris_copper"], col)
    make_mesh_obj("Clocktower_SlateCaps", bm_slate, mats["dark_slate"], col)
    make_mesh_obj("Clocktower_Brass", bm_brass, mats["brass"], col, smooth=True)
    make_mesh_obj("Clocktower_HandsDark", bm_hand, mats["clock_hand_dark"], col)
    make_mesh_obj("Clocktower_Ironwork", bm_iron, mats["cast_iron"], col)
    make_mesh_obj("Clocktower_OakDoor", bm_oak, mats["mahogany"], col)
    make_mesh_obj("Clocktower_WarmGlass", bm_glow, mats["warm_glass_glow"], col)
    make_mesh_obj("Clocktower_BronzeBell", bm_bell, mats["bronze_bell"], col, smooth=True)
    return col


def _build_striped_awning(bm_burg, bm_cream, bm_iron, origin, normal, width, proj, drop, z_top, stripes=11):
    """Build a scalloped burgundy-and-cream striped canvas cafe awning with iron brackets."""
    n = Vector(normal).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(n).normalized()
    c = Vector(origin) + up * z_top
    sw = width / stripes

    for i in range(stripes):
        bm = bm_burg if (i % 2 == 0) else bm_cream
        u0 = -width * 0.5 + i * sw
        u1 = u0 + sw
        # Sloped canopy panel (slightly convex bow in middle for realistic cloth tension!)
        segs_p = 5
        for s in range(segs_p):
            t0, t1 = s / segs_p, (s + 1) / segs_p
            p00 = c + right * u0 + n * (proj * t0) - up * (drop * (t0 ** 1.15))
            p10 = c + right * u1 + n * (proj * t0) - up * (drop * (t0 ** 1.15))
            p11 = c + right * u1 + n * (proj * t1) - up * (drop * (t1 ** 1.15))
            p01 = c + right * u0 + n * (proj * t1) - up * (drop * (t1 ** 1.15))
            thick = Vector((0, 0, -0.022))
            vf = [bm.verts.new(p) for p in (p00, p10, p11, p01)]
            vb = [bm.verts.new(p + thick) for p in (p00, p10, p11, p01)]
            bm.faces.new(vf)
            bm.faces.new(list(reversed(vb)))
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([vf[k], vb[k], vb[kn], vf[kn]])

        # Scalloped hanging valance flap along front edge
        v_top = c + n * proj - up * drop
        val_h = 0.17
        # Semi-circular scallop tongue per stripe
        u_mid = (u0 + u1) * 0.5
        sc_pts = [
            v_top + right * u0,
            v_top + right * u1,
            v_top + right * u1 - up * (val_h * 0.55),
            v_top + right * (u_mid + sw * 0.28) - up * (val_h * 0.92),
            v_top + right * u_mid - up * val_h,
            v_top + right * (u_mid - sw * 0.28) - up * (val_h * 0.92),
            v_top + right * u0 - up * (val_h * 0.55),
        ]
        vf = [bm.verts.new(p) for p in sc_pts]
        vb = [bm.verts.new(p - n * 0.018) for p in sc_pts]
        bm.faces.new(vf)
        bm.faces.new(list(reversed(vb)))
        m = len(sc_pts)
        for k in range(m):
            kn = (k + 1) % m
            bm.faces.new([vf[k], vb[k], vb[kn], vf[kn]])

    # Wrought-iron side & center support arms
    for su in (-0.46, 0.0, 0.46):
        u_arm = su * width
        p_wall = c + right * u_arm - up * (drop + 0.42)
        p_tip = c + right * u_arm + n * (proj * 0.92) - up * (drop * 0.94)
        dv = p_tip - p_wall
        mid = (p_wall + p_tip) * 0.5
        rot_q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_iron, cap_ends=True, cap_tris=False, segments=8,
                              radius1=0.016, radius2=0.014, depth=dv.length,
                              matrix=Matrix.Translation(mid) @ rot_q)


def build_bakery_cafe(mats, parent_col):
    col = bpy.data.collections.new("03_Bakery_Cafe")
    parent_col.children.link(col)

    # Footprint: X in [-1.35, 1.38], Y in [0.65, 4.35], Z0 = 0.16
    x0, x1 = -1.35, 1.38
    y0, y1 = 0.65, 4.35
    xc = (x0 + x1) * 0.5
    yc = (y0 + y1) * 0.5
    bw = x1 - x0   # 2.73m
    bd = y1 - y0   # 3.70m
    z0 = SIDEWALK_Z

    bm_stucco = bmesh.new()
    bm_int_w = bmesh.new()
    bm_trim = bmesh.new()
    bm_em = bmesh.new()
    bm_stone = bmesh.new()
    bm_roof = bmesh.new()
    bm_copper = bmesh.new()
    bm_glass = bmesh.new()
    bm_glow = bmesh.new()
    bm_oak = bmesh.new()
    bm_mahog = bmesh.new()
    bm_brass = bmesh.new()
    bm_iron = bmesh.new()
    bm_burg = bmesh.new()
    bm_cream = bmesh.new()
    bm_bread = bmesh.new()
    bm_crois = bmesh.new()
    bm_porc = bmesh.new()
    bm_brick = bmesh.new()
    bm_ger = bmesh.new()
    bm_ivy_e = bmesh.new()

    # 1. Ground Floor Open Hollow Bakery Shell (Z = 0.16 .. 3.05)
    gf_h = 2.89
    wall_t = 0.18
    # Interior warm oak floor + ceiling slab
    add_box(bm_oak, (xc, yc, z0 + 0.04), (bw - 0.12, bd - 0.12, 0.08))
    add_box(bm_int_w, (xc, yc, z0 + gf_h - 0.04), (bw - 0.08, bd - 0.08, 0.08))
    # Back (+Y) and Right (+X, joining clocktower) interior walls
    add_box(bm_int_w, (xc, y1 - 0.10, z0 + gf_h * 0.5), (bw - 0.10, 0.18, gf_h))
    add_box(bm_int_w, (x1 - 0.10, yc, z0 + gf_h * 0.5), (0.18, bd - 0.10, gf_h))
    # Exterior cream plaster skin on back (+Y)
    add_box(bm_stucco, (xc, y1 - 0.02, z0 + gf_h * 0.5), (bw, 0.08, gf_h))

    # Front (-Y at y0=0.65) Storefront Wall in Emerald Heritage Timber with TWO real arched openings!
    # Left bay X in [-1.35, 0.30] (width 1.65m): wide arched pastry display window (open_w = 1.24m)
    _add_arched_wall_panel(bm_em, (-0.525, y0 + 0.08, z0), (0, -1, 0), 1.65, gf_h, wall_t,
                           open_w=1.22, open_bot=0.64, open_spring_h=1.78, segs=18)
    # Right bay X in [0.30, 1.38] (width 1.08m): arched glazed cafe doorway (open_w = 0.78m)
    _add_arched_wall_panel(bm_em, (0.84, y0 + 0.08, z0), (0, -1, 0), 1.08, gf_h, wall_t,
                           open_w=0.76, open_bot=0.04, open_spring_h=1.96, segs=16)

    # Front display window sill, arched trim, mullions & crystal-clear glass
    add_beveled_box(bm_stone, (-0.525, y0 - 0.03, z0 + 0.62), (1.36, 0.24, 0.08), bevel=0.012)
    _add_arch_ring(bm_mahog, (-0.525, y0 - 0.01, z0 + 1.78), (0, -1, 0), 0.59, 0.65, 0.14, segs=18)
    _add_arched_glass_pane(bm_glass, (-0.525, y0 + 0.06, z0), (0, -1, 0), 1.22, 0.64, 1.78, segs=18)
    # Slim window muntin bars (keep center open so golden bread glows clearly!)
    add_box(bm_mahog, (-0.525, y0 + 0.04, z0 + 1.78), (1.22, 0.03, 0.035))
    add_box(bm_mahog, (-0.525, y0 + 0.04, z0 + 1.21), (0.03, 0.03, 1.14))

    # Cafe glazed oak entrance door (slightly recessed inside right bay!)
    add_beveled_box(bm_stone, (0.84, y0 - 0.06, z0 + 0.03), (0.94, 0.22, 0.06), bevel=0.01)
    _add_arch_ring(bm_mahog, (0.84, y0 - 0.01, z0 + 1.96), (0, -1, 0), 0.36, 0.42, 0.14, segs=16)
    # Door frame + lower wood kick panel + upper clear glass + brass push-bar
    add_box(bm_mahog, (0.84, y0 + 0.12, z0 + 0.42), (0.74, 0.05, 0.78))
    add_box(bm_mahog, (0.49, y0 + 0.12, z0 + 1.38), (0.06, 0.05, 1.20))
    add_box(bm_mahog, (1.19, y0 + 0.12, z0 + 1.38), (0.06, 0.05, 1.20))
    add_box(bm_mahog, (0.84, y0 + 0.12, z0 + 1.96), (0.74, 0.05, 0.05))
    _add_arched_glass_pane(bm_glass, (0.84, y0 + 0.13, z0), (0, -1, 0), 0.70, 0.80, 1.96, segs=16)
    add_cylinder(bm_brass, (0.84, y0 + 0.08, z0 + 1.02), 0.014, 0.56, segs=10, rot_y=math.pi / 2)
    add_box(bm_brass, (0.84, y0 + 0.09, z0 + 0.11), (0.68, 0.015, 0.14))

    # Decorative fluted emerald storefront pilasters on front (-Y)
    for px in (x0 + 0.06, 0.30, x1 - 0.06):
        add_beveled_box(bm_em, (px, y0 - 0.03, z0 + gf_h * 0.5), (0.14, 0.10, gf_h), bevel=0.012)
        add_beveled_box(bm_stone, (px, y0 - 0.04, z0 + 0.16), (0.18, 0.14, 0.32), bevel=0.012)

    # Left (-X at x0=-1.35) Tram-Facing Storefront Wall with TWO real arched display windows!
    for wy in (1.58, 3.42):
        _add_arched_wall_panel(bm_em, (x0 + 0.08, wy, z0), (-1, 0, 0), 1.85, gf_h, wall_t,
                               open_w=1.14, open_bot=0.64, open_spring_h=1.78, segs=16)
        add_beveled_box(bm_stone, (x0 - 0.03, wy, z0 + 0.62), (0.24, 1.28, 0.08), bevel=0.012)
        _add_arch_ring(bm_mahog, (x0 - 0.01, wy, z0 + 1.78), (-1, 0, 0), 0.55, 0.61, 0.14, segs=16)
        _add_arched_glass_pane(bm_glass, (x0 + 0.06, wy, z0), (-1, 0, 0), 1.14, 0.64, 1.78, segs=16)
        add_box(bm_mahog, (x0 + 0.04, wy, z0 + 1.78), (0.03, 1.14, 0.035))
        add_box(bm_mahog, (x0 + 0.04, wy, z0 + 1.21), (0.03, 0.03, 1.14))

    # 2. RICH ILLUMINATED BAKERY INTERIOR (visible crystal-clear through front & tram-side arches!)
    # Front-left window stepped oak bakery display rack (X in [-1.10, 0.15], Y in [0.88, 1.48])
    add_box(bm_oak, (-0.50, 1.16, z0 + 0.42), (1.18, 0.56, 0.84))
    add_box(bm_oak, (-0.50, 1.26, z0 + 0.96), (1.12, 0.36, 0.06))
    add_box(bm_oak, (-0.50, 1.38, z0 + 1.22), (1.10, 0.28, 0.05))
    # Tram-side window long wooden pastry showcase counter (X in [-1.14, -0.62], Y in [1.10, 3.85])
    add_box(bm_oak, (-0.88, 2.55, z0 + 0.45), (0.46, 2.65, 0.90))
    add_box(bm_oak, (-0.80, 2.55, z0 + 1.05), (0.30, 2.50, 0.05))
    # Back espresso bar counter (X in [-0.25, 1.15], Y in [3.25, 3.95])
    add_box(bm_mahog, (0.45, 3.55, z0 + 0.48), (1.35, 0.58, 0.96))
    # Vintage Brass Italian Espresso Machine on back counter!
    add_beveled_box(bm_brass, (0.35, 3.55, z0 + 1.16), (0.62, 0.36, 0.38), bevel=0.025)
    add_cylinder(bm_brass, (0.35, 3.55, z0 + 1.42), 0.14, 0.18, segs=16, r_top=0.09)
    bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.05, matrix=Matrix.Translation((0.35, 3.55, z0 + 1.54)))
    for gx in (0.20, 0.50):
        add_cylinder(bm_iron, (gx, 3.35, z0 + 1.14), 0.045, 0.09, segs=10)
    # Back wall wooden bread shelves & ceramic cups/jars
    for sz in (1.55, 1.98, 2.38):
        add_box(bm_oak, (0.35, 4.02, z0 + sz), (1.75, 0.24, 0.045))
        for k in range(-4, 5):
            if (k + int(sz * 10)) % 2 == 0:
                add_cylinder(bm_porc, (0.35 + k * 0.18, 4.00, z0 + sz + 0.09), 0.045, 0.12, segs=10)
            else:
                add_cylinder(bm_bread, (0.35 + k * 0.18, 4.00, z0 + sz + 0.07), 0.075, 0.09, segs=10, r_top=0.055)

    # Golden Baguettes, Sourdough Boules & Flaky Croissants stacked right inside both display windows!
    # Front display window pastries
    for k in range(5):
        bx = -0.96 + k * 0.22
        # Baguettes leaning in wooden basket
        add_cylinder(bm_bread, (bx, 1.34, z0 + 1.42), 0.036, 0.42, segs=10, rot_x=0.22, rot_y=0.08 * (k - 2))
        # Golden curved croissants on middle shelf
        add_cylinder(bm_crois, (bx, 1.22, z0 + 1.03), 0.045, 0.13, segs=10, rot_y=math.pi / 2, rot_z=0.3)
        # Round crusty sourdough boules on lower showcase
        bmesh.ops.create_icosphere(bm_bread, subdivisions=2, radius=0.085,
                                   matrix=Matrix.Translation((bx, 1.05, z0 + 0.90)) @ Matrix.Diagonal((1.1, 1.0, 0.65, 1.0)))
    # Tram-side window pastries
    for k in range(8):
        by = 1.25 + k * 0.34
        bmesh.ops.create_icosphere(bm_bread, subdivisions=2, radius=0.085,
                                   matrix=Matrix.Translation((-0.94, by, z0 + 0.96)) @ Matrix.Diagonal((1.0, 1.15, 0.68, 1.0)))
        add_cylinder(bm_crois, (-0.82, by, z0 + 1.12), 0.042, 0.14, segs=10, rot_x=math.pi / 2, rot_z=0.25)

    # 2 Glowing Brass-and-Opal Interior Chandeliers hanging from ceiling
    for chx, chy in [(-0.42, 1.85), (0.32, 2.85)]:
        add_cylinder(bm_brass, (chx, chy, z0 + 2.62), 0.014, 0.46, segs=8)
        add_cylinder(bm_brass, (chx, chy, z0 + 2.38), 0.22, 0.05, segs=16, r_top=0.08)
        bmesh.ops.create_icosphere(bm_glow, subdivisions=2, radius=0.14,
                                   matrix=Matrix.Translation((chx, chy, z0 + 2.28)))

    # 3. Crisp Gold-on-Emerald Fascia Signboard (`BOULANGERIE · 时光烘焙咖啡`) + Gooseneck Lamps
    sign_z = z0 + gf_h - 0.02
    add_beveled_box(bm_mahog, (xc, y0 - 0.04, sign_z), (bw + 0.06, 0.12, 0.58), bevel=0.015)
    add_beveled_box(bm_brass, (xc, y0 - 0.08, sign_z + 0.29), (bw + 0.10, 0.08, 0.04), bevel=0.008)
    add_beveled_box(bm_brass, (xc, y0 - 0.08, sign_z - 0.29), (bw + 0.10, 0.08, 0.04), bevel=0.008)
    add_uv_quad("Bakery_Fascia_Sign", (xc, y0 - 0.105, sign_z), (0, -1, 0),
                bw - 0.06, 0.50, mats["bakery_sign"], col)
    # 3 miniature brass gooseneck sign lamps above signboard
    for lx in (-0.85, 0.02, 0.88):
        add_cylinder(bm_brass, (lx, y0 - 0.18, sign_z + 0.36), 0.012, 0.28, segs=8, rot_x=math.pi / 2)
        add_cylinder(bm_brass, (lx, y0 - 0.30, sign_z + 0.30), 0.065, 0.07, segs=12, r_top=0.025)
        bmesh.ops.create_icosphere(bm_glow, subdivisions=1, radius=0.032,
                                   matrix=Matrix.Translation((lx, y0 - 0.30, sign_z + 0.26)))

    # 4. Scalloped Burgundy-and-Cream Striped Fabric Awnings (-Y main terrace & -X slim tram-side)
    _build_striped_awning(bm_burg, bm_cream, bm_iron,
                          origin=(xc, y0 - 0.05, 0.0), normal=(0, -1, 0),
                          width=2.56, proj=1.12, drop=0.46, z_top=2.70, stripes=13)
    _build_striped_awning(bm_burg, bm_cream, bm_iron,
                          origin=(x0 - 0.04, yc, 0.0), normal=(-1, 0, 0),
                          width=3.20, proj=0.40, drop=0.22, z_top=2.72, stripes=15)

    # 5. Second Story Cream-Stucco Facade (Z = 3.05 .. 4.95) with Terracotta Quoins & Arched Windows
    sf_bot = z0 + gf_h + 0.24  # 3.29
    sf_top = 4.96
    sf_h = sf_top - sf_bot
    add_box(bm_stucco, (xc, yc, (sf_bot + sf_top) * 0.5), (bw, bd, sf_h))
    # Molded belt cornice between 1F and 2F & upper eaves cornice
    add_beveled_box(bm_stone, (xc, yc, sf_bot), (bw + 0.14, bd + 0.14, 0.12), bevel=0.015)
    add_beveled_box(bm_stone, (xc, yc, sf_top), (bw + 0.22, bd + 0.22, 0.16), bevel=0.02)
    # Terracotta corner quoins on exposed corners (-X, -Y) and (-X, +Y)
    for idx_c in range(6):
        qz = sf_bot + 0.18 + idx_c * 0.26
        qx_w = 0.26 if (idx_c % 2 == 0) else 0.15
        qy_w = 0.15 if (idx_c % 2 == 0) else 0.26
        for cy_c, sy in [(y0, -1), (y1, 1)]:
            add_beveled_box(bm_trim, (x0 - 0.02 + qx_w * 0.5, cy_c + sy * (0.02 - qy_w * 0.5), qz),
                            (qx_w, qy_w, 0.22), bevel=0.01)

    # 2F Arched Windows with Open Emerald Shutters & Wrought-Iron Geranium Flower Boxes
    def add_2f_window(wpos, normal):
        n = Vector(normal).normalized()
        up = Vector((0, 0, 1))
        right = up.cross(n).normalized()
        wc = Vector(wpos)  # bottom center of window
        win_w = 0.72
        spring_h = 0.76
        # Cream stone surround + sill
        rot_m = Matrix((right, n, up)).transposed().to_4x4()
        bmesh.ops.create_cube(bm_stone, size=1.0,
                              matrix=Matrix.Translation(wc - up * 0.05 + n * 0.06) @ rot_m @ Matrix.Diagonal((win_w + 0.22, 0.16, 0.09, 1.0)))
        for su in (-1, 1):
            bmesh.ops.create_cube(bm_stone, size=1.0,
                                  matrix=Matrix.Translation(wc + right * (su * (win_w * 0.5 + 0.05)) + up * (spring_h * 0.5) + n * 0.04)
                                  @ rot_m @ Matrix.Diagonal((0.10, 0.10, spring_h, 1.0)))
        _add_arch_ring(bm_stone, wc + up * spring_h + n * 0.04, n, win_w * 0.5, win_w * 0.5 + 0.10, 0.10, segs=14)
        # Warm glowing cozy interior glass + white/wood mullion cross
        _add_arched_glass_pane(bm_glow, wc + n * 0.02, n, win_w, 0.0, spring_h, segs=14)
        bmesh.ops.create_cube(bm_cream, size=1.0,
                              matrix=Matrix.Translation(wc + up * (spring_h * 0.5 + 0.12) + n * 0.03) @ rot_m @ Matrix.Diagonal((0.032, 0.03, spring_h + 0.24, 1.0)))
        bmesh.ops.create_cube(bm_cream, size=1.0,
                              matrix=Matrix.Translation(wc + up * (spring_h * 0.55) + n * 0.03) @ rot_m @ Matrix.Diagonal((win_w, 0.03, 0.032, 1.0)))
        # Open louvered emerald shutters on left & right
        for su in (-1, 1):
            sh_c = wc + right * (su * (win_w * 0.5 + 0.24)) + up * (spring_h * 0.56) + n * 0.06
            bmesh.ops.create_cube(bm_em, size=1.0,
                                  matrix=Matrix.Translation(sh_c) @ rot_m @ Matrix.Diagonal((0.30, 0.045, spring_h + 0.12, 1.0)))
        # Wrought-iron flower box + lush green foliage + crimson geranium clusters
        fb_c = wc + up * 0.03 + n * 0.14
        bmesh.ops.create_cube(bm_iron, size=1.0,
                              matrix=Matrix.Translation(fb_c) @ rot_m @ Matrix.Diagonal((win_w + 0.08, 0.18, 0.16, 1.0)))
        rng = random.Random(int((wc.x * 31 + wc.y * 17) * 100))
        for k in range(9):
            fu = (k / 8.0 - 0.5) * (win_w - 0.04)
            fp = fb_c + right * fu + up * (0.11 + rng.uniform(0.0, 0.06)) + n * rng.uniform(-0.04, 0.06)
            bmesh.ops.create_icosphere(bm_ivy_e, subdivisions=1, radius=rng.uniform(0.055, 0.085),
                                       matrix=Matrix.Translation(fp))
            if k % 2 == 0 or rng.random() > 0.35:
                gp = fp + up * 0.05 + n * 0.03
                bmesh.ops.create_icosphere(bm_ger, subdivisions=1, radius=rng.uniform(0.038, 0.056),
                                           matrix=Matrix.Translation(gp))

    # Front (-Y) 2F windows
    add_2f_window((-0.62, y0, 3.55), (0, -1, 0))
    add_2f_window((0.64, y0, 3.55), (0, -1, 0))
    # Left (-X) 2F windows
    add_2f_window((x0, 1.58, 3.55), (-1, 0, 0))
    add_2f_window((x0, 3.42, 3.55), (-1, 0, 0))

    # 6. Steep Mansard / Hipped Terracotta Clay Tile Roof (Z = 5.02 .. 5.86 -> strictly below clock face Z=5.95!)
    # Sculpted hipped roof frustum with overhang
    over = 0.24
    v_b = [
        bm_roof.verts.new((x0 - over, y0 - over, 5.00)),
        bm_roof.verts.new((x1 + 0.05, y0 - over, 5.00)),
        bm_roof.verts.new((x1 + 0.05, y1 + over, 5.00)),
        bm_roof.verts.new((x0 - over, y1 + over, 5.00)),
    ]
    v_t = [
        bm_roof.verts.new((x0 + 0.65, y0 + 0.68, 5.86)),
        bm_roof.verts.new((x1 + 0.02, y0 + 0.68, 5.86)),
        bm_roof.verts.new((x1 + 0.02, y1 - 0.68, 5.86)),
        bm_roof.verts.new((x0 + 0.65, y1 - 0.68, 5.86)),
    ]
    bm_roof.faces.new(list(reversed(v_b)))
    bm_roof.faces.new(v_t)
    for k in range(4):
        kn = (k + 1) % 4
        bm_roof.faces.new([v_b[k], v_b[kn], v_t[kn], v_t[k]])

    # Raised clay roof tile ribs along the visible front (-Y) and left (-X) roof slopes!
    for i in range(13):
        t = i / 12.0
        rx0 = (x0 - over + 0.08) * (1 - t) + (x1 - 0.04) * t
        rx1 = (x0 + 0.65) * (1 - t) + (x1 - 0.04) * t
        p_lo = Vector((rx0, y0 - over + 0.02, 5.03))
        p_hi = Vector((rx1, y0 + 0.68, 5.87))
        dv = p_hi - p_lo
        rot_q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_roof, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.032, radius2=0.028, depth=dv.length,
                              matrix=Matrix.Translation((p_lo + p_hi) * 0.5) @ rot_q)
    for i in range(15):
        t = i / 14.0
        ry0 = (y0 - over + 0.12) * (1 - t) + (y1 + over - 0.12) * t
        ry1 = (y0 + 0.68) * (1 - t) + (y1 - 0.68) * t
        p_lo = Vector((x0 - over + 0.02, ry0, 5.03))
        p_hi = Vector((x0 + 0.65, ry1, 5.87))
        dv = p_hi - p_lo
        rot_q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_roof, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.032, radius2=0.028, depth=dv.length,
                              matrix=Matrix.Translation((p_lo + p_hi) * 0.5) @ rot_q)

    # Copper ridge flashing & wrought-iron roof cresting along upper flat mansard crown
    add_box(bm_copper, ((x0 + 0.65 + x1) * 0.5, y0 + 0.68, 5.88), (x1 - (x0 + 0.65), 0.09, 0.07))
    add_box(bm_copper, (x0 + 0.65, yc, 5.88), (0.09, bd - 1.36, 0.07))
    for k in range(10):
        add_cylinder(bm_iron, (x0 + 0.65, y0 + 0.78 + k * 0.24, 6.02), 0.012, 0.24, segs=6, r_top=0.004)
    add_box(bm_iron, (x0 + 0.65, yc, 6.04), (0.02, bd - 1.48, 0.02))

    # 2 Charming Copper-Roofed Attic Dormer Windows (front -Y and left -X) with crisp proud mullions!
    for dpos, rot_d, g_off, m_off in [
        ((0.02, y0 + 0.16, 5.34), 0.0, (0.0, -0.32, 0.0), (0.0, -0.345, 0.0)),
        ((x0 + 0.16, 2.50, 5.34), -math.pi / 2, (-0.32, 0.0, 0.0), (-0.345, 0.0, 0.0)),
    ]:
        dx, dy, dz = dpos
        add_box(bm_stucco, (dx, dy, dz), (0.64, 0.62, 0.54), rot_z=rot_d)
        add_cylinder(bm_copper, (dx, dy, dz + 0.42), 0.48, 0.34, segs=4, rot_z=rot_d + math.pi / 4, r_top=0.03)
        add_box(bm_glow, (dx + g_off[0], dy + g_off[1], dz), (0.40, 0.03, 0.36), rot_z=rot_d)
        # Proud dark mahogany dormer sash frame & muntin cross
        add_box(bm_mahog, (dx + m_off[0], dy + m_off[1], dz), (0.42, 0.024, 0.032), rot_z=rot_d)
        add_box(bm_mahog, (dx + m_off[0], dy + m_off[1], dz), (0.032, 0.024, 0.38), rot_z=rot_d)
        add_box(bm_mahog, (dx + m_off[0], dy + m_off[1], dz + 0.18), (0.44, 0.03, 0.035), rot_z=rot_d)
        add_box(bm_mahog, (dx + m_off[0], dy + m_off[1], dz - 0.18), (0.46, 0.04, 0.04), rot_z=rot_d)

    # Red-Brick Chimney Stack with Twin Terracotta Chimney Pots
    add_beveled_box(bm_brick, (-0.25, 3.65, 5.95), (0.52, 0.46, 0.88), bevel=0.015)
    add_beveled_box(bm_stone, (-0.25, 3.65, 6.40), (0.60, 0.54, 0.08), bevel=0.012)
    for cx_p in (-0.36, -0.14):
        add_cylinder(bm_roof, (cx_p, 3.65, 6.56), 0.075, 0.26, segs=12, r_top=0.062)

    # Wrought-iron hanging bakery trade bracket sign on tram-facing (-X) corner!
    add_box(bm_iron, (x0 - 0.24, y0 + 0.12, 3.06), (0.48, 0.025, 0.025))
    add_box(bm_iron, (x0 - 0.16, y0 + 0.12, 3.16), (0.34, 0.02, 0.02), rot_z=0.0)
    add_cylinder(bm_brass, (x0 - 0.32, y0 + 0.12, 2.86), 0.16, 0.03, segs=18, rot_x=math.pi / 2)

    make_mesh_obj("Bakery_Stucco", bm_stucco, mats["bakery_stucco"], col)
    make_mesh_obj("Bakery_InteriorWalls", bm_int_w, mats["bakery_interior_wall"], col)
    make_mesh_obj("Bakery_TerracottaTrim", bm_trim, mats["terracotta_trim"], col)
    make_mesh_obj("Bakery_StorefrontEmerald", bm_em, mats["storefront_emerald"], col)
    make_mesh_obj("Bakery_Limestone", bm_stone, mats["limestone"], col)
    make_mesh_obj("Bakery_TerracottaRoof", bm_roof, mats["terracotta_roof"], col)
    make_mesh_obj("Bakery_CopperTrim", bm_copper, mats["verdigris_copper"], col)
    make_mesh_obj("Bakery_ClearGlass", bm_glass, mats["clear_glass"], col)
    make_mesh_obj("Bakery_WarmGlow", bm_glow, mats["warm_glass_glow"], col)
    make_mesh_obj("Bakery_OakInterior", bm_oak, mats["warm_oak"], col)
    make_mesh_obj("Bakery_Mahogany", bm_mahog, mats["mahogany"], col)
    make_mesh_obj("Bakery_Brass", bm_brass, mats["brass"], col, smooth=True)
    make_mesh_obj("Bakery_Iron", bm_iron, mats["cast_iron"], col)
    make_mesh_obj("Bakery_AwningBurgundy", bm_burg, mats["awning_burgundy"], col)
    make_mesh_obj("Bakery_AwningCream", bm_cream, mats["awning_cream"], col)
    make_mesh_obj("Bakery_BreadLoaves", bm_bread, mats["bread_crust"], col, smooth=True)
    make_mesh_obj("Bakery_Croissants", bm_crois, mats["croissant"], col, smooth=True)
    make_mesh_obj("Bakery_Porcelain", bm_porc, mats["porcelain"], col, smooth=True)
    make_mesh_obj("Bakery_ChimneyBrick", bm_brick, mats["red_brick"], col)
    make_mesh_obj("Bakery_WindowGeraniums", bm_ger, mats["geranium_red"], col)
    make_mesh_obj("Bakery_WindowFoliage", bm_ivy_e, mats["ivy_emerald"], col)

    # 7. LUSH AUTUMN-CRIMSON & EMERALD CLIMBING VIRGINIA CREEPER IVY
    _build_climbing_ivy(mats, col)
    return col


def _add_leaf_diamond(bm, pos, normal, size, rot_ang):
    """Create a delicate curved organic 5-vertex pointed ivy leaf card (zero paper-confetti look!)."""
    n = Vector(normal).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(n)
    if right.length < 0.01:
        right = Vector((1, 0, 0))
    right.normalize()
    up_o = n.cross(right).normalized()

    ca, sa = math.cos(rot_ang), math.sin(rot_ang)
    u = right * ca + up_o * sa
    v = -right * sa + up_o * ca
    c = Vector(pos)
    # 5-point curled teardrop/ivy leaf silhouette (2 angled triangles sharing midrib!)
    p_base = c - v * (size * 0.45)
    p_l1 = c - u * (size * 0.42) - v * (size * 0.08) + n * (size * 0.16)
    p_l2 = c - u * (size * 0.28) + v * (size * 0.28) + n * (size * 0.14)
    p_tip = c + v * (size * 0.68) - n * (size * 0.04)
    p_r2 = c + u * (size * 0.28) + v * (size * 0.28) + n * (size * 0.14)
    p_r1 = c + u * (size * 0.42) - v * (size * 0.08) + n * (size * 0.16)
    verts = [bm.verts.new(p) for p in (p_base, p_r1, p_r2, p_tip, p_l2, p_l1)]
    bm.faces.new(verts)


def _build_climbing_ivy(mats, col):
    """Cascade lush delicate multi-hue crimson/amber/emerald Virginia creeper ivy across walls & arches."""
    rng = random.Random(1107)
    bm_stem = bmesh.new()
    leaf_bms = {
        "ivy_emerald": bmesh.new(),
        "ivy_forest": bmesh.new(),
        "ivy_crimson": bmesh.new(),
        "ivy_amber": bmesh.new(),
        "ivy_gold": bmesh.new(),
    }
    palette_keys = ["ivy_emerald", "ivy_forest", "ivy_forest", "ivy_crimson", "ivy_crimson", "ivy_amber", "ivy_gold"]

    def grow_vine(pts, normal, spread=0.18, leaves_per_seg=42):
        n = Vector(normal).normalized()
        for i in range(len(pts) - 1):
            p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
            dv = p1 - p0
            if dv.length < 0.01:
                continue
            mid = (p0 + p1) * 0.5
            rot_q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
            bmesh.ops.create_cone(bm_stem, cap_ends=True, cap_tris=False, segments=5,
                                  radius1=0.014, radius2=0.010, depth=dv.length,
                                  matrix=Matrix.Translation(mid) @ rot_q)
            for _ in range(leaves_per_seg):
                t = rng.random()
                base = p0.lerp(p1, t)
                # Gaussian-like tighter cluster around vine stem for organic botanical spray!
                r_spr = spread * (rng.random() ** 0.7)
                ang_s = rng.uniform(0, math.tau)
                up_v = Vector((0, 0, 1))
                rt_v = up_v.cross(n)
                if rt_v.length < 0.01:
                    rt_v = Vector((1, 0, 0))
                rt_v.normalize()
                off_plane = rt_v * (math.cos(ang_s) * r_spr) + up_v * (math.sin(ang_s) * r_spr * 0.85)
                pos = base + off_plane + n * rng.uniform(0.018, 0.085)
                lnorm = (n + Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.5)))).normalized()
                if pos.z > 3.7 and rng.random() < 0.58:
                    key = rng.choice(["ivy_crimson", "ivy_crimson", "ivy_amber", "ivy_gold"])
                else:
                    key = rng.choice(palette_keys)
                _add_leaf_diamond(leaf_bms[key], pos, lnorm, rng.uniform(0.046, 0.092), rng.uniform(0, math.tau))

    # Vine 1: Corner between Clocktower (-Y face) and Bakery (+X junction) climbing Z = 0.2 .. 5.5
    grow_vine([
        (1.42, 1.24, 0.25), (1.46, 1.24, 1.20), (1.58, 1.24, 2.35),
        (1.48, 1.24, 3.45), (1.72, 1.24, 4.45), (1.95, 1.24, 5.42),
    ], (0, -1, 0), spread=0.26, leaves_per_seg=54)

    # Vine 2: Trailing gracefully above Bakery sign & framing 2F windows (keep sign letters 100% legible!)
    grow_vine([
        (1.30, 0.60, 3.32), (0.85, 0.60, 3.44), (0.04, 0.60, 3.38),
        (0.00, 0.60, 4.25), (-0.06, 0.60, 4.92), (-1.22, 0.60, 4.88),
    ], (0, -1, 0), spread=0.20, leaves_per_seg=48)

    # Vine 3: Cascading down the Bakery front-left corner (-Y & -X corner at X = -1.35, Y = 0.65)
    grow_vine([
        (-1.26, 0.60, 4.90), (-1.30, 0.60, 3.95), (-1.28, 0.60, 3.32),
    ], (0, -1, 0), spread=0.18, leaves_per_seg=44)
    grow_vine([
        (-1.39, 0.72, 4.92), (-1.39, 0.96, 4.10), (-1.39, 0.85, 3.15),
        (-1.39, 2.50, 3.30), (-1.39, 2.50, 4.55), (-1.39, 4.10, 4.85),
    ], (-1, 0, 0), spread=0.22, leaves_per_seg=46)

    # Vine 4: Cascading gently across Clocktower front-right (-Y, X = 4.35..4.62) & east (+X) wall
    grow_vine([
        (4.52, 1.24, 0.30), (4.42, 1.24, 1.60), (4.55, 1.24, 2.95),
        (4.38, 1.24, 4.15), (4.12, 1.24, 5.20),
    ], (0, -1, 0), spread=0.22, leaves_per_seg=42)
    grow_vine([
        (4.74, 1.55, 0.35), (4.74, 1.80, 1.90), (4.74, 2.20, 3.55), (4.74, 1.75, 4.95),
    ], (1, 0, 0), spread=0.24, leaves_per_seg=40)

    make_mesh_obj("Ivy_WoodyStems", bm_stem, mats["dark_wood"], col)
    for k, bm in leaf_bms.items():
        make_mesh_obj(f"Ivy_Leaves_{k}", bm, mats[k], col)
