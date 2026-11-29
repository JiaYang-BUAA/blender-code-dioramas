"""Animation-Ready Aurora Borealis Curtains, Sculpted Arctic Blue Whale,
Underwater Diving Penguins & Rising Bubble Trails (Round 2 Refined).

Round 2 Refinements:
- Soaring, slightly taller & more dynamic sinuous Aurora Curtains (`Z = +2.25 .. +5.35m`).
- Anatomically refined Arctic Blue Whale: sleeker tapered U-shaped rostrum, fuller gracefully
  swept hydrodynamic pectoral flippers (NOT skinny needles!), and a broad forked horizontal
  crescent tail fluke banked gracefully (~28 deg) so both twin fluke lobes + median V-notch
  read unmistakably in `hero`, `close2`, AND `alt`!
- Repositioned diving penguin #2 cleanly INSIDE the newly opened glowing diagonal Ice Arch!
- More organic, scattered pearlescent rising bubble clouds (NO stiff pearl-necklace line!).
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix


def _finish_bm(
    name: str,
    bm: bmesh.types.BMesh,
    col: bpy.types.Collection,
    mats: list[bpy.types.Material],
    smooth: bool = True,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


# ==============================================================================
# 1. DANCING TRANSLUCENT AURORA BOREALIS CURTAINS (`Aurora_Curtains`)
# ==============================================================================
def build_aurora_curtains(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    def _curtain_ribbon(pts_fn, z_bot_fn, height_fn, lean_vec: Vector, n_u: int = 88, n_v: int = 16) -> None:
        grid: list[list[bmesh.types.BMVert]] = []
        for iv in range(n_v + 1):
            v = iv / n_v
            row = []
            for iu in range(n_u + 1):
                u = iu / n_u
                bx, by = pts_fn(u)
                zb = z_bot_fn(u)
                hh = height_fn(u)
                pleat = 0.24 * math.sin(u * math.tau * 3.6 + v * 0.9) * (0.35 + 0.65 * v)
                px = bx + lean_vec.x * v + pleat * 0.55
                py = by + lean_vec.y * v + pleat * 0.85
                pz = zb + hh * v
                row.append(bm.verts.new((px, py, pz)))
            grid.append(row)

        for iv in range(n_v):
            v0, v1 = iv / n_v, (iv + 1) / n_v
            for iu in range(n_u):
                u0, u1 = iu / n_u, (iu + 1) / n_u
                f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                f.material_index = 0
                f.smooth = True
                for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    loop[uv_layer].uv = uv

    # Curtain 1: Sweeping hero emerald-to-amethyst ribbon soaring gracefully over the camp!
    _curtain_ribbon(
        pts_fn=lambda u: (
            -4.7 + 9.6 * u + 0.58 * math.sin(u * math.tau * 1.4),
            1.65 + 1.50 * math.sin(u * math.pi * 1.35 - 0.35) + 0.48 * math.cos(u * math.tau * 2.2),
        ),
        z_bot_fn=lambda u: 2.38 + 0.42 * math.sin(u * math.pi * 1.5) + 0.14 * math.cos(u * math.tau * 2.5),
        height_fn=lambda u: 2.25 + 0.55 * math.sin(u * math.pi),
        lean_vec=Vector((-0.42, 0.56, 0.0)),
    )

    # Curtain 2: Secondary gracefully curling mid-sky ribbon sweeping diagonally across dome & mast!
    _curtain_ribbon(
        pts_fn=lambda u: (
            -4.0 + 8.0 * u - 0.48 * math.cos(u * math.tau * 1.6),
            -0.30 + 2.40 * math.sin(u * math.pi * 1.15 + 0.25) + 0.40 * math.sin(u * math.tau * 2.8),
        ),
        z_bot_fn=lambda u: 2.66 + 0.35 * math.cos(u * math.pi * 1.4) + 0.12 * math.sin(u * math.tau * 2.0),
        height_fn=lambda u: 2.10 + 0.42 * math.sin(u * math.pi),
        lean_vec=Vector((0.34, 0.50, 0.0)),
    )

    # Curtain 3: Upper halo ribbon catching gorgeous depth in both `hero` and `alt`!
    _curtain_ribbon(
        pts_fn=lambda u: (
            -2.8 + 6.8 * u + 0.42 * math.sin(u * math.tau * 1.8 + 0.7),
            2.75 - 1.50 * math.cos(u * math.pi * 1.2) + 0.38 * math.sin(u * math.tau * 2.4),
        ),
        z_bot_fn=lambda u: 2.88 + 0.32 * math.sin(u * math.pi * 1.8),
        height_fn=lambda u: 2.00 + 0.36 * math.sin(u * math.pi),
        lean_vec=Vector((-0.26, 0.62, 0.0)),
    )

    aurora_obj = _finish_bm("Aurora_Curtains", bm, col, [mats["aurora"]], smooth=True)
    aurora_obj.visible_shadow = False
    return aurora_obj


# ==============================================================================
# 2. SCULPTED GRACEFUL ARCTIC BLUE WHALE (`Underwater_Blue_Whale`)
# ==============================================================================
def _eval_cubic_bezier(p0: Vector, p1: Vector, p2: Vector, p3: Vector, t: float) -> Vector:
    u = 1.0 - t
    return (u ** 3) * p0 + 3.0 * (u ** 2) * t * p1 + 3.0 * u * (t ** 2) * p2 + (t ** 3) * p3


def _eval_cubic_bezier_deriv(p0: Vector, p1: Vector, p2: Vector, p3: Vector, t: float) -> Vector:
    u = 1.0 - t
    return 3.0 * (u ** 2) * (p1 - p0) + 6.0 * u * t * (p2 - p1) + 3.0 * (t ** 2) * (p3 - p2)


def build_underwater_blue_whale(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, list[Vector]]:
    """Sculpted ~5.35m Arctic Blue Whale with sleek tapered rostrum, ventral throat pleats,
    curved broad pectoral flippers & unmistakable forked crescent horizontal tail fluke!
    """
    p0 = Vector((2.20, -2.05, -3.32))   # Sleek rostrum tip
    p1 = Vector((0.82, -3.52, -3.82))   # Broad pectoral/throat curve
    p2 = Vector((-1.42, -3.48, -4.45))  # Sleek mid-posterior torso
    p3 = Vector((-3.08, -1.45, -5.02))  # Forked horizontal tail fluke notch

    def spine_pos(t: float) -> Vector:
        return _eval_cubic_bezier(p0, p1, p2, p3, t)

    def spine_frame(t: float) -> tuple[Vector, Vector, Vector]:
        tang = _eval_cubic_bezier_deriv(p0, p1, p2, p3, max(0.001, min(0.999, t))).normalized()
        world_up = Vector((0.0, 0.0, 1.0))
        right = world_up.cross(tang).normalized()
        up = tang.cross(right).normalized()
        # Smooth organic banking roll: gentle -14 deg at torso, twisting gracefully to -32 deg
        # at the tail fluke so both broad crescent fluke lobes fan open toward `hero` & `close2`!
        roll = math.radians(-14.0) * math.sin(t * math.pi) + math.radians(-28.0) * (t ** 2.2)
        cr, sr = math.cos(roll), math.sin(roll)
        right_r = right * cr + up * sr
        up_r = -right * sr + up * cr
        return tang, right_r, up_r

    def whale_profile(t: float) -> tuple[float, float, float, float]:
        if t < 0.001:
            return 0.018, 0.012, 0.012, 0.0
        # Sleeker tapered U-shaped Blue Whale rostrum (slightly longer graceful snout!)
        if t < 0.30:
            u = t / 0.30
            hw = 0.48 * (u ** 0.68)
            ht = 0.33 * (u ** 0.80)
            hb = 0.44 * (u ** 0.72)
        else:
            u = (t - 0.30) / 0.70
            hw = 0.48 * ((1.0 - u) ** 1.38) + 0.045 * (1.0 - u) + 0.032
            ht = 0.33 * ((1.0 - u) ** 1.06) + 0.062 * (1.0 - u) + 0.038
            hb = 0.44 * ((1.0 - u) ** 1.24) + 0.052 * (1.0 - u) + 0.034
        ht += 0.044 * math.exp(-(((t - 0.18) / 0.045) ** 2))  # blowhole splashguard
        ht += 0.035 * math.exp(-(((t - 0.73) / 0.06) ** 2))   # dorsal ridge base
        camber = 0.045 * math.sin(t * math.pi * 1.4)
        return hw, ht, hb, camber

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    n_t = 52
    n_c = 36
    rings: list[list[bmesh.types.BMVert]] = []

    for it in range(1, n_t):
        t = it / n_t
        c_pos = spine_pos(t)
        tang, right, up = spine_frame(t)
        hw, ht, hb, camb = whale_profile(t)

        pleat_env = 0.0
        if 0.05 < t < 0.54:
            pleat_env = math.sin(((t - 0.05) / 0.49) * math.pi) ** 0.75

        rv = []
        for ic in range(n_c):
            theta = 2.0 * math.pi * ic / n_c
            sin_th = math.sin(theta)
            cos_th = math.cos(theta)

            x_loc = sin_th * hw
            if cos_th >= 0.0:
                flat = 0.82 if t < 0.24 else 1.0
                z_loc = (cos_th ** flat) * ht
            else:
                z_loc = -((-cos_th) ** 0.92) * hb

            if t > 0.62:
                keel_w = (t - 0.62) / 0.38
                if abs(sin_th) < 0.22:
                    ridge_boost = (1.0 - abs(sin_th) / 0.22) * 0.055 * keel_w
                    z_loc += ridge_boost if cos_th > 0 else -ridge_boost * 0.8

            # Real sculpted longitudinal ventral throat pleats
            if pleat_env > 0.0 and cos_th < -0.20:
                v_mask = min(1.0, (-cos_th - 0.20) / 0.55)
                z_loc += math.cos(theta * 24.0) * 0.020 * pleat_env * v_mask

            if t < 0.23 and -0.18 < cos_th < 0.06:
                m_fac = math.exp(-(((cos_th + 0.06) / 0.060) ** 2)) * (1.0 - t / 0.23)
                x_loc *= (1.0 - 0.09 * m_fac)

            rv.append(bm.verts.new(c_pos + right * x_loc + up * (z_loc + camb)))
        rings.append(rv)

    for ir in range(len(rings) - 1):
        t0, t1 = (ir + 1) / n_t, (ir + 2) / n_t
        for ic in range(n_c):
            ni = (ic + 1) % n_c
            dv0 = 0.5 * (1.0 - math.cos(2.0 * math.pi * ic / n_c))
            dv1 = 0.5 * (1.0 - math.cos(2.0 * math.pi * ni / n_c))
            f = bm.faces.new((rings[ir][ic], rings[ir + 1][ic], rings[ir + 1][ni], rings[ir][ni]))
            f.material_index = 0
            f.smooth = True
            for loop, uv in zip(f.loops, [(dv0, t0), (dv0, t1), (dv1, t1), (dv1, t0)]):
                loop[uv_layer].uv = uv

    nose_v = bm.verts.new(spine_pos(0.0))
    tail_v = bm.verts.new(spine_pos(1.0))
    for ic in range(n_c):
        ni = (ic + 1) % n_c
        dv0 = 0.5 * (1.0 - math.cos(2.0 * math.pi * ic / n_c))
        fn = bm.faces.new((nose_v, rings[0][ni], rings[0][ic]))
        fn.material_index = 0
        fn.smooth = True
        for loop in fn.loops:
            loop[uv_layer].uv = (dv0, 0.0)
        ft = bm.faces.new((tail_v, rings[-1][ic], rings[-1][ni]))
        ft.material_index = 0
        ft.smooth = True
        for loop in ft.loops:
            loop[uv_layer].uv = (dv0, 1.0)

    def _add_airfoil_fin(root_pos: Vector, span_dir: Vector, chord_dir: Vector, normal_dir: Vector, stations: list[tuple[float, float, float, float, float]], dv_uv: float = 0.25):
        n_a = 14
        f_rings = []
        for s_dist, sweep, droop, chord, thick in stations:
            c_center = root_pos + span_dir * s_dist + chord_dir * sweep + normal_dir * droop
            rv = []
            for k in range(n_a):
                ang = 2.0 * math.pi * k / n_a
                u_c = 0.5 * (1.0 - math.cos(ang))
                y_foil = (u_c - 0.34) * chord
                z_foil = math.sin(ang) * thick * (1.0 - 0.42 * u_c)
                rv.append(bm.verts.new(c_center + chord_dir * y_foil + normal_dir * z_foil))
            f_rings.append(rv)
        for i in range(len(f_rings) - 1):
            for k in range(n_a):
                nk = (k + 1) % n_a
                f = bm.faces.new((f_rings[i][k], f_rings[i + 1][k], f_rings[i + 1][nk], f_rings[i][nk]))
                f.material_index = 0
                f.smooth = True
                for loop in f.loops:
                    loop[uv_layer].uv = (dv_uv if k < n_a // 2 else 0.74, 0.35)
        tip_center = root_pos + span_dir * (stations[-1][0] + 0.04) + chord_dir * (stations[-1][1] + 0.03) + normal_dir * stations[-1][2]
        tv = bm.verts.new(tip_center)
        for k in range(n_a):
            nk = (k + 1) % n_a
            f = bm.faces.new((f_rings[-1][k], tv, f_rings[-1][nk]))
            f.material_index = 0
            f.smooth = True
            for loop in f.loops:
                loop[uv_layer].uv = (dv_uv, 0.35)

    # Gracefully curved, fuller hydrodynamic pectoral flippers (true Blue Whale silhouette!)
    t_pec = 0.31
    c_pec = spine_pos(t_pec)
    tang_p, right_p, up_p = spine_frame(t_pec)
    pec_stations = [
        (0.00, 0.00, 0.00, 0.44, 0.068),
        (0.24, 0.18, -0.05, 0.40, 0.054),
        (0.52, 0.42, -0.12, 0.33, 0.040),
        (0.78, 0.66, -0.17, 0.23, 0.026),
        (0.98, 0.86, -0.19, 0.11, 0.013),
    ]
    for side in (-1.0, 1.0):
        root = c_pec + right_p * (side * 0.38) - up_p * 0.16
        span_d = (right_p * side * 0.92 - up_p * 0.22).normalized()
        _add_airfoil_fin(root, span_d, tang_p, up_p, pec_stations, dv_uv=0.22)

    # Small curved dorsal fin (t = 0.73)
    t_dor = 0.73
    c_dor = spine_pos(t_dor)
    tang_d, right_d, up_d = spine_frame(t_dor)
    _, ht_d, _, camb_d = whale_profile(t_dor)
    dor_root = c_dor + up_d * (ht_d + camb_d - 0.04)
    _add_airfoil_fin(
        dor_root,
        up_d,
        tang_d,
        right_d,
        [(0.00, 0.00, 0.0, 0.34, 0.042), (0.11, 0.08, 0.0, 0.22, 0.026), (0.20, 0.17, 0.0, 0.11, 0.012)],
        dv_uv=0.10,
    )

    # Broad iconic forked crescent horizontal tail fluke (distinct twin lobes + crisp central notch!)
    t_flk = 0.965
    c_flk = spine_pos(t_flk)
    tang_f, right_f, up_f = spine_frame(t_flk)
    fluke_stations = [
        (0.00, -0.04, 0.00, 0.36, 0.052),
        (0.22, 0.10, 0.02, 0.56, 0.046),
        (0.50, 0.28, 0.05, 0.46, 0.034),
        (0.78, 0.48, 0.06, 0.28, 0.020),
        (0.96, 0.64, 0.05, 0.11, 0.010),
    ]
    for side in (-1.0, 1.0):
        # Offset each lobe slightly off center so a true crisp median V-notch separates left & right fluke blades!
        root = c_flk + right_f * (side * 0.045)
        span_d = (right_f * side).normalized()
        _add_airfoil_fin(root, span_d, tang_f, up_f, fluke_stations, dv_uv=0.18)

    # Glossy dark eyes
    t_eye = 0.22
    c_eye = spine_pos(t_eye)
    _, right_e, up_e = spine_frame(t_eye)
    hw_e, _, _, camb_e = whale_profile(t_eye)
    for side in (-1.0, 1.0):
        ep = c_eye + right_e * (side * (hw_e * 0.96)) + up_e * (camb_e - 0.04)
        res_e = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.034, matrix=Matrix.Translation(ep))
        for v in res_e["verts"]:
            for f in v.link_faces:
                f.material_index = 1
                f.smooth = True

    whale_obj = _finish_bm("Underwater_Blue_Whale", bm, col, [mats["whale_skin"], mats["whale_eye"]], smooth=True)
    sub = whale_obj.modifiers.new("Subsurf_Whale", type="SUBSURF")
    sub.levels = 1
    sub.render_levels = 1

    bubble_anchors = [
        spine_pos(0.18) + spine_frame(0.18)[2] * 0.36,
        spine_pos(0.34) + spine_frame(0.34)[1] * -0.82,
        spine_pos(0.94) + spine_frame(0.94)[2] * 0.12,
    ]
    return whale_obj, bubble_anchors


# ==============================================================================
# 3. 4 STREAMLINED UNDERWATER DIVING PENGUINS (`Swimming_Penguins`)
# ==============================================================================
def _add_diving_penguin(
    bm: bmesh.types.BMesh,
    pos: Vector,
    forward_dir: Vector,
    bank_rad: float = 0.0,
    scale: float = 0.68,
) -> Vector:
    fwd = forward_dir.normalized()
    w_up = Vector((0.0, 0.0, 1.0))
    if abs(fwd.dot(w_up)) > 0.96:
        w_up = Vector((1.0, 0.0, 0.0))
    right = fwd.cross(w_up).normalized()
    up = right.cross(fwd).normalized()
    cb, sb = math.cos(bank_rad), math.sin(bank_rad)
    right_b = right * cb + up * sb
    up_b = -right * sb + up * cb

    rot_m = Matrix((
        (right_b.x, fwd.x, up_b.x, 0.0),
        (right_b.y, fwd.y, up_b.y, 0.0),
        (right_b.z, fwd.z, up_b.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    xf = Matrix.Translation(pos) @ rot_m @ Matrix.Scale(scale, 4)

    n_u = 14
    stations = [
        (-0.44, 0.022, 0.020),
        (-0.32, 0.075, 0.070),
        (-0.14, 0.145, 0.135),
        (0.06, 0.165, 0.150),
        (0.22, 0.115, 0.110),
        (0.34, 0.088, 0.084),
        (0.42, 0.055, 0.052),
    ]
    rings = []
    for yy, rx, rz in stations:
        rings.append([bm.verts.new(xf @ Vector((math.cos(2.0 * math.pi * iu / n_u) * rx, yy, math.sin(2.0 * math.pi * iu / n_u) * rz))) for iu in range(n_u)])

    for ir in range(len(rings) - 1):
        y_mid = 0.5 * (stations[ir][0] + stations[ir + 1][0])
        for iu in range(n_u):
            ni = (iu + 1) % n_u
            a_mid = 2.0 * math.pi * (iu + 0.5) / n_u
            f = bm.faces.new((rings[ir][iu], rings[ir + 1][iu], rings[ir + 1][ni], rings[ir][ni]))
            if math.sin(a_mid) < -0.12 and y_mid < 0.28:
                f.material_index = 2 if (0.14 < y_mid < 0.28 and abs(math.cos(a_mid)) > 0.45) else 1
            else:
                f.material_index = 2 if (0.20 < y_mid < 0.34 and abs(math.sin(a_mid)) < 0.30) else 0
            f.smooth = True

    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0

    b0 = xf @ Vector((0.0, 0.40, -0.005))
    b1 = xf @ Vector((0.0, 0.56, -0.015))
    mid_b = (b0 + b1) * 0.5
    q_b = Vector((0, 0, 1)).rotation_difference((b1 - b0).normalized())
    res_b = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.022 * scale, radius2=0.003 * scale, depth=(b1 - b0).length, matrix=Matrix.Translation(mid_b) @ q_b.to_matrix().to_4x4())
    for v in res_b["verts"]:
        for f in v.link_faces:
            f.material_index = 3
            f.smooth = True

    for side in (-1.0, 1.0):
        f_xf = xf @ Matrix.Translation(Vector((side * 0.14, 0.08, 0.0))) @ Matrix.Rotation(side * math.radians(-26.0), 4, "Z") @ Matrix.Rotation(side * math.radians(10.0), 4, "Y")
        res_f = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0, matrix=f_xf @ Matrix.Translation(Vector((side * 0.14, -0.04, 0.0))) @ Matrix.Diagonal((0.18, 0.068, 0.018, 1.0)))
        for v in res_f["verts"]:
            for f in v.link_faces:
                f.material_index = 0
                f.smooth = True

    for side in (-1.0, 1.0):
        ft_xf = xf @ Matrix.Translation(Vector((side * 0.045, -0.46, -0.02)))
        res_ft = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0, matrix=ft_xf @ Matrix.Diagonal((0.028, 0.065, 0.014, 1.0)))
        for v in res_ft["verts"]:
            for f in v.link_faces:
                f.material_index = 0
                f.smooth = True

    return xf @ Vector((0.0, -0.50, 0.0))


def build_swimming_penguins(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, list[tuple[Vector, Vector]]]:
    bm = bmesh.new()
    specs = [
        # 1. Plunging cleanly beneath the front-left meltwater cove!
        (Vector((-2.15, -2.05, -1.35)), Vector((0.62, 0.42, -0.66)), math.radians(22.0), 0.72),
        # 2. Gliding RIGHT THROUGH the open glowing diagonal Ice Arch!
        (Vector((-0.55, 0.08, -2.85)), Vector((0.76, -0.48, -0.18)), math.radians(-18.0), 0.76),
        # 3. Banking gracefully right in front of the Ice Arch entrance!
        (Vector((-1.55, -1.45, -2.65)), Vector((0.84, -0.34, 0.22)), math.radians(-26.0), 0.70),
        # 4. Swooping up near the right glacier flank ahead of the Blue Whale!
        (Vector((0.92, -2.28, -2.18)), Vector((0.68, 0.35, 0.56)), math.radians(16.0), 0.70),
    ]
    trails: list[tuple[Vector, Vector]] = []
    for pos, direction, bank, sc in specs:
        tail_pos = _add_diving_penguin(bm, pos, direction, bank_rad=bank, scale=sc)
        trails.append((tail_pos, direction.normalized()))

    obj = _finish_bm("Swimming_Penguins", bm, col, [mats["penguin_black"], mats["penguin_white"], mats["penguin_gold"], mats["penguin_beak"]], smooth=True)
    return obj, trails


# ==============================================================================
# 4. DELICATE ORGANIC RISING BUBBLE TRAILS (`Underwater_Bubbles`)
# ==============================================================================
def build_underwater_bubbles(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    penguin_trails: list[tuple[Vector, Vector]],
    whale_anchors: list[Vector],
) -> bpy.types.Object:
    """Organic swirling streams of delicate varied-size translucent rising bubbles."""
    bm = bmesh.new()
    rng = random.Random(909)

    def _add_bubble(pos: Vector, r: float):
        if pos.z > -0.10:
            return
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(pos))

    for tail_p, fwd_d in penguin_trails:
        for i in range(20):
            t = i / 19.0
            back_dist = 0.08 + t * 1.25
            rise = (t ** 1.35) * 0.96
            spread = 0.05 + 0.16 * t
            bp = tail_p - fwd_d * back_dist + Vector((
                math.sin(t * 9.5 + tail_p.x * 3.0) * 0.10 * t + rng.uniform(-spread, spread),
                math.cos(t * 8.2 + tail_p.y * 3.0) * 0.10 * t + rng.uniform(-spread, spread),
                rise + rng.uniform(-0.04, 0.04),
            ))
            rad = rng.uniform(0.016, 0.048) * (1.0 - 0.30 * t)
            _add_bubble(bp, rad)

    # Organic diffused plume rising gently from Blue Whale blowhole & fins (NO rigid pearl string!)
    for ai, anchor in enumerate(whale_anchors):
        count = 26 if ai == 0 else 14
        max_rise = 2.45 if ai == 0 else 1.50
        for i in range(count):
            t = (i + rng.uniform(-0.3, 0.3)) / max(1, count - 1)
            t = max(0.02, min(1.0, t))
            cone_r = 0.06 + 0.34 * (t ** 1.15)
            ang = rng.uniform(0.0, math.tau)
            rr = rng.uniform(0.15, 1.0) * cone_r
            bp = anchor + Vector((
                math.cos(ang) * rr + 0.12 * math.sin(t * 5.0 + ai),
                math.sin(ang) * rr + 0.10 * math.cos(t * 4.5 + ai),
                0.10 + t * max_rise,
            ))
            rad = rng.uniform(0.015, 0.050) * (0.60 + 0.55 * (1.0 - abs(t - 0.35)))
            _add_bubble(bp, rad)

    # Fine rising sparkles inside the open glowing Underwater Ice Arch!
    for _ in range(34):
        bp = Vector((
            rng.uniform(-1.55, 0.35),
            rng.uniform(-0.85, 0.85),
            rng.uniform(-4.35, -1.65),
        ))
        _add_bubble(bp, rng.uniform(0.014, 0.044))

    obj = _finish_bm("Underwater_Bubbles", bm, col, [mats["bubble"]], smooth=True)
    obj.visible_shadow = False
    return obj
