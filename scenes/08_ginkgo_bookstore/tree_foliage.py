"""Hero gnarled through-building Ginkgo tree, custom fan-shaped leaf clusters, hanging vines, shrubs, and fallen leaves."""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from env_base import ensure_collection, set_smooth
from building import TREE_CX, TREE_CY, BLDG_X0, BLDG_X1, BLDG_Y0, BLDG_Y1, Z_GROUND, Z_FLOOR1, Z_FLOOR2, Z_ROOF


def _add_swept_branch(bm, points, radii, segs=10, twist=0.25, fluting=0.0):
    """Sweep an organic circular/fluted tube along 3D points with smooth per-point radius."""
    rings = []
    n_pts = len(points)
    prev_up = Vector((0.0, 0.0, 1.0))
    for i, (pt, rad) in enumerate(zip(points, radii)):
        p = Vector(pt)
        if i == 0:
            tangent = (Vector(points[1]) - p).normalized()
        elif i == n_pts - 1:
            tangent = (p - Vector(points[i - 1])).normalized()
        else:
            tangent = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        if tangent.length < 1e-6:
            tangent = Vector((0, 0, 1))
        # Stable frame
        ref = Vector((1, 0, 0)) if abs(tangent.z) > 0.92 else Vector((0, 0, 1))
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()

        ring = []
        phase = i * twist
        for s in range(segs):
            a = (s / segs) * math.tau + phase
            r_mod = 1.0
            if fluting > 0.0:
                r_mod += fluting * math.sin(a * 4.0 + i * 0.35) + (fluting * 0.5) * math.cos(a * 7.0 - i * 0.5)
            offset = (side * math.cos(a) + up * math.sin(a)) * (rad * r_mod)
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    # Cap tip
    if len(rings[-1]) >= 3:
        bm.faces.new(rings[-1])


def _make_ginkgo_leaf_verts(bm, origin, rot_mat, scale=0.14):
    """Add one stylized bilobed fan-shaped ginkgo leaf with gentle organic cup curvature."""
    # Local leaf shape in XY plane (stem at (0,0), fan opening along +Y)
    pts_local = [
        (0.00, 0.00, 0.00),     # 0: stem base
        (-0.56, 0.38, 0.04),    # 1: left outer corner
        (-0.46, 0.86, 0.08),    # 2: left lobe peak
        (-0.16, 0.96, 0.07),    # 3: left inner edge
        (0.00, 0.72, 0.03),     # 4: center bilobed notch
        (0.16, 0.96, 0.07),     # 5: right inner edge
        (0.46, 0.86, 0.08),     # 6: right lobe peak
        (0.56, 0.38, 0.04),     # 7: right outer corner
    ]
    verts = []
    for lx, ly, lz in pts_local:
        v_pos = origin + rot_mat @ Vector((lx * scale, ly * scale, lz * scale))
        verts.append(bm.verts.new(v_pos))
    # Two clean quads forming the bilobed fan
    bm.faces.new((verts[0], verts[1], verts[2], verts[3]))
    bm.faces.new((verts[0], verts[3], verts[4], verts[5]))
    bm.faces.new((verts[0], verts[5], verts[6], verts[7]))


def _create_leaf_spray_mesh(name, mat, n_leaves=22, spread=0.58, leaf_scale=0.22, seed=1):
    """Create a reusable painterly cluster/spray of fan-shaped ginkgo leaves."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for i in range(n_leaves):
        # Dome-like clustered spray distribution
        theta = rng.uniform(0.0, math.tau)
        phi = rng.uniform(0.12, math.pi * 0.72)
        rad = spread * (rng.uniform(0.28, 1.0) ** 0.65)
        pos = Vector((
            rad * math.sin(phi) * math.cos(theta),
            rad * math.sin(phi) * math.sin(theta),
            rad * math.cos(phi) * 0.68,
        ))
        # Orient leaves outward and slightly drooping for painterly readability
        yaw = theta + rng.uniform(-0.7, 0.7)
        pitch = rng.uniform(-0.48, 0.55)
        roll = rng.uniform(-0.55, 0.55)
        rot = Euler((pitch, roll, yaw), "XYZ").to_matrix()
        sc = leaf_scale * rng.uniform(0.75, 1.28)
        _make_ginkgo_leaf_verts(bm, pos, rot, scale=sc)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, False)  # Crisp stylized faceted lighting on leaf fans!
    mesh.materials.append(mat)
    return mesh


def _create_ivy_leaf_verts(bm, origin, rot_mat, scale=0.09):
    """Stylized diamond/heart ivy leaf."""
    pts = [
        (0.0, 0.0, 0.0),
        (-0.48, 0.42, 0.05),
        (0.0, 1.0, 0.02),
        (0.48, 0.42, 0.05),
    ]
    vs = [bm.verts.new(origin + rot_mat @ Vector((x * scale, y * scale, z * scale))) for x, y, z in pts]
    bm.faces.new(vs)


def _create_bush_cluster_mesh(name, mat, n_leaves=34, radius=0.40, leaf_scale=0.14, seed=1):
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(n_leaves):
        u = rng.uniform(0, math.tau)
        v = rng.uniform(0.05, math.pi * 0.58)
        r = radius * (rng.uniform(0.35, 1.0) ** 0.6)
        pos = Vector((r * math.sin(v) * math.cos(u), r * math.sin(v) * math.sin(u), r * math.cos(v) * 0.78))
        rot = Euler((rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.5), u + rng.uniform(-0.8, 0.8)), "XYZ").to_matrix()
        _create_ivy_leaf_verts(bm, pos, rot, scale=leaf_scale * rng.uniform(0.75, 1.3))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    return mesh


def build_hero_tree_and_foliage(mats, wire_curves=None):
    col = ensure_collection("03_Tree_And_Foliage")
    rng = random.Random(2026)

    # ============================================================
    # 1. GNARLED HERO GINKGO TRUNK, BUTTRESS ROOTS & BRANCH SKELETON
    # ============================================================
    bm_bark = bmesh.new()

    # Main trunk rising boldly from 1F planter through 2F atrium & bursting out through roof!
    trunk_pts = [
        (TREE_CX,        TREE_CY,        Z_FLOOR1 + 0.12),
        (TREE_CX - 0.08, TREE_CY + 0.06, 1.15),
        (TREE_CX - 0.14, TREE_CY + 0.10, 2.25),
        (TREE_CX - 0.08, TREE_CY + 0.06, Z_FLOOR2 + 0.25),
        (TREE_CX + 0.06, TREE_CY - 0.04, 4.35),
        (TREE_CX + 0.08, TREE_CY + 0.02, 5.35),
        (TREE_CX + 0.02, TREE_CY + 0.04, Z_ROOF + 0.45),
        (TREE_CX - 0.04, TREE_CY + 0.06, 7.65),
    ]
    trunk_rads = [0.74, 0.58, 0.50, 0.47, 0.45, 0.44, 0.40, 0.24]
    _add_swept_branch(bm_bark, trunk_pts, trunk_rads, segs=16, twist=0.20, fluting=0.11)

    # 6 Buttress roots gripping the 1F indoor stone planter soil
    for i in range(6):
        ang = i * math.tau / 6 + rng.uniform(-0.18, 0.18)
        ca, sa = math.cos(ang), math.sin(ang)
        r_pts = [
            (TREE_CX + ca * 0.30, TREE_CY + sa * 0.30, Z_FLOOR1 + 1.12),
            (TREE_CX + ca * 0.58, TREE_CY + sa * 0.58, Z_FLOOR1 + 0.55),
            (TREE_CX + ca * 0.84, TREE_CY + sa * 0.84, Z_FLOOR1 + 0.24),
        ]
        _add_swept_branch(bm_bark, r_pts, [0.24, 0.17, 0.10], segs=9, fluting=0.06)

    # Dramatic Primary Boughs emerging cleanly from Z = 5.8..6.8 so sculpted dark limbs SHOW BOLDLY even from hero iso angle!
    # Format: (azimuth_deg, reach_xy, start_z, tip_z, base_rad)
    bough_specs = [
        (208, 3.35, 6.00, 8.45, 0.28),  # Front-left over awning & storefront
        (246, 3.25, 6.10, 8.35, 0.27),  # Front-center toward street corner
        (165, 3.05, 6.15, 8.45, 0.25),  # Left side over kiosk
        (294, 3.20, 6.05, 8.40, 0.26),  # Front-right over bus stop/balcony
        (338, 2.95, 6.15, 8.45, 0.24),  # Right side over balcony
        (28,  2.85, 6.20, 8.60, 0.23),  # Back-right
        (84,  2.75, 6.25, 8.65, 0.22),  # Back
        (132, 2.85, 6.15, 8.55, 0.23),  # Back-left
        # Broad undulating upper crown limbs (classic wide asymmetric Ghibli ginkgo umbrella!)
        (220, 2.40, 7.15, 9.45, 0.19),
        (312, 2.30, 7.20, 9.40, 0.18),
        (48,  2.20, 7.25, 9.55, 0.18),
        (140, 2.30, 7.20, 9.50, 0.18),
    ]

    canopy_centers = []  # (Vector(x,y,z), radius_xy, radius_z, tier)
    vine_anchors = []

    for az_deg, reach, sz, tz, brad in bough_specs:
        az = math.radians(az_deg + rng.uniform(-7, 7))
        dx, dy = math.cos(az), math.sin(az)
        mid1 = Vector((TREE_CX + dx * reach * 0.36, TREE_CY + dy * reach * 0.36, sz + (tz - sz) * 0.48))
        mid2 = Vector((TREE_CX + dx * reach * 0.72, TREE_CY + dy * reach * 0.72, sz + (tz - sz) * 0.82))
        tip = Vector((TREE_CX + dx * reach, TREE_CY + dy * reach, tz))
        pts = [
            (TREE_CX, TREE_CY, sz),
            (mid1.x, mid1.y, mid1.z),
            (mid2.x, mid2.y, mid2.z),
            (tip.x, tip.y, tip.z),
        ]
        _add_swept_branch(bm_bark, pts, [brad, brad * 0.74, brad * 0.48, brad * 0.20], segs=9, fluting=0.05)

        # Keep foliage pads resting gracefully ON TOP of outer limbs so the dark sculptural V-branches read cleanly underneath!
        tier = "top" if tz >= 9.0 else ("mid" if tz >= 8.35 else "low")
        canopy_centers.append((tip + Vector((0, 0, 0.42)), 1.32, 0.62, tier))
        canopy_centers.append((mid2 + Vector((0, 0, 0.62)), 1.08, 0.54, "mid" if tier == "low" else "top"))

        if tz < 8.8:
            vine_anchors.append(tip - Vector((0, 0, 0.10)))
            vine_anchors.append(mid2 - Vector((0, 0, 0.06)))

        for side_sign in (-1, 1):
            sub_az = az + side_sign * rng.uniform(0.36, 0.68)
            sub_len = reach * rng.uniform(0.40, 0.56)
            s_origin = mid1.lerp(mid2, rng.uniform(0.28, 0.75))
            s_mid = s_origin + Vector((math.cos(sub_az) * sub_len * 0.55, math.sin(sub_az) * sub_len * 0.55, rng.uniform(0.30, 0.60)))
            s_tip = s_origin + Vector((math.cos(sub_az) * sub_len, math.sin(sub_az) * sub_len, rng.uniform(0.48, 0.90)))
            _add_swept_branch(
                bm_bark,
                [(s_origin.x, s_origin.y, s_origin.z), (s_mid.x, s_mid.y, s_mid.z), (s_tip.x, s_tip.y, s_tip.z)],
                [brad * 0.48, brad * 0.28, brad * 0.11],
                segs=7,
            )
            stier = "top" if s_tip.z >= 8.9 else ("mid" if s_tip.z >= 8.2 else "low")
            canopy_centers.append((s_tip + Vector((0, 0, 0.34)), 1.12, 0.55, stier))

    # Asymmetric architectural umbrella crown pads (flat-scalloped Ghibli silhouette instead of pointy beehive!)
    canopy_centers.append((Vector((TREE_CX - 0.55, TREE_CY + 0.35, 9.75)), 1.85, 0.64, "top"))
    canopy_centers.append((Vector((TREE_CX + 0.85, TREE_CY - 0.45, 9.50)), 1.75, 0.62, "top"))
    canopy_centers.append((Vector((TREE_CX - 0.95, TREE_CY - 0.85, 9.15)), 1.65, 0.58, "top"))
    canopy_centers.append((Vector((TREE_CX + 0.25, TREE_CY + 0.95, 9.60)), 1.70, 0.62, "top"))
    canopy_centers.append((Vector((TREE_CX + 0.10, TREE_CY + 0.10, 8.65)), 2.25, 0.56, "mid"))

    bmesh.ops.recalc_face_normals(bm_bark, faces=bm_bark.faces)
    mesh_bark = bpy.data.meshes.new("Hero_Ginkgo_Trunk")
    bm_bark.to_mesh(mesh_bark)
    bm_bark.free()
    set_smooth(mesh_bark, True)
    obj_bark = bpy.data.objects.new("Hero_Ginkgo_Trunk", mesh_bark)
    obj_bark.data.materials.append(mats["bark"])
    col.objects.link(obj_bark)

    # ============================================================
    # 2. LUSH LAYERED GOLDEN GINKGO CANOPY (INSTANCED FAN-LEAF SPRAYS)
    # ============================================================
    spray_meshes = {
        "top": [_create_leaf_spray_mesh(f"GinkgoSpray_Top_{i}", mats["ginkgo_canopy_top"], n_leaves=24, spread=0.56, leaf_scale=0.22, seed=500 + i) for i in range(3)],
        "mid": [_create_leaf_spray_mesh(f"GinkgoSpray_Mid_{i}", mats["ginkgo_canopy_mid"], n_leaves=24, spread=0.58, leaf_scale=0.23, seed=600 + i) for i in range(3)],
        "low": [_create_leaf_spray_mesh(f"GinkgoSpray_Low_{i}", mats["ginkgo_canopy_low"], n_leaves=22, spread=0.56, leaf_scale=0.22, seed=700 + i) for i in range(3)],
    }

    spray_idx = 0
    for center, rxy, rz, base_tier in canopy_centers:
        # Number of sprays scales with pad volume
        n_sprays = int(12 + rxy * 8)
        for _ in range(n_sprays):
            ang = rng.uniform(0, math.tau)
            elev = rng.uniform(-0.35, 1.0)
            dist = (rng.uniform(0.15, 1.0) ** 0.55)
            pos = Vector((
                center.x + math.cos(ang) * rxy * dist,
                center.y + math.sin(ang) * rxy * dist,
                center.z + elev * rz * (1.0 - 0.35 * dist),
            ))
            # Choose tier by actual world height so sunlit top is bright gold and underside is warm deep amber!
            if pos.z > 8.85:
                t_key = "top"
            elif pos.z > 7.90:
                t_key = "top" if rng.random() < 0.35 else "mid"
            else:
                t_key = "low" if rng.random() < 0.55 else "mid"

            m_choice = rng.choice(spray_meshes[t_key])
            o = bpy.data.objects.new(f"CanopySpray_{spray_idx}", m_choice)
            o.location = pos
            o.rotation_euler = (rng.uniform(-0.42, 0.42), rng.uniform(-0.42, 0.42), rng.uniform(0.0, math.tau))
            sc = rng.uniform(0.82, 1.28)
            o.scale = (sc, sc, sc * rng.uniform(0.82, 1.12))
            col.objects.link(o)
            spray_idx += 1

    # ============================================================
    # 3. HANGING VINES & CLIMBING BOTANICAL IVY (EMERALD GREEN CONTRAST!)
    # ============================================================
    bm_vine_stems = bmesh.new()
    bm_ivy_leaves = bmesh.new()
    bm_flowers_coral = bmesh.new()
    bm_flowers_cream = bmesh.new()

    def add_hanging_vine(start_pt, length, sway=0.18, leaf_step=0.14, add_flowers=False):
        n_seg = max(6, int(length / 0.25))
        pts = []
        rads = []
        ph = rng.uniform(0, math.tau)
        for k in range(n_seg + 1):
            t = k / n_seg
            px = start_pt[0] + math.sin(t * 4.5 + ph) * sway * t
            py = start_pt[1] + math.cos(t * 3.8 + ph) * sway * t
            pz = start_pt[2] - t * length
            pts.append((px, py, pz))
            rads.append(0.014 * (1.0 - 0.45 * t))
        _add_swept_branch(bm_vine_stems, pts, rads, segs=5)

        # Populate small ivy leaves along the vine
        n_lf = int(length / leaf_step)
        for k in range(n_lf):
            t = (k + 0.5) / max(1, n_lf)
            idx_f = t * n_seg
            i0 = min(n_seg - 1, int(idx_f))
            frac = idx_f - i0
            p = Vector(pts[i0]).lerp(Vector(pts[i0 + 1]), frac)
            for _ in range(2):
                rot = Euler((rng.uniform(-0.9, 0.9), rng.uniform(-0.8, 0.8), rng.uniform(0, math.tau)), "XYZ").to_matrix()
                _create_ivy_leaf_verts(bm_ivy_leaves, p + Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0)), rot, scale=rng.uniform(0.09, 0.15))
            if add_flowers and rng.random() < 0.22:
                f_bm = bm_flowers_coral if rng.random() < 0.6 else bm_flowers_cream
                rot = Euler((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0, math.tau)), "XYZ").to_matrix()
                _create_ivy_leaf_verts(f_bm, p + Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0)), rot, scale=0.10)

    # Hanging vines from tree canopy perimeter
    for va in vine_anchors[:18]:
        for _ in range(2):
            off = Vector((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), 0.0))
            add_hanging_vine(va + off, rng.uniform(1.1, 2.6), sway=0.14, leaf_step=0.15, add_flowers=(rng.random() < 0.35))

    # Hanging vines cascading over roof parapet edges, balcony, and awning corners
    roof_vine_spots = [
        (BLDG_X0 - 0.12, 3.85, Z_ROOF + 0.22, 2.3),
        (BLDG_X0 - 0.12, 3.35, Z_ROOF + 0.22, 1.9),
        (BLDG_X0 - 0.12, 0.15, Z_ROOF + 0.22, 2.0),
        (0.25, BLDG_Y0 - 0.12, Z_ROOF + 0.22, 2.1),
        (3.45, BLDG_Y0 - 0.12, Z_ROOF + 0.22, 1.8),
        (4.15, BLDG_Y0 - 0.12, Z_ROOF + 0.22, 2.2),
        # Balcony vines
        (5.28, 1.20, Z_FLOOR2 + 0.90, 1.4),
        (5.28, 0.25, Z_FLOOR2 + 0.90, 1.1),
        # Storefront awning left/right edge tendrils
        (BLDG_X0 - 0.95, 4.15, Z_FLOOR2 - 0.85, 0.95),
        (BLDG_X0 - 0.95, 3.85, Z_FLOOR2 - 0.85, 0.75),
        (BLDG_X0 - 0.95, -0.15, Z_FLOOR2 - 0.85, 0.85),
    ]
    for vx, vy, vz, vlen in roof_vine_spots:
        add_hanging_vine((vx, vy, vz), vlen, sway=0.09, leaf_step=0.12, add_flowers=True)

    # Climbing wall ivy patches hugging left corner column, back-right wall, and kiosk roof
    ivy_climb_zones = [
        # (x_center, y_center, z_min, z_max, spread_x, spread_y, count)
        (BLDG_X0 - 0.04, 4.12, Z_GROUND + 0.3, Z_ROOF + 0.1, 0.22, 0.55, 115),
        (BLDG_X0 - 0.04, -0.22, Z_FLOOR2 - 0.2, Z_ROOF + 0.1, 0.22, 0.35, 65),
        (4.32, BLDG_Y0 - 0.05, Z_GROUND + 0.3, Z_FLOOR2 + 0.8, 0.45, 0.20, 75),
        (BLDG_X1 + 0.06, 2.25, Z_FLOOR2 + 0.1, Z_ROOF - 0.1, 0.16, 1.55, 130),  # Back-right wall ivy tapestry!
        (-1.42, 4.10, 1.65, 2.45, 0.72, 1.10, 95),  # Kiosk roof ivy!
    ]
    for cx, cy, z0, z1, sx, sy, cnt in ivy_climb_zones:
        for _ in range(cnt):
            p = Vector((cx + rng.uniform(-sx, sx), cy + rng.uniform(-sy, sy), rng.uniform(z0, z1)))
            rot = Euler((rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0), rng.uniform(0, math.tau)), "XYZ").to_matrix()
            _create_ivy_leaf_verts(bm_ivy_leaves, p, rot, scale=rng.uniform(0.09, 0.16))
            if rng.random() < 0.12:
                f_bm = bm_flowers_coral if rng.random() < 0.65 else bm_flowers_cream
                _create_ivy_leaf_verts(f_bm, p + Vector((0, 0, 0.03)), rot, scale=0.11)

    # Drape short vines along overhead power lines if provided!
    if wire_curves:
        for w_pts in wire_curves:
            for k in range(2, len(w_pts) - 2, 2):
                if rng.random() < 0.48:
                    add_hanging_vine(w_pts[k], rng.uniform(0.35, 0.95), sway=0.06, leaf_step=0.11, add_flowers=False)

    # Finalize vine stems, ivy leaves, and flowers
    for bmesh_data, name, mat in [
        (bm_vine_stems, "Hanging_Vine_Stems", mats["bark"]),
        (bm_ivy_leaves, "Ivy_Leaves_All", mats["ivy_green"]),
        (bm_flowers_coral, "Flowers_Coral_All", mats["flower_coral"]),
        (bm_flowers_cream, "Flowers_Cream_All", mats["flower_cream"]),
    ]:
        if len(bmesh_data.verts) > 0:
            bmesh.ops.recalc_face_normals(bmesh_data, faces=bmesh_data.faces)
            me = bpy.data.meshes.new(name)
            bmesh_data.to_mesh(me)
            ob = bpy.data.objects.new(name, me)
            ob.data.materials.append(mat)
            col.objects.link(ob)
        bmesh_data.free()

    # ============================================================
    # 4. LUSH STREET PLANTER SHRUBS, POTTED PLANTS & GARDEN BUSHES
    # ============================================================
    bush_meshes = [_create_bush_cluster_mesh(f"BushMesh_{i}", mats["bush_green"], n_leaves=36, radius=0.38, leaf_scale=0.15, seed=800 + i) for i in range(3)]
    bush_spots = [
        # Front-right concrete planter
        (-1.12, -2.02, 0.56, 0.85), (-0.75, -2.00, 0.58, 1.00), (-0.38, -2.02, 0.56, 0.82),
        # Far-left planter
        (-2.00, 4.55, 0.56, 0.95), (-2.00, 5.05, 0.60, 1.10), (-1.98, 5.45, 0.55, 0.85),
        # Back-right planter (cleanly clear of both traffic pole and stairs!)
        (4.06, -2.02, 0.56, 0.84), (4.38, -2.02, 0.58, 0.86),
        # Outer bottom-left corner verge planter
        (-5.78, -2.95, 0.42, 0.88), (-5.78, -3.55, 0.46, 1.02), (-5.78, -4.15, 0.42, 0.85),
        # Rooftop parapet planter clusters
        (0.15, 4.15, Z_ROOF + 0.25, 1.05), (3.85, 0.20, Z_ROOF + 0.25, 0.95),
        # Back garden shrubs
        (5.15, 4.95, 0.42, 1.35), (5.20, 3.85, 0.40, 1.20), (4.10, 5.15, 0.42, 1.25),
        # Indoor 1F tree base ferns
        (TREE_CX - 0.65, TREE_CY - 0.45, Z_FLOOR1 + 0.42, 0.62),
        (TREE_CX + 0.55, TREE_CY - 0.55, Z_FLOOR1 + 0.42, 0.58),
        # Lush potted plants inside the 3 terracotta door pots!
        (-0.92, 0.82, Z_GROUND + 0.44, 0.82),
        (-0.92, 2.38, Z_GROUND + 0.44, 0.85),
        (0.85, -0.72, Z_GROUND + 0.44, 0.82),
    ]
    for idx, (bx, by, bz, bsc) in enumerate(bush_spots):
        ob = bpy.data.objects.new(f"Shrub_{idx}", rng.choice(bush_meshes))
        ob.location = (bx, by, bz)
        ob.rotation_euler = (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(0, math.tau))
        ob.scale = (bsc * rng.uniform(0.9, 1.15), bsc * rng.uniform(0.9, 1.15), bsc * rng.uniform(0.8, 1.1))
        col.objects.link(ob)

    # ============================================================
    # 5. SCATTERED FALLEN GOLDEN GINKGO LEAVES (SIGNATURE AUTUMN STORYTELLING!)
    # ============================================================
    bm_fall = [bmesh.new(), bmesh.new(), bmesh.new()]
    fall_mats = [mats["ginkgo_canopy_top"], mats["ginkgo_canopy_mid"], mats["ginkgo_canopy_low"]]

    def scatter_fallen_leaves(count, x_range, y_range, z_func, scale_range=(0.08, 0.15)):
        for _ in range(count):
            lx = rng.uniform(*x_range)
            ly = rng.uniform(*y_range)
            lz = z_func(lx, ly)
            if lz is None:
                continue
            rot = Euler((rng.uniform(-0.16, 0.16), rng.uniform(-0.16, 0.16), rng.uniform(0, math.tau)), "XYZ").to_matrix()
            sc = rng.uniform(*scale_range)
            bucket = rng.choices([0, 1, 2], weights=[0.48, 0.36, 0.16])[0]
            _make_ginkgo_leaf_verts(bm_fall[bucket], Vector((lx, ly, lz)), rot, scale=sc)

    # 1) On sidewalk & front plaza around bookstore
    scatter_fallen_leaves(
        180, (-2.20, 5.20), (-2.20, 5.20),
        lambda x, y: (Z_GROUND + 0.024) if not (BLDG_X0 - 0.15 < x < BLDG_X1 + 0.15 and BLDG_Y0 - 0.15 < y < BLDG_Y1 + 0.15) else None,
        scale_range=(0.085, 0.145),
    )
    # 2) On road asphalt, curb gutter, and floating on the corner puddle!
    scatter_fallen_leaves(
        140, (-5.50, 5.30), (-5.50, 5.30),
        lambda x, y: 0.015 if (x < -2.38 or y < -2.38) else None,
        scale_range=(0.085, 0.15),
    )
    # Extra leaf cluster floating right on the reflective puddle
    scatter_fallen_leaves(
        26, (-4.05, -2.55), (-4.15, -2.95),
        lambda x, y: 0.014,
        scale_range=(0.09, 0.14),
    )
    # 3) On concrete rooftop slab around the tree opening
    scatter_fallen_leaves(
        95, (BLDG_X0 + 0.1, BLDG_X1 - 0.1), (BLDG_Y0 + 0.1, BLDG_Y1 - 0.1),
        lambda x, y: (Z_ROOF + 0.016) if math.hypot(x - TREE_CX, y - TREE_CY) > 1.50 else None,
        scale_range=(0.09, 0.15),
    )
    # 4) On sloped emerald storefront awning!
    def awning_z(x, y):
        t = (x - (BLDG_X0 - 0.02)) / ((BLDG_X0 - 0.96) - (BLDG_X0 - 0.02))
        return (Z_FLOOR2 - 0.40) + t * ((Z_FLOOR2 - 0.82) - (Z_FLOOR2 - 0.40)) + 0.025

    scatter_fallen_leaves(45, (BLDG_X0 - 0.92, BLDG_X0 - 0.08), (BLDG_Y0 + 0.15, BLDG_Y1 - 0.15), awning_z, scale_range=(0.08, 0.13))
    # 5) On retro car roof & hood (car at x=-3.65, y=1.65)
    scatter_fallen_leaves(18, (-4.15, -3.15), (1.15, 2.30), lambda x, y: 1.43, scale_range=(0.075, 0.12))
    scatter_fallen_leaves(10, (-4.12, -3.18), (0.35, 0.95), lambda x, y: 0.93, scale_range=(0.075, 0.12))
    # 6) On bus stop glass roof (bus stop around x=2.55, y=-1.55)
    scatter_fallen_leaves(28, (1.55, 3.55), (-1.95, -1.10), lambda x, y: Z_GROUND + 2.34, scale_range=(0.085, 0.14))

    for i, (bm_f, fmat) in enumerate(zip(bm_fall, fall_mats)):
        if len(bm_f.verts) > 0:
            bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
            me = bpy.data.meshes.new(f"Fallen_Ginkgo_Leaves_{i}")
            bm_f.to_mesh(me)
            ob = bpy.data.objects.new(f"Fallen_Ginkgo_Leaves_{i}", me)
            ob.data.materials.append(fmat)
            col.objects.link(ob)
        bm_f.free()

    return col
