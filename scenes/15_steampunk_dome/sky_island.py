"""Floating Sky-Island Cutaway Rock Base, Brass Retaining Rings, Underside Levitation Fins,
Hanging Iron Anchor Chains, Luminous Cumulus Clouds, Promenade Cedar Deck, Brass Compass Rose,
and Wrought-Iron Filigree Railings for Diorama #9.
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


def _rock_radius(z: float, angle: float) -> float:
    """Analytical organic profile of the inverted-cone floating sky-island rock.
    Deck level Z = 0.40, tapers down dramatically to craggy spires at Z = -4.25.
    """
    t = max(0.0, min(1.0, (z + 4.25) / 4.65))
    # Dramatic sculpted inverted-cone profile hugging the promenade deck tightly (no flat wide rim!)
    base_r = 4.72 * (t ** 0.68)
    # Terraced cliff ledges + dramatic angular crags
    strata = 0.24 * math.sin(z * 4.8 + 0.6 * math.cos(angle * 3.0)) * (0.20 + 0.80 * t)
    ridge = (
        0.30 * math.sin(angle * 5.0 + 0.8 * z)
        + 0.18 * math.cos(angle * 9.0 - 1.3 * z)
        + 0.11 * math.sin(angle * 13.0 + 2.1 * z)
    ) * (0.25 + 0.75 * math.sin(t * math.pi))
    return max(0.08, base_r + strata + ridge)


def build_floating_rock(mats, col):
    """Sculpted inverted-cone floating rocky sky-island + organic mossy cliff rim + hanging ivy."""
    bm = bmesh.new()
    n_z = 36
    n_seg = 64
    z_top = 0.34
    z_bot = -4.25

    rings = []
    for iz in range(n_z):
        frac = iz / (n_z - 1)
        z = z_bot + frac * (z_top - z_bot)
        ring = []
        for iseg in range(n_seg):
            ang = (iseg / n_seg) * 2.0 * math.pi
            r = _rock_radius(z, ang)
            if iz == 0:
                r = 0.06
            v = bm.verts.new((r * math.cos(ang), r * math.sin(ang), z))
            ring.append(v)
        rings.append(ring)

    for iz in range(n_z - 1):
        r0 = rings[iz]
        r1 = rings[iz + 1]
        for iseg in range(n_seg):
            jn = (iseg + 1) % n_seg
            bm.faces.new((r0[iseg], r0[jn], r1[jn], r1[iseg]))

    v_top_c = bm.verts.new((0.0, 0.0, z_top))
    v_bot_c = bm.verts.new((0.0, 0.0, z_bot - 0.22))
    for iseg in range(n_seg):
        jn = (iseg + 1) % n_seg
        bm.faces.new((rings[-1][iseg], rings[-1][jn], v_top_c))
        bm.faces.new((rings[0][jn], rings[0][iseg], v_bot_c))

    _make_obj("SkyIsland_RockCore", bm, mats["rock"], col, smooth=False)

    # Dramatic jutting craggy rock spires & overhanging ledges clinging to the inverted rock cone
    bm_sp = bmesh.new()
    spire_specs = [
        (3.1, -2.1, -1.55, 0.68, 1.85, 0.18, -0.10),
        (-3.3, 1.4, -1.45, 0.62, 1.75, -0.15, 0.12),
        (1.5, 3.4, -1.75, 0.66, 1.90, 0.12, 0.14),
        (-1.4, -3.2, -1.85, 0.60, 1.75, -0.10, -0.16),
        (0.4, -0.4, -3.75, 0.62, 1.55, 0.06, -0.05),
        (-2.2, -2.5, -2.45, 0.52, 1.50, -0.12, -0.10),
        (2.4, -0.6, -2.55, 0.54, 1.60, 0.10, -0.08),
    ]
    for sx, sy, sz, rad, hgt, rx, ry in spire_specs:
        ret = bmesh.ops.create_cone(
            bm_sp, cap_ends=True, cap_tris=False, segments=8, radius1=0.05, radius2=rad, depth=hgt
        )
        rng = random.Random(int((sx + sy * 10) * 100))
        mat_xform = Matrix.Translation((sx, sy, sz)) @ Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(ry, 4, "Y")
        for v in ret["verts"]:
            v.co.x *= rng.uniform(0.80, 1.20)
            v.co.y *= rng.uniform(0.80, 1.20)
            v.co = mat_xform @ v.co
    _make_obj("SkyIsland_RockSpires", bm_sp, mats["rock"], col, smooth=False)

    # Narrower, natural sculpted mossy rim hugging cliff lip — SKIPPING pier mouth (195..238 deg) so zero green clips pier!
    bm_m = bmesh.new()
    n_m = 72
    for i in range(n_m):
        deg0 = (i / n_m) * 360.0
        deg1 = ((i + 1) / n_m) * 360.0
        mid_deg = 0.5 * (deg0 + deg1)
        if 194.0 <= mid_deg <= 240.0:
            continue
        a0, a1 = math.radians(deg0), math.radians(deg1)
        r_in = 4.46
        r_out0 = max(4.66, _rock_radius(0.28, a0) + 0.06)
        r_out1 = max(4.66, _rock_radius(0.28, a1) + 0.06)
        z_lip0 = 0.37 + 0.03 * math.sin(a0 * 11.0)
        z_lip1 = 0.37 + 0.03 * math.sin(a1 * 11.0)
        z_drop0 = 0.06 + 0.11 * math.sin(a0 * 7.0)
        z_drop1 = 0.06 + 0.11 * math.sin(a1 * 7.0)
        v0 = bm_m.verts.new((r_in * math.cos(a0), r_in * math.sin(a0), 0.38))
        v1 = bm_m.verts.new((r_in * math.cos(a1), r_in * math.sin(a1), 0.38))
        v2 = bm_m.verts.new((r_out1 * math.cos(a1), r_out1 * math.sin(a1), z_lip1))
        v3 = bm_m.verts.new((r_out0 * math.cos(a0), r_out0 * math.sin(a0), z_lip0))
        v4 = bm_m.verts.new(((r_out0 + 0.04) * math.cos(a0), (r_out0 + 0.04) * math.sin(a0), z_drop0))
        v5 = bm_m.verts.new(((r_out1 + 0.04) * math.cos(a1), (r_out1 + 0.04) * math.sin(a1), z_drop1))
        bm_m.faces.new((v0, v1, v2, v3))
        bm_m.faces.new((v3, v2, v5, v4))
    _make_obj("SkyIsland_MossRim", bm_m, mats["moss"], col, smooth=True)

    # Cascading hanging cliffside ivy vines draping gracefully over the rock lip
    bm_vine = bmesh.new()
    rng = random.Random(909)
    for k in range(28):
        ang = (k / 28.0) * 2.0 * math.pi + rng.uniform(-0.08, 0.08)
        # Skip right where dock braces mount
        if -2.75 < (ang - 2 * math.pi if ang > math.pi else ang) < -2.15:
            continue
        length = rng.uniform(0.65, 1.75)
        n_leaves = int(length * 9)
        for j in range(n_leaves):
            frac = j / max(1, n_leaves - 1)
            z = 0.34 - frac * length
            r = _rock_radius(z, ang) + 0.11 + 0.04 * math.sin(frac * 5.0)
            ang_j = ang + 0.03 * math.sin(j * 1.1)
            pos = Vector((r * math.cos(ang_j), r * math.sin(ang_j), z))
            # Small diamond leaf quad
            sz = rng.uniform(0.065, 0.115) * (1.0 - 0.35 * frac)
            out_dir = Vector((math.cos(ang_j), math.sin(ang_j), -0.35)).normalized()
            tan_dir = Vector((-math.sin(ang_j), math.cos(ang_j), 0.0))
            down_dir = Vector((0.0, 0.0, -1.0))
            p0 = pos
            p1 = pos + tan_dir * sz + out_dir * (sz * 0.4) + down_dir * (sz * 0.5)
            p2 = pos + down_dir * (sz * 1.4) + out_dir * (sz * 0.5)
            p3 = pos - tan_dir * sz + out_dir * (sz * 0.4) + down_dir * (sz * 0.5)
            vs = [bm_vine.verts.new(p) for p in (p0, p1, p2, p3)]
            bm_vine.faces.new(vs)
    _make_obj("SkyIsland_HangingIvy", bm_vine, mats["leaf_fern"], col, smooth=True)


def build_brass_retaining_rings_and_underside(mats, col):
    """Heavy riveted brass retaining rings, meridian cradle ribs, underside aether thruster core & stabilizer propeller fins."""
    bm_brass = bmesh.new()
    bm_iron = bmesh.new()
    bm_canvas = bmesh.new()

    ring_specs = [
        (-0.22, 0.24, 0.14),  # (z, height, radial_thickness)
        (-1.25, 0.20, 0.13),
        (-2.22, 0.18, 0.12),
    ]
    n_seg = 64
    for rz, rh, rth in ring_specs:
        # Compute outer radius hugging max rock radius at this z
        max_r = max(_rock_radius(rz, (i / n_seg) * 2 * math.pi) for i in range(n_seg)) + 0.14
        r_in = max_r - rth
        r_out = max_r
        z0 = rz - rh / 2
        z1 = rz + rh / 2

        ring_v = []
        for i in range(n_seg):
            ang = (i / n_seg) * 2 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            v_in_b = bm_brass.verts.new((r_in * ca, r_in * sa, z0))
            v_out_b = bm_brass.verts.new((r_out * ca, r_out * sa, z0))
            v_out_t = bm_brass.verts.new((r_out * ca, r_out * sa, z1))
            v_in_t = bm_brass.verts.new((r_in * ca, r_in * sa, z1))
            ring_v.append((v_in_b, v_out_b, v_out_t, v_in_t))

        for i in range(n_seg):
            jn = (i + 1) % n_seg
            a = ring_v[i]
            b = ring_v[jn]
            bm_brass.faces.new((a[1], b[1], b[2], a[2]))  # outer
            bm_brass.faces.new((a[2], b[2], b[3], a[3]))  # top
            bm_brass.faces.new((b[0], a[0], a[3], b[3]))  # inner
            bm_brass.faces.new((b[1], a[1], a[0], b[0]))  # bottom

        # Rivets around the brass ring!
        n_rivets = 32
        for ir in range(n_rivets):
            ang = (ir / n_rivets) * 2 * math.pi
            pos = Vector(((r_out + 0.015) * math.cos(ang), (r_out + 0.015) * math.sin(ang), rz))
            bmesh.ops.create_icosphere(
                bm_iron, subdivisions=1, radius=0.036, matrix=Matrix.Translation(pos)
            )

    # 8 Curved Vertical Brass Meridian Cradle Ribs connecting the rings down to the bottom nozzle
    r_levels = [
        (0.28, 4.78),
        (-0.22, max(_rock_radius(-0.22, a) for a in [i * 0.2 for i in range(32)]) + 0.14),
        (-1.25, max(_rock_radius(-1.25, a) for a in [i * 0.2 for i in range(32)]) + 0.14),
        (-2.22, max(_rock_radius(-2.22, a) for a in [i * 0.2 for i in range(32)]) + 0.14),
        (-3.12, 1.15),
    ]
    for k in range(8):
        ang = (k / 8.0) * 2 * math.pi + math.pi / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        rib_w = 0.09
        rib_t = 0.11
        prof_rings = []
        for pz, pr in r_levels:
            c0 = Vector((pr * ca, pr * sa, pz))
            c_in = Vector(((pr - rib_t) * ca, (pr - rib_t) * sa, pz))
            tvec = Vector((tx * rib_w, ty * rib_w, 0.0))
            vs = [
                bm_brass.verts.new(c_in - tvec),
                bm_brass.verts.new(c0 - tvec),
                bm_brass.verts.new(c0 + tvec),
                bm_brass.verts.new(c_in + tvec),
            ]
            prof_rings.append(vs)
        for j in range(len(prof_rings) - 1):
            a = prof_rings[j]
            b = prof_rings[j + 1]
            for s in range(4):
                sn = (s + 1) % 4
                bm_brass.faces.new((a[s], a[sn], b[sn], b[s]))

    # Underside Brass Levitation Thruster Nozzle & Gimbal Ring (Z = -4.15..-3.35)
    bmesh.ops.create_cone(
        bm_brass,
        cap_ends=True,
        segments=24,
        radius1=0.72,
        radius2=1.22,
        depth=0.62,
        matrix=Matrix.Translation((0.0, 0.0, -3.65)),
    )
    bmesh.ops.create_cone(
        bm_iron,
        cap_ends=True,
        segments=24,
        radius1=0.58,
        radius2=0.84,
        depth=0.28,
        matrix=Matrix.Translation((0.0, 0.0, -4.02)),
    )

    # Glowing Laputa Aether Levitation Crystal Core nestled inside the bottom nozzle
    bm_core = bmesh.new()
    bmesh.ops.create_icosphere(
        bm_core, subdivisions=2, radius=0.56, matrix=Matrix.Translation((0.0, 0.0, -4.12)) @ Matrix.Scale(1.30, 4, (0, 0, 1))
    )
    _make_obj("SkyIsland_AetherCore", bm_core, mats["aether_core"], col, smooth=True)

    # 4 Underside Steampunk Brass & Canvas Stabilizer Fins + Twin-Blade Brass Propellers!
    for k in range(4):
        ang = math.radians(38 + k * 90)
        ca, sa = math.cos(ang), math.sin(ang)
        z_fin = -1.95
        r_start = 2.10
        r_end = 3.85

        # Heavy brass mounting strut + fin ribs
        rot_z = Matrix.Rotation(ang, 4, "Z")
        bmesh.ops.create_cube(
            bm_brass,
            size=1.0,
            matrix=Matrix.Translation(((r_start + r_end) * 0.5 * ca, (r_start + r_end) * 0.5 * sa, z_fin))
            @ rot_z
            @ Matrix.Scale(r_end - r_start, 4, (1, 0, 0))
            @ Matrix.Scale(0.11, 4, (0, 1, 0))
            @ Matrix.Scale(0.11, 4, (0, 0, 1)),
        )
        # Diagonal under-brace
        bmesh.ops.create_cube(
            bm_iron,
            size=1.0,
            matrix=Matrix.Translation((2.45 * ca, 2.45 * sa, z_fin - 0.38))
            @ rot_z
            @ Matrix.Rotation(math.radians(-26), 4, "Y")
            @ Matrix.Scale(1.65, 4, (1, 0, 0))
            @ Matrix.Scale(0.07, 4, (0, 1, 0))
            @ Matrix.Scale(0.07, 4, (0, 0, 1)),
        )
        # Sculpted horizontal canvas stabilizer fin wing
        pts_local = [
            Vector((r_start + 0.15, -0.42, 0.0)),
            Vector((r_end - 0.15, -0.26, 0.04)),
            Vector((r_end + 0.08, 0.0, 0.06)),
            Vector((r_end - 0.15, 0.26, 0.04)),
            Vector((r_start + 0.15, 0.42, 0.0)),
        ]
        # Give fin subtle thickness (top & bottom faces)
        top_vs = []
        bot_vs = []
        for p in pts_local:
            wp = rot_z @ p + Vector((0, 0, z_fin))
            top_vs.append(bm_canvas.verts.new(wp + Vector((0, 0, 0.022))))
            bot_vs.append(bm_canvas.verts.new(wp - Vector((0, 0, 0.022))))
        bm_canvas.faces.new(top_vs)
        bm_canvas.faces.new(list(reversed(bot_vs)))
        for idx in range(len(top_vs)):
            jn = (idx + 1) % len(top_vs)
            bm_canvas.faces.new((bot_vs[idx], bot_vs[jn], top_vs[jn], top_vs[idx]))

        # Spinning downward brass levitation propeller pod at tip of each fin!
        pod_pos = Vector((r_end * ca, r_end * sa, z_fin - 0.14))
        bmesh.ops.create_cone(
            bm_brass,
            cap_ends=True,
            segments=16,
            radius1=0.14,
            radius2=0.18,
            depth=0.34,
            matrix=Matrix.Translation(pod_pos),
        )
        # 3 pitched brass propeller blades beneath each pod
        for ib in range(3):
            bang = ang + ib * (2 * math.pi / 3.0) + 0.4
            b_mat = (
                Matrix.Translation(pod_pos + Vector((0, 0, -0.18)))
                @ Matrix.Rotation(bang, 4, "Z")
                @ Matrix.Translation((0.30, 0.0, 0.0))
                @ Matrix.Rotation(math.radians(18), 4, "X")
                @ Matrix.Scale(0.55, 4, (1, 0, 0))
                @ Matrix.Scale(0.13, 4, (0, 1, 0))
                @ Matrix.Scale(0.025, 4, (0, 0, 1))
            )
            bmesh.ops.create_cube(bm_brass, size=1.0, matrix=b_mat)

    _make_obj("SkyIsland_BrassRingsAndFins", bm_brass, mats["brass"], col, smooth=True)
    _make_obj("SkyIsland_IronRivetsAndBraces", bm_iron, mats["iron"], col, smooth=True)
    _make_obj("SkyIsland_FinCanvas", bm_canvas, mats["canvas_cream"], col, smooth=False)


def _add_chain_link(bm: bmesh.types.BMesh, center: Vector, rot_z: float, link_h=0.19, link_w=0.105, wire_r=0.022):
    """True oval stadium chain link in bmesh."""
    n_path = 14
    n_prof = 6
    rot_m = Matrix.Rotation(rot_z, 4, "Z")
    pts = []
    for i in range(n_path):
        ang = (i / n_path) * 2.0 * math.pi
        # Stadium / elongated oval in X-Z plane
        px = (link_w * 0.5) * math.cos(ang)
        pz = (link_h * 0.5) * math.sin(ang)
        pts.append(Vector((px, 0.0, pz)))

    rings = []
    for i in range(n_path):
        p_prev = pts[(i - 1) % n_path]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n_path]
        tang = (p_next - p_prev).normalized()
        n1 = Vector((0.0, 1.0, 0.0))
        n2 = tang.cross(n1).normalized()
        ring = []
        for j in range(n_prof):
            pa = (j / n_prof) * 2.0 * math.pi
            off = (n1 * math.cos(pa) + n2 * math.sin(pa)) * wire_r
            wpos = center + (rot_m @ (p_curr + off))
            ring.append(bm.verts.new(wpos))
        rings.append(ring)

    for i in range(n_path):
        inext = (i + 1) % n_path
        for j in range(n_prof):
            jnext = (j + 1) % n_prof
            bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]))


def build_anchor_chains(mats, col):
    """4 heavy dark-iron hanging anchor chains with forged anchor flukes."""
    bm_chain = bmesh.new()
    bm_brass = bmesh.new()

    chain_specs = [
        # (angle_deg, n_links, has_anchor)
        (-52.0, 17, True),   # Front-right hero chain with forged anchor (cleanly framed!)
        (-95.0, 14, False),  # Front-center dangling chain
        (-16.0, 13, False),  # Right-side chain
        (-168.0, 15, True),  # Far-left under-dock anchor chain
    ]
    z_top = -0.30
    step_z = 0.145
    for ang_deg, n_links, has_anchor in chain_specs:
        ang = math.radians(ang_deg)
        r = _rock_radius(z_top, ang) + 0.24
        ax = r * math.cos(ang)
        ay = r * math.sin(ang)

        # Brass shackle mount on Ring 1
        bmesh.ops.create_icosphere(
            bm_brass, subdivisions=2, radius=0.09, matrix=Matrix.Translation((ax, ay, z_top + 0.06))
        )

        # Slight wind sway curve as the chain hangs into the sky!
        for k in range(n_links):
            sway_x = 0.14 * ((k / max(1, n_links)) ** 1.8)
            sway_y = -0.05 * ((k / max(1, n_links)) ** 1.6)
            pos = Vector((ax + sway_x, ay + sway_y, z_top - 0.08 - k * step_z))
            rot_z = ang + (math.pi / 2.0 if k % 2 == 1 else 0.0)
            _add_chain_link(bm_chain, pos, rot_z)

        if has_anchor:
            end_pos = Vector((ax + 0.14, ay - 0.05, z_top - 0.08 - n_links * step_z - 0.18))
            rot_m = Matrix.Rotation(ang + 0.4, 4, "Z")
            # Vertical shank
            bmesh.ops.create_cone(
                bm_chain, cap_ends=True, segments=8, radius1=0.045, radius2=0.032, depth=0.62,
                matrix=Matrix.Translation(end_pos)
            )
            # Crossbar stock near top
            bmesh.ops.create_cube(
                bm_chain, size=1.0,
                matrix=Matrix.Translation(end_pos + Vector((0, 0, 0.20))) @ rot_m
                @ Matrix.Scale(0.46, 4, (1, 0, 0)) @ Matrix.Scale(0.055, 4, (0, 1, 0)) @ Matrix.Scale(0.055, 4, (0, 0, 1))
            )
            # Curved flukes (V-arms at bottom)
            for side in (-1, 1):
                bmesh.ops.create_cube(
                    bm_chain, size=1.0,
                    matrix=Matrix.Translation(end_pos + rot_m @ Vector((side * 0.22, 0.0, -0.22)))
                    @ rot_m @ Matrix.Rotation(math.radians(side * 36), 4, "Y")
                    @ Matrix.Scale(0.46, 4, (1, 0, 0)) @ Matrix.Scale(0.06, 4, (0, 1, 0)) @ Matrix.Scale(0.08, 4, (0, 0, 1))
                )

    _make_obj("SkyIsland_AnchorChains", bm_chain, mats["iron"], col, smooth=True)
    _make_obj("SkyIsland_ChainShackles", bm_brass, mats["brass"], col, smooth=True)


def build_cumulus_clouds(mats, col):
    """Stylized Ghibli-inspired luminous billowing cumulus cloud puffs swirling around island underside."""
    bm = bmesh.new()
    # Carefully placed cloud banks framing the lower silhouette without obstructing front machinery or chains
    cloud_banks = [
        # (cx, cy, cz, scale_overall, seed)
        (-3.6, -1.6, -2.55, 1.15, 11),   # Left-front fluffy bank below dock
        (3.8, -2.3, -2.95, 1.25, 22),    # Right-front low cloud puff
        (0.6, -3.3, -3.95, 1.05, 33),    # Underneath lower-front cloud framing bottom tip
        (4.8, 1.6, -1.95, 1.45, 44),     # Far-right billowing mid-cloud
        (-4.9, 2.2, -1.85, 1.40, 55),    # Far-left back cloud behind boiler
        (1.2, 4.4, -2.45, 1.55, 66),     # Back cumulus cushion
        (-2.1, -4.2, -3.55, 0.92, 77),   # Delicate front-left drift wisp
        (2.8, -0.4, -3.80, 1.10, 88),    # Deep underside cloud bank
    ]
    for cx, cy, cz, sc, seed in cloud_banks:
        rng = random.Random(seed)
        # Each cloud bank is a sculpted cluster of 7 overlapping flattened-bottom puffs
        puff_offsets = [
            (0.0, 0.0, 0.12, 0.72),
            (-0.62, 0.14, 0.02, 0.56),
            (0.66, -0.10, 0.05, 0.58),
            (-0.28, -0.42, -0.02, 0.50),
            (0.32, 0.38, 0.04, 0.52),
            (0.05, 0.08, 0.40, 0.48),
            (-0.95, -0.08, -0.08, 0.40),
            (1.02, 0.12, -0.06, 0.42),
        ]
        for ox, oy, oz, rad in puff_offsets:
            px = cx + (ox + rng.uniform(-0.08, 0.08)) * sc
            py = cy + (oy + rng.uniform(-0.08, 0.08)) * sc
            pz = cz + (oz + rng.uniform(-0.05, 0.05)) * sc
            r_eff = rad * sc * rng.uniform(0.92, 1.08)
            ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r_eff)
            for v in ret["verts"]:
                # Flatten undersides slightly like real sunlit cumulus clouds!
                if v.co.z < 0.0:
                    v.co.z *= 0.52
                else:
                    v.co.z *= 0.86
                # Gentle organic pillow displacement
                n_val = math.sin(v.co.x * 3.1 + seed) * math.cos(v.co.y * 3.1 - seed) * 0.06 * r_eff
                v.co += v.co.normalized() * n_val
                v.co += Vector((px, py, pz))

    _make_obj("SkyIsland_CumulusClouds", bm, mats["cloud"], col, smooth=True)


def build_promenade_deck(mats, col):
    """Weathered cedar plank promenade deck, inlaid brass compass rose, filigree railings & brass streetlamps."""
    deck_z = 0.40
    deck_r = 4.48

    # 1. Cedar Plank Deck (individual bevel-gap planks clipped to circular deck radius!)
    bm_deck = bmesh.new()
    plank_w = 0.24
    gap = 0.012
    plank_h = 0.055
    n_planks = int((2.0 * deck_r) / plank_w) + 2
    for i in range(n_planks):
        y_c = -deck_r + (i + 0.5) * plank_w
        if abs(y_c) >= deck_r - 0.05:
            continue
        half_len = math.sqrt(max(0.01, deck_r * deck_r - y_c * y_c))
        # Split long planks into 2–3 staggered boards for realistic boardwalk joints
        n_boards = 3 if half_len > 2.4 else 2
        offset = (i % 3) * 0.45 - 0.45
        seg_len = (2.0 * half_len) / n_boards
        for b in range(n_boards):
            x0 = -half_len + b * seg_len + gap * 0.5
            x1 = -half_len + (b + 1) * seg_len - gap * 0.5
            if x1 - x0 < 0.08:
                continue
            y0 = y_c - (plank_w - gap) * 0.5
            y1 = y_c + (plank_w - gap) * 0.5
            # Slight natural height micro-variation
            dz = 0.0025 * math.sin(i * 1.9 + b * 2.7)
            bmesh.ops.create_cube(
                bm_deck,
                size=1.0,
                matrix=Matrix.Translation(((x0 + x1) * 0.5, (y0 + y1) * 0.5, deck_z - plank_h * 0.5 + dz))
                @ Matrix.Scale(x1 - x0, 4, (1, 0, 0))
                @ Matrix.Scale(y1 - y0, 4, (0, 1, 0))
                @ Matrix.Scale(plank_h, 4, (0, 0, 1)),
            )
    _make_obj("Promenade_CedarPlanks", bm_deck, mats["cedar"], col, smooth=False)

    # Outer brass deck rim curb ring
    bm_curb = bmesh.new()
    n_c = 64
    for i in range(n_c):
        a0 = (i / n_c) * 2 * math.pi
        a1 = ((i + 1) / n_c) * 2 * math.pi
        r_in = deck_r - 0.08
        r_out = deck_r + 0.10
        z0 = deck_z - 0.06
        z1 = deck_z + 0.035
        pts = [
            (r_in * math.cos(a0), r_in * math.sin(a0), z0),
            (r_out * math.cos(a0), r_out * math.sin(a0), z0),
            (r_out * math.cos(a0), r_out * math.sin(a0), z1),
            (r_in * math.cos(a0), r_in * math.sin(a0), z1),
            (r_in * math.cos(a1), r_in * math.sin(a1), z0),
            (r_out * math.cos(a1), r_out * math.sin(a1), z0),
            (r_out * math.cos(a1), r_out * math.sin(a1), z1),
            (r_in * math.cos(a1), r_in * math.sin(a1), z1),
        ]
        vs = [bm_curb.verts.new(p) for p in pts]
        bm_curb.faces.new((vs[1], vs[5], vs[6], vs[2]))
        bm_curb.faces.new((vs[2], vs[6], vs[7], vs[3]))
        bm_curb.faces.new((vs[3], vs[7], vs[4], vs[0]))
    _make_obj("Promenade_BrassCurb", bm_curb, mats["brass_aged"], col, smooth=True)

    # 2. Brass Compass Rose Floor Inlay Medallion at front-center plaza (0.45, -2.55, 0.408)
    cx, cy = 0.45, -2.55
    r_comp = 1.08
    bm_comp = bmesh.new()
    uv_layer = bm_comp.loops.layers.uv.new("UVMap")
    v_center = bm_comp.verts.new((cx, cy, deck_z + 0.012))
    ring_c = []
    n_disc = 48
    for i in range(n_disc):
        ang = (i / n_disc) * 2 * math.pi
        ring_c.append(bm_comp.verts.new((cx + r_comp * math.cos(ang), cy + r_comp * math.sin(ang), deck_z + 0.012)))
    for i in range(n_disc):
        jn = (i + 1) % n_disc
        f = bm_comp.faces.new((v_center, ring_c[i], ring_c[jn]))
        for loop in f.loops:
            dx = (loop.vert.co.x - cx) / (2.0 * r_comp) + 0.5
            dy = (loop.vert.co.y - cy) / (2.0 * r_comp) + 0.5
            loop[uv_layer].uv = (dx, dy)
    _make_obj("Promenade_CompassInlay", bm_comp, mats["compass_inlay"], col, smooth=False)

    # Raised beveled brass frame ring around the compass rose
    bm_cframe = bmesh.new()
    for i in range(n_disc):
        a0 = (i / n_disc) * 2 * math.pi
        a1 = ((i + 1) / n_disc) * 2 * math.pi
        r0, r1 = r_comp - 0.02, r_comp + 0.085
        z0, z1 = deck_z, deck_z + 0.032
        vs = [
            bm_cframe.verts.new((cx + r0 * math.cos(a0), cy + r0 * math.sin(a0), z1)),
            bm_cframe.verts.new((cx + r1 * math.cos(a0), cy + r1 * math.sin(a0), z0)),
            bm_cframe.verts.new((cx + r1 * math.cos(a1), cy + r1 * math.sin(a1), z0)),
            bm_cframe.verts.new((cx + r0 * math.cos(a1), cy + r0 * math.sin(a1), z1)),
        ]
        bm_cframe.faces.new(vs)
    _make_obj("Promenade_CompassBezel", bm_cframe, mats["brass"], col, smooth=True)

    # 3. Ornate Wrought-Iron & Brass Filigree Perimeter Railings (leaving clear opening for Airship Dock!)
    bm_rail_iron = bmesh.new()
    bm_rail_brass = bmesh.new()
    n_bays = 28
    r_rail = deck_r - 0.05
    rail_h = 0.82

    # Gap for airship docking pier: angles between 202 deg and 240 deg (front-left dock mouth)
    def in_dock_gap(deg):
        d = deg % 360.0
        return 198.0 <= d <= 238.0

    for i in range(n_bays):
        deg0 = (i / n_bays) * 360.0
        deg1 = ((i + 1) / n_bays) * 360.0
        mid_deg = 0.5 * (deg0 + deg1)
        if in_dock_gap(mid_deg):
            continue
        a0, a1 = math.radians(deg0), math.radians(deg1)
        p0 = Vector((r_rail * math.cos(a0), r_rail * math.sin(a0), deck_z))
        p1 = Vector((r_rail * math.cos(a1), r_rail * math.sin(a1), deck_z))
        seg_vec = p1 - p0
        seg_len = seg_vec.length
        seg_mid = 0.5 * (p0 + p1)
        seg_ang = math.atan2(seg_vec.y, seg_vec.x)

        # Corner turned brass post at p0
        bmesh.ops.create_cone(
            bm_rail_brass, cap_ends=True, segments=10, radius1=0.042, radius2=0.034, depth=rail_h + 0.08,
            matrix=Matrix.Translation(p0 + Vector((0, 0, (rail_h + 0.08) * 0.5)))
        )
        bmesh.ops.create_icosphere(
            bm_rail_brass, subdivisions=2, radius=0.052,
            matrix=Matrix.Translation(p0 + Vector((0, 0, rail_h + 0.12)))
        )

        # Top brass handrail & lower wrought-iron rail
        for z_bar, bm_t, rad in [(rail_h, bm_rail_brass, 0.028), (rail_h - 0.14, bm_rail_iron, 0.018), (0.14, bm_rail_iron, 0.020)]:
            bmesh.ops.create_cube(
                bm_t, size=1.0,
                matrix=Matrix.Translation(seg_mid + Vector((0, 0, z_bar)))
                @ Matrix.Rotation(seg_ang, 4, "Z")
                @ Matrix.Scale(seg_len, 4, (1, 0, 0))
                @ Matrix.Scale(rad * 2, 4, (0, 1, 0))
                @ Matrix.Scale(rad * 2, 4, (0, 0, 1)),
            )

        # Vertical wrought-iron balusters + Victorian circular filigree medallion inside each bay
        for frac in (0.20, 0.40, 0.60, 0.80):
            bp = p0.lerp(p1, frac)
            bmesh.ops.create_cone(
                bm_rail_iron, cap_ends=True, segments=6, radius1=0.014, radius2=0.014, depth=rail_h - 0.16,
                matrix=Matrix.Translation(bp + Vector((0, 0, 0.14 + (rail_h - 0.16) * 0.5)))
            )
        # Decorative brass ring scroll in bay center
        ring_c = seg_mid + Vector((0, 0, 0.46))
        rot_seg = Matrix.Rotation(seg_ang, 4, "Z")
        for s in range(12):
            sa0 = (s / 12.0) * 2 * math.pi
            sa1 = ((s + 1) / 12.0) * 2 * math.pi
            q0 = ring_c + rot_seg @ Vector((0.15 * math.cos(sa0), 0.0, 0.15 * math.sin(sa0)))
            q1 = ring_c + rot_seg @ Vector((0.15 * math.cos(sa1), 0.0, 0.15 * math.sin(sa1)))
            qmid = 0.5 * (q0 + q1)
            qdir = q1 - q0
            bmesh.ops.create_cube(
                bm_rail_brass, size=1.0,
                matrix=Matrix.Translation(qmid) @ rot_seg
                @ Matrix.Rotation(-math.atan2(qdir.z, math.hypot(qdir.x, qdir.y)), 4, "Y")
                @ Matrix.Scale(qdir.length + 0.01, 4, (1, 0, 0))
                @ Matrix.Scale(0.024, 4, (0, 1, 0))
                @ Matrix.Scale(0.024, 4, (0, 0, 1)),
            )

    _make_obj("Promenade_IronRailings", bm_rail_iron, mats["iron"], col, smooth=True)
    _make_obj("Promenade_BrassRailings", bm_rail_brass, mats["brass"], col, smooth=True)

    # 4. Victorian Brass Promenade Streetlamps (warm golden glow along the deck!)
    bm_lp_iron = bmesh.new()
    bm_lp_brass = bmesh.new()
    bm_lp_glow = bmesh.new()

    lamp_positions = [
        (3.45, -2.35),   # Front-right promenade
        (1.65, -3.88),   # Front-right-center near compass rose (clear of close1!)
        (-3.28, -2.80),  # Beside airship dock entry right (100% clear of close1 & close2!)
        (3.85, 1.45),    # Right side of conservatory
        (-3.95, -1.55),  # Beside airship dock entry left
    ]
    for lx, ly in lamp_positions:
        # Base pedestal + tall fluted cast-iron post
        bmesh.ops.create_cone(
            bm_lp_iron, cap_ends=True, segments=10, radius1=0.14, radius2=0.075, depth=0.38,
            matrix=Matrix.Translation((lx, ly, deck_z + 0.19))
        )
        bmesh.ops.create_cone(
            bm_lp_iron, cap_ends=True, segments=10, radius1=0.052, radius2=0.036, depth=1.82,
            matrix=Matrix.Translation((lx, ly, deck_z + 1.28))
        )
        # Decorative brass collar & lantern base
        z_lan = deck_z + 2.28
        bmesh.ops.create_cone(
            bm_lp_brass, cap_ends=True, segments=8, radius1=0.06, radius2=0.16, depth=0.14,
            matrix=Matrix.Translation((lx, ly, z_lan - 0.10))
        )
        # Glowing hexagonal amber lantern glass
        bmesh.ops.create_cone(
            bm_lp_glow, cap_ends=True, segments=6, radius1=0.12, radius2=0.15, depth=0.30,
            matrix=Matrix.Translation((lx, ly, z_lan + 0.11))
        )
        # Stepped brass lantern hood & finial spire
        bmesh.ops.create_cone(
            bm_lp_brass, cap_ends=True, segments=6, radius1=0.22, radius2=0.03, depth=0.22,
            matrix=Matrix.Translation((lx, ly, z_lan + 0.36))
        )
        bmesh.ops.create_icosphere(
            bm_lp_brass, subdivisions=2, radius=0.04,
            matrix=Matrix.Translation((lx, ly, z_lan + 0.50))
        )

    _make_obj("Promenade_LampPostsIron", bm_lp_iron, mats["iron"], col, smooth=True)
    _make_obj("Promenade_LampHoodsBrass", bm_lp_brass, mats["brass"], col, smooth=True)
    _make_obj("Promenade_LampGlow", bm_lp_glow, mats["porthole_glow"], col, smooth=False)

    # 5. Charming Victorian Park Bench & Potted Shrubs on Front-Right Promenade (2.95, -1.35)
    bm_bw = bmesh.new()
    bm_bi = bmesh.new()
    bx, by, bang = 3.05, -1.55, math.radians(125)
    rm = Matrix.Translation((bx, by, deck_z)) @ Matrix.Rotation(bang, 4, "Z")
    # Slatted mahogany seat & backrest
    for s in range(4):
        bmesh.ops.create_cube(
            bm_bw, size=1.0,
            matrix=rm @ Matrix.Translation((0.0, -0.14 + s * 0.095, 0.38))
            @ Matrix.Scale(1.18, 4, (1, 0, 0)) @ Matrix.Scale(0.075, 4, (0, 1, 0)) @ Matrix.Scale(0.032, 4, (0, 0, 1))
        )
    for s in range(3):
        bmesh.ops.create_cube(
            bm_bw, size=1.0,
            matrix=rm @ Matrix.Translation((0.0, 0.22 + s * 0.025, 0.52 + s * 0.11))
            @ Matrix.Rotation(math.radians(-14), 4, "X")
            @ Matrix.Scale(1.18, 4, (1, 0, 0)) @ Matrix.Scale(0.032, 4, (0, 1, 0)) @ Matrix.Scale(0.085, 4, (0, 0, 1))
        )
    # Cast-iron bench side frames
    for sx in (-0.48, 0.48):
        bmesh.ops.create_cube(
            bm_bi, size=1.0,
            matrix=rm @ Matrix.Translation((sx, 0.0, 0.19))
            @ Matrix.Scale(0.045, 4, (1, 0, 0)) @ Matrix.Scale(0.46, 4, (0, 1, 0)) @ Matrix.Scale(0.38, 4, (0, 0, 1))
        )
        bmesh.ops.create_cube(
            bm_bi, size=1.0,
            matrix=rm @ Matrix.Translation((sx, 0.24, 0.56))
            @ Matrix.Rotation(math.radians(-14), 4, "X")
            @ Matrix.Scale(0.045, 4, (1, 0, 0)) @ Matrix.Scale(0.045, 4, (0, 1, 0)) @ Matrix.Scale(0.44, 4, (0, 0, 1))
        )
    _make_obj("Promenade_BenchWood", bm_bw, mats["mahogany"], col, smooth=False)
    _make_obj("Promenade_BenchIron", bm_bi, mats["iron"], col, smooth=True)


def build_sky_island(mats, col):
    build_floating_rock(mats, col)
    build_brass_retaining_rings_and_underside(mats, col)
    build_anchor_chains(mats, col)
    build_cumulus_clouds(mats, col)
    build_promenade_deck(mats, col)
