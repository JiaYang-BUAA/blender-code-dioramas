"""Hero #1: Ornate Victorian Glass-and-Copper Botanical Conservatory Dome + Lush Interior
Hero #2: Exposed 6-Gear Interlocking Steampunk Brass Clockwork, Copper Steam Boiler,
Smokestack with Steam Plume, Brass Pressure Gauges, Red Valve Pipes & Engraved Plaque.
Pure bmesh + bpy.data.meshes.new + bpy.data.objects.new (Blender 5.2 LTS).
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix


def _make_obj(name: str, bm: bmesh.types.BMesh, mat, col, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def _add_tube_along_points(bm: bmesh.types.BMesh, pts, radius: float, segs: int = 10, cap: bool = True):
    """Extrude a smooth cylindrical tube along a 3D polyline."""
    if len(pts) < 2:
        return
    rings = []
    prev_n1 = None
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if prev_n1 is None:
            up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
            n1 = tang.cross(up).normalized()
        else:
            # Parallel transport to prevent twisting
            n1 = (prev_n1 - tang * prev_n1.dot(tang))
            if n1.length < 1e-5:
                up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
                n1 = tang.cross(up)
            n1.normalize()
        prev_n1 = n1
        n2 = tang.cross(n1).normalized()
        ring = []
        for j in range(segs):
            a = (j / segs) * 2.0 * math.pi
            off = (n1 * math.cos(a) + n2 * math.sin(a)) * radius
            ring.append(bm.verts.new(p + off))
        rings.append(ring)

    for i in range(len(rings) - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


def _add_textured_quad(bm: bmesh.types.BMesh, uv_layer, center: Vector, right_vec: Vector, up_vec: Vector, w: float, h: float):
    hw, hh = w * 0.5, h * 0.5
    p0 = center - right_vec * hw - up_vec * hh
    p1 = center + right_vec * hw - up_vec * hh
    p2 = center + right_vec * hw + up_vec * hh
    p3 = center - right_vec * hw + up_vec * hh
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv


# ==============================================================================
# HERO #1 — VICTORIAN GLASS-AND-COPPER BOTANICAL CONSERVATORY DOME
# ==============================================================================

def build_conservatory(mats, col):
    cx, cy = 0.95, 0.95
    z_deck = 0.40
    n_sides = 12
    # Rotate dodecagon so bay #9 center faces azimuth -98 deg (toward front compass plaza!)
    # Bay k spans [ang_offset + k*30, ang_offset + (k+1)*30], center at ang_offset + (k+0.5)*30
    # Let bay 0 be entrance bay facing -98 deg -> ang_offset = -98 - 15 = -113 deg
    ang_off = math.radians(-113.0)
    r_plinth = 2.62
    r_wall = 2.54
    z_plinth_top = 1.38
    z_eaves = 2.98
    z_dome_top = 5.72

    def corner_xy(k, rad):
        a = ang_off + (k / n_sides) * 2.0 * math.pi
        return cx + rad * math.cos(a), cy + rad * math.sin(a), a

    bm_stone = bmesh.new()
    bm_brick = bmesh.new()
    uv_brick = bm_brick.loops.layers.uv.new("UVMap")
    bm_verd = bmesh.new()
    bm_brass = bmesh.new()
    bm_glass = bmesh.new()
    bm_iron = bmesh.new()

    # 1. Dodecagonal Stone-and-Brick Masonry Plinth (leaving bay 0 open for grand doorway!)
    for k in range(n_sides):
        x0, y0, a0 = corner_xy(k, r_plinth)
        x1, y1, a1 = corner_xy((k + 1) % n_sides, r_plinth)
        p0 = Vector((x0, y0, z_deck))
        p1 = Vector((x1, y1, z_deck))
        mid = 0.5 * (p0 + p1)
        seg = p1 - p0
        seg_len = seg.length
        seg_ang = math.atan2(seg.y, seg.x)

        # Corner brass pilaster post at every corner
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=8, radius1=0.11, radius2=0.095, depth=z_plinth_top - z_deck + 0.08,
            matrix=Matrix.Translation((x0, y0, 0.5 * (z_deck + z_plinth_top)))
        )

        if k == 0:
            # Entrance bay: only low limestone threshold sill!
            bmesh.ops.create_cube(
                bm_stone, size=1.0,
                matrix=Matrix.Translation((mid.x, mid.y, z_deck + 0.07))
                @ Matrix.Rotation(seg_ang, 4, "Z")
                @ Matrix.Scale(seg_len, 4, (1, 0, 0))
                @ Matrix.Scale(0.32, 4, (0, 1, 0))
                @ Matrix.Scale(0.14, 4, (0, 0, 1)),
            )
            continue

        # Lower limestone base skirt
        bmesh.ops.create_cube(
            bm_stone, size=1.0,
            matrix=Matrix.Translation((mid.x, mid.y, z_deck + 0.14))
            @ Matrix.Rotation(seg_ang, 4, "Z")
            @ Matrix.Scale(seg_len + 0.06, 4, (1, 0, 0))
            @ Matrix.Scale(0.34, 4, (0, 1, 0))
            @ Matrix.Scale(0.28, 4, (0, 0, 1)),
        )
        # Middle Victorian red brick masonry panel with CLEAN HORIZONTAL UV MAPPING!
        panel_rot = Matrix.Rotation(seg_ang, 4, "Z")
        ret_b = bmesh.ops.create_cube(
            bm_brick, size=1.0,
            matrix=Matrix.Translation((mid.x, mid.y, z_deck + 0.56))
            @ panel_rot
            @ Matrix.Scale(seg_len - 0.04, 4, (1, 0, 0))
            @ Matrix.Scale(0.26, 4, (0, 1, 0))
            @ Matrix.Scale(0.62, 4, (0, 0, 1)),
        )
        b_inv = (Matrix.Translation((mid.x, mid.y, z_deck + 0.56)) @ panel_rot).inverted()
        b_verts = set(ret_b["verts"])
        for f in bm_brick.faces:
            if all(v in b_verts for v in f.verts):
                for loop in f.loops:
                    lc = b_inv @ loop.vert.co
                    loop[uv_brick].uv = (lc.x * 1.15 + 0.5, lc.z * 1.15 + 0.5)
        # Upper carved limestone windowsill cornice
        bmesh.ops.create_cube(
            bm_stone, size=1.0,
            matrix=Matrix.Translation((mid.x, mid.y, z_plinth_top - 0.06))
            @ Matrix.Rotation(seg_ang, 4, "Z")
            @ Matrix.Scale(seg_len + 0.10, 4, (1, 0, 0))
            @ Matrix.Scale(0.38, 4, (0, 1, 0))
            @ Matrix.Scale(0.14, 4, (0, 0, 1)),
        )

    # Interior greenhouse stone floor + raised central planter border
    bmesh.ops.create_cone(
        bm_stone, cap_ends=True, segments=24, radius1=r_plinth - 0.12, radius2=r_plinth - 0.12, depth=0.10,
        matrix=Matrix.Translation((cx, cy, z_deck + 0.05))
    )
    # Raised central planting bed stone curb ring
    r_bed_in, r_bed_out = 1.05, 1.24
    n_b = 24
    for i in range(n_b):
        a0 = (i / n_b) * 2 * math.pi
        a1 = ((i + 1) / n_b) * 2 * math.pi
        z0, z1 = z_deck + 0.08, z_deck + 0.44
        pts = [
            (cx + r_bed_in * math.cos(a0), cy + r_bed_in * math.sin(a0), z0),
            (cx + r_bed_out * math.cos(a0), cy + r_bed_out * math.sin(a0), z0),
            (cx + r_bed_out * math.cos(a0), cy + r_bed_out * math.sin(a0), z1),
            (cx + r_bed_in * math.cos(a0), cy + r_bed_in * math.sin(a0), z1),
            (cx + r_bed_in * math.cos(a1), cy + r_bed_in * math.sin(a1), z0),
            (cx + r_bed_out * math.cos(a1), cy + r_bed_out * math.sin(a1), z0),
            (cx + r_bed_out * math.cos(a1), cy + r_bed_out * math.sin(a1), z1),
            (cx + r_bed_in * math.cos(a1), cy + r_bed_in * math.sin(a1), z1),
        ]
        vs = [bm_stone.verts.new(p) for p in pts]
        bm_stone.faces.new((vs[1], vs[5], vs[6], vs[2]))
        bm_stone.faces.new((vs[2], vs[6], vs[7], vs[3]))
        bm_stone.faces.new((vs[3], vs[7], vs[4], vs[0]))

    # 2. Grand Arched Entrance Portico at Bay 0 (facing -98 deg toward Compass Rose!)
    door_ang = ang_off + math.pi / n_sides  # -98 deg
    door_dir = Vector((math.cos(door_ang), math.sin(door_ang), 0.0))
    door_tan = Vector((-math.sin(door_ang), math.cos(door_ang), 0.0))
    door_base = Vector((cx, cy, z_deck)) + door_dir * r_plinth

    # Two grand stone steps leading up to conservatory entrance
    for s_idx, (depth_s, width_s, h_s, off_f) in enumerate([
        (0.55, 1.56, 0.07, 0.34),
        (0.34, 1.38, 0.13, 0.16),
    ]):
        bmesh.ops.create_cube(
            bm_stone, size=1.0,
            matrix=Matrix.Translation(door_base + door_dir * off_f + Vector((0, 0, h_s * 0.5)))
            @ Matrix.Rotation(door_ang + math.pi / 2, 4, "Z")
            @ Matrix.Scale(width_s, 4, (1, 0, 0))
            @ Matrix.Scale(depth_s, 4, (0, 1, 0))
            @ Matrix.Scale(h_s, 4, (0, 0, 1)),
        )

    # Twin portico columns & arched verdigris-copper canopy awning
    col_off_f = 0.62
    for side in (-1, 1):
        cpos = door_base + door_dir * col_off_f + door_tan * (side * 0.66)
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=10, radius1=0.068, radius2=0.056, depth=2.30,
            matrix=Matrix.Translation(cpos + Vector((0, 0, 1.15)))
        )
        # Column plinth base & finial
        bmesh.ops.create_cube(
            bm_stone, size=1.0,
            matrix=Matrix.Translation(cpos + Vector((0, 0, 0.14)))
            @ Matrix.Scale(0.22, 4, (1, 0, 0)) @ Matrix.Scale(0.22, 4, (0, 1, 0)) @ Matrix.Scale(0.28, 4, (0, 0, 1))
        )
    # Arched portico barrel-vault verdigris canopy
    n_arc = 14
    arc_r = 0.68
    z_arch_spring = z_deck + 2.26
    for i in range(n_arc):
        t0 = (i / n_arc) * math.pi
        t1 = ((i + 1) / n_arc) * math.pi
        p_b0 = door_base - door_dir * 0.05 + door_tan * (arc_r * math.cos(t0)) + Vector((0, 0, z_arch_spring - z_deck + arc_r * 0.62 * math.sin(t0)))
        p_b1 = door_base - door_dir * 0.05 + door_tan * (arc_r * math.cos(t1)) + Vector((0, 0, z_arch_spring - z_deck + arc_r * 0.62 * math.sin(t1)))
        p_f0 = p_b0 + door_dir * 0.78
        p_f1 = p_b1 + door_dir * 0.78
        thick = Vector((0, 0, 0.06))
        vs_t = [bm_verd.verts.new(p + thick) for p in (p_b0, p_b1, p_f1, p_f0)]
        vs_b = [bm_verd.verts.new(p) for p in (p_b0, p_b1, p_f1, p_f0)]
        bm_verd.faces.new(vs_t)
        bm_verd.faces.new(list(reversed(vs_b)))
        bm_verd.faces.new((vs_b[2], vs_b[3], vs_t[3], vs_t[2]))
    # Brass front arch trim & finial on portico awning
    arch_pts = [
        door_base + door_dir * 0.75 + door_tan * (arc_r * math.cos((i / 14) * math.pi)) + Vector((0, 0, z_arch_spring - z_deck + arc_r * 0.62 * math.sin((i / 14) * math.pi)))
        for i in range(15)
    ]
    _add_tube_along_points(bm_brass, arch_pts, 0.032, segs=8, cap=True)
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=10, radius1=0.065, radius2=0.008, depth=0.36,
        matrix=Matrix.Translation(door_base + door_dir * 0.75 + Vector((0, 0, z_arch_spring - z_deck + arc_r * 0.62 + 0.18)))
    )

    # Open glazed brass double doors inviting the eye into the warm lush interior!
    for side in (-1, 1):
        hinge = door_base + door_tan * (side * 0.56) + Vector((0, 0, 0.14))
        open_ang = door_ang + math.pi / 2 + side * math.radians(-128)  # Swung outward ~38 deg!
        leaf_w = 0.54
        leaf_h = 2.08
        rot_d = Matrix.Rotation(open_ang, 4, "Z")
        leaf_dir = rot_d @ Vector((1, 0, 0))
        leaf_center = hinge + leaf_dir * (leaf_w * 0.5) + Vector((0, 0, leaf_h * 0.5))
        # Outer brass frame bars
        for zf in (0.04, leaf_h * 0.42, leaf_h - 0.04):
            bmesh.ops.create_cube(
                bm_brass, size=1.0,
                matrix=Matrix.Translation(hinge + leaf_dir * (leaf_w * 0.5) + Vector((0, 0, zf)))
                @ rot_d @ Matrix.Scale(leaf_w, 4, (1, 0, 0)) @ Matrix.Scale(0.045, 4, (0, 1, 0)) @ Matrix.Scale(0.06, 4, (0, 0, 1))
            )
        for xf in (0.03, leaf_w - 0.03):
            bmesh.ops.create_cube(
                bm_brass, size=1.0,
                matrix=Matrix.Translation(hinge + leaf_dir * xf + Vector((0, 0, leaf_h * 0.5)))
                @ rot_d @ Matrix.Scale(0.055, 4, (1, 0, 0)) @ Matrix.Scale(0.045, 4, (0, 1, 0)) @ Matrix.Scale(leaf_h, 4, (0, 0, 1))
            )
        # Thin glass pane inside door
        bmesh.ops.create_cube(
            bm_glass, size=1.0,
            matrix=Matrix.Translation(leaf_center) @ rot_d
            @ Matrix.Scale(leaf_w - 0.08, 4, (1, 0, 0)) @ Matrix.Scale(0.012, 4, (0, 1, 0)) @ Matrix.Scale(leaf_h - 0.10, 4, (0, 0, 1))
        )

    # 3. 12-Sided Vertical Glazed Wall & Ornate Arched Victorian Dome (Z = 1.38..5.72)
    # Define smooth Victorian dome profile curve: (z, radius)
    dome_profile = [
        (z_plinth_top, r_wall),
        (2.18, r_wall),
        (z_eaves, r_wall),
        (3.45, 2.50),
        (3.98, 2.34),
        (4.52, 2.04),
        (5.00, 1.62),
        (5.40, 1.12),
        (z_dome_top, 0.72),
    ]

    # 12 Main Curved Verdigris-Copper Structural Ribs + Polished Brass Inner Trim
    for k in range(n_sides):
        a = ang_off + (k / n_sides) * 2.0 * math.pi
        ca, sa = math.cos(a), math.sin(a)
        pts_outer = [Vector((cx + r * ca, cy + r * sa, z)) for z, r in dome_profile]
        pts_brass = [Vector((cx + (r + 0.045) * ca, cy + (r + 0.045) * sa, z)) for z, r in dome_profile]
        _add_tube_along_points(bm_verd, pts_outer, 0.068, segs=8, cap=True)
        _add_tube_along_points(bm_brass, pts_brass, 0.032, segs=8, cap=True)

        # Corner eaves ornate brass spire finial at Z = z_eaves!
        eaves_p = Vector((cx + (r_wall + 0.08) * ca, cy + (r_wall + 0.08) * sa, z_eaves + 0.14))
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=8, radius1=0.055, radius2=0.012, depth=0.30,
            matrix=Matrix.Translation(eaves_p)
        )
        bmesh.ops.create_icosphere(
            bm_brass, subdivisions=2, radius=0.042,
            matrix=Matrix.Translation(eaves_p + Vector((0, 0, 0.16)))
        )

    # Secondary mid-bay vertical brass mullions & Victorian pointed window arches
    for k in range(n_sides):
        a0 = ang_off + (k / n_sides) * 2.0 * math.pi
        a1 = ang_off + ((k + 1) / n_sides) * 2.0 * math.pi
        amid = 0.5 * (a0 + a1)
        if k != 0:
            # Vertical mid-mullion in lower wall + dome mid-rib
            p_mid_pts = [Vector((cx + (r - 0.01) * math.cos(amid), cy + (r - 0.01) * math.sin(amid), z)) for z, r in dome_profile]
            _add_tube_along_points(bm_brass, p_mid_pts, 0.022, segs=6, cap=True)
            # Decorative Victorian arch at top of each wall window bay (Z = 2.48..2.94)
            arch_bay = []
            for j in range(9):
                t = j / 8.0
                ang_j = a0 + (a1 - a0) * (0.08 + 0.84 * t)
                zj = 2.46 + 0.44 * math.sin(t * math.pi)
                arch_bay.append(Vector((cx + (r_wall + 0.01) * math.cos(ang_j), cy + (r_wall + 0.01) * math.sin(ang_j), zj)))
            _add_tube_along_points(bm_brass, arch_bay, 0.022, segs=6, cap=True)
        else:
            # Above entrance door, still run the dome mid-rib from eaves up!
            p_mid_pts = [Vector((cx + (r - 0.01) * math.cos(amid), cy + (r - 0.01) * math.sin(amid), z)) for z, r in dome_profile[2:]]
            _add_tube_along_points(bm_brass, p_mid_pts, 0.022, segs=6, cap=True)

    # Horizontal Concentric Verdigris & Brass Ring Purlins around Dome & Eaves
    purlin_indices = [1, 2, 4, 6, 8]
    for idx in purlin_indices:
        pz, pr = dome_profile[idx]
        ring_pts = [Vector((cx + (pr + 0.02) * math.cos(ang_off + (k / n_sides) * 2 * math.pi),
                            cy + (pr + 0.02) * math.sin(ang_off + (k / n_sides) * 2 * math.pi), pz))
                    for k in range(n_sides + 1)]
        if idx == 2:
            # Heavy ornate eaves cornice band + brass cresting!
            _add_tube_along_points(bm_verd, ring_pts, 0.082, segs=8, cap=False)
            crest_pts = [p + Vector((0, 0, 0.09)) for p in ring_pts]
            _add_tube_along_points(bm_brass, crest_pts, 0.028, segs=6, cap=False)
        elif idx == 8:
            _add_tube_along_points(bm_verd, ring_pts, 0.072, segs=8, cap=False)
        else:
            _add_tube_along_points(bm_brass, ring_pts, 0.030, segs=6, cap=False)

    # Crystal-Clear Glazing Shell fitting cleanly inside the structural ribs!
    for idx in range(len(dome_profile) - 1):
        z0, r0 = dome_profile[idx]
        z1, r1 = dome_profile[idx + 1]
        rg0 = r0 - 0.028
        rg1 = r1 - 0.028
        for k in range(n_sides):
            # Leave lower entrance bay (k==0, idx in (0, 1)) open so doorway looks right in!
            if k == 0 and idx in (0, 1):
                continue
            a0 = ang_off + (k / n_sides) * 2.0 * math.pi
            a1 = ang_off + ((k + 1) / n_sides) * 2.0 * math.pi
            v0 = bm_glass.verts.new((cx + rg0 * math.cos(a0), cy + rg0 * math.sin(a0), z0))
            v1 = bm_glass.verts.new((cx + rg0 * math.cos(a1), cy + rg0 * math.sin(a1), z0))
            v2 = bm_glass.verts.new((cx + rg1 * math.cos(a1), cy + rg1 * math.sin(a1), z1))
            v3 = bm_glass.verts.new((cx + rg1 * math.cos(a0), cy + rg1 * math.sin(a0), z1))
            bm_glass.faces.new((v0, v1, v2, v3))

    # 4. Crowning Glazed Lantern Cupola & Victorian Brass Weathervane (Z = 5.72..7.80)
    n_cup = 8
    r_cup = 0.70
    z_cup_bot = z_dome_top
    z_cup_top = 6.52
    for k in range(n_cup):
        a0 = (k / n_cup) * 2 * math.pi
        a1 = ((k + 1) / n_cup) * 2 * math.pi
        p0 = Vector((cx + r_cup * math.cos(a0), cy + r_cup * math.sin(a0), z_cup_bot))
        p1 = Vector((cx + r_cup * math.cos(a0), cy + r_cup * math.sin(a0), z_cup_top))
        _add_tube_along_points(bm_brass, [p0, p1], 0.036, segs=6, cap=True)
        # Cupola glass panel
        g_r = r_cup - 0.02
        vs = [
            bm_glass.verts.new((cx + g_r * math.cos(a0), cy + g_r * math.sin(a0), z_cup_bot)),
            bm_glass.verts.new((cx + g_r * math.cos(a1), cy + g_r * math.sin(a1), z_cup_bot)),
            bm_glass.verts.new((cx + g_r * math.cos(a1), cy + g_r * math.sin(a1), z_cup_top)),
            bm_glass.verts.new((cx + g_r * math.cos(a0), cy + g_r * math.sin(a0), z_cup_top)),
        ]
        bm_glass.faces.new(vs)

    # Cupola verdigris-copper onion dome roof cap (Z = 6.52..7.12)
    cup_prof = [(6.50, 0.78), (6.65, 0.72), (6.84, 0.50), (7.02, 0.22), (7.14, 0.04)]
    cup_rings = []
    for pz, pr in cup_prof:
        ring = [bm_verd.verts.new((cx + pr * math.cos((k / 16) * 2 * math.pi), cy + pr * math.sin((k / 16) * 2 * math.pi), pz)) for k in range(16)]
        cup_rings.append(ring)
    for i in range(len(cup_rings) - 1):
        for k in range(16):
            kn = (k + 1) % 16
            bm_verd.faces.new((cup_rings[i][k], cup_rings[i][kn], cup_rings[i + 1][kn], cup_rings[i + 1][k]))

    # Brass Spire, Cardinal Cross-Arms & Spinning Copper Arrow Weathervane (Z = 7.10..7.85)
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=10, radius1=0.055, radius2=0.014, depth=0.82,
        matrix=Matrix.Translation((cx, cy, 7.46))
    )
    bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.085, matrix=Matrix.Translation((cx, cy, 7.16)))
    # Cardinal bars
    for ang_c in (0.0, math.pi / 2):
        bmesh.ops.create_cube(
            bm_brass, size=1.0,
            matrix=Matrix.Translation((cx, cy, 7.42)) @ Matrix.Rotation(ang_c, 4, "Z")
            @ Matrix.Scale(0.76, 4, (1, 0, 0)) @ Matrix.Scale(0.022, 4, (0, 1, 0)) @ Matrix.Scale(0.022, 4, (0, 0, 1))
        )
    # Arrow weathervane shaft + arrowhead + feather tail
    vane_ang = math.radians(-28)
    vm = Matrix.Translation((cx, cy, 7.66)) @ Matrix.Rotation(vane_ang, 4, "Z")
    bmesh.ops.create_cube(
        bm_brass, size=1.0,
        matrix=vm @ Matrix.Scale(1.08, 4, (1, 0, 0)) @ Matrix.Scale(0.022, 4, (0, 1, 0)) @ Matrix.Scale(0.022, 4, (0, 0, 1))
    )
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=4, radius1=0.095, radius2=0.005, depth=0.22,
        matrix=vm @ Matrix.Translation((0.56, 0.0, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    )
    bmesh.ops.create_cube(
        bm_brass, size=1.0,
        matrix=vm @ Matrix.Translation((-0.44, 0.0, 0.0))
        @ Matrix.Scale(0.28, 4, (1, 0, 0)) @ Matrix.Scale(0.018, 4, (0, 1, 0)) @ Matrix.Scale(0.20, 4, (0, 0, 1))
    )

    # Glowing amber orb inside cupola lantern
    bm_cup_glow = bmesh.new()
    bmesh.ops.create_icosphere(bm_cup_glow, subdivisions=2, radius=0.22, matrix=Matrix.Translation((cx, cy, 6.12)))
    _make_obj("Conservatory_CupolaGlow", bm_cup_glow, mats["edison_glow"], col, smooth=True)

    _make_obj("Conservatory_Limestone", bm_stone, mats["limestone"], col, smooth=False)
    _make_obj("Conservatory_Brick", bm_brick, mats["brick"], col, smooth=False)
    _make_obj("Conservatory_VerdigrisFrame", bm_verd, mats["verdigris"], col, smooth=True)
    _make_obj("Conservatory_BrassFrame", bm_brass, mats["brass"], col, smooth=True)
    _make_obj("Conservatory_Glass", bm_glass, mats["glass"], col, smooth=False)
    _make_obj("Conservatory_IronTrim", bm_iron, mats["iron"], col, smooth=True)


def _add_palm_frond(bm: bmesh.types.BMesh, origin: Vector, yaw: float, pitch_deg: float, length: float, droop: float, n_pairs: int = 12):
    """Build a crisp arched tropical pinnate palm frond with curved rachis and angled leaflets."""
    rot_z = Matrix.Rotation(yaw, 4, "Z")
    pitch = math.radians(pitch_deg)
    fwd = rot_z @ Vector((math.cos(pitch), 0.0, math.sin(pitch)))
    side = rot_z @ Vector((0.0, 1.0, 0.0))

    spine = []
    for i in range(n_pairs + 2):
        t = i / (n_pairs + 1)
        p = origin + fwd * (t * length) - Vector((0, 0, droop * (t ** 2.1)))
        spine.append(p)

    # Central rachis midrib strip
    for i in range(len(spine) - 1):
        p0, p1 = spine[i], spine[i + 1]
        w = 0.018 * (1.0 - 0.6 * (i / len(spine)))
        v0 = bm.verts.new(p0 - side * w)
        v1 = bm.verts.new(p0 + side * w)
        v2 = bm.verts.new(p1 + side * w)
        v3 = bm.verts.new(p1 - side * w)
        bm.faces.new((v0, v1, v2, v3))

    # Individual pointed emerald leaflets radiating along both sides
    for i in range(1, n_pairs + 1):
        t = i / (n_pairs + 1)
        base = spine[i]
        tang = (spine[min(len(spine) - 1, i + 1)] - spine[max(0, i - 1)]).normalized()
        env = math.sin(t * math.pi * 0.90 + 0.12)
        leaf_len = length * 0.28 * env
        leaf_w = 0.055 * env + 0.018
        for sgn in (-1, 1):
            l_dir = (side * (sgn * 0.84) + tang * 0.42 + Vector((0, 0, -0.22))).normalized()
            l_mid = base + l_dir * (leaf_len * 0.52) + Vector((0, 0, 0.025))
            l_tip = base + l_dir * leaf_len + Vector((0, 0, -0.04))
            p_a = base
            p_b = l_mid + tang * leaf_w
            p_c = l_tip
            p_d = l_mid - tang * leaf_w
            vs = [bm.verts.new(p) for p in (p_a, p_b, p_c, p_d)]
            bm.faces.new(vs)


def build_botanical_interior(mats, col):
    """Lush glowing exotic tropical jungle, potting bench, glass cloches, botanical chart, brass irrigation & fireflies!"""
    cx, cy = 0.95, 0.95
    z_deck = 0.40

    bm_soil = bmesh.new()
    bm_bark = bmesh.new()
    bm_emerald = bmesh.new()
    bm_fern = bmesh.new()
    bm_coral = bmesh.new()
    bm_gold = bmesh.new()
    bm_pot = bmesh.new()
    bm_wood = bmesh.new()
    bm_brass = bmesh.new()
    bm_glass = bmesh.new()
    bm_edison = bmesh.new()
    bm_firefly = bmesh.new()

    # Central rich soil mound inside raised stone planter bed
    bmesh.ops.create_icosphere(
        bm_soil, subdivisions=3, radius=1.08,
        matrix=Matrix.Translation((cx, cy, z_deck + 0.34)) @ Matrix.Scale(0.28, 4, (0, 0, 1))
    )

    # 1. Hero Central Exotic Tropical Palm / Tree-Fern Trunk (main + 2 graceful side trunks)
    main_trunk_pts = [
        Vector((cx, cy, z_deck + 0.35)),
        Vector((cx - 0.06, cy + 0.05, 1.35)),
        Vector((cx + 0.08, cy - 0.04, 2.25)),
        Vector((cx + 0.02, cy + 0.03, 3.15)),
        Vector((cx - 0.04, cy + 0.01, 3.82)),
    ]
    # Build tapered organic ringed trunk
    for i in range(len(main_trunk_pts) - 1):
        p0, p1 = main_trunk_pts[i], main_trunk_pts[i + 1]
        r0 = 0.23 - 0.032 * i
        r1 = 0.23 - 0.032 * (i + 1)
        mid = 0.5 * (p0 + p1)
        vec = p1 - p0
        rot_q = Vector((0, 0, 1)).rotation_difference(vec.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm_bark, cap_ends=True, segments=12, radius1=r0, radius2=r1, depth=vec.length + 0.06,
            matrix=Matrix.Translation(mid) @ rot_q
        )

    # Twin secondary palm trunks leaning gently outward for lush multi-tier canopy
    side_trunks = [
        ([Vector((cx - 0.22, cy - 0.14, 0.72)), Vector((cx - 0.48, cy - 0.32, 1.65)), Vector((cx - 0.62, cy - 0.42, 2.55))], 0.12),
        ([Vector((cx + 0.24, cy + 0.16, 0.72)), Vector((cx + 0.54, cy + 0.35, 1.75)), Vector((cx + 0.68, cy + 0.45, 2.72))], 0.13),
    ]
    for pts, rad in side_trunks:
        _add_tube_along_points(bm_bark, pts, rad, segs=10, cap=True)

    # 36 Lush Arched Pinnate Palm Fronds in 3 Crown Tiers (cleanly staying within R=2.1m!)
    rng = random.Random(707)
    crown_top = main_trunk_pts[-1]
    # Upper crown tier (12 tall sweeping fronds)
    for k in range(12):
        yaw = (k / 12.0) * 2 * math.pi + rng.uniform(-0.12, 0.12)
        target_bm = bm_emerald if k % 3 != 0 else bm_fern
        _add_palm_frond(target_bm, crown_top + Vector((0, 0, -0.05)), yaw, pitch_deg=rng.uniform(34, 52), length=rng.uniform(1.55, 1.88), droop=rng.uniform(0.75, 1.05), n_pairs=13)
    # Mid crown tier (10 spreading fronds)
    for k in range(10):
        yaw = (k / 10.0) * 2 * math.pi + 0.22 + rng.uniform(-0.10, 0.10)
        target_bm = bm_fern if k % 2 == 0 else bm_emerald
        _add_palm_frond(target_bm, crown_top + Vector((0, 0, -0.25)), yaw, pitch_deg=rng.uniform(14, 28), length=rng.uniform(1.42, 1.75), droop=rng.uniform(0.68, 0.92), n_pairs=11)
    # Side trunk crowns (14 lower-mid fronds filling out the silhouette!)
    for scenter in (Vector((cx - 0.62, cy - 0.42, 2.55)), Vector((cx + 0.68, cy + 0.45, 2.72))):
        for k in range(7):
            yaw = (k / 7.0) * 2 * math.pi + rng.uniform(-0.15, 0.15)
            target_bm = bm_emerald if k % 2 == 0 else bm_fern
            _add_palm_frond(target_bm, scenter, yaw, pitch_deg=rng.uniform(16, 38), length=rng.uniform(1.02, 1.32), droop=rng.uniform(0.45, 0.68), n_pairs=9)

    # Dense Lower Understory Fern Rosettes around central planting bed (Z = 0.85..1.85)
    for k in range(18):
        ang = (k / 18.0) * 2 * math.pi + rng.uniform(-0.08, 0.08)
        r_b = rng.uniform(0.32, 0.88)
        orig = Vector((cx + r_b * math.cos(ang), cy + r_b * math.sin(ang), z_deck + 0.48))
        target_bm = bm_fern if k % 2 == 0 else bm_emerald
        _add_palm_frond(target_bm, orig, ang, pitch_deg=rng.uniform(22, 46), length=rng.uniform(0.75, 1.12), droop=rng.uniform(0.34, 0.56), n_pairs=8)

    # Climbing Emerald Ivy Vines spiraling up 5 interior conservatory dome ribs!
    for rib_k in (1, 3, 5, 8, 10):
        a = math.radians(-113.0) + (rib_k / 12.0) * 2.0 * math.pi
        for step in range(22):
            t = step / 21.0
            z_v = 1.15 + t * 3.25
            # Follow inner wall/dome radius
            r_v = 2.38 if z_v < 2.98 else 2.38 - 0.85 * ((z_v - 2.98) / 2.2) ** 1.6
            ang_v = a + 0.07 * math.sin(step * 0.9)
            pos = Vector((cx + r_v * math.cos(ang_v), cy + r_v * math.sin(ang_v), z_v))
            sz = rng.uniform(0.08, 0.14)
            in_dir = Vector((-math.cos(ang_v), -math.sin(ang_v), 0.15)).normalized()
            tan_dir = Vector((-math.sin(ang_v), math.cos(ang_v), 0.25)).normalized()
            vs = [
                bm_fern.verts.new(pos),
                bm_fern.verts.new(pos + tan_dir * sz + Vector((0, 0, sz * 0.5))),
                bm_fern.verts.new(pos + in_dir * (sz * 1.4) + Vector((0, 0, sz * 0.2))),
                bm_fern.verts.new(pos - tan_dir * sz + Vector((0, 0, -sz * 0.3))),
            ]
            bm_fern.faces.new(vs)

    # Exotic Glowing Coral-Orange & Golden Orchid Blossoms nestled in the lush greens!
    blossom_locs = [
        (cx - 0.55, cy - 0.72, 1.45, True),
        (cx + 0.62, cy - 0.65, 1.62, False),
        (cx - 0.82, cy - 0.22, 2.25, False),
        (cx + 0.18, cy - 0.92, 1.32, True),
        (cx + 0.88, cy + 0.12, 2.35, True),
        (cx - 0.22, cy - 0.55, 2.95, False),
        (cx + 0.45, cy - 0.32, 3.15, True),
        (cx - 0.65, cy + 0.55, 2.10, True),
        (cx + 0.10, cy + 0.72, 1.55, False),
        (cx + 0.82, cy - 0.50, 2.65, False),
        (cx - 0.35, cy - 0.85, 1.88, True),
        (cx + 0.55, cy + 0.65, 3.02, False),
    ]
    for bx, by, bz, is_coral in blossom_locs:
        tbm = bm_coral if is_coral else bm_gold
        cpos = Vector((bx, by, bz))
        # 5-petal exotic flower rosette
        for p_i in range(5):
            pa = (p_i / 5.0) * 2 * math.pi
            p_off = Vector((0.085 * math.cos(pa), 0.085 * math.sin(pa), 0.03 * math.sin(pa * 2)))
            bmesh.ops.create_icosphere(
                tbm, subdivisions=2, radius=0.068,
                matrix=Matrix.Translation(cpos + p_off) @ Matrix.Scale(1.35, 4, (1, 0, 0)) @ Matrix.Scale(0.55, 4, (0, 0, 1))
            )

    # 2. Conservatory Interior Storytelling Props: Mahogany Potting Bench, Terrarium Cloches, Pots & Brass Watering Can!
    # Potting bench on front-right interior bay (clearly visible through front-right glass!)
    bench_ang = math.radians(-32)
    b_pos = Vector((cx + 1.68 * math.cos(bench_ang), cy + 1.68 * math.sin(bench_ang), z_deck + 0.10))
    bm_rot = Matrix.Translation(b_pos) @ Matrix.Rotation(bench_ang + math.pi / 2, 4, "Z")
    # Bench top & lower shelf
    bmesh.ops.create_cube(
        bm_wood, size=1.0,
        matrix=bm_rot @ Matrix.Translation((0, 0, 0.78)) @ Matrix.Scale(1.24, 4, (1, 0, 0)) @ Matrix.Scale(0.52, 4, (0, 1, 0)) @ Matrix.Scale(0.055, 4, (0, 0, 1))
    )
    bmesh.ops.create_cube(
        bm_wood, size=1.0,
        matrix=bm_rot @ Matrix.Translation((0, 0, 0.24)) @ Matrix.Scale(1.14, 4, (1, 0, 0)) @ Matrix.Scale(0.44, 4, (0, 1, 0)) @ Matrix.Scale(0.04, 4, (0, 0, 1))
    )
    for lx in (-0.54, 0.54):
        for ly in (-0.20, 0.20):
            bmesh.ops.create_cube(
                bm_wood, size=1.0,
                matrix=bm_rot @ Matrix.Translation((lx, ly, 0.39)) @ Matrix.Scale(0.055, 4, (1, 0, 0)) @ Matrix.Scale(0.055, 4, (0, 1, 0)) @ Matrix.Scale(0.78, 4, (0, 0, 1))
            )

    # 2 Glass Bell-Jar Terrarium Cloches + Terracotta Pots + Brass Watering Can on Bench!
    for clx in (-0.34, 0.04):
        c_world = bm_rot @ Vector((clx, 0.0, 0.81))
        # Wooden saucer base
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=16, radius1=0.14, radius2=0.13, depth=0.04,
            matrix=Matrix.Translation(c_world + Vector((0, 0, 0.02)))
        )
        # Tiny glowing fern inside cloche
        for fk in range(5):
            _add_palm_frond(bm_fern, c_world + Vector((0, 0, 0.05)), fk * 1.25, pitch_deg=55, length=0.22, droop=0.06, n_pairs=4)
        # Glass dome bell jar
        bmesh.ops.create_cone(
            bm_glass, cap_ends=False, segments=16, radius1=0.125, radius2=0.125, depth=0.24,
            matrix=Matrix.Translation(c_world + Vector((0, 0, 0.16)))
        )
        bmesh.ops.create_icosphere(
            bm_glass, subdivisions=2, radius=0.125,
            matrix=Matrix.Translation(c_world + Vector((0, 0, 0.28)))
        )
        bmesh.ops.create_icosphere(
            bm_brass, subdivisions=2, radius=0.028,
            matrix=Matrix.Translation(c_world + Vector((0, 0, 0.42)))
        )

    # Gleaming Brass Watering Can on bench right
    wc_pos = bm_rot @ Vector((0.40, 0.04, 0.91))
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=14, radius1=0.10, radius2=0.085, depth=0.20,
        matrix=Matrix.Translation(wc_pos)
    )
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=8, radius1=0.022, radius2=0.012, depth=0.28,
        matrix=Matrix.Translation(wc_pos + Vector((0.14, -0.06, 0.06))) @ Matrix.Rotation(math.radians(52), 4, "Y")
    )

    # Twin Entrance Flanking Terracotta Urns with Lush Ferns outside conservatory doorway!
    door_ang = math.radians(-98.0)
    door_dir = Vector((math.cos(door_ang), math.sin(door_ang), 0.0))
    door_tan = Vector((-math.sin(door_ang), math.cos(door_ang), 0.0))
    for side in (-1, 1):
        upos = Vector((cx, cy, z_deck)) + door_dir * 3.12 + door_tan * (side * 0.96)
        bmesh.ops.create_cone(
            bm_pot, cap_ends=True, segments=14, radius1=0.18, radius2=0.26, depth=0.44,
            matrix=Matrix.Translation(upos + Vector((0, 0, 0.22)))
        )
        bmesh.ops.create_cone(
            bm_soil, cap_ends=True, segments=12, radius1=0.23, radius2=0.23, depth=0.04,
            matrix=Matrix.Translation(upos + Vector((0, 0, 0.43)))
        )
        for fk in range(8):
            _add_palm_frond(bm_fern if fk % 2 == 0 else bm_emerald, upos + Vector((0, 0, 0.44)), fk * (2 * math.pi / 8) + side * 0.3, pitch_deg=38, length=0.52, droop=0.24, n_pairs=6)

    # 3. Vintage Botanical Specimen Easel displaying PIL botanical_chart.png inside front-right window!
    ea_pos = Vector((cx + 1.55, cy - 0.92, z_deck + 0.12))
    ea_yaw = math.radians(24)  # Faces outward toward hero & alt cameras!
    ea_m = Matrix.Translation(ea_pos) @ Matrix.Rotation(ea_yaw, 4, "Z")
    # Easel legs
    for sx in (-0.28, 0.28):
        bmesh.ops.create_cube(
            bm_wood, size=1.0,
            matrix=ea_m @ Matrix.Translation((sx, 0.0, 0.72)) @ Matrix.Rotation(math.radians(-10), 4, "X")
            @ Matrix.Scale(0.04, 4, (1, 0, 0)) @ Matrix.Scale(0.04, 4, (0, 1, 0)) @ Matrix.Scale(1.48, 4, (0, 0, 1))
        )
    bmesh.ops.create_cube(
        bm_wood, size=1.0,
        matrix=ea_m @ Matrix.Translation((0.0, 0.24, 0.66)) @ Matrix.Rotation(math.radians(22), 4, "X")
        @ Matrix.Scale(0.04, 4, (1, 0, 0)) @ Matrix.Scale(0.04, 4, (0, 1, 0)) @ Matrix.Scale(1.38, 4, (0, 0, 1))
    )
    # Framed botanical chart board
    chart_center = ea_m @ Vector((0.0, -0.06, 1.04))
    chart_rot = Matrix.Rotation(ea_yaw, 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "X")
    bmesh.ops.create_cube(
        bm_wood, size=1.0,
        matrix=Matrix.Translation(chart_center + chart_rot @ Vector((0, 0.025, 0))) @ chart_rot
        @ Matrix.Scale(0.68, 4, (1, 0, 0)) @ Matrix.Scale(0.03, 4, (0, 1, 0)) @ Matrix.Scale(0.88, 4, (0, 0, 1))
    )
    bm_chart = bmesh.new()
    uv_chart = bm_chart.loops.layers.uv.new("UVMap")
    _add_textured_quad(
        bm_chart, uv_chart, chart_center,
        chart_rot @ Vector((1, 0, 0)), chart_rot @ Vector((0, 0, 1)), 0.62, 0.82
    )
    _make_obj("Conservatory_BotanicalChart", bm_chart, mats["botanical_chart"], col, smooth=False)

    # 4. Coiled Overhead Brass Misting / Irrigation Pipe Ring inside Dome (Z = 2.88)
    irr_r = 1.88
    irr_pts = [Vector((cx + irr_r * math.cos((i / 36) * 2 * math.pi), cy + irr_r * math.sin((i / 36) * 2 * math.pi), 2.88)) for i in range(37)]
    _add_tube_along_points(bm_brass, irr_pts, 0.028, segs=8, cap=False)
    for k in range(12):
        a = (k / 12.0) * 2 * math.pi
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=8, radius1=0.032, radius2=0.014, depth=0.09,
            matrix=Matrix.Translation((cx + irr_r * math.cos(a), cy + irr_r * math.sin(a), 2.81))
        )

    # 5. Hanging Warm Amber Edison Filament Orb Lamps (6 lamps suspended inside dome!)
    lamp_specs = [
        (cx - 0.85, cy - 0.72, 2.75, 4.45),
        (cx + 0.82, cy - 0.78, 2.88, 4.42),
        (cx + 1.05, cy + 0.55, 3.10, 4.35),
        (cx - 0.98, cy + 0.65, 3.05, 4.38),
        (cx - 0.15, cy - 1.15, 3.65, 4.88),
        (cx + 0.18, cy + 0.25, 4.35, 5.45),
    ]
    for lx, ly, lz, z_ceil in lamp_specs:
        # Thin brass suspension cord
        _add_tube_along_points(bm_brass, [Vector((lx, ly, z_ceil)), Vector((lx, ly, lz + 0.16))], 0.010, segs=6, cap=True)
        # Brass socket cap
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=10, radius1=0.055, radius2=0.032, depth=0.09,
            matrix=Matrix.Translation((lx, ly, lz + 0.14))
        )
        # Glowing Edison filament bulb orb
        bmesh.ops.create_icosphere(
            bm_edison, subdivisions=2, radius=0.115,
            matrix=Matrix.Translation((lx, ly, lz)) @ Matrix.Scale(1.18, 4, (0, 0, 1))
        )

    # 6. Magical Floating Golden Firefly Orbs drifting gently among the fronds!
    rng_ff = random.Random(2026)
    for _ in range(34):
        fa = rng_ff.uniform(0, 2 * math.pi)
        fr = rng_ff.uniform(0.35, 1.95)
        fz = rng_ff.uniform(1.35, 4.65)
        # Stay cleanly inside dome contour
        max_r = 2.10 if fz < 3.0 else max(0.5, 2.10 - 0.9 * (fz - 3.0) / 2.2)
        fr = min(fr, max_r)
        rad_ff = rng_ff.uniform(0.022, 0.042)
        bmesh.ops.create_icosphere(
            bm_firefly, subdivisions=1, radius=rad_ff,
            matrix=Matrix.Translation((cx + fr * math.cos(fa), cy + fr * math.sin(fa), fz))
        )

    _make_obj("Botanical_Soil", bm_soil, mats["soil"], col, smooth=True)
    _make_obj("Botanical_PalmBark", bm_bark, mats["bark"], col, smooth=True)
    _make_obj("Botanical_EmeraldFronds", bm_emerald, mats["leaf_emerald"], col, smooth=True)
    _make_obj("Botanical_FernFronds", bm_fern, mats["leaf_fern"], col, smooth=True)
    _make_obj("Botanical_BlossomCoral", bm_coral, mats["blossom_coral"], col, smooth=True)
    _make_obj("Botanical_BlossomGold", bm_gold, mats["blossom_gold"], col, smooth=True)
    _make_obj("Botanical_TerracottaUrns", bm_pot, mats["terracotta"], col, smooth=True)
    _make_obj("Botanical_MahoganyProps", bm_wood, mats["mahogany"], col, smooth=False)
    _make_obj("Botanical_BrassFittings", bm_brass, mats["brass"], col, smooth=True)
    _make_obj("Botanical_GlassCloches", bm_glass, mats["glass"], col, smooth=True)
    _make_obj("Botanical_EdisonOrbs", bm_edison, mats["edison_glow"], col, smooth=True)
    _make_obj("Botanical_Fireflies", bm_firefly, mats["firefly"], col, smooth=True)


# ==============================================================================
# HERO #2 — INTERLOCKING STEAMPUNK BRASS CLOCKWORK, BOILER, GAUGES & PLAQUE
# ==============================================================================

def _add_involute_spoked_gear(bm: bmesh.types.BMesh, xform: Matrix, n_teeth: int, module: float, thickness: float, phase_rad: float, n_spokes: int = 6):
    """Build a true toothed involute-tapered spoked spur gear in bmesh!
    Gear lies in local X-Z plane, axis along local Y (thickness along -Y..+Y).
    """
    rp = 0.5 * module * n_teeth
    r_tip = rp + 0.90 * module
    r_root = rp - 1.12 * module
    r_rim_in = max(0.14, r_root - 0.115)
    r_hub_out = max(0.085, min(r_rim_in - 0.045, rp * 0.34))
    hy = thickness * 0.5

    # Build outer toothed rim ring (4 points per tooth: root_l, tip_l, tip_r, root_r)
    n_pts = n_teeth * 4
    pitch_a = 2.0 * math.pi / n_teeth
    outer_f = []
    outer_b = []
    inner_f = []
    inner_b = []

    for i in range(n_teeth):
        a_c = phase_rad + i * pitch_a
        # Trapezoidal involute tooth centered at a_c
        pts_spec = [
            (a_c - 0.34 * pitch_a, r_root),
            (a_c - 0.16 * pitch_a, r_tip),
            (a_c + 0.16 * pitch_a, r_tip),
            (a_c + 0.34 * pitch_a, r_root),
        ]
        for ang, rad in pts_spec:
            ca, sa = math.cos(ang), math.sin(ang)
            outer_f.append(bm.verts.new(xform @ Vector((rad * ca, -hy, rad * sa))))
            outer_b.append(bm.verts.new(xform @ Vector((rad * ca, +hy, rad * sa))))
            inner_f.append(bm.verts.new(xform @ Vector((r_rim_in * ca, -hy, r_rim_in * sa))))
            inner_b.append(bm.verts.new(xform @ Vector((r_rim_in * ca, +hy, r_rim_in * sa))))

    # Stitch rim faces (outer tooth flanks, front face, back face, inner rim wall)
    for j in range(n_pts):
        jn = (j + 1) % n_pts
        bm.faces.new((outer_f[j], outer_f[jn], outer_b[jn], outer_b[j]))  # outer tooth edge
        bm.faces.new((inner_f[j], inner_f[jn], outer_f[jn], outer_f[j]))  # front rim ring
        bm.faces.new((outer_b[j], outer_b[jn], inner_b[jn], inner_b[j]))  # back rim ring
        bm.faces.new((inner_b[j], inner_b[jn], inner_f[jn], inner_f[j]))  # inner rim wall

    # Raised central hub cylinder (slightly proud of rim for tactile steampunk depth!)
    bmesh.ops.create_cone(
        bm, cap_ends=True, segments=18, radius1=r_hub_out, radius2=r_hub_out, depth=thickness * 1.45,
        matrix=xform @ Matrix.Rotation(math.pi / 2, 4, "X")
    )

    # Radial spokes connecting hub to inner rim!
    spoke_len = max(0.05, r_rim_in - r_hub_out + 0.04)
    spoke_w = max(0.045, rp * 0.13)
    spoke_t = thickness * 0.66
    for s in range(n_spokes):
        sa = phase_rad + (s / n_spokes) * 2.0 * math.pi
        rm = (
            xform
            @ Matrix.Rotation(-sa, 4, "Y")
            @ Matrix.Translation((r_hub_out + spoke_len * 0.5 - 0.02, 0.0, 0.0))
            @ Matrix.Scale(spoke_len, 4, (1, 0, 0))
            @ Matrix.Scale(spoke_t, 4, (0, 1, 0))
            @ Matrix.Scale(spoke_w, 4, (0, 0, 1))
        )
        bmesh.ops.create_cube(bm, size=1.0, matrix=rm)


def build_clockwork_and_boiler(mats, col):
    """6 mathematically meshing crisp-machined brass/iron/copper gears, steam piston,
    prominent front-left riveted copper boiler with blazing firebox, tall fluted smokestack
    with wispy curling steam puffs, curved copper pipes with red handwheel valves,
    unobstructed crisp PIL brass pressure gauges, and clean engraved brass plaque!
    """
    z_deck = 0.40

    bm_gear_brass = bmesh.new()
    bm_gear_aged = bmesh.new()
    bm_gear_copper = bmesh.new()
    bm_gear_iron = bmesh.new()

    bm_brass = bmesh.new()
    bm_copper = bmesh.new()
    bm_iron = bmesh.new()
    bm_red = bmesh.new()
    bm_fire = bmesh.new()
    bm_steam = bmesh.new()

    # =========================================================================
    # A. 6 MATHEMATICALLY INTERLOCKING CRISP MACHINED GEARS + TRIMMED CHASSIS
    # =========================================================================
    plane_yaw = math.radians(-24.0)
    g1_world = Vector((-1.58, -0.78, 1.66))
    plane_rot = Matrix.Rotation(plane_yaw, 4, "Z")
    u_vec = plane_rot @ Vector((1, 0, 0))
    v_vec = Vector((0, 0, 1))
    back_vec = plane_rot @ Vector((0, 1, 0))

    m = 0.048

    def mesh_phase(phi_parent, theta_p_to_c, z_parent, z_child):
        return theta_p_to_c + math.pi + (math.pi / z_child) - (phi_parent - theta_p_to_c) * (z_parent / z_child)

    # Gear 1: Hero Main Polished Brass Flywheel (22 teeth)
    z1, u1, v1, phi1 = 22, 0.0, 0.0, 0.14
    rp1 = 0.5 * m * z1

    # Gear 2: Meshing Dark Cast-Iron Drive Gear (16 teeth, upper-left of G1)
    z2 = 16
    rp2 = 0.5 * m * z2
    th12 = math.radians(142.0)
    d12 = rp1 + rp2
    u2, v2 = u1 + d12 * math.cos(th12), v1 + d12 * math.sin(th12)
    phi2 = mesh_phase(phi1, th12, z1, z2)

    # Gear 3: Meshing Burnished Copper Crown Gear (14 teeth, upper-right of G1)
    z3 = 14
    rp3 = 0.5 * m * z3
    th13 = math.radians(60.0)
    d13 = rp1 + rp3
    u3, v3 = u1 + d13 * math.cos(th13), v1 + d13 * math.sin(th13)
    phi3 = mesh_phase(phi1, th13, z1, z3)

    # Gear 4: Meshing Aged Brass Pinion (12 teeth, below G2)
    z4 = 12
    rp4 = 0.5 * m * z4
    th24 = math.radians(-115.0)
    d24 = rp2 + rp4
    u4, v4 = u2 + d24 * math.cos(th24), v2 + d24 * math.sin(th24)
    phi4 = mesh_phase(phi2, th24, z2, z4)

    # Gear 5: Meshing Cast-Iron Lower Pinion (12 teeth, lower-right of G1)
    z5 = 12
    rp5 = 0.5 * m * z5
    th15 = math.radians(-38.0)
    d15 = rp1 + rp5
    u5, v5 = u1 + d15 * math.cos(th15), v1 + d15 * math.sin(th15)
    phi5 = mesh_phase(phi1, th15, z1, z5)

    # Gear 6: Small Polished Brass Upper Escapement Gear (10 teeth, meshes with G2 above)
    z6 = 10
    rp6 = 0.5 * m * z6
    th26 = math.radians(44.0)
    d26 = rp2 + rp6
    u6, v6 = u2 + d26 * math.cos(th26), v2 + d26 * math.sin(th26)
    phi6 = mesh_phase(phi2, th26, z2, z6)

    gear_defs = [
        (u1, v1, z1, phi1, 0.135, 6, bm_gear_brass, bm_iron),
        (u2, v2, z2, phi2, 0.125, 5, bm_gear_iron, bm_brass),
        (u3, v3, z3, phi3, 0.120, 5, bm_gear_copper, bm_brass),
        (u4, v4, z4, phi4, 0.115, 4, bm_gear_aged, bm_iron),
        (u5, v5, z5, phi5, 0.115, 4, bm_gear_iron, bm_brass),
        (u6, v6, z6, phi6, 0.110, 4, bm_gear_brass, bm_iron),
    ]

    for ug, vg, zg, phig, thg, nsp, g_bm, hub_bm in gear_defs:
        pos = g1_world + u_vec * ug + v_vec * vg
        xf = Matrix.Translation(pos) @ plane_rot
        _add_involute_spoked_gear(g_bm, xf, zg, m, thg, phig, n_spokes=nsp)

        # Contrasting brass/iron hex axle nut + shaft reaching back into trimmed bearing block
        bmesh.ops.create_cone(
            hub_bm, cap_ends=True, segments=6, radius1=0.062, radius2=0.056, depth=0.14,
            matrix=Matrix.Translation(pos - back_vec * 0.08) @ plane_rot @ Matrix.Rotation(math.pi / 2, 4, "X")
        )
        bmesh.ops.create_cone(
            bm_iron, cap_ends=True, segments=10, radius1=0.044, radius2=0.044, depth=0.38,
            matrix=Matrix.Translation(pos + back_vec * 0.19) @ plane_rot @ Matrix.Rotation(math.pi / 2, 4, "X")
        )
        # Machined brass pillow-block bearing collar behind every gear!
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=12, radius1=0.088, radius2=0.088, depth=0.12,
            matrix=Matrix.Translation(pos + back_vec * 0.30) @ plane_rot @ Matrix.Rotation(math.pi / 2, 4, "X")
        )

    # Trimmed Cast-Iron Clockwork Structural Chassis (never pokes awkwardly above top gears!)
    chassis_origin = g1_world + back_vec * 0.32
    bmesh.ops.create_cube(
        bm_iron, size=1.0,
        matrix=Matrix.Translation(Vector((chassis_origin.x, chassis_origin.y, z_deck + 0.12))) @ plane_rot
        @ Matrix.Scale(2.38, 4, (1, 0, 0)) @ Matrix.Scale(0.46, 4, (0, 1, 0)) @ Matrix.Scale(0.24, 4, (0, 0, 1))
    )
    # 3 Trimmed Vertical Stanchions terminating cleanly right at the upper gear axles!
    for u_post, z_top_post in [(-0.82, 2.26), (-0.18, 2.66), (0.50, 2.44)]:
        h_post = z_top_post - (z_deck + 0.22)
        p_col = chassis_origin + u_vec * u_post
        p_col.z = z_deck + 0.22 + h_post * 0.5
        bmesh.ops.create_cube(
            bm_iron, size=1.0,
            matrix=Matrix.Translation(p_col) @ plane_rot
            @ Matrix.Scale(0.11, 4, (1, 0, 0)) @ Matrix.Scale(0.14, 4, (0, 1, 0)) @ Matrix.Scale(h_post, 4, (0, 0, 1))
        )
        # Decorative brass cap on top of each trimmed frame post
        p_cap = chassis_origin + u_vec * u_post
        p_cap.z = z_top_post + 0.04
        bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.068, matrix=Matrix.Translation(p_cap))

    for z_beam in (1.16, 1.72, 2.24):
        b_pos = chassis_origin - u_vec * 0.12
        b_pos.z = z_beam
        bmesh.ops.create_cube(
            bm_iron, size=1.0,
            matrix=Matrix.Translation(b_pos) @ plane_rot
            @ Matrix.Scale(1.75, 4, (1, 0, 0)) @ Matrix.Scale(0.11, 4, (0, 1, 0)) @ Matrix.Scale(0.095, 4, (0, 0, 1))
        )

    # Reciprocating Brass Steam Piston Cylinder & Connecting Crank Rod linked to Gear 1!
    pist_origin = g1_world + u_vec * (-1.15) + v_vec * (-0.70) - back_vec * 0.10
    crank_pin = g1_world + u_vec * (0.28 * math.cos(0.55)) + v_vec * (0.28 * math.sin(0.55)) - back_vec * 0.10
    p_dir = (crank_pin - pist_origin).normalized()
    rot_p = Vector((0, 0, 1)).rotation_difference(p_dir).to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=18, radius1=0.14, radius2=0.14, depth=0.56,
        matrix=Matrix.Translation(pist_origin + p_dir * 0.25) @ rot_p
    )
    bmesh.ops.create_cone(
        bm_copper, cap_ends=True, segments=18, radius1=0.162, radius2=0.162, depth=0.07,
        matrix=Matrix.Translation(pist_origin + p_dir * 0.52) @ rot_p
    )
    _add_tube_along_points(bm_brass, [pist_origin + p_dir * 0.48, crank_pin], 0.036, segs=10, cap=True)
    bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.068, matrix=Matrix.Translation(crank_pin))

    # =========================================================================
    # B. PROMINENT FRONT-LEFT RIVETED COPPER STEAM BOILER, BLAZING FIREBOX & SMOKESTACK
    # =========================================================================
    boiler_c = Vector((-3.14, 0.56, 1.38))
    boiler_yaw = math.radians(-26.0)
    b_rot = Matrix.Rotation(boiler_yaw, 4, "Z")
    b_fwd = b_rot @ Vector((0, -1, 0))  # Front fiery firebox faces straight at hero & close1!
    b_right = b_rot @ Vector((1, 0, 0))
    b_rad = 0.56
    b_len = 1.52

    # Main copper horizontal cylindrical boiler barrel
    bmesh.ops.create_cone(
        bm_copper, cap_ends=True, segments=28, radius1=b_rad, radius2=b_rad, depth=b_len,
        matrix=Matrix.Translation(boiler_c) @ b_rot @ Matrix.Rotation(math.pi / 2, 4, "X")
    )
    for sgn in (-1, 1):
        cap_c = boiler_c + b_fwd * (sgn * b_len * 0.5)
        bmesh.ops.create_icosphere(
            bm_copper, subdivisions=3, radius=b_rad,
            matrix=Matrix.Translation(cap_c) @ b_rot @ Matrix.Scale(0.36, 4, (0, 1, 0))
        )
    # 4 Heavy Riveted Brass Barrel Bands + Rivet Studs
    for y_off in (-0.56, -0.19, 0.19, 0.56):
        band_c = boiler_c + b_fwd * y_off
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=28, radius1=b_rad + 0.026, radius2=b_rad + 0.026, depth=0.088,
            matrix=Matrix.Translation(band_c) @ b_rot @ Matrix.Rotation(math.pi / 2, 4, "X")
        )
        for ir in range(16):
            ra = (ir / 16.0) * 2 * math.pi
            rpos = band_c + b_rot @ Vector(((b_rad + 0.038) * math.cos(ra), 0.0, (b_rad + 0.038) * math.sin(ra)))
            bmesh.ops.create_icosphere(bm_iron, subdivisions=1, radius=0.022, matrix=Matrix.Translation(rpos))

    # Heavy Cast-Iron Boiler Cradle Saddles anchored solidly to deck
    for y_off in (-0.42, 0.42):
        leg_c = boiler_c + b_fwd * y_off
        leg_c.z = z_deck + 0.46
        bmesh.ops.create_cube(
            bm_iron, size=1.0,
            matrix=Matrix.Translation(leg_c) @ b_rot
            @ Matrix.Scale(1.04, 4, (1, 0, 0)) @ Matrix.Scale(0.22, 4, (0, 1, 0)) @ Matrix.Scale(0.92, 4, (0, 0, 1))
        )

    # Blazing Front Firebox Grate & Cast-Iron Furnace Hatch — 100% VISIBLE TO CAMERA!
    fb_c = boiler_c + b_fwd * (b_len * 0.5 + 0.18) + Vector((0, 0, -0.04))
    bmesh.ops.create_cone(
        bm_iron, cap_ends=True, segments=18, radius1=0.38, radius2=0.35, depth=0.14,
        matrix=Matrix.Translation(fb_c - b_fwd * 0.03) @ b_rot @ Matrix.Rotation(math.pi / 2, 4, "X")
    )
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=18, radius1=0.36, radius2=0.34, depth=0.04,
        matrix=Matrix.Translation(fb_c + b_fwd * 0.035) @ b_rot @ Matrix.Rotation(math.pi / 2, 4, "X")
    )
    bmesh.ops.create_cone(
        bm_fire, cap_ends=True, segments=18, radius1=0.30, radius2=0.30, depth=0.08,
        matrix=Matrix.Translation(fb_c + b_fwd * 0.02) @ b_rot @ Matrix.Rotation(math.pi / 2, 4, "X")
    )
    # Cast-iron furnace grate bars silhouetted dramatically against glowing coals!
    for gx in (-0.18, -0.09, 0.0, 0.09, 0.18):
        bmesh.ops.create_cube(
            bm_iron, size=1.0,
            matrix=Matrix.Translation(fb_c + b_fwd * 0.068 + b_right * gx) @ b_rot
            @ Matrix.Scale(0.024, 4, (1, 0, 0)) @ Matrix.Scale(0.026, 4, (0, 1, 0)) @ Matrix.Scale(0.54, 4, (0, 0, 1))
        )

    # Brass steam dome cupola atop middle of boiler
    dome_c = boiler_c + Vector((0, 0, b_rad + 0.12))
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=18, radius1=0.25, radius2=0.22, depth=0.38,
        matrix=Matrix.Translation(dome_c)
    )
    bmesh.ops.create_icosphere(
        bm_brass, subdivisions=2, radius=0.22,
        matrix=Matrix.Translation(dome_c + Vector((0, 0, 0.18)))
    )

    # Tall Fluted Copper Smokestack Chimney rising from rear of boiler (Z = 1.90..5.55)
    stack_xy = boiler_c - b_fwd * 0.48
    sx, sy = stack_xy.x, stack_xy.y
    bmesh.ops.create_cone(
        bm_copper, cap_ends=True, segments=20, radius1=0.24, radius2=0.19, depth=3.55,
        matrix=Matrix.Translation((sx, sy, 3.72))
    )
    for cz, cr in [(2.18, 0.27), (3.35, 0.24), (4.45, 0.22), (5.32, 0.23)]:
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=20, radius1=cr, radius2=cr, depth=0.10,
            matrix=Matrix.Translation((sx, sy, cz))
        )
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=20, radius1=0.20, radius2=0.35, depth=0.26,
        matrix=Matrix.Translation((sx, sy, 5.52))
    )
    bmesh.ops.create_cone(
        bm_iron, cap_ends=True, segments=20, radius1=0.17, radius2=0.17, depth=0.10,
        matrix=Matrix.Translation((sx, sy, 5.62))
    )
    _add_tube_along_points(bm_brass, [Vector((sx, sy, 3.35)), Vector((-1.48, 1.38, 3.05))], 0.026, segs=8, cap=True)

    # Artistic Wispy Curling Steam Plume (organic billowing asymmetrical clusters, NOT uniform balls!)
    rng_st = random.Random(515)
    steam_clusters = [
        (0.02, 0.00, 5.82, 0.16, 3),
        (0.18, 0.06, 6.14, 0.22, 4),
        (0.46, 0.14, 6.46, 0.28, 5),
        (0.84, 0.22, 6.72, 0.34, 5),
        (1.30, 0.32, 6.94, 0.32, 4),
        (1.78, 0.42, 7.12, 0.24, 3),
    ]
    for cx_s, cy_s, cz_s, base_r, n_lobes in steam_clusters:
        for il in range(n_lobes):
            ox = rng_st.uniform(-base_r * 0.65, base_r * 0.65)
            oy = rng_st.uniform(-base_r * 0.55, base_r * 0.55)
            oz = rng_st.uniform(-base_r * 0.38, base_r * 0.45)
            r_lobe = base_r * rng_st.uniform(0.65, 1.05)
            ret_s = bmesh.ops.create_icosphere(bm_steam, subdivisions=2, radius=r_lobe)
            for v in ret_s["verts"]:
                v.co.z *= 0.78
                v.co += Vector((sx + cx_s + ox, sy + cy_s + oy, cz_s + oz))

    # =========================================================================
    # C. CURVED COPPER STEAM PIPES & BRIGHT RED SPOKED HANDWHEEL VALVES
    # =========================================================================
    def add_red_handwheel(pos: Vector, normal_dir: Vector, rad: float = 0.15):
        n_dir = normal_dir.normalized()
        rot_v = Vector((0, 0, 1)).rotation_difference(n_dir).to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=10, radius1=0.028, radius2=0.024, depth=0.14,
            matrix=Matrix.Translation(pos - n_dir * 0.06) @ rot_v
        )
        rim_pts = [pos + (rot_v @ Vector((rad * math.cos((i / 16) * 2 * math.pi), rad * math.sin((i / 16) * 2 * math.pi), 0.0))) for i in range(17)]
        _add_tube_along_points(bm_red, rim_pts, 0.022, segs=8, cap=False)
        for sk in range(4):
            sa = sk * (math.pi / 2.0)
            p_end = pos + (rot_v @ Vector((rad * math.cos(sa), rad * math.sin(sa), 0.0)))
            _add_tube_along_points(bm_red, [pos, p_end], 0.015, segs=6, cap=True)
        bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.036, matrix=Matrix.Translation(pos))

    # Pipe 1: High arched copper steam header from boiler dome to conservatory plinth
    pipe1 = [
        dome_c + Vector((0, 0, 0.20)),
        dome_c + Vector((0.08, 0.02, 0.68)),
        Vector((-2.35, 0.92, 2.98)),
        Vector((-1.58, 0.98, 2.86)),
        Vector((-1.52, 0.98, 1.82)),
        Vector((-1.52, 0.98, 1.12)),
    ]
    _add_tube_along_points(bm_copper, pipe1, 0.058, segs=12, cap=True)
    # Pipe 2: Sweeping copper feed line from boiler right flank down to gear piston cylinder
    pipe2 = [
        boiler_c + b_fwd * 0.35 + b_right * 0.50 + Vector((0, 0, 0.22)),
        Vector((-2.88, -0.32, 1.24)),
        pist_origin + Vector((0, 0, 0.08)),
    ]
    _add_tube_along_points(bm_copper, pipe2, 0.046, segs=10, cap=True)
    # Pipe 3: Lower steam pipe arching cleanly along front chassis into conservatory
    pipe3 = [
        boiler_c + b_fwd * 0.45 + b_right * 0.45 + Vector((0, 0, -0.22)),
        Vector((-2.15, -0.18, 0.88)),
        Vector((-1.45, -0.35, 0.84)),
        Vector((-1.05, -0.35, 0.84)),
    ]
    _add_tube_along_points(bm_copper, pipe3, 0.044, segs=10, cap=True)

    for fp in [pipe1[1], pipe1[4], pipe2[1], pipe3[1]]:
        bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.085, matrix=Matrix.Translation(fp))

    add_red_handwheel(Vector((-2.35, 0.82, 2.92)), Vector((-0.25, -0.96, 0.0)), rad=0.16)
    add_red_handwheel(Vector((-2.88, -0.44, 1.24)), Vector((-0.38, -0.92, 0.08)), rad=0.14)
    add_red_handwheel(Vector((-1.45, -0.44, 0.88)), Vector((-0.32, -0.95, 0.05)), rad=0.13)
    add_red_handwheel(Vector((-1.62, 0.88, 1.92)), Vector((-0.55, -0.83, 0.0)), rad=0.14)

    # =========================================================================
    # D. 3 UNOBSTRUCTED CRISP PIL BRASS PRESSURE & ALTITUDE GAUGES!
    # =========================================================================
    def add_gauge(name: str, pos: Vector, face_normal: Vector, rad: float, mat_dial, pipe_anchor: Vector):
        n_dir = face_normal.normalized()
        up_ref = Vector((0, 0, 1))
        right_v = up_ref.cross(n_dir).normalized()
        up_v = n_dir.cross(right_v).normalized()
        rot_g = Matrix((
            (right_v.x, n_dir.x, up_v.x, 0),
            (right_v.y, n_dir.y, up_v.y, 0),
            (right_v.z, n_dir.z, up_v.z, 0),
            (0, 0, 0, 1),
        ))
        mid_p = 0.5 * (pos + pipe_anchor) + Vector((0, 0, -0.12))
        _add_tube_along_points(bm_copper, [pipe_anchor, mid_p, pos - Vector((0, 0, rad * 0.92))], 0.022, segs=8, cap=True)
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=24, radius1=rad * 1.12, radius2=rad * 1.12, depth=0.11,
            matrix=Matrix.Translation(pos - n_dir * 0.055) @ rot_g @ Matrix.Rotation(math.pi / 2, 4, "X")
        )
        rim_pts = [pos + right_v * (rad * 1.04 * math.cos((i / 24) * 2 * math.pi)) + up_v * (rad * 1.04 * math.sin((i / 24) * 2 * math.pi)) + n_dir * 0.015 for i in range(25)]
        _add_tube_along_points(bm_brass, rim_pts, 0.022, segs=8, cap=False)

        bm_d = bmesh.new()
        uv_d = bm_d.loops.layers.uv.new("UVMap")
        vc = bm_d.verts.new(pos + n_dir * 0.008)
        n_seg = 32
        ring_v = []
        for i in range(n_seg):
            a = (i / n_seg) * 2 * math.pi
            p = pos + n_dir * 0.008 + right_v * (rad * math.cos(a)) + up_v * (rad * math.sin(a))
            ring_v.append(bm_d.verts.new(p))
        for i in range(n_seg):
            jn = (i + 1) % n_seg
            f = bm_d.faces.new((vc, ring_v[i], ring_v[jn]))
            for loop in f.loops:
                rel = loop.vert.co - (pos + n_dir * 0.008)
                u = 0.5 + rel.dot(right_v) / (2.0 * rad)
                v = 0.5 + rel.dot(up_v) / (2.0 * rad)
                loop[uv_d].uv = (u, v)
        _make_obj(name, bm_d, mat_dial, col, smooth=False)

    # All 3 gauges 100% clear of gears and frame posts!
    add_gauge(
        "Gauge_SteamPressure_Main",
        Vector((-3.34, 0.14, 2.26)),
        Vector((-0.34, -0.94, 0.05)),
        0.24,
        mats["gauge_pressure"],
        Vector((-3.20, 0.42, 1.84)),
    )
    add_gauge(
        "Gauge_Altitude_Barometer",
        Vector((-2.72, 0.42, 2.68)),
        Vector((-0.30, -0.95, 0.06)),
        0.22,
        mats["gauge_altitude"],
        Vector((-2.98, 0.62, 2.18)),
    )
    add_gauge(
        "Gauge_SteamPressure_Aux",
        Vector((-0.86, -1.16, 2.16)),
        Vector((-0.36, -0.93, 0.04)),
        0.19,
        mats["gauge_pressure"],
        Vector((-1.15, -0.82, 1.72)),
    )

    # =========================================================================
    # E. CLEAN ENGRAVED BRASS PLAQUE: "云端温室 · SKY CONSERVATORY NO. 07"
    # =========================================================================
    pq_pos = Vector((-0.92, -2.26, z_deck + 0.60))
    pq_yaw = math.radians(-18.0)
    pq_tilt = math.radians(12.0)
    pq_rot = Matrix.Rotation(pq_yaw, 4, "Z") @ Matrix.Rotation(pq_tilt, 4, "X")
    pq_right = pq_rot @ Vector((1, 0, 0))
    pq_up = pq_rot @ Vector((0, 0, 1))
    pq_front = pq_rot @ Vector((0, -1, 0))
    pq_w, pq_h = 1.24, 0.46

    # Twin decorative brass stanchion legs anchored strictly BEHIND the brass plaque backing!
    back_center_xy = pq_pos - pq_front * 0.095
    for sx in (-0.48, 0.48):
        p_foot = Vector((back_center_xy.x, back_center_xy.y, z_deck)) + (Matrix.Rotation(pq_yaw, 4, "Z") @ Vector((sx, 0.0, 0.0)))
        bmesh.ops.create_cone(
            bm_iron, cap_ends=True, segments=10, radius1=0.070, radius2=0.040, depth=0.12,
            matrix=Matrix.Translation(p_foot + Vector((0, 0, 0.06)))
        )
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=10, radius1=0.028, radius2=0.026, depth=0.66,
            matrix=Matrix.Translation(p_foot + Vector((0, 0, 0.35)))
        )

    # Heavy beveled brass frame backing behind plaque
    bmesh.ops.create_cube(
        bm_brass, size=1.0,
        matrix=Matrix.Translation(pq_pos - pq_front * 0.032) @ pq_rot
        @ Matrix.Scale(pq_w + 0.08, 4, (1, 0, 0)) @ Matrix.Scale(0.055, 4, (0, 1, 0)) @ Matrix.Scale(pq_h + 0.08, 4, (0, 0, 1))
    )
    bm_pq = bmesh.new()
    uv_pq = bm_pq.loops.layers.uv.new("UVMap")
    _add_textured_quad(bm_pq, uv_pq, pq_pos + pq_front * 0.002, pq_right, pq_up, pq_w, pq_h)
    _make_obj("Plaque_SkyConservatory", bm_pq, mats["plaque_conservatory"], col, smooth=False)

    # Machined gears use flat shading (`smooth=False`) with sharp crisp involute teeth!
    _make_obj("Clockwork_GearsBrass", bm_gear_brass, mats["brass"], col, smooth=False)
    _make_obj("Clockwork_GearsBrassAged", bm_gear_aged, mats["brass_aged"], col, smooth=False)
    _make_obj("Clockwork_GearsCopper", bm_gear_copper, mats["copper"], col, smooth=False)
    _make_obj("Clockwork_GearsIron", bm_gear_iron, mats["iron"], col, smooth=False)

    _make_obj("Clockwork_BrassPolished", bm_brass, mats["brass"], col, smooth=True)
    _make_obj("Clockwork_CopperBoilerPipes", bm_copper, mats["copper"], col, smooth=True)
    _make_obj("Clockwork_CastIron", bm_iron, mats["iron"], col, smooth=True)
    _make_obj("Clockwork_RedValves", bm_red, mats["valve_red"], col, smooth=True)
    _make_obj("Boiler_FireboxGlow", bm_fire, mats["firebox"], col, smooth=True)
    _make_obj("Smokestack_SteamPuffs", bm_steam, mats["steam"], col, smooth=True)
