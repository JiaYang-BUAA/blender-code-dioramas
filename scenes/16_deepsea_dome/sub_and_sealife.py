"""Hero #2 & Hero #3: Yellow-and-White Research Mini-Submersible (探测潜艇 · NEMO-02),
6 Sculpted Bioluminescent Jellyfish, Neon Coral Gardens, Sea Anemones, Kelp, Neon Fish School & Rising Gas Bubbles.

Refined Round 2:
- Re-positioned SUB_POS = (-3.25, 0.35, 3.10) cleanly to the left of the observatory dome (ZERO dome occlusion!).
- Moved side thruster pods aft (x = -0.86, z = -0.14) so NEMO-02 hull stencil plaque is 100% UNOBSTRUCTED!
- Disabled visible_camera / visible_glossy / visible_transmission on ALL helper glow POINT & SPOT lights (ZERO white orbs!).
- Removed foreground kelp stalks blocking the observatory badge; richer multi-branching neon reef under sub searchlight!
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

from seabed_ocean import get_seabed_height, VENT_POS, DOME_CENTER

# Clean left-foreground choreography: ZERO overlap with Dome at (1.35, 0.65), sweeping searchlight onto front reef!
SUB_POS = Vector((-3.25, 0.22, 3.12))
SUB_EULER = Euler((math.radians(-4.0), math.radians(15.0), math.radians(-52.0)), "XYZ")


def _link_obj(name: str, mesh: bpy.types.Mesh, col: bpy.types.Collection) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _hide_light_orb(lo: bpy.types.Object) -> None:
    lo.visible_camera = False
    lo.visible_glossy = False
    lo.visible_transmission = False


def _add_cyl(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float | None = None,
    segs: int = 16,
    mat_idx: int = 0,
    cap: bool = True,
) -> None:
    if r1 is None:
        r1 = r0
    vec = p1 - p0
    length = vec.length
    if length < 1e-5:
        return
    mid = (p0 + p1) * 0.5
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
    mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length, matrix=mat
    )
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True


def _add_box(bm: bmesh.types.BMesh, center: Vector, size: tuple[float, float, float], rot: Matrix | None = None, mat_idx: int = 0) -> None:
    mat = Matrix.Translation(center)
    if rot is not None:
        mat = mat @ rot
    mat = mat @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
            f.smooth = False


def _add_tube(bm: bmesh.types.BMesh, pts: list[Vector], radii: list[float], segs: int = 8, mat_idx: int = 0, cap_tip: bool = True) -> None:
    if len(pts) < 2:
        return
    rings = []
    prev_n = Vector((1.0, 0.0, 0.0))
    for idx, p in enumerate(pts):
        if idx == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[idx + 1] - pts[idx - 1]).normalized()
        if tang.length < 1e-5:
            tang = Vector((0, 0, 1))
        n = prev_n - tang * prev_n.dot(tang)
        if n.length < 1e-4:
            ref = Vector((0, 1, 0)) if abs(tang.x) > 0.8 else Vector((1, 0, 0))
            n = tang.cross(ref)
        n.normalize()
        b = tang.cross(n).normalized()
        prev_n = n
        r = radii[idx]
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(p + (n * math.cos(ang) + b * math.sin(ang)) * r))
        rings.append(ring)

    for k in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[k][s], rings[k][sn], rings[k + 1][sn], rings[k + 1][s]))
            f.material_index = mat_idx
            f.smooth = True
    if cap_tip and len(rings) >= 2:
        f_end = bm.faces.new(rings[-1])
        f_end.material_index = mat_idx
        f_end.smooth = True


def _create_uv_quad_local(
    name: str,
    center: Vector,
    right_vec: Vector,
    up_vec: Vector,
    width: float,
    height: float,
    mat: bpy.types.Material,
    parent_mat: Matrix,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new(parent_mat @ (center - right_vec * hw - up_vec * hh))
    v1 = bm.verts.new(parent_mat @ (center + right_vec * hw - up_vec * hh))
    v2 = bm.verts.new(parent_mat @ (center + right_vec * hw + up_vec * hh))
    v3 = bm.verts.new(parent_mat @ (center - right_vec * hw + up_vec * hh))
    f = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    return _link_obj(name, mesh, col)


def _create_curved_hull_stencil(
    name: str,
    side_sign: float,
    mat: bpy.types.Material,
    parent_mat: Matrix,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Conformal curved hull stencil plaque hugging the submarine teardrop shell cleanly with ZERO protrusion or thruster clipping!"""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nu, nv = 12, 6
    x0, x1 = -0.50, 0.34
    ang0, ang1 = math.radians(-10.0), math.radians(32.0)

    def hull_radii(x: float) -> tuple[float, float]:
        t = (x - (-1.38)) / (0.58 - (-1.38))
        if t < 0.55:
            u = t / 0.55
            ry = 0.14 + 0.54 * (math.sin(u * math.pi * 0.5) ** 0.82)
            rz = 0.14 + 0.49 * (math.sin(u * math.pi * 0.5) ** 0.82)
        else:
            u = (t - 0.55) / 0.45
            ry = 0.68 - 0.16 * (u * u)
            rz = 0.63 - 0.11 * (u * u)
        return ry + 0.010, rz + 0.010

    grid = []
    for iu in range(nu + 1):
        fu = iu / nu
        # For starboard (side_sign = -1): left-to-right runs -X -> +X; for port (+1): +X -> -X!
        x = (x0 + fu * (x1 - x0)) if side_sign < 0 else (x1 - fu * (x1 - x0))
        ry, rz = hull_radii(x)
        row = []
        for iv in range(nv + 1):
            fv = iv / nv
            ang = ang0 + fv * (ang1 - ang0)
            y = side_sign * math.cos(ang) * ry
            z = math.sin(ang) * rz
            row.append(bm.verts.new(parent_mat @ Vector((x, y, z))))
        grid.append(row)

    for iu in range(nu):
        for iv in range(nv):
            v00 = grid[iu][iv]
            v10 = grid[iu + 1][iv]
            v11 = grid[iu + 1][iv + 1]
            v01 = grid[iu][iv + 1]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True
            uvs = [
                (iu / nu, iv / nv),
                ((iu + 1) / nu, iv / nv),
                ((iu + 1) / nu, (iv + 1) / nv),
                (iu / nu, (iv + 1) / nv),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    return _link_obj(name, mesh, col)


def build_mini_submersible(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build Hero #2: Canary-Yellow & White Research Mini-Submersible (探测潜艇 · NEMO-02) + silky searchlight."""
    sub_mat = Matrix.Translation(SUB_POS) @ SUB_EULER.to_matrix().to_4x4()

    bm = bmesh.new()
    # Slots:
    # 0=sub_yellow, 1=sub_white, 2=titanium_dark, 3=titanium, 4=brass, 5=chrome,
    # 6=floodlight_lens, 7=nav_red, 8=nav_green, 9=leather, 10=amber_led

    # 1. Sculpted Teardrop Pressure Hull
    n_u, n_v = 26, 36
    hull_rings = []
    for iu in range(n_u):
        t = iu / (n_u - 1)
        x = -1.38 + t * (0.58 - (-1.38))
        if t < 0.55:
            u = t / 0.55
            ry = 0.14 + 0.54 * (math.sin(u * math.pi * 0.5) ** 0.82)
            rz = 0.14 + 0.49 * (math.sin(u * math.pi * 0.5) ** 0.82)
        else:
            u = (t - 0.55) / 0.45
            ry = 0.68 - 0.16 * (u * u)
            rz = 0.63 - 0.11 * (u * u)
        ring = []
        for iv in range(n_v):
            ang = 2.0 * math.pi * iv / n_v
            y = math.cos(ang) * ry
            z = math.sin(ang) * rz
            if z < -0.45:
                z = -0.45 + (z + 0.45) * 0.45
            ring.append(bm.verts.new((x, y, z)))
        hull_rings.append(ring)

    for iu in range(n_u - 1):
        for iv in range(n_v):
            ivn = (iv + 1) % n_v
            f = bm.faces.new((hull_rings[iu][iv], hull_rings[iu][ivn], hull_rings[iu + 1][ivn], hull_rings[iu + 1][iv]))
            f.smooth = True
            cz = f.calc_center_median().z
            cx = f.calc_center_median().x
            if cz < -0.06:
                f.material_index = 1
            elif -0.06 <= cz < 0.02 and cx < 0.46:
                f.material_index = 2
            else:
                f.material_index = 0

    f_tail = bm.faces.new(list(reversed(hull_rings[0])))
    f_tail.material_index = 2
    _add_cyl(bm, Vector((0.52, 0.0, 0.0)), Vector((0.63, 0.0, 0.0)), 0.56, 0.54, segs=32, mat_idx=2, cap=False)
    _add_cyl(bm, Vector((0.12, 0.0, 0.0)), Vector((0.20, 0.0, 0.0)), 0.54, 0.54, segs=28, mat_idx=2)
    _add_box(bm, Vector((0.46, 0.0, -0.34)), (0.58, 0.72, 0.08), mat_idx=2)
    _add_box(bm, Vector((0.36, 0.0, -0.18)), (0.28, 0.34, 0.10), mat_idx=9)
    _add_box(bm, Vector((0.24, 0.0, 0.04)), (0.09, 0.32, 0.42), mat_idx=9)
    for sy in (-0.14, 0.14):
        _add_cyl(bm, Vector((0.54, sy, -0.28)), Vector((0.62, sy * 0.9, -0.10)), 0.016, 0.014, segs=8, mat_idx=3)
    _add_box(bm, Vector((0.72, 0.0, -0.20)), (0.22, 0.52, 0.24), rot=Matrix.Rotation(math.radians(-22), 4, "Y"), mat_idx=2)

    # 2. Dorsal Conning Tower, Hatch, Brass Periscope & Navigation Strobes
    _add_cyl(bm, Vector((-0.08, 0.0, 0.52)), Vector((-0.06, 0.0, 0.94)), 0.32, 0.27, segs=24, mat_idx=0)
    _add_cyl(bm, Vector((-0.06, 0.0, 0.92)), Vector((-0.06, 0.0, 1.00)), 0.29, 0.25, segs=24, mat_idx=1)
    _add_cyl(bm, Vector((-0.06, 0.0, 1.00)), Vector((-0.06, 0.0, 1.05)), 0.20, 0.18, segs=20, mat_idx=2)
    _add_cyl(bm, Vector((-0.24, 0.0, 0.94)), Vector((-0.24, 0.0, 1.38)), 0.032, 0.024, segs=12, mat_idx=4)
    _add_cyl(bm, Vector((-0.24, 0.0, 1.34)), Vector((-0.10, 0.0, 1.36)), 0.030, 0.026, segs=12, mat_idx=4)
    _add_cyl(bm, Vector((-0.24, 0.0, 1.38)), Vector((-0.24, 0.0, 1.46)), 0.042, 0.025, segs=12, mat_idx=10)
    for sy, m_nav in [(0.31, 7), (-0.31, 8)]:
        _add_cyl(bm, Vector((-0.05, sy * 0.72, 0.80)), Vector((-0.05, sy, 0.80)), 0.042, 0.038, segs=12, mat_idx=2)
        res_n = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.044, matrix=Matrix.Translation((-0.02, sy * 1.05, 0.80)))
        for f in bm.faces:
            if all(v in set(res_n["verts"]) for v in f.verts):
                f.material_index = m_nav
                f.smooth = True

    # 3. Heavy Titanium Landing Skids & Bumper Frame
    for sy in (-0.42, 0.42):
        _add_cyl(bm, Vector((-0.78, sy, -0.68)), Vector((0.64, sy, -0.68)), 0.055, 0.055, segs=12, mat_idx=2)
        _add_cyl(bm, Vector((0.64, sy, -0.68)), Vector((0.78, sy, -0.58)), 0.052, 0.042, segs=12, mat_idx=0)
        for sx in (-0.52, 0.28):
            _add_cyl(bm, Vector((sx, sy * 0.82, -0.44)), Vector((sx, sy, -0.68)), 0.042, 0.042, segs=10, mat_idx=3)
    _add_cyl(bm, Vector((0.72, -0.42, -0.56)), Vector((0.72, 0.42, -0.56)), 0.045, 0.045, segs=12, mat_idx=2)

    # 4. Twin Articulated Robotic Sampling Arms
    for side in (-1.0, 1.0):
        p_sh = Vector((0.62, side * 0.44, -0.48))
        p_el = Vector((1.06, side * 0.56, -0.62))
        p_wr = Vector((1.42, side * 0.34, -0.54))
        _add_cyl(bm, Vector((0.46, side * 0.36, -0.42)), p_sh, 0.068, 0.064, segs=12, mat_idx=2)
        _add_cyl(bm, p_sh, p_el, 0.048, 0.042, segs=12, mat_idx=0)
        _add_cyl(bm, p_sh + Vector((0, 0, 0.06)), p_el + Vector((0, 0, 0.05)), 0.020, 0.020, segs=8, mat_idx=5)
        res_e = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.058, matrix=Matrix.Translation(p_el))
        for f in bm.faces:
            if all(v in set(res_e["verts"]) for v in f.verts):
                f.material_index = 2
                f.smooth = True
        _add_cyl(bm, p_el, p_wr, 0.036, 0.030, segs=12, mat_idx=3)
        for k in range(3):
            cang = k * (2.0 * math.pi / 3.0) + 0.4
            p_kn = p_wr + Vector((0.12, math.cos(cang) * 0.08, math.sin(cang) * 0.08))
            p_tp = p_wr + Vector((0.22, math.cos(cang) * 0.025, math.sin(cang) * 0.025))
            _add_cyl(bm, p_wr, p_kn, 0.016, 0.014, segs=8, mat_idx=4)
            _add_cyl(bm, p_kn, p_tp, 0.014, 0.008, segs=8, mat_idx=4)

    # 5. Twin Side Maneuvering Thrusters tucked cleanly aft (x = -0.84, z = -0.14 -> ZERO stencil occlusion!)
    for side in (-1.0, 1.0):
        _add_cyl(bm, Vector((-0.82, side * 0.44, -0.12)), Vector((-0.82, side * 0.72, -0.12)), 0.044, 0.040, segs=10, mat_idx=2)
        _add_cyl(bm, Vector((-0.98, side * 0.72, -0.12)), Vector((-0.66, side * 0.72, -0.12)), 0.135, 0.145, segs=20, mat_idx=0, cap=False)
        _add_cyl(bm, Vector((-0.90, side * 0.72, -0.12)), Vector((-0.72, side * 0.72, -0.12)), 0.038, 0.032, segs=12, mat_idx=4)

    # Rear cruciform tail fins + shrouded 5-blade brass propeller
    _add_box(bm, Vector((-1.18, 0.0, 0.28)), (0.34, 0.04, 0.36), mat_idx=0)
    _add_box(bm, Vector((-1.18, 0.0, -0.26)), (0.34, 0.04, 0.32), mat_idx=1)
    _add_box(bm, Vector((-1.18, 0.28, 0.0)), (0.34, 0.34, 0.04), mat_idx=0)
    _add_box(bm, Vector((-1.18, -0.28, 0.0)), (0.34, 0.34, 0.04), mat_idx=0)

    _add_cyl(bm, Vector((-1.62, 0.0, 0.0)), Vector((-1.34, 0.0, 0.0)), 0.28, 0.31, segs=28, mat_idx=0, cap=False)
    _add_cyl(bm, Vector((-1.60, 0.0, 0.0)), Vector((-1.36, 0.0, 0.0)), 0.25, 0.28, segs=28, mat_idx=2, cap=False)
    _add_cyl(bm, Vector((-1.56, 0.0, 0.0)), Vector((-1.30, 0.0, 0.0)), 0.068, 0.088, segs=16, mat_idx=4)
    for bi in range(5):
        bang = 2.0 * math.pi * bi / 5.0
        rot_b = Matrix.Rotation(bang, 4, "X") @ Matrix.Rotation(math.radians(32.0), 4, "Y")
        bc = Vector((-1.48, math.cos(bang) * 0.145, math.sin(bang) * 0.145))
        _add_box(bm, bc, (0.022, 0.20, 0.075), rot=rot_b, mat_idx=4)

    # 6. Twin Mounted Brow Searchlight Pods
    for side in (-0.28, 0.28):
        p_m = Vector((0.52, side, 0.56))
        p_f = Vector((0.76, side * 0.95, 0.50))
        _add_cyl(bm, Vector((0.44, side, 0.48)), p_m, 0.036, 0.036, segs=10, mat_idx=2)
        _add_cyl(bm, p_m, p_f, 0.082, 0.108, segs=16, mat_idx=0)
        _add_cyl(bm, p_f - Vector((0.02, 0, 0)), p_f + Vector((0.02, 0, 0)), 0.092, 0.092, segs=16, mat_idx=6)

    bmesh.ops.transform(bm, matrix=sub_mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_sub = bpy.data.meshes.new("MiniSubmersibleHull")
    bm.to_mesh(m_sub)
    bm.free()
    for key in [
        "sub_yellow", "sub_white", "titanium_dark", "titanium", "brass", "chrome",
        "floodlight_lens", "nav_red", "nav_green", "leather", "amber_led",
    ]:
        m_sub.materials.append(mats[key])
    _link_obj("Mini_Submersible_NEMO2", m_sub, col)

    # 7. Giant Crystal-Clear Acrylic Front Bubble Cockpit
    bm_b = bmesh.new()
    bmesh.ops.create_uvsphere(bm_b, u_segments=36, v_segments=20, radius=0.535)
    to_del = [v for v in bm_b.verts if v.co.x < -0.02]
    bmesh.ops.delete(bm_b, geom=to_del, context="VERTS")
    bmesh.ops.transform(bm_b, matrix=sub_mat @ Matrix.Translation((0.58, 0.0, 0.0)), verts=bm_b.verts)
    for f in bm_b.faces:
        f.smooth = True
    m_b = bpy.data.meshes.new("SubAcrylicBubble")
    bm_b.to_mesh(m_b)
    bm_b.free()
    m_b.materials.append(mats["sub_bubble_glass"])
    bub_obj = _link_obj("Sub_Acrylic_Bubble", m_b, col)
    bub_obj.visible_shadow = False

    # 8. Conformal Curved Hull Stencils (NEMO-02 · 探测潜艇) hugging BOTH sides cleanly!
    _create_curved_hull_stencil("Sub_Stencil_Starboard", -1.0, mats["tex_sub_stencil"], sub_mat, col)
    _create_curved_hull_stencil("Sub_Stencil_Port", 1.0, mats["tex_sub_stencil"], sub_mat, col)

    # Cockpit Illuminated Instrument Dashboard
    dash_n = Vector((0.86, 0.0, 0.51)).normalized()
    dash_r = Vector((0.0, -1.0, 0.0))
    dash_u = dash_n.cross(dash_r).normalized()
    if dash_r.cross(dash_u).dot(dash_n) < 0:
        dash_r = -dash_r
    _create_uv_quad_local(
        "Sub_Cockpit_Dashboard",
        Vector((0.76, 0.0, -0.14)),
        dash_r,
        dash_u,
        0.46,
        0.22,
        mats["tex_sub_dash"],
        sub_mat,
        col,
    )

    # Warm glowing cockpit interior light (hidden orb!)
    ld_c = bpy.data.lights.new("Sub_Cockpit_WarmLight", type="POINT")
    ld_c.energy = 110.0
    ld_c.color = (1.0, 0.72, 0.34)
    ld_c.shadow_soft_size = 0.18
    lo_c = bpy.data.objects.new("Sub_Cockpit_WarmLight", ld_c)
    lo_c.location = sub_mat @ Vector((0.68, 0.0, 0.06))
    _hide_light_orb(lo_c)
    col.objects.link(lo_c)

    # 9. Silky Fresnel-Faded Cool-White Searchlight Cone + Real Cycles SPOT Light!
    beam_start = sub_mat @ Vector((0.78, 0.0, 0.46))
    beam_dir = (sub_mat.to_3x3() @ Vector((0.92, 0.0, -0.38))).normalized()
    beam_len = 4.10

    bm_beam = bmesh.new()
    segs = 32
    rings = 10
    rows = []
    for k in range(rings):
        t = k / (rings - 1)
        z = t * beam_len
        rad = 0.14 + t * 1.25
        rows.append([bm_beam.verts.new((math.cos(2 * math.pi * s / segs) * rad, math.sin(2 * math.pi * s / segs) * rad, z)) for s in range(segs)])
    for k in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm_beam.faces.new((rows[k][s], rows[k][sn], rows[k + 1][sn], rows[k + 1][s]))
            f.smooth = True
    m_beam = bpy.data.meshes.new("SubSearchlightBeam")
    bm_beam.to_mesh(m_beam)
    bm_beam.free()
    m_beam.materials.append(mats["searchlight_beam"])
    beam_obj = _link_obj("Sub_Searchlight_Beam", m_beam, col)
    beam_obj.location = beam_start
    beam_obj.rotation_mode = "QUATERNION"
    beam_obj.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(beam_dir)
    beam_obj.visible_shadow = False

    spot_d = bpy.data.lights.new("Sub_Searchlight_Spot", type="SPOT")
    spot_d.energy = 1400.0
    spot_d.color = (0.76, 0.96, 1.0)
    spot_d.spot_size = math.radians(48.0)
    spot_d.spot_blend = 0.58
    spot_d.shadow_soft_size = 0.22
    spot_o = bpy.data.objects.new("Sub_Searchlight_Spot", spot_d)
    spot_o.location = beam_start
    spot_o.rotation_mode = "QUATERNION"
    spot_o.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(beam_dir)
    _hide_light_orb(spot_o)
    col.objects.link(spot_o)


def _build_single_jellyfish(
    name: str,
    pos: Vector,
    scale: float,
    tilt_xy: tuple[float, float],
    bell_mat: bpy.types.Material,
    tent_mat: bpy.types.Material,
    glow_color: tuple[float, float, float],
    seed: int,
    col: bpy.types.Collection,
) -> None:
    """Build a sculpted organic translucent bioluminescent jellyfish with fluted bell, oral ribbons & trailing tentacles."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # 1. Scalloped fluted bell dome
    segs = 40
    rings = 16
    rows = []
    for ir in range(rings):
        t = ir / (rings - 1)
        if t <= 0.84:
            u = t / 0.84
            theta = u * math.pi * 0.56
            r = math.sin(theta) * 0.58 * (1.0 + 0.08 * math.sin(u * math.pi))
            z = math.cos(theta) * 0.42
        else:
            u = (t - 0.84) / 0.16
            r = 0.56 * (1.0 - 0.18 * u)
            z = -0.075 + 0.04 * u
        row = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            flute = 1.0 + 0.065 * (t ** 1.6) * math.sin(ang * 16.0)
            z_scallop = 0.028 * (t ** 2.2) * math.cos(ang * 16.0)
            row.append(bm.verts.new((math.cos(ang) * r * flute, math.sin(ang) * r * flute, z + z_scallop)))
        rows.append(row)

    for ir in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rows[ir][s], rows[ir][sn], rows[ir + 1][sn], rows[ir + 1][s]))
            f.material_index = 0
            f.smooth = True
    f_top = bm.faces.new(rows[0])
    f_top.material_index = 0
    f_top.smooth = True

    # 2. Inner glowing 4-clover gonad core nestled inside the translucent bell
    for gi in range(4):
        gang = gi * math.pi * 0.5 + 0.4
        gc = Vector((math.cos(gang) * 0.15, math.sin(gang) * 0.15, 0.20))
        res_g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.095, matrix=Matrix.Translation(gc) @ Matrix.Diagonal((1.0, 1.0, 0.65, 1.0)))
        for f in bm.faces:
            if all(v in set(res_g["verts"]) for v in f.verts):
                f.material_index = 1
                f.smooth = True

    # 3. 4 Frilly central oral ribbon arms
    for oi in range(4):
        oang = oi * math.pi * 0.5 + rng.uniform(-0.2, 0.2)
        pts, rads = [], []
        length = rng.uniform(1.05, 1.45)
        phase = rng.uniform(0, 6.28)
        for k in range(14):
            u = k / 13.0
            sway = 0.14 * u * math.sin(u * 6.5 + phase)
            r0 = 0.08 + 0.06 * math.sin(u * 4.0)
            px = math.cos(oang) * r0 + sway * math.cos(oang + 1.2)
            py = math.sin(oang) * r0 + sway * math.sin(oang + 1.2)
            pz = 0.06 - u * length
            pts.append(Vector((px, py, pz)))
            rads.append(0.036 * (1.0 - 0.72 * u) * (1.0 + 0.35 * math.sin(u * 14.0)))
        _add_tube(bm, pts, rads, segs=6, mat_idx=1, cap_tip=True)

    # 4. 14 Delicate curving trailing outer tentacles
    for ti in range(14):
        tang = 2.0 * math.pi * ti / 14.0 + rng.uniform(-0.08, 0.08)
        rad_attach = rng.uniform(0.36, 0.48)
        t_len = rng.uniform(1.35, 2.15)
        phase = rng.uniform(0, 6.28)
        drift_x = rng.uniform(0.10, 0.26)
        drift_y = rng.uniform(-0.14, 0.14)
        pts, rads = [], []
        for k in range(15):
            u = k / 14.0
            wx = math.cos(tang) * rad_attach * (1.0 - 0.22 * u) + drift_x * (u ** 1.5) + 0.08 * u * math.sin(u * 7.0 + phase)
            wy = math.sin(tang) * rad_attach * (1.0 - 0.22 * u) + drift_y * (u ** 1.5) + 0.08 * u * math.cos(u * 6.2 + phase)
            wz = -0.02 - u * t_len
            pts.append(Vector((wx, wy, wz)))
            rads.append(max(0.004, 0.014 * (1.0 - 0.75 * u)))
        _add_tube(bm, pts, rads, segs=5, mat_idx=1, cap_tip=False)

    rot = Euler((math.radians(tilt_xy[0]), math.radians(tilt_xy[1]), rng.uniform(0, 6.28)), "XYZ").to_matrix().to_4x4()
    xform = Matrix.Translation(pos) @ rot @ Matrix.Scale(scale, 4)
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(bell_mat)
    mesh.materials.append(tent_mat)
    j_obj = _link_obj(name, mesh, col)
    j_obj.visible_shadow = False

    # Soft ethereal bioluminescent glow light (INVISIBLE to camera/transmission -> ZERO white sphere inside bell!)
    ld = bpy.data.lights.new(f"{name}_Glow", type="POINT")
    ld.energy = 82.0 * scale
    ld.color = glow_color
    ld.shadow_soft_size = 0.26 * scale
    lo = bpy.data.objects.new(f"{name}_Glow", ld)
    lo.location = pos
    _hide_light_orb(lo)
    col.objects.link(lo)


def build_bioluminescent_jellyfish(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Place 6 sculpted luminous jellyfish framing the upper observatory dome & submarine gracefully."""
    specs = [
        ("Jellyfish_Hero_Cyan", Vector((-2.65, 2.35, 5.85)), 0.96, (-16.0, 14.0), "jelly_cyan", "jelly_tent_cyan", (0.10, 0.92, 1.0), 301),
        ("Jellyfish_Hero_Coral", Vector((3.85, -1.35, 5.55)), 0.90, (15.0, -16.0), "jelly_coral", "jelly_tent_coral", (1.0, 0.26, 0.54), 302),
        ("Jellyfish_Hero_Violet", Vector((-2.75, -3.45, 5.45)), 0.80, (12.0, 18.0), "jelly_violet", "jelly_tent_violet", (0.68, 0.20, 1.0), 303),
        ("Jellyfish_Upper_Cyan", Vector((3.25, 3.35, 6.35)), 0.74, (-14.0, -12.0), "jelly_cyan", "jelly_tent_cyan", (0.10, 0.92, 1.0), 304),
        ("Jellyfish_Left_Violet", Vector((-4.25, -1.65, 5.15)), 0.70, (18.0, 12.0), "jelly_violet", "jelly_tent_violet", (0.68, 0.20, 1.0), 305),
        ("Jellyfish_Back_Coral", Vector((-0.85, 4.10, 6.35)), 0.68, (-12.0, 16.0), "jelly_coral", "jelly_tent_coral", (1.0, 0.26, 0.54), 306),
    ]
    for name, pos, sc, tilt, bkey, tkey, gcol, seed in specs:
        _build_single_jellyfish(name, pos, sc, tilt, mats[bkey], mats[tkey], gcol, seed, col)


def _add_staghorn_branch(
    bm: bmesh.types.BMesh,
    p0: Vector,
    direction: Vector,
    length: float,
    radius: float,
    depth: int,
    mat_idx: int,
    rng: random.Random,
) -> None:
    p_mid = p0 + direction * (length * 0.52) + Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0.03))
    p1 = p0 + direction * length
    _add_tube(bm, [p0, p_mid, p1], [radius, radius * 0.78, radius * 0.58], segs=7, mat_idx=mat_idx, cap_tip=True)
    if depth <= 0:
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius * 0.68, matrix=Matrix.Translation(p1))
        for f in bm.faces:
            if all(v in set(res["verts"]) for v in f.verts):
                f.material_index = mat_idx
                f.smooth = True
        return
    n_child = 2 if depth == 1 else rng.choice([2, 3])
    for ci in range(n_child):
        yaw = rng.uniform(0, 6.28)
        spread = rng.uniform(0.32, 0.62)
        d_new = (direction + Vector((math.cos(yaw) * spread, math.sin(yaw) * spread, rng.uniform(0.25, 0.55)))).normalized()
        _add_staghorn_branch(bm, p1, d_new, length * rng.uniform(0.62, 0.78), radius * 0.68, depth - 1, mat_idx, rng)


def build_neon_corals_anemones_and_kelp(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build lush glowing staghorn corals, tube sponges, brain corals, sea anemones & framing kelp."""
    bm = bmesh.new()
    # Slots: 0=coral_cyan, 1=coral_magenta, 2=coral_coral, 3=coral_violet, 4=coral_amber, 5=kelp_bio
    rng = random.Random(515)

    # 1. Lush Branching Staghorn Coral Clusters (richly illuminating front-left reef garden under NEMO-02 beam!)
    staghorn_spots = [
        (-3.55, -3.25, 0.46, 0), (-2.75, -3.55, 0.44, 1), (-1.95, -3.35, 0.45, 2),
        (-1.15, -3.75, 0.42, 0), (-4.05, -2.35, 0.42, 3), (-2.35, -4.35, 0.38, 4),
        (-0.25, -3.85, 0.38, 1), (-3.15, -2.05, 0.40, 2), (-4.45, -1.15, 0.38, 0),
        (-1.65, -2.45, 0.38, 3), (1.15, -3.65, 0.36, 0),
        # Framing dome perimeter & right ridge
        (-1.95, 1.65, 0.36, 2), (2.25, -3.05, 0.38, 3), (3.15, -3.25, 0.34, 4),
        (4.65, -2.35, 0.38, 1),
        # Back volcanic ridges
        (-3.65, 3.75, 0.46, 0), (-2.35, 4.25, 0.40, 3), (3.85, 3.75, 0.44, 2),
        (4.55, 1.95, 0.38, 1), (-4.65, 2.35, 0.40, 1),
    ]
    for cx, cy, base_len, m_idx in staghorn_spots:
        gz = get_seabed_height(cx, cy) - 0.04
        for stem in range(rng.choice([2, 3])):
            ang = rng.uniform(0, 6.28)
            d0 = Vector((math.cos(ang) * 0.25, math.sin(ang) * 0.25, 1.0)).normalized()
            p0 = Vector((cx + rng.uniform(-0.12, 0.12), cy + rng.uniform(-0.12, 0.12), gz))
            _add_staghorn_branch(bm, p0, d0, base_len * rng.uniform(0.88, 1.22), 0.062, 2, m_idx, rng)

    # 2. Glowing Clustered Tube Sponges
    sponge_spots = [
        (-3.25, -2.75, 1), (-1.45, -4.25, 3), (-4.35, -3.15, 4), (2.45, -4.15, 4),
        (-3.45, 2.65, 1), (4.35, 2.95, 3), (0.65, -3.95, 0), (-2.55, 2.15, 3),
    ]
    for sx, sy, m_idx in sponge_spots:
        gz = get_seabed_height(sx, sy) - 0.05
        for ti in range(rng.randint(4, 6)):
            ang = rng.uniform(0, 6.28)
            dist = rng.uniform(0.0, 0.28)
            h_t = rng.uniform(0.36, 0.78)
            r_t = rng.uniform(0.058, 0.098)
            p0 = Vector((sx + math.cos(ang) * dist, sy + math.sin(ang) * dist, gz))
            p1 = p0 + Vector((math.cos(ang) * 0.14, math.sin(ang) * 0.14, h_t))
            _add_cyl(bm, p0, p1, r_t * 0.85, r_t * 1.14, segs=12, mat_idx=m_idx, cap=False)

    # 3. Sculpted Bioluminescent Brain Corals & Sea Anemone Bouquets
    anemone_spots = [
        (-2.35, -2.95, 0), (-3.65, -3.75, 2), (-0.85, -3.15, 3), (-1.75, -3.85, 4),
        (2.85, -3.65, 2), (4.65, -1.65, 0), (-3.95, 0.95, 1), (3.65, 2.65, 0),
        (0.25, -4.35, 2), (1.65, -4.05, 1), (-2.85, -1.65, 0),
    ]
    for ax, ay, m_idx in anemone_spots:
        gz = get_seabed_height(ax, ay)
        res_b = bmesh.ops.create_icosphere(
            bm, subdivisions=2, radius=0.23,
            matrix=Matrix.Translation((ax, ay, gz + 0.06)) @ Matrix.Diagonal((1.15, 1.0, 0.62, 1.0)),
        )
        for f in bm.faces:
            if all(v in set(res_b["verts"]) for v in f.verts):
                f.material_index = m_idx
                f.smooth = True
        for k in range(14):
            ang = 2.0 * math.pi * k / 14.0 + rng.uniform(-0.1, 0.1)
            spread = rng.uniform(0.18, 0.34)
            h_a = rng.uniform(0.24, 0.44)
            p0 = Vector((ax + math.cos(ang) * 0.06, ay + math.sin(ang) * 0.06, gz + 0.14))
            p1 = p0 + Vector((math.cos(ang) * spread * 0.6, math.sin(ang) * spread * 0.6, h_a * 0.65))
            p2 = p0 + Vector((math.cos(ang) * spread, math.sin(ang) * spread, h_a))
            _add_tube(bm, [p0, p1, p2], [0.024, 0.018, 0.011], segs=6, mat_idx=m_idx, cap_tip=True)

    # 4. Graceful Swaying Bioluminescent Kelp Fronds STRICTLY along Back & Far-Side Ridges (ZERO foreground occlusion!)
    kelp_spots = [
        (-4.65, 3.65, 3.9), (-4.15, 4.25, 4.4), (-3.25, 4.55, 3.6), (-4.95, 1.85, 3.2),
        (4.65, 3.65, 4.0), (4.15, 4.35, 3.6), (4.95, 1.55, 3.3), (4.85, -0.45, 2.8),
    ]
    for kx, ky, kh in kelp_spots:
        gz = get_seabed_height(kx, ky) - 0.08
        for frond in range(3):
            ox = kx + rng.uniform(-0.28, 0.28)
            oy = ky + rng.uniform(-0.28, 0.28)
            h_f = kh * rng.uniform(0.75, 1.15)
            phase = rng.uniform(0, 6.28)
            pts, rads = [], []
            for k in range(16):
                u = k / 15.0
                sx = ox + 0.30 * u * math.sin(u * 4.5 + phase)
                sy = oy + 0.24 * u * math.cos(u * 3.8 + phase)
                sz = gz + u * h_f
                pts.append(Vector((sx, sy, sz)))
                rads.append(max(0.010, 0.030 * (1.0 - 0.68 * u)))
            _add_tube(bm, pts, rads, segs=6, mat_idx=5, cap_tip=True)
            # Graceful sinuous drooping ribbon kelp blades!
            for k in range(4, 14, 2):
                p_st = pts[k]
                lang = phase + k * 1.45
                dx, dy = math.cos(lang), math.sin(lang)
                p1 = p_st + Vector((dx * 0.16, dy * 0.16, 0.10))
                p2 = p_st + Vector((dx * 0.36, dy * 0.36, 0.08))
                p3 = p_st + Vector((dx * 0.50, dy * 0.50, -0.02))
                _add_tube(bm, [p_st, p1, p2, p3], [0.012, 0.044, 0.032, 0.006], segs=5, mat_idx=5, cap_tip=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("BioluminescentReefAndKelp")
    bm.to_mesh(mesh)
    bm.free()
    for key in ["coral_cyan", "coral_magenta", "coral_coral", "coral_violet", "coral_amber", "kelp_bio"]:
        mesh.materials.append(mats[key])
    _link_obj("Bioluminescent_Reef_And_Kelp", mesh, col)

    # Soft bioluminescent reef ground-glow accent lights (INVISIBLE orbs -> ZERO giant glowing white/pink balls!)
    for idx, (loc, col_rgb, en) in enumerate([
        (Vector((-2.85, -3.25, 1.15)), (0.10, 0.92, 1.0), 135.0),
        (Vector((-1.25, -3.65, 1.05)), (1.0, 0.22, 0.68), 120.0),
    ]):
        ld = bpy.data.lights.new(f"Reef_Biolum_Glow_{idx}", type="POINT")
        ld.energy = en
        ld.color = col_rgb
        ld.shadow_soft_size = 0.55
        lo = bpy.data.objects.new(f"Reef_Biolum_Glow_{idx}", ld)
        lo.location = loc
        _hide_light_orb(lo)
        col.objects.link(lo)


def build_neon_fish_school(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build a graceful curving school of 22 glowing neon deep-sea fish arching between submarine and reef."""
    bm = bmesh.new()
    rng = random.Random(808)

    n_fish = 22
    for i in range(n_fish):
        u = i / (n_fish - 1)
        # Graceful schooling ribbon curving across the front-left neon reef under the submarine beam (ZERO badge occlusion!)
        fx = -3.85 + u * 3.25 + rng.uniform(-0.24, 0.24)
        fy = -3.65 + 0.85 * math.sin(u * math.pi * 1.10) + rng.uniform(-0.22, 0.22)
        fz = 1.15 + 0.78 * u + 0.16 * math.sin(u * 5.0) + rng.uniform(-0.12, 0.12)

        dx = 3.25
        dy = 0.85 * math.pi * 1.10 * math.cos(u * math.pi * 1.10)
        dz = 0.78
        fwd = Vector((dx, dy, dz)).normalized()
        q = Vector((1.0, 0.0, 0.0)).rotation_difference(fwd)
        sc = rng.uniform(0.085, 0.125)
        mat_f = Matrix.Translation((fx, fy, fz)) @ q.to_matrix().to_4x4() @ Matrix.Scale(sc, 4)

        res_b = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in res_b["verts"]:
            v.co = mat_f @ Vector((v.co.x * 1.45, v.co.y * 0.32, v.co.z * 0.56))
        tv0 = bm.verts.new(mat_f @ Vector((-1.25, 0.0, 0.0)))
        tv1 = bm.verts.new(mat_f @ Vector((-2.15, 0.0, 0.65)))
        tv2 = bm.verts.new(mat_f @ Vector((-1.78, 0.0, 0.0)))
        tv3 = bm.verts.new(mat_f @ Vector((-2.15, 0.0, -0.65)))
        bm.faces.new((tv0, tv1, tv2))
        bm.faces.new((tv0, tv2, tv3))

    for f in bm.faces:
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("NeonFishSchool")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["fish_neon"])
    _link_obj("Neon_Fish_School", mesh, col)


def build_rising_gas_bubbles(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build shimmering rising strings of translucent silver-blue gas bubbles from hydrothermal vent & sub thrusters."""
    bm = bmesh.new()
    rng = random.Random(909)
    vx, vy = VENT_POS

    streams = [
        (vx + 0.0, vy + 0.0, 1.90, 7.70, 30, 0.042, 0.125),
        (vx + 0.45, vy + 0.25, 1.55, 7.55, 24, 0.032, 0.098),
        (vx - 0.36, vy + 0.32, 1.45, 7.40, 22, 0.030, 0.092),
        (vx + 0.20, vy - 0.42, 1.35, 7.20, 20, 0.028, 0.085),
    ]
    for sx, sy, z0, z1, count, r_min, r_max in streams:
        phase = rng.uniform(0, 6.28)
        for k in range(count):
            t = k / max(1, count - 1)
            z = z0 + t * (z1 - z0) + rng.uniform(-0.08, 0.08)
            swirl = 0.08 + 0.34 * t
            bx = sx + math.cos(t * 7.5 + phase) * swirl + rng.uniform(-0.06, 0.06)
            by = sy + math.sin(t * 7.5 + phase) * swirl + rng.uniform(-0.06, 0.06)
            rad = rng.uniform(r_min, r_max) * (0.75 + 0.55 * t)
            mat_b = Matrix.Translation((bx, by, z)) @ Matrix.Diagonal((rad, rad, rad * 0.86, 1.0))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=mat_b)

    # Fine bubble trail rising behind NEMO-02 rear brass propeller!
    sub_mat = Matrix.Translation(SUB_POS) @ SUB_EULER.to_matrix().to_4x4()
    prop_world = sub_mat @ Vector((-1.65, 0.0, 0.0))
    back_dir = (sub_mat.to_3x3() @ Vector((-1.0, 0.0, 0.0))).normalized()
    for k in range(26):
        t = k / 25.0
        pos = prop_world + back_dir * (0.15 + t * 1.40) + Vector((rng.uniform(-0.16, 0.16) * t, rng.uniform(-0.16, 0.16) * t, t * t * 1.95))
        if abs(pos.x) < 5.4 and abs(pos.y) < 5.4 and pos.z < 7.75:
            rad = rng.uniform(0.022, 0.066)
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad, matrix=Matrix.Translation(pos))

    # Fine ambient micro-bubble ribbons ascending near dome base relief valves
    for vx2, vy2 in [(DOME_CENTER[0] - 2.35, DOME_CENTER[1] + 1.45), (DOME_CENTER[0] + 2.45, DOME_CENTER[1] + 1.55)]:
        for k in range(12):
            t = k / 11.0
            z = 1.15 + t * 6.0
            bx = vx2 + 0.16 * math.sin(t * 8.0 + vx2)
            by = vy2 + 0.16 * math.cos(t * 7.0 + vy2)
            rad = rng.uniform(0.024, 0.056)
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad, matrix=Matrix.Translation((bx, by, z)))

    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new("RisingGasBubbles")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["bubble_glass"])
    bub_obj = _link_obj("Rising_Gas_Bubbles", mesh, col)
    bub_obj.visible_shadow = False
