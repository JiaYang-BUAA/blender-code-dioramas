"""Horizontal Mediterranean Cove, Golden Sandy Beach & Coastal Promenade inside Lower Suitcase Basin.

Builds:
- Sculpted continuous underwater seabed (with submerged pebbles & rocks) + curved golden sandy beach
- Separate named animation-ready objects:
  - `Mediterranean_Sea_Water` (luminous crystal turquoise-to-cobalt water volume nested cleanly in basin)
  - `Moored_Fishing_Boat` (classic white-and-cobalt wooden Mediterranean gozzo + oars + lifebuoy)
  - `Beach_Umbrellas` (scalloped pastel coral/aqua/ochre striped beach umbrellas)
  - `Vintage_Camper_Van` (rounded mint-and-cream 1960s camper van with roof rack, surfboard & headlights)
  - `Lemon_Trees_Foliage` (lush glossy foliage canopies + bright yellow Amalfi lemons)
- Plus weathered timber jetty pier with mooring rope & brass pier lantern, wooden sun loungers & beach towels,
  curved pale-limestone coastal promenade with arched stone balustrade & globe lamps, sunflower-yellow Italian
  scooter, coastal Gelato & Espresso kiosk with crisp PIL signboard 'GELATO · 柠檬海岸', bistro tables & terracotta pots!
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

from suitcase_shell import INNER_HALF_W, INNER_HALF_D, INNER_FLOOR_Z, BASE_Z1

WATER_Z = 1.46
PROM_Z = 2.02


def shore_x(y: float) -> float:
    """X coordinate of the curved sandy Mediterranean shoreline at world Y."""
    return 0.62 - 0.54 * (y + INNER_HALF_D) - 0.13 * (max(0.0, y + 0.35) ** 2)


def prom_x(y: float) -> float:
    """X coordinate of the curved pale-limestone promenade seawall edge at world Y."""
    return 1.88 - 0.16 * (y + INNER_HALF_D) - 0.045 * (max(0.0, y) ** 2)


def beach_height(x: float, y: float) -> float:
    """Analytic seabed & beach surface Z height inside the lower suitcase basin."""
    sx = shore_x(y)
    px = prom_x(y)
    if x < sx:
        # Smooth slope downward into deep luminous turquoise-cobalt cove
        dist = sx - x
        depth = 1.02 * (1.0 - math.exp(-dist * 0.44))
        # Subtle organic underwater sandbars
        ripple = 0.025 * math.sin(x * 1.9 + y * 1.1) * min(1.0, dist * 0.6)
        z = WATER_Z - depth + ripple
        return max(INNER_FLOOR_Z + 0.14, z)
    else:
        # Warm golden sandy beach rising smoothly to meet promenade retaining wall
        span = max(0.35, px - sx)
        t = min(1.15, (x - sx) / span)
        dune = 0.02 * math.sin(y * 1.4 + x * 0.9)
        return WATER_Z + 0.28 * (t ** 0.85) + dune


def _finish_obj(
    name: str,
    bm: bmesh.types.BMesh,
    col: bpy.types.Collection,
    mats: bpy.types.Material | list[bpy.types.Material],
    smooth: bool = True,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    if isinstance(mats, list):
        for m in mats:
            obj.data.materials.append(m)
    else:
        obj.data.materials.append(mats)
    col.objects.link(obj)
    return obj


def _add_box(bm: bmesh.types.BMesh, center: Vector, size: tuple[float, float, float], rot_mat: Matrix | None = None, mat_idx: int = 0, bevel_w: float = 0.0) -> None:
    sx, sy, sz = size
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=verts)
    if bevel_w > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        ret_b = bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
        seen = set(ret_b["verts"])
        stack = list(ret_b["verts"])
        while stack:
            c = stack.pop()
            for e in c.link_edges:
                ov = e.other_vert(c)
                if ov not in seen:
                    seen.add(ov)
                    stack.append(ov)
        verts = list(seen)
    if rot_mat is not None:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot_mat.to_3x3(), verts=verts)
    bmesh.ops.translate(bm, vec=center, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_idx


def _add_cyl(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float | None = None, segs: int = 12, mat_idx: int = 0) -> None:
    if r1 is None:
        r1 = r0
    vec = p1 - p0
    length = vec.length
    if length < 1e-5:
        return
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length)
    verts = ret["verts"]
    rot_q = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot_q.to_matrix(), verts=verts)
    bmesh.ops.translate(bm, vec=(p0 + p1) * 0.5, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_idx


def _add_sphere(bm: bmesh.types.BMesh, center: Vector, radii: tuple[float, float, float], sub: int = 2, rot_mat: Matrix | None = None, mat_idx: int = 0) -> None:
    ret = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=radii, verts=verts)
    if rot_mat is not None:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot_mat.to_3x3(), verts=verts)
    bmesh.ops.translate(bm, vec=center, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_idx


def _build_seabed_and_beach(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """High-resolution sculpted underwater seabed + golden sandy beach + submerged cove rocks + lacy shoreline foam."""
    bm = bmesh.new()
    nx, ny = 68, 48
    x0, x1 = -INNER_HALF_W + 0.02, INNER_HALF_W - 0.02
    y0, y1 = -INNER_HALF_D + 0.02, INNER_HALF_D - 0.02

    grid = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * (j / ny)
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * (i / nx)
            z = beach_height(x, y)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))

    # Skirt down to INNER_FLOOR_Z so there is zero light leak around perimeter
    bot_f = [bm.verts.new((grid[0][i].co.x, grid[0][i].co.y, INNER_FLOOR_Z)) for i in range(nx + 1)]
    bot_b = [bm.verts.new((grid[ny][i].co.x, grid[ny][i].co.y, INNER_FLOOR_Z)) for i in range(nx + 1)]
    bot_l = [bm.verts.new((grid[j][0].co.x, grid[j][0].co.y, INNER_FLOOR_Z)) for j in range(ny + 1)]
    bot_r = [bm.verts.new((grid[j][nx].co.x, grid[j][nx].co.y, INNER_FLOOR_Z)) for j in range(ny + 1)]
    for i in range(nx):
        bm.faces.new((bot_f[i], bot_f[i + 1], grid[0][i + 1], grid[0][i]))
        bm.faces.new((grid[ny][i], grid[ny][i + 1], bot_b[i + 1], bot_b[i]))
    for j in range(ny):
        bm.faces.new((grid[j][0], grid[j + 1][0], bot_l[j + 1], bot_l[j]))
        bm.faces.new((bot_r[j], bot_r[j + 1], grid[j + 1][nx], grid[j][nx]))

    _finish_obj("Cove_Seabed_And_Beach", bm, col, mats["beach_sand"], smooth=True)

    # Craggy faceted Mediterranean limestone underwater & shoreline rocks!
    rng = random.Random(2026)
    bm_rocks = bmesh.new()
    rock_spots = [
        (-4.55, -2.40, 0.52), (-4.20, -1.80, 0.40), (-4.65, +0.20, 0.58),
        (-4.35, +0.95, 0.54), (-3.85, +1.25, 0.62), (-3.15, +1.55, 0.48),
        (-2.45, +0.65, 0.32), (-1.45, -2.55, 0.28), (-0.45, -2.75, 0.22),
        (-3.60, -2.65, 0.36), (-2.15, -2.10, 0.26), (-1.30, +0.85, 0.34),
        (-4.60, -0.75, 0.44), (-0.95, -0.80, 0.20), (-1.85, +1.20, 0.42),
    ]
    for rx, ry, rsz in rock_spots:
        rz = beach_height(rx, ry) + rsz * 0.20
        ret = bmesh.ops.create_icosphere(bm_rocks, subdivisions=2, radius=rsz)
        for v in ret["verts"]:
            # Angular limestone strata displacement
            n = 0.72 + 0.44 * rng.random()
            strata = 1.0 + 0.14 * math.sin(v.co.z * 9.0)
            v.co.x *= n * strata * rng.uniform(0.88, 1.32)
            v.co.y *= n * strata * rng.uniform(0.84, 1.24)
            v.co.z *= n * rng.uniform(0.42, 0.68)
        bmesh.ops.translate(bm_rocks, vec=(rx, ry, rz), verts=ret["verts"])
    _finish_obj("Cove_Underwater_Rocks", bm_rocks, col, mats["cliff_rock"], smooth=False)

    # Delicate lacy white seafoam ribbon lapping softly along the curved shoreline!
    bm_foam = bmesh.new()
    n_f = 54
    y_f0, y_f1 = -INNER_HALF_D + 0.08, +2.35
    r_in, r_out = [], []
    for k in range(n_f + 1):
        y = y_f0 + (y_f1 - y_f0) * (k / n_f)
        sx = shore_x(y)
        if sx < -INNER_HALF_W + 0.20:
            continue
        wave = 0.055 * math.sin(y * 3.8) + 0.025 * math.cos(y * 8.2)
        r_in.append(bm_foam.verts.new((sx - 0.14 + wave, y, WATER_Z + 0.008)))
        r_out.append(bm_foam.verts.new((sx + 0.09 + wave * 0.6, y, WATER_Z + 0.015)))
    for k in range(len(r_in) - 1):
        bm_foam.faces.new((r_in[k], r_out[k], r_out[k + 1], r_in[k + 1]))
    _finish_obj("Cove_Shoreline_Foam", bm_foam, col, mats["seafoam"], smooth=True)


def _build_water_volume(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Separate animation-ready `Mediterranean_Sea_Water` closed volume nested cleanly inside lower suitcase."""
    bm = bmesh.new()
    nx, ny = 52, 42
    x0 = -INNER_HALF_W + 0.03
    y0, y1 = -INNER_HALF_D + 0.03, INNER_HALF_D - 0.03

    # Top undulating water sheet spans from left basin wall x0 to shore_x(y) + 0.55 (tucked cleanly under beach sand!)
    top_grid = []
    bot_grid = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * (j / ny)
        x_end = min(INNER_HALF_W - 0.15, max(x0 + 0.45, shore_x(y) + 0.65))
        trow, brow = [], []
        for i in range(nx + 1):
            u = i / nx
            x = x0 + (x_end - x0) * u
            # Delicate gentle Mediterranean swell ripples
            z_rip = 0.016 * math.sin(x * 2.4 + y * 1.5) + 0.009 * math.cos(x * 5.2 - y * 3.1)
            # Dampen ripple right at shoreline
            z_rip *= (1.0 - 0.7 * (u ** 3))
            trow.append(bm.verts.new((x, y, WATER_Z + z_rip)))
            brow.append(bm.verts.new((x, y, INNER_FLOOR_Z + 0.02)))
        top_grid.append(trow)
        bot_grid.append(brow)

    for j in range(ny):
        for i in range(nx):
            bm.faces.new((top_grid[j][i], top_grid[j][i + 1], top_grid[j + 1][i + 1], top_grid[j + 1][i]))
            bm.faces.new((bot_grid[j][i], bot_grid[j + 1][i], bot_grid[j + 1][i + 1], bot_grid[j][i + 1]))

    # Close 4 perimeter walls so Cycles Volume Absorption evaluates as a clean manifold volume!
    for i in range(nx):
        bm.faces.new((bot_grid[0][i], bot_grid[0][i + 1], top_grid[0][i + 1], top_grid[0][i]))
        bm.faces.new((top_grid[ny][i], top_grid[ny][i + 1], bot_grid[ny][i + 1], bot_grid[ny][i]))
    for j in range(ny):
        bm.faces.new((top_grid[j][0], top_grid[j + 1][0], bot_grid[j + 1][0], bot_grid[j][0]))
        bm.faces.new((bot_grid[j][nx], bot_grid[j + 1][nx], top_grid[j + 1][nx], top_grid[j][nx]))

    _finish_obj("Mediterranean_Sea_Water", bm, col, mats["water"], smooth=True)


def _build_jetty_and_fishing_boat(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Weathered timber jetty pier + mooring rope + pier lantern, and separate `Moored_Fishing_Boat`."""
    # 1. Weathered Timber Jetty Pier extending from rocky left bank into turquoise cove
    p_start = Vector((-3.75, +0.98, WATER_Z + 0.28))
    p_end = Vector((-2.15, -0.32, WATER_Z + 0.28))
    axis = (p_end - p_start)
    length = axis.length
    fwd = axis.normalized()
    side = Vector((-fwd.y, fwd.x, 0.0)).normalized()
    yaw = math.atan2(fwd.y, fwd.x)
    rot_j = Matrix.Rotation(yaw, 4, "Z")

    bm_jet = bmesh.new()
    # mat 0: wood_weathered, mat 1: rope, mat 2: brass_aged, mat 3: bulb_glow
    width = 0.72
    # Two longitudinal stringer beams
    for s_off in (-width * 0.36, +width * 0.36):
        mid = (p_start + p_end) * 0.5 + side * s_off + Vector((0, 0, -0.055))
        _add_box(bm_jet, mid, (length, 0.08, 0.09), rot_mat=rot_j, mat_idx=0)

    # Individual weathered deck planks with subtle organic gaps
    n_planks = 15
    for k in range(n_planks):
        t = (k + 0.5) / n_planks
        pc = p_start.lerp(p_end, t) + Vector((0, 0, 0.015 * ((k % 3) - 1) * 0.25))
        _add_box(bm_jet, pc, (length / n_planks - 0.022, width, 0.045), rot_mat=rot_j, mat_idx=0, bevel_w=0.006)

    # Timber pilings driven solidly into seabed + mooring bollards rising above deck!
    for t in (0.14, 0.50, 0.88):
        for s_off in (-width * 0.44, +width * 0.44):
            base_xy = p_start.lerp(p_end, t) + side * s_off
            z_bot = INNER_FLOOR_Z + 0.06
            z_top = p_start.z + (0.28 if t > 0.7 else 0.14)
            _add_cyl(bm_jet, Vector((base_xy.x, base_xy.y, z_bot)), Vector((base_xy.x, base_xy.y, z_top)), 0.068, 0.062, segs=10, mat_idx=0)
            if t > 0.7:
                # Rope wrap around end bollard
                for rz in (0.08, 0.13, 0.18):
                    _add_cyl(bm_jet, Vector((base_xy.x, base_xy.y, p_start.z + rz)), Vector((base_xy.x, base_xy.y, p_start.z + rz + 0.032)), 0.082, 0.082, segs=12, mat_idx=1)

    # Warm brass lantern post at pier tip
    lan_xy = p_end + side * (width * 0.44)
    _add_cyl(bm_jet, Vector((lan_xy.x, lan_xy.y, p_start.z)), Vector((lan_xy.x, lan_xy.y, p_start.z + 0.72)), 0.032, 0.026, segs=10, mat_idx=2)
    _add_cyl(bm_jet, Vector((lan_xy.x, lan_xy.y, p_start.z + 0.72)), Vector((lan_xy.x, lan_xy.y, p_start.z + 0.90)), 0.068, 0.078, segs=8, mat_idx=3)
    _add_cyl(bm_jet, Vector((lan_xy.x, lan_xy.y, p_start.z + 0.90)), Vector((lan_xy.x, lan_xy.y, p_start.z + 1.00)), 0.11, 0.02, segs=8, mat_idx=2)

    # Slack catenary mooring rope connecting pier end bollard to moored fishing boat bow!
    bollard_pos = p_end - side * (width * 0.44) + Vector((0, 0, 0.16))
    boat_center = Vector((-3.08, -1.56, WATER_Z + 0.02))
    boat_yaw = math.radians(24.0)
    boat_rot = Matrix.Rotation(boat_yaw, 4, "Z")
    boat_bow_world = boat_center + (boat_rot @ Vector((0.84, 0.0, 0.24)))

    n_rp = 16
    prev_p = bollard_pos
    for k in range(1, n_rp + 1):
        t = k / n_rp
        cur_p = bollard_pos.lerp(boat_bow_world, t) - Vector((0, 0, 0.16 * math.sin(math.pi * t)))
        _add_cyl(bm_jet, prev_p, cur_p, 0.018, 0.018, segs=6, mat_idx=1)
        prev_p = cur_p

    _finish_obj("Timber_Jetty_Pier", bm_jet, col, [mats["wood_weathered"], mats["rope"], mats["brass_aged"], mats["bulb_glow"]], smooth=True)

    # 2. Separate Animation-Ready `Moored_Fishing_Boat` (classic white-and-cobalt wooden Mediterranean gozzo!)
    bm_boat = bmesh.new()
    # mat 0: boat_white, mat 1: boat_cobalt, mat 2: wood_teak, mat 3: umb_coral (lifebuoy), mat 4: umb_cream
    # Sculpt double-ended curved hull via longitudinal loft stations!
    n_st = 14
    n_prof = 11
    half_len = 0.96
    max_beam = 0.41
    hull_rings = []
    inner_rings = []
    for i in range(n_st + 1):
        u = -1.0 + 2.0 * (i / n_st)  # -1 stern, +1 bow
        x = u * half_len
        # Classic pointed gozzo beam profile
        beam = max_beam * (max(0.02, 1.0 - (u * u) ** 1.15) ** 0.58)
        sheer = 0.24 + 0.10 * (u * u)  # graceful upturned bow & stern sheer!
        keel_z = -0.16 + 0.14 * (abs(u) ** 2.2)

        o_ring, i_ring = [], []
        for j in range(n_prof):
            v = -1.0 + 2.0 * (j / (n_prof - 1))  # -1 port gunwale, 0 keel, +1 starboard gunwale
            ang = v * (math.pi * 0.5)
            y = math.sin(ang) * beam
            z = keel_z + (sheer - keel_z) * (1.0 - math.cos(ang) ** 0.72)
            o_ring.append(bm_boat.verts.new((x, y, z)))
            # Inner hollow hull shell
            y_in = y * 0.86
            z_in = z + 0.035 if abs(v) < 0.85 else z - 0.01
            i_ring.append(bm_boat.verts.new((x * 0.94, y_in, z_in)))
        hull_rings.append(o_ring)
        inner_rings.append(i_ring)

    for i in range(n_st):
        for j in range(n_prof - 1):
            # Outer hull: cobalt blue gunwale upper stripe (j == 0 or j == n_prof - 2), crisp white lower hull!
            m_idx = 1 if (j == 0 or j == n_prof - 2) else 0
            f = bm_boat.faces.new((hull_rings[i][j], hull_rings[i + 1][j], hull_rings[i + 1][j + 1], hull_rings[i][j + 1]))
            f.material_index = m_idx
            # Inner hull: warm varnished wood
            fi = bm_boat.faces.new((inner_rings[i][j], inner_rings[i][j + 1], inner_rings[i + 1][j + 1], inner_rings[i + 1][j]))
            fi.material_index = 2
        # Gunwale cap rim (port & starboard)
        for edge_j in (0, n_prof - 1):
            fg = bm_boat.faces.new((hull_rings[i][edge_j], inner_rings[i][edge_j], inner_rings[i + 1][edge_j], hull_rings[i + 1][edge_j]))
            fg.material_index = 2

    # Teak thwarts (cross-benches), foredeck & floorboards
    _add_box(bm_boat, Vector((0.0, 0.0, 0.14)), (0.24, 0.70, 0.045), mat_idx=2, bevel_w=0.008)
    _add_box(bm_boat, Vector((-0.44, 0.0, 0.16)), (0.22, 0.56, 0.045), mat_idx=2, bevel_w=0.008)
    _add_box(bm_boat, Vector((+0.54, 0.0, 0.19)), (0.44, 0.44, 0.05), mat_idx=2, bevel_w=0.01)
    _add_box(bm_boat, Vector((0.0, 0.0, -0.02)), (1.15, 0.44, 0.03), mat_idx=2)

    # Twin wooden oars resting neatly along the thwarts
    for oy in (-0.18, +0.18):
        _add_cyl(bm_boat, Vector((-0.58, oy, 0.21)), Vector((0.46, oy * 0.72, 0.22)), 0.018, 0.016, segs=8, mat_idx=2)
        _add_box(bm_boat, Vector((-0.68, oy, 0.21)), (0.30, 0.085, 0.016), mat_idx=1, bevel_w=0.004)

    # Red-and-white lifebuoy ring hung on starboard gunwale
    buoy_c = Vector((-0.12, -0.37, 0.22))
    n_b = 14
    r_maj, r_min = 0.11, 0.032
    for k in range(n_b):
        a0 = 2 * math.pi * k / n_b
        a1 = 2 * math.pi * (k + 1) / n_b
        p0 = buoy_c + Vector((math.cos(a0) * r_maj, 0.0, math.sin(a0) * r_maj))
        p1 = buoy_c + Vector((math.cos(a1) * r_maj, 0.0, math.sin(a1) * r_maj))
        _add_cyl(bm_boat, p0, p1, r_min, r_min, segs=8, mat_idx=(3 if (k % 3 == 0) else 4))

    # Transform boat to world cove position
    bmesh.ops.rotate(bm_boat, cent=(0, 0, 0), matrix=boat_rot.to_3x3(), verts=bm_boat.verts)
    bmesh.ops.translate(bm_boat, vec=boat_center, verts=bm_boat.verts)

    _finish_obj("Moored_Fishing_Boat", bm_boat, col, [mats["boat_white"], mats["boat_cobalt"], mats["wood_teak"], mats["umb_coral"], mats["umb_cream"]], smooth=True)


def _build_beach_umbrellas_and_loungers(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Separate `Beach_Umbrellas` (pastel striped scalloped canopies) + wooden sun loungers & towels on golden sand."""
    umbrella_specs = [
        # (x, y, radius, height, tilt_x_deg, tilt_y_deg, color_mat_idx)
        # mat 0: wood_teak, mat 1: umb_cream, mat 2: umb_coral, mat 3: umb_aqua, mat 4: umb_ochre, mat 5: brass_polished
        (0.95, -2.25, 0.62, 1.05,  6.0, -5.0, 2),
        (0.42, -1.05, 0.66, 1.08, -5.0,  7.0, 3),
        (0.88, +0.18, 0.60, 1.04,  8.0,  4.0, 4),
        (-0.35, +0.72, 0.58, 1.02, -7.0, -6.0, 2),
        (-1.25, +1.18, 0.56, 1.00,  5.0,  6.0, 3),
    ]

    bm_umb = bmesh.new()
    bm_loung = bmesh.new()

    for ux, uy, rad, h, tx, ty, col_idx in umbrella_specs:
        gz = beach_height(ux, uy)
        rot_u = Matrix.Rotation(math.radians(tx), 4, "X") @ Matrix.Rotation(math.radians(ty), 4, "Y")
        base_p = Vector((ux, uy, gz - 0.08))
        top_p = base_p + (rot_u @ Vector((0, 0, h)))

        # Slender teak wooden pole + brass finial tip
        _add_cyl(bm_umb, base_p, top_p, 0.024, 0.022, segs=10, mat_idx=0)
        _add_cyl(bm_umb, top_p, top_p + (rot_u @ Vector((0, 0, 0.10))), 0.032, 0.008, segs=10, mat_idx=5)

        # 12-gore alternating striped scalloped octagonal canopy!
        n_g = 12
        apex = bm_umb.verts.new(top_p + (rot_u @ Vector((0, 0, 0.02))))
        mid_ring = []
        rim_ring = []
        val_ring = []
        for k in range(n_g):
            a = 2.0 * math.pi * k / n_g
            ca, sa = math.cos(a), math.sin(a)
            p_m = top_p + (rot_u @ Vector((ca * rad * 0.58, sa * rad * 0.58, -0.09)))
            p_r = top_p + (rot_u @ Vector((ca * rad, sa * rad, -0.24)))
            p_v = top_p + (rot_u @ Vector((ca * rad * 1.01, sa * rad * 1.01, -0.33)))
            mid_ring.append(bm_umb.verts.new(p_m))
            rim_ring.append(bm_umb.verts.new(p_r))
            val_ring.append(bm_umb.verts.new(p_v))
        for k in range(n_g):
            kn = (k + 1) % n_g
            m_i = col_idx if (k % 2 == 0) else 1
            f1 = bm_umb.faces.new((apex, mid_ring[k], mid_ring[kn]))
            f1.material_index = m_i
            f2 = bm_umb.faces.new((mid_ring[k], rim_ring[k], rim_ring[kn], mid_ring[kn]))
            f2.material_index = m_i
            f3 = bm_umb.faces.new((rim_ring[k], val_ring[k], val_ring[kn], rim_ring[kn]))
            f3.material_index = m_i

        # Paired wooden sun lounger & colorful beach towel tucked next to each umbrella!
        lx, ly = ux - 0.36, uy - 0.28
        if lx > shore_x(ly) + 0.14 and lx < prom_x(ly) - 0.20:
            lz = beach_height(lx, ly)
            l_yaw = math.atan2(-uy, -ux - 1.5) + math.radians(15)
            l_rot = Matrix.Rotation(l_yaw, 4, "Z")
            # Frame + backrest + striped beach towel (mat 0: wood_teak, mat 1: umb_cream, mat 2..4: color)
            _add_box(bm_loung, Vector((lx, ly, lz + 0.10)), (0.64, 0.28, 0.038), rot_mat=l_rot, mat_idx=0, bevel_w=0.005)
            back_c = Vector((lx, ly, lz + 0.18)) + (l_rot @ Vector((0.26, 0.0, 0.04)))
            back_rot = l_rot @ Matrix.Rotation(math.radians(-32), 4, "Y")
            _add_box(bm_loung, back_c, (0.28, 0.26, 0.035), rot_mat=back_rot, mat_idx=0)
            # Soft padded cushion/towel
            _add_box(bm_loung, Vector((lx, ly, lz + 0.128)), (0.58, 0.24, 0.025), rot_mat=l_rot, mat_idx=col_idx, bevel_w=0.006)
            # 4 legs
            for dx in (-0.24, 0.24):
                for dy in (-0.11, 0.11):
                    lp = Vector((lx, ly, lz + 0.04)) + (l_rot @ Vector((dx, dy, 0)))
                    _add_box(bm_loung, lp, (0.03, 0.03, 0.12), rot_mat=l_rot, mat_idx=0)

    _finish_obj(
        "Beach_Umbrellas",
        bm_umb,
        col,
        [mats["wood_teak"], mats["umb_cream"], mats["umb_coral"], mats["umb_aqua"], mats["umb_ochre"], mats["brass_polished"]],
        smooth=False,
    )
    _finish_obj(
        "Beach_Sun_Loungers",
        bm_loung,
        col,
        [mats["wood_teak"], mats["umb_cream"], mats["umb_coral"], mats["umb_aqua"], mats["umb_ochre"]],
        smooth=True,
    )


def _build_coastal_promenade(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Curved pale-limestone coastal promenade road, arched stone sea-wall, classic stone balustrade & globe lamps!"""
    bm = bmesh.new()
    # mat 0: limestone_pale, mat 1: whitewash, mat 2: terracotta_pot (cobble accent border), mat 3: wrought_iron, mat 4: bulb_glow
    n_y = 32
    y0, y1 = -INNER_HALF_D + 0.03, INNER_HALF_D - 0.04
    x_right = INNER_HALF_W - 0.03

    top_l, top_r, bot_l, bot_r = [], [], [], []
    for k in range(n_y + 1):
        y = y0 + (y1 - y0) * (k / n_y)
        xl = prom_x(y)
        top_l.append(bm.verts.new((xl, y, PROM_Z)))
        top_r.append(bm.verts.new((x_right, y, PROM_Z)))
        bot_l.append(bm.verts.new((xl - 0.08, y, INNER_FLOOR_Z + 0.05)))
        bot_r.append(bm.verts.new((x_right, y, INNER_FLOOR_Z + 0.05)))

    for k in range(n_y):
        # Promenade paved roadway top
        f_top = bm.faces.new((top_l[k], top_r[k], top_r[k + 1], top_l[k + 1]))
        f_top.material_index = 0
        # Seaward limestone retaining wall
        f_sea = bm.faces.new((bot_l[k], top_l[k], top_l[k + 1], bot_l[k + 1]))
        f_sea.material_index = 0
        # Right outer wall tucked inside suitcase rim
        f_out = bm.faces.new((top_r[k], bot_r[k], bot_r[k + 1], top_r[k + 1]))
        f_out.material_index = 0

    # Front & rear end caps
    bm.faces.new((bot_l[0], bot_r[0], top_r[0], top_l[0])).material_index = 0
    bm.faces.new((top_l[-1], top_r[-1], bot_r[-1], bot_l[-1])).material_index = 0

    # Raised pale-limestone curb + sculpted balustrade railing along seaward curve!
    # Stop balustrade briefly around y in [0.95..1.65] for the whitewashed beach-access stairs!
    n_bal = 34
    for k in range(n_bal):
        t0 = k / n_bal
        t1 = (k + 1) / n_bal
        ya = y0 + 0.14 + (y1 - y0 - 0.85) * t0
        yb = y0 + 0.14 + (y1 - y0 - 0.85) * t1
        ym = 0.5 * (ya + yb)
        if 1.05 < ym < 1.72:
            continue  # Open stair landing to beach & cliff staircase!
        xa, xb = prom_x(ya) + 0.10, prom_x(yb) + 0.10
        pa = Vector((xa, ya, PROM_Z))
        pb = Vector((xb, yb, PROM_Z))
        seg = pb - pa
        yaw = math.atan2(seg.y, seg.x)
        rot_s = Matrix.Rotation(yaw, 4, "Z")
        mid = (pa + pb) * 0.5

        # Lower plinth curb & sculpted top coping rail
        _add_box(bm, mid + Vector((0, 0, 0.055)), (seg.length + 0.02, 0.17, 0.11), rot_mat=rot_s, mat_idx=1, bevel_w=0.01)
        _add_box(bm, mid + Vector((0, 0, 0.42)), (seg.length + 0.02, 0.18, 0.07), rot_mat=rot_s, mat_idx=1, bevel_w=0.012)

        # Classic Italian stone baluster spindle (or miniature stone pier every 6th segment!)
        if k % 6 == 0:
            _add_box(bm, mid + Vector((0, 0, 0.25)), (0.20, 0.21, 0.50), rot_mat=rot_s, mat_idx=1, bevel_w=0.015)
            # Decorative warm brass/iron coastal globe streetlamps positioned cleanly clear of camper van face!
            if k in (12, 24):
                _add_cyl(bm, mid + Vector((0, 0, 0.50)), mid + Vector((0, 0, 1.30)), 0.030, 0.022, segs=10, mat_idx=3)
                _add_sphere(bm, mid + Vector((0, 0, 1.36)), (0.085, 0.085, 0.095), sub=2, mat_idx=4)
                _add_cyl(bm, mid + Vector((0, 0, 1.44)), mid + Vector((0, 0, 1.52)), 0.115, 0.02, segs=10, mat_idx=3)
        else:
            # Turned stone baluster
            _add_cyl(bm, mid + Vector((0, 0, 0.10)), mid + Vector((0, 0, 0.24)), 0.038, 0.055, segs=10, mat_idx=1)
            _add_cyl(bm, mid + Vector((0, 0, 0.24)), mid + Vector((0, 0, 0.39)), 0.055, 0.034, segs=10, mat_idx=1)

    # Charming miniature whitewashed beach steps descending from promenade gap (y ~ 1.35) straight onto golden sand!
    for s in range(5):
        sx = prom_x(1.36) - 0.14 * s - 0.05
        sz = PROM_Z - 0.075 * (s + 1)
        _add_box(bm, Vector((sx, 1.36, sz)), (0.18, 0.62, 0.09), mat_idx=1, bevel_w=0.008)

    # Low stone perimeter curb right along right suitcase edge (prevents road from feeling abrupt)
    for k in range(n_y):
        ya = y0 + (y1 - y0) * (k / n_y)
        yb = y0 + (y1 - y0) * ((k + 1) / n_y)
        _add_box(bm, Vector((x_right - 0.09, 0.5 * (ya + yb), PROM_Z + 0.05)), (0.14, (yb - ya) + 0.01, 0.10), mat_idx=2)

    _finish_obj(
        "Coastal_Promenade_Balustrade",
        bm,
        col,
        [mats["limestone_pale"], mats["whitewash"], mats["terracotta_pot"], mats["wrought_iron"], mats["bulb_glow"]],
        smooth=True,
    )


def _build_vintage_camper_van(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Separate animation-ready `Vintage_Camper_Van`: iconic mint-and-cream 1960s retro camper with roof rack & surfboard!"""
    bm = bmesh.new()
    # mat 0: camper_mint, mat 1: camper_cream, mat 2: glass_clear, mat 3: chrome, mat 4: rubber,
    # mat 5: headlight_glow, mat 6: wood_teak, mat 7: umb_coral (surfboard stripe)

    # Build in local space: +X = forward (nose), +Y = left, +Z = up; wheels touch Z = 0.0!
    wheel_r = 0.175
    body_z0 = 0.16

    # 1. Lower Mint-Green Sculpted Body Shell (rounded retro VW-T1 silhouette)
    _add_box(bm, Vector((0.0, 0.0, body_z0 + 0.24)), (1.92, 0.86, 0.46), mat_idx=0, bevel_w=0.08)
    # 2. Upper Cream Greenhouse Cabin (slightly tapered inward for iconic split-window charm!)
    _add_box(bm, Vector((-0.04, 0.0, body_z0 + 0.60)), (1.80, 0.80, 0.34), mat_idx=1, bevel_w=0.09)
    # Roof crown slightly domed
    _add_box(bm, Vector((-0.05, 0.0, body_z0 + 0.77)), (1.68, 0.72, 0.09), mat_idx=1, bevel_w=0.04)

    # Crisp Chrome Beltline Trim wrapping around body seam
    _add_box(bm, Vector((0.0, 0.0, body_z0 + 0.44)), (1.95, 0.89, 0.032), mat_idx=3, bevel_w=0.008)

    # Iconic Cream V-Panel Nose Accent + Gleaming Round Chrome Emblem on front face (+X = +0.96)
    _add_box(bm, Vector((0.945, 0.0, body_z0 + 0.26)), (0.04, 0.54, 0.30), mat_idx=1, bevel_w=0.015)
    _add_cyl(bm, Vector((0.96, 0.0, body_z0 + 0.31)), Vector((0.995, 0.0, body_z0 + 0.31)), 0.095, 0.090, segs=18, mat_idx=3)

    # Split Glass Front Windshield + Side Greenhouse Windows + Rear Window!
    # Front twin windshields
    for wy in (-0.18, +0.18):
        _add_box(bm, Vector((0.85, wy, body_z0 + 0.59)), (0.06, 0.30, 0.23), rot_mat=Matrix.Rotation(math.radians(-10), 4, "Y"), mat_idx=2, bevel_w=0.008)
    # Side windows (3 per side)
    for side in (-1.0, 1.0):
        for wx, wl in [(0.48, 0.34), (-0.02, 0.42), (-0.54, 0.38)]:
            _add_box(bm, Vector((wx, side * 0.395, body_z0 + 0.59)), (wl, 0.04, 0.22), mat_idx=2, bevel_w=0.008)
    # Rear window
    _add_box(bm, Vector((-0.92, 0.0, body_z0 + 0.60)), (0.04, 0.52, 0.21), mat_idx=2, bevel_w=0.008)

    # Twin Round Glowing Headlights with Chrome Bezels + Amber Turn Signals!
    for hy in (-0.28, +0.28):
        _add_cyl(bm, Vector((0.93, hy, body_z0 + 0.21)), Vector((0.985, hy, body_z0 + 0.21)), 0.088, 0.082, segs=16, mat_idx=3)
        _add_cyl(bm, Vector((0.97, hy, body_z0 + 0.21)), Vector((1.00, hy, body_z0 + 0.21)), 0.070, 0.065, segs=16, mat_idx=5)
        # Rear tail lamps
        _add_cyl(bm, Vector((-0.94, hy, body_z0 + 0.22)), Vector((-0.985, hy, body_z0 + 0.22)), 0.055, 0.050, segs=12, mat_idx=7)

    # Front & Rear Gleaming Chrome Bumpers
    _add_box(bm, Vector((0.99, 0.0, body_z0 + 0.04)), (0.09, 0.92, 0.085), mat_idx=3, bevel_w=0.02)
    _add_box(bm, Vector((-0.99, 0.0, body_z0 + 0.04)), (0.09, 0.90, 0.085), mat_idx=3, bevel_w=0.02)
    # Side chrome wing mirrors
    for side in (-1.0, 1.0):
        _add_cyl(bm, Vector((0.64, side * 0.42, body_z0 + 0.48)), Vector((0.68, side * 0.51, body_z0 + 0.54)), 0.012, 0.012, segs=8, mat_idx=3)
        _add_sphere(bm, Vector((0.68, side * 0.52, body_z0 + 0.55)), (0.035, 0.055, 0.042), sub=1, mat_idx=3)

    # 4 Whitewall Retro Tires + Chrome Hubcaps!
    for wx in (-0.56, +0.58):
        for side in (-1.0, 1.0):
            yc = side * 0.41
            _add_cyl(bm, Vector((wx, yc - 0.075, wheel_r)), Vector((wx, yc + 0.075, wheel_r)), wheel_r, wheel_r, segs=20, mat_idx=4)
            # Cream whitewall ring
            _add_cyl(bm, Vector((wx, yc + side * 0.052, wheel_r)), Vector((wx, yc + side * 0.080, wheel_r)), wheel_r * 0.72, wheel_r * 0.72, segs=18, mat_idx=1)
            # Gleaming dome chrome hubcap
            _add_cyl(bm, Vector((wx, yc + side * 0.070, wheel_r)), Vector((wx, yc + side * 0.098, wheel_r)), wheel_r * 0.46, wheel_r * 0.36, segs=16, mat_idx=3)

    # Roof Luggage Rack (chrome rails + warm teak wooden slats)
    rack_z = body_z0 + 0.855
    for ry in (-0.30, +0.30):
        _add_cyl(bm, Vector((-0.68, ry, rack_z + 0.05)), Vector((0.36, ry, rack_z + 0.05)), 0.016, 0.016, segs=8, mat_idx=3)
        for rx in (-0.64, -0.16, 0.32):
            _add_cyl(bm, Vector((rx, ry, rack_z - 0.06)), Vector((rx, ry, rack_z + 0.05)), 0.014, 0.014, segs=8, mat_idx=3)
    for rx in (-0.68, 0.36):
        _add_cyl(bm, Vector((rx, -0.30, rack_z + 0.05)), Vector((rx, +0.30, rack_z + 0.05)), 0.016, 0.016, segs=8, mat_idx=3)
    for k in range(5):
        ry = -0.22 + 0.11 * k
        _add_box(bm, Vector((-0.16, ry, rack_z - 0.01)), (0.98, 0.055, 0.02), mat_idx=6)

    # Vintage Striped Surfboard strapped cleanly onto the roof rack!
    sb_c = Vector((-0.04, -0.06, rack_z + 0.06))
    _add_sphere(bm, sb_c, (0.76, 0.18, 0.038), sub=3, mat_idx=1)
    # Center coral racing stripe on surfboard
    _add_sphere(bm, sb_c + Vector((0, 0, 0.008)), (0.72, 0.058, 0.036), sub=2, mat_idx=7)
    # Tiny vintage strapped picnic crate beside surfboard
    _add_box(bm, Vector((-0.44, 0.16, rack_z + 0.10)), (0.32, 0.22, 0.18), mat_idx=6, bevel_w=0.015)

    # Place camper van cleanly on the sweeping right coastal promenade road — 100% unobstructed from hero, close1 & alt!
    van_pos = Vector((+3.18, -1.78, PROM_Z))
    van_rot = Matrix.Rotation(math.radians(-142.0), 4, "Z")
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=van_rot.to_3x3(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=van_pos, verts=bm.verts)

    _finish_obj(
        "Vintage_Camper_Van",
        bm,
        col,
        [mats["camper_mint"], mats["camper_cream"], mats["glass_clear"], mats["chrome"], mats["rubber"], mats["headlight_glow"], mats["wood_teak"], mats["umb_coral"]],
        smooth=True,
    )


def _build_italian_scooter(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Charming sunflower-yellow vintage Vespa-style Italian scooter parked near the Gelato kiosk."""
    bm = bmesh.new()
    # mat 0: scooter_yellow, mat 1: chrome, mat 2: rubber, mat 3: leather_strap (saddle), mat 4: headlight_glow
    wr = 0.125
    # Front & rear wheels
    for wx in (-0.28, +0.28):
        _add_cyl(bm, Vector((wx, -0.042, wr)), Vector((wx, +0.042, wr)), wr, wr, segs=16, mat_idx=2)
        _add_cyl(bm, Vector((wx, -0.050, wr)), Vector((wx, +0.050, wr)), wr * 0.55, wr * 0.55, segs=14, mat_idx=1)
    # Rounded rear teardrop engine cowl
    _add_sphere(bm, Vector((-0.24, 0.0, 0.26)), (0.24, 0.155, 0.145), sub=2, mat_idx=0)
    # Step-through floorboard
    _add_box(bm, Vector((0.02, 0.0, 0.14)), (0.36, 0.19, 0.04), mat_idx=0, bevel_w=0.01)
    # Curved retro front leg shield
    _add_box(bm, Vector((0.22, 0.0, 0.34)), (0.06, 0.24, 0.38), rot_mat=Matrix.Rotation(math.radians(-18), 4, "Y"), mat_idx=0, bevel_w=0.022)
    # Front mudguard fender
    _add_sphere(bm, Vector((0.29, 0.0, 0.21)), (0.13, 0.075, 0.07), sub=2, mat_idx=0)
    # Steering stem, handlebars & round chrome headlamp
    _add_cyl(bm, Vector((0.20, 0.0, 0.48)), Vector((0.18, 0.0, 0.62)), 0.032, 0.032, segs=10, mat_idx=0)
    _add_cyl(bm, Vector((0.18, -0.22, 0.62)), Vector((0.18, +0.22, 0.62)), 0.018, 0.018, segs=10, mat_idx=1)
    _add_cyl(bm, Vector((0.20, 0.0, 0.62)), Vector((0.27, 0.0, 0.62)), 0.062, 0.058, segs=14, mat_idx=1)
    _add_cyl(bm, Vector((0.26, 0.0, 0.62)), Vector((0.285, 0.0, 0.62)), 0.048, 0.046, segs=14, mat_idx=4)
    # Brown leather saddle
    _add_sphere(bm, Vector((-0.18, 0.0, 0.43)), (0.18, 0.115, 0.055), sub=2, mat_idx=3)
    # Tiny chrome rear luggage rack
    _add_box(bm, Vector((-0.44, 0.0, 0.40)), (0.14, 0.16, 0.02), mat_idx=1)

    sc_pos = Vector((+2.20, -0.18, PROM_Z))
    sc_rot = Matrix.Rotation(math.radians(-132.0), 4, "Z") @ Matrix.Rotation(math.radians(8.0), 4, "X")
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=sc_rot.to_3x3(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=sc_pos, verts=bm.verts)

    _finish_obj("Italian_Yellow_Scooter", bm, col, [mats["scooter_yellow"], mats["chrome"], mats["rubber"], mats["leather_strap"], mats["headlight_glow"]], smooth=True)


def _build_gelato_kiosk_and_cafe(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Coastal Gelato & Espresso kiosk with striped awning, glass gelato case, espresso bar, bistro tables & crisp PIL signboard 'GELATO · 柠檬海岸'."""
    # Place kiosk at back-right promenade facing front-left so BOTH hero & close1 clearly read 'GELATO · 柠檬海岸'!
    k_pos = Vector((+3.68, +0.92, PROM_Z))
    k_rot = Matrix.Rotation(math.radians(-38.0), 4, "Z")  # local -Y faces front-left toward cove & cameras!

    bm = bmesh.new()
    # mat 0: stucco_cream, mat 1: terracotta_roof, mat 2: wood_teak, mat 3: glass_clear, mat 4: chrome,
    # mat 5: gelato_pistachio, mat 6: gelato_berry, mat 7: gelato_lemon, mat 8: gelato_choc, mat 9: wrought_iron, mat 10: bulb_glow
    W, D, H = 1.62, 1.06, 1.66

    # Back & side stucco walls + open service window facing local -Y
    _add_box(bm, Vector((0.0, +D * 0.40, H * 0.5)), (W, 0.22, H), mat_idx=0, bevel_w=0.02)
    _add_box(bm, Vector((-W * 0.44, 0.0, H * 0.5)), (0.20, D, H), mat_idx=0, bevel_w=0.02)
    _add_box(bm, Vector((+W * 0.44, 0.0, H * 0.5)), (0.20, D, H), mat_idx=0, bevel_w=0.02)
    # Lower front counter base wall
    _add_box(bm, Vector((0.0, -D * 0.38, 0.34)), (W * 0.88, 0.26, 0.68), mat_idx=0, bevel_w=0.015)
    # Warm teak wood serving countertop overhanging slightly
    _add_box(bm, Vector((0.0, -D * 0.42, 0.70)), (W * 0.96, 0.44, 0.065), mat_idx=2, bevel_w=0.012)
    # Upper header fascia behind signboard
    _add_box(bm, Vector((0.0, -D * 0.38, H - 0.16)), (W, 0.26, 0.32), mat_idx=0, bevel_w=0.015)
    # Sloped terracotta roof slab + neatly seated ribbed roof ridges (stopped cleanly behind front signboard parapet!)
    _add_box(bm, Vector((0.0, 0.06, H + 0.08)), (W + 0.18, D + 0.14, 0.11), rot_mat=Matrix.Rotation(math.radians(8.0), 4, "X"), mat_idx=1, bevel_w=0.02)
    for k in range(9):
        rx = -W * 0.45 + k * (W * 0.90 / 8.0)
        _add_cyl(bm, Vector((rx, -D * 0.42, H + 0.09)), Vector((rx, +D * 0.58, H + 0.24)), 0.034, 0.034, segs=8, mat_idx=1)

    # Colorful Gelato Display Tubs under curved glass sneeze guard!
    for k, m_i in enumerate([5, 6, 7, 8]):
        gx = -0.34 + k * 0.22
        _add_box(bm, Vector((gx, -D * 0.32, 0.76)), (0.18, 0.22, 0.07), mat_idx=4)
        _add_sphere(bm, Vector((gx, -D * 0.32, 0.82)), (0.075, 0.085, 0.045), sub=2, mat_idx=m_i)
    # Glass display cover
    _add_box(bm, Vector((-0.01, -D * 0.32, 0.88)), (0.94, 0.28, 0.16), mat_idx=3, bevel_w=0.01)

    # Gleaming Miniature Chrome Espresso Machine on right side of counter
    _add_box(bm, Vector((0.50, -D * 0.20, 0.85)), (0.24, 0.22, 0.24), mat_idx=4, bevel_w=0.015)
    # Warm under-awning hanging interior pendant bulb
    _add_sphere(bm, Vector((0.0, -0.05, H - 0.36)), (0.065, 0.065, 0.08), sub=2, mat_idx=10)

    # Two charming bistro café tables & wrought-iron chairs right outside the kiosk!
    for tx, ty in [(-0.78, -1.05), (+0.52, -1.18)]:
        _add_cyl(bm, Vector((tx, ty, 0.0)), Vector((tx, ty, 0.46)), 0.025, 0.025, segs=8, mat_idx=9)
        _add_cyl(bm, Vector((tx, ty, 0.0)), Vector((tx, ty, 0.03)), 0.14, 0.10, segs=12, mat_idx=9)
        _add_cyl(bm, Vector((tx, ty, 0.46)), Vector((tx, ty, 0.495)), 0.24, 0.24, segs=18, mat_idx=0)
        # Tiny gelato glass + espresso cup on table
        _add_cyl(bm, Vector((tx - 0.07, ty + 0.04, 0.495)), Vector((tx - 0.07, ty + 0.04, 0.56)), 0.028, 0.036, segs=10, mat_idx=6)
        _add_cyl(bm, Vector((tx + 0.07, ty - 0.05, 0.495)), Vector((tx + 0.07, ty - 0.05, 0.54)), 0.024, 0.028, segs=10, mat_idx=0)
        # Pair of miniature bistro chairs
        for ch_a in (-0.85, +1.85):
            cx = tx + math.cos(ch_a) * 0.36
            cy = ty + math.sin(ch_a) * 0.36
            _add_cyl(bm, Vector((cx, cy, 0.27)), Vector((cx, cy, 0.295)), 0.11, 0.11, segs=12, mat_idx=2)
            for lx in (-0.07, 0.07):
                for ly in (-0.07, 0.07):
                    _add_cyl(bm, Vector((cx + lx, cy + ly, 0.0)), Vector((cx + lx, cy + ly, 0.28)), 0.012, 0.012, segs=6, mat_idx=9)
            bx = cx + math.cos(ch_a) * 0.09
            by = cy + math.sin(ch_a) * 0.09
            _add_cyl(bm, Vector((bx, by, 0.28)), Vector((bx, by, 0.54)), 0.014, 0.014, segs=6, mat_idx=9)

    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=k_rot.to_3x3(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=k_pos, verts=bm.verts)

    _finish_obj(
        "Gelato_Espresso_Kiosk",
        bm,
        col,
        [
            mats["stucco_cream"], mats["terracotta_roof"], mats["wood_teak"], mats["glass_clear"], mats["chrome"],
            mats["gelato_pistachio"], mats["gelato_berry"], mats["gelato_lemon"], mats["gelato_choc"], mats["wrought_iron"], mats["bulb_glow"],
        ],
        smooth=True,
    )

    # Separate UV-mapped Terracotta-and-Cream Striped Canvas Awning overhanging the kiosk counter!
    bm_aw = bmesh.new()
    uv_aw = bm_aw.loops.layers.uv.verify()
    aw_w = W * 0.96
    n_aw = 16
    top_row, mid_row, val_row = [], [], []
    for i in range(n_aw + 1):
        u = i / n_aw
        x = -aw_w * 0.5 + aw_w * u
        top_row.append(bm_aw.verts.new((x, -D * 0.48, H - 0.30)))
        mid_row.append(bm_aw.verts.new((x, -D * 0.48 - 0.54, H - 0.56)))
        # Cute scalloped lower valance edge!
        sc = -0.045 * abs(math.sin(u * math.pi * 8.0))
        val_row.append(bm_aw.verts.new((x, -D * 0.48 - 0.55, H - 0.69 + sc)))
    for i in range(n_aw):
        u0, u1 = i / n_aw, (i + 1) / n_aw
        f1 = bm_aw.faces.new((top_row[i], top_row[i + 1], mid_row[i + 1], mid_row[i]))
        f2 = bm_aw.faces.new((mid_row[i], mid_row[i + 1], val_row[i + 1], val_row[i]))
        for f in (f1, f2):
            f.loops[0][uv_aw].uv = (u0 * 2.0, 1.0)
            f.loops[1][uv_aw].uv = (u1 * 2.0, 1.0)
            f.loops[2][uv_aw].uv = (u1 * 2.0, 0.0)
            f.loops[3][uv_aw].uv = (u0 * 2.0, 0.0)
    bmesh.ops.rotate(bm_aw, cent=(0, 0, 0), matrix=k_rot.to_3x3(), verts=bm_aw.verts)
    bmesh.ops.translate(bm_aw, vec=k_pos, verts=bm_aw.verts)
    _finish_obj("Gelato_Kiosk_Awning", bm_aw, col, mats["awning_stripes"], smooth=False)

    # Crisp Framed Wooden Signboard 'GELATO · 柠檬海岸' mounted cleanly ABOVE front fascia — ZERO roof tile or wire overlap!
    bm_sg = bmesh.new()
    # mat 0: wood_teak (frame), mat 1: sign_gelato (front graphic face), mat 2: wrought_iron (support posts)
    sw, sh = 1.66, 0.50
    sc = Vector((0.0, -D * 0.48, H + 0.34))
    _add_box(bm_sg, sc + Vector((0, 0.038, 0)), (sw + 0.09, 0.075, sh + 0.09), mat_idx=0, bevel_w=0.015)
    # Twin dark wrought-iron mounting brackets connecting signboard down to roof parapet
    for bx in (-sw * 0.38, +sw * 0.38):
        _add_cyl(bm_sg, Vector((bx, -D * 0.44, H + 0.02)), Vector((bx, -D * 0.44, H + 0.14)), 0.022, 0.022, segs=8, mat_idx=2)

    # Crisp front face with exact UVs (facing local -Y: u along +X, v along +Z -> normal = -Y!)
    p0 = sc + Vector((-sw * 0.5, -0.005, -sh * 0.5))
    p1 = sc + Vector((+sw * 0.5, -0.005, -sh * 0.5))
    p2 = sc + Vector((+sw * 0.5, -0.005, +sh * 0.5))
    p3 = sc + Vector((-sw * 0.5, -0.005, +sh * 0.5))
    vs = [bm_sg.verts.new(p) for p in (p0, p1, p2, p3)]
    fs = bm_sg.faces.new((vs[0], vs[1], vs[2], vs[3]))
    fs.material_index = 1
    uv_sg = bm_sg.loops.layers.uv.verify()
    for loop, uv_pt in zip(fs.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sg].uv = uv_pt

    bmesh.ops.rotate(bm_sg, cent=(0, 0, 0), matrix=k_rot.to_3x3(), verts=bm_sg.verts)
    bmesh.ops.translate(bm_sg, vec=k_pos, verts=bm_sg.verts)
    _finish_obj("Gelato_Kiosk_Signboard", bm_sg, col, [mats["wood_teak"], mats["sign_gelato"], mats["wrought_iron"]], smooth=False)


def _build_potted_lemon_trees(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Terracotta potted Mediterranean lemon trees with dense organic foliage canopies & plump Amalfi lemons!"""
    rng = random.Random(707)
    # Positioned cleanly around promenade perimeter — ZERO obstruction of camper van or Gelato signboard!
    tree_specs = [
        # (x, y, z_base, scale)
        (4.48, -2.52, PROM_Z, 1.02),
        (4.56, -0.52, PROM_Z, 1.06),
        (2.02, +0.62, PROM_Z, 1.04),
        (1.68, +1.85, PROM_Z, 1.00),
    ]

    bm_pots = bmesh.new()
    bm_fol = bmesh.new()  # mat 0: lemon_foliage, mat 1: lemon_yellow

    # Low decorative terracotta flower planter tucked near front-left promenade balustrade (below van bumper!)
    _add_cyl(bm_pots, Vector((2.10, -2.74, PROM_Z)), Vector((2.10, -2.74, PROM_Z + 0.24)), 0.15, 0.21, segs=16, mat_idx=0)
    _add_cyl(bm_pots, Vector((2.10, -2.74, PROM_Z + 0.21)), Vector((2.10, -2.74, PROM_Z + 0.27)), 0.23, 0.23, segs=16, mat_idx=0)
    for k in range(12):
        a = 2 * math.pi * k / 12
        r = rng.uniform(0.04, 0.16)
        _add_sphere(bm_fol, Vector((2.10 + math.cos(a) * r, -2.74 + math.sin(a) * r, PROM_Z + 0.29 + rng.uniform(0, 0.08))), (0.08, 0.08, 0.06), sub=1, mat_idx=0)

    for tx, ty, tz, sc in tree_specs:
        # Sculpted terracotta urn pot with rolled lip rim + woody gnarled trunk + 3 main branches!
        _add_cyl(bm_pots, Vector((tx, ty, tz)), Vector((tx, ty, tz + 0.36 * sc)), 0.16 * sc, 0.24 * sc, segs=16, mat_idx=0)
        _add_cyl(bm_pots, Vector((tx, ty, tz + 0.33 * sc)), Vector((tx, ty, tz + 0.40 * sc)), 0.265 * sc, 0.265 * sc, segs=16, mat_idx=0)
        trunk_mid = Vector((tx + rng.uniform(-0.03, 0.03), ty + rng.uniform(-0.03, 0.03), tz + 0.68 * sc))
        t_top = Vector((tx + rng.uniform(-0.04, 0.04), ty + rng.uniform(-0.04, 0.04), tz + 0.90 * sc))
        _add_cyl(bm_pots, Vector((tx, ty, tz + 0.34 * sc)), trunk_mid, 0.054 * sc, 0.042 * sc, segs=10, mat_idx=1)
        _add_cyl(bm_pots, trunk_mid, t_top, 0.042 * sc, 0.030 * sc, segs=10, mat_idx=1)

        # 3 angled sub-branches fanning into foliage crown
        crown_c = t_top + Vector((0, 0, 0.20 * sc))
        for b_i in range(3):
            ba = b_i * (2.0 * math.pi / 3.0) + rng.uniform(-0.3, 0.3)
            b_end = crown_c + Vector((math.cos(ba) * 0.22 * sc, math.sin(ba) * 0.22 * sc, 0.08 * sc))
            _add_cyl(bm_pots, t_top - Vector((0, 0, 0.06 * sc)), b_end, 0.024 * sc, 0.014 * sc, segs=7, mat_idx=1)

        # Rich organic multi-layered glossy micro-leaf foliage crown (42 varied irregular clusters — zero smooth balloon look!)
        for k in range(42):
            phi = math.acos(1.0 - 2.0 * ((k + 0.5) / 42.0))
            theta = math.pi * (1.0 + 5.0 ** 0.5) * k + rng.uniform(-0.2, 0.2)
            r_shell = rng.uniform(0.14, 0.38) * sc
            px = crown_c.x + math.sin(phi) * math.cos(theta) * r_shell * 1.12
            py = crown_c.y + math.sin(phi) * math.sin(theta) * r_shell * 1.12
            pz = crown_c.z + math.cos(phi) * r_shell * 0.88
            rad = rng.uniform(0.075, 0.135) * sc
            l_rot = Matrix.Rotation(theta, 4, "Z") @ Matrix.Rotation(phi * 0.6, 4, "Y")
            _add_sphere(bm_fol, Vector((px, py, pz)), (rad * 1.25, rad * 0.85, rad * 0.72), sub=1, rot_mat=l_rot, mat_idx=0)

        # 14 Plump Bright Sunny-Yellow Amalfi Lemons gleaming around the outer foliage crown!
        for k in range(14):
            ang = 2 * math.pi * k / 14 + rng.uniform(-0.18, 0.18)
            r_lem = rng.uniform(0.32, 0.44) * sc
            z_lem = rng.uniform(-0.18, 0.22) * sc
            lp = crown_c + Vector((math.cos(ang) * r_lem, math.sin(ang) * r_lem, z_lem))
            l_rot = Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.radians(rng.uniform(-40, 40)), 4, "X")
            _add_sphere(bm_fol, lp, (0.046 * sc, 0.046 * sc, 0.068 * sc), sub=2, rot_mat=l_rot, mat_idx=1)

    _finish_obj("Promenade_Lemon_Pots_Trunks", bm_pots, col, [mats["terracotta_pot"], mats["wood_teak"]], smooth=True)
    _finish_obj("Lemon_Trees_Foliage", bm_fol, col, [mats["lemon_foliage"], mats["lemon_yellow"]], smooth=False)


def build_cove_and_promenade(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    _build_seabed_and_beach(col, mats)
    _build_water_volume(col, mats)
    _build_jetty_and_fishing_boat(col, mats)
    _build_beach_umbrellas_and_loungers(col, mats)
    _build_coastal_promenade(col, mats)
    _build_vintage_camper_van(col, mats)
    _build_italian_scooter(col, mats)
    _build_gelato_kiosk_and_cafe(col, mats)
    _build_potted_lemon_trees(col, mats)
