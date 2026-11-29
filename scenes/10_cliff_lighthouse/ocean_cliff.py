"""Refined cutaway coastal cliff terrain, razor-clean translucent ocean cube, seafoam, and reef ecosystem."""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Vector

HALF_SIZE = 5.5
BASE_Z = -2.35

# Shared architectural landmark positions
LIGHTHOUSE_POS = (2.0, 2.3)
LIGHTHOUSE_Z = 4.20

COTTAGE_POS = (3.35, -0.75)
COTTAGE_Z = 3.25
COTTAGE_ROT_Z = math.radians(-38.0)

OBSERVATORY_POS = (-0.65, 3.55)
OBSERVATORY_Z = 3.35

PIER_LANDING_POS = (-1.45, 0.25)
PIER_Z = 0.42

SEA_STACKS = [
    # Sculpted jagged coastal sea-stack spires (elongated & stratified, NOT balls!)
    (-0.85, -3.55, 0.62, 0.44, 0.96, 0.45),
    (-3.95, 3.25, 0.78, 0.52, 1.38, -0.55),
]


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _smax(a: float, b: float, k: float = 0.45) -> float:
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * 0.25


def _hash_noise_2d(x: float, y: float) -> float:
    v = (
        0.50 * math.sin(1.31 * x + 0.87 * y + 0.4) * math.cos(0.93 * y - 0.61 * x + 1.1)
        + 0.30 * math.sin(2.73 * x - 1.94 * y + 2.3)
        + 0.20 * math.cos(4.11 * x + 3.47 * y - 0.8)
    )
    return v


def _ridge_noise_2d(x: float, y: float) -> float:
    """Chiseled ridged rock noise for sharp faceted coastal cliff ledges."""
    n1 = 1.0 - abs(math.sin(1.25 * x - 0.92 * y + 0.6))
    n2 = 1.0 - abs(math.cos(2.35 * x + 1.85 * y - 1.1))
    return (n1 * 0.65 + n2 * 0.35) * 2.0 - 1.0


def get_seabed_base_height(x: float, y: float) -> float:
    diag = (x + y) / (2.0 * HALF_SIZE)
    base = -1.46 + 0.28 * diag
    ripples = 0.075 * math.sin(0.95 * x - 0.85 * y + 0.5) + 0.045 * math.cos(1.8 * x + 1.5 * y)
    return max(-1.84, min(-0.92, base + ripples))


def get_terrain_height(x: float, y: float) -> float:
    """Continuous sculpted terraced coastal cliff & sandy ocean floor heightfield."""
    z_sea = get_seabed_base_height(x, y)

    lobes = [
        (LIGHTHOUSE_POS[0], LIGHTHOUSE_POS[1], 1.05, 1.05, 1.45, 2.25, LIGHTHOUSE_Z),
        (4.35, 3.75, 1.35, 1.35, 1.65, 2.35, 4.05),
        (COTTAGE_POS[0], COTTAGE_POS[1], 1.22, 1.12, 1.58, 2.02, COTTAGE_Z),
        (OBSERVATORY_POS[0], OBSERVATORY_POS[1], 1.05, 1.12, 1.25, 1.85, OBSERVATORY_Z),
        (1.05, 0.35, 1.10, 1.00, 0.55, 2.10, 2.85),
        (-1.15, 0.28, 0.95, 0.85, 0.42, 1.45, 0.62),
        (5.25, 1.35, 1.10, 1.45, 1.20, 1.90, 3.65),
        (1.65, 5.15, 1.55, 1.00, 1.25, 1.85, 3.80),
    ]

    z = z_sea
    for cx, cy, sx, sy, r_flat, r_slope, h_target in lobes:
        dx = (x - cx) / sx
        dy = (y - cy) / sy
        dist = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        perturb_w = _smoothstep(r_flat * 0.72, r_flat + 0.50, dist)
        ang_noise = 0.26 * math.sin(3.0 * ang + 0.4 * cx) + 0.16 * math.cos(5.0 * ang - 0.7 * cy)
        d_eff = max(0.0, dist + perturb_w * ang_noise)
        t = 1.0 - _smoothstep(r_flat, r_flat + r_slope, d_eff)
        t_shaped = t * t * (3.0 - 2.0 * t)
        h_lobe = z_sea + (h_target - z_sea) * t_shaped
        z = _smax(z, h_lobe, k=0.40)

    pad_lh = 1.0 - _smoothstep(1.28, 1.78, math.hypot(x - LIGHTHOUSE_POS[0], y - LIGHTHOUSE_POS[1]))
    pad_cot = 1.0 - _smoothstep(1.42, 1.96, math.hypot(x - COTTAGE_POS[0], y - COTTAGE_POS[1]))
    pad_obs = 1.0 - _smoothstep(1.12, 1.62, math.hypot(x - OBSERVATORY_POS[0], y - OBSERVATORY_POS[1]))
    pad_pier = 1.0 - _smoothstep(0.35, 0.78, math.hypot(x - PIER_LANDING_POS[0], y - PIER_LANDING_POS[1]))
    pad_any = max(pad_lh, pad_cot, pad_obs, pad_pier)

    # Strong chiseled coastal cliff strata ledges + ridged granite escarpments!
    cliff_mask = _smoothstep(-0.40, 0.30, z) * (1.0 - pad_any)
    if cliff_mask > 0.001:
        # Step-terraced coastal strata ledges
        z_step = z + 0.19 * math.sin(z * 5.2 + 0.7 * _hash_noise_2d(x * 0.55, y * 0.55))
        strata_delta = z_step - z
        ridges = 0.22 * _ridge_noise_2d(x * 0.95 + 0.6, y * 0.95 - 0.5)
        crags = 0.14 * _hash_noise_2d(x * 1.45 - 0.8, y * 1.45 + 1.1)
        z += cliff_mask * (strata_delta + ridges + crags)

    if pad_lh > 0.0:
        z = z * (1.0 - pad_lh) + LIGHTHOUSE_Z * pad_lh
    if pad_cot > 0.0:
        z = z * (1.0 - pad_cot) + COTTAGE_Z * pad_cot
    if pad_obs > 0.0:
        z = z * (1.0 - pad_obs) + OBSERVATORY_Z * pad_obs
    if pad_pier > 0.0:
        z = z * (1.0 - pad_pier) + (PIER_Z - 0.04) * pad_pier

    return z


def get_wave_height(x: float, y: float) -> float:
    w1 = 0.030 * math.sin(0.95 * x + 0.72 * y + 0.4)
    w2 = 0.019 * math.cos(1.70 * x - 1.25 * y + 1.1)
    w3 = 0.011 * math.sin(3.05 * x + 2.15 * y - 0.7)
    w4 = 0.007 * math.cos(4.60 * x - 3.40 * y + 0.2)
    return w1 + w2 + w3 + w4


def _link_obj(name: str, mesh: bpy.types.Mesh, col: bpy.types.Collection) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def build_terrain_and_seabed(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Build the 11m x 11m cutaway coastal cliff & sandy seabed block with crisp strata cutaway walls."""
    N = 148
    bm = bmesh.new()

    step = (2.0 * HALF_SIZE) / N
    xs = [-HALF_SIZE + i * step for i in range(N + 1)]
    ys = [-HALF_SIZE + j * step for j in range(N + 1)]

    top_verts = [[None] * (N + 1) for _ in range(N + 1)]
    heights = [[0.0] * (N + 1) for _ in range(N + 1)]
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            h = get_terrain_height(x, y)
            heights[i][j] = h
            top_verts[i][j] = bm.verts.new((x, y, h))

    # Material slots:
    # 0: cliff_rock, 1: seabed_sand, 2: cliff_grass, 3: cutaway_strata, 4: base_trim
    for i in range(N):
        for j in range(N):
            v00 = top_verts[i][j]
            v10 = top_verts[i + 1][j]
            v11 = top_verts[i + 1][j + 1]
            v01 = top_verts[i][j + 1]
            f = bm.faces.new((v00, v10, v11, v01))

            cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
            cx = 0.25 * (v00.co.x + v10.co.x + v11.co.x + v01.co.x)
            cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
            dzdx = (heights[i + 1][j] + heights[i + 1][j + 1] - heights[i][j] - heights[i][j + 1]) / (2.0 * step)
            dzdy = (heights[i][j + 1] + heights[i + 1][j + 1] - heights[i][j] - heights[i + 1][j]) / (2.0 * step)
            nz = 1.0 / math.sqrt(1.0 + dzdx * dzdx + dzdy * dzdy)

            if cz < -0.20 and nz > 0.76:
                f.material_index = 1  # seabed_sand
                f.smooth = True
            elif cz > 2.45 and nz > 0.72:
                d_lh = math.hypot(cx - LIGHTHOUSE_POS[0], cy - LIGHTHOUSE_POS[1])
                f.material_index = 0 if d_lh < 1.28 else 2  # lush grass turf cap
                f.smooth = True
            elif cz > 1.55 and nz > 0.83 and _hash_noise_2d(cx * 1.3, cy * 1.3) > -0.15:
                f.material_index = 2  # grassy mid-cliff ledges
                f.smooth = True
            else:
                f.material_index = 0  # sculpted coastal granite cliff!
                f.smooth = True

    # 4 crisp flat-shaded vertical geological cutaway walls
    def add_wall(coords_xy: list[tuple[float, float]]) -> None:
        bot_row = [bm.verts.new((x, y, BASE_Z)) for x, y in coords_xy]
        top_row = [bm.verts.new((x, y, get_terrain_height(x, y))) for x, y in coords_xy]
        for k in range(len(coords_xy) - 1):
            f = bm.faces.new((bot_row[k], bot_row[k + 1], top_row[k + 1], top_row[k]))
            f.smooth = False
            f.material_index = 3

    add_wall([(xs[i], -HALF_SIZE) for i in range(N + 1)])
    add_wall([(HALF_SIZE, ys[j]) for j in range(N + 1)])
    add_wall([(xs[i], HALF_SIZE) for i in range(N, -1, -1)])
    add_wall([(-HALF_SIZE, ys[j]) for j in range(N, -1, -1)])

    # Bottom cap
    cb0 = bm.verts.new((-HALF_SIZE, -HALF_SIZE, BASE_Z))
    cb1 = bm.verts.new((-HALF_SIZE, HALF_SIZE, BASE_Z))
    cb2 = bm.verts.new((HALF_SIZE, HALF_SIZE, BASE_Z))
    cb3 = bm.verts.new((HALF_SIZE, -HALF_SIZE, BASE_Z))
    f_bot = bm.faces.new((cb0, cb1, cb2, cb3))
    f_bot.smooth = False
    f_bot.material_index = 4

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("TerrainCliffSeabed")
    bm.to_mesh(mesh)
    bm.free()

    for key in ["cliff_rock", "seabed_sand", "cliff_grass", "cutaway_strata", "base_trim"]:
        mesh.materials.append(mats[key])

    terrain_obj = _link_obj("Terrain_Cliff_Seabed", mesh, col)

    # Dark architectural museum base bezel underneath (Z = -2.54 .. -2.35)
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0)
    for v in bm_p.verts:
        v.co.x *= (2.0 * HALF_SIZE + 0.08)
        v.co.y *= (2.0 * HALF_SIZE + 0.08)
        v.co.z = BASE_Z - 0.18 if v.co.z < 0 else BASE_Z + 0.002
    bmesh.ops.bevel(bm_p, geom=bm_p.edges[:], offset=0.03, segments=2, affect="EDGES")
    m_plinth = bpy.data.meshes.new("DioramaBasePlinth")
    bm_p.to_mesh(m_plinth)
    bm_p.free()
    m_plinth.materials.append(mats["base_trim"])
    _link_obj("Diorama_Base_Plinth", m_plinth, col)

    return terrain_obj


def _make_stratified_rock(
    bm: bmesh.types.BMesh,
    center: Vector,
    radii: tuple[float, float, float],
    rot_z: float,
    seed: int,
    subdiv: int = 3,
    spire_taper: float = 0.0,
) -> None:
    """Create a finely sculpted stratified coastal granite ledge or sea-stack spire (NO low-poly soccer balls!)."""
    rng = random.Random(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    verts = res["verts"]
    rx, ry, rz = radii
    planes = [
        (Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.25, 0.85))).normalized(), rng.uniform(0.70, 0.94))
        for _ in range(6)
    ]
    cos_r, sin_r = math.cos(rot_z), math.sin(rot_z)
    for v in verts:
        p = v.co.copy()
        for nrm, limit in planes:
            proj = p.dot(nrm)
            if proj > limit:
                p -= nrm * (proj - limit) * 0.55
        # Stratified horizontal rock ribs + organic weathering
        t_h = max(0.0, min(1.0, (p.z + 1.0) * 0.5))
        taper = 1.0 - spire_taper * (t_h ** 1.25)
        strata = 1.0 + 0.14 * math.sin(p.z * 8.5 + seed) + 0.08 * math.cos(p.x * 4.2 - p.y * 3.8 + seed)
        p.x *= rx * taper * strata
        p.y *= ry * taper * strata
        p.z *= rz
        if p.z > rz * 0.68:
            p.z = rz * 0.68 + (p.z - rz * 0.68) * 0.30

        wx = p.x * cos_r - p.y * sin_r + center.x
        wy = p.x * sin_r + p.y * cos_r + center.y
        wz = p.z + center.z
        wx = max(-HALF_SIZE + 0.04, min(HALF_SIZE - 0.04, wx))
        wy = max(-HALF_SIZE + 0.04, min(HALF_SIZE - 0.04, wy))
        v.co = Vector((wx, wy, wz))


def build_rock_outcrops_and_seastacks(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Add sculpted coastal sea-stack spires, stratified cliff shelves, and underwater boulders."""
    bm = bmesh.new()

    # 1. Protruding Sea Stack Spires — sculpted multi-tiered angular coastal granite stacks (NOT smooth cones!)
    for idx, (sx, sy, rx, ry, top_z, rot_z) in enumerate(SEA_STACKS):
        z_bed = get_terrain_height(sx, sy)
        h_total = top_z - (z_bed - 0.25)
        # Main lower granite base slab
        _make_stratified_rock(bm, Vector((sx, sy, z_bed + h_total * 0.34)), (rx * 1.05, ry * 0.92, h_total * 0.44), rot_z, seed=100 + idx * 17, subdiv=2, spire_taper=0.18)
        # Offset jagged upper crag tier
        _make_stratified_rock(
            bm,
            Vector((sx - 0.14 * math.cos(rot_z), sy - 0.14 * math.sin(rot_z), z_bed + h_total * 0.68)),
            (rx * 0.72, ry * 0.58, h_total * 0.38),
            rot_z + 0.55,
            seed=125 + idx * 17,
            subdiv=2,
            spire_taper=0.35,
        )
        # Smaller jagged reef shelf tucked beside each sea stack
        _make_stratified_rock(
            bm,
            Vector((sx + 0.52 * math.cos(rot_z + 1.25), sy + 0.52 * math.sin(rot_z + 1.25), z_bed + h_total * 0.24)),
            (rx * 0.68, ry * 0.52, h_total * 0.32),
            rot_z + 0.9,
            seed=150 + idx * 17,
            subdiv=2,
            spire_taper=0.22,
        )

    # 2. Horizontal Stratified Cliff Rock Shelves integrated cleanly into the cliff (ZERO stair collisions!)
    cliff_shelves = [
        (0.58, 2.15, 0.95, 0.55, 0.58, 0.35),
        (2.45, -2.05, 1.05, 0.58, 0.52, 0.45),
        (4.15, -2.25, 1.12, 0.65, 0.62, -0.25),
        (-1.68, 2.45, 0.95, 0.58, 0.60, 0.78),
        (4.65, -1.55, 0.98, 0.62, 0.62, 0.90),
        (-1.75, 4.35, 0.95, 0.60, 0.58, -0.68),
        (0.75, -2.45, 0.92, 0.52, 0.48, 0.25),
    ]
    for idx, (cx, cy, rx, ry, rz, rot_z) in enumerate(cliff_shelves):
        zh = get_terrain_height(cx, cy)
        _make_stratified_rock(bm, Vector((cx, cy, zh - rz * 0.38)), (rx, ry, rz), rot_z, seed=300 + idx * 13, subdiv=3, spire_taper=0.18)

    # 3. Underwater submerged granite boulders scattered across the sandy ocean floor
    underwater_boulders = [
        (-4.25, -4.15, 0.60, 0.46, 0.32, 0.3),
        (-3.65, -4.45, 0.42, 0.34, 0.22, 1.2),
        (-2.45, -4.35, 0.64, 0.48, 0.34, -0.5),
        (-1.35, -4.65, 0.54, 0.42, 0.30, 0.8),
        (0.85, -4.55, 0.68, 0.52, 0.36, -0.4),
        (2.45, -4.35, 0.62, 0.46, 0.32, 0.6),
        (4.15, -4.25, 0.72, 0.54, 0.38, -0.9),
        (-4.55, -2.35, 0.56, 0.44, 0.30, 0.5),
        (-4.65, -0.55, 0.50, 0.40, 0.28, -0.7),
        (-4.45, 1.35, 0.62, 0.48, 0.34, 0.2),
        (-3.15, 1.85, 0.54, 0.42, 0.28, 1.1),
        (-2.55, -3.25, 0.48, 0.38, 0.26, -0.3),
        (1.65, -3.45, 0.65, 0.50, 0.34, -0.6),
        (-4.55, 4.25, 0.68, 0.52, 0.36, 0.4),
    ]
    for idx, (bx, by, rx, ry, rz, rot_z) in enumerate(underwater_boulders):
        zb = get_terrain_height(bx, by)
        cz = min(zb + rz * 0.22, -0.32 - rz * 0.55)
        _make_stratified_rock(bm, Vector((bx, by, cz)), (rx, ry, rz), rot_z, seed=500 + idx * 19, subdiv=3, spire_taper=0.15)

    for f in bm.faces:
        f.smooth = True  # Smooth shading + strong rock fracture bump gives sculpted Ghibli rock, ZERO soccer-ball facets!

    mesh = bpy.data.meshes.new("CoastalRocksAndStacks")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["cliff_rock"])
    _link_obj("Coastal_Rocks_And_Stacks", mesh, col)


def build_ocean_water_cube(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Build the crystal-clear cutaway translucent ocean cube with ZERO vertical wall striping artifacts!"""
    N = 136
    step = (2.0 * HALF_SIZE) / N
    xs = [-HALF_SIZE + i * step for i in range(N + 1)]
    ys = [-HALF_SIZE + j * step for j in range(N + 1)]

    t_h = [[get_terrain_height(x, y) for y in ys] for x in xs]
    w_h = [[get_wave_height(x, y) for y in ys] for x in xs]

    cell_active = [[False] * N for _ in range(N)]
    for i in range(N):
        for j in range(N):
            min_t = min(t_h[i][j], t_h[i + 1][j], t_h[i + 1][j + 1], t_h[i][j + 1])
            max_w = max(w_h[i][j], w_h[i + 1][j], w_h[i + 1][j + 1], w_h[i][j + 1])
            if min_t < max_w + 0.22:
                cell_active[i][j] = True

    bm = bmesh.new()
    # Material slots: 0 = water_top, 1 = water_cutwall
    top_v: dict[tuple[int, int], bmesh.types.BMVert] = {}
    bot_v: dict[tuple[int, int], bmesh.types.BMVert] = {}

    def get_top(i: int, j: int):
        key = (i, j)
        if key not in top_v:
            top_v[key] = bm.verts.new((xs[i], ys[j], w_h[i][j]))
        return top_v[key]

    def get_bot(i: int, j: int):
        key = (i, j)
        if key not in bot_v:
            # At outer cutaway boundary (i in (0, N) or j in (0, N)), align bottom EXACTLY to terrain_height + 0.002!
            # Inside interior, tuck slightly below seabed so rays hit opaque sand/rock cleanly inside the water volume!
            if i in (0, N) or j in (0, N):
                zb = min(t_h[i][j] + 0.002, w_h[i][j] - 0.004)
            else:
                zb = min(t_h[i][j] - 0.03, w_h[i][j] - 0.08)
            bot_v[key] = bm.verts.new((xs[i], ys[j], zb))
        return bot_v[key]

    # Top sculpted wave surface & watertight bottom closure (normals strictly outward: top +Z, bottom -Z!)
    for i in range(N):
        for j in range(N):
            if not cell_active[i][j]:
                continue
            vt00 = get_top(i, j)
            vt10 = get_top(i + 1, j)
            vt11 = get_top(i + 1, j + 1)
            vt01 = get_top(i, j + 1)
            ft = bm.faces.new((vt00, vt10, vt11, vt01))
            ft.smooth = True
            ft.material_index = 0

            vb00 = get_bot(i, j)
            vb10 = get_bot(i + 1, j)
            vb11 = get_bot(i + 1, j + 1)
            vb01 = get_bot(i, j + 1)
            fb = bm.faces.new((vb00, vb01, vb11, vb10))
            fb.smooth = True
            fb.material_index = 0

    # Inner submerged closure skirt inside opaque cliff rock
    for i in range(N):
        for j in range(N):
            if not cell_active[i][j]:
                continue
            neighbors = [
                (i - 1, j, (i, j + 1), (i, j)),
                (i + 1, j, (i + 1, j), (i + 1, j + 1)),
                (i, j - 1, (i, j), (i + 1, j)),
                (i, j + 1, (i + 1, j + 1), (i, j + 1)),
            ]
            for ni, nj, p0, p1 in neighbors:
                if 0 <= ni < N and 0 <= nj < N and not cell_active[ni][nj]:
                    f = bm.faces.new((get_bot(*p0), get_bot(*p1), get_top(*p1), get_top(*p0)))
                    f.smooth = False
                    f.material_index = 0

    # 4 WATER-TIGHT, CONTINUOUS, OUTWARD-WOUND VERTICAL GLASS CUTAWAY WALLS!
    # Share exact top_v and bot_v boundary vertices -> 100% manifold closed volume, ZERO vertical stripe artifacts!
    def add_connected_cutwall(edge_segments: list[tuple[tuple[int, int], tuple[int, int], int, int]]) -> None:
        for (i0, j0), (i1, j1), ci, cj in edge_segments:
            if not cell_active[ci][cj]:
                continue
            vb0 = get_bot(i0, j0)
            vb1 = get_bot(i1, j1)
            vt1 = get_top(i1, j1)
            vt0 = get_top(i0, j0)
            f = bm.faces.new((vb0, vb1, vt1, vt0))
            f.smooth = False
            f.material_index = 1  # water_cutwall (optical museum-case glass!)

    # Y = -HALF_SIZE (normal -Y): walk +X so (vb0 -> vb1 -> vt1 -> vt0) has normal (1,0,0)x(0,0,1) = (0,-1,0) = -Y!
    add_connected_cutwall([((i, 0), (i + 1, 0), i, 0) for i in range(N)])
    # X = +HALF_SIZE (normal +X): walk +Y so (0,1,0)x(0,0,1) = (+1,0,0) = +X!
    add_connected_cutwall([((N, j), (N, j + 1), N - 1, j) for j in range(N)])
    # Y = +HALF_SIZE (normal +Y): walk -X so (-1,0,0)x(0,0,1) = (0,+1,0) = +Y!
    add_connected_cutwall([((i + 1, N), (i, N), i, N - 1) for i in range(N - 1, -1, -1)])
    # X = -HALF_SIZE (normal -X): walk -Y so (0,-1,0)x(0,0,1) = (-1,0,0) = -X!
    add_connected_cutwall([((0, j + 1), (0, j), 0, j) for j in range(N - 1, -1, -1)])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("CutawayOceanWater")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["water_top"])
    mesh.materials.append(mats["water_cutwall"])

    return _link_obj("Cutaway_Ocean_Water", mesh, col)


def add_foam_ring(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    rot_z: float = 0.0,
    width: float = 0.14,
    segs: int = 44,
    seed: int = 1,
) -> None:
    """Add a smooth high-res scalloped Ghibli white seafoam collar hugging rocks, pilings, or boat hull."""
    cos_r, sin_r = math.cos(rot_z), math.sin(rot_z)
    inner_verts = []
    outer_verts = []
    for k in range(segs):
        ang = math.tau * k / segs
        wob = 1.0 + 0.18 * math.sin(5.0 * ang + seed) + 0.10 * math.cos(9.0 * ang - seed * 1.7)
        w_local = width * (0.72 + 0.42 * math.sin(6.0 * ang + seed * 0.7))
        ix_l = rx * math.cos(ang)
        iy_l = ry * math.sin(ang)
        ox_l = (rx + w_local * wob) * math.cos(ang)
        oy_l = (ry + w_local * wob) * math.sin(ang)

        ix = max(-HALF_SIZE + 0.05, min(HALF_SIZE - 0.05, cx + ix_l * cos_r - iy_l * sin_r))
        iy = max(-HALF_SIZE + 0.05, min(HALF_SIZE - 0.05, cy + ix_l * sin_r + iy_l * cos_r))
        ox = max(-HALF_SIZE + 0.05, min(HALF_SIZE - 0.05, cx + ox_l * cos_r - oy_l * sin_r))
        oy = max(-HALF_SIZE + 0.05, min(HALF_SIZE - 0.05, cy + ox_l * sin_r + oy_l * cos_r))

        iz = get_wave_height(ix, iy) + 0.015
        oz = get_wave_height(ox, oy) + 0.008
        inner_verts.append(bm.verts.new((ix, iy, iz)))
        outer_verts.append(bm.verts.new((ox, oy, oz)))

    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new((inner_verts[k], outer_verts[k], outer_verts[kn], inner_verts[kn]))
        f.smooth = True


def build_seafoam_ribbons(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Build smooth stylized white shoreline foam lace hugging cliff contours & protruding sea stacks."""
    bm = bmesh.new()
    rng = random.Random(77)

    # 1. Shoreline foam ribbon hugging the exact cliff contour (flat delicate overlapping foam medallions!)
    step = 0.14
    nx = int((2.0 * HALF_SIZE) / step)
    for i in range(1, nx):
        x = -HALF_SIZE + i * step
        for j in range(1, nx):
            y = -HALF_SIZE + j * step
            h = get_terrain_height(x, y)
            w = get_wave_height(x, y)
            diff = h - w
            if -0.15 < diff < 0.08:
                r_puff = rng.uniform(0.11, 0.21)
                px = x + rng.uniform(-0.04, 0.04)
                py = y + rng.uniform(-0.04, 0.04)
                if abs(px) > HALF_SIZE - 0.16 or abs(py) > HALF_SIZE - 0.16:
                    continue
                pz = get_wave_height(px, py) + 0.013
                res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
                for v in res["verts"]:
                    v.co.x = px + v.co.x * r_puff
                    v.co.y = py + v.co.y * r_puff
                    v.co.z = pz + v.co.z * 0.014
            elif -0.36 < diff < -0.24 and rng.random() < 0.30:
                r_puff = rng.uniform(0.06, 0.12)
                px = x + rng.uniform(-0.04, 0.04)
                py = y + rng.uniform(-0.04, 0.04)
                if abs(px) > HALF_SIZE - 0.16 or abs(py) > HALF_SIZE - 0.16:
                    continue
                pz = get_wave_height(px, py) + 0.009
                res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
                for v in res["verts"]:
                    v.co.x = px + v.co.x * r_puff
                    v.co.y = py + v.co.y * r_puff
                    v.co.z = pz + v.co.z * 0.010

    # 2. Smooth high-res scalloped foam collars around protruding sea stacks
    for idx, (sx, sy, rx, ry, _, rot_z) in enumerate(SEA_STACKS):
        add_foam_ring(bm, sx, sy, rx * 0.78, ry * 0.78, rot_z=rot_z, width=0.20, segs=48, seed=10 + idx * 7)
        add_foam_ring(bm, sx, sy, rx * 1.15, ry * 1.15, rot_z=rot_z, width=0.065, segs=48, seed=25 + idx * 7)

    # 3. Delicate flat curved wave-crest foam wisps (ultra-thin ribbons, zero puffy worms!)
    wisps = [
        (-4.35, -2.95, 0.85, 0.045, -0.52),
        (-2.15, -4.45, 0.72, 0.040, -0.45),
        (0.55, -4.65, 0.68, 0.038, -0.56),
        (-4.55, 1.05, 0.70, 0.040, -0.48),
        (2.10, -4.35, 0.64, 0.036, -0.50),
    ]
    for cx, cy, length, max_w, ang in wisps:
        cos_a, sin_a = math.cos(ang), math.sin(ang)
        segs_w = 12
        prev_l = prev_r = None
        for k in range(segs_w + 1):
            u = k / segs_w
            t = (u - 0.5) * length
            curve = 0.08 * math.sin(u * math.pi)
            px = cx + t * cos_a - curve * sin_a
            py = cy + t * sin_a + curve * cos_a
            pz = get_wave_height(px, py) + 0.011
            hw = max_w * math.sin(u * math.pi)
            vl = bm.verts.new((px - hw * sin_a, py + hw * cos_a, pz))
            vr = bm.verts.new((px + hw * sin_a, py - hw * cos_a, pz))
            if prev_l is not None:
                f = bm.faces.new((prev_l, prev_r, vr, vl))
                f.smooth = True
            prev_l, prev_r = vl, vr

    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new("StylizedSeafoam")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["seafoam"])
    return _link_obj("Stylized_Seafoam", mesh, col)


def _add_branching_coral(bm: bmesh.types.BMesh, base_pos: Vector, scale: float, seed: int) -> None:
    """Sculpt rich forked staghorn/fan coral branches with secondary twigs & bulbous tips."""
    rng = random.Random(seed)
    n_branches = rng.randint(5, 7)

    def add_stem(p0: Vector, direction: Vector, length: float, r_start: float, r_end: float, segs: int) -> Vector:
        d = direction.normalized()
        up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        sa = d.cross(up).normalized()
        sb = d.cross(sa).normalized()
        ring_prev = None
        tip = p0
        for s in range(segs + 1):
            t = s / segs
            rad = r_start + (r_end - r_start) * t
            p = p0 + d * (length * t) + Vector((0, 0, 0.06 * length * t * t))
            p.x = max(-HALF_SIZE + 0.14, min(HALF_SIZE - 0.14, p.x))
            p.y = max(-HALF_SIZE + 0.14, min(HALF_SIZE - 0.14, p.y))
            p.z = min(p.z, -0.26)
            tip = p
            ring = [bm.verts.new(p + (sa * math.cos(math.tau * k / 6) + sb * math.sin(math.tau * k / 6)) * rad) for k in range(6)]
            if ring_prev is not None:
                for k in range(6):
                    kn = (k + 1) % 6
                    bm.faces.new((ring_prev[k], ring_prev[kn], ring[kn], ring[k]))
            ring_prev = ring
        if ring_prev:
            bm.faces.new(ring_prev)
        return tip

    for b in range(n_branches):
        az = math.tau * b / n_branches + rng.uniform(-0.25, 0.25)
        tilt = rng.uniform(0.32, 0.68)
        length = scale * rng.uniform(0.68, 1.05)
        main_dir = Vector((math.cos(az) * math.sin(tilt), math.sin(az) * math.sin(tilt), math.cos(tilt)))
        r0 = 0.072 * scale
        mid_pt = add_stem(base_pos, main_dir, length * 0.55, r0, r0 * 0.65, 3)
        # Two forked secondary coral tips sprouting organically from mid-branch!
        for fork_s in (-1, 1):
            f_az = az + fork_s * rng.uniform(0.35, 0.62)
            f_tilt = tilt + rng.uniform(-0.15, 0.25)
            f_dir = Vector((math.cos(f_az) * math.sin(f_tilt), math.sin(f_az) * math.sin(f_tilt), max(0.35, math.cos(f_tilt))))
            add_stem(mid_pt, f_dir, length * rng.uniform(0.45, 0.65), r0 * 0.60, r0 * 0.34, 3)


def _add_starfish(bm: bmesh.types.BMesh, cx: float, cy: float, radius: float, rot_z: float) -> None:
    zb = get_terrain_height(cx, cy) + 0.032
    center_top = bm.verts.new((cx, cy, zb + 0.072 * radius / 0.26))
    center_bot = bm.verts.new((cx, cy, zb - 0.015))
    pts = []
    for k in range(10):
        ang = rot_z + k * math.pi / 5.0
        r = radius if k % 2 == 0 else radius * 0.42
        px = cx + r * math.cos(ang)
        py = cy + r * math.sin(ang)
        pz = get_terrain_height(px, py) + (0.020 if k % 2 == 0 else 0.042)
        pts.append(bm.verts.new((px, py, pz)))
    for k in range(10):
        kn = (k + 1) % 10
        bm.faces.new((center_top, pts[k], pts[kn]))
        bm.faces.new((center_bot, pts[kn], pts[k]))


def _add_kelp_frond(
    bm: bmesh.types.BMesh,
    base_x: float,
    base_y: float,
    height: float,
    width: float,
    sway_ang: float,
    seed: int,
) -> None:
    zb = get_terrain_height(base_x, base_y) - 0.06
    max_h = max(0.30, min(height, -0.26 - zb))
    segs = 12
    prev_l = prev_r = None
    cos_a, sin_a = math.cos(sway_ang), math.sin(sway_ang)
    for s in range(segs + 1):
        t = s / segs
        sway = 0.24 * math.sin(t * math.pi * 1.4 + seed) * t + 0.18 * (t * t)
        cx = base_x + sway * cos_a
        cy = base_y + sway * sin_a
        cz = zb + max_h * t
        w = width * math.sin(t * math.pi * 0.92 + 0.15) * (1.0 + 0.18 * math.sin(t * 14.0 + seed))
        twist = sway_ang + 0.9 * t + 0.3 * math.sin(t * 6.0 + seed)
        dx = -math.sin(twist) * w * 0.5
        dy = math.cos(twist) * w * 0.5
        vl = bm.verts.new((max(-HALF_SIZE + 0.08, min(HALF_SIZE - 0.08, cx - dx)),
                           max(-HALF_SIZE + 0.08, min(HALF_SIZE - 0.08, cy - dy)), cz))
        vr = bm.verts.new((max(-HALF_SIZE + 0.08, min(HALF_SIZE - 0.08, cx + dx)),
                           max(-HALF_SIZE + 0.08, min(HALF_SIZE - 0.08, cy + dy)), cz))
        if prev_l is not None:
            f = bm.faces.new((prev_l, prev_r, vr, vl))
            f.smooth = True
        prev_l, prev_r = vl, vr


def build_underwater_ecosystem(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Populate the crystal-clear seabed with vibrant corals, starfish, swaying kelp fronds, and little fish."""
    coral_groups = [
        ("coral_pink", [(-3.45, -4.55, 0.56), (-4.65, -2.55, 0.52), (0.65, -4.65, 0.56), (-4.55, 1.55, 0.52), (-2.15, -3.55, 0.48)]),
        ("coral_amber", [(-2.65, -4.65, 0.50), (-4.75, -0.75, 0.52), (2.25, -4.55, 0.54), (-3.15, 2.05, 0.48), (-4.45, -3.75, 0.46)]),
        ("coral_lavender", [(-4.15, -4.35, 0.46), (-1.45, -4.75, 0.48), (3.85, -4.45, 0.50), (-4.65, 3.85, 0.50)]),
    ]
    for g_idx, (mat_key, spots) in enumerate(coral_groups):
        bm = bmesh.new()
        for s_idx, (cx, cy, sc) in enumerate(spots):
            zb = get_terrain_height(cx, cy) - 0.04
            _add_branching_coral(bm, Vector((cx, cy, zb)), sc, seed=800 + g_idx * 50 + s_idx * 11)
        for f in bm.faces:
            f.smooth = True
        mesh = bpy.data.meshes.new(f"Underwater_{mat_key}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mats[mat_key])
        _link_obj(f"Underwater_{mat_key}", mesh, col)

    bm_sf = bmesh.new()
    starfish_spots = [
        (-2.15, -4.75, 0.30, 0.3),
        (-4.65, -1.55, 0.28, 1.1),
        (-0.95, -4.55, 0.27, -0.6),
        (1.45, -4.85, 0.30, 0.8),
        (-3.65, -3.65, 0.26, 2.1),
        (-4.75, 2.45, 0.28, -0.9),
        (-3.05, -4.95, 0.26, 1.6),
    ]
    for sx, sy, sr, srot in starfish_spots:
        _add_starfish(bm_sf, sx, sy, sr, srot)
    for f in bm_sf.faces:
        f.smooth = True
    m_sf = bpy.data.meshes.new("UnderwaterStarfish")
    bm_sf.to_mesh(m_sf)
    bm_sf.free()
    m_sf.materials.append(mats["starfish"])
    _link_obj("Underwater_Starfish", m_sf, col)

    bm_kelp = bmesh.new()
    rng = random.Random(909)
    kelp_clusters = [
        (-4.45, -3.45, 7),
        (-1.85, -4.85, 6),
        (0.25, -4.85, 6),
        (3.25, -4.65, 7),
        (-4.85, -1.85, 6),
        (-4.75, 0.85, 7),
        (-3.35, 2.25, 6),
        (-4.75, 4.35, 7),
        (-0.35, -3.15, 5),
    ]
    for c_idx, (kx, ky, count) in enumerate(kelp_clusters):
        for k in range(count):
            ox = kx + rng.uniform(-0.34, 0.34)
            oy = ky + rng.uniform(-0.34, 0.34)
            h = rng.uniform(0.75, 1.22)
            w = rng.uniform(0.12, 0.19)
            ang = 0.55 + rng.uniform(-0.4, 0.4)
            _add_kelp_frond(bm_kelp, ox, oy, h, w, ang, seed=c_idx * 17 + k)
    m_kelp = bpy.data.meshes.new("UnderwaterKelp")
    bm_kelp.to_mesh(m_kelp)
    bm_kelp.free()
    m_kelp.materials.append(mats["kelp"])
    _link_obj("Underwater_Kelp", m_kelp, col)

    bm_fish = bmesh.new()
    fish_specs = [
        (-3.55, -3.15, -0.78, 0.28, 0.45),
        (-3.20, -2.95, -0.70, 0.24, 0.52),
        (-3.75, -2.85, -0.84, 0.22, 0.38),
        (-2.95, -3.25, -0.80, 0.25, 0.48),
        (-3.35, -3.45, -0.72, 0.21, 0.42),
        (-2.65, -3.05, -0.68, 0.23, 0.55),
        (1.15, -4.15, -0.68, 0.26, -0.40),
        (1.48, -3.98, -0.74, 0.22, -0.35),
        (1.28, -4.35, -0.64, 0.21, -0.45),
    ]
    for fx, fy, fz, flen, fang in fish_specs:
        res = bmesh.ops.create_icosphere(bm_fish, subdivisions=1, radius=1.0)
        cos_a, sin_a = math.cos(fang), math.sin(fang)
        for v in res["verts"]:
            lx = v.co.x * flen * 0.52
            ly = v.co.y * flen * 0.14
            lz = v.co.z * flen * 0.22
            v.co = Vector((fx + lx * cos_a - ly * sin_a, fy + lx * sin_a + ly * cos_a, fz + lz))
        t0 = Vector((-flen * 0.42, 0.0, 0.0))
        t1 = Vector((-flen * 0.72, 0.0, flen * 0.18))
        t2 = Vector((-flen * 0.72, 0.0, -flen * 0.18))
        tvs = [bm_fish.verts.new((fx + p.x * cos_a - p.y * sin_a, fy + p.x * sin_a + p.y * cos_a, fz + p.z)) for p in (t0, t1, t2)]
        bm_fish.faces.new(tvs)
    for f in bm_fish.faces:
        f.smooth = True
    m_fish = bpy.data.meshes.new("UnderwaterFish")
    bm_fish.to_mesh(m_fish)
    bm_fish.free()
    m_fish.materials.append(mats["fish_silver"])
    _link_obj("Underwater_Fish", m_fish, col)
