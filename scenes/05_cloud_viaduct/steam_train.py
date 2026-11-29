"""Hero Vintage Steam Locomotive + 2 Alpine Passenger Coaches ('Steam_Train_Consist')
and Sculptural Billowing Steam Plume ('Train_Steam_Plume') for Diorama #16 (Round 2 Refined).

Round 2 Refinements:
- Smooth-shaded cylindrical locomotive boiler, riveted smokebox, flared smokestack, brass steam
  & sand domes, steam cylinders & wheel treads while keeping flat machined box edges razor-sharp!
- Disabled glossy specular spheres (`visible_glossy = False`) on practical coach & firebox fill
  point lights so ZERO ugly circular bulb reflections appear on the crimson coal tender!
- Richer sculptural billowing steam plume (`subdivisions=3` multi-lobe organic cumulus tufts,
  seamless jet transition right out of the smokestack — zero 'beads on a string'!).
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

from cliffs_and_viaduct import RAIL_TOP_Z, TRACK_GAUGE, _add_box, _add_cylinder, _add_plaque_quad, _link_mesh


def _add_spoked_wheel_pair(
    bm: bmesh.types.BMesh,
    x_pos: float,
    radius: float,
    n_spokes: int,
    rim_mat: int,
    spoke_mat: int,
    steel_mat: int,
    has_counterweight: bool = True,
) -> None:
    """Build a crisp left+right railway wheelset seated EXACTLY on Z = RAIL_TOP_Z."""
    cz = RAIL_TOP_Z + radius
    half_g = TRACK_GAUGE * 0.5

    _add_cylinder(
        bm,
        Vector((x_pos, -half_g - 0.04, cz)),
        Vector((x_pos, half_g + 0.04, cz)),
        radius * 0.16,
        radius * 0.16,
        segments=12,
        mat_idx=steel_mat,
        smooth=True,
    )

    for ys in (-1.0, 1.0):
        wy = ys * half_g
        w_thick = 0.046
        segs = 28
        r_outer = radius
        r_inner = radius * 0.80
        y0 = wy - w_thick * 0.5
        y1 = wy + w_thick * 0.5

        v_o0, v_o1, v_i0, v_i1 = [], [], [], []
        for s in range(segs):
            ang = 2.0 * math.pi * s / float(segs)
            ca, sa = math.cos(ang), math.sin(ang)
            v_o0.append(bm.verts.new((x_pos + r_outer * ca, y0, cz + r_outer * sa)))
            v_o1.append(bm.verts.new((x_pos + r_outer * ca, y1, cz + r_outer * sa)))
            v_i0.append(bm.verts.new((x_pos + r_inner * ca, y0, cz + r_inner * sa)))
            v_i1.append(bm.verts.new((x_pos + r_inner * ca, y1, cz + r_inner * sa)))

        for s in range(segs):
            sn = (s + 1) % segs
            f_tr = bm.faces.new((v_o0[s], v_o0[sn], v_o1[sn], v_o1[s]))
            f_tr.material_index = steel_mat
            f_tr.smooth = True
            f_in = bm.faces.new((v_i0[sn], v_i0[s], v_i1[s], v_i1[sn]))
            f_in.material_index = rim_mat
            f_in.smooth = True
            f_s0 = bm.faces.new((v_i0[s], v_o0[s], v_o0[sn], v_i0[sn]))
            f_s0.material_index = rim_mat
            f_s0.smooth = False
            f_s1 = bm.faces.new((v_o1[s], v_i1[s], v_i1[sn], v_o1[sn]))
            f_s1.material_index = rim_mat
            f_s1.smooth = False

        fy = wy - ys * (w_thick * 0.5 + 0.008)
        _add_cylinder(
            bm,
            Vector((x_pos, fy - 0.008, cz)),
            Vector((x_pos, fy + 0.008, cz)),
            radius + 0.022,
            radius + 0.022,
            segments=24,
            mat_idx=steel_mat,
            smooth=True,
        )

        _add_cylinder(
            bm,
            Vector((x_pos, wy - 0.036, cz)),
            Vector((x_pos, wy + 0.036, cz)),
            radius * 0.28,
            radius * 0.28,
            segments=14,
            mat_idx=spoke_mat,
            smooth=True,
        )

        for si in range(n_spokes):
            ang = 2.0 * math.pi * si / float(n_spokes)
            p0 = Vector((x_pos + math.cos(ang) * radius * 0.22, wy, cz + math.sin(ang) * radius * 0.22))
            p1 = Vector((x_pos + math.cos(ang) * radius * 0.84, wy, cz + math.sin(ang) * radius * 0.84))
            _add_cylinder(bm, p0, p1, radius * 0.048, radius * 0.042, segments=6, mat_idx=spoke_mat)

        if has_counterweight:
            cw_pos = Vector((x_pos, wy, cz + radius * 0.62))
            _add_box(bm, (cw_pos.x, cw_pos.y, cw_pos.z), (radius * 0.66, 0.032, radius * 0.26), mat_idx=spoke_mat, bevel=0.005)


def _add_dome(
    bm: bmesh.types.BMesh,
    x: float,
    z_base: float,
    radius: float,
    height: float,
    mat_idx: int,
) -> None:
    """Create a gleaming smooth-shaded cylindrical brass steam/sand dome with hemispherical cap."""
    _add_cylinder(bm, Vector((x, 0.0, z_base - 0.03)), Vector((x, 0.0, z_base + 0.04)), radius * 1.24, radius * 1.02, 24, mat_idx, smooth=True)
    cyl_top = z_base + height - radius
    _add_cylinder(bm, Vector((x, 0.0, z_base + 0.03)), Vector((x, 0.0, cyl_top)), radius, radius, 24, mat_idx, smooth=True)
    res = bmesh.ops.create_uvsphere(
        bm,
        u_segments=24,
        v_segments=14,
        radius=radius,
        matrix=Matrix.Translation((x, 0.0, cyl_top)),
    )
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True


def _build_steam_locomotive_and_tender(
    parent: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> None:
    bm = bmesh.new()
    # 0 = loco_black, 1 = loco_crimson, 2 = loco_brass, 3 = loco_steel,
    # 4 = wrought_iron, 5 = loco_coal, 6 = firebox_glow, 7 = headlamp_glow, 8 = window_warm

    # 1. CHASSIS, BUFFER BEAM & ANGLED COWCATCHER
    for ys in (-1.0, 1.0):
        _add_box(bm, (1.10, ys * 0.27, 3.84), (2.18, 0.055, 0.16), mat_idx=4)
    _add_box(bm, (1.12, 0.0, 3.94), (2.16, 0.92, 0.045), mat_idx=0, bevel=0.008)
    for ys in (-1.0, 1.0):
        _add_box(bm, (1.12, ys * 0.465, 3.91), (2.14, 0.02, 0.045), mat_idx=1)

    _add_box(bm, (2.21, 0.0, 3.87), (0.11, 0.96, 0.18), mat_idx=1, bevel=0.012)
    for ys in (-1.0, 1.0):
        _add_cylinder(bm, Vector((2.24, ys * 0.34, 3.87)), Vector((2.36, ys * 0.34, 3.87)), 0.045, 0.032, 12, mat_idx=4, smooth=True)
        _add_cylinder(bm, Vector((2.36, ys * 0.34, 3.87)), Vector((2.39, ys * 0.34, 3.87)), 0.068, 0.068, 16, mat_idx=3, smooth=True)

    nose_tip = Vector((2.56, 0.0, 3.53))
    top_nose = Vector((2.30, 0.0, 3.80))
    for ys in (-1.0, 1.0):
        base_corner = Vector((2.20, ys * 0.44, 3.53))
        top_corner = Vector((2.20, ys * 0.44, 3.80))
        _add_cylinder(bm, base_corner, nose_tip, 0.018, 0.018, 8, mat_idx=4)
        _add_cylinder(bm, top_corner, top_nose, 0.016, 0.016, 8, mat_idx=4)
        for k in range(5):
            u = k / 4.0
            _add_cylinder(bm, nose_tip.lerp(base_corner, u), top_nose.lerp(top_corner, u), 0.012, 0.012, 6, mat_idx=4)

    # 2. SMOOTH-SHADED CYLINDRICAL BOILER, SMOKEBOX & GLEAMING BRASS TRIM
    boiler_z = 4.30
    boiler_r = 0.32
    _add_cylinder(bm, Vector((0.62, 0.0, boiler_z)), Vector((1.72, 0.0, boiler_z)), boiler_r, boiler_r, 32, mat_idx=0, smooth=True)
    _add_cylinder(bm, Vector((1.70, 0.0, boiler_z)), Vector((2.16, 0.0, boiler_z)), boiler_r + 0.018, boiler_r + 0.018, 32, mat_idx=0, smooth=True)
    _add_cylinder(bm, Vector((2.15, 0.0, boiler_z)), Vector((2.22, 0.0, boiler_z)), boiler_r * 0.84, boiler_r * 0.62, 28, mat_idx=0, smooth=True)
    _add_cylinder(bm, Vector((2.21, 0.0, boiler_z)), Vector((2.25, 0.0, boiler_z)), 0.06, 0.04, 16, mat_idx=2, smooth=True)
    _add_box(bm, (2.25, 0.0, boiler_z), (0.02, 0.16, 0.022), mat_idx=2)

    for bx in (0.78, 1.04, 1.30, 1.54, 1.71):
        _add_cylinder(bm, Vector((bx - 0.014, 0.0, boiler_z)), Vector((bx + 0.014, 0.0, boiler_z)), boiler_r + 0.012, boiler_r + 0.012, 32, mat_idx=2, smooth=True)

    # Flared Smokestack Funnel + brass crown rim
    stack_x = 1.90
    _add_cylinder(bm, Vector((stack_x, 0.0, 4.54)), Vector((stack_x, 0.0, 4.66)), 0.155, 0.112, 24, mat_idx=0, smooth=True)
    _add_cylinder(bm, Vector((stack_x, 0.0, 4.65)), Vector((stack_x, 0.0, 5.02)), 0.105, 0.125, 24, mat_idx=0, smooth=True)
    _add_cylinder(bm, Vector((stack_x, 0.0, 5.00)), Vector((stack_x, 0.0, 5.14)), 0.125, 0.165, 24, mat_idx=0, smooth=True)
    _add_cylinder(bm, Vector((stack_x, 0.0, 5.12)), Vector((stack_x, 0.0, 5.17)), 0.172, 0.162, 24, mat_idx=2, smooth=True)

    _add_dome(bm, x=1.36, z_base=4.58, radius=0.145, height=0.34, mat_idx=2)
    _add_dome(bm, x=0.96, z_base=4.58, radius=0.120, height=0.25, mat_idx=0)
    _add_cylinder(bm, Vector((0.96, 0.0, 4.80)), Vector((0.96, 0.0, 4.84)), 0.105, 0.085, 20, mat_idx=2, smooth=True)
    for wy in (-0.055, 0.055):
        _add_cylinder(bm, Vector((0.74, wy, 4.58)), Vector((0.74, wy, 4.86)), 0.022, 0.018, 12, mat_idx=2, smooth=True)
        _add_cylinder(bm, Vector((0.74, wy, 4.85)), Vector((0.74, wy, 4.90)), 0.028, 0.012, 12, mat_idx=2, smooth=True)

    for ys in (-1.0, 1.0):
        _add_cylinder(bm, Vector((0.68, ys * 0.37, 4.46)), Vector((2.06, ys * 0.37, 4.46)), 0.011, 0.011, 10, mat_idx=2, smooth=True)
        for sx in (0.85, 1.25, 1.65, 2.02):
            _add_cylinder(bm, Vector((sx, ys * 0.31, 4.46)), Vector((sx, ys * 0.37, 4.46)), 0.010, 0.010, 8, mat_idx=2)
        _add_cylinder(bm, Vector((0.66, ys * 0.35, 4.10)), Vector((1.72, ys * 0.35, 4.10)), 0.018, 0.018, 10, mat_idx=2, smooth=True)
        _add_cylinder(bm, Vector((0.86, ys * 0.38, 3.84)), Vector((1.42, ys * 0.38, 3.84)), 0.068, 0.068, 16, mat_idx=0, smooth=True)

    _add_box(bm, (2.22, 0.0, 4.50), (0.14, 0.14, 0.04), mat_idx=4)
    _add_cylinder(bm, Vector((2.16, 0.0, 4.62)), Vector((2.32, 0.0, 4.62)), 0.105, 0.118, 22, mat_idx=2, smooth=True)
    _add_cylinder(bm, Vector((2.30, 0.0, 4.62)), Vector((2.34, 0.0, 4.62)), 0.102, 0.098, 22, mat_idx=7, smooth=True)
    _add_cylinder(bm, Vector((2.23, 0.0, 4.72)), Vector((2.23, 0.0, 4.78)), 0.032, 0.042, 12, mat_idx=2, smooth=True)

    # 3. ENGINEER'S CAB & GLOWING FIREBOX
    cab_x0, cab_x1 = 0.04, 0.72
    cab_cx = 0.5 * (cab_x0 + cab_x1)
    cab_w = cab_x1 - cab_x0
    cab_hy = 0.47

    _add_box(bm, (cab_cx, 0.0, 3.96), (cab_w + 0.06, cab_hy * 2.0, 0.08), mat_idx=0)
    for ys in (-1.0, 1.0):
        _add_box(bm, (cab_cx, ys * (cab_hy - 0.025), 4.24), (cab_w, 0.05, 0.48), mat_idx=1, bevel=0.008)
        _add_box(bm, (cab_cx, ys * (cab_hy - 0.02), 4.02), (cab_w + 0.01, 0.055, 0.06), mat_idx=0)
        _add_cylinder(bm, Vector((cab_x0 + 0.02, ys * (cab_hy + 0.03), 4.00)), Vector((cab_x0 + 0.02, ys * (cab_hy + 0.03), 4.72)), 0.011, 0.011, 8, mat_idx=2, smooth=True)
        _add_box(bm, (cab_x0 + 0.045, ys * (cab_hy - 0.025), 4.72), (0.09, 0.05, 0.48), mat_idx=0)
        _add_box(bm, (cab_x1 - 0.045, ys * (cab_hy - 0.025), 4.72), (0.09, 0.05, 0.48), mat_idx=0)
        _add_box(bm, (cab_cx, ys * (cab_hy - 0.025), 4.72), (0.05, 0.05, 0.48), mat_idx=2)
        _add_box(bm, (cab_cx, ys * (cab_hy - 0.045), 4.70), (cab_w - 0.14, 0.02, 0.40), mat_idx=8)

    _add_box(bm, (cab_x1 - 0.03, 0.0, 4.46), (0.06, cab_hy * 2.0, 0.96), mat_idx=0)
    for ys in (-1.0, 1.0):
        _add_cylinder(bm, Vector((cab_x1 - 0.01, ys * 0.25, 4.74)), Vector((cab_x1 + 0.03, ys * 0.25, 4.74)), 0.088, 0.088, 18, mat_idx=2, smooth=True)
        _add_cylinder(bm, Vector((cab_x1 + 0.01, ys * 0.25, 4.74)), Vector((cab_x1 + 0.035, ys * 0.25, 4.74)), 0.068, 0.068, 18, mat_idx=8, smooth=True)

    _add_box(bm, (0.52, 0.0, 4.22), (0.28, 0.46, 0.36), mat_idx=6)
    _add_box(bm, (0.48, 0.0, 3.84), (0.34, 0.42, 0.12), mat_idx=6)

    roof_segs = 16
    roof_r = 0.72
    roof_cz = 4.34
    rx0, rx1 = cab_x0 - 0.12, cab_x1 + 0.08
    vr0, vr1, vri0, vri1 = [], [], [], []
    for k in range(roof_segs + 1):
        ang = math.radians(48.0) * (k / float(roof_segs) * 2.0 - 1.0)
        ry = math.sin(ang) * roof_r
        rz = roof_cz + math.cos(ang) * roof_r
        vr0.append(bm.verts.new((rx0, ry, rz)))
        vr1.append(bm.verts.new((rx1, ry, rz)))
        vri0.append(bm.verts.new((rx0, ry * 0.96, rz - 0.04)))
        vri1.append(bm.verts.new((rx1, ry * 0.96, rz - 0.04)))
    for k in range(roof_segs):
        f1 = bm.faces.new((vr0[k], vr1[k], vr1[k + 1], vr0[k + 1]))
        f1.material_index = 1
        f1.smooth = True
        f2 = bm.faces.new((vri0[k + 1], vri1[k + 1], vri1[k], vri0[k]))
        f2.material_index = 0
        f2.smooth = True
    _add_box(bm, (cab_cx, 0.0, 5.09), (0.24, 0.28, 0.055), mat_idx=0, bevel=0.01)

    # 4. SPOKED CRIMSON DRIVING WHEELS, SMOOTH CYLINDERS & COUPLING RODS
    _add_spoked_wheel_pair(bm, x_pos=1.96, radius=0.14, n_spokes=8, rim_mat=1, spoke_mat=1, steel_mat=3, has_counterweight=False)
    drv_xs = (1.46, 0.96, 0.46)
    drv_r = 0.23
    drv_cz = RAIL_TOP_Z + drv_r
    for dx in drv_xs:
        _add_spoked_wheel_pair(bm, x_pos=dx, radius=drv_r, n_spokes=12, rim_mat=1, spoke_mat=1, steel_mat=3, has_counterweight=True)

    for ys in (-1.0, 1.0):
        _add_cylinder(bm, Vector((1.68, ys * 0.43, 3.70)), Vector((2.04, ys * 0.43, 3.70)), 0.125, 0.125, 22, mat_idx=0, smooth=True)
        _add_cylinder(bm, Vector((2.03, ys * 0.43, 3.70)), Vector((2.06, ys * 0.43, 3.70)), 0.115, 0.105, 22, mat_idx=2, smooth=True)
        _add_cylinder(bm, Vector((1.72, ys * 0.43, 3.84)), Vector((1.98, ys * 0.43, 3.84)), 0.068, 0.068, 16, mat_idx=0, smooth=True)

        crank_z = drv_cz - 0.105
        rod_y = ys * (TRACK_GAUGE * 0.5 + 0.052)
        _add_box(bm, (0.96, rod_y, crank_z), (1.10, 0.022, 0.044), mat_idx=3, bevel=0.004)
        for dx in drv_xs:
            _add_cylinder(bm, Vector((dx, ys * 0.34, crank_z)), Vector((dx, rod_y + ys * 0.02, crank_z)), 0.026, 0.026, 12, mat_idx=2, smooth=True)
        _add_cylinder(bm, Vector((0.96, rod_y + ys * 0.024, crank_z)), Vector((1.70, ys * 0.43, 3.70)), 0.020, 0.018, 10, mat_idx=3, smooth=True)
        for dz in (-0.04, 0.04):
            _add_box(bm, (1.50, ys * 0.43, 3.70 + dz), (0.36, 0.018, 0.014), mat_idx=3)

    # 5. RIVETED COAL TENDER
    _add_cylinder(bm, Vector((-0.08, 0.0, 3.84)), Vector((0.08, 0.0, 3.84)), 0.032, 0.032, 8, mat_idx=4, smooth=True)
    tend_x0, tend_x1 = -0.92, -0.06
    tend_cx = 0.5 * (tend_x0 + tend_x1)
    tend_len = tend_x1 - tend_x0
    _add_box(bm, (tend_cx, 0.0, 3.86), (tend_len + 0.04, 0.86, 0.12), mat_idx=4, bevel=0.008)
    _add_box(bm, (tend_x0 - 0.03, 0.0, 3.86), (0.06, 0.90, 0.14), mat_idx=1)
    _add_box(bm, (tend_cx, 0.0, 4.24), (tend_len, 0.84, 0.64), mat_idx=0, bevel=0.012)
    for ys in (-1.0, 1.0):
        _add_box(bm, (tend_cx, ys * 0.425, 4.24), (tend_len - 0.14, 0.016, 0.44), mat_idx=1, bevel=0.005)
        _add_box(bm, (tend_cx, ys * 0.435, 4.56), (tend_len + 0.04, 0.055, 0.045), mat_idx=2, bevel=0.006)

    rng_c = random.Random(601)
    for _ in range(18):
        cx_c = tend_cx + rng_c.uniform(-0.32, 0.30)
        cy_c = rng_c.uniform(-0.26, 0.26)
        cz_c = 4.58 + 0.14 * (1.0 - (cx_c - tend_cx) ** 2 / 0.25) * (1.0 - cy_c ** 2 / 0.14) + rng_c.uniform(-0.02, 0.05)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng_c.uniform(0.065, 0.125), matrix=Matrix.Translation((cx_c, cy_c, cz_c)))
        vset = set(res["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 5

    for tx in (-0.28, -0.70):
        _add_spoked_wheel_pair(bm, x_pos=tx, radius=0.16, n_spokes=8, rim_mat=1, spoke_mat=1, steel_mat=3, has_counterweight=False)
        for ys in (-1.0, 1.0):
            _add_box(bm, (tx, ys * 0.41, 3.74), (0.14, 0.06, 0.16), mat_idx=4, bevel=0.008)

    # Preserve per-face smooth/flat flags!
    loco_obj = _link_mesh(
        "Steam_Locomotive_And_Tender",
        bm,
        col,
        [
            mats["loco_black"],
            mats["loco_crimson"],
            mats["loco_brass"],
            mats["loco_steel"],
            mats["wrought_iron"],
            mats["loco_coal"],
            mats["firebox_glow"],
            mats["headlamp_glow"],
            mats["window_warm"],
        ],
        smooth=None,
    )
    loco_obj.parent = parent

    for idx, (pos, norm, w, h) in enumerate(
        [
            (Vector((0.38, -0.485, 4.24)), Vector((0.0, -1.0, 0.0)), 0.34, 0.16),
            (Vector((0.38, 0.485, 4.24)), Vector((0.0, 1.0, 0.0)), 0.34, 0.16),
            (Vector((2.23, 0.0, 4.30)), Vector((1.0, 0.0, 0.0)), 0.24, 0.11),
        ]
    ):
        pl = _add_plaque_quad(
            name=f"Loco_Plate_No03_{idx + 1}",
            center=pos,
            normal=norm,
            width=w,
            height=h,
            col=col,
            mat=mats["plaque_loco"],
            frame_mat=mats["loco_brass"],
            thickness=0.015,
            frame_border=0.010,
        )
        pl.parent = parent

    hl_d = bpy.data.lights.new("Loco_Headlamp_Spot", type="SPOT")
    hl_d.energy = 140.0
    hl_d.color = (1.0, 0.76, 0.34)
    hl_d.spot_size = math.radians(52.0)
    hl_d.spot_blend = 0.55
    hl_d.shadow_soft_size = 0.08
    hl_o = bpy.data.objects.new("Loco_Headlamp_Spot", hl_d)
    hl_o.location = Vector((2.38, 0.0, 4.62))
    hl_o.rotation_mode = "QUATERNION"
    hl_o.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(Vector((1.0, 0.0, -0.22)).normalized())
    hl_o.parent = parent
    col.objects.link(hl_o)

    fb_d = bpy.data.lights.new("Loco_Firebox_Light", type="POINT")
    fb_d.energy = 26.0
    fb_d.color = (1.0, 0.40, 0.08)
    fb_d.shadow_soft_size = 0.20
    fb_o = bpy.data.objects.new("Loco_Firebox_Light", fb_d)
    fb_o.location = Vector((0.36, -0.18, 4.38))
    fb_o.visible_glossy = False
    fb_o.parent = parent
    col.objects.link(fb_o)


def _build_passenger_coach(
    name: str,
    x_center: float,
    length: float,
    parent: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    bm = bmesh.new()
    body_len = length - 0.34
    body_hy = 0.45
    deck_z = 3.88

    _add_box(bm, (x_center, 0.0, deck_z - 0.04), (length, 0.86, 0.08), mat_idx=5, bevel=0.008)
    _add_box(bm, (x_center, 0.0, deck_z - 0.16), (0.48, 0.54, 0.16), mat_idx=5)

    for xs in (-1.0, 1.0):
        ex = x_center + xs * (length * 0.5)
        _add_box(bm, (ex, 0.0, deck_z - 0.04), (0.06, 0.90, 0.12), mat_idx=7)
        for ys in (-1.0, 1.0):
            _add_cylinder(bm, Vector((ex, ys * 0.32, deck_z - 0.04)), Vector((ex + xs * 0.10, ys * 0.32, deck_z - 0.04)), 0.032, 0.024, 10, mat_idx=5, smooth=True)
            _add_cylinder(bm, Vector((ex + xs * 0.09, ys * 0.32, deck_z - 0.04)), Vector((ex + xs * 0.115, ys * 0.32, deck_z - 0.04)), 0.052, 0.052, 12, mat_idx=6, smooth=True)
        _add_cylinder(bm, Vector((ex, 0.0, deck_z - 0.04)), Vector((ex + xs * 0.12, 0.0, deck_z - 0.04)), 0.018, 0.018, 8, mat_idx=5)

    waist_z0, waist_z1 = deck_z, 4.30
    win_z0, win_z1 = 4.30, 4.74
    _add_box(bm, (x_center, 0.0, 0.5 * (waist_z0 + waist_z1)), (body_len, body_hy * 2.0, waist_z1 - waist_z0), mat_idx=0, bevel=0.008)
    _add_box(bm, (x_center, 0.0, waist_z1), (body_len + 0.02, body_hy * 2.0 + 0.025, 0.032), mat_idx=4)
    _add_box(bm, (x_center, 0.0, 0.5 * (win_z0 + win_z1)), (body_len, body_hy * 2.0 - 0.02, win_z1 - win_z0), mat_idx=1)

    n_wins = 5
    win_pitch = (body_len - 0.18) / float(n_wins)
    for ys in (-1.0, 1.0):
        for bi in range(n_wins * 2 + 1):
            bx = x_center - body_len * 0.46 + (body_len * 0.92) * (bi / float(n_wins * 2))
            _add_box(bm, (bx, ys * (body_hy + 0.006), 0.5 * (waist_z0 + waist_z1)), (0.022, 0.014, waist_z1 - waist_z0 - 0.04), mat_idx=0)
        for wi in range(n_wins):
            wx = x_center - (n_wins - 1) * 0.5 * win_pitch + wi * win_pitch
            w_w = win_pitch * 0.66
            w_h = 0.30
            wy = ys * (body_hy + 0.004)
            _add_box(bm, (wx, wy - ys * 0.004, 4.50), (w_w, 0.020, w_h), mat_idx=3)
            _add_cylinder(bm, Vector((wx, wy - ys * 0.012, 4.61)), Vector((wx, wy + ys * 0.008, 4.61)), w_w * 0.48, w_w * 0.48, 14, mat_idx=3)
            _add_box(bm, (wx, wy + ys * 0.008, 4.35), (w_w + 0.04, 0.022, 0.026), mat_idx=4)
            _add_box(bm, (wx, wy + ys * 0.008, 4.58), (w_w + 0.01, 0.018, 0.016), mat_idx=0)
            for s_side in (-1.0, 1.0):
                _add_box(bm, (wx + s_side * (w_w * 0.5 + 0.014), wy + ys * 0.006, 4.52), (0.026, 0.020, 0.36), mat_idx=1)

    for xs in (-1.0, 1.0):
        dx = x_center + xs * (body_len * 0.5)
        _add_box(bm, (dx + xs * 0.005, 0.0, 4.32), (0.03, 0.34, 0.80), mat_idx=0)
        _add_box(bm, (dx + xs * 0.012, 0.0, 4.52), (0.02, 0.22, 0.28), mat_idx=3)

    roof_len = length - 0.04
    _add_box(bm, (x_center, 0.0, 4.78), (roof_len, 0.98, 0.08), mat_idx=2, bevel=0.025)
    _add_box(bm, (x_center, 0.0, 4.88), (body_len - 0.06, 0.52, 0.14), mat_idx=2, bevel=0.012)
    for ys in (-1.0, 1.0):
        _add_box(bm, (x_center, ys * 0.262, 4.89), (body_len - 0.18, 0.016, 0.065), mat_idx=3)
    _add_box(bm, (x_center, 0.0, 4.97), (body_len, 0.60, 0.055), mat_idx=2, bevel=0.02)
    for vx in (-0.42, 0.0, 0.42):
        _add_cylinder(bm, Vector((x_center + vx, 0.0, 4.99)), Vector((x_center + vx, 0.0, 5.05)), 0.022, 0.022, 10, mat_idx=4, smooth=True)
        _add_cylinder(bm, Vector((x_center + vx, 0.0, 5.04)), Vector((x_center + vx, 0.0, 5.08)), 0.048, 0.028, 12, mat_idx=2, smooth=True)

    for xs in (-1.0, 1.0):
        vx_out = x_center + xs * (length * 0.5 - 0.03)
        vx_in = x_center + xs * (body_len * 0.5)
        for ys in (-1.0, 1.0):
            _add_cylinder(bm, Vector((vx_out, ys * 0.40, deck_z)), Vector((vx_out, ys * 0.40, 4.76)), 0.015, 0.014, 8, mat_idx=5)
            _add_cylinder(bm, Vector((vx_out, ys * 0.40, deck_z + 0.36)), Vector((vx_in, ys * 0.40, deck_z + 0.36)), 0.012, 0.012, 6, mat_idx=5)
            _add_box(bm, (0.5 * (vx_out + vx_in), ys * 0.44, deck_z - 0.14), (0.16, 0.08, 0.022), mat_idx=5)
        for ky in (-0.36, -0.22, 0.22, 0.36):
            _add_cylinder(bm, Vector((vx_out, ky, deck_z)), Vector((vx_out, ky, deck_z + 0.38)), 0.011, 0.011, 6, mat_idx=5)
        _add_cylinder(bm, Vector((vx_out, -0.40, deck_z + 0.38)), Vector((vx_out, -0.16, deck_z + 0.38)), 0.013, 0.013, 6, mat_idx=5)
        _add_cylinder(bm, Vector((vx_out, 0.16, deck_z + 0.38)), Vector((vx_out, 0.40, deck_z + 0.38)), 0.013, 0.013, 6, mat_idx=5)

    bogie_offset = length * 0.32
    wheel_r = 0.145
    for bs in (-1.0, 1.0):
        bx = x_center + bs * bogie_offset
        for ax in (-0.15, 0.15):
            _add_spoked_wheel_pair(bm, x_pos=bx + ax, radius=wheel_r, n_spokes=8, rim_mat=5, spoke_mat=5, steel_mat=6, has_counterweight=False)
        for ys in (-1.0, 1.0):
            _add_box(bm, (bx, ys * 0.40, RAIL_TOP_Z + wheel_r + 0.02), (0.44, 0.045, 0.11), mat_idx=5, bevel=0.006)
            _add_cylinder(bm, Vector((bx, ys * 0.41, RAIL_TOP_Z + wheel_r - 0.04)), Vector((bx, ys * 0.41, RAIL_TOP_Z + wheel_r + 0.10)), 0.038, 0.038, 10, mat_idx=5, smooth=True)

    coach_obj = _link_mesh(
        name,
        bm,
        col,
        [
            mats["coach_green"],
            mats["coach_cream"],
            mats["coach_roof"],
            mats["window_warm"],
            mats["loco_brass"],
            mats["wrought_iron"],
            mats["loco_steel"],
            mats["loco_crimson"],
        ],
        smooth=None,
    )
    coach_obj.parent = parent

    # Cozy warm tungsten glow radiating softly onto viaduct (visible_glossy=False so NO ugly specular dots!)
    for side_idx, ys in enumerate((-1.0, 1.0)):
        ld = bpy.data.lights.new(f"{name}_WindowGlow_{side_idx + 1}", type="POINT")
        ld.energy = 15.0
        ld.color = (1.0, 0.56, 0.18)
        ld.shadow_soft_size = 0.38
        lo = bpy.data.objects.new(f"{name}_WindowGlow_{side_idx + 1}", ld)
        lo.location = Vector((x_center, ys * 0.68, 4.46))
        lo.visible_glossy = False
        lo.parent = parent
        col.objects.link(lo)

    return coach_obj


def build_steam_train_consist(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    root = bpy.data.objects.new("Steam_Train_Consist", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.4
    col.objects.link(root)

    _build_steam_locomotive_and_tender(root, col, mats)
    _build_passenger_coach("Passenger_Coach_01", x_center=-1.83, length=1.66, parent=root, col=col, mats=mats)
    _build_passenger_coach("Passenger_Coach_02", x_center=-3.57, length=1.66, parent=root, col=col, mats=mats)

    return root


def build_train_steam_plume(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build a richly sculpted, seamless billowing cumulus locomotive steam plume ('Train_Steam_Plume')
    using subdivisions=3 turbulent puffs closely overlapping out of the smokestack (ZERO beads-on-a-string!),
    curling upward into sunlit golden-rimmed billowing heads & wispy dissipating tail!"""
    bm = bmesh.new()
    rng = random.Random(717)

    # Dense overlapping spine puffs (46 stations) so chimney exit expands seamlessly!
    n_puffs = 46
    for i in range(n_puffs):
        t = i / float(n_puffs - 1)
        px = 1.90 - 5.85 * (t ** 1.12)
        pz = 5.16 + 2.15 * (t ** 0.70) + 0.22 * math.sin(t * math.pi * 2.6)
        py = 0.0 + 0.45 * (t ** 1.15) + 0.12 * math.sin(t * 6.8)

        if t < 0.76:
            base_r = 0.115 + 0.46 * ((t / 0.76) ** 0.80)
        else:
            base_r = 0.575 * (1.0 - 0.62 * ((t - 0.76) / 0.24))

        # Tight multi-lobe billowing cumulus clusters even near the stack so it never looks like beads!
        sub_count = 2 if i < 10 else 3
        for si in range(sub_count):
            if si == 0:
                off = Vector((0.0, 0.0, 0.0))
                r_lobe = base_r
            elif si == 1:
                # Upward-curling buoyant cumulus crown billow!
                off = Vector((rng.uniform(-0.22, 0.22) * base_r, rng.uniform(-0.22, 0.22) * base_r, rng.uniform(0.16, 0.42) * base_r))
                r_lobe = base_r * rng.uniform(0.62, 0.82)
            else:
                off = Vector((rng.uniform(-0.38, 0.38) * base_r, rng.uniform(-0.34, 0.34) * base_r, rng.uniform(-0.18, 0.22) * base_r))
                r_lobe = base_r * rng.uniform(0.48, 0.72)

            center = Vector((px, py, pz)) + off
            res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
            p1, p2, p3 = rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)
            for v in res["verts"]:
                x, y, z = v.co.x, v.co.y, v.co.z
                turbulence = (
                    1.0
                    + 0.16 * math.sin(x * 3.8 + p1) * math.cos(y * 3.5 + p2)
                    + 0.10 * math.cos(z * 4.8 + p3)
                    + 0.05 * math.sin((x + y - z) * 7.2 + p1)
                )
                v.co = Vector((
                    center.x + x * r_lobe * 1.14 * turbulence,
                    center.y + y * r_lobe * 0.94 * turbulence,
                    center.z + z * r_lobe * 0.92 * turbulence,
                ))

    # A few playful small wispy detached steam curl tufts drifting gently off the top edge!
    wisps = [
        (Vector((-0.85, 0.25, 6.95)), 0.22),
        (Vector((-2.15, 0.38, 7.38)), 0.26),
        (Vector((-3.45, 0.48, 7.55)), 0.24),
        (Vector((-4.25, 0.52, 7.40)), 0.18),
    ]
    for w_pos, w_r in wisps:
        res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        p1 = rng.uniform(0.0, 6.28)
        for v in res["verts"]:
            x, y, z = v.co.x, v.co.y, v.co.z
            tb = 1.0 + 0.18 * math.sin(x * 4.0 + p1) * math.cos(z * 4.0)
            v.co = Vector((w_pos.x + x * w_r * 1.3 * tb, w_pos.y + y * w_r * 0.9 * tb, w_pos.z + z * w_r * 0.8 * tb))

    return _link_mesh("Train_Steam_Plume", bm, col, [mats["steam_plume"]], smooth=True)
