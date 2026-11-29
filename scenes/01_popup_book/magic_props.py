"""Magical Floating Elements (Separate Named Objects for Future Animation) & Grounded Storybook Micro-Props.

Distinct named objects:
- Floating_Pages_Spiral: 26 individually curved & twisted UV-mapped parchment pages spiraling upward
- Origami_Paper_Birds: 6 sculpted folded paper cranes gliding near the upper oak crown & tower spire
- Magic_Firefly_Motes: 48 warm golden luminous fireflies hovering across brook, bridge, treehouse & spire
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

from open_book_base import (
    book_surface_z,
    book_surface_normal,
    link_obj,
    set_smooth,
    add_box,
    add_tube,
)


def _ensure_clear_of_structures(px, py, pz):
    """Push any floating page cleanly outside Tower, Spire, Telescope, Bridge, Signboard & Treehouse volumes."""
    # 1) Keep clear of Observatory Library Tower & Crooked Spire centered at (3.18, 0.42)
    tx, ty = 3.18, 0.42
    if pz >= 2.2:
        if pz < 8.15:
            # Tower walls max radius ~1.72 -> enforce strict >= 2.38 clearance!
            min_r = 2.38
            cx_t, cy_t = tx, ty
        else:
            # Crooked spire tapers upward from r=1.55 at z=8.15 to r=0.10 at z=10.50
            u_sp = min(1.0, max(0.0, (pz - 8.15) / 2.35))
            bend = (u_sp ** 2.0) * 0.44
            cx_t, cy_t = tx - bend, ty - bend * 0.22
            min_r = 1.62 * (1.0 - u_sp * 0.85) + 0.62
        dx, dy = px - cx_t, py - cy_t
        dist = math.hypot(dx, dy)
        if dist < min_r:
            if dist < 1e-4:
                dx, dy, dist = -1.0, -1.0, math.sqrt(2.0)
            px = cx_t + (dx / dist) * min_r
            py = cy_t + (dy / dist) * min_r

    # 2) Keep clear of Brass Telescope protruding front-left at (z in [6.8, 8.6], azimuth -118 deg)
    if 6.7 <= pz <= 8.7 and 1.2 <= px <= 3.1 and -1.8 <= py <= 0.4:
        px -= 0.72
        pz += 0.42

    # 3) Keep clear of Footbridge, Bridge Lanterns & Signboard plaque in front canyon!
    if -2.65 <= px <= 2.45 and -2.65 <= py <= -0.35 and pz < 3.45:
        pz = 3.45 + 0.25 * abs(px)

    # 4) Keep clear of Left Garden Lantern (-2.65, -2.02, z < 3.4) and Oak Treehouse core (-3.28, 0.35)
    if math.hypot(px - (-2.65), py - (-2.02)) < 0.75 and pz < 3.45:
        px += 0.68
        pz += 0.55

    return px, py, pz


def build_floating_pages_spiral(col, mats):
    """Build 26 individually bent/curved cream parchment pages spiraling organically with ZERO clipping."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rng = random.Random(1212)

    num_pages = 26
    nu, nv = 8, 8
    thk = 0.010

    for idx in range(num_pages):
        t = idx / (num_pages - 1)  # 0.0 .. 1.0
        if t < 0.34:
            # Phase 1: Rises gracefully from open front-center-left book spread over the arched bridge!
            u = t / 0.34
            px = -1.45 + 2.95 * u + 0.42 * math.sin(u * math.pi * 1.2)
            py = -2.45 + 2.20 * u + 0.35 * math.cos(u * math.pi * 1.1)
            pz = 3.10 + 2.05 * (u ** 1.05)
        else:
            # Phase 2: Wide, heroic collision-free ascending spiral around Observatory Library Tower & Spire!
            u = (t - 0.34) / 0.66
            theta = math.radians(-148.0 + u * 645.0)
            rad = 2.68 * (1.0 - 0.44 * u) + 0.16 * math.sin(u * math.pi * 3.0)
            px = 3.18 + math.cos(theta) * rad
            py = 0.42 + math.sin(theta) * rad
            pz = 5.05 + 5.15 * u

        px, py, pz = _ensure_clear_of_structures(px, py, pz)

        pw = rng.uniform(0.36, 0.50) * (1.04 - 0.24 * t)
        ph = pw * rng.uniform(1.28, 1.42)

        yaw = math.radians(-25 + idx * 37) + rng.uniform(-0.30, 0.30)
        pitch = rng.uniform(-0.50, 0.52)
        roll = rng.uniform(-0.55, 0.55)
        rot_m = Euler((pitch, roll, yaw), "XYZ").to_matrix().to_4x4()
        center = Vector((px, py, pz))

        # Organic S-wave / wind-cupped curvature parameters per sheet
        arch_amp = rng.uniform(0.06, 0.13) * (1 if idx % 2 == 0 else -1)
        twist_amp = rng.uniform(-0.14, 0.14)
        cup_amp = rng.uniform(0.04, 0.09)

        top_g, bot_g = [], []
        for iv in range(nv + 1):
            tv = iv / nv
            ly = (tv - 0.5) * ph
            rt, rb = [], []
            for iu in range(nu + 1):
                tu = iu / nu
                lx = (tu - 0.5) * pw
                # Double-curved fluttering parchment deformation!
                lz = (
                    arch_amp * math.sin(tv * math.pi)
                    + cup_amp * math.cos((tu - 0.5) * math.pi)
                    + twist_amp * (tu - 0.5) * (tv - 0.5) * 2.2
                )
                p_top = center + (rot_m @ Vector((lx, ly, lz + thk * 0.5)))
                p_bot = center + (rot_m @ Vector((lx, ly, lz - thk * 0.5)))
                rt.append(bm.verts.new(p_top))
                rb.append(bm.verts.new(p_bot))
            top_g.append(rt)
            bot_g.append(rb)

        for iv in range(nv):
            for iu in range(nu):
                ft = bm.faces.new((top_g[iv][iu], top_g[iv][iu + 1], top_g[iv + 1][iu + 1], top_g[iv + 1][iu]))
                fb = bm.faces.new((bot_g[iv][iu + 1], bot_g[iv][iu], bot_g[iv + 1][iu], bot_g[iv + 1][iu + 1]))
                for f in (ft, fb):
                    f.material_index = 0
                    for li, lp in enumerate(f.loops):
                        lp[uv_layer].uv = ((iu + (1 if li in (1, 2) else 0)) / nu,
                                           (iv + (1 if li in (2, 3) else 0)) / nv)
        # Close outer edges thinly
        for iu in range(nu):
            bm.faces.new((bot_g[0][iu], bot_g[0][iu + 1], top_g[0][iu + 1], top_g[0][iu]))
            bm.faces.new((top_g[nv][iu], top_g[nv][iu + 1], bot_g[nv][iu + 1], bot_g[nv][iu]))
        for iv in range(nv):
            bm.faces.new((top_g[iv][0], top_g[iv + 1][0], bot_g[iv + 1][0], bot_g[iv][0]))
            bm.faces.new((bot_g[iv][nu], bot_g[iv + 1][nu], top_g[iv + 1][nu], top_g[iv][nu]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Floating_Pages_Spiral_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, True)
    return link_obj("Floating_Pages_Spiral", mesh, col, mats["page_floating"])


def build_origami_paper_birds(col, mats):
    """Build 6 crisp sculpted folded origami paper cranes gliding around the upper oak crown & observatory spire."""
    bm = bmesh.new()
    # 6 charismatic gliding crane positions (well-framed in hero, close2 & alt!)
    # (pos, yaw_deg, pitch_deg, bank_deg, scale, wing_flap_z)
    bird_specs = [
        ((-1.55, -0.95, 7.65), -28, 12, -16, 1.05, 0.24),   # Gliding out from oak crown toward canyon
        ((-0.15, -0.55, 8.55), -15, 16, 14, 0.96, -0.10),   # Soaring high center between oak & spire!
        ((1.25, -1.35, 9.10), 22, 10, -20, 1.02, 0.26),     # Banking gracefully in front of blue spire!
        ((4.65, -0.75, 8.75), 118, 14, 18, 0.98, 0.18),     # Circling right side of observatory spire!
        ((3.35, 1.55, 9.85), 165, 8, -14, 0.90, -0.08),     # Gliding near gilded weathervane!
        ((-3.95, -0.90, 8.45), -52, 18, 16, 0.92, 0.22),    # Hovering above golden oak summit!
    ]

    for pos, yaw_d, pitch_d, bank_d, sc, w_z in bird_specs:
        rot = Euler((math.radians(pitch_d), math.radians(bank_d), math.radians(yaw_d)), "XYZ").to_matrix().to_4x4()
        xf = Matrix.Translation(pos) @ rot @ Matrix.Scale(sc, 4)

        def v(x, y, z):
            return bm.verts.new(xf @ Vector((x, y, z)))

        # Crisp geometric origami crane vertices (+Y is nose/forward, +X/-X are wings, +Z is dorsal ridge)
        # Central faceted diamond folded body
        b_front = v(0.0, 0.20, 0.02)
        b_back = v(0.0, -0.22, 0.02)
        b_top = v(0.0, 0.0, 0.13)
        b_bot = v(0.0, -0.02, -0.09)
        b_l = v(-0.11, 0.0, 0.02)
        b_r = v(0.11, 0.0, 0.02)

        # Swept origami folded wings (inner fold + outer angular wingtip!)
        wl_mid = v(-0.34, 0.04, 0.10 + w_z * 0.45)
        wl_tip = v(-0.62, -0.08, 0.06 + w_z)
        wl_tr = v(-0.28, -0.18, 0.05 + w_z * 0.30)

        wr_mid = v(0.34, 0.04, 0.10 + w_z * 0.45)
        wr_tip = v(0.62, -0.08, 0.06 + w_z)
        wr_tr = v(0.28, -0.18, 0.05 + w_z * 0.30)

        # Crisp folded crane neck & pointed beak
        n_mid = v(0.0, 0.36, 0.22)
        n_l = v(-0.032, 0.32, 0.17)
        n_r = v(0.032, 0.32, 0.17)
        beak = v(0.0, 0.50, 0.15)

        # Crisp upward folded origami tail
        t_tip = v(0.0, -0.48, 0.26)
        t_l = v(-0.036, -0.30, 0.12)
        t_r = v(0.036, -0.30, 0.12)

        # Build crisp origami triangles & quads (flat-shaded so every fold crease gleams in moonlight!)
        tris = [
            # Body octahedron
            (b_front, b_r, b_top), (b_r, b_back, b_top), (b_back, b_l, b_top), (b_l, b_front, b_top),
            (b_r, b_front, b_bot), (b_back, b_r, b_bot), (b_l, b_back, b_bot), (b_front, b_l, b_bot),
            # Left folded wing (double-sided crisp origami sheet with thin ridge fold)
            (b_front, b_l, wl_mid), (b_l, wl_tr, wl_mid), (b_l, b_back, wl_tr),
            (wl_mid, wl_tr, wl_tip),
            (b_l, b_front, wl_mid), (wl_tr, b_l, wl_mid), (b_back, b_l, wl_tr),
            (wl_tr, wl_mid, wl_tip),
            # Right folded wing
            (b_r, b_front, wr_mid), (wr_tr, b_r, wr_mid), (b_back, b_r, wr_tr),
            (wr_tr, wr_mid, wr_tip),
            (b_front, b_r, wr_mid), (b_r, wr_tr, wr_mid), (b_r, b_back, wr_tr),
            (wr_mid, wr_tr, wr_tip),
            # Neck & Head
            (b_front, b_r, n_r), (b_front, n_r, n_mid), (b_front, n_mid, n_l), (b_front, n_l, b_l),
            (n_mid, n_r, beak), (n_l, n_mid, beak), (n_r, n_l, beak),
            # Folded Tail
            (b_back, b_l, t_l), (b_back, t_l, t_tip), (b_back, t_tip, t_r), (b_back, t_r, b_r),
            (t_l, t_r, t_tip),
        ]
        for tri in tris:
            try:
                f = bm.faces.new(tri)
                f.material_index = 0
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Origami_Paper_Birds_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, False)  # Crisp folded paper facets!
    return link_obj("Origami_Paper_Birds", mesh, col, mats["origami"])


def build_magic_firefly_motes(col, mats):
    """Build 48 warm golden luminous firefly motes hovering around the brook, treehouse, canopy & spire."""
    bm = bmesh.new()
    rng = random.Random(2026)

    mote_positions = []
    # 1) 14 Fireflies hovering over the glowing turquoise spine brook & arched footbridge
    for _ in range(14):
        x = rng.uniform(-1.35, 1.35)
        y = rng.uniform(-3.45, 2.65)
        z = book_surface_z(x, y) + rng.uniform(0.35, 2.15)
        mote_positions.append((x, y, z, rng.uniform(0.020, 0.038)))

    # 2) 14 Fireflies drifting around the Oak Treehouse balcony, roots & golden canopy
    for _ in range(14):
        ang = rng.uniform(0, 2.0 * math.pi)
        r = rng.uniform(1.3, 2.5)
        x = max(-5.3, min(-0.8, -3.25 + math.cos(ang) * r))
        y = max(-3.3, min(2.4, 0.10 + math.sin(ang) * r))
        z = rng.uniform(2.55, 7.85)
        mote_positions.append((x, y, z, rng.uniform(0.020, 0.036)))

    # 3) 20 Fireflies spiraling with the floating pages around the Observatory Library Tower & Spire!
    for i in range(20):
        t = i / 19.0
        ang = math.radians(-150 + t * 720 + rng.uniform(-25, 25))
        r = rng.uniform(2.15, 2.95) * (1.0 - 0.38 * t)
        x = 3.18 + math.cos(ang) * r
        y = 0.42 + math.sin(ang) * r
        z = 2.95 + t * 7.25
        mote_positions.append((x, y, z, rng.uniform(0.019, 0.036)))

    for mx, my, mz, rad in mote_positions:
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad, matrix=Matrix.Translation((mx, my, mz)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Magic_Firefly_Motes_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, True)
    return link_obj("Magic_Firefly_Motes", mesh, col, mats["firefly"])


def build_ground_storybook_props(col, mats):
    """Build grounded miniature stacks of antique books, magnifying glass, stepping stones, mushrooms & ferns."""
    bm = bmesh.new()
    # Mats: 0=stone, 1=moss, 2=mushroom, 3=brass, 4=clear_glass, 5=dark_timber, 6=lantern_glow, 7..12=mini_books
    rng = random.Random(515)

    # 1) Stone stepping path connecting footbridge left abutment to treehouse spiral stair landing
    for sx, sy in [(-1.82, -1.32), (-2.05, -1.62), (-2.38, -1.92), (-1.42, -2.05)]:
        z = book_surface_z(sx, sy)
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7,
                                    radius1=0.22, radius2=0.19, depth=0.07,
                                    matrix=Matrix.Translation((sx, sy, z + 0.02)))
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0

    # 2) Two charming miniature stacks of leather-bound books resting on the open parchment margins
    # (placed thoughtfully near outer edges so the printed PIL engravings remain clearly readable!)
    book_stacks = [
        (-4.52, -2.25, 0.35, 3),   # Front-left under oak root edge
        (4.58, -2.35, -0.45, 3),   # Front-right near celestial astrolabe edge
        (1.68, 2.25, 0.25, 4),     # Back-right beside tower stone terrace
    ]
    for bx, by, rot0, count in book_stacks:
        z_cur = book_surface_z(bx, by) + 0.01
        nrm = book_surface_normal(bx, by)
        q_align = Vector((0, 0, 1)).rotation_difference(nrm).to_matrix().to_4x4()
        for bi in range(count):
            bw = 0.56 - bi * 0.06
            bd = 0.40 - bi * 0.04
            bh = 0.115
            rot_z = Matrix.Rotation(rot0 + bi * 0.28, 4, "Z")
            center = Vector((bx, by, z_cur + bh * 0.5))
            m = Matrix.Translation(center) @ q_align @ rot_z @ Matrix.Diagonal((bw, bd, bh, 1.0))
            ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
            mi = 7 + ((bi * 2 + count) % len(mats["mini_books"]))
            for v in ret["verts"]:
                for f in v.link_faces:
                    f.material_index = mi
            z_cur += bh

    # 3) Tiny Brass Magnifying Glass resting atop the front-right book stack!
    mx, my = 4.58, -2.35
    mz = book_surface_z(mx, my) + 0.40
    # Brass lens ring
    ring_pts = []
    for k in range(17):
        a = 2.0 * math.pi * k / 16.0
        ring_pts.append((mx + math.cos(a) * 0.14, my + math.sin(a) * 0.14, mz))
    add_tube(bm, ring_pts, 0.018, segs=6, cap_ends=False, mat_idx=3)
    # Handle
    add_tube(bm, [(mx + 0.14, my - 0.05, mz), (mx + 0.42, my - 0.18, mz - 0.02)], 0.024, segs=7, cap_ends=True, mat_idx=5)
    # Lens disk
    ret_ml = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14,
                                   radius1=0.13, radius2=0.13, depth=0.016, matrix=Matrix.Translation((mx, my, mz)))
    for v in ret_ml["verts"]:
        for f in v.link_faces:
            f.material_index = 4

    # 4) Storybook Glowing Red-Capped Mushrooms & Emerald Fern Sprays around Oak Roots & Brook Banks
    shroom_spots = [
        (-2.22, -0.78), (-2.34, -0.88), (-3.85, -1.25), (-4.05, -1.15),
        (-1.12, -2.38), (-0.98, -2.52), (1.02, -2.55), (1.18, -2.65),
        (-1.20, 0.45), (1.12, 0.88),
    ]
    for mx, my in shroom_spots:
        z = book_surface_z(mx, my)
        sh_h = rng.uniform(0.11, 0.22)
        cap_r = sh_h * rng.uniform(0.55, 0.78)
        # Cream/stone stem
        add_tube(bm, [(mx, my, z - 0.02), (mx + rng.uniform(-0.02, 0.02), my + rng.uniform(-0.02, 0.02), z + sh_h)],
                 cap_r * 0.24, segs=6, cap_ends=True, mat_idx=0)
        # Red storybook dome cap
        m_cap = Matrix.Translation((mx, my, z + sh_h)) @ Matrix.Diagonal((cap_r, cap_r, cap_r * 0.58, 1.0))
        ret_c = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m_cap)
        for v in ret_c["verts"]:
            for f in v.link_faces:
                f.material_index = 2

    # Lush emerald fern rosettes along brook banks & oak roots
    fern_spots = [
        (-1.05, -1.95), (-1.15, -0.45), (-1.08, 1.15), (1.05, -1.95),
        (1.12, -0.35), (1.08, 1.25), (-2.55, -1.15), (-4.20, -1.55), (2.25, -1.85),
    ]
    for fx, fy in fern_spots:
        fz = book_surface_z(fx, fy)
        for k in range(6):
            a = k * math.pi / 3.0 + rng.uniform(-0.2, 0.2)
            flen = rng.uniform(0.24, 0.42)
            dx, dy = math.cos(a), math.sin(a)
            sx, sy = -dy * 0.09, dx * 0.09
            v0 = bm.verts.new((fx, fy, fz + 0.02))
            v1 = bm.verts.new((fx + dx * flen * 0.5 + sx, fy + dy * flen * 0.5 + sy, fz + 0.14))
            v2 = bm.verts.new((fx + dx * flen, fy + dy * flen, fz + 0.06))
            v3 = bm.verts.new((fx + dx * flen * 0.5 - sx, fy + dy * flen * 0.5 - sy, fz + 0.14))
            f = bm.faces.new((v0, v1, v2, v3))
            f.material_index = 1

    # 5) Two Low Warm Garden Lantern Posts accenting the Oak Roots & Right Courtyard Approach
    garden_lantern_lights = []
    for gx, gy in [(-2.65, -2.02), (4.45, -1.85)]:
        gz = book_surface_z(gx, gy)
        add_tube(bm, [(gx, gy, gz - 0.04), (gx, gy, gz + 0.62)], 0.026, segs=6, cap_ends=True, mat_idx=5)
        ret_gl = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.072, matrix=Matrix.Translation((gx, gy, gz + 0.68)))
        for v in ret_gl["verts"]:
            for f in v.link_faces:
                f.material_index = 6
        ret_gc = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6,
                                       radius1=0.11, radius2=0.02, depth=0.08, matrix=Matrix.Translation((gx, gy, gz + 0.77)))
        for v in ret_gc["verts"]:
            for f in v.link_faces:
                f.material_index = 3
        garden_lantern_lights.append((f"Garden_Lantern_{gx:.1f}", Vector((gx, gy, gz + 0.72)), 18.0, (1.0, 0.70, 0.28)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Ground_Storybook_Props_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, False)
    link_obj(
        "Ground_Storybook_Props",
        mesh,
        col,
        [mats["stone"], mats["moss"], mats["mushroom"], mats["brass"], mats["clear_glass"], mats["dark_timber"], mats["lantern_glow"]] + mats["mini_books"],
    )
    return garden_lantern_lights
