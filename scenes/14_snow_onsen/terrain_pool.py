"""Cutaway snow-covered mountain terrace, recessed geothermal rotenburo hot-spring pool,
mossy snow-capped river boulders, stepping-stone garden path, and volumetric rising steam.
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

WATER_Z = -0.06
BASE_BOTTOM_Z = -1.68
HALF_W = 6.0


def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_obj(col, name, bm, mat=None, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def _smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _smin(a, b, k=0.45):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


def _ellipse_sdf(x, y, cx, cy, rx, ry, angle_deg):
    rad = math.radians(angle_deg)
    dx, dy = x - cx, y - cy
    ux = dx * math.cos(rad) + dy * math.sin(rad)
    uy = -dx * math.sin(rad) + dy * math.cos(rad)
    return math.sqrt((ux / rx) ** 2 + (uy / ry) ** 2) - 1.0


def pool_sdf(x, y):
    """Signed distance-like scalar for the organic kidney-shaped rotenburo pool.
    < 0 inside water, ~0 at shoreline, > 0 on surrounding terrace.
    """
    d1 = _ellipse_sdf(x, y, -2.05, -2.18, 2.22, 1.72, -16.0)
    d2 = _ellipse_sdf(x, y, -3.18, -0.92, 1.32, 1.08, 20.0)
    # Scale roughly to meters
    return _smin(d1 * 1.85, d2 * 1.15, k=0.65)


def snow_undulation(x, y):
    """Smooth natural winter snowdrift topography across the 12x12 terrace."""
    # Gentle rising bamboo hillside in back-left (-X, +Y)
    hill_bl = 0.44 * _smoothstep(-0.6, -4.6, x) * _smoothstep(0.0, 4.4, y)
    # Soft rolling snowdrifts
    drift = (
        0.075 * math.sin(x * 0.62 + 0.4) * math.cos(y * 0.55 - 0.3)
        + 0.042 * math.sin(x * 1.25 - y * 0.95)
        + 0.025 * math.cos(x * 1.9 + y * 1.6)
    )
    base = 0.22 + hill_bl + drift

    # Flatten nicely under Ryokan stone plinth footprint X in [-0.2, 5.4], Y in [0.1, 5.4]
    pad_x = _smoothstep(-0.7, 0.2, x) * _smoothstep(5.9, 5.1, x)
    pad_y = _smoothstep(-0.4, 0.4, y) * _smoothstep(5.9, 5.1, y)
    pad_w = pad_x * pad_y
    return base * (1.0 - pad_w) + 0.24 * pad_w


def terrain_height(x, y):
    """Authoritative ground Z height everywhere on [-6, 6] x [-6, 6], including carved pool basin."""
    z_land = snow_undulation(x, y)
    sd = pool_sdf(x, y)
    if sd >= 0.45:
        return z_land
    # Gentle raised snow berm right outside rim, then carve smoothly into stepped stone basin
    if sd > 0.05:
        t = _smoothstep(0.05, 0.45, sd)
        # Transition from rim edge (-0.08) up to land
        return -0.08 * (1.0 - t) + z_land * t
    # Inside pool: submerged stone ledge at -0.34, deeper central floor at -0.68
    t_ledge = _smoothstep(-0.42, 0.05, sd)
    t_deep = _smoothstep(-1.15, -0.38, sd)
    z_floor = -0.68 * (1.0 - t_deep) + (-0.34) * t_deep
    return z_floor * (1.0 - t_ledge) + (-0.08) * t_ledge


def _build_cutaway_bedrock(col, mats):
    """Layered cutaway dark slate bedrock block from BASE_BOTTOM_Z up to sub-snow / pool floor."""
    bm = bmesh.new()
    nx, ny = 84, 84
    top_grid = []
    bot_grid = []

    for iy in range(ny + 1):
        y = -HALF_W + (2.0 * HALF_W) * (iy / ny)
        row_t, row_b = [], []
        for ix in range(nx + 1):
            x = -HALF_W + (2.0 * HALF_W) * (ix / nx)
            sd = pool_sdf(x, y)
            z_t = terrain_height(x, y)
            # Outside pool, bedrock sits 0.14m below snow top so thick snow blanket caps the cutaway edge!
            if sd > 0.18:
                snow_t = 0.15 * _smoothstep(0.18, 0.42, sd)
                z_rock = z_t - snow_t
            else:
                z_rock = z_t
            # Subtle craggy cutaway edge relief on sides
            edge_d = min(HALF_W - abs(x), HALF_W - abs(y))
            edge_jit = 0.0
            if edge_d < 0.01:
                edge_jit = 0.045 * math.sin(x * 3.1 + y * 2.7) + 0.025 * math.cos(x * 6.5 - y * 5.2)
            row_t.append(bm.verts.new((x, y, z_rock)))
            row_b.append(bm.verts.new((x, y, BASE_BOTTOM_Z + edge_jit * 0.25)))
        top_grid.append(row_t)
        bot_grid.append(row_b)

    # Top faces (assign pool_floor material inside pool, bedrock outside)
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((
                top_grid[iy][ix], top_grid[iy][ix + 1],
                top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix],
            ))
            cx = -HALF_W + (2.0 * HALF_W) * ((ix + 0.5) / nx)
            cy = -HALF_W + (2.0 * HALF_W) * ((iy + 0.5) / ny)
            f.material_index = 1 if pool_sdf(cx, cy) < 0.16 else 0

    # Bottom cap (reversed winding)
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((
                bot_grid[iy][ix], bot_grid[iy + 1][ix],
                bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1],
            ))
            f.material_index = 0

    # Cutaway cliff perimeter walls with subtle stratified rock ledges
    nz_side = 10
    def add_wall(edge_top_verts, edge_bot_verts, flip=False):
        rings = [edge_bot_verts]
        for iz in range(1, nz_side):
            t = iz / nz_side
            ring = []
            for vt, vb in zip(edge_top_verts, edge_bot_verts):
                p = vb.co.lerp(vt.co, t)
                # Subtle horizontal rock stratum relief
                out_dir = Vector((0.0, 0.0, 0.0))
                if abs(abs(p.x) - HALF_W) < 0.05:
                    out_dir.x = 1.0 if p.x > 0 else -1.0
                if abs(abs(p.y) - HALF_W) < 0.05:
                    out_dir.y = 1.0 if p.y > 0 else -1.0
                if out_dir.length > 0.01:
                    out_dir.normalize()
                    strata = (
                        0.042 * math.sin(p.z * 7.5 + p.x * 0.9 + p.y * 0.8)
                        + 0.022 * math.cos(p.z * 16.0 - p.x * 2.1 + p.y * 1.9)
                    )
                    # Keep exact vertical seam clean at corners
                    corner_fade = _smoothstep(0.0, 0.45, min(HALF_W - abs(p.x), HALF_W - abs(p.y)) + (0.45 if abs(abs(p.x) - abs(p.y)) > 0.3 else 0.0))
                    # Better corner fade: near |x|~6 AND |y|~6 fade displacement to 0
                    c_fade = 1.0 - _smoothstep(5.45, 5.98, abs(p.x)) * _smoothstep(5.45, 5.98, abs(p.y))
                    p += out_dir * strata * c_fade
                ring.append(bm.verts.new(p))
            rings.append(ring)
        rings.append(edge_top_verts)

        for iz in range(nz_side):
            r0, r1 = rings[iz], rings[iz + 1]
            for i in range(len(r0) - 1):
                verts = (r0[i], r0[i + 1], r1[i + 1], r1[i]) if not flip else (r0[i + 1], r0[i], r1[i], r1[i + 1])
                f = bm.faces.new(verts)
                f.material_index = 0

    add_wall([top_grid[0][ix] for ix in range(nx + 1)], [bot_grid[0][ix] for ix in range(nx + 1)], flip=False)
    add_wall([top_grid[ny][ix] for ix in range(nx + 1)], [bot_grid[ny][ix] for ix in range(nx + 1)], flip=True)
    add_wall([top_grid[iy][0] for iy in range(ny + 1)], [bot_grid[iy][0] for iy in range(ny + 1)], flip=True)
    add_wall([top_grid[iy][nx] for iy in range(ny + 1)], [bot_grid[iy][nx] for iy in range(ny + 1)], flip=False)

    obj = link_obj(col, "Diorama_Cutaway_Bedrock", bm, mat=mats["bedrock"], smooth=True)
    obj.data.materials.append(mats["pool_floor"])
    return obj


def _build_snow_blanket(col, mats):
    """Plush sculpted overhanging fresh white snow blanket over the terrace outside the pool."""
    bm = bmesh.new()
    nx, ny = 96, 96
    top_v = [[None] * (nx + 1) for _ in range(ny + 1)]
    bot_v = [[None] * (nx + 1) for _ in range(ny + 1)]

    # Slight 3cm rounded overhang beyond bedrock rim for plush snow-crust silhouette!
    margin = 0.035
    for iy in range(ny + 1):
        y = -(HALF_W + margin) + 2.0 * (HALF_W + margin) * (iy / ny)
        for ix in range(nx + 1):
            x = -(HALF_W + margin) + 2.0 * (HALF_W + margin) * (ix / nx)
            sd = pool_sdf(x, y)
            if sd < 0.14:
                continue
            zc = terrain_height(max(-HALF_W, min(HALF_W, x)), max(-HALF_W, min(HALF_W, y)))
            # Soft rounded droop right at the outer cutaway rim and pool rim
            edge_dist = min((HALF_W + margin) - abs(x), (HALF_W + margin) - abs(y))
            rim_t = _smoothstep(0.0, 0.22, edge_dist)
            pool_t = _smoothstep(0.14, 0.44, sd)
            thickness = 0.17 * rim_t * pool_t + 0.025
            # Add organic snow pillow puffiness
            puff = 0.032 * math.sin(x * 1.45 + y * 1.1) * math.cos(x * 0.85 - y * 1.35)
            z_top = zc + puff * rim_t * pool_t + 0.015 * pool_t - 0.05 * (1.0 - rim_t)
            z_bot = zc - thickness - 0.04
            top_v[iy][ix] = bm.verts.new((x, y, z_top))
            bot_v[iy][ix] = bm.verts.new((x, y, z_bot))

    # Create top & bottom quad faces where all 4 corners exist
    cell_ok = [[False] * nx for _ in range(ny)]
    for iy in range(ny):
        for ix in range(nx):
            v00, v10 = top_v[iy][ix], top_v[iy][ix + 1]
            v11, v01 = top_v[iy + 1][ix + 1], top_v[iy + 1][ix]
            if v00 and v10 and v11 and v01:
                cell_ok[iy][ix] = True
                bm.faces.new((v00, v10, v11, v01))
                b00, b10 = bot_v[iy][ix], bot_v[iy][ix + 1]
                b11, b01 = bot_v[iy + 1][ix + 1], bot_v[iy + 1][ix]
                bm.faces.new((b00, b01, b11, b10))

    # Stitch boundary skirts seamlessly between top and bottom (outer rim & pool rim!)
    for iy in range(ny):
        for ix in range(nx):
            if not cell_ok[iy][ix]:
                continue
            # South edge
            if iy == 0 or not cell_ok[iy - 1][ix]:
                bm.faces.new((bot_v[iy][ix], bot_v[iy][ix + 1], top_v[iy][ix + 1], top_v[iy][ix]))
            # North edge
            if iy == ny - 1 or not cell_ok[iy + 1][ix]:
                bm.faces.new((bot_v[iy + 1][ix + 1], bot_v[iy + 1][ix], top_v[iy + 1][ix], top_v[iy + 1][ix + 1]))
            # West edge
            if ix == 0 or not cell_ok[iy][ix - 1]:
                bm.faces.new((bot_v[iy + 1][ix], bot_v[iy][ix], top_v[iy][ix], top_v[iy + 1][ix]))
            # East edge
            if ix == nx - 1 or not cell_ok[iy][ix + 1]:
                bm.faces.new((bot_v[iy][ix + 1], bot_v[iy + 1][ix + 1], top_v[iy + 1][ix + 1], top_v[iy][ix + 1]))

    obj = link_obj(col, "Terrain_Snow_Blanket", bm, mat=mats["snow"], smooth=True)
    return obj


def _build_onsen_water(col, mats):
    """Translucent luminous emerald-turquoise geothermal water surface with subtle gentle ripples."""
    bm = bmesh.new()
    nx, ny = 68, 68
    x0, x1 = -4.85, 0.55
    y0, y1 = -4.45, 0.55
    grid = [[None] * (nx + 1) for _ in range(ny + 1)]

    for iy in range(ny + 1):
        y = y0 + (y1 - y0) * (iy / ny)
        for ix in range(nx + 1):
            x = x0 + (x1 - x0) * (ix / nx)
            # Extend slightly into shore bank (sd < 0.24) so boulders & snow seal edge cleanly
            if pool_sdf(x, y) < 0.26:
                # Subtle organic surface wave ripples + concentric ripple near shishi-odoshi (-3.35, -0.78)
                d_shishi = math.hypot(x - (-3.30), y - (-0.82))
                rip_s = 0.008 * math.sin(d_shishi * 18.0) * math.exp(-d_shishi * 1.15)
                d_tray = math.hypot(x - (-1.62), y - (-2.28))
                rip_t = 0.004 * math.sin(d_tray * 16.0) * math.exp(-d_tray * 1.6)
                wave = 0.006 * math.sin(x * 3.4 + y * 2.8) + 0.004 * math.cos(x * 5.8 - y * 4.9)
                grid[iy][ix] = bm.verts.new((x, y, WATER_Z + wave + rip_s + rip_t))

    for iy in range(ny):
        for ix in range(nx):
            v00, v10 = grid[iy][ix], grid[iy][ix + 1]
            v11, v01 = grid[iy + 1][ix + 1], grid[iy + 1][ix]
            if v00 and v10 and v11 and v01:
                bm.faces.new((v00, v10, v11, v01))

    water_obj = link_obj(col, "Onsen_HotSpring_Water", bm, mat=mats["onsen_water"], smooth=True)

    # Underwater smooth river pebbles & submerged stone sitting ledges for gorgeous visual depth!
    bm_peb = bmesh.new()
    rng = random.Random(707)
    for _ in range(72):
        px = rng.uniform(-4.35, 0.05)
        py = rng.uniform(-3.95, 0.05)
        if pool_sdf(px, py) > -0.18:
            continue
        pz = terrain_height(px, py)
        rx = rng.uniform(0.08, 0.24)
        ry = rng.uniform(0.07, 0.20)
        rz = rng.uniform(0.04, 0.11)
        ret = bmesh.ops.create_icosphere(bm_peb, subdivisions=2, radius=1.0)
        rot = Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z")
        for v in ret["verts"]:
            p = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
            p = rot @ p
            v.co = p + Vector((px, py, pz + rz * 0.35))

    link_obj(col, "Onsen_Submerged_Pebbles", bm_peb, mat=mats["pool_floor"], smooth=True)
    return water_obj


def _make_boulder_with_snowcap(bm_rock, bm_snow, cx, cy, base_z, rx, ry, rz, yaw, seed, flat_top=False, snow_cap=True):
    """Build an organic faceted-smooth dark river boulder + tightly-fitted 3D snow cap strictly ABOVE rock crown."""
    rng = random.Random(seed)
    ret = bmesh.ops.create_icosphere(bm_rock, subdivisions=3, radius=1.0)
    verts = ret["verts"]
    rot_m = Matrix.Rotation(yaw, 4, "Z")

    # Random low-freq harmonic phases for natural rock facets
    p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    center = Vector((cx, cy, base_z + rz * 0.38))

    def eval_rock(u):
        disp = (
            1.0
            + 0.14 * math.sin(u.x * 2.8 + p1) * math.cos(u.y * 2.5 + p2)
            + 0.09 * math.cos(u.z * 3.6 + p3 + u.x * 1.9)
            + 0.05 * math.sin(u.y * 5.2 - u.z * 4.4)
        )
        p = Vector((u.x * rx * disp, u.y * ry * disp, u.z * rz * disp))
        if p.z < -rz * 0.35:
            p.z = -rz * 0.35 + (p.z + rz * 0.35) * 0.25
        if flat_top and p.z > rz * 0.42:
            p.z = rz * 0.46 + (p.z - rz * 0.42) * 0.06
        return (rot_m @ p) + center

    max_z = -1e9
    for v in verts:
        p = eval_rock(v.co.normalized())
        v.co = p
        if p.z > max_z:
            max_z = p.z

    if snow_cap and not flat_top:
        # Build a clean closed snow pillow shell strictly ABOVE the actual rock crown surface (ZERO cow-spot poke-through!)
        # Keep theta_max ~50 deg so rich wet dark basalt + olive moss rim contrast dramatically below the plush white snow cap!
        n_rings = 7
        n_segs = 20
        theta_max = math.radians(50.0)
        top_thick = max(0.055, rz * 0.19)

        top_v = bm_snow.verts.new(eval_rock(Vector((0.0, 0.0, 1.0))) + Vector((0.0, 0.0, top_thick)))
        bot_v = bm_snow.verts.new(eval_rock(Vector((0.0, 0.0, 1.0))) - Vector((0.0, 0.0, 0.02)))

        rings_t = []
        rings_b = []
        for ir in range(1, n_rings + 1):
            frac = ir / n_rings
            # Slightly wavy natural snowline around rock crown!
            ring_t, ring_b = [], []
            for iseg in range(n_segs):
                phi = (iseg / n_segs) * math.tau
                wavy_edge = 1.0 + 0.10 * math.sin(phi * 3.0 + p1) + 0.06 * math.cos(phi * 5.0 - p2)
                theta = min(math.radians(78.0), theta_max * frac * wavy_edge)
                u = Vector((math.sin(theta) * math.cos(phi), math.sin(theta) * math.sin(phi), math.cos(theta)))
                rp = eval_rock(u)
                # Plush smooth pillow thickness strictly > 0 inside crown, curling gently inward at rim
                dome_w = math.cos(frac * math.pi * 0.5) ** 0.72
                lip_expand = 0.025 * math.sin(frac * math.pi)
                out_xy = Vector((rp.x - cx, rp.y - cy, 0.0))
                if out_xy.length > 1e-4:
                    out_xy.normalize()
                pt_top = rp + Vector((0.0, 0.0, top_thick * dome_w + 0.014)) + out_xy * lip_expand
                pt_bot = rp - Vector((0.0, 0.0, 0.022)) - out_xy * 0.015
                ring_t.append(bm_snow.verts.new(pt_top))
                ring_b.append(bm_snow.verts.new(pt_bot))
            rings_t.append(ring_t)
            rings_b.append(ring_b)

        # Cap apex
        for iseg in range(n_segs):
            inext = (iseg + 1) % n_segs
            bm_snow.faces.new((top_v, rings_t[0][iseg], rings_t[0][inext]))
            bm_snow.faces.new((bot_v, rings_b[0][inext], rings_b[0][iseg]))

        # Ring quads
        for ir in range(n_rings - 1):
            for iseg in range(n_segs):
                inext = (iseg + 1) % n_segs
                bm_snow.faces.new((rings_t[ir][iseg], rings_t[ir + 1][iseg], rings_t[ir + 1][inext], rings_t[ir][inext]))
                bm_snow.faces.new((rings_b[ir][iseg], rings_b[ir][inext], rings_b[ir + 1][inext], rings_b[ir + 1][iseg]))

        # Smooth rounded snow pillow rim stitching top to bottom
        for iseg in range(n_segs):
            inext = (iseg + 1) % n_segs
            bm_snow.faces.new((rings_t[-1][iseg], rings_b[-1][iseg], rings_b[-1][inext], rings_t[-1][inext]))

    return max_z


def _find_pool_contour_point(cx, cy, angle, target_sd):
    """Binary search along ray from pool interior outward to exact target pool_sdf."""
    dx, dy = math.cos(angle), math.sin(angle)
    lo, hi = 0.4, 4.4
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if pool_sdf(cx + dx * mid, cy + dy * mid) < target_sd:
            lo = mid
        else:
            hi = mid
    r = 0.5 * (lo + hi)
    return cx + dx * r, cy + dy * r


def _build_pool_boulders(col, mats):
    """Ring of ~28 mossy snow-capped dark river boulders encircling the hot spring + 1 flat lounging rock."""
    bm_rock = bmesh.new()
    bm_snow = bmesh.new()
    rng = random.Random(808)

    # Center for contour sampling
    pcx, pcy = -2.25, -1.95
    n_ring = 28

    for i in range(n_ring):
        ang = (i / n_ring) * math.tau + rng.uniform(-0.04, 0.04)
        bx, by = _find_pool_contour_point(pcx, pcy, ang, target_sd=rng.uniform(0.16, 0.34))

        # Leave clean entry gap at right-front pool entry steps around (0.12, -2.05)
        if math.hypot(bx - 0.12, by - (-2.05)) < 0.72:
            continue
        # Leave clean space for the hero flat lounging boulder around (-0.42, -3.45)
        if math.hypot(bx - (-0.42), by - (-3.45)) < 0.76:
            continue
        # Leave clean space for Shishi-Odoshi Tsukubai basin at (-3.52, -0.78)
        if math.hypot(bx - (-3.52), by - (-0.78)) < 0.62:
            continue
        # Keep clear of ryokan foundation corner
        if bx > 0.15 and by > 0.25:
            continue

        # Larger dramatic boulders toward the back-left bamboo side, lower welcoming rocks in front!
        is_back = (by > -1.35 or bx < -3.6)
        if is_back:
            rx = rng.uniform(0.46, 0.82)
            ry = rng.uniform(0.40, 0.68)
            rz = rng.uniform(0.40, 0.74)
        else:
            rx = rng.uniform(0.36, 0.60)
            ry = rng.uniform(0.32, 0.52)
            rz = rng.uniform(0.24, 0.42)

        bz = min(terrain_height(bx, by), WATER_Z + 0.06)
        _make_boulder_with_snowcap(
            bm_rock, bm_snow, bx, by, bz - 0.08, rx, ry, rz,
            yaw=ang + rng.uniform(-0.5, 0.5), seed=1000 + i,
            flat_top=False, snow_cap=(rz > 0.26)
        )

    # Extra dramatic hero backdrop boulders behind the pool & near the garden pine
    accent_boulders = [
        (-4.55, -2.15, 0.82, 0.66, 0.78, 0.4, True),
        (-3.95, 0.15,  0.74, 0.58, 0.68, -0.5, True),
        (-1.45, 0.22,  0.62, 0.48, 0.52, 0.8, True),
        (-0.55, -0.22, 0.54, 0.44, 0.44, -0.3, True),
        (4.15, -3.95,  0.58, 0.48, 0.42, 0.6, True),   # garden rock beside winter pine
        (-2.65, -3.92, 0.52, 0.40, 0.30, 0.2, True),   # low foreground snow-capped rock
    ]
    for idx, (bx, by, rx, ry, rz, yaw, cap) in enumerate(accent_boulders):
        bz = terrain_height(bx, by) - 0.10
        _make_boulder_with_snowcap(bm_rock, bm_snow, bx, by, bz, rx, ry, rz, yaw, seed=2000 + idx, flat_top=False, snow_cap=cap)

    # Hero Flat-Topped Poolside Lounging Boulder for Wooden Bath Bucket + Folded Towel!
    flat_x, flat_y = -0.45, -3.45
    flat_bz = WATER_Z - 0.14
    flat_top_z = _make_boulder_with_snowcap(
        bm_rock, bm_snow, flat_x, flat_y, flat_bz,
        rx=0.68, ry=0.58, rz=0.52, yaw=0.35, seed=3001,
        flat_top=True, snow_cap=False
    )

    link_obj(col, "Pool_Rim_Boulders", bm_rock, mat=mats["boulder"], smooth=True)
    link_obj(col, "Pool_Boulder_SnowCaps", bm_snow, mat=mats["snow"], smooth=True)

    return {"flat_rock": (flat_x, flat_y, flat_top_z)}


def _build_stepping_stones_and_entry(col, mats):
    """Curving Japanese stepping-stone garden path (飞石) winding through snow + poolside wood steps."""
    bm_stone = bmesh.new()
    rng = random.Random(909)

    # Main path from front-right diorama edge -> splits to Pool Entry & Ryokan Entrance / Engawa!
    stones = [
        # Front-right arrival curve
        (3.45, -5.05, 0.44, 0.32, 0.25),
        (2.82, -4.45, 0.42, 0.34, 0.55),
        (2.28, -3.82, 0.45, 0.33, 0.40),
        (1.86, -3.12, 0.46, 0.36, 0.15),
        # Junction stone
        (1.75, -2.35, 0.52, 0.42, -0.10),
        # Branch Left -> Hot Spring Rotenburo pool entry!
        (1.05, -2.18, 0.44, 0.35, 0.12),
        (0.42, -2.06, 0.48, 0.38, -0.05),
        # Branch Center -> Engawa Veranda
        (1.68, -1.52, 0.44, 0.34, 0.08),
        (1.65, -0.78, 0.56, 0.38, 0.02),   # broad Kutsu-nugi-ishi veranda step stone
        # Branch Right -> Ryokan Bathhouse Noren Entrance!
        (2.42, -1.98, 0.44, 0.34, -0.35),
        (3.05, -1.52, 0.46, 0.35, -0.45),
        (3.58, -1.02, 0.48, 0.36, -0.20),
        (3.88, -0.44, 0.68, 0.44, 0.00),   # grand entrance threshold stone!
    ]

    for idx, (sx, sy, rx, ry, yaw) in enumerate(stones):
        tz = terrain_height(sx, sy)
        # Create organic flat polygonal river-slate slab anchored deeply so ZERO floating edges!
        n_seg = 12
        thick = 0.34
        # Keep poolside entry stone (0.42, -2.06) nestled lower like a natural carved wet bath step
        is_pool_step = (abs(sx - 0.42) < 0.05 and abs(sy - (-2.06)) < 0.05)
        top_z = (tz + 0.015) if is_pool_step else (tz + 0.082)
        bot_z = top_z - thick
        rot = Matrix.Rotation(yaw, 4, "Z")

        ring_t, ring_b = [], []
        for k in range(n_seg):
            a = (k / n_seg) * math.tau
            jit = 1.0 + 0.10 * math.sin(a * 3.0 + idx) + 0.06 * math.cos(a * 5.0 - idx * 2)
            pt = rot @ Vector((math.cos(a) * rx * jit, math.sin(a) * ry * jit, 0.0))
            ring_t.append(bm_stone.verts.new((sx + pt.x, sy + pt.y, top_z)))
            ring_b.append(bm_stone.verts.new((sx + pt.x * 1.06, sy + pt.y * 1.06, bot_z)))

        bm_stone.faces.new(ring_t)
        bm_stone.faces.new(list(reversed(ring_b)))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm_stone.faces.new((ring_b[k], ring_b[kn], ring_t[kn], ring_t[k]))

    # Submerged stone entry step inside the pool edge at (-0.06, -2.04) anchored deeply to pool floor
    step_pts = [(-0.04, -2.04, 0.44, 0.35, -0.08, -0.10)]
    for sx, sy, rx, ry, yaw, top_z in step_pts:
        rot = Matrix.Rotation(yaw, 4, "Z")
        ring_t, ring_b = [], []
        for k in range(10):
            a = (k / 10) * math.tau
            pt = rot @ Vector((math.cos(a) * rx, math.sin(a) * ry, 0.0))
            ring_t.append(bm_stone.verts.new((sx + pt.x, sy + pt.y, top_z)))
            ring_b.append(bm_stone.verts.new((sx + pt.x * 1.06, sy + pt.y * 1.06, top_z - 0.55)))
        bm_stone.faces.new(ring_t)
        bm_stone.faces.new(list(reversed(ring_b)))
        for k in range(10):
            kn = (k + 1) % 10
            bm_stone.faces.new((ring_b[k], ring_b[kn], ring_t[kn], ring_t[k]))

    link_obj(col, "Garden_Stepping_Stones", bm_stone, mat=mats["stepping_stone"], smooth=False)


def _build_volumetric_steam_plumes(col, mats):
    """Soft layered volumetric steam plumes rising delicately from the hot spring water.
    Each mesh uses Object coords in [-1, 1] so density falls off smoothly to ZERO before mesh walls!
    """
    plumes = [
        # (name, location, scale (rx, ry, rz), rotation_euler)
        ("Steam_Plume_MainC",   (-2.12, -2.02, 0.88), (1.72, 1.46, 1.15), (0.06, -0.05, 0.25)),
        ("Steam_Plume_Shishi",  (-3.12, -1.08, 0.96), (1.16, 1.02, 1.22), (-0.08, 0.09, -0.4)),
        ("Steam_Plume_Rise1",   (-1.92, -1.52, 1.68), (1.38, 1.18, 1.38), (0.12, 0.14, 0.60)),
        ("Steam_Plume_Front",   (-1.42, -2.48, 0.68), (1.16, 0.96, 0.86), (0.04, 0.08, -0.2)),
        ("Steam_Plume_West",    (-3.22, -2.42, 0.84), (1.12, 1.02, 1.05), (-0.06, 0.11, 0.85)),
        ("Steam_Plume_HighWisp",(-2.38, -1.32, 2.48), (1.22, 1.02, 1.32), (0.14, 0.16, 1.15)),
        ("Steam_Plume_DriftHi", (-1.55, -1.10, 2.75), (1.08, 0.92, 1.20), (0.10, 0.18, -0.55)),
    ]

    for pname, loc, scl, rot in plumes:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        obj = link_obj(col, pname, bm, mat=mats["steam"], smooth=True)
        obj.location = loc
        obj.scale = scl
        obj.rotation_euler = rot


def build_terrain_and_pool(mats):
    col = ensure_collection("01_Terrain_And_Onsen_Pool")
    _build_cutaway_bedrock(col, mats)
    _build_snow_blanket(col, mats)
    _build_onsen_water(col, mats)
    info = _build_pool_boulders(col, mats)
    _build_stepping_stones_and_entry(col, mats)
    _build_volumetric_steam_plumes(col, mats)
    return info
