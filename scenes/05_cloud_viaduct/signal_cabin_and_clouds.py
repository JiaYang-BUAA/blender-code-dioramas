"""Cantilevered Two-Story Bridge-Keeper's Signalman's Cabin, Mechanical Semaphore Signal Post
('Semaphore_Signal_Arm'), Multi-Tiered Sunlit Sea of Clouds ('Cloud_Sea_Layers') &
Soaring Alpine Eagles ('Soaring_Birds') for Diorama #16 (Round 2 Refined).

Round 2 Refinements:
- FIXED diagonal timber cantilever knee-braces! Now built via exact vector orientation directly
  from the front overhanging timber deck beam (Y = -1.94, Z = +2.38) BACK AND DOWN at ~45 deg
  solidly into sculpted granite cliff corbel pockets (Y = -0.80, Z = +1.12)!
- Removed boxy protruding bottom stone slab; braces visibly anchor straight into solid cliff granite!
- Enhanced Signal Cabin panoramic leaded windows with darker recessed interior depth, subtle
  silhouette of 5 red/brass railway signal levers & warm golden-amber tungsten glow!
- Upgraded Cloud_Sea_Layers to subdivisions=3 sculpted cumulus banks in 3 organic depth tiers
  weaving gracefully around the cliff roots & lower piers (no stubby brown spikes poking below!).
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

from cliffs_and_viaduct import DECK_Z, _add_box, _add_cylinder, _add_plaque_quad, _link_mesh


def _add_oriented_beam(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    width_x: float,
    depth_perp: float,
    mat_idx: int = 1,
) -> None:
    """Create a rectangular heavy timber beam connecting p0 -> p1 with 100% exact vector geometry
    (never susceptible to Euler angle sign ambiguity!)."""
    axis = p1 - p0
    length = axis.length
    if length < 1e-5:
        return
    u = axis.normalized()
    ref_x = Vector((1.0, 0.0, 0.0))
    if abs(u.dot(ref_x)) > 0.95:
        ref_x = Vector((0.0, 1.0, 0.0))
    v = u.cross(ref_x).normalized()
    w = v.cross(u).normalized()

    hx = width_x * 0.5
    hd = depth_perp * 0.5
    corners_0 = [
        p0 - w * hx - v * hd,
        p0 + w * hx - v * hd,
        p0 + w * hx + v * hd,
        p0 - w * hx + v * hd,
    ]
    corners_1 = [
        p1 - w * hx - v * hd,
        p1 + w * hx - v * hd,
        p1 + w * hx + v * hd,
        p1 - w * hx + v * hd,
    ]
    v0 = [bm.verts.new(p) for p in corners_0]
    v1 = [bm.verts.new(p) for p in corners_1]
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new((v0[k], v0[kn], v1[kn], v1[k])).material_index = mat_idx
    bm.faces.new((v0[3], v0[2], v0[1], v0[0])).material_index = mat_idx
    bm.faces.new((v1[0], v1[1], v1[2], v1[3])).material_index = mat_idx


def build_cantilevered_signal_cabin(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build the Cantilevered Two-Story Timber-and-Stone Bridge-Keeper's Signalman's Cabin
    with 4 massive diagonal timber knee-braces visibly anchored back into solid cliff granite!"""
    bm = bmesh.new()
    # 0 = cabin_stone, 1 = cabin_timber, 2 = cabin_plaster, 3 = cabin_slate,
    # 4 = window_warm, 5 = wrought_iron, 6 = lamp_warm, 7 = loco_brass, 8 = dark_coping, 9 = loco_crimson

    cx = 4.90
    x0, x1 = 4.18, 5.62
    y_back = -0.68
    y_front_low = -1.78
    y_front_up = -1.86
    y_balc = -2.16
    z_deck = 2.52
    z_mid = 3.46
    z_eave = 4.62
    z_ridge = 5.66

    # ---------------- 1. TIMBER CANTILEVER PLATFORM & 4 TRUE DIAGONAL KNEE-BRACES ----------------
    # Heavy overhanging timber floor platform & longitudinal girders
    _add_box(bm, (cx, -1.34, z_deck - 0.06), (1.66, 1.44, 0.14), mat_idx=1, bevel=0.015)
    _add_box(bm, (cx, -1.94, z_deck - 0.18), (1.70, 0.16, 0.16), mat_idx=1, bevel=0.012)
    _add_box(bm, (cx, -1.32, z_deck - 0.18), (1.64, 0.14, 0.14), mat_idx=1, bevel=0.010)
    # Recessed cliff-wall vertical timber ledger beam bolted directly onto the sheer granite face
    _add_box(bm, (cx, -0.78, 1.80), (1.58, 0.18, 1.38), mat_idx=1, bevel=0.012)

    # 4 MASSIVE Diagonal Timber Cantilever Knee-Braces sloping cleanly DOWN AND BACK into the granite cliff!
    brace_xs = (4.24, 4.68, 5.12, 5.56)
    for bx in brace_xs:
        p_top = Vector((bx, -1.92, z_deck - 0.18))   # Under front overhanging cantilever beam!
        p_bot = Vector((bx, -0.76, 1.12))            # Anchored deeply BACK into solid granite rock!
        _add_oriented_beam(bm, p_bot, p_top, width_x=0.13, depth_perp=0.14, mat_idx=1)

        # Heavy sculpted dark granite corbel bracket pocket seated into rock at lower brace foot
        _add_box(bm, (bx, -0.80, 1.06), (0.24, 0.34, 0.24), mat_idx=8, bevel=0.02)
        # Wrought-iron bolted gusset plates at upper & lower brace joints!
        _add_box(bm, (bx, -1.88, z_deck - 0.20), (0.155, 0.18, 0.16), mat_idx=5)
        _add_box(bm, (bx, -0.84, 1.18), (0.155, 0.16, 0.16), mat_idx=5)
        # Vertical timber queen-post strut tying midpoint of knee-brace up to middle floor girder!
        p_mid = p_bot.lerp(p_top, 0.52)
        _add_oriented_beam(bm, p_mid, Vector((bx, p_mid.y, z_deck - 0.14)), width_x=0.095, depth_perp=0.095, mat_idx=1)

    # Diagonal timber X-sway bracing between adjacent knee-braces (aligned cleanly along the diagonal plane!)
    for i in range(len(brace_xs) - 1):
        xa, xb = brace_xs[i], brace_xs[i + 1]
        pa_hi = Vector((xa, -1.66, 2.08))
        pb_lo = Vector((xb, -1.04, 1.42))
        pb_hi = Vector((xb, -1.66, 2.08))
        pa_lo = Vector((xa, -1.04, 1.42))
        _add_cylinder(bm, pa_hi, pb_lo, 0.030, 0.030, 6, mat_idx=1)
        _add_cylinder(bm, pb_hi, pa_lo, 0.030, 0.030, 6, mat_idx=1)

    # ---------------- 2. LOWER STORY (DRESSED ALPINE STONE BASE, Z = 2.52..3.46) ----------------
    low_h = z_mid - z_deck
    low_cy = 0.5 * (y_back + y_front_low)
    low_d = abs(y_back - y_front_low)
    _add_box(bm, (cx, low_cy, z_deck + low_h * 0.5), (x1 - x0, low_d, low_h), mat_idx=0, bevel=0.02)

    for sx in (x0, x1):
        for qz in (2.68, 2.98, 3.28):
            _add_box(bm, (sx, y_front_low + 0.06, qz), (0.14, 0.16, 0.18), mat_idx=8, bevel=0.012)

    # Warm-lit stone cellar window with iron bars (glass proud of timber frame so it glows brightly!)
    _add_box(bm, (cx - 0.25, y_front_low - 0.01, 3.04), (0.34, 0.04, 0.30), mat_idx=1)
    _add_box(bm, (cx - 0.25, y_front_low - 0.036, 3.04), (0.26, 0.020, 0.22), mat_idx=4)
    for gx in (-0.31, -0.25, -0.19):
        _add_cylinder(bm, Vector((cx + gx, y_front_low - 0.052, 2.93)), Vector((cx + gx, y_front_low - 0.052, 3.15)), 0.007, 0.007, 6, mat_idx=5)

    # Entry door on right (+X) side opening onto stone stairway
    _add_box(bm, (x1 + 0.01, -1.24, 2.96), (0.04, 0.44, 0.80), mat_idx=1, bevel=0.01)
    _add_box(bm, (x1 + 0.036, -1.24, 3.14), (0.020, 0.22, 0.24), mat_idx=4)

    # ---------------- 3. UPPER HALF-TIMBERED SIGNAL BOX & CANTILEVERED BALCONY ----------------
    up_h = z_eave - z_mid
    up_cy = 0.5 * (y_back + y_front_up)
    up_d = abs(y_back - y_front_up)
    up_w = (x1 - x0) + 0.10
    _add_box(bm, (cx, up_cy, z_mid + up_h * 0.5), (up_w, up_d, up_h), mat_idx=2, bevel=0.015)

    ux0, ux1 = cx - up_w * 0.5, cx + up_w * 0.5
    for sx in (ux0, ux1):
        for sy in (y_back, y_front_up):
            _add_box(bm, (sx, sy, z_mid + up_h * 0.5), (0.10, 0.10, up_h + 0.04), mat_idx=1)
    _add_box(bm, (cx, y_front_up, z_mid + 0.04), (up_w + 0.08, 0.11, 0.09), mat_idx=1)
    _add_box(bm, (cx, y_front_up, z_eave - 0.04), (up_w + 0.10, 0.11, 0.09), mat_idx=1)
    _add_box(bm, (ux0, up_cy, z_mid + 0.04), (0.11, up_d + 0.06, 0.09), mat_idx=1)
    _add_box(bm, (ux0, up_cy, z_eave - 0.04), (0.11, up_d + 0.06, 0.09), mat_idx=1)
    _add_box(bm, (ux1, up_cy, z_mid + 0.04), (0.11, up_d + 0.06, 0.09), mat_idx=1)

    # Panoramic 3-Bay Signalman's Front Window: glowing 2500K warm amber glass cleanly IN FRONT of
    # the timber casing, accented by dark leaded mullions & 5 railway signal lever silhouettes!
    _add_box(bm, (cx, y_front_up - 0.012, 4.12), (1.18, 0.042, 0.68), mat_idx=1)       # outer timber casing (to -0.033)
    _add_box(bm, (cx, y_front_up - 0.042, 4.12), (1.08, 0.022, 0.58), mat_idx=4)       # glowing amber glass (to -0.053!)
    for li in range(5):
        lx_l = cx - 0.28 + li * 0.14
        tilt = math.radians(-16.0 if li % 2 == 0 else 14.0)
        _add_box(bm, (lx_l, y_front_up - 0.056, 3.96), (0.018, 0.014, 0.26), mat_idx=9 if li < 3 else 5, rot_euler=(0.0, tilt, 0.0))
    for mx in (cx - 0.36, cx, cx + 0.36):
        _add_box(bm, (mx, y_front_up - 0.062, 4.12), (0.034, 0.022, 0.60), mat_idx=1)
    for mx_fine in (cx - 0.18, cx + 0.18):
        _add_box(bm, (mx_fine, y_front_up - 0.058, 4.12), (0.015, 0.016, 0.58), mat_idx=5)
    _add_box(bm, (cx, y_front_up - 0.062, 4.24), (1.10, 0.022, 0.028), mat_idx=1)
    _add_box(bm, (cx, y_front_up - 0.058, 4.02), (1.08, 0.016, 0.015), mat_idx=5)
    _add_box(bm, (cx, y_front_up - 0.068, 3.79), (1.24, 0.09, 0.046), mat_idx=1)

    # Viaduct-facing (-X) panoramic glowing lookout window
    _add_box(bm, (ux0 - 0.012, up_cy - 0.06, 4.12), (0.042, 0.86, 0.66), mat_idx=1)
    _add_box(bm, (ux0 - 0.042, up_cy - 0.06, 4.12), (0.022, 0.76, 0.56), mat_idx=4)
    for my in (up_cy - 0.28, up_cy - 0.06, up_cy + 0.16):
        _add_box(bm, (ux0 - 0.060, my, 4.12), (0.022, 0.028, 0.58), mat_idx=1)
    _add_box(bm, (ux0 - 0.060, up_cy - 0.06, 4.24), (0.022, 0.78, 0.026), mat_idx=1)

    # Right-side (+X) twin glowing signal window
    _add_box(bm, (ux1 + 0.012, up_cy - 0.06, 4.12), (0.042, 0.52, 0.54), mat_idx=1)
    _add_box(bm, (ux1 + 0.042, up_cy - 0.06, 4.12), (0.022, 0.42, 0.44), mat_idx=4)
    _add_box(bm, (ux1 + 0.058, up_cy - 0.06, 4.12), (0.020, 0.024, 0.46), mat_idx=1)

    # Cantilevered Wooden Signal Balcony wrapping around Front & Viaduct Side!
    balc_x0, balc_x1 = 3.86, 5.74
    _add_box(bm, (0.5 * (balc_x0 + balc_x1), -2.00, z_mid - 0.04), (balc_x1 - balc_x0, 0.36, 0.08), mat_idx=1, bevel=0.008)
    _add_box(bm, (4.00, -1.36, z_mid - 0.04), (0.30, 1.18, 0.08), mat_idx=1, bevel=0.008)
    for bx in (3.94, 4.42, 4.90, 5.38, 5.68):
        _add_oriented_beam(bm, Vector((bx, y_front_low, z_mid - 0.34)), Vector((bx, y_balc + 0.04, z_mid - 0.06)), 0.055, 0.055, mat_idx=1)
    for by in (-1.70, -1.26, -0.84):
        _add_oriented_beam(bm, Vector((x0, by, z_mid - 0.34)), Vector((balc_x0 + 0.04, by, z_mid - 0.06)), 0.055, 0.055, mat_idx=1)

    rail_z = z_mid + 0.44
    for px_b in (balc_x0 + 0.04, 4.22, 5.58, balc_x1 - 0.04):
        _add_box(bm, (px_b, y_balc + 0.03, z_mid + 0.24), (0.055, 0.055, 0.48), mat_idx=1)
    _add_box(bm, (0.5 * (balc_x0 + balc_x1), y_balc + 0.03, rail_z), (balc_x1 - balc_x0, 0.065, 0.048), mat_idx=1, bevel=0.008)
    for py_b in (-2.12, -1.72, -1.32, -0.90):
        _add_box(bm, (balc_x0 + 0.03, py_b, z_mid + 0.24), (0.055, 0.055, 0.48), mat_idx=1)
    _add_box(bm, (balc_x0 + 0.03, -1.50, rail_z), (0.065, 1.32, 0.048), mat_idx=1, bevel=0.008)
    _add_box(bm, (balc_x0 + 0.03, -1.50, z_mid + 0.22), (0.042, 1.30, 0.035), mat_idx=1)

    # Cozy Hanging Brass & Wrought-Iron Corner Balcony Lantern
    lan_p = Vector((balc_x0 + 0.04, y_balc - 0.04, z_eave - 0.18))
    _add_cylinder(bm, Vector((ux0, y_front_up, z_eave - 0.10)), lan_p + Vector((0.0, 0.0, 0.10)), 0.014, 0.012, 6, mat_idx=5)
    _add_cylinder(bm, lan_p + Vector((0.0, 0.0, 0.10)), lan_p + Vector((0.0, 0.0, 0.04)), 0.085, 0.018, 10, mat_idx=5)
    _add_box(bm, (lan_p.x, lan_p.y, lan_p.z - 0.04), (0.11, 0.11, 0.15), mat_idx=6, bevel=0.015)

    # Two miniature brass gooseneck signboard lamps lighting '云海拱桥 · VIADUCT 03'
    for lx in (cx - 0.42, cx + 0.42):
        _add_cylinder(bm, Vector((lx, y_balc + 0.02, z_mid + 0.34)), Vector((lx, y_balc - 0.15, z_mid + 0.30)), 0.010, 0.010, 6, mat_idx=7)
        _add_cylinder(bm, Vector((lx, y_balc - 0.15, z_mid + 0.31)), Vector((lx, y_balc - 0.15, z_mid + 0.25)), 0.048, 0.022, 10, mat_idx=7)
        _add_box(bm, (lx, y_balc - 0.15, z_mid + 0.24), (0.04, 0.04, 0.035), mat_idx=6)

    # ---------------- 4. STEEPLY PITCHED DARK ALPINE SLATE ROOF, DORMER & CHIMNEY ----------------
    roof_x0, roof_x1 = ux0 - 0.26, ux1 + 0.26
    roof_yf = y_front_up - 0.34
    roof_yb = y_back + 0.24
    roof_ym = 0.5 * (roof_yf + roof_yb)

    for sx in (ux0, ux1):
        v_gf = bm.verts.new((sx, y_front_up, z_eave - 0.02))
        v_gb = bm.verts.new((sx, y_back, z_eave - 0.02))
        v_gt = bm.verts.new((sx, roof_ym, z_ridge - 0.05))
        bm.faces.new((v_gf, v_gb, v_gt) if sx > cx else (v_gb, v_gf, v_gt)).material_index = 2
        _add_box(bm, (sx, roof_ym, 0.5 * (z_eave + z_ridge)), (0.09, 0.08, z_ridge - z_eave - 0.06), mat_idx=1)

    def _add_roof_slope(y_eave: float, z_e: float, y_top: float, z_t: float, rx0: float, rx1: float, thick: float = 0.10) -> None:
        vs = [
            bm.verts.new((rx0, y_eave, z_e)),
            bm.verts.new((rx1, y_eave, z_e)),
            bm.verts.new((rx1, y_top, z_t)),
            bm.verts.new((rx0, y_top, z_t)),
            bm.verts.new((rx0, y_eave, z_e - thick)),
            bm.verts.new((rx1, y_eave, z_e - thick)),
            bm.verts.new((rx1, y_top, z_t - thick)),
            bm.verts.new((rx0, y_top, z_t - thick)),
        ]
        for f in (
            bm.faces.new((vs[0], vs[1], vs[2], vs[3])),
            bm.faces.new((vs[7], vs[6], vs[5], vs[4])),
            bm.faces.new((vs[0], vs[4], vs[5], vs[1])),
            bm.faces.new((vs[3], vs[2], vs[6], vs[7])),
            bm.faces.new((vs[0], vs[3], vs[7], vs[4])),
            bm.faces.new((vs[1], vs[5], vs[6], vs[2])),
        ):
            f.material_index = 3

    _add_roof_slope(roof_yf, z_eave - 0.14, roof_ym, z_ridge + 0.04, roof_x0, roof_x1, thick=0.11)
    _add_roof_slope(roof_ym, z_ridge + 0.04, roof_yb, z_eave - 0.08, roof_x0, roof_x1, thick=0.11)

    _add_box(bm, (cx, roof_ym, z_ridge + 0.06), (roof_x1 - roof_x0 + 0.04, 0.14, 0.10), mat_idx=8, bevel=0.02)
    for rx_r in (4.10, 4.42, 4.74, 5.06, 5.38, 5.70):
        _add_box(bm, (rx_r, roof_yf + 0.12, z_eave - 0.18), (0.06, 0.26, 0.07), mat_idx=1)

    # Charming Front Gable Dormer Window with cross muntins
    _add_box(bm, (cx, -1.66, 5.06), (0.44, 0.46, 0.36), mat_idx=2)
    _add_box(bm, (cx, -1.89, 5.06), (0.30, 0.04, 0.26), mat_idx=1)
    _add_box(bm, (cx, -1.905, 5.06), (0.22, 0.02, 0.20), mat_idx=4)
    _add_box(bm, (cx, -1.918, 5.06), (0.018, 0.014, 0.21), mat_idx=1)
    _add_box(bm, (cx, -1.918, 5.06), (0.23, 0.014, 0.018), mat_idx=1)
    _add_box(bm, (cx - 0.14, -1.66, 5.30), (0.36, 0.56, 0.06), mat_idx=3, rot_euler=(0.0, math.radians(-36.0), 0.0))
    _add_box(bm, (cx + 0.14, -1.66, 5.30), (0.36, 0.56, 0.06), mat_idx=3, rot_euler=(0.0, math.radians(36.0), 0.0))

    # Stone Chimney Stack & Pot
    _add_box(bm, (5.38, -0.94, 5.42), (0.28, 0.28, 0.96), mat_idx=0, bevel=0.015)
    _add_box(bm, (5.38, -0.94, 5.92), (0.34, 0.34, 0.08), mat_idx=8, bevel=0.012)
    _add_cylinder(bm, Vector((5.38, -0.94, 5.95)), Vector((5.38, -0.94, 6.12)), 0.068, 0.056, 12, mat_idx=5, smooth=True)

    # ---------------- 5. CARVED CLIFFSIDE STONE STEPS & LANTERN POST ----------------
    n_steps = 7
    for si in range(n_steps):
        t = si / float(n_steps - 1)
        sx = 5.68 + 0.62 * t
        sy = -1.26 + 0.34 * t
        sz = 2.52 + 0.72 * t
        _add_box(bm, (sx, sy, sz - 0.16), (0.24, 0.44, 0.36), mat_idx=0, bevel=0.015)
        if si % 2 == 0:
            _add_cylinder(bm, Vector((sx, sy - 0.20, sz + 0.02)), Vector((sx, sy - 0.20, sz + 0.48)), 0.013, 0.012, 6, mat_idx=5)
    _add_cylinder(bm, Vector((5.68, -1.46, 3.00)), Vector((6.30, -1.12, 3.72)), 0.014, 0.014, 6, mat_idx=5)

    lp_x, lp_y, lp_z = 6.20, -1.16, 3.24
    _add_cylinder(bm, Vector((lp_x, lp_y, lp_z)), Vector((lp_x, lp_y, lp_z + 1.12)), 0.030, 0.018, 8, mat_idx=5)
    _add_box(bm, (lp_x, lp_y, lp_z + 1.20), (0.12, 0.12, 0.17), mat_idx=6, bevel=0.015)
    _add_cylinder(bm, Vector((lp_x, lp_y, lp_z + 1.29)), Vector((lp_x, lp_y, lp_z + 1.40)), 0.105, 0.015, 8, mat_idx=5)

    cabin_obj = _link_mesh(
        "Cantilevered_Signal_Cabin",
        bm,
        col,
        [
            mats["cabin_stone"],
            mats["cabin_timber"],
            mats["cabin_plaster"],
            mats["cabin_slate"],
            mats["window_warm"],
            mats["wrought_iron"],
            mats["lamp_warm"],
            mats["loco_brass"],
            mats["dark_coping"],
            mats["loco_crimson"],
        ],
        smooth=False,
    )

    _add_plaque_quad(
        name="Plaque_Viaduct_03_Obj",
        center=Vector((cx, y_balc - 0.055, z_mid + 0.10)),
        normal=Vector((0.0, -1.0, 0.0)),
        width=1.42,
        height=0.41,
        col=col,
        mat=mats["plaque_viaduct"],
        frame_mat=mats["cabin_timber"],
        thickness=0.055,
        frame_border=0.032,
    )

    lights_spec = [
        ("Cabin_Window_WarmGlow", Vector((cx - 0.10, y_front_up - 0.36, 4.10)), 38.0, (1.0, 0.56, 0.18), 0.34),
        ("Cabin_Balcony_LanternLight", Vector((balc_x0 - 0.10, y_balc - 0.18, 4.35)), 26.0, (1.0, 0.60, 0.22), 0.22),
        ("Cabin_Signboard_WashLight", Vector((cx, y_balc - 0.42, z_mid + 0.30)), 15.0, (1.0, 0.72, 0.34), 0.26),
        ("Cabin_Steps_LanternLight", Vector((lp_x, lp_y - 0.16, lp_z + 1.22)), 20.0, (1.0, 0.58, 0.20), 0.22),
    ]
    for lname, lpos, lenergy, lcol, lrad in lights_spec:
        ld = bpy.data.lights.new(lname, type="POINT")
        ld.energy = lenergy
        ld.color = lcol
        ld.shadow_soft_size = lrad
        lo = bpy.data.objects.new(lname, ld)
        lo.location = lpos
        lo.visible_glossy = False
        col.objects.link(lo)

    return cabin_obj


def build_semaphore_signal_post(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Build the tall mechanical Red-and-White Railway Semaphore Signal Post & pivoted 'Semaphore_Signal_Arm'."""
    sx, sy = 3.86, -0.94
    z_base = DECK_Z + 0.02
    z_pivot = 5.66
    z_top = 6.18

    bm_m = bmesh.new()
    _add_box(bm_m, (sx, sy, z_base + 0.12), (0.24, 0.24, 0.28), mat_idx=1, bevel=0.015)
    _add_cylinder(bm_m, Vector((sx, sy, z_base + 0.24)), Vector((sx, sy, z_top)), 0.056, 0.036, 16, mat_idx=0, smooth=True)
    for cz in (z_base + 0.40, 4.45, 5.38, z_top):
        _add_cylinder(bm_m, Vector((sx, sy, cz - 0.03)), Vector((sx, sy, cz + 0.03)), 0.054, 0.054, 16, mat_idx=1, smooth=True)
    _add_cylinder(bm_m, Vector((sx, sy, z_top)), Vector((sx, sy, z_top + 0.20)), 0.055, 0.008, 16, mat_idx=1, smooth=True)

    for ly in (-0.065, 0.065):
        _add_cylinder(bm_m, Vector((sx + 0.08, sy + ly, z_base + 0.22)), Vector((sx + 0.08, sy + ly, z_pivot + 0.12)), 0.009, 0.009, 6, mat_idx=1)
    rz = z_base + 0.36
    while rz <= z_pivot + 0.08:
        _add_cylinder(bm_m, Vector((sx + 0.08, sy - 0.065, rz)), Vector((sx + 0.08, sy + 0.065, rz)), 0.006, 0.006, 6, mat_idx=1)
        rz += 0.20

    _add_box(bm_m, (sx - 0.07, sy - 0.07, z_pivot - 0.10), (0.14, 0.14, 0.28), mat_idx=1, bevel=0.012)
    _add_cylinder(bm_m, Vector((sx - 0.13, sy - 0.07, z_pivot - 0.03)), Vector((sx - 0.16, sy - 0.07, z_pivot - 0.03)), 0.052, 0.048, 14, mat_idx=2, smooth=True)
    _add_cylinder(bm_m, Vector((sx - 0.07, sy - 0.13, z_pivot - 0.03)), Vector((sx - 0.07, sy - 0.16, z_pivot - 0.03)), 0.048, 0.044, 14, mat_idx=2, smooth=True)
    _add_cylinder(bm_m, Vector((sx - 0.13, sy - 0.07, z_pivot - 0.16)), Vector((sx - 0.16, sy - 0.07, z_pivot - 0.16)), 0.044, 0.040, 14, mat_idx=3, smooth=True)
    _add_cylinder(bm_m, Vector((sx - 0.07, sy - 0.13, z_pivot - 0.16)), Vector((sx - 0.07, sy - 0.16, z_pivot - 0.16)), 0.042, 0.038, 14, mat_idx=3, smooth=True)
    _add_cylinder(bm_m, Vector((sx + 0.03, sy - 0.055, z_base + 0.35)), Vector((sx + 0.03, sy - 0.055, z_pivot - 0.02)), 0.008, 0.008, 6, mat_idx=1)

    mast_obj = _link_mesh(
        "Semaphore_Signal_Mast",
        bm_m,
        col,
        [mats["sem_white"], mats["wrought_iron"], mats["sem_green"], mats["sem_amber"], mats["loco_crimson"]],
        smooth=None,
    )

    sg_d = bpy.data.lights.new("Semaphore_Green_LampLight", type="POINT")
    sg_d.energy = 12.0
    sg_d.color = (0.12, 1.0, 0.46)
    sg_d.shadow_soft_size = 0.12
    sg_o = bpy.data.objects.new("Semaphore_Green_LampLight", sg_d)
    sg_o.location = Vector((sx - 0.24, sy - 0.22, z_pivot - 0.03))
    sg_o.visible_glossy = False
    col.objects.link(sg_o)

    bm_a = bmesh.new()
    _add_cylinder(bm_a, Vector((0.0, -0.04, 0.0)), Vector((0.0, 0.05, 0.0)), 0.045, 0.045, 14, mat_idx=2, smooth=True)
    _add_box(bm_a, (0.14, 0.0, 0.0), (0.28, 0.028, 0.14), mat_idx=2, bevel=0.006)
    _add_cylinder(bm_a, Vector((0.26, -0.02, 0.0)), Vector((0.26, 0.02, 0.0)), 0.062, 0.062, 14, mat_idx=2, smooth=True)
    _add_cylinder(bm_a, Vector((0.12, -0.022, 0.028)), Vector((0.12, 0.022, 0.028)), 0.032, 0.032, 12, mat_idx=3)
    _add_cylinder(bm_a, Vector((0.12, -0.022, -0.034)), Vector((0.12, 0.022, -0.034)), 0.030, 0.030, 12, mat_idx=4)

    _add_box(bm_a, (-0.18, 0.0, 0.0), (0.34, 0.024, 0.135), mat_idx=0, bevel=0.004)
    _add_box(bm_a, (-0.42, 0.0, 0.0), (0.14, 0.028, 0.140), mat_idx=1, bevel=0.004)
    _add_box(bm_a, (-0.64, 0.0, 0.0), (0.30, 0.024, 0.150), mat_idx=0, bevel=0.004)
    _add_cylinder(bm_a, Vector((-0.68, -0.018, 0.0)), Vector((-0.68, 0.018, 0.0)), 0.044, 0.044, 14, mat_idx=1)

    arm_obj = _link_mesh(
        "Semaphore_Signal_Arm",
        bm_a,
        col,
        [mats["loco_crimson"], mats["sem_white"], mats["wrought_iron"], mats["sem_green"], mats["sem_amber"]],
        smooth=None,
    )
    arm_obj.location = Vector((sx, sy - 0.065, z_pivot))
    arm_obj.rotation_euler = (0.0, math.radians(-38.0), 0.0)

    return mast_obj, arm_obj


def build_cloud_sea_layers(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build multi-tiered sculpted fluffy cumulus Sea of Clouds ('Cloud_Sea_Layers') using
    subdivisions=3 organic turbulent puffs drifting gracefully beneath the 3 hollow arches
    (Z in [-3.15, -1.00]), leaving ALL upper & middle arch vaults cleanly open & breathable!"""
    bm = bmesh.new()
    rng = random.Random(818)

    cloud_banks = [
        # (x_start, x_end, y_base, z_base, n_clusters, base_scale, y_wave)
        (-7.3, -3.1, -1.55, -2.42, 11, 0.72, 0.42),  # Front-left waterfall plunge & left cliff mist
        (-3.6, 3.6, -1.25, -2.62, 14, 0.68, 0.48),   # Soft drifting low front chasm ribbon
        (-5.2, 5.2, 1.65, -2.05, 16, 0.86, 0.55),    # Dramatic golden-rimmed cumulus ridge behind arches!
        (3.1, 7.3, -1.50, -2.35, 11, 0.72, 0.42),    # Front-right cloud cushion floating beneath Signal Cabin!
        (-2.4, 2.4, 0.12, -2.55, 10, 0.64, 0.35),    # Delicate wispy cloud layer swirling around Pier L & R bases!
    ]

    for b_idx, (x0, x1, yb, zb, n_cl, b_scale, y_wave) in enumerate(cloud_banks):
        for ci in range(n_cl):
            t = ci / float(max(1, n_cl - 1))
            env = math.sin(math.pi * (0.10 + 0.80 * t))
            cx = x0 + (x1 - x0) * t + rng.uniform(-0.22, 0.22)
            cy = yb + y_wave * math.sin(t * math.pi * 2.3 + b_idx * 1.4) + rng.uniform(-0.24, 0.24)
            cz = zb + 0.36 * env + rng.uniform(-0.18, 0.16)

            for li in range(3):
                r_base = b_scale * (0.56 + 0.50 * env) * (1.0 if li == 0 else rng.uniform(0.54, 0.80))
                off = Vector((
                    rng.uniform(-0.46, 0.46) * r_base if li > 0 else 0.0,
                    rng.uniform(-0.34, 0.34) * r_base if li > 0 else 0.0,
                    rng.uniform(-0.10, 0.34) * r_base if li > 0 else 0.0,
                ))
                pos = Vector((cx, cy, cz)) + off
                res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
                p1, p2, p3 = rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)
                for v in res["verts"]:
                    x, y, z = v.co.x, v.co.y, v.co.z
                    z_flat = z * (0.46 if z < 0.0 else 0.82)
                    billow = (
                        1.0
                        + 0.16 * math.sin(x * 3.5 + p1) * math.cos(y * 3.2 + p2)
                        + 0.10 * math.sin(z * 4.8 + p3)
                        + 0.05 * math.cos((x - y + z) * 6.8 + p1)
                    )
                    v.co = Vector((
                        pos.x + x * r_base * 1.24 * billow,
                        pos.y + y * r_base * 0.94 * billow,
                        pos.z + z_flat * r_base * billow,
                    ))

    return _link_mesh("Cloud_Sea_Layers", bm, col, [mats["cloud_sea"]], smooth=True)


def _add_sculpted_eagle(
    bm: bmesh.types.BMesh,
    center: Vector,
    scale: float,
    yaw_deg: float,
    bank_deg: float,
    pitch_deg: float,
) -> None:
    rot = (
        Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(pitch_deg), 4, "Y")
        @ Matrix.Rotation(math.radians(bank_deg), 4, "X")
    )
    xform = Matrix.Translation(center) @ rot

    def _pt(x: float, y: float, z: float) -> Vector:
        return xform @ Vector((x * scale, y * scale, z * scale))

    body_pts = [(-0.34, 0.015), (-0.14, 0.048), (0.06, 0.060), (0.22, 0.045), (0.32, 0.032), (0.40, 0.010)]
    for i in range(len(body_pts) - 1):
        _add_cylinder(bm, _pt(body_pts[i][0], 0.0, 0.0), _pt(body_pts[i + 1][0], 0.0, 0.0), body_pts[i][1] * scale, body_pts[i + 1][1] * scale, 8, mat_idx=0, smooth=True)

    vt = [bm.verts.new(_pt(*p)) for p in ((-0.26, 0.0, 0.0), (-0.52, -0.14, 0.01), (-0.56, 0.0, 0.015), (-0.52, 0.14, 0.01), (-0.26, 0.0, -0.022))]
    bm.faces.new((vt[0], vt[1], vt[2]))
    bm.faces.new((vt[0], vt[2], vt[3]))
    bm.faces.new((vt[4], vt[2], vt[1]))
    bm.faces.new((vt[4], vt[3], vt[2]))

    for ys in (-1.0, 1.0):
        stations = [
            (0.03, 0.16, -0.14, 0.02, 0.032),
            (0.32, 0.18, -0.15, 0.11, 0.026),
            (0.66, 0.12, -0.14, 0.15, 0.018),
            (0.96, 0.02, -0.12, 0.12, 0.010),
            (1.18, -0.08, -0.14, 0.17, 0.005),
        ]
        st_verts = []
        for y_s, xl, xt, zc, th in stations:
            st_verts.append((
                bm.verts.new(_pt(xl, ys * y_s, zc)),
                bm.verts.new(_pt(0.5 * (xl + xt), ys * y_s, zc + th)),
                bm.verts.new(_pt(xt, ys * y_s, zc - th * 0.3)),
            ))
        for k in range(len(st_verts) - 1):
            a0, a1, a2 = st_verts[k]
            b0, b1, b2 = st_verts[k + 1]
            if ys > 0:
                bm.faces.new((a0, b0, b1, a1))
                bm.faces.new((a1, b1, b2, a2))
                bm.faces.new((a2, b2, b0, a0))
            else:
                bm.faces.new((a1, b1, b0, a0))
                bm.faces.new((a2, b2, b1, a1))
                bm.faces.new((a0, b0, b2, a2))


def build_soaring_birds(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    bm = bmesh.new()
    eagles = [
        (Vector((-2.55, -1.65, 0.55)), 0.36, 24.0, -18.0, -6.0),
        (Vector((2.75, -1.10, 5.75)), 0.34, -32.0, 16.0, 5.0),
        (Vector((0.85, 1.35, 6.45)), 0.30, -14.0, 12.0, -4.0),
        (Vector((-5.25, -2.05, 6.05)), 0.32, 38.0, -20.0, 4.0),
    ]
    for center, sc, yaw, bank, pitch in eagles:
        _add_sculpted_eagle(bm, center, sc, yaw, bank, pitch)
    return _link_mesh("Soaring_Birds", bm, col, [mats["eagle_plumage"]], smooth=True)
