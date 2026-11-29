"""Sculpted Volcanic Basalt Seabed, Hydrothermal Vent, Cutaway Deep-Ocean Water Cube & Caustic Godrays.

Refined Round 2:
- Re-choreographed DOME_CENTER = (1.35, 0.65) and VENT_POS = (3.95, -3.75) for clean golden-ratio Hero separation!
- Raised WATER_TOP_Z = 8.05 with crisp jewel-like translucent meniscus rim tracing the undulating top wave boundary.
- Sharper angular terraced volcanic basalt rock shelves (not smooth eggs!).
- Hidden visible_camera / visible_transmission on Vent Point Light (zero blown-out white sphere artifact!).
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

HALF_SIZE = 5.8
BASE_Z = -0.85
WATER_TOP_Z = 8.05
DOME_CENTER = (1.35, 0.65)
VENT_POS = (3.95, -3.75)


def _link_obj(name: str, mesh: bpy.types.Mesh, col: bpy.types.Collection) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _fbm2(x: float, y: float) -> float:
    return (
        0.52 * math.sin(x * 0.42 + 0.4) * math.cos(y * 0.39 - 0.3)
        + 0.28 * math.sin(x * 0.95 - y * 0.72 + 1.2)
        + 0.14 * math.cos(x * 1.85 + y * 1.62 - 0.8)
        + 0.06 * math.sin(x * 3.4 - y * 2.9 + 0.5)
    )


def get_seabed_height(x: float, y: float) -> float:
    """Continuous sculpted volcanic basalt & rippled deep-sand seabed height function."""
    base = 0.24 + 0.042 * y + 0.022 * x + 0.15 * _fbm2(x, y)
    ripple = 0.032 * math.sin((x * 0.78 + y * 0.62) * 3.6 + 0.5 * math.sin(y * 1.4))
    base += ripple

    # 1. Observatory Foundation Basalt Plateau around DOME_CENTER = (1.35, 0.65) -> flat terraced Z ~ 0.56
    d_dome = math.hypot(x - DOME_CENTER[0], y - DOME_CENTER[1])
    if d_dome < 4.1:
        t = max(0.0, min(1.0, (4.1 - d_dome) / 1.45))
        smooth = t * t * (3.0 - 2.0 * t)
        target_h = 0.55 + 0.015 * math.sin(x * 2.1 + y * 1.7)
        base = base * (1.0 - smooth) + target_h * smooth

    # 2. Back-left dramatic volcanic reef ridge framing the submarine & dome
    d_bl = math.hypot((x + 3.95) / 2.2, (y - 4.05) / 2.0)
    if d_bl < 1.35:
        t = max(0.0, 1.0 - d_bl / 1.35)
        base += 1.25 * (t * t * (3.0 - 2.0 * t))

    # 3. Back-right rocky terrace behind dome
    d_br = math.hypot((x - 4.45) / 2.0, (y - 4.10) / 1.9)
    if d_br < 1.25:
        t = max(0.0, 1.0 - d_br / 1.25)
        base += 0.95 * (t * t * (3.0 - 2.0 * t))

    # 4. Front-left stepped reef shelf right beneath the mini-sub's searchlight!
    d_fl = math.hypot((x + 2.65) / 2.4, (y + 3.25) / 1.9)
    if d_fl < 1.30:
        t = max(0.0, 1.0 - d_fl / 1.30)
        base += 0.48 * (t * t * (3.0 - 2.0 * t))

    # 5. Front-right Hydrothermal Vent Volcanic Mound with sunken glowing crater at VENT_POS = (3.95, -3.75)
    d_v = math.hypot(x - VENT_POS[0], y - VENT_POS[1])
    if d_v < 2.20:
        rim = math.exp(-((d_v - 0.85) ** 2) / 0.52) * 0.78
        crater = -math.exp(-(d_v ** 2) / 0.22) * 0.40
        base += rim + crater

    return max(-0.12, min(1.85, base))


def get_wave_height(x: float, y: float) -> float:
    """Gently undulating deep-ocean surface swell canopy at Z ~ 8.05."""
    swell = (
        0.135 * math.sin(x * 0.52 + y * 0.34 + 0.6)
        + 0.085 * math.cos(x * 0.88 - y * 0.68 - 0.4)
        + 0.038 * math.sin(x * 1.75 + y * 1.45 + 1.1)
    )
    return WATER_TOP_Z + swell


def build_seabed_and_plinth(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Build sculpted 11.6m x 11.6m volcanic basalt & deep sand seabed with crisp strata cutaway walls."""
    N = 136
    step = (2.0 * HALF_SIZE) / N
    xs = [-HALF_SIZE + i * step for i in range(N + 1)]
    ys = [-HALF_SIZE + j * step for j in range(N + 1)]

    bm = bmesh.new()
    top_v = [[None] * (N + 1) for _ in range(N + 1)]
    heights = [[0.0] * (N + 1) for _ in range(N + 1)]

    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            h = get_seabed_height(x, y)
            heights[i][j] = h
            top_v[i][j] = bm.verts.new((x, y, h))

    # Material slots: 0=volcanic_basalt, 1=seabed_sand, 2=vent_lava, 3=cutaway_strata, 4=base_trim
    for i in range(N):
        for j in range(N):
            v00, v10, v11, v01 = top_v[i][j], top_v[i + 1][j], top_v[i + 1][j + 1], top_v[i][j + 1]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True

            cx = 0.25 * (v00.co.x + v10.co.x + v11.co.x + v01.co.x)
            cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
            cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)

            dzdx = (heights[i + 1][j] + heights[i + 1][j + 1] - heights[i][j] - heights[i][j + 1]) / (2.0 * step)
            dzdy = (heights[i][j + 1] + heights[i + 1][j + 1] - heights[i][j] - heights[i + 1][j]) / (2.0 * step)
            nz = 1.0 / math.sqrt(1.0 + dzdx * dzdx + dzdy * dzdy)

            d_vent = math.hypot(cx - VENT_POS[0], cy - VENT_POS[1])
            d_dome = math.hypot(cx - DOME_CENTER[0], cy - DOME_CENTER[1])

            if d_vent < 0.76:
                f.material_index = 2  # glowing hydrothermal vent magma fissure!
            elif d_dome < 3.10 or cz > 0.64 or nz < 0.89 or d_vent < 1.90:
                f.material_index = 0  # volcanic basalt rock
            else:
                f.material_index = 1  # rippled deep-ocean sand

    def add_wall(coords_xy: list[tuple[float, float]]) -> None:
        bot_row = [bm.verts.new((x, y, BASE_Z)) for x, y in coords_xy]
        top_row = [bm.verts.new((x, y, get_seabed_height(x, y))) for x, y in coords_xy]
        for k in range(len(coords_xy) - 1):
            f = bm.faces.new((bot_row[k], bot_row[k + 1], top_row[k + 1], top_row[k]))
            f.smooth = False
            f.material_index = 3

    add_wall([(xs[i], -HALF_SIZE) for i in range(N + 1)])
    add_wall([(HALF_SIZE, ys[j]) for j in range(N + 1)])
    add_wall([(xs[i], HALF_SIZE) for i in range(N, -1, -1)])
    add_wall([(-HALF_SIZE, ys[j]) for j in range(N, -1, -1)])

    b0 = bm.verts.new((-HALF_SIZE, -HALF_SIZE, BASE_Z))
    b1 = bm.verts.new((-HALF_SIZE, HALF_SIZE, BASE_Z))
    b2 = bm.verts.new((HALF_SIZE, HALF_SIZE, BASE_Z))
    b3 = bm.verts.new((HALF_SIZE, -HALF_SIZE, BASE_Z))
    fb = bm.faces.new((b0, b1, b2, b3))
    fb.smooth = False
    fb.material_index = 4

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SeabedVolcanicTerrain")
    bm.to_mesh(mesh)
    bm.free()

    for key in ["volcanic_basalt", "seabed_sand", "vent_lava", "cutaway_strata", "base_trim"]:
        mesh.materials.append(mats[key])

    terrain_obj = _link_obj("Seabed_Volcanic_Terrain", mesh, col)

    # Architectural museum plinth bezel beneath BASE_Z
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0)
    for v in bm_p.verts:
        v.co.x *= (2.0 * HALF_SIZE + 0.14)
        v.co.y *= (2.0 * HALF_SIZE + 0.14)
        v.co.z = BASE_Z - 0.22 if v.co.z < 0 else BASE_Z + 0.004
    bmesh.ops.bevel(bm_p, geom=bm_p.edges[:], offset=0.035, segments=2, affect="EDGES")
    m_p = bpy.data.meshes.new("DioramaBasePlinth")
    bm_p.to_mesh(m_p)
    bm_p.free()
    m_p.materials.append(mats["base_trim"])
    _link_obj("Diorama_Base_Plinth", m_p, col)

    return terrain_obj


def _add_basalt_crag(
    bm: bmesh.types.BMesh,
    center: Vector,
    radii: tuple[float, float, float],
    rot_z: float,
    seed: int,
    spire_taper: float = 0.0,
) -> None:
    """Create angular terraced volcanic basalt rock crag (crisp stepped ledges, NOT smooth eggs!)."""
    rng = random.Random(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    verts = res["verts"]
    px, py, pz = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    rx, ry, rz = radii
    for v in verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Stepped volcanic crag ridges + angular facet modulation
        ang = math.atan2(y, x)
        facet = 0.18 * math.cos(ang * 5.0 + px) + 0.11 * math.sin(ang * 8.0 + py)
        terrace = 0.14 * math.sin(z * 7.5 + pz)
        taper = 1.0 - spire_taper * max(0.0, z)
        lx = x * rx * (1.0 + facet + 0.08 * math.sin(z * 4.0 + px)) * taper
        ly = y * ry * (1.0 - facet * 0.65 + 0.08 * math.cos(z * 4.0 + py)) * taper
        lz = z * rz * (1.0 + terrace)
        if lz > rz * 0.55:
            lz = rz * 0.55 + (lz - rz * 0.55) * 0.42  # flat-topped volcanic shelf!
        if lz < -rz * 0.45:
            lz = -rz * 0.45
        wx = center.x + lx * ca - ly * sa
        wy = center.y + lx * sa + ly * ca
        wz = center.z + lz
        v.co = Vector((wx, wy, wz))


def build_basalt_outcrops_and_vent(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build angular volcanic rock shelves, hexagonal basalt columns, and hydrothermal vent chimneys."""
    bm = bmesh.new()

    rocks = [
        # Back-left volcanic reef ridge
        ((-4.2, 4.2), (1.35, 1.05, 1.25), 0.4, 11, 0.25),
        ((-2.8, 4.4), (0.95, 0.85, 0.92), 1.2, 12, 0.22),
        ((-4.7, 2.5), (0.95, 0.80, 0.88), 2.1, 13, 0.28),
        ((-3.7, 2.9), (0.72, 0.65, 0.56), 0.9, 14, 0.16),
        # Back-right volcanic crag behind dome
        ((4.5, 4.2), (1.20, 0.98, 1.22), -0.5, 21, 0.30),
        ((3.4, 4.5), (0.88, 0.75, 0.80), 0.7, 22, 0.22),
        ((4.8, 2.5), (0.80, 0.72, 0.68), 1.8, 23, 0.24),
        # Front-left neon coral reef shelf beneath mini-sub searchlight
        ((-3.5, -3.5), (1.10, 0.88, 0.56), 0.5, 31, 0.16),
        ((-2.0, -4.0), (0.85, 0.70, 0.44), 1.5, 32, 0.16),
        ((-4.5, -2.0), (0.82, 0.66, 0.52), -0.8, 33, 0.20),
        ((-0.6, -4.4), (0.68, 0.55, 0.36), 0.2, 34, 0.14),
        # Front-right rocky framing around hydrothermal vent
        ((2.6, -4.4), (0.76, 0.62, 0.52), 0.6, 41, 0.24),
        ((4.8, -2.2), (0.78, 0.68, 0.60), -1.1, 42, 0.24),
        ((4.7, -4.6), (0.70, 0.62, 0.56), 0.3, 43, 0.25),
    ]
    for (x, y), radii, rz, seed, taper in rocks:
        hz = get_seabed_height(x, y)
        _add_basalt_crag(bm, Vector((x, y, hz + radii[2] * 0.20)), radii, rz, seed, spire_taper=taper)

    # Sculpted hexagonal volcanic basalt columns framing back ridges
    rng = random.Random(77)
    col_spots = [
        (-4.7, 4.6, 1.75), (-4.2, 4.8, 2.15), (-3.8, 4.6, 1.45), (-4.9, 3.8, 1.55),
        (4.8, 4.5, 1.95), (4.3, 4.8, 1.55), (4.9, 3.6, 1.35),
    ]
    for cx, cy, hcol in col_spots:
        gz = get_seabed_height(cx, cy) - 0.25
        rad = rng.uniform(0.24, 0.36)
        mat = Matrix.Translation((cx, cy, gz + hcol * 0.5)) @ Matrix.Rotation(rng.uniform(-0.08, 0.08), 4, "X")
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6,
            radius1=rad * 1.12, radius2=rad * 0.90, depth=hcol, matrix=mat,
        )

    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new("VolcanicBasaltOutcrops")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["volcanic_basalt"])
    _link_obj("Volcanic_Basalt_Outcrops", mesh, col)

    # Hydrothermal Vent Black-Smoker Chimneys & Glowing Magma Core at VENT_POS = (3.95, -3.75)
    bm_v = bmesh.new()
    chimneys = [
        (0.0, 0.0, 1.45, 0.42, 0.16),
        (0.46, 0.26, 1.02, 0.30, 0.12),
        (-0.38, 0.34, 0.88, 0.28, 0.11),
        (0.22, -0.44, 0.76, 0.26, 0.10),
    ]
    vx, vy = VENT_POS
    for dx, dy, h_ch, r_bot, r_top in chimneys:
        cx, cy = vx + dx, vy + dy
        gz = get_seabed_height(cx, cy) - 0.15
        segs = 14
        rings = 9
        ring_verts = []
        for r_idx in range(rings):
            t = r_idx / (rings - 1)
            z = gz + t * h_ch
            rad = (r_bot * (1.0 - t) + r_top * t) * (1.0 + 0.14 * math.sin(t * 14.0 + dx * 5.0))
            row = []
            for s in range(segs):
                ang = 2.0 * math.pi * s / segs
                wob = 1.0 + 0.12 * math.sin(ang * 3.0 + t * 4.0)
                row.append(bm_v.verts.new((cx + math.cos(ang) * rad * wob, cy + math.sin(ang) * rad * wob, z)))
            ring_verts.append(row)
        for r_idx in range(rings - 1):
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm_v.faces.new((ring_verts[r_idx][s], ring_verts[r_idx][sn], ring_verts[r_idx + 1][sn], ring_verts[r_idx + 1][s]))
                f.smooth = True
                f.material_index = 0
        top_row = ring_verts[-1]
        throat_ring = [bm_v.verts.new((v.co.x * 0.55 + cx * 0.45, v.co.y * 0.55 + cy * 0.45, gz + h_ch - 0.12)) for v in top_row]
        for s in range(segs):
            sn = (s + 1) % segs
            f_lip = bm_v.faces.new((top_row[s], top_row[sn], throat_ring[sn], throat_ring[s]))
            f_lip.smooth = True
            f_lip.material_index = 1
        f_core = bm_v.faces.new(throat_ring)
        f_core.material_index = 1

    # Glowing fissure crust at vent base
    res_d = bmesh.ops.create_icosphere(bm_v, subdivisions=2, radius=0.52)
    gz0 = get_seabed_height(vx, vy)
    for v in res_d["verts"]:
        v.co = Vector((vx + v.co.x * 1.15, vy + v.co.y * 1.05, gz0 + v.co.z * 0.18 + 0.04))
    for f in bm_v.faces:
        if f.calc_center_median().z < gz0 + 0.25 and (f.calc_center_median() - Vector((vx, vy, gz0))).xy.length < 0.62:
            f.material_index = 1
            f.smooth = True

    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    m_v = bpy.data.meshes.new("HydrothermalVentChimneys")
    bm_v.to_mesh(m_v)
    bm_v.free()
    m_v.materials.append(mats["volcanic_basalt"])
    m_v.materials.append(mats["vent_lava"])
    _link_obj("Hydrothermal_Vent_Chimneys", m_v, col)

    # Warm orange-amber hydrothermal vent light (INVISIBLE to camera & transmission -> ZERO blown-out white sphere!)
    ldata = bpy.data.lights.new("Hydrothermal_Vent_Light", type="POINT")
    ldata.energy = 380.0
    ldata.color = (1.0, 0.34, 0.05)
    ldata.shadow_soft_size = 0.42
    lobj = bpy.data.objects.new("Hydrothermal_Vent_Light", ldata)
    lobj.location = Vector((vx, vy, get_seabed_height(vx, vy) + 1.10))
    lobj.visible_camera = False
    lobj.visible_glossy = False
    lobj.visible_transmission = False
    col.objects.link(lobj)


def build_ocean_water_cube(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Build watertight crystal-clear cutaway deep-ocean aquarium cube + crisp glowing aqua wave meniscus rim."""
    N = 120
    step = (2.0 * HALF_SIZE) / N
    xs = [-HALF_SIZE + i * step for i in range(N + 1)]
    ys = [-HALF_SIZE + j * step for j in range(N + 1)]

    t_h = [[get_seabed_height(x, y) for y in ys] for x in xs]
    w_h = [[get_wave_height(x, y) for y in ys] for x in xs]

    bm = bmesh.new()
    top_v = [[None] * (N + 1) for _ in range(N + 1)]
    bot_v = [[None] * (N + 1) for _ in range(N + 1)]

    for i in range(N + 1):
        for j in range(N + 1):
            top_v[i][j] = bm.verts.new((xs[i], ys[j], w_h[i][j]))
            if i in (0, N) or j in (0, N):
                zb = t_h[i][j] + 0.002
            else:
                zb = t_h[i][j] - 0.04
            bot_v[i][j] = bm.verts.new((xs[i], ys[j], zb))

    for i in range(N):
        for j in range(N):
            ft = bm.faces.new((top_v[i][j], top_v[i + 1][j], top_v[i + 1][j + 1], top_v[i][j + 1]))
            ft.smooth = True
            ft.material_index = 0

            fb = bm.faces.new((bot_v[i][j], bot_v[i][j + 1], bot_v[i + 1][j + 1], bot_v[i + 1][j]))
            fb.smooth = True
            fb.material_index = 1

    def add_cutwall(pairs):
        for (i0, j0), (i1, j1) in pairs:
            f = bm.faces.new((bot_v[i0][j0], bot_v[i1][j1], top_v[i1][j1], top_v[i0][j0]))
            f.smooth = False
            f.material_index = 1

    add_cutwall([((i, 0), (i + 1, 0)) for i in range(N)])
    add_cutwall([((N, j), (N, j + 1)) for j in range(N)])
    add_cutwall([((i + 1, N), (i, N)) for i in range(N - 1, -1, -1)])
    add_cutwall([((0, j + 1), (0, j)) for j in range(N - 1, -1, -1)])

    mesh = bpy.data.meshes.new("DeepOceanWaterCube")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["water_top"])
    mesh.materials.append(mats["water_cutwall"])
    water_obj = _link_obj("Deep_Ocean_Water_Cube", mesh, col)

    # Crisp luminous translucent meniscus rim tracing the undulating top wave perimeter & 4 vertical cube corners!
    bm_r = bmesh.new()

    def _add_rim_path(pts: list[Vector], rad: float) -> None:
        segs = 8
        rings = []
        for idx, p in enumerate(pts):
            t_vec = (pts[min(len(pts) - 1, idx + 1)] - pts[max(0, idx - 1)]).normalized()
            ref = Vector((0, 0, 1)) if abs(t_vec.z) < 0.85 else Vector((1, 0, 0))
            n = t_vec.cross(ref).normalized()
            b = t_vec.cross(n).normalized()
            rings.append([bm_r.verts.new(p + (n * math.cos(2 * math.pi * s / segs) + b * math.sin(2 * math.pi * s / segs)) * rad) for s in range(segs)])
        for k in range(len(rings) - 1):
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm_r.faces.new((rings[k][s], rings[k][sn], rings[k + 1][sn], rings[k + 1][s]))
                f.smooth = True

    # 4 wavy top meniscus edges (keep vertical front corners free of bright bars so badge & vent are 100% unobstructed!)
    _add_rim_path([Vector((xs[i], -HALF_SIZE, w_h[i][0])) for i in range(0, N + 1, 2)], 0.022)
    _add_rim_path([Vector((HALF_SIZE, ys[j], w_h[N][j])) for j in range(0, N + 1, 2)], 0.022)
    _add_rim_path([Vector((xs[i], HALF_SIZE, w_h[i][N])) for i in range(N, -1, -2)], 0.022)
    _add_rim_path([Vector((-HALF_SIZE, ys[j], w_h[0][j])) for j in range(N, -1, -2)], 0.022)

    m_r = bpy.data.meshes.new("OceanMeniscusRim")
    bm_r.to_mesh(m_r)
    bm_r.free()
    m_r.materials.append(mats["water_edge_rim"])
    rim_obj = _link_obj("Ocean_Meniscus_Rim", m_r, col)
    rim_obj.visible_shadow = False

    return water_obj


def build_caustic_godrays(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Add 3 ultra-delicate cool aqua-cyan sun-dappled caustic light shafts descending from the wave surface."""
    ray_specs = [
        (Vector((-3.6, 2.8, 7.85)), Vector((-4.3, 2.1, 2.4)), 0.36, 1.25),
        (Vector((3.7, 2.8, 7.85)), Vector((3.0, 2.0, 2.6)), 0.34, 1.15),
        (Vector((-1.1, -3.7, 7.85)), Vector((-1.9, -4.3, 2.3)), 0.30, 0.98),
    ]
    for idx, (p_top, p_bot, r_top, r_bot) in enumerate(ray_specs):
        vec = p_bot - p_top
        length = vec.length
        bm = bmesh.new()
        segs = 28
        rings = 8
        rows = []
        for k in range(rings):
            t = k / (rings - 1)
            z = t * length
            rad = r_top * (1.0 - t) + r_bot * t
            rows.append([bm.verts.new((math.cos(2 * math.pi * s / segs) * rad, math.sin(2 * math.pi * s / segs) * rad, z)) for s in range(segs)])
        for k in range(rings - 1):
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((rows[k][s], rows[k][sn], rows[k + 1][sn], rows[k + 1][s]))
                f.smooth = True
        mesh = bpy.data.meshes.new(f"CausticGodray_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mats["caustic_godray"])
        obj = _link_obj(f"Caustic_Godray_{idx}", mesh, col)
        obj.location = p_top
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
        obj.visible_shadow = False
