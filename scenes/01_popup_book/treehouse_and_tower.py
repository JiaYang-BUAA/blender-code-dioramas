"""Left Page (Gnarled Storybook Oak & Two-Level Treehouse) and Right Page (Observatory Library Tower, Armillary Sphere & Signboard)."""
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


def add_tapered_fluted_branch(bm, pts, radii, segs=12, flute_amp=0.06, flute_freq=5, mat_idx=0, cap_end=True):
    """Organic bark-fluted curved tree trunk/root/branch tube."""
    rings = []
    n = len(pts)
    prev_up = Vector((0, 0, 1))
    for i, pt in enumerate(pts):
        p = Vector(pt)
        if i == 0:
            tang = (Vector(pts[1]) - p).normalized()
        elif i == n - 1:
            tang = (p - Vector(pts[i - 1])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        if abs(tang.dot(prev_up)) > 0.96:
            ref = Vector((1, 0, 0)) if abs(tang.x) < 0.8 else Vector((0, 1, 0))
        else:
            ref = prev_up
        side = tang.cross(ref).normalized()
        up = side.cross(tang).normalized()
        prev_up = up
        r_base = radii[i]
        twist = i * 0.14
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            flute = 1.0 + flute_amp * math.sin(ang * flute_freq + twist)
            r = r_base * flute
            ring.append(bm.verts.new(p + (side * math.cos(ang) + up * math.sin(ang)) * r))
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
    if cap_end and rings:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_idx


def add_book_row(bm, start_pos, tangent_dir, up_dir, out_dir, width_total, book_h_range, book_d, rng, mat_offset, n_mats):
    """Populate a wooden bookshelf row with varied colorful miniature books (some gently leaning!)."""
    x_cur = 0.0
    while x_cur < width_total - 0.055:
        bw = rng.uniform(0.042, 0.072)
        if x_cur + bw > width_total:
            bw = width_total - x_cur
        bh = rng.uniform(*book_h_range)
        bd = book_d * rng.uniform(0.84, 1.04)
        lean = rng.uniform(-0.08, 0.08) if rng.random() < 0.25 else 0.0
        center = start_pos + tangent_dir * (x_cur + bw * 0.5) + up_dir * (bh * 0.5) + out_dir * (bd * 0.45)
        # Orthonormal frame: local X=tangent, Y=out, Z=up
        rot = Matrix((
            (tangent_dir.x, out_dir.x, up_dir.x, 0),
            (tangent_dir.y, out_dir.y, up_dir.y, 0),
            (tangent_dir.z, out_dir.z, up_dir.z, 0),
            (0, 0, 0, 1),
        )) @ Matrix.Rotation(lean, 4, "Y")
        m = Matrix.Translation(center) @ rot @ Matrix.Diagonal((bw * 0.92, bd, bh, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        mi = mat_offset + rng.randrange(n_mats)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = mi
        x_cur += bw + 0.004


# ==============================================================================
# PART 1: LEFT PAGE WORLD — ANCIENT OAK TREE & TWO-LEVEL SHINGLED TREEHOUSE
# ==============================================================================
def build_left_oak_and_treehouse(col, mats):
    """Build sculptural gnarled oak tree with page-gripping roots, lush canopy & cozy two-level treehouse."""
    cx, cy = -3.28, 0.35
    z_ground = book_surface_z(cx, cy)
    interior_lights = []

    # --- A. Ancient Golden-Bark Oak Trunk, 9 Page-Gripping Twisting Roots & 6 Boughs ---
    bm_oak = bmesh.new()
    # Main trunk rising organically with slight graceful S-twist
    trunk_pts = [
        (cx, cy, z_ground - 0.18),
        (cx + 0.05, cy - 0.04, z_ground + 0.45),
        (cx + 0.10, cy - 0.06, z_ground + 1.15),
        (cx + 0.02, cy + 0.02, z_ground + 1.95),
        (cx - 0.10, cy + 0.08, z_ground + 2.85),
        (cx - 0.22, cy + 0.12, z_ground + 3.75),
        (cx - 0.26, cy + 0.16, z_ground + 4.45),
    ]
    trunk_r = [0.84, 0.66, 0.56, 0.50, 0.44, 0.36, 0.26]
    add_tapered_fluted_branch(bm_oak, trunk_pts, trunk_r, segs=16, flute_amp=0.09, flute_freq=6, mat_idx=0)

    # 9 Dramatic Twisting Roots Snaking Outward Across the Curved Parchment Page!
    root_specs = [
        # (angle_deg, length, curve_dir, base_r)
        (-155, 2.05, 0.25, 0.28),   # Toward front-left page corner
        (-120, 2.25, -0.22, 0.30),  # Front-left gripping near botanical illustration
        (-75, 1.95, 0.18, 0.26),    # Front toward path & footbridge
        (-35, 2.15, -0.24, 0.28),   # Dipping down curved page bank toward spine brook!
        (10, 1.85, 0.20, 0.25),     # Toward spine brook mid-bank
        (58, 2.00, -0.18, 0.26),    # Back-right
        (110, 2.10, 0.22, 0.27),    # Back
        (152, 2.05, -0.20, 0.28),   # Back-left
        (195, 1.90, 0.16, 0.26),    # Outer-left fore-edge grip
    ]
    for deg, rlen, cdir, br in root_specs:
        ang0 = math.radians(deg)
        pts = []
        rads = []
        steps = 11
        for k in range(steps):
            t = k / (steps - 1)
            # Graceful winding snake along curved page
            ang = ang0 + cdir * math.sin(t * math.pi * 1.15)
            dist = 0.42 + rlen * t
            rx = max(-5.24, min(-0.52, cx + math.cos(ang) * dist))
            ry = max(-3.48, min(3.48, cy + math.sin(ang) * dist))
            # Rise arched out of trunk flare, then hug the exact curved book_surface_z!
            z_page = book_surface_z(rx, ry)
            arch_flare = 0.52 * ((1.0 - t) ** 2.4)
            knuckle = 0.065 * math.sin(t * math.pi * 2.5) * (1.0 - t)
            rz = z_page + arch_flare + knuckle + 0.03 * (1.0 - t)
            pts.append((rx, ry, rz))
            rads.append(br * ((1.0 - 0.84 * t) ** 1.15))
        add_tapered_fluted_branch(bm_oak, pts, rads, segs=10, flute_amp=0.07, flute_freq=4, mat_idx=0)
        # Forked secondary rootlet gripping the parchment
        if br >= 0.27:
            p_mid = Vector(pts[5])
            sub_pts = [p_mid]
            sub_r = [rads[5] * 0.72]
            for s in range(1, 6):
                ts = s / 5.0
                sang = ang0 + (0.48 if cdir > 0 else -0.48)
                sx = max(-5.22, min(-0.55, p_mid.x + math.cos(sang) * 0.78 * ts))
                sy = max(-3.45, min(3.45, p_mid.y + math.sin(sang) * 0.78 * ts))
                sz = book_surface_z(sx, sy) + 0.035 * (1.0 - ts)
                sub_pts.append((sx, sy, sz))
                sub_r.append(rads[5] * 0.72 * (1.0 - 0.78 * ts))
            add_tapered_fluted_branch(bm_oak, sub_pts, sub_r, segs=7, flute_amp=0.05, flute_freq=3, mat_idx=0)

    # 6 Major Sprawling Oak Boughs cradling the treehouse and supporting the crown
    bough_specs = [
        # (start_z_off, target_dx, target_dy, target_dz, mid_lift, r0, r1)
        (1.65, -1.65, -0.55, 2.25, 0.35, 0.25, 0.065),   # Left sweeping bough (frames left silhouette)
        (2.25, -1.45, 0.95, 3.05, 0.40, 0.24, 0.06),     # Back-left high canopy bough
        (2.50, 0.35, 1.45, 3.35, 0.45, 0.23, 0.06),      # Back crown bough
        (2.85, 1.35, 0.55, 3.75, 0.52, 0.22, 0.058),     # Right-reaching bough arching toward bridge sky!
        (3.45, -0.75, -0.20, 4.45, 0.35, 0.21, 0.055),   # Upper-left crown peak bough
        (3.85, 0.25, -0.35, 4.75, 0.30, 0.19, 0.050),    # High apex bough above attic roof!
    ]
    bough_tips = []
    for sz, dx, dy, dz, lift, r0, r1 in bough_specs:
        p0 = Vector((cx - 0.10, cy + 0.05, z_ground + sz))
        p2 = Vector((cx + dx, cy + dy, z_ground + dz))
        p1 = (p0 + p2) * 0.5 + Vector((dx * 0.12, dy * 0.12, lift))
        pts = []
        rads = []
        for k in range(8):
            t = k / 7.0
            # Quadratic Bezier
            pt = ((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + (t ** 2) * p2
            pts.append(pt)
            rads.append(r0 * (1 - t) + r1 * t)
        add_tapered_fluted_branch(bm_oak, pts, rads, segs=9, flute_amp=0.06, flute_freq=4, mat_idx=0)
        bough_tips.append(p2)
        bough_tips.append(pts[5])

    # Twisting emerald moss vines climbing organically up the ancient oak trunk!
    for v_idx, ang0 in enumerate((-0.8, 1.3)):
        v_pts = []
        v_r = []
        for s in range(14):
            t = s / 13.0
            ang = ang0 + t * 2.8 * (1 if v_idx == 0 else -1)
            rad_v = 0.68 * (1.0 - 0.36 * t)
            v_pts.append((cx + math.cos(ang) * rad_v, cy + math.sin(ang) * rad_v, z_ground + 0.05 + t * 2.65))
            v_r.append(0.036 * (1.0 - 0.45 * t))
        add_tapered_fluted_branch(bm_oak, v_pts, v_r, segs=6, flute_amp=0.05, flute_freq=3, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_oak, faces=bm_oak.faces)
    mesh_oak = bpy.data.meshes.new("Ancient_Oak_Tree_Mesh")
    bm_oak.to_mesh(mesh_oak)
    bm_oak.free()
    set_smooth(mesh_oak, True)
    link_obj("Ancient_Oak_Trunk_Roots", mesh_oak, col, [mats["oak_bark"], mats["moss"]])

    # --- B. Oak_Canopy_Leaves (DISTINCT NAMED OBJECT FOR FUTURE ANIMATION!) ---
    # Refined Miyazaki-style lush layered botanical oak foliage (dense small ruffled tufts + leaf sprays,
    # deep forest emerald & sunlit sage dominated with delicate golden-olive & subtle autumn tips!)
    bm_leaf = bmesh.new()
    rng_l = random.Random(4242)
    canopy_clouds = [
        # Outer left framing puffs (deep lush emerald & sage)
        (-4.95, -0.22, z_ground + 2.58, 0.90, 0),
        (-4.72, 0.65, z_ground + 3.08, 0.98, 1),
        (-5.18, 0.35, z_ground + 3.58, 0.85, 1),
        (-4.48, 1.35, z_ground + 3.52, 0.96, 0),
        # Back-left lush emerald backdrop puffs behind treehouse
        (-3.65, 1.80, z_ground + 3.65, 1.08, 0),
        (-2.55, 1.65, z_ground + 3.82, 0.98, 1),
        (-4.25, 1.25, z_ground + 4.38, 0.98, 1),
        # High sculptural crown arching over the upper cedar-shingle attic roof!
        (-4.35, 0.20, z_ground + 4.68, 0.96, 0),
        (-3.65, 0.85, z_ground + 5.18, 1.12, 1),
        (-2.85, 0.60, z_ground + 5.32, 1.04, 2),
        (-3.45, -0.08, z_ground + 5.50, 0.90, 2),
        (-2.12, 0.85, z_ground + 4.78, 0.94, 1),
        (-1.72, 0.55, z_ground + 4.28, 0.78, 2),   # Sunlit olive-gold overhang toward canyon
        (-4.62, -0.52, z_ground + 3.92, 0.80, 2),  # Delicate golden highlight left wing
        (-3.12, 0.28, z_ground + 5.82, 0.88, 2),   # Crown summit sunlit golden-sage crest
    ]
    for lx, ly, lz, rad, bias in canopy_clouds:
        # 26 dense smaller ruffled botanical foliage tufts per cloud (crisp leafy silhouette, ZERO balloon spheres!)
        for k in range(26):
            theta = rng_l.uniform(0, 2.0 * math.pi)
            phi = rng_l.uniform(-0.48, 0.88)
            dist = rad * rng_l.uniform(0.18, 0.92)
            px = lx + math.cos(theta) * math.cos(phi) * dist
            py = ly + math.sin(theta) * math.cos(phi) * dist
            pz = lz + math.sin(phi) * dist * 0.72
            sr = rad * rng_l.uniform(0.16, 0.28)
            rot = Euler((rng_l.uniform(-0.8, 0.8), rng_l.uniform(-0.8, 0.8), rng_l.uniform(0, 6.28)), "XYZ").to_matrix().to_4x4()
            m = Matrix.Translation((px, py, pz)) @ rot @ Matrix.Diagonal((sr * 1.32, sr * 0.95, sr * 0.62, 1.0))
            ret = bmesh.ops.create_icosphere(bm_leaf, subdivisions=1, radius=1.0, matrix=m)
            # Lush emerald/sage base transitioning gently to olive-gold & rare amber tips at upper rim!
            r_pick = rng_l.random()
            if pz > z_ground + 5.15 and r_pick < 0.42:
                mi = 2 if r_pick < 0.28 else 3
            elif pz < z_ground + 3.55 and r_pick < 0.75:
                mi = 0 if r_pick < 0.48 else 1
            elif r_pick < 0.62:
                mi = bias
            else:
                mi = rng_l.choices([0, 1, 2, 3], weights=[36, 36, 20, 8])[0]
            for v in ret["verts"]:
                n_val = math.sin(v.co.x * 11.5 + v.co.y * 9.8 + v.co.z * 8.4) * 0.048
                v.co += (v.co - Vector((px, py, pz))).normalized() * n_val
                for f in v.link_faces:
                    f.material_index = mi

        # 20 sculpted pointed oak-leaf sprays feathering the outer canopy edge!
        for k in range(20):
            theta = rng_l.uniform(0, 2.0 * math.pi)
            phi = rng_l.uniform(-0.40, 0.82)
            p_base = Vector((lx, ly, lz)) + Vector((math.cos(theta) * math.cos(phi), math.sin(theta) * math.cos(phi), math.sin(phi) * 0.72)) * (rad * 0.78)
            out_v = (p_base - Vector((lx, ly, lz))).normalized()
            side_v = out_v.cross(Vector((0, 0, 1)))
            if side_v.length < 0.01:
                side_v = Vector((1, 0, 0))
            side_v.normalize()
            up_v = side_v.cross(out_v).normalized()
            llen = rng_l.uniform(0.24, 0.42)
            lwid = llen * 0.42
            v0 = bm_leaf.verts.new(p_base)
            v1 = bm_leaf.verts.new(p_base + out_v * (llen * 0.48) + side_v * lwid + up_v * 0.045)
            v2 = bm_leaf.verts.new(p_base + out_v * llen - up_v * 0.025)
            v3 = bm_leaf.verts.new(p_base + out_v * (llen * 0.48) - side_v * lwid + up_v * 0.045)
            f = bm_leaf.faces.new((v0, v1, v2, v3))
            f.material_index = bias if rng_l.random() < 0.58 else rng_l.choices([0, 1, 2, 3], weights=[30, 35, 25, 10])[0]

    bmesh.ops.recalc_face_normals(bm_leaf, faces=bm_leaf.faces)
    mesh_leaf = bpy.data.meshes.new("Oak_Canopy_Leaves_Mesh")
    bm_leaf.to_mesh(mesh_leaf)
    bm_leaf.free()
    set_smooth(mesh_leaf, False)  # Crisp sculpted miniature botanical facets!
    link_obj("Oak_Canopy_Leaves", mesh_leaf, col, mats["leaves"])

    # --- C. Two-Level Shingled Treehouse Reading Nook ---
    bm_th = bmesh.new()
    # Materials on Treehouse_Structure:
    # 0=warm_timber, 1=dark_timber, 2=shingle, 3=plaster, 4=clear_glass, 5=window_glow, 6=interior_wall, 7=iron, 8=brass, 9=brick, 10=lantern_glow
    th_x, th_y = cx + 0.22, cy - 0.34   # (-3.06, +0.01) nestled snugly into front-right of oak trunk!
    z_floor1 = z_ground + 1.38          # ~3.45m
    room_h1 = 1.42
    z_floor2 = z_floor1 + room_h1       # ~4.87m

    # 1) Sturdy Cantilevered Timber Deck Platform & Diagonal Knee-Braces into Oak Trunk
    add_box(bm_th, (th_x + 0.08, th_y - 0.14, z_floor1 - 0.08), (2.25, 2.15, 0.16), rot_euler=(0, 0, math.radians(-18)), mat_idx=1)
    # 5 heavy diagonal wooden knee-braces locking deck into oak trunk
    for ang_d in (-135, -80, -25, 25, 95):
        a = math.radians(ang_d)
        p_trunk = (cx + math.cos(a) * 0.42, cy + math.sin(a) * 0.42, z_floor1 - 0.92)
        p_deck = (th_x + math.cos(a) * 0.95, th_y + math.sin(a) * 0.95, z_floor1 - 0.12)
        add_tube(bm_th, [p_trunk, p_deck], 0.075, segs=6, cap_ends=True, mat_idx=1)

    # 2) Lower Cabin Room (Rotated -22 deg around Z so Front Bay Window faces Hero & Close1!)
    rot_th = math.radians(-22.0)
    rot_m = Matrix.Rotation(rot_th, 4, "Z")
    cabin_o = Vector((th_x, th_y, z_floor1))

    def th_pt(lx, ly, lz):
        return cabin_o + (rot_m @ Vector((lx, ly, lz)))

    def th_box(lx, ly, lz, sx, sy, sz, mat_i, extra_rot=(0, 0, 0)):
        c = th_pt(lx, ly, lz)
        m = Matrix.Translation(c) @ rot_m @ Euler(extra_rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
        ret = bmesh.ops.create_cube(bm_th, size=1.0, matrix=m)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = mat_i

    # Real HOLLOW interior cabin (W=1.70 along local X, D=1.45 along local Y, H=1.42)
    # Back wall, Left wall, Floor, Ceiling (Warm interior walls so interior glows vividly!)
    th_box(0.0, 0.68, room_h1 * 0.5, 1.72, 0.12, room_h1, 0)         # Back exterior wall
    th_box(0.0, 0.61, room_h1 * 0.5, 1.56, 0.04, room_h1 - 0.08, 6)  # Warm interior back wall
    th_box(-0.82, 0.0, room_h1 * 0.5, 0.12, 1.46, room_h1, 0)        # Left exterior wall
    th_box(-0.75, 0.0, room_h1 * 0.5, 0.04, 1.32, room_h1 - 0.08, 6) # Warm interior left wall
    th_box(0.0, 0.0, 0.03, 1.66, 1.42, 0.06, 0)                      # Interior floorboard
    th_box(0.0, 0.0, room_h1 - 0.03, 1.78, 1.54, 0.10, 1)            # Ceiling joist slab

    # Right wall (+X, facing footbridge/stairs) with arched cozy cabin entrance door!
    th_box(0.82, 0.42, room_h1 * 0.5, 0.12, 0.62, room_h1, 0)
    th_box(0.82, -0.52, room_h1 * 0.5, 0.12, 0.42, room_h1, 0)
    th_box(0.82, -0.05, room_h1 - 0.18, 0.12, 0.58, 0.36, 0)
    # Cozy timber door slightly ajar + glowing slit + brass handle
    th_box(0.80, -0.05, 0.54, 0.06, 0.50, 1.04, 1, extra_rot=(0, 0, 0.18))
    bmesh.ops.create_icosphere(bm_th, subdivisions=2, radius=0.032, matrix=Matrix.Translation(th_pt(0.86, -0.22, 0.52)))

    # Front wall (-Y, facing hero & close1!): LARGE OPEN GLOWING LEADED-GLASS MULLIONED BAY WINDOW!
    th_box(0.0, -0.70, 0.18, 1.72, 0.12, 0.36, 0)           # Lower wainscot under bay window
    th_box(0.0, -0.70, room_h1 - 0.12, 1.72, 0.12, 0.24, 1) # Header beam over bay window
    th_box(-0.76, -0.70, room_h1 * 0.5, 0.16, 0.14, room_h1, 1)
    th_box(0.76, -0.70, room_h1 * 0.5, 0.16, 0.14, room_h1, 1)

    # Projecting Bay Window Box Frame + Clear Glass + Crisp Dark Mullions (letting bookshelves & desk lamp shine out!)
    th_box(0.0, -0.84, 0.35, 1.38, 0.32, 0.07, 1)           # Projecting window sill
    th_box(0.0, -0.84, room_h1 - 0.18, 1.42, 0.34, 0.08, 1) # Bay window cornice hood
    th_box(0.0, -0.96, 0.80, 1.24, 0.025, 0.86, 4)          # Clear front bay glass pane!
    # Vertical & horizontal leaded mullions
    for mx in (-0.62, -0.21, 0.21, 0.62):
        th_box(mx, -0.95, 0.80, 0.042, 0.05, 0.88, 7)
    for mz in (0.58, 0.96):
        th_box(0.0, -0.95, mz, 1.26, 0.045, 0.036, 7)
    # Bay side glass + mullions
    for sx in (-0.63, 0.63):
        th_box(sx, -0.83, 0.80, 0.025, 0.26, 0.86, 4)
        th_box(sx, -0.83, 0.78, 0.04, 0.26, 0.036, 7)

    # Corner dark-walnut vertical timber posts
    for px in (-0.84, 0.84):
        for py in (-0.72, 0.72):
            th_box(px, py, room_h1 * 0.5, 0.13, 0.13, room_h1 + 0.04, 1)

    # 3) Cantilevered Wrap-Around Balcony (Front & Right Side, with railings & hanging lantern)
    # Balcony extends forward to local y = -1.28 and right to x = +1.28!
    th_box(0.18, -1.04, -0.02, 2.28, 0.66, 0.09, 0)  # Front balcony planks
    th_box(1.08, -0.04, -0.02, 0.56, 1.62, 0.09, 0)  # Right balcony landing for spiral stairs
    # Balcony railing posts & top handrail (leave opening on right-front for spiral stairs landing!)
    rail_posts = [(-0.92, -1.32), (-0.30, -1.32), (0.35, -1.32), (1.28, -1.32), (1.32, -0.58), (1.32, 0.68)]
    for rx, ry in rail_posts:
        th_box(rx, ry, 0.27, 0.075, 0.075, 0.56, 1)
    # Front handrail & balusters
    th_box(0.18, -1.32, 0.54, 2.26, 0.075, 0.055, 1)
    for bx_i in range(11):
        bx = -0.82 + bx_i * 0.20
        th_box(bx, -1.32, 0.26, 0.032, 0.032, 0.50, 0)
    # Right side back railing (behind stair landing)
    th_box(1.32, 0.35, 0.54, 0.075, 0.72, 0.055, 1)
    # Proper Hexagonal Wrought-Iron Caged Balcony Lantern on front-right corner post (NO bare white orb!)
    lan_p = th_pt(1.28, -1.32, 0.90)
    th_box(1.28, -1.32, 0.69, 0.055, 0.055, 0.36, 7)
    ret_bl = bmesh.ops.create_cone(bm_th, cap_ends=True, cap_tris=False, segments=6,
                                   radius1=0.065, radius2=0.088, depth=0.16, matrix=Matrix.Translation(lan_p + Vector((0, 0, 0.08))))
    for v in ret_bl["verts"]:
        for f in v.link_faces:
            f.material_index = 10
    ret_cap = bmesh.ops.create_cone(bm_th, cap_ends=True, cap_tris=False, segments=6,
                                    radius1=0.12, radius2=0.02, depth=0.09, matrix=Matrix.Translation(lan_p + Vector((0, 0, 0.20))))
    for v in ret_cap["verts"]:
        for f in v.link_faces:
            f.material_index = 7
    ret_cup = bmesh.ops.create_cone(bm_th, cap_ends=True, cap_tris=False, segments=6,
                                    radius1=0.048, radius2=0.075, depth=0.05, matrix=Matrix.Translation(lan_p - Vector((0, 0, 0.02))))
    for v in ret_cup["verts"]:
        for f in v.link_faces:
            f.material_index = 8
    for kc in range(6):
        ac = kc * math.pi / 3.0
        add_tube(bm_th, [lan_p + Vector((math.cos(ac) * 0.072, math.sin(ac) * 0.072, 0.0)),
                         lan_p + Vector((math.cos(ac) * 0.095, math.sin(ac) * 0.095, 0.16))], 0.009, segs=5, cap_ends=False, mat_idx=7)
    interior_lights.append(("Treehouse_Balcony_Light", lan_p + Vector((0, 0, 0.10)), 26.0, (1.0, 0.62, 0.20)))

    # 4) Upper Level Attic Loft (`z_floor2` up to `z_floor2 + 1.35`, offset slightly back-left)
    attic_z = room_h1
    attic_h = 1.18
    th_box(-0.18, 0.18, attic_z + attic_h * 0.5, 1.48, 1.36, attic_h, 3)  # Warm plaster attic walls
    # Half-timbered walnut beams wrapping attic
    for ax in (-0.92, -0.18, 0.56):
        th_box(ax, -0.51, attic_z + attic_h * 0.5, 0.09, 0.06, attic_h, 1)
        th_box(ax, 0.87, attic_z + attic_h * 0.5, 0.09, 0.06, attic_h, 1)
    th_box(-0.18, -0.51, attic_z + 0.04, 1.54, 0.08, 0.09, 1)
    th_box(-0.18, -0.51, attic_z + attic_h - 0.04, 1.54, 0.08, 0.09, 1)
    # Glowing arched attic front dormer window (warm golden glow!)
    th_box(-0.18, -0.54, attic_z + 0.58, 0.62, 0.08, 0.66, 5)
    th_box(-0.18, -0.57, attic_z + 0.58, 0.04, 0.05, 0.68, 1)  # Center mullion
    th_box(-0.18, -0.57, attic_z + 0.58, 0.64, 0.05, 0.04, 1)  # Cross mullion
    th_box(-0.18, -0.58, attic_z + 0.24, 0.72, 0.14, 0.06, 1)  # Sill
    # Glowing side attic window facing right (toward tower)
    th_box(0.58, 0.18, attic_z + 0.58, 0.08, 0.54, 0.62, 5)
    th_box(0.61, 0.18, attic_z + 0.58, 0.05, 0.04, 0.64, 1)

    # 5) Layered Cedar-Shingle Steep Gabled Storybook Roof (with individual physical shingle courses!)
    roof_z0 = attic_z + attic_h - 0.08
    roof_peak_h = 1.25
    roof_span_x = 1.18   # half-width along local X
    roof_len_y = 1.92    # depth along local Y
    slope_ang = math.atan2(roof_peak_h, roof_span_x)
    slope_len = math.hypot(roof_peak_h, roof_span_x) + 0.18
    # Structural roof under-deck
    for sx in (-1, 1):
        cx_s = -0.18 + sx * (roof_span_x * 0.5)
        cz_s = roof_z0 + roof_peak_h * 0.5
        th_box(cx_s, 0.16, cz_s, slope_len, roof_len_y, 0.10, 1, extra_rot=(0, sx * slope_ang, 0))
        # 7 physical overlapping cedar shingle courses per roof slope!
        n_courses = 7
        for ci in range(n_courses):
            f = (ci + 0.5) / n_courses
            sx_c = -0.18 + sx * (roof_span_x * (1.02 - f * 0.98))
            sz_c = roof_z0 + roof_peak_h * (f * 0.98) + 0.075
            # Individual slightly staggered shingles along Y
            n_sh = 8
            sh_w = roof_len_y / n_sh
            for si in range(n_sh):
                sy_c = 0.16 - roof_len_y * 0.5 + (si + 0.5) * sh_w
                wob = 0.015 * ((ci + si) % 3 - 1)
                th_box(sx_c, sy_c, sz_c + wob, (slope_len / n_courses) * 1.18, sh_w * 0.94, 0.048, 2,
                       extra_rot=(0, sx * (slope_ang - 0.08), 0))
    # Heavy carved timber ridge beam + clean triangular front & back gable prisms (ZERO stair-stepping!)
    th_box(-0.18, 0.16, roof_z0 + roof_peak_h + 0.09, 0.14, roof_len_y + 0.16, 0.14, 1)
    for gy_front, gy_back in [(-0.54, -0.44), (0.82, 0.90)]:
        gw = 0.78
        va = bm_th.verts.new(th_pt(-0.18 - gw, gy_front, roof_z0 + 0.02))
        vb = bm_th.verts.new(th_pt(-0.18 + gw, gy_front, roof_z0 + 0.02))
        vc = bm_th.verts.new(th_pt(-0.18, gy_front, roof_z0 + roof_peak_h - 0.02))
        vd = bm_th.verts.new(th_pt(-0.18 - gw, gy_back, roof_z0 + 0.02))
        ve = bm_th.verts.new(th_pt(-0.18 + gw, gy_back, roof_z0 + 0.02))
        vf = bm_th.verts.new(th_pt(-0.18, gy_back, roof_z0 + roof_peak_h - 0.02))
        for face_v in [(va, vb, vc), (ve, vd, vf), (va, vc, vf, vd), (vb, ve, vf, vc), (va, vd, ve, vb)]:
            fg = bm_th.faces.new(face_v)
            fg.material_index = 3
    # Crisp dark-walnut vertical gable king-post & decorative bargeboards + cute glowing circular oculus window!
    th_box(-0.18, -0.56, roof_z0 + roof_peak_h * 0.45, 0.075, 0.06, roof_peak_h * 0.85, 1)
    oc_p = th_pt(-0.18, -0.57, roof_z0 + 0.42)
    q_oc = (rot_m @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    ret_oc = bmesh.ops.create_cone(bm_th, cap_ends=True, cap_tris=False, segments=14, radius1=0.16, radius2=0.16, depth=0.06,
                                   matrix=Matrix.Translation(oc_p) @ q_oc)
    for v in ret_oc["verts"]:
        for f in v.link_faces:
            f.material_index = 5
    ret_ocr = bmesh.ops.create_cone(bm_th, cap_ends=True, cap_tris=False, segments=14, radius1=0.20, radius2=0.20, depth=0.04,
                                    matrix=Matrix.Translation(th_pt(-0.18, -0.55, roof_z0 + 0.42)) @ q_oc)
    for v in ret_ocr["verts"]:
        for f in v.link_faces:
            f.material_index = 1

    # 6) Cute Crooked Miniature Brick Chimney emerging from left roof slope!
    chim_pts = [
        th_pt(-0.62, 0.42, roof_z0 + 0.35),
        th_pt(-0.68, 0.44, roof_z0 + 1.05),
        th_pt(-0.76, 0.42, roof_z0 + 1.52),
    ]
    add_tube(bm_th, chim_pts, [0.17, 0.15, 0.18], segs=4, cap_ends=True, mat_idx=9)
    # Chimney brick crown rim
    add_box(bm_th, chim_pts[-1] + Vector((0, 0, 0.06)), (0.34, 0.34, 0.10), rot_euler=(0, -0.10, rot_th), mat_idx=9)

    bmesh.ops.recalc_face_normals(bm_th, faces=bm_th.faces)
    mesh_th = bpy.data.meshes.new("Treehouse_Structure_Mesh")
    bm_th.to_mesh(mesh_th)
    bm_th.free()
    set_smooth(mesh_th, False)
    link_obj(
        "Oak_Treehouse_Reading_Nook",
        mesh_th,
        col,
        [
            mats["warm_timber"], mats["dark_timber"], mats["shingle"], mats["plaster"],
            mats["clear_glass"], mats["window_glow"], mats["interior_wall"], mats["iron"],
            mats["brass"], mats["brick"], mats["lantern_glow"],
        ],
    )

    # --- D. Treehouse Interior Props (Bookshelves, Books, Reading Table, Glowing Desk Lamp & Balcony Armchair) ---
    bm_in = bmesh.new()
    # Mats: 0=dark_timber, 1=warm_timber, 2=brass, 3=lantern_glow, 4=velvet, 5..10=mini_books
    rng_b = random.Random(606)
    t_x = (rot_m @ Vector((1, 0, 0))).normalized()
    t_y = (rot_m @ Vector((0, 1, 0))).normalized()
    t_z = Vector((0, 0, 1))

    # Full-height miniature wooden bookcase along back wall (VISIBLE STRAIGHT THROUGH BAY WINDOW!)
    for shelf_z in (0.14, 0.44, 0.74, 1.04, 1.30):
        c = th_pt(0.0, 0.48, shelf_z)
        m = Matrix.Translation(c) @ rot_m @ Matrix.Diagonal((1.44, 0.24, 0.04, 1.0))
        ret = bmesh.ops.create_cube(bm_in, size=1.0, matrix=m)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0
        if shelf_z < 1.25:
            # Fill each shelf with colorful miniature leather-bound books!
            add_book_row(
                bm_in,
                th_pt(-0.68, 0.48, shelf_z + 0.02),
                t_x, t_z, -t_y,
                1.36, (0.16, 0.24), 0.16, rng_b, 5, len(mats["mini_books"])
            )
    # Bookcase side uprights
    for sx in (-0.72, 0.0, 0.72):
        c = th_pt(sx, 0.48, 0.72)
        m = Matrix.Translation(c) @ rot_m @ Matrix.Diagonal((0.05, 0.26, 1.22, 1.0))
        ret = bmesh.ops.create_cube(bm_in, size=1.0, matrix=m)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0

    # Round Reading Table right inside the Bay Window + Tiny Glowing Brass Desk Lamp!
    tbl_p = th_pt(-0.18, -0.35, 0.36)
    ret_t = bmesh.ops.create_cone(bm_in, cap_ends=True, cap_tris=False, segments=14,
                                  radius1=0.26, radius2=0.26, depth=0.04, matrix=Matrix.Translation(tbl_p))
    for v in ret_t["verts"]:
        for f in v.link_faces:
            f.material_index = 1
    add_tube(bm_in, [th_pt(-0.18, -0.35, 0.06), tbl_p], 0.042, segs=8, cap_ends=True, mat_idx=0)
    # Glowing Banker's Desk Lamp on table
    lamp_p = th_pt(-0.12, -0.36, 0.40)
    add_tube(bm_in, [lamp_p, lamp_p + Vector((0, 0, 0.20))], 0.018, segs=8, cap_ends=True, mat_idx=2)
    ret_lb = bmesh.ops.create_icosphere(bm_in, subdivisions=2, radius=0.085, matrix=Matrix.Translation(lamp_p + Vector((0, 0, 0.23))))
    for v in ret_lb["verts"]:
        for f in v.link_faces:
            f.material_index = 3
    ret_ls = bmesh.ops.create_cone(bm_in, cap_ends=True, cap_tris=False, segments=12,
                                   radius1=0.14, radius2=0.05, depth=0.09, matrix=Matrix.Translation(lamp_p + Vector((0, 0, 0.28))))
    for v in ret_ls["verts"]:
        for f in v.link_faces:
            f.material_index = 2
    # Record warm interior lamp point light position!
    interior_lights.append(("Treehouse_Interior_Lamp", th_pt(-0.08, -0.15, 0.78), 115.0, (1.0, 0.68, 0.26)))

    # Cozy Crimson-Velvet Reading Armchair on the Cantilevered Front Balcony (`local x = -0.36, y = -1.02`)
    arm_rot = rot_m @ Matrix.Rotation(math.radians(24), 4, "Z")
    arm_o = th_pt(-0.46, -1.04, 0.04)

    def arm_box(lx, ly, lz, sx, sy, sz, mi):
        c = arm_o + (arm_rot @ Vector((lx, ly, lz)))
        m = Matrix.Translation(c) @ arm_rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
        ret = bmesh.ops.create_cube(bm_in, size=1.0, matrix=m)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = mi

    arm_box(0.0, 0.0, 0.16, 0.36, 0.34, 0.14, 4)        # Seat cushion
    arm_box(0.0, 0.14, 0.36, 0.36, 0.10, 0.34, 4)       # High wingback
    arm_box(-0.17, 0.0, 0.24, 0.08, 0.34, 0.18, 4)      # Left armrest
    arm_box(0.17, 0.0, 0.24, 0.08, 0.34, 0.18, 4)       # Right armrest
    for lx in (-0.14, 0.14):
        for ly in (-0.13, 0.13):
            arm_box(lx, ly, 0.05, 0.04, 0.04, 0.10, 0)  # Wooden legs
    # Tiny balcony wooden side stool with mini stacked books
    stool_p = th_pt(0.04, -1.08, 0.20)
    ret_s = bmesh.ops.create_cone(bm_in, cap_ends=True, cap_tris=False, segments=10,
                                  radius1=0.11, radius2=0.11, depth=0.035, matrix=Matrix.Translation(stool_p))
    for v in ret_s["verts"]:
        for f in v.link_faces:
            f.material_index = 1
    add_tube(bm_in, [th_pt(0.04, -1.08, 0.02), stool_p], 0.025, segs=6, cap_ends=True, mat_idx=0)
    add_box(bm_in, stool_p + Vector((0, 0, 0.045)), (0.12, 0.09, 0.04), rot_euler=(0, 0, 0.4), mat_idx=5)

    bmesh.ops.recalc_face_normals(bm_in, faces=bm_in.faces)
    mesh_in = bpy.data.meshes.new("Treehouse_Interior_Props_Mesh")
    bm_in.to_mesh(mesh_in)
    bm_in.free()
    set_smooth(mesh_in, False)
    link_obj(
        "Treehouse_Interior_And_Balcony",
        mesh_in,
        col,
        [mats["dark_timber"], mats["warm_timber"], mats["brass"], mats["lantern_glow"], mats["velvet"]] + mats["mini_books"],
    )

    # --- E. Winding Miniature Spiral Timber Staircase Hugging the Oak Trunk ---
    bm_st = bmesh.new()
    # Mats: 0=warm_timber, 1=dark_timber, 2=stone, 3=rope
    # Climbs from stone landing near footbridge (-1.92, -1.22) spiraling gracefully up to right balcony (z_floor1)!
    n_steps = 17
    st_z0 = book_surface_z(-1.92, -1.22) + 0.04
    st_z1 = z_floor1 - 0.02
    # Ground stone landing step
    add_box(bm_st, (-1.90, -1.22, st_z0 - 0.08), (0.58, 0.56, 0.22), rot_euler=(0, 0, 0.2), mat_idx=2)

    handrail_pts = []
    inner_pts = []
    # Spiral sweeps around front-right of oak trunk: center approx (-2.90, -0.35), radius ~1.18 -> 1.05
    scx, scy = -2.92, -0.22
    for i in range(n_steps):
        t = i / (n_steps - 1)
        # Angle goes from -48 deg (front-right facing bridge) sweeping gently up to +18 deg (right balcony landing)
        ang = math.radians(-52.0 + 78.0 * t)
        rad = 1.24 - 0.14 * t
        sx = scx + math.cos(ang) * rad
        sy = scy + math.sin(ang) * rad
        sz = st_z0 + (st_z1 - st_z0) * t
        # Individual timber tread oriented radially outward
        add_box(bm_st, (sx, sy, sz), (0.52, 0.20, 0.055), rot_euler=(0, 0, ang), mat_idx=0)
        # Support bracket post under every 4th step down to curved page!
        if i % 4 == 2:
            z_p = book_surface_z(sx, sy)
            add_tube(bm_st, [(sx, sy, z_p - 0.06), (sx, sy, sz - 0.02)], 0.042, segs=6, cap_ends=True, mat_idx=1)
        # Outer handrail post & curve
        ox = scx + math.cos(ang) * (rad + 0.24)
        oy = scy + math.sin(ang) * (rad + 0.24)
        if i % 2 == 0 or i == n_steps - 1:
            add_tube(bm_st, [(ox, oy, sz), (ox, oy, sz + 0.44)], 0.024, segs=6, cap_ends=True, mat_idx=1)
        handrail_pts.append((ox, oy, sz + 0.44))
        inner_pts.append((sx, sy, sz - 0.05))

    add_tube(bm_st, handrail_pts, 0.026, segs=7, cap_ends=True, mat_idx=3)
    add_tube(bm_st, inner_pts, 0.055, segs=7, cap_ends=True, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
    mesh_st = bpy.data.meshes.new("Treehouse_Spiral_Stairs_Mesh")
    bm_st.to_mesh(mesh_st)
    bm_st.free()
    set_smooth(mesh_st, False)
    link_obj("Treehouse_Spiral_Staircase", mesh_st, col, [mats["warm_timber"], mats["dark_timber"], mats["stone"], mats["rope"]])

    return interior_lights


# ==============================================================================
# PART 2: RIGHT PAGE WORLD — OBSERVATORY LIBRARY TOWER, ARMILLARY SPHERE & SIGNBOARD
# ==============================================================================
def build_right_observatory_tower(col, mats):
    """Build Observatory Library Tower, Recessed Bookshelves, Telescope, Armillary_Sphere_Rings & Signboard."""
    tx, ty = 3.18, 0.42
    z_base = book_surface_z(tx, ty)
    tower_lights = []

    # --- A. Stepped Stone Courtyard Terrace & Winding Exterior Stone Steps ---
    bm_terr = bmesh.new()
    # Mats: 0=stone, 1=river_rock, 2=moss, 3=iron, 4=lantern_glow
    # Semicircular flagstone courtyard terrace hugging the curved right page!
    segs_t = 28
    terr_r = 2.08
    z_terr_top = z_base + 0.26
    top_ring = []
    bot_ring = []
    for k in range(segs_t):
        ang = 2.0 * math.pi * k / segs_t
        px = tx + math.cos(ang) * terr_r
        py = ty + math.sin(ang) * terr_r
        zb = book_surface_z(px, py) - 0.14
        top_ring.append(bm_terr.verts.new((px, py, z_terr_top)))
        bot_ring.append(bm_terr.verts.new((px, py, zb)))
    f_top = bm_terr.faces.new(top_ring)
    f_top.material_index = 0
    for k in range(segs_t):
        kn = (k + 1) % segs_t
        f = bm_terr.faces.new((bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k]))
        f.material_index = 0
    # Continuous sculpted curved stone courtyard parapet wall (with open stair entry gap at -158..-122 deg!)
    # Replaces separated LEGO-like curb blocks with true architectural storybook masonry!
    par_segs = 28
    a_start = math.radians(-120.0)
    a_end = math.radians(202.0)  # Wraps gracefully around front-right, right, back, and back-left!
    r_in_p = terr_r - 0.19
    r_out_p = terr_r + 0.02
    z_p0 = z_terr_top - 0.02
    z_p1 = z_terr_top + 0.26
    vi_b, vi_t, vo_b, vo_t = [], [], [], []
    for k in range(par_segs + 1):
        ang = a_start + (a_end - a_start) * (k / par_segs)
        ca, sa = math.cos(ang), math.sin(ang)
        vi_b.append(bm_terr.verts.new((tx + ca * r_in_p, ty + sa * r_in_p, z_p0)))
        vi_t.append(bm_terr.verts.new((tx + ca * r_in_p, ty + sa * r_in_p, z_p1)))
        vo_b.append(bm_terr.verts.new((tx + ca * r_out_p, ty + sa * r_out_p, z_p0)))
        vo_t.append(bm_terr.verts.new((tx + ca * r_out_p, ty + sa * r_out_p, z_p1)))
    for k in range(par_segs):
        for q in [
            (vo_b[k], vo_b[k + 1], vo_t[k + 1], vo_t[k]),
            (vi_t[k], vi_t[k + 1], vi_b[k + 1], vi_b[k]),
            (vo_t[k], vo_t[k + 1], vi_t[k + 1], vi_t[k]),
        ]:
            f = bm_terr.faces.new(q)
            f.material_index = 0
    # Cap both ends of parapet wall cleanly
    bm_terr.faces.new((vi_b[0], vo_b[0], vo_t[0], vi_t[0])).material_index = 0
    bm_terr.faces.new((vo_b[-1], vi_b[-1], vi_t[-1], vo_t[-1])).material_index = 0
    # 7 Carved stone parapet piers topped with gleaming antique brass finial spheres!
    for idx_p in range(7):
        ang = a_start + (a_end - a_start) * (idx_p / 6.0)
        px = tx + math.cos(ang) * (terr_r - 0.08)
        py = ty + math.sin(ang) * (terr_r - 0.08)
        add_box(bm_terr, (px, py, z_terr_top + 0.18), (0.28, 0.28, 0.40), rot_euler=(0, 0, ang), mat_idx=0)
        add_box(bm_terr, (px, py, z_terr_top + 0.40), (0.33, 0.33, 0.06), rot_euler=(0, 0, ang), mat_idx=0)
        ret_fin = bmesh.ops.create_icosphere(bm_terr, subdivisions=2, radius=0.068,
                                             matrix=Matrix.Translation((px, py, z_terr_top + 0.49)))
        for v in ret_fin["verts"]:
            for f in v.link_faces:
                f.material_index = 4

    # Winding Exterior Stone Steps climbing from right footbridge abutment (+1.68, -1.28) up to tower door!
    n_s = 12
    rail_outer_pts = []
    for i in range(n_s):
        t = i / (n_s - 1)
        sx = 1.74 + 0.72 * t + 0.18 * math.sin(t * math.pi)
        sy = -1.30 + 0.46 * t - 0.24 * math.sin(t * math.pi)
        zp = book_surface_z(sx, sy)
        sz_top = (book_surface_z(1.74, -1.30) + 0.05) * (1 - t) + (z_terr_top + 0.04) * t
        h_step = max(0.20, sz_top - zp + 0.16)
        ang = math.radians(28 - 22 * t)
        add_box(bm_terr, (sx, sy, sz_top - h_step * 0.5), (0.68, 0.30, h_step), rot_euler=(0, 0, ang), mat_idx=0)
        # Delicate curved wrought-iron handrail along outer edge of stone steps!
        rx = sx + 0.10
        ry = sy - 0.30
        if i % 3 == 0 or i == n_s - 1:
            add_tube(bm_terr, [(rx, ry, sz_top), (rx, ry, sz_top + 0.46)], 0.018, segs=6, cap_ends=True, mat_idx=3)
        rail_outer_pts.append((rx, ry, sz_top + 0.46))
    add_tube(bm_terr, rail_outer_pts, 0.022, segs=7, cap_ends=True, mat_idx=3)

    # Stone pedestal base for the Brass Armillary Sphere on front-right terrace (`x=+3.88, y=-1.36`)
    arm_x, arm_y = 3.88, -1.36
    arm_z0 = z_terr_top
    for rad_p, h_p, dz_p in [(0.44, 0.14, 0.07), (0.34, 0.14, 0.21), (0.24, 0.56, 0.56), (0.36, 0.10, 0.89)]:
        ret = bmesh.ops.create_cone(bm_terr, cap_ends=True, cap_tris=False, segments=8,
                                    radius1=rad_p, radius2=rad_p * 0.96, depth=h_p,
                                    matrix=Matrix.Translation((arm_x, arm_y, arm_z0 + dz_p)))
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0

    bmesh.ops.recalc_face_normals(bm_terr, faces=bm_terr.faces)
    mesh_terr = bpy.data.meshes.new("Tower_Courtyard_Stairs_Mesh")
    bm_terr.to_mesh(mesh_terr)
    bm_terr.free()
    set_smooth(mesh_terr, False)
    link_obj("Observatory_Courtyard_And_Stairs", mesh_terr, col, [mats["stone"], mats["river_rock"], mats["moss"], mats["iron"], mats["brass"]])

    # --- B. Armillary_Sphere_Rings (DISTINCT NAMED OBJECT FOR FUTURE ANIMATION!) ---
    bm_arm = bmesh.new()
    # Mats: 0=brass, 1=gold, 2=lantern_glow
    arm_c = Vector((arm_x, arm_y, arm_z0 + 1.48))
    # Pedestal cradle fork holding the sphere
    add_tube(bm_arm, [(arm_x, arm_y, arm_z0 + 0.94), (arm_x, arm_y, arm_z0 + 1.08)], 0.048, segs=10, cap_ends=True, mat_idx=0)
    cradle_pts = []
    for k in range(13):
        a = math.radians(-165 + k * 12.5)
        cradle_pts.append(arm_c + Vector((math.cos(a) * 0.48, 0.0, math.sin(a) * 0.48)))
    add_tube(bm_arm, cradle_pts, 0.024, segs=8, cap_ends=True, mat_idx=0)

    def add_armillary_ring(radius, tube_r, rot_euler, mat_i=0, segs_major=36):
        rm = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        pts = []
        for k in range(segs_major + 1):
            a = 2.0 * math.pi * k / segs_major
            p = arm_c + (rm @ Vector((math.cos(a) * radius, math.sin(a) * radius, 0.0)))
            pts.append(p)
        add_tube(bm_arm, pts, tube_r, segs=8, cap_ends=False, mat_idx=mat_i)

    # 5 Gleaming Concentric Brass Rings (Horizon, Meridian, Equator, Wide Ecliptic Zodiac Band, Inner Solstitial)
    add_armillary_ring(0.45, 0.022, (0.0, 0.0, 0.0), mat_i=0)                              # Horizon ring
    add_armillary_ring(0.42, 0.020, (math.radians(90), 0.0, math.radians(-22)), mat_i=0)   # Meridian ring
    add_armillary_ring(0.37, 0.018, (math.radians(24), math.radians(-18), 0.0), mat_i=1)   # Celestial equator
    add_armillary_ring(0.33, 0.026, (math.radians(-38), math.radians(22), 0.0), mat_i=1)   # Ecliptic zodiac ring
    add_armillary_ring(0.25, 0.015, (math.radians(78), math.radians(32), 0.0), mat_i=0)    # Inner colure ring

    # Tilted polar axis arrow rod piercing the sphere
    axis_dir = Vector((-0.36, -0.22, 0.90)).normalized()
    add_tube(bm_arm, [arm_c - axis_dir * 0.56, arm_c + axis_dir * 0.62], 0.014, segs=8, cap_ends=True, mat_idx=1)
    # Arrowhead tip on polar axis
    tip_m = Matrix.Translation(arm_c + axis_dir * 0.64) @ axis_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()
    ret_arr = bmesh.ops.create_cone(bm_arm, cap_ends=True, cap_tris=False, segments=8, radius1=0.042, radius2=0.0, depth=0.11, matrix=tip_m)
    for v in ret_arr["verts"]:
        for f in v.link_faces:
            f.material_index = 1
    # Tiny glowing golden sun-orb suspended at center of armillary sphere!
    ret_sun = bmesh.ops.create_icosphere(bm_arm, subdivisions=3, radius=0.088, matrix=Matrix.Translation(arm_c))
    for v in ret_sun["verts"]:
        for f in v.link_faces:
            f.material_index = 2

    bmesh.ops.recalc_face_normals(bm_arm, faces=bm_arm.faces)
    mesh_arm = bpy.data.meshes.new("Armillary_Sphere_Rings_Mesh")
    bm_arm.to_mesh(mesh_arm)
    bm_arm.free()
    set_smooth(mesh_arm, True)
    link_obj("Armillary_Sphere_Rings", mesh_arm, col, [mats["brass"], mats["gold"], mats["lantern_glow"]])

    # --- C. Crisp PIL Signboard Plaque ("星页书馆" + "LIBRIS OBSERVATORY") Beside Footbridge Entrance! ---
    bm_sg = bmesh.new()
    uv_sg = bm_sg.loops.layers.uv.verify()
    # Mats: 0=dark_timber, 1=iron, 2=brass, 3=signboard, 4=lantern_glow
    sg_x, sg_y = 1.82, -2.28
    sg_z0 = book_surface_z(sg_x, sg_y)
    # Orient signboard facing front-left ~18 deg so BOTH hero and close1 read it crystal-clearly!
    sg_rot = Matrix.Rotation(math.radians(-18.0), 4, "Z")
    sg_o = Vector((sg_x, sg_y, sg_z0))

    def sg_pt(lx, ly, lz):
        return sg_o + (sg_rot @ Vector((lx, ly, lz)))

    def sg_box(lx, ly, lz, sx, sy, sz, mi):
        c = sg_pt(lx, ly, lz)
        m = Matrix.Translation(c) @ sg_rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
        ret = bmesh.ops.create_cube(bm_sg, size=1.0, matrix=m)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = mi

    # Ornate twin dark-timber & wrought-iron signpost frame
    sg_box(-0.56, 0.0, 0.56, 0.085, 0.085, 1.24, 0)  # Left upright post
    sg_box(0.56, 0.0, 0.56, 0.085, 0.085, 1.24, 0)   # Right upright post
    sg_box(0.0, 0.0, 1.18, 1.32, 0.14, 0.08, 0)      # Little peaked roof crossbeam
    sg_box(0.0, 0.0, 1.25, 1.36, 0.24, 0.05, 1)      # Wrought-iron weather hood
    # Brass finial knobs atop both posts
    for sx in (-0.56, 0.56):
        ret_k = bmesh.ops.create_icosphere(bm_sg, subdivisions=2, radius=0.058, matrix=Matrix.Translation(sg_pt(sx, 0.0, 1.29)))
        for v in ret_k["verts"]:
            for f in v.link_faces:
                f.material_index = 2

    # Signboard solid backing frame (`1.04m wide x 0.52m tall`, exact 2:1 matching 1024x512 PIL texture!)
    sg_box(0.0, 0.0, 0.84, 1.08, 0.075, 0.56, 2)     # Brass-trimmed outer frame
    # Front UV-mapped plaque quad (`y = -0.042` facing camera!)
    pw, ph = 0.51, 0.255
    zc = 0.84
    v0 = bm_sg.verts.new(sg_pt(-pw, -0.042, zc - ph))
    v1 = bm_sg.verts.new(sg_pt(pw, -0.042, zc - ph))
    v2 = bm_sg.verts.new(sg_pt(pw, -0.042, zc + ph))
    v3 = bm_sg.verts.new(sg_pt(-pw, -0.042, zc + ph))
    f_front = bm_sg.faces.new((v0, v1, v2, v3))
    f_front.material_index = 3
    for lp, uv in zip(f_front.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        lp[uv_sg].uv = uv
    # Back plaque face too (readable from alt / rear angles)
    b0 = bm_sg.verts.new(sg_pt(pw, 0.042, zc - ph))
    b1 = bm_sg.verts.new(sg_pt(-pw, 0.042, zc - ph))
    b2 = bm_sg.verts.new(sg_pt(-pw, 0.042, zc + ph))
    b3 = bm_sg.verts.new(sg_pt(pw, 0.042, zc + ph))
    f_back = bm_sg.faces.new((b0, b1, b2, b3))
    f_back.material_index = 3
    for lp, uv in zip(f_back.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        lp[uv_sg].uv = uv

    # Tiny warm overhanging brass picture-lamp over signboard
    add_tube(bm_sg, [sg_pt(0.0, -0.05, 1.18), sg_pt(0.0, -0.22, 1.18), sg_pt(0.0, -0.22, 1.12)], 0.015, segs=6, cap_ends=True, mat_idx=2)
    ret_sl = bmesh.ops.create_icosphere(bm_sg, subdivisions=2, radius=0.042, matrix=Matrix.Translation(sg_pt(0.0, -0.22, 1.10)))
    for v in ret_sl["verts"]:
        for f in v.link_faces:
            f.material_index = 4

    bmesh.ops.recalc_face_normals(bm_sg, faces=bm_sg.faces)
    mesh_sg = bpy.data.meshes.new("Signboard_Plaque_Mesh")
    bm_sg.to_mesh(mesh_sg)
    bm_sg.free()
    set_smooth(mesh_sg, False)
    link_obj("Signboard_Libris_Observatory", mesh_sg, col, [mats["dark_timber"], mats["iron"], mats["brass"], mats["signboard"], mats["lantern_glow"]])

    # --- D. Heroic Storybook Observatory Library Tower ---
    bm_tw = bmesh.new()
    # Mats: 0=stone, 1=plaster, 2=dark_timber, 3=warm_timber, 4=slate_0, 5=slate_1, 6=gold, 7=brass, 8=iron,
    #       9=clear_glass, 10=window_glow, 11=interior_wall, 12=lantern_glow, 13=lens
    z1_bot = z_terr_top - 0.05         # ~2.35
    z1_top = z1_bot + 2.15             # ~4.50 (Tier 1: Stone Library Base)
    z2_top = z1_top + 2.45             # ~6.95 (Tier 2: Corbeled Timber-Plaster Library Hall with Tall Arched Windows!)
    z3_top = z2_top + 1.15             # ~8.10 (Tier 3: Observatory Gallery & Telescope Dormer)
    z4_tip = z3_top + 2.35             # ~10.45 (Tier 4: Crooked Midnight-Blue Slate Conical Spire!)

    # 1) Tier 1: Slightly Tapered Stone Cylindrical Tower Base (16 sides, subtle storybook taper!)
    ret_t1 = bmesh.ops.create_cone(
        bm_tw, cap_ends=True, cap_tris=False, segments=16,
        radius1=1.34, radius2=1.22, depth=(z1_top - z1_bot),
        matrix=Matrix.Translation((tx, ty, (z1_bot + z1_top) * 0.5))
    )
    for v in ret_t1["verts"]:
        for f in v.link_faces:
            f.material_index = 0

    # Stone buttress pilasters & proud sculpted ashlar masonry quoin blocks around Tier 1!
    rng_q = random.Random(314)
    for k in range(8):
        ang = k * math.pi / 4.0 + 0.22
        px = tx + math.cos(ang) * 1.28
        py = ty + math.sin(ang) * 1.28
        add_box(bm_tw, (px, py, (z1_bot + z1_top) * 0.5 - 0.10), (0.24, 0.22, 1.95), rot_euler=(0, 0, ang), mat_idx=0)
        # Alternating proud stone quoins climbing each buttress
        for qi in range(5):
            qz = z1_bot + 0.22 + qi * 0.36
            qw = 0.28 if qi % 2 == 0 else 0.22
            add_box(bm_tw, (tx + math.cos(ang) * 1.31, ty + math.sin(ang) * 1.31, qz),
                    (0.24, qw, 0.22), rot_euler=(0, 0, ang), mat_idx=0)
    # Random proud rustic ashlar stone blocks studded across Tier 1 cylindrical drum
    for bi in range(28):
        ba = rng_q.uniform(0.0, 2.0 * math.pi)
        # Keep clear of entrance door (-132 deg) and lower reading windows (-62, +12 deg)
        if any(abs(((math.degrees(ba) - d + 180) % 360) - 180) < 22 for d in (-132, -62, 12)):
            continue
        bz = rng_q.uniform(z1_bot + 0.18, z1_top - 0.34)
        rad_b = 1.33 - 0.10 * ((bz - z1_bot) / (z1_top - z1_bot))
        add_box(bm_tw, (tx + math.cos(ba) * rad_b, ty + math.sin(ba) * rad_b, bz),
                (0.10, rng_q.uniform(0.24, 0.42), rng_q.uniform(0.14, 0.24)), rot_euler=(0, 0, ba), mat_idx=0)

    # Stone cornice ring at top of Tier 1
    ret_c1 = bmesh.ops.create_cone(
        bm_tw, cap_ends=True, cap_tris=False, segments=16,
        radius1=1.26, radius2=1.42, depth=0.22,
        matrix=Matrix.Translation((tx, ty, z1_top - 0.06))
    )
    for v in ret_c1["verts"]:
        for f in v.link_faces:
            f.material_index = 0

    # TRUE Gothic Arched Dark-Oak & Iron Library Entrance Portal (`angle = -132 deg`, clearly recessed & detailed!)
    door_ang = math.radians(-132.0)
    dx_d = math.cos(door_ang)
    dy_d = math.sin(door_ang)
    out_d = Vector((dx_d, dy_d, 0.0))
    tang_d = Vector((-dy_d, dx_d, 0.0))
    p_door = Vector((tx + dx_d * 1.32, ty + dy_d * 1.32, z1_bot + 0.62))
    # Stone twin jamb pilasters + carved lintel hood framing a real recessed dark-oak double door!
    for sd in (-0.42, 0.42):
        add_box(bm_tw, p_door + tang_d * sd + out_d * 0.04, (0.28, 0.16, 1.24), rot_euler=(0, 0, door_ang), mat_idx=0)
    add_box(bm_tw, p_door + Vector((0, 0, 0.64)) + out_d * 0.06, (0.32, 1.04, 0.16), rot_euler=(0, 0, door_ang), mat_idx=0)
    # Stone pointed arch pediment hood over portal
    add_box(bm_tw, p_door + Vector((0, 0, 0.78)) + out_d * 0.04, (0.24, 0.76, 0.16), rot_euler=(0, 0, door_ang), mat_idx=0)
    # Recessed Dark Walnut Double Oak Doors (clearly OUTSIDE the tower drum at +0.05 so NEVER buried!)
    add_box(bm_tw, p_door + out_d * 0.05 + Vector((0, 0, -0.06)), (0.12, 0.68, 1.06), rot_euler=(0, 0, door_ang), mat_idx=2)
    # Center door seam + wrought-iron horizontal strap hinges + twin brass ring handles!
    add_box(bm_tw, p_door + out_d * 0.115 + Vector((0, 0, -0.06)), (0.03, 0.032, 1.04), rot_euler=(0, 0, door_ang), mat_idx=8)
    for hz in (-0.34, 0.18):
        add_box(bm_tw, p_door + out_d * 0.115 + Vector((0, 0, hz)), (0.03, 0.64, 0.048), rot_euler=(0, 0, door_ang), mat_idx=8)
    for sd in (-0.12, 0.12):
        ret_kn = bmesh.ops.create_icosphere(bm_tw, subdivisions=2, radius=0.032,
                                            matrix=Matrix.Translation(p_door + out_d * 0.14 + tang_d * sd + Vector((0, 0, -0.06))))
        for v in ret_kn["verts"]:
            for f in v.link_faces:
                f.material_index = 7
    # Warm glowing leaded-glass transom fanlight perched over oak doors!
    add_box(bm_tw, p_door + out_d * 0.08 + Vector((0, 0, 0.50)), (0.08, 0.58, 0.22), rot_euler=(0, 0, door_ang), mat_idx=10)
    add_box(bm_tw, p_door + out_d * 0.12 + Vector((0, 0, 0.50)), (0.03, 0.03, 0.24), rot_euler=(0, 0, door_ang), mat_idx=8)

    # Twin Real Hexagonal Wrought-Iron Caged Wall Lantern Sconces flanking portal (ZERO bare white orbs!)
    for sd in (-0.54, 0.54):
        sp = p_door + out_d * 0.24 + tang_d * sd + Vector((0, 0, 0.24))
        # Iron wall bracket arm
        add_tube(bm_tw, [p_door + out_d * 0.08 + tang_d * sd + Vector((0, 0, 0.30)), sp + Vector((0, 0, 0.10))], 0.014, segs=6, cap_ends=True, mat_idx=8)
        # Warm amber glass core + hexagonal iron cap + brass base cup
        ret_sc = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=6, radius1=0.045, radius2=0.062, depth=0.12,
                                       matrix=Matrix.Translation(sp))
        for v in ret_sc["verts"]:
            for f in v.link_faces:
                f.material_index = 12
        ret_scap = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=6, radius1=0.085, radius2=0.015, depth=0.07,
                                         matrix=Matrix.Translation(sp + Vector((0, 0, 0.09))))
        for v in ret_scap["verts"]:
            for f in v.link_faces:
                f.material_index = 8
        ret_sbot = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=6, radius1=0.03, radius2=0.055, depth=0.04,
                                         matrix=Matrix.Translation(sp - Vector((0, 0, 0.08))))
        for v in ret_sbot["verts"]:
            for f in v.link_faces:
                f.material_index = 7
    tower_lights.append(("Tower_Entrance_Glow", p_door + out_d * 0.42 + Vector((0, 0, 0.22)), 28.0, (1.0, 0.62, 0.20)))

    # 2 Glowing Ground-Floor Reading Windows on front-right & front (`-62 deg`, `+15 deg`)
    for w_deg in (-62.0, 12.0):
        wa = math.radians(w_deg)
        wp = Vector((tx + math.cos(wa) * 1.29, ty + math.sin(wa) * 1.29, z1_bot + 1.05))
        add_box(bm_tw, wp, (0.16, 0.56, 0.82), rot_euler=(0, 0, wa), mat_idx=0)
        add_box(bm_tw, wp + Vector((math.cos(wa) * 0.06, math.sin(wa) * 0.06, 0.0)), (0.08, 0.42, 0.66), rot_euler=(0, 0, wa), mat_idx=10)
        add_box(bm_tw, wp + Vector((math.cos(wa) * 0.09, math.sin(wa) * 0.09, 0.0)), (0.04, 0.035, 0.68), rot_euler=(0, 0, wa), mat_idx=8)

    # 2) Tier 2: Storybook Corbeled Wider Library Hall (`z1_top` to `z2_top`) WITH REAL HOLLOW ARCHED WINDOWS!
    # Built as 12 architectural wall bays around radius 1.44 -> 1.50; 3 front-facing bays are DEEP OPEN RECESSED BOOKSHELF WINDOWS!
    r2_in = 1.08
    r2_out = 1.46
    # 12 Carved Dark-Timber Corbel Brackets under the cantilevered upper hall!
    for k in range(12):
        ang = k * math.pi / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        add_tube(
            bm_tw,
            [(tx + ca * 1.18, ty + sa * 1.18, z1_top - 0.36), (tx + ca * 1.46, ty + sa * 1.46, z1_top + 0.06)],
            0.075, segs=6, cap_ends=True, mat_idx=2
        )

    # Tier 2 Floor slab, Ceiling slab & Inner glowing library drum core (recessed behind windows!)
    ret_f2 = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=16, radius1=1.48, radius2=1.48, depth=0.14,
                                   matrix=Matrix.Translation((tx, ty, z1_top + 0.07)))
    ret_c2 = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=16, radius1=1.56, radius2=1.56, depth=0.16,
                                   matrix=Matrix.Translation((tx, ty, z2_top - 0.05)))
    for ret_s in (ret_f2, ret_c2):
        for v in ret_s["verts"]:
            for f in v.link_faces:
                f.material_index = 2

    # Warm glowing recessed inner cylindrical drum (`r = 0.88`, visible behind interior bookshelves!)
    ret_core = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=16, radius1=0.88, radius2=0.88, depth=(z2_top - z1_top - 0.2),
                                     matrix=Matrix.Translation((tx, ty, (z1_top + z2_top) * 0.5)))
    for v in ret_core["verts"]:
        for f in v.link_faces:
            f.material_index = 11

    # 12 Wall Bays around Tier 2:
    # Angles: bay k spans ang0..ang1 where ang = -150 + k*30 deg.
    # Let's make 4 tall OPEN RECESSED BOOKSHELF WINDOWS facing:
    #   Bay 0: -135 deg (front-left, facing hero & bridge!)
    #   Bay 2: -75 deg  (front-right, facing hero & close2!)
    #   Bay 4: -15 deg  (right, facing alt & close2!)
    #   Bay 9: +135 deg (back-left, warm glow toward oak!)
    open_bays = {0, 2, 4, 9}
    n_bays = 12
    for k in range(n_bays):
        ang_c = math.radians(-135.0 + k * 30.0)
        ca, sa = math.cos(ang_c), math.sin(ang_c)
        # Corner half-timbered vertical pilaster between every bay!
        ang_p = math.radians(-150.0 + k * 30.0)
        px, py = tx + math.cos(ang_p) * 1.47, ty + math.sin(ang_p) * 1.47
        add_box(bm_tw, (px, py, (z1_top + z2_top) * 0.5), (0.16, 0.16, z2_top - z1_top), rot_euler=(0, 0, ang_p), mat_idx=2)

        bay_w = 2.0 * 1.45 * math.sin(math.pi / n_bays) + 0.04
        bx, by = tx + ca * 1.42, ty + sa * 1.42
        if k in open_bays:
            # OPEN HOLLOW TALL ARCHED LIBRARY WINDOW!
            # Bottom sill spandrel & top arched timber header (leaving 1.65m tall open window cavity!)
            add_box(bm_tw, (bx, by, z1_top + 0.24), (0.20, bay_w, 0.36), rot_euler=(0, 0, ang_c), mat_idx=1)
            add_box(bm_tw, (bx, by, z2_top - 0.24), (0.20, bay_w, 0.36), rot_euler=(0, 0, ang_c), mat_idx=1)
            # Projecting carved timber sill & Gothic window hood
            add_box(bm_tw, (tx + ca * 1.52, ty + sa * 1.52, z1_top + 0.42), (0.18, bay_w + 0.08, 0.08), rot_euler=(0, 0, ang_c), mat_idx=2)
            add_box(bm_tw, (tx + ca * 1.52, ty + sa * 1.52, z2_top - 0.40), (0.18, bay_w + 0.10, 0.09), rot_euler=(0, 0, ang_c), mat_idx=2)
            # Clear leaded window glass pane + slender wrought-iron Gothic mullions!
            w_h = (z2_top - 0.42) - (z1_top + 0.44)
            w_zc = (z1_top + 0.44 + z2_top - 0.42) * 0.5
            add_box(bm_tw, (tx + ca * 1.46, ty + sa * 1.46, w_zc), (0.02, bay_w - 0.08, w_h), rot_euler=(0, 0, ang_c), mat_idx=9)
            # Central vertical mullion + 2 horizontal transoms
            add_box(bm_tw, (tx + ca * 1.48, ty + sa * 1.48, w_zc), (0.04, 0.036, w_h), rot_euler=(0, 0, ang_c), mat_idx=8)
            for tz_off in (-0.36, 0.26):
                add_box(bm_tw, (tx + ca * 1.48, ty + sa * 1.48, w_zc + tz_off), (0.04, bay_w - 0.08, 0.032), rot_euler=(0, 0, ang_c), mat_idx=8)
            # Place warm golden practical interior light right behind each open library window!
            tower_lights.append((f"Tower_Lib_Light_{k}", Vector((tx + ca * 1.15, ty + sa * 1.15, w_zc + 0.15)), 75.0, (1.0, 0.70, 0.28)))
        else:
            # Solid cream-plaster bay with half-timbered cross-bracing & small glowing lancet slit
            add_box(bm_tw, (bx, by, (z1_top + z2_top) * 0.5), (0.18, bay_w, z2_top - z1_top - 0.12), rot_euler=(0, 0, ang_c), mat_idx=1)
            # Horizontal mid timber rail
            add_box(bm_tw, (tx + ca * 1.49, ty + sa * 1.49, (z1_top + z2_top) * 0.5), (0.08, bay_w, 0.09), rot_euler=(0, 0, ang_c), mat_idx=2)
            # Small glowing amber arched lancet window on alternating solid bays
            if k in (1, 3, 5, 7, 11):
                add_box(bm_tw, (tx + ca * 1.50, ty + sa * 1.50, (z1_top + z2_top) * 0.5 + 0.35), (0.06, 0.26, 0.54), rot_euler=(0, 0, ang_c), mat_idx=10)
                add_box(bm_tw, (tx + ca * 1.52, ty + sa * 1.52, (z1_top + z2_top) * 0.5 + 0.35), (0.04, 0.03, 0.56), rot_euler=(0, 0, ang_c), mat_idx=8)

    # 3) Tier 3: Octagonal Observatory Deck, Balustrade & Brass Telescope Dormer (`z2_top` to `z3_top`)
    # Cantilevered stone observatory gallery floor & wrought-iron balustrade walkway
    ret_obs_fl = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=16, radius1=1.68, radius2=1.74, depth=0.16,
                                       matrix=Matrix.Translation((tx, ty, z2_top + 0.06)))
    for v in ret_obs_fl["verts"]:
        for f in v.link_faces:
            f.material_index = 0
    # Observatory walkway balustrade posts + brass top handrail
    bal_pts = []
    for k in range(17):
        ang = 2.0 * math.pi * k / 16.0
        px = tx + math.cos(ang) * 1.66
        py = ty + math.sin(ang) * 1.66
        bal_pts.append((px, py, z2_top + 0.52))
        if k < 16:
            add_tube(bm_tw, [(px, py, z2_top + 0.12), (px, py, z2_top + 0.52)], 0.026, segs=6, cap_ends=True, mat_idx=8)
    add_tube(bm_tw, bal_pts, 0.032, segs=8, cap_ends=False, mat_idx=7)

    # Octagonal inner observatory room drum (`r = 1.16`)
    ret_t3 = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=8, radius1=1.20, radius2=1.14, depth=(z3_top - z2_top),
                                   matrix=Matrix.Translation((tx, ty, (z2_top + z3_top) * 0.5)))
    for v in ret_t3["verts"]:
        for f in v.link_faces:
            f.material_index = 1
    # Dark timber corner ribs + glowing upper observatory clerestory windows
    for k in range(8):
        ang = k * math.pi / 4.0 + math.pi / 8.0
        px = tx + math.cos(ang) * 1.15
        py = ty + math.sin(ang) * 1.15
        add_box(bm_tw, (px, py, (z2_top + z3_top) * 0.5), (0.12, 0.12, z3_top - z2_top), rot_euler=(0, 0, ang), mat_idx=2)
        wa = k * math.pi / 4.0
        add_box(bm_tw, (tx + math.cos(wa) * 1.12, ty + math.sin(wa) * 1.12, (z2_top + z3_top) * 0.5 + 0.08),
                (0.08, 0.44, 0.54), rot_euler=(0, 0, wa), mat_idx=10)

    # --- GLEAMING BRASS REFRACTING TELESCOPE PEEKING OUT OF UPPER OBSERVATORY DORMER! ---
    # Oriented toward front-left/upward (`azimuth = -118 deg`, elevation = `+24 deg`) so it shines dramatically in hero, close2 & alt!
    tele_az = math.radians(-118.0)
    tele_el = math.radians(24.0)
    t_dir = Vector((math.cos(tele_el) * math.cos(tele_az), math.cos(tele_el) * math.sin(tele_az), math.sin(tele_el))).normalized()
    # Arched dormer hood framing telescope exit
    dorm_p = Vector((tx + math.cos(tele_az) * 1.24, ty + math.sin(tele_az) * 1.24, z2_top + 0.66))
    add_box(bm_tw, dorm_p, (0.58, 0.66, 0.72), rot_euler=(0, 0, tele_az), mat_idx=2)
    add_box(bm_tw, dorm_p + Vector((0, 0, 0.42)), (0.68, 0.74, 0.14), rot_euler=(0, 0, tele_az), mat_idx=4)
    # Stepped brass telescope optical tube (3 tapered sections + flared objective dew shield + sapphire lens!)
    tele_base = dorm_p - t_dir * 0.15
    sections = [
        (0.00, 0.34, 0.075, 0.105, 7),  # Eyepiece drawtube
        (0.34, 0.92, 0.112, 0.145, 7),  # Main gleaming brass optical barrel
        (0.92, 1.24, 0.152, 0.168, 6),  # Gold-rimmed objective dew shield!
    ]
    q_tele = t_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()
    for s0, s1, r0, r1, mi in sections:
        mid = tele_base + t_dir * ((s0 + s1) * 0.5)
        ret_tb = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=16,
                                       radius1=r0, radius2=r1, depth=(s1 - s0),
                                       matrix=Matrix.Translation(mid) @ q_tele)
        for v in ret_tb["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    # Brass mounting rings & miniature parallel finder scope on top!
    for s_ring in (0.45, 0.85):
        rmid = tele_base + t_dir * s_ring
        ret_mr = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=16,
                                       radius1=0.155, radius2=0.155, depth=0.055,
                                       matrix=Matrix.Translation(rmid) @ q_tele)
        for v in ret_mr["verts"]:
            for f in v.link_faces:
                f.material_index = 6
    # Finder scope perched slightly above main barrel
    up_t = Vector((0, 0, 1))
    find_p = tele_base + t_dir * 0.68 + up_t * 0.21
    ret_fs = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=10,
                                   radius1=0.036, radius2=0.044, depth=0.46,
                                   matrix=Matrix.Translation(find_p) @ q_tele)
    for v in ret_fs["verts"]:
        for f in v.link_faces:
            f.material_index = 7
    # Glowing sapphire anti-reflective objective lens disk at telescope front!
    lens_p = tele_base + t_dir * 1.22
    ret_ln = bmesh.ops.create_cone(bm_tw, cap_ends=True, cap_tris=False, segments=16,
                                   radius1=0.145, radius2=0.145, depth=0.04,
                                   matrix=Matrix.Translation(lens_p) @ q_tele)
    for v in ret_ln["verts"]:
        for f in v.link_faces:
            f.material_index = 13

    # 4) Tier 4: CROOKED STEEP MIDNIGHT-BLUE SLATE CONICAL SPIRE + GILDED COPPER RIBS & WEATHERVANE!
    # Charming storybook bend: spire center curves subtly toward (-0.28, -0.06) near apex!
    spire_h = z4_tip - z3_top
    n_courses = 12
    spire_base_r = 1.54

    def spire_center(t):
        # Smooth whimsical storybook lean near top
        bend = (t ** 2.0) * 0.44
        return Vector((tx - bend, ty - bend * 0.22, z3_top + t * spire_h))

    # Inner dark slate core cone (prevents any hairline gaps between physical shingle courses)
    core_rings = []
    for k in range(n_courses + 1):
        t = k / n_courses
        c = spire_center(t)
        rad = spire_base_r * ((1.0 - t) ** 1.08) * 0.94 + 0.04 * (1 - t)
        ring = []
        for s in range(16):
            a = 2.0 * math.pi * s / 16.0
            ring.append(bm_tw.verts.new(c + Vector((math.cos(a) * rad, math.sin(a) * rad, 0.0))))
        core_rings.append(ring)
    for k in range(n_courses):
        for s in range(16):
            sn = (s + 1) % 16
            f = bm_tw.faces.new((core_rings[k][s], core_rings[k][sn], core_rings[k + 1][sn], core_rings[k + 1][s]))
            f.material_index = 4

    # 11 Physical Overlapping Courses of Midnight-Blue Slate Roof Shingles!
    for ci in range(n_courses - 1):
        t0 = ci / n_courses
        t1 = (ci + 1.18) / n_courses
        c0 = spire_center(t0)
        c1 = spire_center(min(1.0, t1))
        r0 = spire_base_r * ((1.0 - t0) ** 1.06) + 0.05
        r1 = spire_base_r * ((1.0 - min(0.98, t1)) ** 1.06) + 0.02
        n_sh = max(8, int(20 * (1.0 - t0 * 0.65)))
        ang_off = (ci % 2) * (math.pi / n_sh)
        for si in range(n_sh):
            a0 = ang_off + 2.0 * math.pi * si / n_sh
            a1 = ang_off + 2.0 * math.pi * (si + 0.92) / n_sh
            am = 0.5 * (a0 + a1)
            # Slightly proud overlapped shingle quad with small lip thickness
            p00 = c0 + Vector((math.cos(a0) * r0, math.sin(a0) * r0, -0.02))
            p10 = c0 + Vector((math.cos(a1) * r0, math.sin(a1) * r0, -0.02))
            p11 = c1 + Vector((math.cos(a1) * r1, math.sin(a1) * r1, 0.0))
            p01 = c1 + Vector((math.cos(a0) * r1, math.sin(a0) * r1, 0.0))
            out_n = Vector((math.cos(am), math.sin(am), 0.25)).normalized() * 0.032
            v_f = [bm_tw.verts.new(p + out_n) for p in (p00, p10, p11, p01)]
            v_b = [bm_tw.verts.new(p) for p in (p00, p10, p11, p01)]
            mi = 4 if ((ci + si) % 2 == 0) else 5
            f1 = bm_tw.faces.new(v_f)
            f1.material_index = mi
            # Bottom drip lip of each shingle catching moonlight!
            f_lip = bm_tw.faces.new((v_b[0], v_b[1], v_f[1], v_f[0]))
            f_lip.material_index = mi

    # 8 Gleaming Gilded Copper Ridge Ribs sweeping up the crooked conical spire!
    for k in range(8):
        a = k * math.pi / 4.0
        rib_pts = []
        for step in range(11):
            t = step / 10.0
            c = spire_center(t)
            rad = spire_base_r * ((1.0 - t) ** 1.06) + 0.075 * (1.0 - t * 0.6)
            rib_pts.append(c + Vector((math.cos(a) * rad, math.sin(a) * rad, 0.0)))
        add_tube(bm_tw, rib_pts, [0.028 * (1 - 0.55 * (i / 10.0)) for i in range(11)], segs=6, cap_ends=True, mat_idx=6)

    # Miniature Glowing Spire Dormer Skylight on front-right upper slope
    sk_c = spire_center(0.42) + Vector((0.46, -0.68, 0.0))
    add_box(bm_tw, sk_c, (0.36, 0.36, 0.42), rot_euler=(0, 0, math.radians(-55)), mat_idx=2)
    add_box(bm_tw, sk_c + Vector((0.12, -0.16, 0.0)), (0.10, 0.24, 0.30), rot_euler=(0, 0, math.radians(-55)), mat_idx=10)

    # Gilded Copper Crescent-Moon & Star Weathervane Finial at Spire Apex!
    apex = spire_center(1.0)
    add_tube(bm_tw, [apex - Vector((0, 0, 0.08)), apex + Vector((0, 0, 0.92))], 0.028, segs=8, cap_ends=True, mat_idx=6)
    # Ornamental gold finial spheres
    for dz_f, rf in [(0.08, 0.11), (0.30, 0.07), (0.94, 0.045)]:
        ret_f = bmesh.ops.create_icosphere(bm_tw, subdivisions=2, radius=rf, matrix=Matrix.Translation(apex + Vector((0, 0, dz_f))))
        for v in ret_f["verts"]:
            for f in v.link_faces:
                f.material_index = 6
    # Crossbar arrow vane (facing stylishly toward front-left)
    vane_dir = Vector((0.86, -0.50, 0.0)).normalized()
    vp = apex + Vector((0, 0, 0.62))
    add_tube(bm_tw, [vp - vane_dir * 0.56, vp + vane_dir * 0.56], 0.018, segs=6, cap_ends=True, mat_idx=6)
    # Crescent moon ornament perched on the weathervane!
    c_pts = []
    for k in range(13):
        a = math.radians(-125 + k * 21)
        p = vp + Vector((0, 0, 0.24)) + vane_dir * (math.cos(a) * 0.22) + Vector((0, 0, math.sin(a) * 0.22))
        c_pts.append(p)
    add_tube(bm_tw, c_pts, [0.012 + 0.026 * math.sin(math.pi * i / 12.0) for i in range(13)], segs=6, cap_ends=True, mat_idx=6)
    # Glowing tiny star perched inside crescent!
    ret_st = bmesh.ops.create_icosphere(bm_tw, subdivisions=2, radius=0.048, matrix=Matrix.Translation(vp + Vector((0, 0, 0.26)) - vane_dir * 0.06))
    for v in ret_st["verts"]:
        for f in v.link_faces:
            f.material_index = 12

    bmesh.ops.recalc_face_normals(bm_tw, faces=bm_tw.faces)
    mesh_tw = bpy.data.meshes.new("Observatory_Library_Tower_Mesh")
    bm_tw.to_mesh(mesh_tw)
    bm_tw.free()
    set_smooth(mesh_tw, False)
    link_obj(
        "Observatory_Library_Tower",
        mesh_tw,
        col,
        [
            mats["stone"], mats["plaster"], mats["dark_timber"], mats["warm_timber"],
            mats["slate_0"], mats["slate_1"], mats["gold"], mats["brass"], mats["iron"],
            mats["clear_glass"], mats["window_glow"], mats["interior_wall"], mats["lantern_glow"], mats["lens"],
        ],
    )

    # --- E. Curved Multi-Tier Interior Library Bookshelves & Brass Ladder (Visible Through Tall Arched Windows!) ---
    bm_bk = bmesh.new()
    # Mats: 0=dark_timber, 1=brass, 2..7=mini_books
    rng_tb = random.Random(717)
    shelf_zs = [z1_top + 0.48, z1_top + 0.84, z1_top + 1.20, z1_top + 1.56, z1_top + 1.92]
    for k in open_bays:
        ang_c = math.radians(-135.0 + k * 30.0)
        out_v = Vector((math.cos(ang_c), math.sin(ang_c), 0.0))
        tang_v = Vector((-out_v.y, out_v.x, 0.0))
        up_v = Vector((0.0, 0.0, 1.0))
        # Position bookshelves cleanly inside each tall arched window (`r = 1.02` so clearly visible through glass!)
        for sz in shelf_zs:
            sc = Vector((tx, ty, sz)) + out_v * 1.02
            m = Matrix.Translation(sc) @ Matrix.Rotation(ang_c, 4, "Z") @ Matrix.Diagonal((0.24, 0.72, 0.038, 1.0))
            ret = bmesh.ops.create_cube(bm_bk, size=1.0, matrix=m)
            for v in ret["verts"]:
                for f in v.link_faces:
                    f.material_index = 0
            if sz < z1_top + 1.88:
                add_book_row(
                    bm_bk,
                    sc - tang_v * 0.34 + up_v * 0.02,
                    tang_v, up_v, out_v,
                    0.68, (0.18, 0.28), 0.16, rng_tb, 2, len(mats["mini_books"])
                )
        # Gleaming miniature rolling brass library ladder leaning in front of the center bay bookshelves!
        if k in (0, 2):
            l_bot = Vector((tx, ty, z1_top + 0.44)) + out_v * 1.24 + tang_v * 0.16
            l_top = Vector((tx, ty, z2_top - 0.42)) + out_v * 1.14 + tang_v * 0.16
            for side_l in (-0.09, 0.09):
                add_tube(bm_bk, [l_bot + tang_v * side_l, l_top + tang_v * side_l], 0.014, segs=6, cap_ends=True, mat_idx=1)
            for ri in range(6):
                tf = (ri + 0.8) / 6.6
                rp = l_bot * (1 - tf) + l_top * tf
                add_tube(bm_bk, [rp - tang_v * 0.09, rp + tang_v * 0.09], 0.011, segs=6, cap_ends=False, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_bk, faces=bm_bk.faces)
    mesh_bk = bpy.data.meshes.new("Tower_Interior_Bookshelves_Mesh")
    bm_bk.to_mesh(mesh_bk)
    bm_bk.free()
    set_smooth(mesh_bk, False)
    link_obj("Tower_Interior_Bookshelves", mesh_bk, col, [mats["dark_timber"], mats["brass"]] + mats["mini_books"])

    return tower_lights
