"""Hero weeping Somei-Yoshino Sakura trees with custom 5-petal blossom clusters, spring hydrangeas, curb petal drifts & wind-blown mid-air petals!"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler
from env_railway import ensure_collection, set_smooth, Z_SIDEWALK, TRACK_Y, ROAD_X0, ROAD_X1


def _add_swept_branch(bm, points, radii, segs=10, twist=0.16, fluting=0.04):
    rings = []
    n_pts = len(points)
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
        ref = Vector((1, 0, 0)) if abs(tangent.z) > 0.92 else Vector((0, 0, 1))
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()

        ring = []
        for s in range(segs):
            a = (s / segs) * math.tau + i * twist
            rm = 1.0 + fluting * math.sin(a * 4.0 + i * 0.4)
            ring.append(bm.verts.new(p + (side * math.cos(a) + up * math.sin(a)) * (rad * rm)))
        rings.append(ring)

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    if len(rings[-1]) >= 3:
        bm.faces.new(rings[-1])


def _add_sakura_blossom(bm, origin, rot_mat, scale=0.13):
    """Build one stylized cupped 5-petal cherry blossom (reads lush & painterly up close and at isometric distance!)."""
    center_v = bm.verts.new(origin)
    for p_i in range(5):
        ang = p_i * math.tau / 5.0
        a_l = ang - 0.46
        a_m = ang
        a_r = ang + 0.46
        v1 = bm.verts.new(origin + rot_mat @ Vector((math.cos(a_l) * 0.62 * scale, math.sin(a_l) * 0.62 * scale, 0.14 * scale)))
        v2 = bm.verts.new(origin + rot_mat @ Vector((math.cos(a_m) * 1.00 * scale, math.sin(a_m) * 1.00 * scale, 0.28 * scale)))
        v3 = bm.verts.new(origin + rot_mat @ Vector((math.cos(a_r) * 0.62 * scale, math.sin(a_r) * 0.62 * scale, 0.14 * scale)))
        bm.faces.new((center_v, v1, v2, v3))


def _add_single_petal(bm, origin, rot_mat, scale=0.075):
    """Single delicate oval notched sakura petal for ground drifts and wind-blown mid-air flurry."""
    pts = [
        (0.0, 0.0, 0.0),
        (-0.42, 0.46, 0.06),
        (-0.18, 0.96, 0.10),
        (0.0, 0.80, 0.07),
        (0.18, 0.96, 0.10),
        (0.42, 0.46, 0.06),
    ]
    vs = [bm.verts.new(origin + rot_mat @ Vector((x * scale, y * scale, z * scale))) for x, y, z in pts]
    bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
    bm.faces.new((vs[0], vs[3], vs[4], vs[5]))


def _create_sakura_spray_mesh(name, mat, n_blossoms=18, spread=0.58, blossom_scale=0.20, seed=1):
    """Reusable cloud-spray of 5-petal cupped sakura blossoms."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(n_blossoms):
        theta = rng.uniform(0.0, math.tau)
        phi = rng.uniform(0.10, math.pi * 0.72)
        rad = spread * (rng.uniform(0.24, 1.0) ** 0.62)
        pos = Vector((rad * math.sin(phi) * math.cos(theta), rad * math.sin(phi) * math.sin(theta), rad * math.cos(phi) * 0.72))
        rot = Euler((rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(0, math.tau)), "XYZ").to_matrix()
        _add_sakura_blossom(bm, pos, rot, scale=blossom_scale * rng.uniform(0.76, 1.28))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, False)
    mesh.materials.append(mat)
    return mesh


def _create_shrub_mesh(name, mat, n_leaves=34, radius=0.38, leaf_scale=0.14, seed=1):
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(n_leaves):
        u = rng.uniform(0, math.tau)
        v = rng.uniform(0.06, math.pi * 0.60)
        r = radius * (rng.uniform(0.32, 1.0) ** 0.6)
        pos = Vector((r * math.sin(v) * math.cos(u), r * math.sin(v) * math.sin(u), r * math.cos(v) * 0.78))
        rot = Euler((rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.5), u + rng.uniform(-0.8, 0.8)), "XYZ").to_matrix()
        pts = [(0, 0, 0), (-0.45, 0.42, 0.05), (0, 1.0, 0.02), (0.45, 0.42, 0.05)]
        vs = [bm.verts.new(pos + rot @ Vector((x * leaf_scale, y * leaf_scale, z * leaf_scale))) for x, y, z in pts]
        bm.faces.new(vs)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    return mesh


def build_sakura_trees_and_flora(mats):
    col = ensure_collection("04_Sakura_And_Flora")
    rng = random.Random(202606)

    bm_bark = bmesh.new()
    canopy_pads = []  # (Vector(x,y,z), r_xy, r_z, tree_id)

    # ============================================================
    # 1. TWO HERO WEEPING SOMEI-YOSHINO SAKURA TREES ARCHING OVER TRACK & CROSSING!
    # ============================================================
    # TREE #1: Back-Left Sakura Embankment (-4.35, 4.15, Z=0.62) -> sweeping boldly out over track & crossing gate!
    t1x, t1y, t1z = -4.35, 4.15, 0.60
    t1_trunk = [
        (t1x,        t1y,        t1z),
        (t1x + 0.16, t1y - 0.14, 1.55),
        (t1x + 0.42, t1y - 0.34, 2.65),
        (t1x + 0.62, t1y - 0.48, 3.65),
        (t1x + 0.72, t1y - 0.52, 4.45),
    ]
    _add_swept_branch(bm_bark, t1_trunk, [0.48, 0.38, 0.32, 0.27, 0.20], segs=14)
    # Buttress roots gripping mossy embankment
    for k in range(5):
        a = k * math.tau / 5 + 0.3
        _add_swept_branch(bm_bark, [(t1x + 0.16 * math.cos(a), t1y + 0.16 * math.sin(a), t1z + 0.48), (t1x + 0.62 * math.cos(a), t1y + 0.62 * math.sin(a), t1z + 0.04)], [0.16, 0.06], segs=7)

    # Graceful arching boughs of Tree #1 (sweeping over crossing road & railway!)
    t1_boughs = [
        # (origin_pt, mid_pt, tip_pt, rad_base)
        ((t1x + 0.58, t1y - 0.45, 3.55), (-2.35, 2.55, 5.15), (-0.75, 1.35, 5.55), 0.19),  # Iconic sweeping bough OVER crossing!
        ((t1x + 0.52, t1y - 0.42, 3.45), (-3.15, 1.85, 4.65), (-2.55, 0.25, 4.95), 0.17),  # Arching down over FL crossing pole!
        ((t1x + 0.62, t1y - 0.48, 3.85), (-2.15, 4.45, 5.35), (-0.45, 4.55, 5.75), 0.17),  # Reaching toward station left!
        ((t1x + 0.45, t1y - 0.36, 3.65), (-5.25, 3.25, 4.95), (-5.55, 1.95, 5.25), 0.15),  # Left perimeter canopy
        ((t1x + 0.60, t1y - 0.46, 4.10), (-4.15, 5.15, 5.65), (-3.55, 5.65, 6.25), 0.15),  # Back crown
        ((t1x + 0.70, t1y - 0.50, 4.35), (-3.35, 3.45, 5.85), (-2.65, 3.10, 6.75), 0.16),  # High crown leader
    ]
    for p0, p1, p2, rb in t1_boughs:
        v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
        _add_swept_branch(bm_bark, [p0, p1, p2], [rb, rb * 0.62, rb * 0.22], segs=8)
        canopy_pads.append((v2 + Vector((0, 0, 0.25)), 1.35, 0.72, 1))
        canopy_pads.append((v1 + Vector((0, 0, 0.45)), 1.15, 0.64, 1))
        # Fork 2 delicate secondary twigs
        for sgn in (-1, 1):
            dir_v = (v2 - v0).normalized()
            side_v = Vector((-dir_v.y, dir_v.x, 0)).normalized()
            st = v1.lerp(v2, 0.35)
            sp = st + dir_v * 0.95 + side_v * (sgn * 0.85) + Vector((0, 0, rng.uniform(0.25, 0.65)))
            _add_swept_branch(bm_bark, [tuple(st), tuple(st.lerp(sp, 0.5) + Vector((0, 0, 0.15))), tuple(sp)], [rb * 0.44, rb * 0.24, 0.03], segs=6)
            canopy_pads.append((sp + Vector((0, 0, 0.22)), 1.05, 0.58, 1))
    canopy_pads.append((Vector((-3.45, 3.55, 6.95)), 1.85, 0.78, 1))
    canopy_pads.append((Vector((-1.95, 2.85, 6.35)), 1.65, 0.72, 1))

    # TREE #2: Front-Right Neighborhood Garden Sakura (4.25, -2.85, Z=0.55) -> arching gracefully OVER right sidewalk & approaching tram!
    t2x, t2y, t2z = 4.25, -2.85, 0.55
    t2_trunk = [
        (t2x,        t2y,        t2z),
        (t2x - 0.18, t2y + 0.14, 1.48),
        (t2x - 0.42, t2y + 0.32, 2.55),
        (t2x - 0.62, t2y + 0.44, 3.45),
        (t2x - 0.70, t2y + 0.48, 4.15),
    ]
    _add_swept_branch(bm_bark, t2_trunk, [0.44, 0.35, 0.29, 0.24, 0.17], segs=13)
    for k in range(5):
        a = k * math.tau / 5 + 0.1
        _add_swept_branch(bm_bark, [(t2x + 0.15 * math.cos(a), t2y + 0.15 * math.sin(a), t2z + 0.44), (t2x + 0.55 * math.cos(a), t2y + 0.55 * math.sin(a), t2z + 0.04)], [0.14, 0.05], segs=7)

    t2_boughs = [
        ((t2x - 0.56, t2y + 0.40, 3.35), (2.55, -1.55, 4.75), (1.35, -0.75, 5.15), 0.17),  # Arching toward crossing & convex mirror (stays HIGH above tram/mirror!)
        ((t2x - 0.52, t2y + 0.38, 3.45), (3.45, -0.85, 4.95), (3.25, 0.45, 5.45), 0.16),   # Arching toward tram side (high at Z=5.45, zero tram clip!)
        ((t2x - 0.48, t2y + 0.35, 3.35), (2.85, -3.75, 4.65), (1.65, -4.15, 4.95), 0.15),  # Shading front-right sidewalk
        ((t2x - 0.42, t2y + 0.30, 3.55), (5.05, -2.35, 4.95), (5.35, -1.55, 5.35), 0.14),  # Right garden edge
        ((t2x - 0.65, t2y + 0.45, 4.05), (3.65, -2.45, 5.55), (3.25, -2.15, 6.25), 0.15),  # Upper crown leader
    ]
    for p0, p1, p2, rb in t2_boughs:
        v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
        _add_swept_branch(bm_bark, [p0, p1, p2], [rb, rb * 0.62, rb * 0.22], segs=8)
        canopy_pads.append((v2 + Vector((0, 0, 0.24)), 1.25, 0.68, 2))
        canopy_pads.append((v1 + Vector((0, 0, 0.42)), 1.10, 0.60, 2))
        for sgn in (-1, 1):
            dir_v = (v2 - v0).normalized()
            side_v = Vector((-dir_v.y, dir_v.x, 0)).normalized()
            st = v1.lerp(v2, 0.35)
            sp = st + dir_v * 0.85 + side_v * (sgn * 0.78) + Vector((0, 0, rng.uniform(0.22, 0.58)))
            _add_swept_branch(bm_bark, [tuple(st), tuple(st.lerp(sp, 0.5) + Vector((0, 0, 0.14))), tuple(sp)], [rb * 0.44, rb * 0.24, 0.03], segs=6)
            canopy_pads.append((sp + Vector((0, 0, 0.20)), 0.98, 0.55, 2))
    canopy_pads.append((Vector((3.55, -2.25, 6.45)), 1.65, 0.74, 2))

    # Lush accent Sakura Tree #3 curving naturally behind back-right of station roof (natural boughs instead of stick!)
    t3x, t3y, t3z = 5.45, 5.55, Z_SIDEWALK
    _add_swept_branch(bm_bark, [(t3x, t3y, t3z), (t3x - 0.16, t3y - 0.14, 1.75), (t3x - 0.38, t3y - 0.32, 3.25), (t3x - 0.65, t3y - 0.52, 4.45)], [0.32, 0.25, 0.19, 0.11], segs=10)
    _add_swept_branch(bm_bark, [(t3x - 0.32, t3y - 0.26, 2.95), (4.45, 4.95, 4.15), (3.65, 4.65, 4.85)], [0.16, 0.10, 0.04], segs=7)
    _add_swept_branch(bm_bark, [(t3x - 0.38, t3y - 0.32, 3.35), (5.35, 4.45, 4.55), (5.15, 3.65, 5.15)], [0.14, 0.09, 0.04], segs=7)
    canopy_pads.append((Vector((4.35, 4.85, 5.15)), 1.55, 0.72, 3))
    canopy_pads.append((Vector((5.15, 4.65, 5.65)), 1.45, 0.70, 3))
    canopy_pads.append((Vector((3.75, 4.75, 5.05)), 1.25, 0.62, 3))

    bmesh.ops.recalc_face_normals(bm_bark, faces=bm_bark.faces)
    me_bark = bpy.data.meshes.new("Sakura_Trunks_All")
    bm_bark.to_mesh(me_bark)
    bm_bark.free()
    set_smooth(me_bark, True)
    ob_bark = bpy.data.objects.new("Sakura_Trunks_All", me_bark)
    ob_bark.data.materials.append(mats["bark"])
    col.objects.link(ob_bark)

    # ============================================================
    # 2. LUSH LAYERED TRANSLUCENT SAKURA BLOSSOM CANOPIES (INSTANCED 5-PETAL SPRAYS)
    # ============================================================
    spray_meshes = {
        "top": [_create_sakura_spray_mesh(f"SakuraSpray_Top_{i}", mats["sakura_top"], n_blossoms=18, spread=0.58, blossom_scale=0.21, seed=710 + i) for i in range(3)],
        "mid": [_create_sakura_spray_mesh(f"SakuraSpray_Mid_{i}", mats["sakura_mid"], n_blossoms=18, spread=0.60, blossom_scale=0.22, seed=720 + i) for i in range(3)],
        "low": [_create_sakura_spray_mesh(f"SakuraSpray_Low_{i}", mats["sakura_low"], n_blossoms=16, spread=0.56, blossom_scale=0.21, seed=730 + i) for i in range(3)],
    }

    s_idx = 0
    for center, rxy, rz, tid in canopy_pads:
        n_sp = int(11 + rxy * 8)
        for _ in range(n_sp):
            ang = rng.uniform(0, math.tau)
            elev = rng.uniform(-0.30, 1.0)
            dist = rng.uniform(0.14, 1.0) ** 0.56
            pos = Vector((
                center.x + math.cos(ang) * rxy * dist,
                center.y + math.sin(ang) * rxy * dist,
                center.z + elev * rz * (1.0 - 0.30 * dist),
            ))
            # Keep vertical clearance over the tram roof & crossing lamps so the hero tram reads crisply!
            if pos.z < 4.35 and (TRACK_Y - 1.35 < pos.y < TRACK_Y + 1.35):
                pos.z = 4.45 + rng.uniform(0.0, 0.55)

            if pos.z > 6.10:
                tk = "top"
            elif pos.z > 5.20:
                tk = "top" if rng.random() < 0.42 else "mid"
            else:
                tk = "low" if rng.random() < 0.52 else "mid"

            ob = bpy.data.objects.new(f"SakuraCloud_{s_idx}", rng.choice(spray_meshes[tk]))
            ob.location = pos
            ob.rotation_euler = (rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0, math.tau))
            sc = rng.uniform(0.84, 1.28)
            ob.scale = (sc, sc, sc * rng.uniform(0.84, 1.10))
            col.objects.link(ob)
            s_idx += 1

    # ============================================================
    # 3. LUSH SPRING GARDEN SHRUBS & DENSE PASTEL BLUE HYDRANGEAS
    # ============================================================
    shrub_meshes = [_create_shrub_mesh(f"SpringShrub_{i}", mats["bush_spring"], n_leaves=44, radius=0.46, leaf_scale=0.16, seed=750 + i) for i in range(3)]
    shrub_spots = [
        # Front-Left garden strip (full lush spring hedge!)
        (-5.35, -5.35, Z_SIDEWALK + 0.46, 1.35), (-5.35, -4.45, Z_SIDEWALK + 0.48, 1.45),
        (-5.35, -3.55, Z_SIDEWALK + 0.46, 1.30), (-5.35, -2.55, Z_SIDEWALK + 0.48, 1.40),
        (-5.35, -1.55, Z_SIDEWALK + 0.48, 1.35), (-5.35, -0.85, Z_SIDEWALK + 0.45, 1.15),
        # Back-Left mossy embankment around Sakura #1
        (-5.45, 3.25, 0.84, 1.40), (-4.65, 3.15, 0.82, 1.25), (-3.65, 3.15, 0.80, 1.20),
        (-5.35, 4.85, 0.84, 1.45), (-3.85, 5.35, 0.84, 1.35),
        # Front-Right neighborhood garden around Sakura #2 (lush layered garden!)
        (3.05, -5.05, Z_SIDEWALK + 0.56, 1.45), (4.05, -5.05, Z_SIDEWALK + 0.58, 1.40),
        (5.05, -5.00, Z_SIDEWALK + 0.56, 1.35), (5.35, -3.95, Z_SIDEWALK + 0.56, 1.45),
        (3.05, -3.85, Z_SIDEWALK + 0.56, 1.30), (3.05, -2.35, Z_SIDEWALK + 0.56, 1.35),
        (3.05, -1.25, Z_SIDEWALK + 0.56, 1.25), (5.25, -1.35, Z_SIDEWALK + 0.56, 1.35),
    ]
    for idx, (bx, by, bz, bsc) in enumerate(shrub_spots):
        ob = bpy.data.objects.new(f"Shrub_{idx}", rng.choice(shrub_meshes))
        ob.location = (bx, by, bz)
        ob.rotation_euler = (rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), rng.uniform(0, math.tau))
        ob.scale = (bsc, bsc, bsc * 0.90)
        col.objects.link(ob)

    # Dense pastel blue hydrangea bloom domes nestled across both spring gardens!
    bm_hy = bmesh.new()
    for hx, hy, hz in [
        (-5.20, -4.75, 0.84), (-5.20, -2.85, 0.86), (-5.20, -1.25, 0.84),
        (3.15, -4.95, 0.94), (4.55, -4.95, 0.94), (3.15, -2.15, 0.94),
        (5.25, -1.55, 0.94), (-3.75, 3.25, 1.02), (-5.25, 3.35, 1.04),
    ]:
        for _ in range(11):
            m_sp = bmesh.ops.create_icosphere(bm_hy, subdivisions=1, radius=rng.uniform(0.09, 0.15))
            off = Vector((hx + rng.uniform(-0.28, 0.28), hy + rng.uniform(-0.28, 0.28), hz + rng.uniform(-0.08, 0.18)))
            for v in m_sp["verts"]:
                v.co += off
    me_hy = bpy.data.meshes.new("Hydrangea_Blooms")
    bm_hy.to_mesh(me_hy)
    bm_hy.free()
    ob_hy = bpy.data.objects.new("Hydrangea_Blooms", me_hy)
    ob_hy.data.materials.append(mats["hydrangea_blue"])
    col.objects.link(ob_hy)

    # ============================================================
    # 4. FALLEN SAKURA PETAL DRIFTS + WIND-BLOWN MID-AIR PETAL FLURRY!
    # ============================================================
    bm_petals = [bmesh.new(), bmesh.new()]
    petal_mats = [mats["sakura_top"], mats["sakura_mid"]]

    def scatter_petals(cnt, x_rng, y_rng, z_fn, sc_rng=(0.065, 0.125), air=False):
        for _ in range(cnt):
            px = rng.uniform(*x_rng)
            py = rng.uniform(*y_rng)
            pz = z_fn(px, py)
            if pz is None:
                continue
            if air:
                rot = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ").to_matrix()
            else:
                rot = Euler((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0, math.tau)), "XYZ").to_matrix()
            _add_single_petal(bm_petals[0 if rng.random() < 0.60 else 1], Vector((px, py, pz)), rot, scale=rng.uniform(*sc_rng))

    # Ground drifts along road gutters, crosswalk, sidewalks, ballast
    scatter_petals(240, (ROAD_X0 - 0.10, ROAD_X1 + 0.10), (-5.9, 5.8), lambda x, y: 0.014 if (y < 0.45 or y > 2.65) else None)
    # Extra cozy pink drifts piled up right along the two road gutters!
    scatter_petals(130, (ROAD_X0 - 0.15, ROAD_X0 + 0.45), (-5.8, 0.35), lambda x, y: 0.018)
    scatter_petals(110, (ROAD_X1 - 0.45, ROAD_X1 + 0.15), (-5.8, 0.35), lambda x, y: 0.018)
    # Sidewalks
    scatter_petals(140, (-5.8, -3.3), (-5.8, 0.25), lambda x, y: Z_SIDEWALK + 0.016)
    scatter_petals(160, (1.05, 5.8), (-5.8, 0.25), lambda x, y: (Z_SIDEWALK + 0.016) if x < 2.25 else (Z_SIDEWALK + 0.44))
    # Station platform & station roof!
    scatter_petals(85, (1.25, 5.75), (2.75, 5.25), lambda x, y: 0.878)
    scatter_petals(60, (1.45, 5.45), (3.15, 5.25), lambda x, y: 3.68)
    # Scattered delicately on the butter-yellow kei-car roof & hood (car at (-2.10, -2.65))
    scatter_petals(18, (-2.65, -1.55), (-3.50, -2.10), lambda x, y: 1.40, sc_rng=(0.06, 0.10))
    scatter_petals(12, (-2.60, -1.60), (-2.00, -1.35), lambda x, y: 0.90, sc_rng=(0.06, 0.10))
    # Scattered lightly on tram arched roof (tram around X in [-0.6, 5.4], Y=1.55)
    scatter_petals(36, (-0.5, 5.2), (0.85, 2.25), lambda x, y: 3.31, sc_rng=(0.065, 0.11))

    # FROZEN ANIME SPRING BREEZE: ~135 wind-blown sakura petals drifting diagonally mid-air across the crossing & tram!
    scatter_petals(135, (-5.2, 5.0), (-4.2, 4.6), lambda x, y: rng.uniform(0.95, 5.65), sc_rng=(0.085, 0.145), air=True)

    for idx, (bm_p, pmat) in enumerate(zip(bm_petals, petal_mats)):
        if len(bm_p.verts) > 0:
            bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
            me = bpy.data.meshes.new(f"Sakura_Petals_{idx}")
            bm_p.to_mesh(me)
            ob = bpy.data.objects.new(f"Sakura_Petals_{idx}", me)
            ob.data.materials.append(pmat)
            col.objects.link(ob)
        bm_p.free()

    return col
