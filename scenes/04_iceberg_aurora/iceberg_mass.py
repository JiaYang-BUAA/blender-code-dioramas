"""Upside-Down 1:2 Inverted Glacial Iceberg Mass, Snow Plateau, Meltwater Cove & Waterline Rim.

Round 2 Refinements:
- Re-oriented the sculpted THROUGH-OPENING Underwater Ice Arch / Cavern cleanly along the
  front-left -> rear-right hero diagonal so the glowing arched ice cavern opens unmistakably
  in BOTH `hero`, `close2`, AND `alt` views (zero rear spire blocking the arch sightline!).
- Full glossy dark-sapphire meltwater cove bay cleanly framing the moored Zodiac boat with
  refined smaller brash ice chunks tucked naturally at the cove edges.
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix


def _angle_diff(a: float, b: float) -> float:
    return (a - b + math.pi) % (2.0 * math.pi) - math.pi


def get_floe_radius(angle: float) -> float:
    """Organic faceted polar ice floe shoreline radius at Z = 0.0 (meters)."""
    rx, ry = 4.45, 3.95
    ca, sa = math.cos(angle), math.sin(angle)
    base = 1.0 / math.sqrt((ca / rx) ** 2 + (sa / ry) ** 2)

    lobe = (
        0.24 * math.cos(3.0 * angle - 0.4)
        + 0.18 * math.sin(5.0 * angle + 0.9)
        + 0.11 * math.cos(7.0 * angle - 1.1)
    )

    cove_ang = math.radians(-136.0)
    da = _angle_diff(angle, cove_ang)
    cove_bite = 1.98 * math.exp(-((da / 0.42) ** 2))

    head_r = 0.36 * math.exp(-((_angle_diff(angle, math.radians(-82.0)) / 0.36) ** 2))
    rear_r = 0.42 * math.exp(-((_angle_diff(angle, math.radians(38.0)) / 0.55) ** 2))

    return max(2.15, base + lobe + head_r + rear_r - cove_bite)


def get_water_outer_radius(angle: float) -> float:
    floe_r = get_floe_radius(angle)
    cove_ang = math.radians(-136.0)
    da = _angle_diff(angle, cove_ang)
    cove_fill = 2.05 * math.exp(-((da / 0.44) ** 2))
    rim_width = 0.68 + 0.14 * math.sin(6.0 * angle + 0.5) + 0.09 * math.cos(9.0 * angle - 0.4)
    return floe_r + cove_fill + rim_width


def get_snow_height(x: float, y: float) -> float:
    """Deterministic snow plateau height Z(x, y) for grounding ALL station objects flush."""
    r = math.hypot(x, y)
    ang = math.atan2(y, x)
    max_r = get_floe_radius(ang)
    edge_t = max(0.0, min(1.0, (max_r - r) / 0.85))

    h = 0.52 + 0.055 * math.sin(0.75 * x + 0.55 * y) + 0.038 * math.cos(1.05 * x - 0.85 * y)

    dx_r = (x - 3.15) / 1.55
    dy_r = (y - 2.35) / 1.35
    ridge = 0.96 * math.exp(-(dx_r * dx_r + dy_r * dy_r))

    dx_l = (x + 2.95) / 1.45
    dy_l = (y - 2.10) / 1.30
    knoll = 0.44 * math.exp(-(dx_l * dx_l + dy_l * dy_l))

    dx_p = (x - 2.25) / 1.45
    dy_p = (y + 2.05) / 1.25
    shelf_dip = -0.18 * math.exp(-(dx_p * dx_p + dy_p * dy_p))

    h = h + ridge + knoll + shelf_dip
    lip_drop = (1.0 - edge_t) * 0.14
    return max(0.24, h - lip_drop)


def _create_obj_from_bm(
    name: str,
    bm: bmesh.types.BMesh,
    col: bpy.types.Collection,
    mats: list[bpy.types.Material],
    smooth: bool = False,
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


def build_above_water_floe(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    objs: list[bpy.types.Object] = []
    n_ang = 52
    n_rad = 10

    bm = bmesh.new()
    angles = [2.0 * math.pi * i / n_ang for i in range(n_ang)]

    center_v = bm.verts.new((0.0, 0.0, get_snow_height(0.0, 0.0)))
    rings: list[list[bmesh.types.BMVert]] = []
    for ir in range(1, n_rad + 1):
        frac = ir / n_rad
        ring_verts = []
        for a in angles:
            rmax = get_floe_radius(a)
            rr = rmax * frac
            x = rr * math.cos(a)
            y = rr * math.sin(a)
            z = get_snow_height(x, y)
            if ir == n_rad:
                x *= 1.015
                y *= 1.015
            ring_verts.append(bm.verts.new((x, y, z)))
        rings.append(ring_verts)

    for i in range(n_ang):
        ni = (i + 1) % n_ang
        f = bm.faces.new((center_v, rings[0][i], rings[0][ni]))
        f.material_index = 0
        f.smooth = True

    for ir in range(n_rad - 1):
        for i in range(n_ang):
            ni = (i + 1) % n_ang
            f = bm.faces.new((rings[ir][i], rings[ir + 1][i], rings[ir + 1][ni], rings[ir][ni]))
            f.material_index = 0
            f.smooth = True

    cliff_rings: list[list[bmesh.types.BMVert]] = [rings[-1]]
    cliff_steps = [
        (0.992, 0.72),
        (1.012, 0.42),
        (0.985, 0.05),
        (0.960, -0.24),
    ]
    for si, (r_scale, z_frac) in enumerate(cliff_steps):
        c_ring = []
        for i, a in enumerate(angles):
            rmax = get_floe_radius(a)
            jit = 1.0 + 0.032 * math.sin(i * 2.7 + si * 1.9)
            rr = rmax * r_scale * jit
            x = rr * math.cos(a)
            y = rr * math.sin(a)
            z_top = get_snow_height(rmax * math.cos(a), rmax * math.sin(a))
            z = z_top * z_frac if z_frac >= 0.0 else z_frac
            c_ring.append(bm.verts.new((x, y, z)))
        cliff_rings.append(c_ring)

    for sr in range(len(cliff_rings) - 1):
        for i in range(n_ang):
            ni = (i + 1) % n_ang
            f = bm.faces.new((cliff_rings[sr][i], cliff_rings[sr + 1][i], cliff_rings[sr + 1][ni], cliff_rings[sr][ni]))
            f.material_index = 0 if sr == 0 else 1
            f.smooth = (sr == 0)

    bot_c = bm.verts.new((0.0, 0.0, -0.26))
    for i in range(n_ang):
        ni = (i + 1) % n_ang
        f = bm.faces.new((bot_c, cliff_rings[-1][ni], cliff_rings[-1][i]))
        f.material_index = 1

    floe_obj = _create_obj_from_bm("Polar_Ice_Floe_Plateau", bm, col, [mats["snow"], mats["ice_cliff"]], smooth=False)
    for poly in floe_obj.data.polygons:
        poly.use_smooth = (poly.material_index == 0)
    floe_obj.data.update()
    objs.append(floe_obj)

    # Rear Fractured Blue-Ice Glacier Crags
    bm_crags = bmesh.new()
    crag_specs = [
        ((3.35, 2.55), 1.05, 0.85, 1.55, 0.35, (0.28, 0.20), 11),
        ((2.50, 3.05), 0.82, 0.72, 1.15, -0.45, (-0.18, 0.25), 12),
        ((3.80, 1.45), 0.72, 0.65, 0.95, 0.80, (0.22, -0.10), 13),
        ((-3.05, 2.35), 0.90, 0.75, 1.18, -0.60, (-0.25, 0.22), 14),
        ((-3.55, 1.20), 0.65, 0.58, 0.78, 0.20, (-0.18, 0.05), 15),
    ]
    for (cx, cy), rx, ry, h, yaw, (lx, ly), seed in crag_specs:
        rng = random.Random(seed)
        z0 = get_snow_height(cx, cy) - 0.18
        n_seg = 7
        rings_c = []
        levels = [(1.0, 0.0), (0.88, 0.35), (0.58, 0.72), (0.22, 0.94)]
        for sc, tf in levels:
            rv = []
            for k in range(n_seg):
                a = 2.0 * math.pi * k / n_seg + yaw + tf * 0.25
                jitter = rng.uniform(0.76, 1.24)
                px = cx + lx * tf + math.cos(a) * rx * sc * jitter
                py = cy + ly * tf + math.sin(a) * ry * sc * jitter
                pz = z0 + h * tf * rng.uniform(0.92, 1.08)
                rv.append(bm_crags.verts.new((px, py, pz)))
            rings_c.append(rv)
        apex = bm_crags.verts.new((cx + lx * 1.1, cy + ly * 1.1, z0 + h * 1.06))
        for lr in range(len(rings_c) - 1):
            for k in range(n_seg):
                nk = (k + 1) % n_seg
                f = bm_crags.faces.new((rings_c[lr][k], rings_c[lr][nk], rings_c[lr + 1][nk], rings_c[lr + 1][k]))
                f.material_index = 1
        for k in range(n_seg):
            nk = (k + 1) % n_seg
            f = bm_crags.faces.new((rings_c[-1][k], rings_c[-1][nk], apex))
            f.material_index = 0 if k % 2 == 0 else 1
        bm_crags.faces.new(list(reversed(rings_c[0]))).material_index = 1

    objs.append(_create_obj_from_bm("Glacier_Surface_Crags", bm_crags, col, [mats["snow"], mats["ice_cliff"]], smooth=False))

    # Sleek Refined Floating Brash Ice Chips tucked naturally along cove flanks (never blocking Zodiac!)
    bm_brash = bmesh.new()
    brash_specs = [
        ((-3.65, -1.95), 0.26, 0.18, 0.09, 0.4, 21),
        ((-3.45, -2.95), 0.22, 0.16, 0.08, -0.7, 22),
        ((-1.25, -3.45), 0.24, 0.17, 0.09, 1.1, 23),
        ((0.45, -3.78), 0.30, 0.20, 0.10, -0.3, 24),
        ((3.72, -2.15), 0.28, 0.19, 0.10, 0.9, 25),
        ((-4.15, -0.55), 0.26, 0.18, 0.09, -1.2, 26),
    ]
    for (bx, by), rx, ry, h, yaw, seed in brash_specs:
        rng = random.Random(seed)
        ns = 6
        top_v = []
        bot_v = []
        for k in range(ns):
            a = 2.0 * math.pi * k / ns + yaw
            j = rng.uniform(0.75, 1.22)
            x = bx + math.cos(a) * rx * j
            y = by + math.sin(a) * ry * j
            top_v.append(bm_brash.verts.new((x, y, h * rng.uniform(0.75, 1.15))))
            bot_v.append(bm_brash.verts.new((bx + math.cos(a) * rx * j * 0.78, by + math.sin(a) * ry * j * 0.78, -h * 1.1)))
        bm_brash.faces.new(top_v).material_index = 0
        bm_brash.faces.new(list(reversed(bot_v))).material_index = 1
        for k in range(ns):
            nk = (k + 1) % ns
            bm_brash.faces.new((bot_v[k], bot_v[nk], top_v[nk], top_v[k])).material_index = 1

    objs.append(_create_obj_from_bm("Drifting_Brash_Ice", bm_brash, col, [mats["snow"], mats["ice_cliff"]], smooth=False))
    return objs


def _add_faceted_loft(
    bm: bmesh.types.BMesh,
    ring_defs: list[tuple[Vector, float, float, float]],
    n_sides: int,
    seed: int,
    mat_idx: int = 0,
    cap_top: bool = True,
    cap_bottom_tip: Vector | None = None,
    flute_amp: float = 0.16,
) -> None:
    rng = random.Random(seed)
    phase = rng.uniform(0.0, math.tau)
    ang_profile = [
        1.0 + flute_amp * math.cos(3.0 * (2.0 * math.pi * k / n_sides) + phase)
        + 0.09 * math.sin(5.0 * (2.0 * math.pi * k / n_sides) - phase)
        + rng.uniform(-0.08, 0.08)
        for k in range(n_sides)
    ]

    rings: list[list[bmesh.types.BMVert]] = []
    for ri, (center, rx, ry, twist) in enumerate(ring_defs):
        rv = []
        for k in range(n_sides):
            a = 2.0 * math.pi * k / n_sides + twist
            sc = ang_profile[k] * rng.uniform(0.92, 1.08)
            px = center.x + math.cos(a) * rx * sc
            py = center.y + math.sin(a) * ry * sc
            pz = center.z + rng.uniform(-0.08, 0.08)
            rv.append(bm.verts.new((px, py, pz)))
        rings.append(rv)

    for ri in range(len(rings) - 1):
        for k in range(n_sides):
            nk = (k + 1) % n_sides
            f = bm.faces.new((rings[ri][k], rings[ri + 1][k], rings[ri + 1][nk], rings[ri][nk]))
            f.material_index = mat_idx

    if cap_top:
        bm.faces.new(rings[0]).material_index = mat_idx

    if cap_bottom_tip is not None:
        tip_v = bm.verts.new(cap_bottom_tip)
        for k in range(n_sides):
            nk = (k + 1) % n_sides
            bm.faces.new((rings[-1][k], tip_v, rings[-1][nk])).material_index = mat_idx
    else:
        bm.faces.new(list(reversed(rings[-1]))).material_index = mat_idx


def build_inverted_underwater_glacier(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """Giant 1:2 inverted faceted underwater glacier (Z = 0.0 .. -7.8m) with a
    TRUE OPEN THROUGH-ARCH ICE CAVERN cleanly aligned along the hero sightline!

    Arch Corridor Geometry:
    - Hero camera looks along (+0.70, +0.71) through center (0, 0, -3.1).
    - Right-Front Main Glacier Core stands on the (+X, -Y) side of the diagonal:
      center shifts from (+1.60, -0.55, -1.2) -> (+1.68, -0.78, -2.9) -> (+0.50, -0.10, -5.5) -> (+0.25, +0.10, -7.80)!
    - Left-Rear Sculpted Arch Pillar stands on the (-X, +Y) side of the diagonal:
      center sweeps from (-2.15, +1.05, -1.1) -> (-2.45, +1.18, -2.9) -> (-1.35, +0.65, -4.65) -> (+0.10, +0.15, -5.85)!
    - Clear open diagonal corridor right between them:
      width ~2.1m, height ~2.5m (Z in [-1.85, -4.45]) — 100% OPEN from front-left to back-right!
    """
    objs: list[bpy.types.Object] = []
    bm = bmesh.new()

    # PART 1: Upper Underwater Glacial Apron (Z = -0.06m .. -1.80m)
    n_ang = 28
    angles = [2.0 * math.pi * i / n_ang for i in range(n_ang)]
    apron_levels = [
        (0.985, -0.06, 0.00),
        (0.945, -0.45, 0.03),
        (0.860, -0.92, 0.06),
        (0.745, -1.38, 0.08),
        (0.620, -1.78, 0.10),
    ]
    rng_a = random.Random(101)
    apron_rings: list[list[bmesh.types.BMVert]] = []
    for li, (r_sc, z_lv, tw) in enumerate(apron_levels):
        rv = []
        for i, a in enumerate(angles):
            rmax = get_floe_radius(a)
            jit = 1.0 + 0.055 * math.sin(i * 2.3 + li * 1.4) + rng_a.uniform(-0.025, 0.025)
            rr = rmax * r_sc * jit
            x = rr * math.cos(a + tw * 0.25)
            y = rr * math.sin(a + tw * 0.25)
            z = z_lv + rng_a.uniform(-0.04, 0.04)
            # Arch vault rises cleanly over the diagonal arch corridor (x - y ~ -0.35)!
            if li >= 3 and abs((x - y) + 0.35) < 1.35:
                z += 0.34 * (1.0 - abs((x - y) + 0.35) / 1.35)
            rv.append(bm.verts.new((x, y, z)))
        apron_rings.append(rv)

    for li in range(len(apron_rings) - 1):
        for i in range(n_ang):
            ni = (i + 1) % n_ang
            bm.faces.new((apron_rings[li][i], apron_rings[li + 1][i], apron_rings[li + 1][ni], apron_rings[li][ni])).material_index = 0
    bm.faces.new(apron_rings[0]).material_index = 0
    arch_roof_c = bm.verts.new((-0.20, 0.15, -1.42))
    for i in range(n_ang):
        ni = (i + 1) % n_ang
        bm.faces.new((arch_roof_c, apron_rings[-1][ni], apron_rings[-1][i])).material_index = 1

    # PART 2: Main Right-Side Deep Glacier Core & Deepest Crystal Spire (Z = -1.05m .. -7.80m!)
    # Keeps clean separation on the (+X, -Y) side of the diagonal arch opening!
    main_core_rings = [
        (Vector((1.55, -0.45, -1.05)), 1.68, 1.52, 0.08),
        (Vector((1.68, -0.68, -2.05)), 1.44, 1.32, 0.22),
        (Vector((1.62, -0.62, -3.10)), 1.30, 1.20, 0.34),
        (Vector((1.32, -0.38, -4.15)), 1.24, 1.14, 0.45),
        (Vector((0.88, -0.10, -5.15)), 1.18, 1.06, 0.56),
        (Vector((0.52, 0.04, -6.10)), 0.88, 0.78, 0.68),
        (Vector((0.34, 0.10, -6.98)), 0.46, 0.40, 0.80),
    ]
    _add_faceted_loft(
        bm,
        main_core_rings,
        n_sides=11,
        seed=202,
        mat_idx=0,
        cap_top=True,
        cap_bottom_tip=Vector((0.24, 0.12, -7.80)),
        flute_amp=0.18,
    )

    # PART 3: Sweeping Left-Side Underwater Ice Arch Pillar & Lower Arch Bridge (Z = -1.05m .. -6.25m)
    # Stands on the (-X, +Y) side of the diagonal opening, framing a dramatic OPEN ARCHWAY!
    arch_pillar_rings = [
        (Vector((-2.10, 0.98, -1.05)), 1.25, 1.12, -0.12),
        (Vector((-2.42, 1.12, -2.05)), 0.96, 0.88, -0.26),
        (Vector((-2.46, 1.08, -3.10)), 0.86, 0.80, -0.40),
        (Vector((-2.02, 0.82, -4.10)), 0.86, 0.78, -0.52),
        (Vector((-1.10, 0.42, -4.85)), 0.84, 0.74, -0.62),
        (Vector((-0.18, 0.18, -5.42)), 0.82, 0.72, -0.72),
        (Vector((0.32, 0.12, -5.92)), 0.58, 0.52, -0.80),
    ]
    _add_faceted_loft(
        bm,
        arch_pillar_rings,
        n_sides=10,
        seed=303,
        mat_idx=0,
        cap_top=True,
        cap_bottom_tip=Vector((0.26, 0.12, -6.45)),
        flute_amp=0.17,
    )

    # Dramatic hanging crystal spear off the left elbow of the arch!
    left_keel_rings = [
        (Vector((-2.35, 1.02, -3.15)), 0.62, 0.56, 0.22),
        (Vector((-2.48, 1.06, -4.25)), 0.46, 0.42, 0.38),
        (Vector((-2.32, 0.98, -5.18)), 0.24, 0.22, 0.54),
    ]
    _add_faceted_loft(
        bm,
        left_keel_rings,
        n_sides=8,
        seed=304,
        mat_idx=0,
        cap_top=True,
        cap_bottom_tip=Vector((-2.18, 0.92, -5.95)),
        flute_amp=0.16,
    )

    # PART 4: Secondary Rear-Right & Far-Left Crystal Buttresses (clear of the open arch sightline!)
    # Placed further right (+2.85, +0.65) so `x - y = +2.2` stays 100% clear of the arch corridor!
    rear_right_rings = [
        (Vector((2.75, 0.85, -0.90)), 1.08, 0.96, 0.40),
        (Vector((2.82, 0.82, -2.10)), 0.88, 0.80, 0.54),
        (Vector((2.58, 0.65, -3.45)), 0.68, 0.62, 0.68),
        (Vector((2.15, 0.48, -4.75)), 0.46, 0.42, 0.82),
        (Vector((1.75, 0.35, -5.65)), 0.25, 0.22, 0.96),
    ]
    _add_faceted_loft(
        bm,
        rear_right_rings,
        n_sides=9,
        seed=404,
        mat_idx=0,
        cap_top=True,
        cap_bottom_tip=Vector((1.50, 0.28, -6.45)),
        flute_amp=0.18,
    )

    # Far-left upper glacial wing under the orange dome (x - y ~ -3.8, completely outside the arch!)
    far_left_rings = [
        (Vector((-2.85, 1.45, -0.85)), 0.92, 0.82, -0.20),
        (Vector((-2.92, 1.50, -2.05)), 0.68, 0.60, -0.05),
        (Vector((-2.65, 1.38, -3.25)), 0.44, 0.38, 0.12),
    ]
    _add_faceted_loft(
        bm,
        far_left_rings,
        n_sides=7,
        seed=406,
        mat_idx=0,
        cap_top=True,
        cap_bottom_tip=Vector((-2.45, 1.25, -4.15)),
        flute_amp=0.16,
    )

    # PART 5: Hanging Sculpted Glacial Stalactites framing the open Ice Arch roof & deep keel!
    stalactites = [
        (Vector((-0.95, 0.22, -1.45)), 0.20, -2.35, 501, 1),
        (Vector((0.22, -0.35, -1.48)), 0.22, -2.42, 502, 1),
        (Vector((-1.55, 0.62, -1.52)), 0.18, -2.25, 503, 1),
        (Vector((-1.52, 0.55, -4.95)), 0.22, -6.10, 504, 0),
        (Vector((1.05, -0.35, -5.35)), 0.26, -6.75, 505, 0),
        (Vector((-0.38, 0.25, -5.85)), 0.24, -7.12, 506, 0),
    ]
    for top_p, rad, z_tip, seed, midx in stalactites:
        mid_p = Vector((top_p.x * 0.98, top_p.y * 0.98, 0.5 * (top_p.z + z_tip)))
        _add_faceted_loft(
            bm,
            [(top_p, rad, rad * 0.92, 0.2), (mid_p, rad * 0.54, rad * 0.50, 0.55)],
            n_sides=6,
            seed=seed,
            mat_idx=midx,
            cap_top=True,
            cap_bottom_tip=Vector((top_p.x, top_p.y, z_tip)),
            flute_amp=0.14,
        )

    glacier_obj = _create_obj_from_bm(
        "Inverted_Glacier_Mass",
        bm,
        col,
        [mats["glacier_ice"], mats["glacier_cavern"]],
        smooth=False,
    )
    objs.append(glacier_obj)

    # PART 6: Internal Glowing Trapped Ice-Bubble Veins & Crystal Filaments tracing the arch & keel!
    bm_veins = bmesh.new()
    rng_v = random.Random(707)
    vein_paths = [
        [Vector((-2.15, 0.72, -1.3)), Vector((-2.25, 0.76, -2.7)), Vector((-1.75, 0.58, -4.1)), Vector((-0.55, 0.22, -5.1))],
        [Vector((1.05, -0.58, -1.2)), Vector((1.12, -0.68, -2.7)), Vector((0.88, -0.38, -4.3)), Vector((0.35, -0.02, -6.6))],
        [Vector((-1.35, 0.52, -1.62)), Vector((-0.35, 0.08, -1.72)), Vector((0.68, -0.38, -1.60))],
    ]
    for path in vein_paths:
        for si in range(len(path) - 1):
            p0, p1 = path[si], path[si + 1]
            for k in range(6):
                t = k / 6.0
                pos = p0.lerp(p1, t) + Vector((rng_v.uniform(-0.10, 0.10), rng_v.uniform(-0.10, 0.10), rng_v.uniform(-0.07, 0.07)))
                rad = rng_v.uniform(0.026, 0.058)
                m_x = Matrix.Translation(pos) @ Matrix.Scale(rad, 4) @ Matrix.Scale(rng_v.uniform(1.1, 1.8), 4, (0, 0, 1))
                bmesh.ops.create_icosphere(bm_veins, subdivisions=1, radius=1.0, matrix=m_x)

    objs.append(_create_obj_from_bm("Glacier_Inner_Veins", bm_veins, col, [mats["glacier_vein"]], smooth=True))
    return objs


def build_water_surface_rim(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Separate animation-ready `Water_Surface_Rim` at Z = 0.0:
    - Full glossy dark-sapphire meltwater cove pool cleanly inside the front-left cove
    - Thin delicate luminous turquoise meniscus rim & feathered sapphire water skirt hugging the glacier waist!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    n_ang = 76
    n_rad = 12
    angles = [2.0 * math.pi * i / n_ang for i in range(n_ang)]

    rings: list[list[bmesh.types.BMVert]] = []
    for ir in range(n_rad + 1):
        v = ir / n_rad
        rv = []
        for i, a in enumerate(angles):
            r_in = get_floe_radius(a) - 0.14
            r_out = get_water_outer_radius(a)
            rr = r_in + (r_out - r_in) * v
            x = rr * math.cos(a)
            y = rr * math.sin(a)
            meniscus = 0.048 * math.exp(-((v / 0.10) ** 2))
            ripple = 0.018 * math.sin(3.6 * x + 2.9 * y) * math.sin(v * math.pi)
            droop = -0.055 * (v ** 2.5)
            z = 0.015 + meniscus + ripple + droop
            rv.append(bm.verts.new((x, y, z)))
        rings.append(rv)

    for ir in range(n_rad):
        v0 = ir / n_rad
        v1 = (ir + 1) / n_rad
        for i in range(n_ang):
            ni = (i + 1) % n_ang
            u0 = i / n_ang
            u1 = (i + 1) / n_ang
            f = bm.faces.new((rings[ir][i], rings[ir + 1][i], rings[ir + 1][ni], rings[ir][ni]))
            # Single seamless Water_Meniscus_Rim shader across entire collar & cove (ZERO polygon seam!)
            f.material_index = 0
            f.smooth = True
            for loop, uv in zip(f.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                loop[uv_layer].uv = uv

    return _create_obj_from_bm("Water_Surface_Rim", bm, col, [mats["water_rim"]], smooth=True)
