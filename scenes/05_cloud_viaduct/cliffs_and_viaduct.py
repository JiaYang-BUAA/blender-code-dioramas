"""Twin Floating Stratified Alpine Cliff Abutments, 3-Span Hollow Stone Arch Viaduct,
Carved Tunnel Portal ('云崖隧道 · NO.3'), Track Permanent Way, Telegraph Line,
Layered Needle-Frond Alpine Pines & Plunging Waterfall ('Cliff_Waterfall')
for Diorama #16 (Round 2 Refined).

Round 2 Refinements:
- Higher-resolution stratified granite cliffs (rings=20, segs=24, subdiv=3 crags) with crisp
  layered rock ledges & ZERO low-poly stretched triangles!
- Pier crag footings & lower cliff spires sculpted gracefully (no stubby brown nubs poking out
  beneath clouds!).
- Fixed Left Tunnel Portal plaque ('云崖隧道 · NO.3'): removed clipping stone bastion, mounted
  the carved stone plaque cleanly protruding on a molded pediment keystone crest visible razor-sharp
  in BOTH hero and alt!
- Replaced chunky rounded pine blobs with sweeping multi-tiered scalloped conifer frond sprays!
- Refined waterfall with smooth rounded spill crest from a mossy mountain stream lip + sparkling mist!
- Refined refuge bay gas lamp offsets on Pier R so locomotive driving wheels shine 100% unobstructed in close1!
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

DECK_Z = 3.25
BALLAST_TOP_Z = 3.35
SLEEPER_TOP_Z = 3.40
RAIL_TOP_Z = 3.47
TRACK_GAUGE = 0.68

ARCH_SPRING_Z = 1.50
ARCH_RADIUS = 1.08
ARCH_CENTERS_X = (-2.72, 0.0, 2.72)
PIER_CENTERS_X = (-1.36, 1.36)
LEFT_ABUT_X = -3.80
RIGHT_ABUT_X = 3.80
BRIDGE_HALF_Y = 0.94


def _link_mesh(
    name: str,
    bm: bmesh.types.BMesh,
    col: bpy.types.Collection,
    mats: list[bpy.types.Material],
    smooth: bool | None = False,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth is not None:
        for f in bm.faces:
            f.smooth = smooth
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _add_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_idx: int = 0,
    rot_euler: tuple[float, float, float] | None = None,
    bevel: float = 0.0,
    smooth: bool = False,
) -> None:
    mat = Matrix.Translation(center)
    if rot_euler is not None:
        rot_m = (
            Matrix.Rotation(rot_euler[2], 4, "Z")
            @ Matrix.Rotation(rot_euler[1], 4, "Y")
            @ Matrix.Rotation(rot_euler[0], 4, "X")
        )
        mat = mat @ rot_m
    mat = mat @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    vset = set(res["verts"])
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        res_b = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            offset_type="OFFSET",
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        for f in res_b.get("faces", []):
            f.material_index = mat_idx
            f.smooth = smooth


def _add_cylinder(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float,
    segments: int = 12,
    mat_idx: int = 0,
    cap_ends: bool = True,
    smooth: bool = False,
) -> None:
    vec = p1 - p0
    length = vec.length
    if length < 1e-5:
        return
    mid = (p0 + p1) * 0.5
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
    mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=mat,
    )
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            # Keep end caps flat while smoothing curved barrel sides when smooth=True!
            if smooth:
                f.smooth = (len(f.verts) == 4)
            else:
                f.smooth = False


def _add_plaque_quad(
    name: str,
    center: Vector,
    normal: Vector,
    width: float,
    height: float,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    frame_mat: bpy.types.Material,
    thickness: float = 0.08,
    frame_border: float = 0.045,
) -> bpy.types.Object:
    """Create a 3D framed plaque slab with guaranteed outward normal and un-mirrored UVs."""
    n = normal.normalized()
    up = Vector((0.0, 0.0, 1.0))
    right = up.cross(n).normalized()
    up = n.cross(right).normalized()

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    hw = width * 0.5 + frame_border
    hh = height * 0.5 + frame_border
    front_z = -0.008
    back_z = -thickness

    pts_f = [
        center - right * hw - up * hh + n * front_z,
        center + right * hw - up * hh + n * front_z,
        center + right * hw + up * hh + n * front_z,
        center - right * hw + up * hh + n * front_z,
    ]
    pts_b = [
        center - right * hw - up * hh + n * back_z,
        center + right * hw - up * hh + n * back_z,
        center + right * hw + up * hh + n * back_z,
        center - right * hw + up * hh + n * back_z,
    ]
    vf = [bm.verts.new(p) for p in pts_f]
    vb = [bm.verts.new(p) for p in pts_b]
    for f in (
        bm.faces.new((vf[0], vf[1], vf[2], vf[3])),
        bm.faces.new((vb[3], vb[2], vb[1], vb[0])),
        bm.faces.new((vb[0], vb[1], vf[1], vf[0])),
        bm.faces.new((vb[1], vb[2], vf[2], vf[1])),
        bm.faces.new((vb[2], vb[3], vf[3], vf[2])),
        bm.faces.new((vb[3], vb[0], vf[0], vf[3])),
    ):
        f.material_index = 1

    qw = width * 0.5
    qh = height * 0.5
    qpts = [
        center - right * qw - up * qh + n * 0.006,
        center + right * qw - up * qh + n * 0.006,
        center + right * qw + up * qh + n * 0.006,
        center - right * qw + up * qh + n * 0.006,
    ]
    qv = [bm.verts.new(p) for p in qpts]
    qf = bm.faces.new((qv[0], qv[1], qv[2], qv[3]))
    qf.material_index = 0
    for loop, uv in zip(qf.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv

    return _link_mesh(name, bm, col, [mat, frame_mat], smooth=False)


def _add_faceted_rock_crag(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    seed: int,
    mat_idx: int = 0,
    subdiv: int = 3,
    taper_bottom: float = 0.42,
    flat_top_z: float | None = None,
    strata_amp: float = 0.14,
) -> None:
    """Create a finely sculpted stratified alpine granite boulder/crag tapering organically downward."""
    rng = random.Random(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    verts = res["verts"]
    vset = set(verts)

    p1 = rng.uniform(0.0, 6.28)
    p2 = rng.uniform(0.0, 6.28)
    p3 = rng.uniform(0.0, 6.28)
    cx, cy, cz = center
    rx, ry, rz = radii

    for v in verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        ang_n = (
            0.15 * math.sin(x * 3.4 + p1) * math.cos(y * 2.9 + p2)
            + 0.10 * math.sin(z * 6.2 + p3)
            + 0.07 * math.cos((x - y) * 5.2 + p1)
            + 0.045 * math.sin((x + y + z) * 9.5 + p2)
        )
        strata = strata_amp * math.sin(z * 9.5 + p2)
        radial_mod = 1.0 + ang_n + strata

        if z < 0.0:
            t = min(1.0, -z)
            taper = 1.0 - (1.0 - taper_bottom) * (t ** 1.35)
        else:
            taper = 1.0 - 0.12 * (z ** 1.5)

        wx = cx + x * rx * radial_mod * taper
        wy = cy + y * ry * radial_mod * taper
        wz = cz + z * rz * (1.0 + 0.08 * ang_n)

        if flat_top_z is not None and wz > flat_top_z:
            wz = flat_top_z + (wz - flat_top_z) * 0.10

        v.co = Vector((wx, wy, wz))

    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _add_tapered_cliff_spire(
    bm: bmesh.types.BMesh,
    top_center: tuple[float, float, float],
    bot_center: tuple[float, float, float],
    top_rx: float,
    top_ry: float,
    bot_rx: float,
    bot_ry: float,
    rings: int = 20,
    segs: int = 24,
    seed: int = 1,
    mat_idx: int = 0,
    carve_track_notch: bool = False,
) -> None:
    """High-resolution stratified granite cliff spire with realistic horizontal rock shelves
    and fractured vertical cleavage, tapering organically into jagged alpine crag roots."""
    rng = random.Random(seed)
    p1 = rng.uniform(0.0, 6.28)
    p2 = rng.uniform(0.0, 6.28)
    p3 = rng.uniform(0.0, 6.28)
    tc = Vector(top_center)
    bc = Vector(bot_center)

    ring_verts: list[list[bmesh.types.BMVert]] = []
    for ri in range(rings + 1):
        t = ri / float(rings)
        c = tc.lerp(bc, t)
        taper = (1.0 - t) ** 0.72 if t < 0.96 else 0.06
        rx = bot_rx + (top_rx - bot_rx) * taper
        ry = bot_ry + (top_ry - bot_ry) * taper
        if ri == rings:
            rx *= 0.24
            ry *= 0.24
        # Crisp horizontal rock bedding terraces
        ledge = 1.0 + 0.10 * math.sin(t * math.pi * 7.5 + p1) + 0.05 * math.cos(t * math.pi * 15.0 + p3)

        rv: list[bmesh.types.BMVert] = []
        for si in range(segs):
            ang = 2.0 * math.pi * si / float(segs)
            ca, sa = math.cos(ang), math.sin(ang)
            crag = (
                1.0
                + 0.15 * math.cos(3.0 * ang + t * 2.2 + p1)
                + 0.09 * math.sin(5.0 * ang - t * 3.4 + p2)
                + 0.055 * math.cos(8.0 * ang + t * 4.5 + p3)
                + 0.03 * math.sin(11.0 * ang + p1)
            )
            px = c.x + ca * rx * crag * ledge
            py = c.y + sa * ry * crag * ledge
            pz = c.z + 0.06 * math.sin(5.0 * ang + p2) * (1.0 - t)

            if carve_track_notch and pz > DECK_Z - 0.04 and abs(py) < 0.86:
                pz = DECK_Z - 0.04

            rv.append(bm.verts.new((px, py, pz)))
        ring_verts.append(rv)

    for ri in range(rings):
        r0 = ring_verts[ri]
        r1 = ring_verts[ri + 1]
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
            f.material_index = mat_idx

    top_v = bm.verts.new(tc + Vector((0.0, 0.0, 0.05)))
    if carve_track_notch and top_v.co.z > DECK_Z - 0.04 and abs(top_v.co.y) < 0.86:
        top_v.co.z = DECK_Z - 0.04
    for si in range(segs):
        sn = (si + 1) % segs
        bm.faces.new((top_v, ring_verts[0][sn], ring_verts[0][si])).material_index = mat_idx

    bot_v = bm.verts.new(bc + Vector((0.0, 0.0, -0.14)))
    for si in range(segs):
        sn = (si + 1) % segs
        bm.faces.new((bot_v, ring_verts[-1][si], ring_verts[-1][sn])).material_index = mat_idx


def build_twin_floating_cliffs(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Build Left & Right Separate Floating Stratified Alpine Granite Cliff Abutments
    plus 2 isolated rocky chasm crag footings beneath Piers L & R (ZERO solid center base!)."""
    # ---------------- LEFT CLIFF BLUFF (X in [-6.95, -3.80]) ----------------
    bm_l = bmesh.new()

    _add_tapered_cliff_spire(
        bm_l,
        top_center=(-5.38, 0.05, DECK_Z - 0.02),
        bot_center=(-5.58, 0.14, -3.15),
        top_rx=1.56,
        top_ry=1.68,
        bot_rx=0.46,
        bot_ry=0.48,
        rings=20,
        segs=24,
        seed=101,
        mat_idx=0,
        carve_track_notch=True,
    )
    _add_tapered_cliff_spire(
        bm_l,
        top_center=(-5.68, 0.86, 6.45),
        bot_center=(-5.85, 0.96, -2.55),
        top_rx=1.22,
        top_ry=1.08,
        bot_rx=0.38,
        bot_ry=0.35,
        rings=20,
        segs=24,
        seed=102,
        mat_idx=0,
    )
    _add_faceted_rock_crag(
        bm_l,
        center=(-5.78, 0.10, 5.88),
        radii=(1.08, 1.05, 0.90),
        seed=103,
        mat_idx=0,
        subdiv=3,
        taper_bottom=0.58,
    )
    _add_faceted_rock_crag(
        bm_l,
        center=(-6.28, -0.32, 4.92),
        radii=(0.72, 0.92, 1.32),
        seed=104,
        mat_idx=0,
        subdiv=3,
        taper_bottom=0.46,
    )
    # Front-left waterfall shoulder bluff with carved mossy stream notch at Z ~ 3.68
    _add_tapered_cliff_spire(
        bm_l,
        top_center=(-5.48, -1.24, 3.68),
        bot_center=(-5.64, -1.06, -2.90),
        top_rx=0.98,
        top_ry=0.66,
        bot_rx=0.30,
        bot_ry=0.26,
        rings=20,
        segs=24,
        seed=105,
        mat_idx=0,
    )
    # Flanking mossy rocks framing the waterfall stream lip (left & right of X = -5.38!)
    _add_faceted_rock_crag(bm_l, (-5.84, -1.48, 3.82), (0.36, 0.34, 0.32), seed=131, mat_idx=0, subdiv=3)
    _add_faceted_rock_crag(bm_l, (-4.96, -1.50, 3.78), (0.34, 0.32, 0.30), seed=132, mat_idx=0, subdiv=3)

    # Wet dark granite rock chute directly behind plunging waterfall
    _add_tapered_cliff_spire(
        bm_l,
        top_center=(-5.38, -1.66, 3.55),
        bot_center=(-5.44, -1.54, -2.35),
        top_rx=0.40,
        top_ry=0.22,
        bot_rx=0.22,
        bot_ry=0.14,
        rings=16,
        segs=18,
        seed=106,
        mat_idx=1,
    )
    _add_tapered_cliff_spire(
        bm_l,
        top_center=(-6.45, -0.92, 2.85),
        bot_center=(-6.60, -0.76, -2.42),
        top_rx=0.58,
        top_ry=0.52,
        bot_rx=0.18,
        bot_ry=0.16,
        rings=16,
        segs=18,
        seed=107,
        mat_idx=0,
    )
    _add_tapered_cliff_spire(
        bm_l,
        top_center=(-4.25, 1.05, 4.55),
        bot_center=(-4.55, 1.10, -2.30),
        top_rx=0.76,
        top_ry=0.72,
        bot_rx=0.22,
        bot_ry=0.22,
        rings=16,
        segs=18,
        seed=108,
        mat_idx=0,
    )
    # Rock buttress tightly gripping the Left Viaduct Abutment masonry
    _add_tapered_cliff_spire(
        bm_l,
        top_center=(-4.28, -0.04, 2.55),
        bot_center=(-4.58, 0.04, -2.75),
        top_rx=0.74,
        top_ry=1.24,
        bot_rx=0.30,
        bot_ry=0.42,
        rings=18,
        segs=20,
        seed=109,
        mat_idx=0,
    )
    moss_left = [
        ((-5.55, -1.16, 3.68), (0.86, 0.48, 0.14), 120),
        ((-6.18, -0.18, 5.65), (0.72, 0.65, 0.16), 121),
        ((-5.62, 0.88, 6.42), (0.98, 0.84, 0.20), 122),
        ((-4.28, 1.15, 4.55), (0.64, 0.56, 0.15), 123),
        ((-6.36, -0.90, 2.86), (0.48, 0.42, 0.13), 124),
    ]
    for pos, rad, sd in moss_left:
        _add_faceted_rock_crag(bm_l, center=pos, radii=rad, seed=sd, mat_idx=2, subdiv=3, taper_bottom=0.75, strata_amp=0.04)

    # Cleanly carve out the recessed tunnel bore inside left cliff
    for v in bm_l.verts:
        if -6.48 < v.co.x < -4.15 and abs(v.co.y) < 0.88 and 3.24 < v.co.z < 5.42:
            dy = v.co.y
            dz = v.co.z - 4.46
            if v.co.z < 4.46:
                if abs(dy) < 0.90:
                    v.co.y = math.copysign(0.98, dy if abs(dy) > 1e-4 else 1.0)
            else:
                r = math.hypot(dy, dz)
                if r < 0.96:
                    scale = 1.04 / max(r, 0.08)
                    v.co.y = dy * scale
                    v.co.z = 4.46 + dz * scale

    left_cliff_obj = _link_mesh(
        "Left_Cliff_Abutment",
        bm_l,
        col,
        [mats["cliff_rock"], mats["cliff_wet_rock"], mats["moss_turf"]],
        smooth=False,
    )

    # ---------------- RIGHT CLIFF BLUFF (X in [+3.80, +6.95]) ----------------
    bm_r = bmesh.new()

    _add_tapered_cliff_spire(
        bm_r,
        top_center=(5.38, 0.05, DECK_Z - 0.02),
        bot_center=(5.55, 0.10, -3.15),
        top_rx=1.55,
        top_ry=1.42,
        bot_rx=0.44,
        bot_ry=0.44,
        rings=20,
        segs=24,
        seed=201,
        mat_idx=0,
        carve_track_notch=True,
    )
    # SOLID sheer front-right granite cliff rock buttress right behind the Signal Cabin's knee-braces (Y ~ -0.78)!
    _add_tapered_cliff_spire(
        bm_r,
        top_center=(4.90, -0.58, 2.90),
        bot_center=(5.02, -0.58, -2.75),
        top_rx=1.18,
        top_ry=0.58,
        bot_rx=0.38,
        bot_ry=0.28,
        rings=20,
        segs=24,
        seed=202,
        mat_idx=0,
    )
    # Dramatic rocky crag shelf right at Z = 0.7..1.4 under the Signal Cabin knee-brace sockets!
    _add_faceted_rock_crag(
        bm_r,
        center=(4.92, -0.82, 0.92),
        radii=(1.02, 0.56, 0.72),
        seed=232,
        mat_idx=0,
        subdiv=3,
        taper_bottom=0.52,
    )
    _add_tapered_cliff_spire(
        bm_r,
        top_center=(5.58, 1.38, 6.05),
        bot_center=(5.76, 1.25, -2.50),
        top_rx=1.22,
        top_ry=0.88,
        bot_rx=0.38,
        bot_ry=0.32,
        rings=20,
        segs=24,
        seed=203,
        mat_idx=0,
    )
    _add_tapered_cliff_spire(
        bm_r,
        top_center=(6.35, -0.52, 3.45),
        bot_center=(6.46, -0.45, -2.65),
        top_rx=0.68,
        top_ry=0.82,
        bot_rx=0.24,
        bot_ry=0.26,
        rings=16,
        segs=20,
        seed=204,
        mat_idx=0,
        carve_track_notch=True,
    )
    _add_tapered_cliff_spire(
        bm_r,
        top_center=(4.26, 0.14, 2.50),
        bot_center=(4.52, 0.14, -2.75),
        top_rx=0.68,
        top_ry=1.14,
        bot_rx=0.28,
        bot_ry=0.36,
        rings=18,
        segs=20,
        seed=205,
        mat_idx=0,
    )
    _add_faceted_rock_crag(bm_r, (4.55, 1.48, 4.75), (0.82, 0.68, 1.08), seed=206, mat_idx=0, subdiv=3, taper_bottom=0.55)

    moss_right = [
        ((5.58, 1.38, 6.02), (0.95, 0.72, 0.18), 220),
        ((4.55, 1.48, 5.45), (0.68, 0.56, 0.15), 221),
        ((6.38, -0.80, 3.44), (0.56, 0.48, 0.13), 222),
        ((6.25, 0.95, 4.75), (0.62, 0.52, 0.14), 223),
    ]
    for pos, rad, sd in moss_right:
        _add_faceted_rock_crag(bm_r, center=pos, radii=rad, seed=sd, mat_idx=2, subdiv=3, taper_bottom=0.75, strata_amp=0.04)

    for v in bm_r.verts:
        if v.co.x > 3.75 and abs(v.co.y) < 0.84 and v.co.z > DECK_Z - 0.03:
            if v.co.y > 0.0:
                v.co.y = max(v.co.y, 0.92)
            else:
                v.co.z = DECK_Z - 0.04

    right_cliff_obj = _link_mesh(
        "Right_Cliff_Abutment",
        bm_r,
        col,
        [mats["cliff_rock"], mats["cliff_wet_rock"], mats["moss_turf"]],
        smooth=False,
    )

    # ---------------- 2 ISOLATED FLOATING CHASM PIER CRAG FOOTINGS ----------------
    # Tucked organically into the swirling valley cloud bank (Z in [-2.78, -2.02]) so pier footings
    # look solidly anchored in chasm crags without awkward brown spikes poking out beneath the clouds!
    bm_spires = bmesh.new()
    for idx, px in enumerate(PIER_CENTERS_X):
        _add_tapered_cliff_spire(
            bm_spires,
            top_center=(px, 0.0, -2.10),
            bot_center=(px + (0.06 if idx == 0 else -0.06), 0.05, -2.85),
            top_rx=0.68,
            top_ry=1.35,
            bot_rx=0.32,
            bot_ry=0.52,
            rings=12,
            segs=18,
            seed=301 + idx,
            mat_idx=0,
        )
        _add_faceted_rock_crag(
            bm_spires,
            center=(px + (-0.28 if idx == 0 else 0.28), -0.45, -2.28),
            radii=(0.40, 0.44, 0.34),
            seed=311 + idx,
            mat_idx=0,
            subdiv=3,
            taper_bottom=0.55,
        )
    _link_mesh("Chasm_Pier_Rock_Needles", bm_spires, col, [mats["cliff_rock"]], smooth=False)

    return left_cliff_obj, right_cliff_obj


def build_three_span_viaduct(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build the Monumental Three-Span Semicircular Weathered Stone Arch Railway Viaduct."""
    bm = bmesh.new()
    # 0 = viaduct_stone, 1 = voussoir_stone, 2 = dark_coping, 3 = wrought_iron, 4 = lamp_warm

    arch_segs = 28
    half_y = BRIDGE_HALF_Y
    for cx in ARCH_CENTERS_X:
        half_span = 1.36
        angles = [math.pi * (1.0 - i / float(arch_segs)) for i in range(arch_segs + 1)]
        pts_arch_f, pts_arch_b, pts_top_f, pts_top_b = [], [], [], []
        for ang in angles:
            ax = cx + ARCH_RADIUS * math.cos(ang)
            az = ARCH_SPRING_Z + ARCH_RADIUS * math.sin(ang)
            pts_arch_f.append(bm.verts.new((ax, -half_y, az)))
            pts_arch_b.append(bm.verts.new((ax, half_y, az)))
            pts_top_f.append(bm.verts.new((ax, -half_y, DECK_Z)))
            pts_top_b.append(bm.verts.new((ax, half_y, DECK_Z)))

        for i in range(arch_segs):
            bm.faces.new((pts_arch_f[i], pts_arch_f[i + 1], pts_top_f[i + 1], pts_top_f[i])).material_index = 0
            bm.faces.new((pts_arch_b[i + 1], pts_arch_b[i], pts_top_b[i], pts_top_b[i + 1])).material_index = 0
            bm.faces.new((pts_arch_f[i + 1], pts_arch_f[i], pts_arch_b[i], pts_arch_b[i + 1])).material_index = 0
            bm.faces.new((pts_top_f[i], pts_top_f[i + 1], pts_top_b[i + 1], pts_top_b[i])).material_index = 2

        for side in (-1.0, 1.0):
            x_edge = cx + side * ARCH_RADIUS
            x_pier = cx + side * half_span
            x0, x1 = (x_pier, x_edge) if side < 0 else (x_edge, x_pier)
            _add_box(bm, ((x0 + x1) * 0.5, 0.0, (ARCH_SPRING_Z + DECK_Z) * 0.5), (abs(x1 - x0) + 0.01, half_y * 2.0, DECK_Z - ARCH_SPRING_Z), mat_idx=0)

        # 19 Protruding Beveled Radial Stone Voussoir Wedges + Prominent Keystone on front & back
        n_vous = 19
        for vi in range(n_vous):
            ang0 = math.pi * (1.0 - vi / float(n_vous))
            ang1 = math.pi * (1.0 - (vi + 1) / float(n_vous))
            is_keystone = (vi == n_vous // 2)
            r_in = ARCH_RADIUS - 0.025
            r_out = ARCH_RADIUS + (0.31 if is_keystone else (0.24 if vi % 2 == 0 else 0.20))
            protrude = 0.085 if is_keystone else 0.055

            for y_sign in (-1.0, 1.0):
                y_inner = y_sign * (half_y - 0.04)
                y_outer = y_sign * (half_y + protrude)
                a0_pad = ang0 - 0.008
                a1_pad = ang1 + 0.008
                p_in0 = (cx + r_in * math.cos(a0_pad), ARCH_SPRING_Z + r_in * math.sin(a0_pad))
                p_in1 = (cx + r_in * math.cos(a1_pad), ARCH_SPRING_Z + r_in * math.sin(a1_pad))
                p_out0 = (cx + r_out * math.cos(a0_pad), ARCH_SPRING_Z + r_out * math.sin(a0_pad))
                p_out1 = (cx + r_out * math.cos(a1_pad), ARCH_SPRING_Z + r_out * math.sin(a1_pad))
                yi, yo = (y_outer, y_inner) if y_sign < 0 else (y_inner, y_outer)
                vs = [
                    bm.verts.new((p_in0[0], yi, p_in0[1])),
                    bm.verts.new((p_in1[0], yi, p_in1[1])),
                    bm.verts.new((p_out1[0], yi, p_out1[1])),
                    bm.verts.new((p_out0[0], yi, p_out0[1])),
                    bm.verts.new((p_in0[0], yo, p_in0[1])),
                    bm.verts.new((p_in1[0], yo, p_in1[1])),
                    bm.verts.new((p_out1[0], yo, p_out1[1])),
                    bm.verts.new((p_out0[0], yo, p_out0[1])),
                ]
                for f in (
                    bm.faces.new((vs[0], vs[1], vs[2], vs[3])),
                    bm.faces.new((vs[7], vs[6], vs[5], vs[4])),
                    bm.faces.new((vs[0], vs[4], vs[5], vs[1])),
                    bm.faces.new((vs[3], vs[2], vs[6], vs[7])),
                    bm.faces.new((vs[0], vs[3], vs[7], vs[4])),
                    bm.faces.new((vs[1], vs[5], vs[6], vs[2])),
                ):
                    f.material_index = 1

    def _add_tapered_pier(px: float, z_top: float, z_bot: float, wx_top: float, wx_bot: float, wy_top: float, wy_bot: float, add_pilasters: bool = True) -> None:
        v_top = [
            bm.verts.new((px - wx_top, -wy_top, z_top)),
            bm.verts.new((px + wx_top, -wy_top, z_top)),
            bm.verts.new((px + wx_top, wy_top, z_top)),
            bm.verts.new((px - wx_top, wy_top, z_top)),
        ]
        v_bot = [
            bm.verts.new((px - wx_bot, -wy_bot, z_bot)),
            bm.verts.new((px + wx_bot, -wy_bot, z_bot)),
            bm.verts.new((px + wx_bot, wy_bot, z_bot)),
            bm.verts.new((px - wx_bot, wy_bot, z_bot)),
        ]
        for f in (
            bm.faces.new((v_bot[0], v_bot[1], v_top[1], v_top[0])),
            bm.faces.new((v_bot[1], v_bot[2], v_top[2], v_top[1])),
            bm.faces.new((v_bot[2], v_bot[3], v_top[3], v_top[2])),
            bm.faces.new((v_bot[3], v_bot[0], v_top[0], v_top[3])),
            bm.faces.new((v_top[0], v_top[1], v_top[2], v_top[3])),
            bm.faces.new((v_bot[3], v_bot[2], v_bot[1], v_bot[0])),
        ):
            f.material_index = 0

        if add_pilasters:
            for ys in (-1.0, 1.0):
                for seg_i in range(2):
                    zb = z_bot + 0.15 if seg_i == 0 else z_top
                    zt = z_top if seg_i == 0 else DECK_Z - 0.16
                    wy_base = wy_bot + 0.18 if seg_i == 0 else wy_top + 0.14
                    wy_upper = wy_top + 0.14 if seg_i == 0 else wy_top + 0.10
                    wx_rib = 0.22 if seg_i == 0 else 0.19
                    y_in_b = ys * (wy_bot - 0.05) if seg_i == 0 else ys * (wy_top - 0.05)
                    y_out_b = ys * wy_base
                    y_in_t = ys * (wy_top - 0.05)
                    y_out_t = ys * wy_upper
                    pts_b = [(px - wx_rib, y_in_b, zb), (px + wx_rib, y_in_b, zb), (px + wx_rib * 0.65, y_out_b, zb), (px - wx_rib * 0.65, y_out_b, zb)]
                    pts_t = [(px - wx_rib * 0.85, y_in_t, zt), (px + wx_rib * 0.85, y_in_t, zt), (px + wx_rib * 0.55, y_out_t, zt), (px - wx_rib * 0.55, y_out_t, zt)]
                    if ys < 0:
                        pts_b = pts_b[::-1]
                        pts_t = pts_t[::-1]
                    vb = [bm.verts.new(p) for p in pts_b]
                    vt = [bm.verts.new(p) for p in pts_t]
                    for k in range(4):
                        kn = (k + 1) % 4
                        bm.faces.new((vb[k], vb[kn], vt[kn], vt[k])).material_index = 1 if seg_i == 1 else 0
                    bm.faces.new((vt[0], vt[1], vt[2], vt[3])).material_index = 2

        for bz in (z_top - 0.04, 0.18, -1.08, z_bot + 0.22):
            if bz < z_bot or bz > z_top:
                continue
            t_frac = max(0.0, min(1.0, (z_top - bz) / max(0.1, z_top - z_bot)))
            cur_wx = wx_top + (wx_bot - wx_top) * t_frac + 0.075
            cur_wy = wy_top + (wy_bot - wy_top) * t_frac + (0.16 if add_pilasters else 0.08)
            _add_box(bm, (px, 0.0, bz), (cur_wx * 2.0, cur_wy * 2.0, 0.13), mat_idx=1, bevel=0.02)

    for px in PIER_CENTERS_X:
        _add_tapered_pier(px, ARCH_SPRING_Z + 0.02, -2.35, wx_top=0.29, wx_bot=0.47, wy_top=half_y, wy_bot=1.20, add_pilasters=True)

    # Left & Right Abutment Masonry Piers embedded cleanly into the twin granite cliff shoulders
    _add_tapered_pier(LEFT_ABUT_X - 0.34, ARCH_SPRING_Z + 0.02, -1.85, wx_top=0.38, wx_bot=0.54, wy_top=half_y + 0.03, wy_bot=1.12, add_pilasters=False)
    _add_tapered_pier(RIGHT_ABUT_X + 0.34, ARCH_SPRING_Z + 0.02, -1.85, wx_top=0.38, wx_bot=0.54, wy_top=half_y + 0.03, wy_bot=1.12, add_pilasters=False)
    # Upper abutment masonry spandrel blocks tying arches into tunnel & signal cabin cliffs
    _add_box(bm, (LEFT_ABUT_X - 0.36, 0.0, (ARCH_SPRING_Z + DECK_Z) * 0.5), (0.76, half_y * 2.0, DECK_Z - ARCH_SPRING_Z), mat_idx=0)
    _add_box(bm, (RIGHT_ABUT_X + 0.36, 0.0, (ARCH_SPRING_Z + DECK_Z) * 0.5), (0.76, half_y * 2.0, DECK_Z - ARCH_SPRING_Z), mat_idx=0)

    # Continuous Corbeled Deck Cornice Stringcourse & Dentil Brackets
    _add_box(bm, (0.0, 0.0, DECK_Z - 0.07), (9.12, (half_y + 0.11) * 2.0, 0.15), mat_idx=1, bevel=0.02)
    x_corbel = -4.30
    while x_corbel <= 4.32:
        for ys in (-1.0, 1.0):
            _add_box(bm, (x_corbel, ys * (half_y + 0.055), DECK_Z - 0.18), (0.12, 0.13, 0.12), mat_idx=1, bevel=0.015)
        x_corbel += 0.38

    # Low Beveled Granite Parapet Coping Curbs (Z = 3.25..3.48)
    for ys in (-1.0, 1.0):
        _add_box(bm, (0.0, ys * 0.96, DECK_Z + 0.10), (9.10, 0.14, 0.20), mat_idx=0)
        _add_box(bm, (0.0, ys * 0.96, DECK_Z + 0.21), (9.12, 0.19, 0.055), mat_idx=2, bevel=0.015)

    # Four Cantilevered Pier Safety Refuge Bays with Slender Wrought-Iron Railings & Vintage Gas Lamps
    lamp_positions: list[Vector] = []
    for rx in (-3.96, -1.36, 1.36, 3.96):
        for ys in (-1.0, 1.0):
            if rx > 3.5 and ys < 0:
                continue
            _add_box(bm, (rx, ys * 1.18, DECK_Z - 0.02), (0.82, 0.36, 0.14), mat_idx=2, bevel=0.015)
            _add_box(bm, (rx, ys * 1.12, DECK_Z - 0.14), (0.64, 0.26, 0.12), mat_idx=1, bevel=0.015)
            _add_box(bm, (rx, ys * 1.05, DECK_Z - 0.25), (0.48, 0.18, 0.11), mat_idx=1, bevel=0.012)

            y_out = ys * 1.32
            y_in = ys * 0.98
            post_pts = [(rx - 0.37, y_in), (rx - 0.37, y_out), (rx, y_out), (rx + 0.37, y_out), (rx + 0.37, y_in)]
            for px_p, py_p in post_pts:
                _add_cylinder(bm, Vector((px_p, py_p, DECK_Z + 0.04)), Vector((px_p, py_p, DECK_Z + 0.50)), 0.014, 0.012, 8, mat_idx=3)
            for rz in (DECK_Z + 0.48, DECK_Z + 0.30):
                for k in range(len(post_pts) - 1):
                    _add_cylinder(bm, Vector((post_pts[k][0], post_pts[k][1], rz)), Vector((post_pts[k + 1][0], post_pts[k + 1][1], rz)), 0.011, 0.011, 8, mat_idx=3)

            # Offset vintage gas lamp cleanly to the outer corner of the refuge bay so it never blocks
            # the locomotive's driving wheels in close1!
            if abs(rx) < 2.0 and ys < 0:
                lamp_x = rx - 0.36 if rx < 0 else rx + 0.36
                lp_base = Vector((lamp_x, y_out + 0.01, DECK_Z + 0.48))
                lp_top = Vector((lamp_x, y_out + 0.01, DECK_Z + 0.96))
                _add_cylinder(bm, lp_base, lp_top, 0.019, 0.013, 8, mat_idx=3)
                _add_box(bm, (lamp_x, y_out + 0.01, DECK_Z + 1.04), (0.10, 0.10, 0.14), mat_idx=4, bevel=0.015)
                _add_cylinder(bm, Vector((lamp_x, y_out + 0.01, DECK_Z + 1.11)), Vector((lamp_x, y_out + 0.01, DECK_Z + 1.21)), 0.09, 0.012, 8, mat_idx=3)
                lamp_positions.append(Vector((lamp_x, y_out - 0.06, DECK_Z + 1.04)))

    viaduct_obj = _link_mesh(
        "Three_Span_Stone_Viaduct",
        bm,
        col,
        [mats["viaduct_stone"], mats["voussoir_stone"], mats["dark_coping"], mats["wrought_iron"], mats["lamp_warm"]],
        smooth=False,
    )

    for idx, lp in enumerate(lamp_positions):
        ld = bpy.data.lights.new(f"Viaduct_Pier_Lamp_{idx + 1}", type="POINT")
        ld.energy = 16.0
        ld.color = (1.0, 0.58, 0.20)
        ld.shadow_soft_size = 0.18
        lo = bpy.data.objects.new(f"Viaduct_Pier_Lamp_{idx + 1}", ld)
        lo.location = lp
        lo.visible_glossy = False
        col.objects.link(lo)

    return viaduct_obj


def build_left_tunnel_portal(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build the Carved Masonry Railway Tunnel Portal on the Left Cliff Bluff:
    - Deep dark recessed arched tunnel bore extending cleanly into the granite cliff
    - Protruding carved granite arch voussoirs, flanking pilasters & cornice cap
    - Crisp PIL carved stone plaque ('云崖隧道 · NO.3') mounted COMPLETELY UNOBSTRUCTED
      on the front-facing molded keystone pediment crest (readable razor-sharp in hero & alt!)"""
    bm = bmesh.new()
    # 0 = viaduct_stone, 1 = voussoir_stone, 2 = dark_coping, 3 = tunnel_interior

    portal_x = -4.52
    bore_end_x = -6.48
    bore_hw = 0.78
    spring_z = 4.52
    arch_r = 0.78

    segs = 22
    profile: list[tuple[float, float]] = [(-bore_hw, DECK_Z)]
    for i in range(segs + 1):
        ang = math.pi * (1.0 - i / float(segs))
        profile.append((arch_r * math.cos(ang), spring_z + arch_r * math.sin(ang)))
    profile.append((bore_hw, DECK_Z))

    ring_xs = [portal_x + 0.04, portal_x - 0.45, portal_x - 1.00, portal_x - 1.50, bore_end_x]
    rings = [[bm.verts.new((rx, py, pz)) for py, pz in profile] for rx in ring_xs]

    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for k in range(len(profile) - 1):
            bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k])).material_index = 3
    bm.faces.new([bm.verts.new((bore_end_x, py, pz)) for py, pz in profile]).material_index = 3

    wall_thick = 0.44
    wall_top_z = 5.95
    wall_hw = 1.46
    inner_pts = [(-bore_hw, DECK_Z)] + [
        (arch_r * math.cos(math.pi * (1.0 - i / float(segs))), spring_z + arch_r * math.sin(math.pi * (1.0 - i / float(segs))))
        for i in range(segs + 1)
    ] + [(bore_hw, DECK_Z)]
    outer_match = [(-wall_hw, DECK_Z)]
    for i in range(segs + 1):
        if i == 0:
            outer_match.append((-wall_hw, spring_z))
        elif i == segs:
            outer_match.append((wall_hw, spring_z))
        else:
            ox = -wall_hw + 2.0 * wall_hw * ((i - 1) / float(segs - 2))
            outer_match.append((ox, wall_top_z))
    outer_match.append((wall_hw, DECK_Z))

    vf_in = [bm.verts.new((portal_x + 0.04, y, z)) for y, z in inner_pts]
    vf_out = [bm.verts.new((portal_x + 0.04, y, z)) for y, z in outer_match]
    vb_in = [bm.verts.new((portal_x - wall_thick, y, z)) for y, z in inner_pts]
    vb_out = [bm.verts.new((portal_x - wall_thick, y, z)) for y, z in outer_match]

    for k in range(len(inner_pts) - 1):
        bm.faces.new((vf_in[k], vf_out[k], vf_out[k + 1], vf_in[k + 1])).material_index = 0
        bm.faces.new((vf_out[k], vb_out[k], vb_out[k + 1], vf_out[k + 1])).material_index = 0
        bm.faces.new((vb_in[k], vf_in[k], vf_in[k + 1], vb_in[k + 1])).material_index = 1

    # 15 Protruding carved granite arch voussoirs framing tunnel mouth
    n_tv = 15
    for vi in range(n_tv):
        a0 = math.pi * (1.0 - vi / float(n_tv))
        a1 = math.pi * (1.0 - (vi + 1) / float(n_tv))
        is_key = (vi == n_tv // 2)
        r_in = arch_r - 0.02
        r_out = arch_r + (0.30 if is_key else (0.23 if vi % 2 == 0 else 0.19))
        x_f = portal_x + (0.14 if is_key else 0.10)
        x_b = portal_x - 0.06
        a0p, a1p = a0 - 0.01, a1 + 0.01
        q0 = (r_in * math.cos(a0p), spring_z + r_in * math.sin(a0p))
        q1 = (r_in * math.cos(a1p), spring_z + r_in * math.sin(a1p))
        q2 = (r_out * math.cos(a1p), spring_z + r_out * math.sin(a1p))
        q3 = (r_out * math.cos(a0p), spring_z + r_out * math.sin(a0p))
        vs = [
            bm.verts.new((x_f, q0[0], q0[1])),
            bm.verts.new((x_f, q1[0], q1[1])),
            bm.verts.new((x_f, q2[0], q2[1])),
            bm.verts.new((x_f, q3[0], q3[1])),
            bm.verts.new((x_b, q0[0], q0[1])),
            bm.verts.new((x_b, q1[0], q1[1])),
            bm.verts.new((x_b, q2[0], q2[1])),
            bm.verts.new((x_b, q3[0], q3[1])),
        ]
        for f in (
            bm.faces.new((vs[0], vs[1], vs[2], vs[3])),
            bm.faces.new((vs[7], vs[6], vs[5], vs[4])),
            bm.faces.new((vs[0], vs[4], vs[5], vs[1])),
            bm.faces.new((vs[3], vs[2], vs[6], vs[7])),
            bm.faces.new((vs[0], vs[3], vs[7], vs[4])),
            bm.faces.new((vs[1], vs[5], vs[6], vs[2])),
        ):
            f.material_index = 1

    # Flanking stone pilasters & top coping cornice
    for ys in (-1.0, 1.0):
        _add_box(bm, (portal_x + 0.02, ys * 1.24, (DECK_Z + wall_top_z) * 0.5), (0.48, 0.42, wall_top_z - DECK_Z), mat_idx=1, bevel=0.02)
        _add_box(bm, (portal_x + 0.04, ys * 1.24, wall_top_z + 0.08), (0.58, 0.50, 0.16), mat_idx=2, bevel=0.02)
    _add_box(bm, (portal_x - 0.16, 0.0, wall_top_z + 0.06), (0.68, wall_hw * 2.08, 0.18), mat_idx=2, bevel=0.025)

    # Clean cantilevered stone entablature pedestal behind the front-facing '云崖隧道 · NO.3' plaque
    # (Positioned strictly BEHIND Y = -1.52 so ZERO masonry ever blocks or clips the plaque!)
    _add_box(bm, (-4.96, -1.32, 4.46), (1.36, 0.36, 2.38), mat_idx=0, bevel=0.02)
    _add_box(bm, (-4.96, -1.36, 5.74), (1.58, 0.48, 0.16), mat_idx=2, bevel=0.02)

    portal_obj = _link_mesh(
        "Left_Tunnel_Portal",
        bm,
        col,
        [mats["viaduct_stone"], mats["voussoir_stone"], mats["dark_coping"], mats["tunnel_interior"]],
        smooth=False,
    )

    # Crisp PIL Carved Granite Plaque ('云崖隧道 · NO.3') mounted cleanly PROUD & FLUSH on the
    # front (-Y) face of the stone tunnel bastion (100% unobstructed — zero clipping of 'NO.3'!)
    _add_plaque_quad(
        name="Plaque_Tunnel_No3_Obj",
        center=Vector((-4.96, -1.56, 5.34)),
        normal=Vector((0.0, -1.0, 0.0)),
        width=1.24,
        height=0.40,
        col=col,
        mat=mats["plaque_tunnel"],
        frame_mat=mats["voussoir_stone"],
        thickness=0.10,
        frame_border=0.045,
    )

    return portal_obj


def build_tracks_and_telegraph(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Build complete railway permanent way & slender wrought-iron telegraph poles with sagging copper wires."""
    bm_tr = bmesh.new()
    x_start, x_end = -6.15, 6.72
    span_len = x_end - x_start
    x_mid = 0.5 * (x_start + x_end)

    bw_bot, bw_top = 0.68, 0.54
    vs = [
        bm_tr.verts.new((x_start, -bw_bot, DECK_Z)),
        bm_tr.verts.new((x_end, -bw_bot, DECK_Z)),
        bm_tr.verts.new((x_end, bw_bot, DECK_Z)),
        bm_tr.verts.new((x_start, bw_bot, DECK_Z)),
        bm_tr.verts.new((x_start, -bw_top, BALLAST_TOP_Z)),
        bm_tr.verts.new((x_end, -bw_top, BALLAST_TOP_Z)),
        bm_tr.verts.new((x_end, bw_top, BALLAST_TOP_Z)),
        bm_tr.verts.new((x_start, bw_top, BALLAST_TOP_Z)),
    ]
    for f in (
        bm_tr.faces.new((vs[4], vs[5], vs[6], vs[7])),
        bm_tr.faces.new((vs[0], vs[1], vs[5], vs[4])),
        bm_tr.faces.new((vs[2], vs[3], vs[7], vs[6])),
        bm_tr.faces.new((vs[0], vs[4], vs[7], vs[3])),
        bm_tr.faces.new((vs[1], vs[2], vs[6], vs[5])),
    ):
        f.material_index = 0

    x_s = x_start + 0.12
    while x_s <= x_end - 0.08:
        _add_box(bm_tr, (x_s, 0.0, 3.37), (0.095, 1.06, 0.06), mat_idx=1, bevel=0.008)
        for ry in (-TRACK_GAUGE * 0.5, TRACK_GAUGE * 0.5):
            _add_box(bm_tr, (x_s, ry, 3.404), (0.075, 0.085, 0.014), mat_idx=3)
        x_s += 0.22

    for ry in (-TRACK_GAUGE * 0.5, TRACK_GAUGE * 0.5):
        _add_box(bm_tr, (x_mid, ry, 3.412), (span_len, 0.056, 0.016), mat_idx=3)
        _add_box(bm_tr, (x_mid, ry, 3.436), (span_len, 0.018, 0.036), mat_idx=3)
        _add_box(bm_tr, (x_mid, ry, 3.459), (span_len, 0.044, 0.022), mat_idx=2, bevel=0.004)

    track_obj = _link_mesh(
        "Viaduct_Railway_Tracks",
        bm_tr,
        col,
        [mats["ballast"], mats["sleeper_wood"], mats["steel_rail"], mats["wrought_iron"]],
        smooth=False,
    )

    bm_tel = bmesh.new()
    pole_xs = (-3.96, -1.36, 1.36, 3.96, 6.25)
    pole_y = 0.98
    wire_anchors: list[list[Vector]] = [[] for _ in range(4)]

    for px in pole_xs:
        base_z = DECK_Z + 0.20
        top_z = DECK_Z + 1.88
        _add_cylinder(bm_tel, Vector((px, pole_y, base_z)), Vector((px, pole_y, base_z + 0.16)), 0.048, 0.032, 8, mat_idx=0, smooth=True)
        _add_cylinder(bm_tel, Vector((px, pole_y, base_z + 0.14)), Vector((px, pole_y, top_z)), 0.028, 0.016, 8, mat_idx=0, smooth=True)
        _add_cylinder(bm_tel, Vector((px, pole_y, top_z)), Vector((px, pole_y, top_z + 0.12)), 0.022, 0.004, 8, mat_idx=0, smooth=True)

        arm_idx = 0
        for az in (top_z - 0.14, top_z - 0.36):
            _add_box(bm_tel, (px, pole_y, az), (0.030, 0.56, 0.028), mat_idx=0)
            for ys in (-1.0, 1.0):
                _add_cylinder(bm_tel, Vector((px, pole_y, az - 0.12)), Vector((px, pole_y + ys * 0.18, az)), 0.007, 0.007, 6, mat_idx=0)
                iy = pole_y + ys * 0.22
                _add_cylinder(bm_tel, Vector((px, iy, az + 0.01)), Vector((px, iy, az + 0.065)), 0.007, 0.007, 6, mat_idx=0)
                _add_cylinder(bm_tel, Vector((px, iy, az + 0.04)), Vector((px, iy, az + 0.095)), 0.020, 0.013, 8, mat_idx=1, smooth=True)
                wire_anchors[arm_idx].append(Vector((px, iy, az + 0.080)))
                arm_idx += 1

    for wire_pts in wire_anchors:
        for i in range(len(wire_pts) - 1):
            p0, p1 = wire_pts[i], wire_pts[i + 1]
            span = (p1 - p0).length
            sag = 0.065 * span
            prev = p0
            for s in range(1, 13):
                t = s / 12.0
                cur = p0.lerp(p1, t)
                cur.z -= 4.0 * sag * t * (1.0 - t)
                _add_cylinder(bm_tel, prev, cur, 0.007, 0.007, 6, mat_idx=2, cap_ends=False, smooth=True)
                prev = cur

    telegraph_obj = _link_mesh(
        "Viaduct_Telegraph_Line",
        bm_tel,
        col,
        [mats["wrought_iron"], mats["porcelain_white"], mats["copper_wire"]],
        smooth=None,
    )

    return track_obj, telegraph_obj


def _add_pine_bough_fan(
    bm: bmesh.types.BMesh,
    center: Vector,
    radius: float,
    height_drop: float,
    n_tips: int,
    seed: int,
    mat_idx: int = 1,
) -> None:
    """Create a crisp scalloped drooping alpine conifer bough tier (pointed irregular pine needle
    fronds radiating outward and drooping organically — NEVER a chunky green ball or plain cone!)."""
    rng = random.Random(seed)
    top_v = bm.verts.new(center + Vector((0.0, 0.0, height_drop * 0.55)))
    bot_v = bm.verts.new(center + Vector((0.0, 0.0, -height_drop * 0.42)))

    ring_pts: list[bmesh.types.BMVert] = []
    total_pts = n_tips * 2
    for i in range(total_pts):
        ang = 2.0 * math.pi * i / float(total_pts) + rng.uniform(-0.07, 0.07)
        is_tip = (i % 2 == 0)
        r = radius * (rng.uniform(0.86, 1.18) if is_tip else rng.uniform(0.46, 0.64))
        z_off = (-height_drop * rng.uniform(0.28, 0.56)) if is_tip else (-height_drop * rng.uniform(0.05, 0.18))
        ring_pts.append(bm.verts.new(center + Vector((math.cos(ang) * r, math.sin(ang) * r, z_off))))

    for i in range(total_pts):
        inext = (i + 1) % total_pts
        f_top = bm.faces.new((top_v, ring_pts[i], ring_pts[inext]))
        f_top.material_index = mat_idx
        f_bot = bm.faces.new((bot_v, ring_pts[inext], ring_pts[i]))
        f_bot.material_index = mat_idx


def _add_gnarled_alpine_pine(
    bm: bmesh.types.BMesh,
    base: Vector,
    height: float,
    lean_vec: Vector,
    seed: int,
) -> None:
    """Build a dramatic wind-swept gnarled alpine spruce/pine with crooked bark trunk,
    gripping surface roots & multi-layered jagged drooping needle-frond bough fans!"""
    rng = random.Random(seed)
    segs_t = 8
    trunk_pts = [base]
    for i in range(1, segs_t + 1):
        t = i / float(segs_t)
        wob_x = 0.09 * height * math.sin(t * 3.8 + seed) * t
        wob_y = 0.07 * height * math.cos(t * 3.1 + seed * 1.7) * t
        pt = base + Vector((lean_vec.x * t + wob_x, lean_vec.y * t + wob_y, height * t))
        trunk_pts.append(pt)

    r_base = 0.075 * (height / 2.0)
    for i in range(segs_t):
        t0, t1 = i / float(segs_t), (i + 1) / float(segs_t)
        _add_cylinder(bm, trunk_pts[i], trunk_pts[i + 1], r_base * (1.0 - 0.85 * t0), r_base * (1.0 - 0.85 * t1), 7, mat_idx=0)

    for ri in range(4):
        ang = ri * (math.pi * 0.5) + rng.uniform(-0.3, 0.3)
        r_end = base + Vector((math.cos(ang) * r_base * 3.2, math.sin(ang) * r_base * 3.2, -0.14))
        _add_cylinder(bm, base + Vector((0.0, 0.0, 0.06)), r_end, r_base * 0.65, r_base * 0.20, 6, mat_idx=0)

    # 8 rich overlapping jagged drooping alpine pine frond tiers climbing cleanly to a pointed spire tip!
    n_tiers = 8
    for ti in range(n_tiers):
        frac = 0.24 + 0.74 * (ti / float(n_tiers - 1))
        idx_f = frac * segs_t
        i0 = min(segs_t - 1, int(idx_f))
        anchor = trunk_pts[i0].lerp(trunk_pts[i0 + 1], idx_f - i0)
        tier_r = height * (0.35 * ((1.0 - 0.76 * (ti / float(n_tiers - 1))) ** 0.85))
        drop_h = max(0.14, tier_r * 0.52)

        # Main asymmetric scalloped pine bough spray around trunk
        _add_pine_bough_fan(
            bm,
            center=anchor + lean_vec * (0.06 * (1.0 - frac)),
            radius=tier_r,
            height_drop=drop_h,
            n_tips=8 if ti < 4 else 6,
            seed=seed * 53 + ti * 13,
            mat_idx=1,
        )
        # Secondary protruding windswept side-boughs on lower/mid tiers
        if ti < 5:
            for bi in range(2):
                bang = ti * 2.1 + bi * 3.1 + rng.uniform(-0.35, 0.35)
                b_off = Vector((math.cos(bang) * tier_r * 0.52, math.sin(bang) * tier_r * 0.52, -drop_h * 0.25))
                _add_cylinder(bm, anchor, anchor + b_off, r_base * 0.22, 0.010, 5, mat_idx=0)
                _add_pine_bough_fan(
                    bm,
                    center=anchor + b_off,
                    radius=tier_r * 0.54,
                    height_drop=drop_h * 0.65,
                    n_tips=6,
                    seed=seed * 97 + ti * 29 + bi * 7,
                    mat_idx=1,
                )

    # Crisp pointed alpine pine summit spire
    _add_pine_bough_fan(
        bm,
        center=trunk_pts[-1] + Vector((0.0, 0.0, 0.05)),
        radius=height * 0.095,
        height_drop=height * 0.16,
        n_tips=5,
        seed=seed * 777,
        mat_idx=1,
    )


def build_alpine_pines(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Place wind-swept gnarled alpine pines cleanly on Left & Right cliff ledges."""
    bm = bmesh.new()

    pine_specs = [
        # Left Cliff Pines
        (Vector((-5.88, 0.96, 6.28)), 2.30, Vector((0.26, -0.05, 0.0)), 401),
        (Vector((-6.38, -0.15, 5.42)), 1.95, Vector((0.20, -0.10, 0.0)), 402),
        (Vector((-4.32, 1.25, 4.45)), 1.85, Vector((0.28, 0.08, 0.0)), 403),
        (Vector((-6.38, -0.92, 2.75)), 1.50, Vector((-0.18, -0.18, 0.0)), 404),
        (Vector((-5.12, 1.50, 5.75)), 1.65, Vector((0.20, 0.05, 0.0)), 405),
        # Right Cliff Pines
        (Vector((5.68, 1.42, 5.90)), 2.40, Vector((-0.24, -0.06, 0.0)), 406),
        (Vector((4.62, 1.52, 5.32)), 1.80, Vector((-0.24, -0.04, 0.0)), 407),
        (Vector((6.34, 0.95, 4.65)), 1.85, Vector((0.16, 0.04, 0.0)), 408),
        (Vector((6.48, -0.82, 3.32)), 1.55, Vector((0.20, -0.12, 0.0)), 409),
    ]
    for base, h, lean, sd in pine_specs:
        _add_gnarled_alpine_pine(bm, base, h, lean, sd)

    return _link_mesh(
        "Alpine_Cliff_Pines",
        bm,
        col,
        [mats["pine_bark"], mats["pine_needles"]],
        smooth=False,
    )


def build_cliff_waterfall(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build the separate animation-ready plunging Mountain Cliff Waterfall ('Cliff_Waterfall')
    with a smooth rounded mossy stream crest spilling gracefully off the front-left rock lip
    straight down into a frothy sunlit mist cloud at Z ~ -2.20!"""
    bm = bmesh.new()
    # 0 = waterfall_water, 1 = waterfall_foam

    # Shallow stream feeding channel tucked back into the mossy cliff notch
    _add_faceted_rock_crag(bm, (-5.38, -1.28, 3.65), (0.34, 0.42, 0.05), seed=501, mat_idx=0, subdiv=2, taper_bottom=0.95, strata_amp=0.01)

    def _add_curved_cascade(
        x_top: float,
        y_lip_back: float,
        z_top: float,
        z_bot: float,
        w_top: float,
        w_bot: float,
        arch_out_y: float,
        drift_x: float,
        thick: float,
        mat_idx: int,
        seed: int,
    ) -> None:
        # Smooth continuous trajectory: horizontal stream lip -> smooth rounded over-lip bend -> graceful vertical plunge!
        v_steps = 34
        u_steps = 8
        grid_f: list[list[bmesh.types.BMVert]] = []
        grid_b: list[list[bmesh.types.BMVert]] = []

        for iv in range(v_steps + 1):
            t = iv / float(v_steps)
            if t < 0.14:
                # Smooth quarter-turn spill crest rolling cleanly over the mossy rock edge!
                u_c = t / 0.14  # 0..1
                ang = u_c * (math.pi * 0.5)
                y_c = y_lip_back - 0.36 * math.sin(ang)
                z = z_top - 0.24 * (1.0 - math.cos(ang))
                half_w = 0.5 * w_top * (0.85 + 0.15 * u_c)
            else:
                tf = (t - 0.14) / 0.86
                y_start = y_lip_back - 0.36
                z_start = z_top - 0.24
                z = z_start + (z_bot - z_start) * (tf ** 1.08)
                y_c = y_start - arch_out_y * (1.0 - (1.0 - tf) ** 2.2)
                half_w = 0.5 * (w_top + (w_bot - w_top) * (tf ** 0.85))

            x_c = x_top + drift_x * t + 0.025 * math.sin(t * 10.0 + seed)
            row_f, row_b = [], []
            for iu in range(u_steps + 1):
                u = (iu / float(u_steps)) * 2.0 - 1.0
                ripple = 0.020 * math.sin(u * 5.0 + t * 15.0 + seed) * (1.0 - 0.3 * abs(u))
                edge_pinch = 1.0 - 0.65 * (u * u)
                px = x_c + u * half_w
                # Taper slight vertical offset at edges so top & bottom edges look organic & smooth
                row_f.append(bm.verts.new((px, y_c - thick * 0.5 * edge_pinch + ripple, z)))
                row_b.append(bm.verts.new((px, y_c + thick * 0.5 * edge_pinch + ripple, z)))
            grid_f.append(row_f)
            grid_b.append(row_b)

        for iv in range(v_steps):
            for iu in range(u_steps):
                bm.faces.new((grid_f[iv][iu], grid_f[iv][iu + 1], grid_f[iv + 1][iu + 1], grid_f[iv + 1][iu])).material_index = mat_idx
                bm.faces.new((grid_b[iv][iu + 1], grid_b[iv][iu], grid_b[iv + 1][iu], grid_b[iv + 1][iu + 1])).material_index = mat_idx

    _add_curved_cascade(-5.38, -1.36, 3.66, -2.26, w_top=0.38, w_bot=0.58, arch_out_y=0.40, drift_x=0.10, thick=0.065, mat_idx=0, seed=510)
    _add_curved_cascade(-5.37, -1.38, 3.65, -2.22, w_top=0.18, w_bot=0.32, arch_out_y=0.42, drift_x=0.11, thick=0.042, mat_idx=1, seed=511)
    _add_curved_cascade(-5.64, -1.36, 3.52, -2.14, w_top=0.13, w_bot=0.22, arch_out_y=0.36, drift_x=0.05, thick=0.036, mat_idx=0, seed=512)

    # Delicate foaming crest + sunlit misty plunge cloud billowing at base!
    foam_puffs = [
        ((-5.38, -1.72, 3.48), (0.22, 0.14, 0.11), 520),
        ((-5.62, -1.68, 3.36), (0.13, 0.09, 0.08), 521),
        ((-5.33, -2.02, 0.85), (0.22, 0.16, 0.20), 522),
        ((-5.28, -2.12, -1.96), (0.58, 0.46, 0.42), 523),
        ((-5.58, -2.02, -2.12), (0.48, 0.38, 0.36), 524),
        ((-4.98, -2.08, -2.16), (0.44, 0.36, 0.32), 525),
        ((-5.32, -2.24, -1.58), (0.34, 0.28, 0.32), 526),
    ]
    for pos, rad, sd in foam_puffs:
        _add_faceted_rock_crag(bm, center=pos, radii=rad, seed=sd, mat_idx=1, subdiv=3, taper_bottom=0.88, strata_amp=0.06)

    return _link_mesh(
        "Cliff_Waterfall",
        bm,
        col,
        [mats["waterfall_water"], mats["waterfall_foam"]],
        smooth=True,
    )
