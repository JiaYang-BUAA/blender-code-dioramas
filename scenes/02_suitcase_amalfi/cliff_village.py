"""Tiered 3D Amalfi / Positano Cliffside Village Sculpting Out of the Raised Vertical Suitcase Lid!

Builds:
- 4 terraced rocky Mediterranean limestone cliff tiers emerging organically from the rear cove & promenade
  and climbing right up the tilted vertical open suitcase lid (keeping the recessed painted sunset sky arch
  cleanly visible behind the crowning village silhouettes!).
- 15 colorful pastel stucco Mediterranean villas (terracotta orange, warm ochre, lemon cream, soft rose-coral,
  dusty sky-blue, warm ivory) with deep cliff-embedded stone foundations (ZERO floating houses!), individual
  terracotta barrel-tile roof ridges, dark-green louvered window shutters, glowing warm amber interior windows,
  tiny wrought-iron flower balconies & chimneys!
- Iconic yellow-and-cobalt Majolica-tiled Church & Bell Tower perched heroically on the upper-right cliff!
- Continuous winding whitewashed stone staircases descending from upper cliff village down to the promenade & beach!
- Overflowing cascades of vivid magenta bougainvillea + slender Mediterranean Italian cypresses!
- Separate animation-ready objects:
  - `Cliff_String_Lights` (draping festive catenary cables + warm glowing amber fairy bulbs!)
  - `Coastal_Seagulls` (5 graceful white-and-slate coastal seagulls soaring above the open suitcase!)
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

from suitcase_shell import (
    INNER_HALF_W,
    INNER_FLOOR_Z,
    HINGE_Y,
    HINGE_Z,
    LID_TILT,
    LID_H,
    LID_RECESS,
    LID_UP,
    LID_FWD,
    lid_point,
)
from cove_and_promenade import WATER_Z, PROM_Z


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


def _add_cyl(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float | None = None, segs: int = 10, mat_idx: int = 0) -> None:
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


def cliff_front_y(x: float, z: float) -> float:
    """Analytic front face Y of the sculpted terraced limestone cliff as it climbs the open suitcase lid.

    Lower tiers project forward into the rear of the basin (Y ~ +1.70..+2.10), stepping gracefully
    back along the tilted 8-deg vertical lid up to Z ~ 6.40, leaving the upper sky arch crisp and open!
    """
    # Lid inner backing plane Y at height z:
    # z = HINGE_Z + u*cos8 -> u = (z - HINGE_Z)/cos8
    # y_lid_plane = HINGE_Y + u*sin8
    u = max(0.0, (z - HINGE_Z) / math.cos(LID_TILT))
    y_lid = HINGE_Y + u * math.sin(LID_TILT)

    # Smooth forward projection thickness tapering from ~1.55m at sea-level down to ~0.48m at crown ridge
    t = max(0.0, min(1.0, (z - 1.2) / 5.2))
    proj = 1.62 * ((1.0 - t) ** 0.72) + 0.42
    # Slightly pull back right-front lower corner (X > 2.0, Z < 3.6) so Gelato Kiosk has plenty of promenade breathing room!
    if x > 1.6:
        k_pull = min(1.0, (x - 1.6) / 2.2) * max(0.0, 1.0 - max(0.0, z - 2.0) / 2.2)
        proj -= 0.46 * k_pull
    # Sculpt organic rocky coastal headlands
    crag = (
        0.18 * math.sin(x * 0.85 + z * 0.45)
        + 0.11 * math.cos(x * 1.9 - z * 1.1)
        + 0.06 * math.sin(x * 3.4 + z * 2.5)
    )
    # Taper softly inward near left/right suitcase walls so the brass stay-arms stay completely unobstructed!
    edge_t = max(0.0, (abs(x) - 4.15) / 0.72)
    edge_pull = 0.65 * (edge_t ** 1.6)
    return y_lid - max(0.18, proj + crag - edge_pull)


def _build_terraced_cliff_bedrock(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Sculpted 3D rocky limestone cliff mountain rising seamlessly from basin floor up the vertical open suitcase lid!"""
    bm = bmesh.new()
    nx, nz = 58, 36
    x0, x1 = -INNER_HALF_W + 0.16, INNER_HALF_W - 0.16  # [-4.90, +4.90], clear of brass stays!
    z0 = INNER_FLOOR_Z + 0.10

    # Organic undulating mountain ridge silhouette along X so the upper sky arch frames peaks & valleys naturally!
    def ridge_z(x: float) -> float:
        # Left-center crown peak around X = -1.6 (Z ~ 6.18), graceful saddle near X = +0.6 (Z ~ 5.55),
        # right church bluff around X = +2.4 (Z ~ 5.35), tapering gently down to left/right lid rims!
        p1 = 1.45 * math.exp(-((x + 1.65) / 2.45) ** 2)
        p2 = 0.92 * math.exp(-((x - 2.25) / 2.05) ** 2)
        p3 = 0.52 * math.exp(-((x + 3.65) / 1.40) ** 2)
        edge_drop = 1.35 * max(0.0, (abs(x) - 3.65) / 1.25) ** 1.6
        return 4.75 + p1 + p2 + p3 - edge_drop

    front_grid = []
    back_grid = []
    for j in range(nz + 1):
        vf = j / nz
        frow, brow = [], []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * (i / nx)
            z_top = ridge_z(x)
            z = z0 + (z_top - z0) * vf
            u = max(0.0, (z - HINGE_Z) / math.cos(LID_TILT))
            y_back = HINGE_Y + u * math.sin(LID_TILT) + LID_RECESS * math.cos(LID_TILT) - 0.08
            # Below hinge, back sits cleanly inside rear basin wall
            if z < HINGE_Z:
                y_back = HINGE_Y - 0.22
            y_front = cliff_front_y(x, z)
            # Softly round crest back toward lid at very top (vf > 0.88)
            if vf > 0.86:
                rt = (vf - 0.86) / 0.14
                y_front = y_front * (1.0 - rt * 0.58) + y_back * (rt * 0.58)
            frow.append(bm.verts.new((x, y_front, z)))
            brow.append(bm.verts.new((x, y_back, z)))
        front_grid.append(frow)
        back_grid.append(brow)

    for j in range(nz):
        for i in range(nx):
            bm.faces.new((front_grid[j][i], front_grid[j][i + 1], front_grid[j + 1][i + 1], front_grid[j + 1][i]))
            bm.faces.new((back_grid[j][i], back_grid[j + 1][i], back_grid[j + 1][i + 1], back_grid[j][i + 1]))

    # Close top ridge, bottom, left & right cliff edges
    for i in range(nx):
        bm.faces.new((front_grid[nz][i], front_grid[nz][i + 1], back_grid[nz][i + 1], back_grid[nz][i]))
        bm.faces.new((back_grid[0][i], back_grid[0][i + 1], front_grid[0][i + 1], front_grid[0][i]))
    for j in range(nz):
        bm.faces.new((back_grid[j][0], front_grid[j][0], front_grid[j + 1][0], back_grid[j + 1][0]))
        bm.faces.new((front_grid[j][nx], back_grid[j][nx], back_grid[j + 1][nx], front_grid[j + 1][nx]))

    # Add faceted stratified Mediterranean coastal limestone outcrops & craggy ledges!
    rng = random.Random(314)
    outcrops = [
        (-4.10, 2.05, 1.80, 0.80, 0.54, 0.42),
        (-2.80, 1.92, 1.98, 0.88, 0.58, 0.44),
        (-1.25, 1.98, 2.18, 0.86, 0.52, 0.42),
        (+0.35, 2.15, 2.30, 0.84, 0.48, 0.40),
        (-3.65, 2.65, 3.22, 0.84, 0.48, 0.38),
        (-1.80, 2.55, 3.42, 0.90, 0.48, 0.40),
        (+1.40, 2.68, 3.32, 0.86, 0.48, 0.38),
        (+3.45, 2.85, 3.42, 0.82, 0.44, 0.36),
        (-2.40, 3.10, 4.62, 0.84, 0.44, 0.36),
        (+0.40, 3.15, 4.52, 0.86, 0.42, 0.34),
        (+2.45, 3.15, 4.68, 1.00, 0.48, 0.42),  # Church headland rocky bluff!
    ]
    for ox, oy, oz, rx, ry, rz in outcrops:
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in ret["verts"]:
            strata = 1.0 + 0.16 * math.sin(v.co.z * 8.5)
            v.co.x *= rx * strata * rng.uniform(0.80, 1.22)
            v.co.y *= ry * strata * rng.uniform(0.80, 1.20)
            v.co.z *= rz * rng.uniform(0.70, 1.08)
        bmesh.ops.translate(bm, vec=(ox, oy, oz), verts=ret["verts"])

    _finish_obj("Cliff_Limestone_Bedrock", bm, col, mats["cliff_rock"], smooth=False)


def _add_mediterranean_villa(
    bm: bmesh.types.BMesh,
    center_base: Vector,
    w: float,
    d: float,
    h: float,
    yaw_deg: float,
    stucco_idx: int,
    roof_type: str = "gable",  # "gable", "shed", "hip"
    has_balcony: bool = True,
    has_chimney: bool = True,
    rng: random.Random | None = None,
) -> Vector:
    """Append a richly detailed pastel stucco Amalfi villa into `bm` and return its front roof-eave anchor point!

    Material indices expected on `bm`:
      0..5: stucco colors (terracotta, ochre, lemon, coral, skyblue, cream)
      6: terracotta_roof
      7: limestone_pale (deep stone plinth foundation & window sills)
      8: shutter_green (louvered shutters)
      9: window_glow (warm glowing golden interior window panes)
      10: wrought_iron (flower balconies)
      11: whitewash (arch trims & eaves)
      12: bougainvillea (balcony window-box flowers)
    """
    if rng is None:
        rng = random.Random(1)
    rot = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")

    def to_world(p_loc: Vector) -> Vector:
        return center_base + (rot @ p_loc)

    # 1. Deep Stone Foundation Plinth extending 1.05m DOWN into the limestone cliff (ZERO floating corners!)
    plinth_h = 1.08
    _add_box(bm, to_world(Vector((0.0, 0.08, -plinth_h * 0.5 + 0.05))), (w * 1.04, d * 1.15, plinth_h), rot_mat=rot, mat_idx=7, bevel_w=0.015)

    # 2. Main Pastel Stucco Villa Body (slightly deeper toward +Y so it fuses solidly into the cliff!)
    _add_box(bm, to_world(Vector((0.0, 0.04, h * 0.5))), (w, d + 0.14, h), rot_mat=rot, mat_idx=stucco_idx, bevel_w=0.02)

    # Whitewashed subtle horizontal cornice trim band
    _add_box(bm, to_world(Vector((0.0, 0.0, h - 0.04))), (w + 0.06, d + 0.18, 0.06), rot_mat=rot, mat_idx=11)

    # 3. Terracotta Barrel-Tile Roof!
    ov_w = w + 0.18
    ov_d = d + 0.28
    if roof_type == "gable":
        ridge_h = 0.28 + 0.12 * w
        # Triangular gable end walls (front/back or left/right — ridge running along X gives classic Mediterranean coastal silhouette!)
        # Build pitched roof slopes + gable triangles
        p_fl = to_world(Vector((-w * 0.5, -d * 0.5, h)))
        p_fr = to_world(Vector((+w * 0.5, -d * 0.5, h)))
        p_bl = to_world(Vector((-w * 0.5, +d * 0.5 + 0.10, h)))
        p_br = to_world(Vector((+w * 0.5, +d * 0.5 + 0.10, h)))
        p_rl = to_world(Vector((-w * 0.5, 0.05, h + ridge_h)))
        p_rr = to_world(Vector((+w * 0.5, 0.05, h + ridge_h)))
        vfl, vfr, vbl, vbr, vrl, vrr = [bm.verts.new(p) for p in (p_fl, p_fr, p_bl, p_br, p_rl, p_rr)]
        bm.faces.new((vfl, vbl, vrl)).material_index = stucco_idx
        bm.faces.new((vfr, vrr, vbr)).material_index = stucco_idx

        slope_len = math.hypot((ov_d * 0.5), ridge_h) + 0.08
        slope_ang = math.atan2(ridge_h, ov_d * 0.5)
        # Front roof slope
        rf_rot = rot @ Matrix.Rotation(-slope_ang, 4, "X")
        _add_box(bm, to_world(Vector((0.0, -ov_d * 0.24, h + ridge_h * 0.50))), (ov_w, slope_len, 0.075), rot_mat=rf_rot, mat_idx=6, bevel_w=0.01)
        # Back roof slope
        rb_rot = rot @ Matrix.Rotation(+slope_ang, 4, "X")
        _add_box(bm, to_world(Vector((0.0, +ov_d * 0.26, h + ridge_h * 0.50))), (ov_w, slope_len, 0.075), rot_mat=rb_rot, mat_idx=6, bevel_w=0.01)
        # Sculpted terracotta barrel-tile ridges neatly seated ON TOP of front slope + ridge cap!
        n_ribs = max(6, int(ov_w / 0.12))
        for k in range(n_ribs):
            rx = -ov_w * 0.46 + (ov_w * 0.92) * (k / max(1, n_ribs - 1))
            _add_cyl(bm, to_world(Vector((rx, -ov_d * 0.48, h + 0.035))), to_world(Vector((rx, 0.04, h + ridge_h + 0.045))), 0.026, 0.026, segs=6, mat_idx=6)
        _add_cyl(bm, to_world(Vector((-ov_w * 0.50, 0.04, h + ridge_h + 0.05))), to_world(Vector((+ov_w * 0.50, 0.04, h + ridge_h + 0.05))), 0.046, 0.046, segs=8, mat_idx=6)
        # Clean cream eave soffit trim under front overhang
        _add_box(bm, to_world(Vector((0.0, -d * 0.50 - 0.05, h - 0.02))), (ov_w - 0.04, 0.14, 0.045), rot_mat=rot, mat_idx=11)
        eave_z = h
    else:
        # Classic Mediterranean sloped shed roof tilting forward toward the sea!
        shed_h = 0.24
        ang = math.atan2(shed_h, ov_d)
        r_rot = rot @ Matrix.Rotation(-ang, 4, "X")
        _add_box(bm, to_world(Vector((0.0, 0.02, h + shed_h * 0.5 + 0.02))), (ov_w, ov_d, 0.085), rot_mat=r_rot, mat_idx=6, bevel_w=0.012)
        n_ribs = max(6, int(ov_w / 0.12))
        for k in range(n_ribs):
            rx = -ov_w * 0.46 + (ov_w * 0.92) * (k / max(1, n_ribs - 1))
            _add_cyl(bm, to_world(Vector((rx, -ov_d * 0.46, h + 0.045))), to_world(Vector((rx, +ov_d * 0.46, h + shed_h + 0.055))), 0.026, 0.026, segs=6, mat_idx=6)
        _add_box(bm, to_world(Vector((0.0, -d * 0.50 - 0.05, h - 0.01))), (ov_w - 0.04, 0.14, 0.045), rot_mat=rot, mat_idx=11)
        eave_z = h

    # 4. Recessed Warm-Glowing Windows + Cream Stone Sills + Forest-Green Louvered Shutters!
    n_floors = 2 if h >= 1.15 else 1
    n_cols = 2 if w >= 0.98 else 1
    y_front = -d * 0.5 - 0.01

    for fl in range(n_floors):
        wz = (0.38 if n_floors == 1 else (0.36 if fl == 0 else h - 0.42))
        for col_i in range(n_cols):
            wx = 0.0 if n_cols == 1 else (-w * 0.24 + col_i * w * 0.48)
            ww, wh = 0.22, 0.30
            # Warm golden glowing glass pane
            _add_box(bm, to_world(Vector((wx, y_front - 0.008, wz))), (ww, 0.03, wh), rot_mat=rot, mat_idx=9)
            # Crisp cream window frame & projecting limestone sill
            _add_box(bm, to_world(Vector((wx, y_front - 0.016, wz - wh * 0.5 - 0.02))), (ww + 0.08, 0.075, 0.042), rot_mat=rot, mat_idx=11)
            _add_box(bm, to_world(Vector((wx, y_front - 0.012, wz + wh * 0.5 + 0.015))), (ww + 0.06, 0.045, 0.032), rot_mat=rot, mat_idx=11)
            # Pair of dark forest-green louvered shutters slightly angled open!
            for s_side in (-1.0, 1.0):
                sh_rot = rot @ Matrix.Rotation(math.radians(s_side * rng.uniform(14.0, 28.0)), 4, "Z")
                sh_p = Vector((wx + s_side * (ww * 0.5 + 0.068), y_front - 0.025, wz))
                _add_box(bm, to_world(sh_p), (0.115, 0.028, wh), rot_mat=sh_rot, mat_idx=8, bevel_w=0.004)

    # Charming arched ground doorway on select villas
    if n_floors == 2:
        _add_box(bm, to_world(Vector((0.0, y_front - 0.01, 0.22))), (0.24, 0.035, 0.40), rot_mat=rot, mat_idx=8)
        _add_box(bm, to_world(Vector((0.0, y_front - 0.015, 0.44))), (0.30, 0.05, 0.045), rot_mat=rot, mat_idx=11)

    # 5. Tiny Wrought-Iron Flower Balcony overflowing with magenta blooms!
    if has_balcony:
        bz = h - 0.56 if n_floors == 2 else 0.20
        bw = min(w * 0.58, 0.62)
        _add_box(bm, to_world(Vector((0.0, y_front - 0.12, bz))), (bw, 0.24, 0.045), rot_mat=rot, mat_idx=7, bevel_w=0.006)
        # Railings
        _add_box(bm, to_world(Vector((0.0, y_front - 0.22, bz + 0.17))), (bw, 0.022, 0.022), rot_mat=rot, mat_idx=10)
        for s_side in (-1.0, 1.0):
            _add_box(bm, to_world(Vector((s_side * bw * 0.48, y_front - 0.11, bz + 0.17))), (0.022, 0.22, 0.022), rot_mat=rot, mat_idx=10)
        for bi in range(5):
            bx = -bw * 0.44 + (bw * 0.88) * (bi / 4.0)
            _add_cyl(bm, to_world(Vector((bx, y_front - 0.22, bz + 0.02))), to_world(Vector((bx, y_front - 0.22, bz + 0.17))), 0.009, 0.009, segs=6, mat_idx=10)
        # Tiny colorful flower cluster spilling off the balcony!
        for k in range(3):
            fx = -bw * 0.28 + k * bw * 0.28
            _add_sphere(bm, to_world(Vector((fx, y_front - 0.23, bz + 0.18))), (0.075, 0.065, 0.055), sub=1, mat_idx=12)

    # 6. Cute plastered chimney pot
    if has_chimney:
        ch_x = rng.choice([-w * 0.30, +w * 0.30])
        _add_box(bm, to_world(Vector((ch_x, 0.08, h + 0.32))), (0.14, 0.14, 0.32), rot_mat=rot, mat_idx=11, bevel_w=0.01)
        _add_box(bm, to_world(Vector((ch_x, 0.08, h + 0.50))), (0.19, 0.19, 0.04), rot_mat=rot, mat_idx=6)

    return to_world(Vector((0.0, y_front - 0.06, eave_z - 0.06)))


def _build_pastel_cliff_villas(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[Vector]:
    """Build 15 staggered pastel stucco Mediterranean villas across 4 cliff tiers! Returns string-light eave anchor points."""
    rng = random.Random(1955)
    bm = bmesh.new()
    eave_anchors: list[Vector] = []

    # Exact hand-curated 4-tier composition across X in [-4.25, +4.15], Z in [2.35 .. 5.85]
    # Note: Upper-right (X ~ +2.35, Z ~ 4.95) is reserved heroically for the Majolica Church & Bell Dome!
    # (x, z_base, w, d, h, yaw_deg, stucco_idx, roof_type, has_balcony)
    # stucco indices: 0=terracotta, 1=ochre, 2=lemon, 3=coral, 4=skyblue, 5=cream
    villa_specs = [
        # === TIER 1 (Lower Coastal Cliff Villas overlooking turquoise sea & promenade) ===
        (-3.95, 2.38, 1.18, 0.96, 1.32,  +8.0, 0, "gable", True),   # Terracotta left sea-villa
        (-2.65, 2.52, 1.12, 0.92, 1.48,  -5.0, 2, "shed",  True),   # Lemon-cream tall townhouse
        (-1.42, 2.48, 1.08, 0.94, 1.24,  +4.0, 3, "gable", True),   # Soft rose-coral cottage
        (+0.38, 2.68, 1.16, 0.94, 1.36,  -6.0, 4, "gable", True),   # Dusty sky-blue villa above promenade
        (+1.72, 2.75, 1.10, 0.90, 1.28,  +5.0, 1, "shed",  True),   # Warm ochre villa

        # === TIER 2 (Mid-Cliff Clustered Terraces) ===
        (-3.75, 3.62, 1.14, 0.90, 1.30,  -4.0, 5, "shed",  True),   # Warm ivory-cream villa
        (-2.35, 3.75, 1.22, 0.92, 1.42,  +6.0, 3, "gable", True),   # Rose-coral hero mid-villa
        (-0.88, 3.68, 1.12, 0.90, 1.35,  -7.0, 1, "gable", True),   # Warm golden ochre
        (+0.85, 3.85, 1.16, 0.88, 1.26,  +4.0, 0, "shed",  True),   # Terracotta orange
        (+3.55, 3.68, 1.08, 0.88, 1.34,  -8.0, 2, "gable", True),   # Sunny lemon villa on right bluff

        # === TIER 3 (Upper Hillside Flanking the Majolica Church Square) ===
        (-3.25, 4.78, 1.06, 0.86, 1.24,  +5.0, 4, "gable", True),   # Dusty sky-blue upper villa
        (-1.82, 4.96, 1.18, 0.88, 1.34,  -4.0, 0, "gable", True),   # Rich terracotta upper-left
        (-0.35, 4.86, 1.10, 0.86, 1.22,  +6.0, 5, "shed",  True),   # Cream hillside villa beside church stair
        (+3.78, 4.72, 0.96, 0.84, 1.18, -10.0, 3, "shed",  False),  # Coral companion cottage right of church

        # === TIER 4 (Crowning Ridge Cottage framing the Sunset Sky Arch!) ===
        (-1.55, 5.92, 1.04, 0.82, 1.06,  +3.0, 2, "gable", True),   # High sunny lemon crown villa!
    ]

    for vx, vz, vw, vd, vh, yaw, s_idx, rtype, has_bal in villa_specs:
        # Anchor Y directly onto the sculpted cliff surface (embedded firmly back into the rock!)
        vy = cliff_front_y(vx, vz) + vd * 0.24
        anchor = _add_mediterranean_villa(
            bm,
            Vector((vx, vy, vz)),
            vw, vd, vh, yaw, s_idx,
            roof_type=rtype,
            has_balcony=has_bal,
            has_chimney=(rng.random() > 0.3),
            rng=rng,
        )
        eave_anchors.append(anchor)

    _finish_obj(
        "Amalfi_Cliff_Villas",
        bm,
        col,
        [
            mats["stucco_terracotta"], mats["stucco_ochre"], mats["stucco_lemon"],
            mats["stucco_coral"], mats["stucco_skyblue"], mats["stucco_cream"],
            mats["terracotta_roof"], mats["limestone_pale"], mats["shutter_green"],
            mats["window_glow"], mats["wrought_iron"], mats["whitewash"], mats["bougainvillea"],
        ],
        smooth=False,
    )
    return eave_anchors


def _build_majolica_church_and_dome(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> Vector:
    """Iconic Amalfi / Positano Majolica-tiled yellow-and-cobalt church bell dome perched heroically on the upper-right cliff!"""
    cx = +2.38
    cz = 4.76
    cy = cliff_front_y(cx, cz) + 0.34
    base = Vector((cx, cy, cz))

    # 1. Cream-and-Whitewash Church Nave, Arched Facade & Campanile Bell Tower
    bm = bmesh.new()
    # mat 0: stucco_cream, mat 1: whitewash, mat 2: limestone_pale, mat 3: terracotta_roof,
    # mat 4: window_glow, mat 5: brass_aged (bell & cross), mat 6: shutter_green

    # Deep stone headland plinth anchored into cliff
    _add_box(bm, base + Vector((0.0, 0.14, -0.68)), (1.82, 1.38, 1.48), mat_idx=2, bevel_w=0.03)
    # Church nave body
    _add_box(bm, base + Vector((0.0, 0.08, 0.56)), (1.56, 1.12, 1.12), mat_idx=0, bevel_w=0.025)
    # Whitewashed decorative pediment facade facing front (-Y)
    _add_box(bm, base + Vector((0.0, -0.49, 0.56)), (1.38, 0.08, 1.06), mat_idx=1, bevel_w=0.015)
    # Warm glowing rose window + arched double church doors
    _add_cyl(bm, base + Vector((0.0, -0.54, 0.80)), base + Vector((0.0, -0.48, 0.80)), 0.16, 0.16, segs=18, mat_idx=4)
    _add_box(bm, base + Vector((0.0, -0.535, 0.28)), (0.34, 0.06, 0.50), mat_idx=6, bevel_w=0.01)
    # Twin classical pilasters framing church facade
    for px in (-0.54, +0.54):
        _add_box(bm, base + Vector((px, -0.53, 0.56)), (0.12, 0.09, 1.08), mat_idx=1, bevel_w=0.01)
    # Terracotta nave side roof cornice
    _add_box(bm, base + Vector((0.0, 0.08, 1.14)), (1.68, 1.24, 0.09), mat_idx=3, bevel_w=0.015)

    # Octagonal whitewashed drum base supporting the Majolica Dome!
    drum_z0 = cz + 1.16
    drum_z1 = drum_z0 + 0.44
    _add_cyl(bm, Vector((cx, cy + 0.04, drum_z0)), Vector((cx, cy + 0.04, drum_z1)), 0.58, 0.56, segs=8, mat_idx=1)
    # Small warm glowing oculus windows around octagonal drum
    for k in range(8):
        a = k * (math.pi / 4.0) - math.pi * 0.5
        if math.sin(a) < 0.35:  # visible front/side facets
            wx = cx + math.cos(a) * 0.55
            wy = cy + 0.04 + math.sin(a) * 0.55
            _add_sphere(bm, Vector((wx, wy, 0.5 * (drum_z0 + drum_z1))), (0.075, 0.075, 0.10), sub=1, mat_idx=4)

    # Slender Bell Campanile Tower tucked right beside the dome (X = cx - 0.78)!
    tx, ty = cx - 0.82, cy + 0.06
    _add_box(bm, Vector((tx, ty, cz + 0.88)), (0.50, 0.50, 1.76), mat_idx=0, bevel_w=0.02)
    # Open arched belfry chamber (4 corner piers + hanging bronze church bell!)
    bz0 = cz + 1.76
    for dx in (-0.18, +0.18):
        for dy in (-0.18, +0.18):
            _add_box(bm, Vector((tx + dx, ty + dy, bz0 + 0.24)), (0.11, 0.11, 0.48), mat_idx=1)
    # Warm bell chamber glow + bronze bell hanging inside!
    _add_cyl(bm, Vector((tx, ty, bz0 + 0.18)), Vector((tx, ty, bz0 + 0.38)), 0.10, 0.045, segs=12, mat_idx=5)
    # Campanile pyramidal cap & brass finial cross
    _add_box(bm, Vector((tx, ty, bz0 + 0.51)), (0.56, 0.56, 0.07), mat_idx=1, bevel_w=0.01)
    _add_cyl(bm, Vector((tx, ty, bz0 + 0.54)), Vector((tx, ty, bz0 + 0.84)), 0.24, 0.02, segs=4, mat_idx=3)

    # Lantern cupola & gilded brass cross crowning the Majolica Dome!
    dome_top_z = drum_z1 + 0.78
    _add_cyl(bm, Vector((cx, cy + 0.04, dome_top_z - 0.04)), Vector((cx, cy + 0.04, dome_top_z + 0.22)), 0.14, 0.12, segs=8, mat_idx=1)
    _add_cyl(bm, Vector((cx, cy + 0.04, dome_top_z + 0.22)), Vector((cx, cy + 0.04, dome_top_z + 0.36)), 0.15, 0.02, segs=8, mat_idx=5)
    # Tiny gilded cross
    _add_box(bm, Vector((cx, cy + 0.04, dome_top_z + 0.46)), (0.032, 0.032, 0.22), mat_idx=5)
    _add_box(bm, Vector((cx, cy + 0.04, dome_top_z + 0.49)), (0.14, 0.032, 0.032), mat_idx=5)

    _finish_obj(
        "Amalfi_Church_BellTower",
        bm,
        col,
        [mats["stucco_cream"], mats["whitewash"], mats["limestone_pale"], mats["terracotta_roof"], mats["window_glow"], mats["brass_aged"], mats["shutter_green"]],
        smooth=True,
    )

    # 2. Separate UV-Mapped Glazed Yellow-and-Cobalt Majolica Tile Dome!
    bm_dome = bmesh.new()
    uv_d = bm_dome.loops.layers.uv.verify()
    n_seg, n_ring = 28, 14
    dome_r = 0.59
    dome_h = 0.80
    rings = []
    for j in range(n_ring + 1):
        v = j / n_ring
        # Classic Positano slightly-pointed Baroque majolica cupola profile!
        phi = v * (math.pi * 0.5)
        rad = dome_r * (math.cos(phi) ** 0.86) * (1.0 + 0.06 * math.sin(phi * 2.0))
        z = drum_z1 + dome_h * (math.sin(phi) ** 0.92)
        ring = []
        for i in range(n_seg + 1):
            u = i / n_seg
            a = u * 2.0 * math.pi
            ring.append(bm_dome.verts.new((cx + math.cos(a) * rad, cy + 0.04 + math.sin(a) * rad, z)))
        rings.append(ring)

    for j in range(n_ring):
        v0, v1 = j / n_ring, (j + 1) / n_ring
        for i in range(n_seg):
            u0, u1 = i / n_seg, (i + 1) / n_seg
            f = bm_dome.faces.new((rings[j][i], rings[j][i + 1], rings[j + 1][i + 1], rings[j + 1][i]))
            f.loops[0][uv_d].uv = (u0 * 2.0, v0)
            f.loops[1][uv_d].uv = (u1 * 2.0, v0)
            f.loops[2][uv_d].uv = (u1 * 2.0, v1)
            f.loops[3][uv_d].uv = (u0 * 2.0, v1)

    _finish_obj("Amalfi_Majolica_Dome", bm_dome, col, mats["majolica_dome"], smooth=True)
    return base + Vector((-0.55, -0.52, 0.95))


def _build_winding_stone_staircases(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Continuous switchback whitewashed stone staircases descending from the upper church square straight down to the coastal promenade!"""
    bm = bmesh.new()
    # mat 0: whitewash (steps & parapets), mat 1: limestone_pale (treads & retaining wall), mat 2: bulb_glow (tiny wall sconces)

    # Waypoints (x, z) tracing a charming zig-zag Amalfi stepped alley from Church terrace down to Promenade (Z = PROM_Z)!
    waypoints = [
        (+1.75, 4.78),  # Church square landing
        (+0.30, 4.35),
        (-0.15, 3.72),  # Mid-cliff terrace landing
        (+0.78, 3.22),
        (-0.22, 2.75),  # Lower coastal terrace switchback
        (+1.32, 2.04),  # Connects right into Promenade beach-stair plaza!
    ]

    for idx in range(len(waypoints) - 1):
        x0, z0 = waypoints[idx]
        x1, z1 = waypoints[idx + 1]
        y0 = cliff_front_y(x0, z0) - 0.14
        y1 = cliff_front_y(x1, z1) - 0.14
        p_start = Vector((x0, y0, z0))
        p_end = Vector((x1, y1, z1))
        n_steps = 11
        for k in range(n_steps):
            t = (k + 0.5) / n_steps
            p = p_start.lerp(p_end, t)
            sx, sy, sz = p.x, p.y, p.z
            dx = (x1 - x0) / n_steps
            # Solid stone stair tread + retaining support fusing cleanly into cliff
            _add_box(bm, Vector((sx, sy + 0.14, sz - 0.24)), (abs(dx) + 0.18, 0.54, 0.46), mat_idx=1, bevel_w=0.01)
            _add_box(bm, Vector((sx, sy - 0.02, sz)), (abs(dx) + 0.12, 0.36, 0.075), mat_idx=0, bevel_w=0.010)

        # Smooth continuous sloped whitewashed parapet wall & coping rail along each flight (NO castle teeth!)
        flight_vec = p_end - p_start
        flight_len = flight_vec.length
        flight_mid = (p_start + p_end) * 0.5
        dir_n = flight_vec.normalized()
        rot_f = Vector((1, 0, 0)).rotation_difference(dir_n).to_matrix().to_4x4()
        _add_box(bm, flight_mid + Vector((0, -0.20, 0.12)), (flight_len + 0.14, 0.085, 0.26), rot_mat=rot_f, mat_idx=0, bevel_w=0.012)
        _add_box(bm, flight_mid + Vector((0, -0.20, 0.26)), (flight_len + 0.16, 0.115, 0.045), rot_mat=rot_f, mat_idx=1, bevel_w=0.008)
        # Warm golden mini stair sconce lantern on landing pier!
        _add_box(bm, p_start + Vector((0, -0.20, 0.16)), (0.14, 0.14, 0.34), mat_idx=0, bevel_w=0.012)
        _add_sphere(bm, p_start + Vector((0, -0.20, 0.38)), (0.042, 0.042, 0.052), sub=1, mat_idx=2)

    # Charming stone vaulted seaside archway under Tier 1 right promenade transition
    arch_c = Vector((+2.85, cliff_front_y(2.85, 2.55) - 0.05, PROM_Z + 0.52))
    for side in (-0.42, +0.42):
        _add_box(bm, arch_c + Vector((side, 0.0, 0.0)), (0.24, 0.48, 1.04), mat_idx=1, bevel_w=0.015)
    _add_box(bm, arch_c + Vector((0.0, 0.0, 0.56)), (1.14, 0.52, 0.22), mat_idx=0, bevel_w=0.02)

    _finish_obj("Cliff_Whitewashed_Staircases", bm, col, [mats["whitewash"], mats["limestone_pale"], mats["bulb_glow"]], smooth=True)


def _build_bougainvillea_and_cypresses(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Overflowing vivid magenta bougainvillea cascades draping over cliff terraces + slender Mediterranean Italian cypresses!"""
    rng = random.Random(888)
    bm_boug = bmesh.new()
    # mat 0: lemon_foliage (lush vine leaves), mat 1: bougainvillea (vivid magenta flower clusters!)

    # 10 rich cascading trails spilling down walls, stairways & villa terraces!
    cascades = [
        # (start_x, start_z, len_x, drop_z, density)
        (-3.35, 3.65, +0.45, 0.85, 16),
        (-2.05, 4.95, +0.35, 0.92, 18),
        (-1.05, 3.72, -0.35, 0.88, 17),
        (+0.05, 4.82, +0.42, 0.95, 18),
        (+1.42, 4.78, -0.32, 0.92, 19),  # Cascading beside church terrace!
        (+1.15, 3.55, +0.40, 0.85, 16),
        (+3.10, 4.68, +0.32, 0.88, 16),
        (+2.45, 2.95, +0.48, 0.72, 15),
        (-2.90, 2.55, +0.38, 0.70, 14),
        (-0.55, 2.75, +0.45, 0.74, 15),
    ]
    for sx, sz, dx, dz, count in cascades:
        for k in range(int(count * 1.45)):
            t = k / max(1, int(count * 1.45) - 1)
            px = sx + dx * t + rng.uniform(-0.18, 0.18)
            pz = sz - dz * t + rng.uniform(-0.10, 0.10)
            py = cliff_front_y(px, pz) - rng.uniform(0.08, 0.24)
            # Delicate organic leafy vine tufts
            rg = rng.uniform(0.055, 0.095)
            _add_sphere(bm_boug, Vector((px, py + 0.035, pz)), (rg * 1.25, rg * 0.9, rg * 0.85), sub=1, mat_idx=0)
            # 3-4 lacy vivid magenta bougainvillea petal sprays!
            for _ in range(3):
                rb = rng.uniform(0.036, 0.068)
                off = Vector((rng.uniform(-0.11, 0.11), -rng.uniform(0.02, 0.08), rng.uniform(-0.09, 0.09)))
                _add_sphere(bm_boug, Vector((px, py, pz)) + off, (rb * 1.15, rb * 0.85, rb * 0.95), sub=1, mat_idx=1)

    _finish_obj("Cliff_Bougainvillea_Cascades", bm_boug, col, [mats["lemon_foliage"], mats["bougainvillea"]], smooth=False)

    # Slender Mediterranean Italian Cypresses with finely tufted spire crowns!
    bm_cyp = bmesh.new()
    # mat 0: cypress_foliage, mat 1: wood_teak (trunk)
    cypress_spots = [
        (-4.38, 3.25, 1.35),
        (-3.12, 4.95, 1.50),
        (-2.55, 5.75, 1.40),
        (-0.78, 5.88, 1.55),
        (+0.72, 5.45, 1.48),
        (+3.42, 5.38, 1.45),
        (+4.22, 4.18, 1.30),
        (-4.20, 2.20, 1.15),
    ]
    for cx, cz, ch in cypress_spots:
        cy = cliff_front_y(cx, cz) + 0.02
        _add_cyl(bm_cyp, Vector((cx, cy, cz - 0.30)), Vector((cx, cy, cz + ch * 0.35)), 0.050, 0.030, segs=8, mat_idx=1)
        # Tapered sculpted cypress needle spire + 24 organic surface tufts!
        _add_cyl(bm_cyp, Vector((cx, cy, cz + 0.16)), Vector((cx, cy, cz + ch)), 0.18 * (ch / 1.4), 0.025, segs=10, mat_idx=0)
        for k in range(26):
            u = k / 25.0
            a = k * 2.39996
            env = (0.18 * math.sin(u * math.pi * 0.88 + 0.20) + 0.025) * (ch / 1.4)
            rx = math.cos(a) * env * 0.55
            ry = math.sin(a) * env * 0.55
            rad = rng.uniform(0.055, 0.105) * (1.0 - 0.55 * u) * (ch / 1.4)
            _add_sphere(
                bm_cyp,
                Vector((cx + rx, cy + ry, cz + 0.16 + u * (ch - 0.16))),
                (rad * 0.95, rad * 0.95, rad * 1.55),
                sub=1,
                mat_idx=0,
            )

    _finish_obj("Cliff_Italian_Cypresses", bm_cyp, col, [mats["cypress_foliage"], mats["wood_teak"]], smooth=False)


def _build_cliff_string_lights(col: bpy.types.Collection, mats: dict[str, bpy.types.Material], anchors: list[Vector], church_anchor: Vector) -> None:
    """Separate animation-ready `Cliff_String_Lights`: warm glowing festival catenary fairy light strands across cliff alleys!"""
    bm = bmesh.new()
    # mat 0: wire_dark, mat 1: bulb_glow

    # Pick charming cross-alley catenary spans between villa eaves, staircase & church square!
    spans = [
        (anchors[0], anchors[1]),
        (anchors[1], anchors[2]),
        (anchors[2], anchors[3]),
        (anchors[3], anchors[4]),
        (anchors[5], anchors[6]),
        (anchors[6], anchors[7]),
        (anchors[7], anchors[8]),
        (anchors[8], church_anchor),
        (anchors[11], anchors[12]),
        (anchors[12], church_anchor),
        # Drape festive strand cleanly to left corner of Gelato kiosk roof (NEVER crossing in front of 'GELATO · 柠檬海岸'!)
        (anchors[4], Vector((+2.92, +1.05, PROM_Z + 1.58))),
    ]

    for p0, p1 in spans:
        # Pull strand slightly proud of walls (-0.12 in Y) so bulbs shine unobstructed!
        a = p0 + Vector((0.0, -0.14, 0.02))
        b = p1 + Vector((0.0, -0.14, 0.02))
        dist = (b - a).length
        sag = min(0.36, 0.14 + 0.09 * dist)
        n_seg = 12
        prev = a
        for k in range(1, n_seg + 1):
            t = k / n_seg
            cur = a.lerp(b, t) - Vector((0.0, 0.0, sag * math.sin(math.pi * t)))
            _add_cyl(bm, prev, cur, 0.009, 0.009, segs=6, mat_idx=0)
            if k < n_seg and (k % 2 == 1):
                # Warm golden hanging fairy bulb!
                bulb_p = cur - Vector((0.0, 0.0, 0.045))
                _add_cyl(bm, cur, bulb_p + Vector((0, 0, 0.02)), 0.008, 0.012, segs=6, mat_idx=0)
                _add_sphere(bm, bulb_p, (0.036, 0.036, 0.044), sub=1, mat_idx=1)
            prev = cur

    _finish_obj("Cliff_String_Lights", bm, col, [mats["wire_dark"], mats["bulb_glow"]], smooth=True)


def _build_coastal_seagulls(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Separate animation-ready `Coastal_Seagulls`: 5 sculpted white-and-slate seagulls soaring gracefully across the open suitcase!"""
    bm = bmesh.new()
    # mat 0: seagull_white, mat 1: seagull_slate (wingtips), mat 2: scooter_yellow (beak)

    gull_specs = [
        # (pos, scale, yaw_deg, bank_deg, flap_deg) — all 5 gracefully framed inside the open suitcase volume!
        (Vector((-2.65, +0.55, 5.85)), 1.05,  -32.0,  14.0,  16.0),
        (Vector((-1.25, -0.25, 6.48)), 0.92,  -18.0, -10.0, -12.0),
        (Vector((+0.45, +0.95, 6.75)), 0.88,  -45.0,  12.0,  20.0),
        (Vector((-2.75, -0.55, 5.10)), 0.94,  +18.0, -14.0,   8.0),
        (Vector((+1.55, -0.45, 5.72)), 0.82, -145.0,  10.0,  14.0),
    ]

    for pos, sc, yaw, bank, flap in gull_specs:
        rot = (
            Matrix.Rotation(math.radians(yaw), 4, "Z")
            @ Matrix.Rotation(math.radians(bank), 4, "X")
        )

        def tw(v: Vector) -> Vector:
            return pos + (rot @ (v * sc))

        # Streamlined teardrop seagull body & tail fan
        _add_sphere(bm, tw(Vector((0.0, 0.0, 0.0))), (0.17 * sc, 0.055 * sc, 0.052 * sc), sub=2, rot_mat=rot, mat_idx=0)
        _add_sphere(bm, tw(Vector((0.15, 0.0, 0.02))), (0.058 * sc, 0.042 * sc, 0.044 * sc), sub=2, rot_mat=rot, mat_idx=0)
        # Golden beak
        _add_cyl(bm, tw(Vector((0.19, 0.0, 0.015))), tw(Vector((0.26, 0.0, 0.008))), 0.016 * sc, 0.004 * sc, segs=6, mat_idx=2)
        # Tail fan
        _add_box(bm, tw(Vector((-0.18, 0.0, 0.005))), (0.11 * sc, 0.095 * sc, 0.016 * sc), rot_mat=rot, mat_idx=0)

        # Classic arched gull M-wings (inner white forearm + outer swept slate-tipped primaries!)
        for side in (-1.0, 1.0):
            r_in = rot @ Matrix.Rotation(math.radians(side * (18.0 + flap)), 4, "X") @ Matrix.Rotation(math.radians(-side * 10.0), 4, "Z")
            _add_box(bm, tw(Vector((0.02, side * 0.15, 0.045))), (0.11 * sc, 0.28 * sc, 0.020 * sc), rot_mat=r_in, mat_idx=0, bevel_w=0.004 * sc)
            r_out = rot @ Matrix.Rotation(math.radians(-side * (12.0 - flap * 0.4)), 4, "X") @ Matrix.Rotation(math.radians(-side * 24.0), 4, "Z")
            _add_box(bm, tw(Vector((-0.03, side * 0.36, 0.065))), (0.085 * sc, 0.26 * sc, 0.015 * sc), rot_mat=r_out, mat_idx=1, bevel_w=0.003 * sc)

    _finish_obj("Coastal_Seagulls", bm, col, [mats["seagull_white"], mats["seagull_slate"], mats["scooter_yellow"]], smooth=True)


def build_cliff_village(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    _build_terraced_cliff_bedrock(col, mats)
    eave_anchors = _build_pastel_cliff_villas(col, mats)
    church_anchor = _build_majolica_church_and_dome(col, mats)
    _build_winding_stone_staircases(col, mats)
    _build_bougainvillea_and_cypresses(col, mats)
    _build_cliff_string_lights(col, mats, eave_anchors, church_anchor)
    _build_coastal_seagulls(col, mats)
