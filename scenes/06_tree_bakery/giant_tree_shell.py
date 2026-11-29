"""Organic giant oak tree shell, buttress roots, mossy earth knoll,
150-degree stepped-wave spiral cutaway, floor slabs, living balcony/mailbox boughs,
and multi-tiered faceted botanical canopy crown for Diorama #17.
"""
import math
import random
import bmesh
from mathutils import Vector, Matrix, Euler

from mesh_utils import (
    link_mesh_object,
    add_box,
    add_cylinder,
    add_uv_sphere,
    add_icosphere,
    add_swept_tube,
)

# Shared Floor Z constants (imported by interiors & balcony modules)
Z_FLOOR1 = 0.55
Z_FLOOR2 = 3.20
Z_FLOOR3 = 5.80
Z_ATTIC_TOP = 8.18

BALCONY_CENTER = Vector((2.28, -1.62, Z_FLOOR2 + 0.02))
BALCONY_RADIUS = 1.28
MAILBOX_PLATFORM = Vector((5.85, -1.05, Z_FLOOR2 + 0.16))


def _smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def trunk_center_xy(z):
    """Gentle organic S-sway of the ancient trunk centerline."""
    cx = 0.09 * math.sin((z - 0.5) * 0.52)
    cy = 0.06 * math.cos((z - 0.5) * 0.44) - 0.04
    return cx, cy


def trunk_radii(z):
    """Return (r_outer, r_inner) at height z."""
    # Base root-collar flare below z=1.45
    base_flare = 0.52 * (1.0 - _smoothstep(0.10, 1.55, z)) ** 1.6
    # Gentle natural taper upward
    t = max(0.0, min(1.0, (z - 0.55) / 7.8))
    r_out = 2.60 - 0.42 * t + base_flare + 0.07 * math.sin(z * 1.15)
    # Upper crown fork swell above z=7.6
    if z > 7.5:
        r_out += 0.24 * _smoothstep(7.5, 8.55, z)
    r_in = 2.08 - 0.36 * t + 0.04 * math.sin(z * 1.3 + 0.5)
    if z > 7.65:
        # Close attic ceiling vault gracefully
        close_f = _smoothstep(7.65, 8.22, z)
        r_in = max(0.0, r_in * (1.0 - close_f))
    return r_out, r_in


def cutaway_angles(z):
    """Return (ang_left, ang_right) in radians for the OPEN front spiral cutaway.
    Convention: -pi/2 (-90 deg) is dead front (-Y); -pi is left (-X); 0 is right (+X).
    Stepped-wave 150-deg spiral across Floors 1 -> 2 -> 3, closing into an arch at top.
    """
    # Floor 1 base: [-158 deg, -14 deg] (width 144 deg)
    # Floor 2 spirals right toward the cantilevered balcony: [-138 deg, +14 deg] (width 152 deg)
    # Floor 3 spirals gently back left for attic framing: [-160 deg, -10 deg] (width 150 deg)
    f12 = _smoothstep(2.75, 3.65, z)
    f23 = _smoothstep(5.35, 6.25, z)

    left_deg = -158.0 + 20.0 * f12 - 22.0 * f23
    right_deg = -14.0 + 28.0 * f12 - 24.0 * f23

    # Subtle organic bark wave along the spiral cutaway lip
    wave = 4.5 * math.sin(z * 2.1 + 0.4)
    left_deg += wave * 0.6
    right_deg += wave * 0.5

    # Graceful arched eyebrow closure near attic ceiling (z = 7.35 .. 8.15)
    if z > 7.35:
        u = min(1.0, (z - 7.35) / 0.80)
        arch_open = math.sqrt(max(0.0, 1.0 - u * u))
        mid_deg = 0.5 * (left_deg + right_deg)
        half_deg = 0.5 * (right_deg - left_deg) * arch_open
        left_deg = mid_deg - half_deg
        right_deg = mid_deg + half_deg

    return math.radians(left_deg), math.radians(right_deg)


def _bark_displacement(theta, z):
    """Multi-frequency organic oak bark vertical ridges & gnarl knots."""
    # Deep vertical furrows with slight helical twist
    twist = 0.14 * z
    a = theta + twist
    f1 = 0.085 * math.sin(11.0 * a + 0.55 * math.sin(z * 1.4))
    f2 = 0.048 * math.cos(19.0 * a - 0.8 * math.cos(z * 2.3))
    f3 = 0.025 * math.sin(31.0 * a + z * 1.8)
    # Organic knot bulges
    knot = 0.06 * math.sin(3.0 * theta + z * 0.9) * math.cos(2.0 * theta - z * 0.7)
    return f1 + f2 + f3 + knot


def build_mossy_earth_mound(M):
    """Build irregular organic mossy earth knoll with sculpted underside (ZERO square plinth!),
    woodland boulders, and cobblestone stepping stones leading to the Hobbit doorway.
    """
    bm = bmesh.new()
    # Materials: 0=moss_earth, 1=stone, 2=stone_warm, 3=moss_pad
    n_ang = 72
    n_rad_top = 10
    n_rad_bot = 8

    def mound_radius(theta):
        return (
            3.88
            + 0.36 * math.sin(3.0 * theta + 0.35)
            + 0.24 * math.cos(5.0 * theta - 0.75)
            + 0.14 * math.sin(7.0 * theta + 1.15)
            + 0.08 * math.cos(11.0 * theta + 0.2)
        )

    def mound_top_z(r_norm, theta):
        # High under trunk (0.48m), rolling organically down to +0.02m at mossy rim
        base = 0.48 * (1.0 - r_norm ** 1.45) + 0.02
        undul = (
            0.09 * math.sin(4.0 * theta + r_norm * 2.5) * (r_norm ** 0.8)
            + 0.05 * math.cos(7.0 * theta - r_norm * 3.8) * r_norm
        )
        # Slight depression at front-left stepping stone path (-140 deg)
        d_ang = math.atan2(math.sin(theta - math.radians(-142)), math.cos(theta - math.radians(-142)))
        path_dip = -0.06 * math.exp(-(d_ang / 0.35) ** 2) * _smoothstep(0.45, 0.9, r_norm)
        return base + undul + path_dip

    rings = []
    # Top center vertex
    v_top_c = bm.verts.new((0.0, 0.0, 0.50))

    # Top concentric rings (r_norm from 0.12 to 1.0)
    for ir in range(1, n_rad_top + 1):
        rn = ir / n_rad_top
        ring = []
        for ia in range(n_ang):
            th = 2.0 * math.pi * ia / n_ang
            rm = mound_radius(th)
            r = rm * rn
            z = mound_top_z(rn, th)
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        rings.append(ring)

    # Organic overhanging mossy rim curving down into sculpted root-soil underside (-0.68m)
    bot_profile = [
        (1.02, -0.08),
        (0.98, -0.22),
        (0.90, -0.38),
        (0.78, -0.52),
        (0.60, -0.62),
        (0.38, -0.67),
        (0.18, -0.69),
    ]
    for idx_b, (r_scale, z_off) in enumerate(bot_profile):
        ring = []
        for ia in range(n_ang):
            th = 2.0 * math.pi * ia / n_ang
            rm = mound_radius(th)
            # Cloddy rocky irregularities underneath
            clod = 0.06 * math.sin(9.0 * th + idx_b * 1.1) + 0.04 * math.cos(13.0 * th - idx_b * 0.8)
            r = rm * r_scale * (1.0 + clod * 0.35)
            z = z_off + clod * 0.55
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        rings.append(ring)

    v_bot_c = bm.verts.new((0.0, 0.0, -0.70))

    # Connect top cap fan
    for ia in range(n_ang):
        ia1 = (ia + 1) % n_ang
        f = bm.faces.new((v_top_c, rings[0][ia], rings[0][ia1]))
        f.material_index = 0
        f.smooth = True

    # Connect ring strips
    for ir in range(len(rings) - 1):
        r0 = rings[ir]
        r1 = rings[ir + 1]
        for ia in range(n_ang):
            ia1 = (ia + 1) % n_ang
            f = bm.faces.new((r0[ia], r1[ia], r1[ia1], r0[ia1]))
            f.material_index = 0
            f.smooth = True

    # Connect bottom cap fan
    last_ring = rings[-1]
    for ia in range(n_ang):
        ia1 = (ia + 1) % n_ang
        f = bm.faces.new((v_bot_c, last_ring[ia1], last_ring[ia]))
        f.material_index = 0
        f.smooth = True

    # Woodland boulders nestled organically around root valleys
    rng = random.Random(1701)
    boulder_specs = [
        (-3.35, -1.60, 0.08, (0.48, 0.38, 0.28)),
        (-1.65, -3.28, 0.06, (0.42, 0.34, 0.24)),
        (0.55, -3.55, 0.05, (0.52, 0.36, 0.25)),
        (2.35, -2.85, 0.08, (0.56, 0.42, 0.32)),
        (3.45, -1.15, 0.06, (0.50, 0.40, 0.28)),
        (3.25, 1.35, 0.06, (0.58, 0.44, 0.32)),
        (1.30, 3.25, 0.07, (0.62, 0.46, 0.35)),
        (-1.45, 3.30, 0.07, (0.54, 0.42, 0.32)),
        (-3.20, 1.65, 0.08, (0.52, 0.38, 0.30)),
        (-2.90, -0.35, 0.14, (0.36, 0.30, 0.22)),
        (1.45, -3.05, 0.12, (0.34, 0.28, 0.20)),
        (-0.85, -3.35, 0.10, (0.32, 0.26, 0.18)),
    ]
    for bx, by, bz, brad in boulder_specs:
        vs, _ = add_icosphere(
            bm, center=(bx, by, bz), radius=brad, subdivisions=2,
            rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 6.28)),
            mat_idx=1, smooth=True
        )
        # Organic rock facet perturbation
        for v in vs:
            d = 0.045 * math.sin(v.co.x * 7.0) * math.cos(v.co.y * 6.5)
            v.co += Vector((d, -d * 0.7, d * 0.5))

    # Flagstone stepping stones curving from front-left mossy edge up to Hobbit door
    stepping_stones = [
        (-3.28, -2.55, 0.09, (0.38, 0.29, 0.08), 0.55),
        (-3.02, -2.18, 0.16, (0.34, 0.26, 0.08), 0.32),
        (-2.82, -1.78, 0.24, (0.36, 0.28, 0.08), 0.12),
        (-2.66, -1.38, 0.33, (0.35, 0.27, 0.08), -0.15),
        (-2.54, -1.04, 0.43, (0.42, 0.32, 0.09), -0.38),
    ]
    for sx, sy, sz, srad, syaw in stepping_stones:
        add_icosphere(bm, center=(sx, sy, sz), radius=srad, subdivisions=2, rot=(0.04, -0.05, syaw), mat_idx=2, smooth=False)

    # Lush velvet moss cushion pads tucked along roots and front rim
    moss_pads = [
        (-2.55, -2.55, 0.22, (0.58, 0.44, 0.16)),
        (-0.95, -2.95, 0.24, (0.62, 0.45, 0.15)),
        (1.15, -2.85, 0.24, (0.66, 0.48, 0.16)),
        (2.65, -2.15, 0.22, (0.60, 0.46, 0.16)),
        (3.10, 0.25, 0.20, (0.64, 0.50, 0.18)),
        (-3.15, 0.45, 0.22, (0.58, 0.45, 0.17)),
        (0.10, -2.75, 0.28, (0.55, 0.38, 0.14)),
    ]
    for mx, my, mz, mrad in moss_pads:
        add_icosphere(bm, center=(mx, my, mz), radius=mrad, subdivisions=2, rot=(0, 0, rng.uniform(0, 6.28)), mat_idx=3, smooth=True)

    return link_mesh_object(
        "Mossy_Earth_Mound", bm,
        [M["moss_earth"], M["stone"], M["stone_warm"], M["moss_pad"]]
    )


def build_buttress_roots(M):
    """Build 9 massive twisting gnarled buttress roots + secondary root forks clutching the mound.
    Front cutaway roots emerge ONLY below Z=0.48m so Floor 1, Hobbit doorway & baguette crate stay 100% open!
    """
    bm = bmesh.new()
    # 0=bark, 1=bark_dark, 2=moss_pad
    rng = random.Random(1709)

    # (angle_deg, z_start, r_start, r_reach, r_base, is_low_front)
    root_configs = [
        (-172.0, 2.15, 2.02, 3.92, 0.56, False),  # Far left behind Hobbit door
        (-120.0, 0.22, 2.08, 3.78, 0.24, True),   # Low front-left root tucked cleanly under 1F slab!
        (-86.0,  0.20, 2.10, 3.68, 0.23, True),   # Low graceful front-center root tucked under 1F slab!
        (-48.0,  0.22, 2.08, 3.80, 0.25, True),   # Low front-right root tucked under 1F slab!
        (-12.0,  1.95, 2.02, 3.98, 0.58, False),  # Right flank (solid bark)
        (34.0,   2.25, 1.98, 3.96, 0.58, False),  # Back-right
        (82.0,   2.30, 1.98, 3.92, 0.60, False),  # Back-center
        (128.0,  2.22, 1.98, 3.95, 0.58, False),  # Back-left
        (164.0,  2.08, 2.00, 3.85, 0.52, False),  # Far-left back buttress
    ]

    for idx, (ang_deg, z_start, r_start, reach, r_base, is_front) in enumerate(root_configs):
        th0 = math.radians(ang_deg)
        swirl = rng.uniform(-0.20, 0.20)
        pts = []
        rads = []
        n_pts = 14
        for i in range(n_pts):
            t = i / (n_pts - 1)
            th = th0 + swirl * math.sin(t * math.pi * 1.1)
            # Curl smoothly inward slightly at the very tip to hug the rounded mossy mound underside!
            r_curve = r_start + (reach - r_start) * math.sin(t * math.pi * 0.58) / math.sin(math.pi * 0.58)
            if t > 0.82:
                r_curve -= 0.28 * ((t - 0.82) / 0.18) ** 1.4
            if is_front:
                z = z_start * (1.0 - t) ** 1.25 + 0.06 * math.sin(t * math.pi) - 0.38 * (t ** 2.4)
            else:
                z = z_start * (1.0 - t) ** 1.70 + 0.22 * math.sin(t * math.pi) - 0.38 * (t ** 2.4)
            pts.append((r_curve * math.cos(th), r_curve * math.sin(th), z))
            rad = r_base * ((1.0 - 0.78 * t) ** 0.88)
            rads.append(max(0.08, rad))

        add_swept_tube(
            bm, pts, rads, segments=14, mat_idx=0, smooth=True,
            furrow_amp=0.14, furrow_freq=5, twist=0.80 * (1 if idx % 2 == 0 else -1),
            squash_z=1.14, seed_phase=idx * 1.3
        )

        # Secondary gnarly offshoot roots clutching the mossy earth rim (keep Hobbit door clear!)
        for side in (-1, 1):
            if (is_front and idx == 2) or (idx == 0 and side == 1):
                continue
            sub_pts = []
            sub_rads = []
            p_branch = Vector(pts[5])
            th_sub = th0 + side * rng.uniform(0.22, 0.36)
            for j in range(9):
                u = j / 8.0
                r_s = p_branch.xy.length + u * rng.uniform(0.85, 1.22)
                if u > 0.78:
                    r_s -= 0.18 * ((u - 0.78) / 0.22)
                th_j = th_sub + side * 0.16 * math.sin(u * math.pi)
                z_j = p_branch.z * (1.0 - u) + (-0.30) * (u ** 1.45) + 0.07 * math.sin(u * math.pi)
                sub_pts.append((r_s * math.cos(th_j), r_s * math.sin(th_j), z_j))
                sub_rads.append(max(0.05, rads[5] * 0.58 * (1.0 - 0.74 * u)))
            add_swept_tube(
                bm, sub_pts, sub_rads, segments=10, mat_idx=0, smooth=True,
                furrow_amp=0.11, furrow_freq=4, twist=0.55 * side, seed_phase=idx + side
            )

    return link_mesh_object("Tree_Buttress_Roots", bm, [M["bark"], M["bark_dark"], M["moss_pad"]])


def build_giant_trunk_shell(M):
    """Build the solid manifold hollowed giant tree trunk with dramatic 150-deg stepped-wave
    spiral cutaway, fresh-cut sapwood cross-section rim, floor slabs with stairwell cutouts,
    and arched interior ceiling rafters.
    """
    bm = bmesh.new()
    # Materials: 0=bark, 1=sapwood, 2=inner_wood, 3=floor_oak, 4=honey_wood, 5=walnut

    # --- PART A: Lower closed root-collar cylinder (z = 0.08 .. 0.56) ---
    n_ang_c = 72
    n_z_c = 8
    collar_rings = []
    for iz in range(n_z_c):
        z = 0.08 + (0.56 - 0.08) * iz / (n_z_c - 1)
        cx, cy = trunk_center_xy(z)
        r_out, _ = trunk_radii(z)
        ring = []
        for ia in range(n_ang_c):
            th = 2.0 * math.pi * ia / n_ang_c
            r = r_out + _bark_displacement(th, z)
            ring.append(bm.verts.new((cx + r * math.cos(th), cy + r * math.sin(th), z)))
        collar_rings.append(ring)

    for iz in range(n_z_c - 1):
        for ia in range(n_ang_c):
            ia1 = (ia + 1) % n_ang_c
            f = bm.faces.new((collar_rings[iz][ia], collar_rings[iz][ia1], collar_rings[iz + 1][ia1], collar_rings[iz + 1][ia]))
            f.material_index = 0
            f.smooth = True
    # Cap top & bottom of collar cleanly
    vc_bot = bm.verts.new((0.0, 0.0, 0.08))
    vc_top = bm.verts.new((0.0, 0.0, 0.56))
    for ia in range(n_ang_c):
        ia1 = (ia + 1) % n_ang_c
        fb = bm.faces.new((vc_bot, collar_rings[0][ia1], collar_rings[0][ia]))
        fb.material_index = 0
        ft = bm.faces.new((vc_top, collar_rings[-1][ia], collar_rings[-1][ia1]))
        ft.material_index = 3
        ft.smooth = False

    # --- PART B: Main Spiral-Cutaway Hollowed Trunk Wall (z = 0.55 .. 8.15) ---
    # Built as a completely manifold thick curved C-shell:
    # outer bark wall + inner hollowed wood wall + beveled sapwood cutaway rim faces!
    n_z = 64
    n_u = 68  # angular subdivisions around the solid back/side arc

    out_grid = []
    in_grid = []
    z_vals = [0.55 + (8.12 - 0.55) * iz / (n_z - 1) for iz in range(n_z)]

    for iz, z in enumerate(z_vals):
        cx, cy = trunk_center_xy(z)
        r_out_base, r_in_base = trunk_radii(z)
        ang_l, ang_r = cutaway_angles(z)
        # Solid arc sweeps CCW from ang_r to (ang_l + 2*pi)
        ang_start = ang_r
        ang_end = ang_l + 2.0 * math.pi
        if ang_end < ang_start + 0.08:
            ang_end = ang_start + 0.08

        row_out = []
        row_in = []
        for iu in range(n_u):
            u = iu / (n_u - 1)
            th = ang_start + (ang_end - ang_start) * u
            # Damp bark bump right at cutaway edge for crisp cut lip
            edge_fade = min(1.0, min(u, 1.0 - u) * 10.0)
            disp_out = _bark_displacement(th, z) * (0.35 + 0.65 * edge_fade)
            disp_in = 0.025 * math.sin(7.0 * th + z * 1.4) * edge_fade

            ro = r_out_base + disp_out
            ri = min(ro - 0.24, max(0.35, r_in_base + disp_in))

            # Subtle natural chamfer right at top eyebrow closure
            row_out.append(bm.verts.new((cx + ro * math.cos(th), cy + ro * math.sin(th), z)))
            row_in.append(bm.verts.new((cx + ri * math.cos(th), cy + ri * math.sin(th), z)))
        out_grid.append(row_out)
        in_grid.append(row_in)

    # Outer bark faces (normal outward)
    for iz in range(n_z - 1):
        for iu in range(n_u - 1):
            f = bm.faces.new((out_grid[iz][iu], out_grid[iz][iu + 1], out_grid[iz + 1][iu + 1], out_grid[iz + 1][iu]))
            f.material_index = 0
            f.smooth = True

    # Inner hollowed wood faces (normal inward)
    for iz in range(n_z - 1):
        for iu in range(n_u - 1):
            f = bm.faces.new((in_grid[iz][iu + 1], in_grid[iz][iu], in_grid[iz + 1][iu], in_grid[iz + 1][iu + 1]))
            f.material_index = 2
            f.smooth = True

    # Right spiral cutaway cross-section rim (iu = 0) -> sapwood
    for iz in range(n_z - 1):
        f = bm.faces.new((in_grid[iz][0], out_grid[iz][0], out_grid[iz + 1][0], in_grid[iz + 1][0]))
        f.material_index = 1
        f.smooth = False

    # Left spiral cutaway cross-section rim (iu = n_u - 1) -> sapwood
    for iz in range(n_z - 1):
        f = bm.faces.new((out_grid[iz][-1], in_grid[iz][-1], in_grid[iz + 1][-1], out_grid[iz + 1][-1]))
        f.material_index = 1
        f.smooth = False

    # Bottom rim cap (iz = 0) & Top rim cap (iz = n_z - 1)
    for iu in range(n_u - 1):
        fb = bm.faces.new((in_grid[0][iu], in_grid[0][iu + 1], out_grid[0][iu + 1], out_grid[0][iu]))
        fb.material_index = 1
        fb.smooth = False
        ft = bm.faces.new((out_grid[-1][iu], out_grid[-1][iu + 1], in_grid[-1][iu + 1], in_grid[-1][iu]))
        ft.material_index = 1
        ft.smooth = False

    # --- PART C: Upper Closed Crown Fork & Attic Dome Cap (z = 8.06 .. 8.95) ---
    # Taper organically without any protruding muffin-top ledge!
    n_ang_u = 64
    n_z_u = 10
    crown_rings = []
    r_top_b, _ = trunk_radii(8.08)
    for iz in range(n_z_u):
        u = iz / (n_z_u - 1)
        z = 8.06 + 0.90 * u
        cx, cy = trunk_center_xy(z)
        # Smoothly blend from exact top radius of Part B inward into the crown bough fork
        r_base_u = r_top_b * (0.985 - 0.24 * (u ** 1.45))
        ring = []
        for ia in range(n_ang_u):
            th = 2.0 * math.pi * ia / n_ang_u
            r = r_base_u + _bark_displacement(th, z) * 0.85
            ring.append(bm.verts.new((cx + r * math.cos(th), cy + r * math.sin(th), z)))
        crown_rings.append(ring)

    for iz in range(n_z_u - 1):
        for ia in range(n_ang_u):
            ia1 = (ia + 1) % n_ang_u
            f = bm.faces.new((crown_rings[iz][ia], crown_rings[iz][ia1], crown_rings[iz + 1][ia1], crown_rings[iz + 1][ia]))
            f.material_index = 0
            f.smooth = True

    # Domed attic underside (warm inner wood) & top crown cap (bark)
    v_attic_apex = bm.verts.new((trunk_center_xy(8.22)[0], trunk_center_xy(8.22)[1], 8.24))
    v_crown_top = bm.verts.new((trunk_center_xy(8.98)[0], trunk_center_xy(8.98)[1], 9.08))
    for ia in range(n_ang_u):
        ia1 = (ia + 1) % n_ang_u
        fa = bm.faces.new((v_attic_apex, crown_rings[0][ia1], crown_rings[0][ia]))
        fa.material_index = 2
        fa.smooth = True
        ft = bm.faces.new((v_crown_top, crown_rings[-1][ia], crown_rings[-1][ia1]))
        ft.material_index = 0
        ft.smooth = True

    # --- PART D: Organic Sculpted Bark Rim Collar & Knots flanking cutaway ---
    # Add subtle raised gnarly bark molding ribs on exterior flanks for silhouette richness
    for side_ang, z0, z1, r_rib in [
        (-166, 0.65, 3.20, 0.16),
        (-146, 3.25, 5.85, 0.15),
        (-168, 5.85, 7.95, 0.15),
        (-8,   0.70, 3.15, 0.16),
        (19,   3.30, 5.75, 0.15),
        (-4,   5.85, 7.85, 0.14),
    ]:
        pts = []
        rads = []
        for k in range(10):
            tk = k / 9.0
            zk = z0 + (z1 - z0) * tk
            cx, cy = trunk_center_xy(zk)
            ro, _ = trunk_radii(zk)
            th = math.radians(side_ang) + 0.08 * math.sin(tk * 4.0)
            pts.append((cx + (ro - 0.04) * math.cos(th), cy + (ro - 0.04) * math.sin(th), zk))
            rads.append(r_rib * (0.65 + 0.45 * math.sin(tk * math.pi)))
        add_swept_tube(bm, pts, rads, segments=8, mat_idx=0, smooth=True, furrow_amp=0.12)

    # --- PART E: Three Curved Oak Floor Slabs with Stairwell Cutouts ---
    def add_floor_slab(z_top, thickness, r_outer_base, cutout_arc_deg=None, cutout_r_in=1.18):
        """Build a live-edge organic timber floor slab with optional stairwell cutout sector."""
        cx, cy = trunk_center_xy(z_top)
        ang_l, ang_r = cutaway_angles(z_top)
        n_s = 64
        top_outer = []
        bot_outer = []
        top_inner = []
        bot_inner = []
        c_top = bm.verts.new((cx, cy, z_top))
        c_bot = bm.verts.new((cx, cy, z_top - thickness))

        for i in range(n_s):
            th = -math.pi + 2.0 * math.pi * i / n_s
            # Protrude slightly at front cutaway lip for warm storybook live-edge shelf look
            in_front = (th > ang_l - 0.08) and (th < ang_r + 0.08)
            r = r_outer_base + (0.18 if in_front else 0.06) + 0.04 * math.sin(6.0 * th + z_top)

            # Check stairwell cutout
            in_stair = False
            if cutout_arc_deg is not None:
                a0, a1 = cutout_arc_deg
                deg = math.degrees(th)
                # Normalize deg into [a0 - 180, a0 + 180]
                while deg < a0 - 180:
                    deg += 360
                while deg > a0 + 180:
                    deg -= 360
                if a0 <= deg <= a1:
                    in_stair = True

            r_use = cutout_r_in if in_stair else r
            x = cx + r_use * math.cos(th)
            y = cy + r_use * math.sin(th)
            top_outer.append(bm.verts.new((x, y, z_top)))
            bot_outer.append(bm.verts.new((x, y, z_top - thickness)))

        for i in range(n_s):
            i1 = (i + 1) % n_s
            # Top plank face
            ft = bm.faces.new((c_top, top_outer[i], top_outer[i1]))
            ft.material_index = 3
            ft.smooth = False
            # Bottom ceiling face
            fb = bm.faces.new((c_bot, bot_outer[i1], bot_outer[i]))
            fb.material_index = 4
            fb.smooth = False
            # Live-edge rim face
            fr = bm.faces.new((bot_outer[i], bot_outer[i1], top_outer[i1], top_outer[i]))
            fr.material_index = 1
            fr.smooth = True

        # Add raised oak plank seam strips across the floor top for crisp close-up detail
        for py in range(-5, 6):
            y_off = py * 0.32
            if abs(y_off) < r_outer_base * 0.85:
                half_x = math.sqrt(max(0.05, (r_outer_base * 0.90) ** 2 - y_off ** 2))
                add_box(
                    bm,
                    center=(cx, cy + y_off, z_top + 0.004),
                    size=(half_x * 1.85, 0.012, 0.008),
                    mat_idx=5, smooth=False
                )

    # Floor 1 slab (solid)
    add_floor_slab(Z_FLOOR1, 0.16, 2.18, cutout_arc_deg=None)
    # Floor 2 slab (cutout on right-back +14..+52 deg for Flight 1 landing!)
    add_floor_slab(Z_FLOOR2, 0.18, 2.06, cutout_arc_deg=(14.0, 52.0), cutout_r_in=1.18)
    # Floor 3 slab (cutout on left-back +156..+214 deg for Flight 2 landing!)
    add_floor_slab(Z_FLOOR3, 0.16, 1.92, cutout_arc_deg=(156.0, 214.0), cutout_r_in=1.12)

    # --- PART F: Curved Ceiling Rafters & Live-Edge Slab Underside Corbels ---
    # Exposed beams under Floor 2 & Floor 3
    for z_beam, r_b in [(Z_FLOOR2 - 0.19, 1.86), (Z_FLOOR3 - 0.17, 1.74)]:
        cx, cy = trunk_center_xy(z_beam)
        for deg in (-145, -110, -75, -35, 10, 55, 105, 155):
            th = math.radians(deg)
            p0 = (cx, cy, z_beam)
            p1 = (cx + r_b * math.cos(th), cy + r_b * math.sin(th), z_beam - 0.04)
            add_swept_tube(bm, [p0, p1], [0.065, 0.055], segments=6, mat_idx=5, smooth=False)

    # Curved arched timber rafters inside Floor 3 attic ceiling dome meeting cleanly at a walnut boss!
    cx3, cy3 = trunk_center_xy(7.4)
    add_cylinder(bm, (cx3, cy3, 8.04), (cx3, cy3, 8.18), 0.24, 0.20, segments=16, mat_idx=5)
    for deg in (-135, -90, -45, 0, 45, 90, 135, 180):
        th = math.radians(deg)
        pts = []
        rads = []
        for k in range(9):
            t = k / 8.0
            r = 1.66 * (1.0 - t)
            z = 7.12 + 0.98 * math.sin(t * math.pi * 0.5)
            pts.append((cx3 + r * math.cos(th), cy3 + r * math.sin(th), z))
            rads.append(0.062 - 0.014 * t)
        add_swept_tube(bm, pts, rads, segments=6, mat_idx=5, smooth=False)

    return link_mesh_object(
        "Giant_Tree_Trunk_Shell", bm,
        [M["bark"], M["sapwood"], M["inner_wood"], M["floor_oak"], M["honey_wood"], M["walnut"]]
    )


def build_crown_and_support_boughs(M):
    """Build:
    1) 8 sweeping gnarled upper crown boughs (leaving Floor 3 100% unobstructed!)
    2) 3 muscular living branches cradling the cantilevered Floor 2 Tea Balcony
    3) 1 sweeping gnarled forked outer right bough supporting the Forest Owl Mailbox platform
    Returns (obj, canopy_anchor_points, mailbox_canopy_anchors) for botanical foliage placement.
    """
    bm = bmesh.new()
    canopy_anchors = []
    mailbox_anchors = []
    rng = random.Random(1729)

    # --- 1. Eight Sweeping Upper Oak Crown Boughs (Z = 8.1 .. 11.1m) ---
    # Each tuple: (azimuth_deg, reach, z_tip, r_base, rise_bias)
    crown_specs = [
        (-155.0, 4.35, 10.25, 0.56, 1.0),  # Left-front high bough (clears chimney & 3F!)
        (-112.0, 3.65, 10.95, 0.50, 1.35), # Front-left HIGH arched bough (never drops below 8.8!)
        (-62.0,  3.75, 10.85, 0.52, 1.30), # Front-right HIGH arched bough
        (-16.0,  4.45, 10.15, 0.58, 0.95), # Right-front wide bough
        (32.0,   4.30, 10.45, 0.54, 1.0),  # Back-right
        (85.0,   4.05, 10.90, 0.56, 1.15), # Back-center crown peak
        (138.0,  4.25, 10.40, 0.54, 1.0),  # Back-left
        (178.0,  4.30, 9.95,  0.54, 0.90), # Far-left spreading bough
    ]

    # Central upper crown leader limbs (reaching ~11.4m)
    for idx, (az_deg, reach, z_tip, r_base, rise_bias) in enumerate(crown_specs):
        th = math.radians(az_deg)
        pts = []
        rads = []
        z0 = 8.22
        cx0, cy0 = trunk_center_xy(z0)
        for i in range(11):
            t = i / 10.0
            r = 1.15 + (reach - 1.15) * (t ** 0.88)
            sway_th = th + 0.14 * math.sin(t * math.pi * 1.3 + idx)
            # Arch UP steeply first so front rooms stay totally open
            z = z0 + (z_tip - z0) * (t ** 0.72) + 0.42 * rise_bias * math.sin(t * math.pi)
            pts.append((cx0 + r * math.cos(sway_th), cy0 + r * math.sin(sway_th), z))
            rads.append(max(0.11, r_base * (1.0 - 0.78 * t)))
        add_swept_tube(bm, pts, rads, segments=10, mat_idx=0, smooth=True, furrow_amp=0.11, twist=0.9)

        # Anchor foliage near mid-outer and tip
        canopy_anchors.append((Vector(pts[6]), 1.30, az_deg))
        canopy_anchors.append((Vector(pts[9]), 1.48, az_deg))
        canopy_anchors.append((Vector(pts[10]) + Vector((0, 0, 0.35)), 1.38, az_deg))

        # Two secondary forks per main bough
        for side in (-1, 1):
            fork_start = Vector(pts[5])
            th_f = th + side * rng.uniform(0.32, 0.52)
            f_pts = []
            f_rads = []
            for k in range(7):
                u = k / 6.0
                df = Vector((math.cos(th_f), math.sin(th_f), 0.0)) * (u * 1.55)
                dz = u * rng.uniform(0.65, 1.15) + 0.18 * math.sin(u * math.pi)
                f_pts.append(fork_start + df + Vector((0, 0, dz)))
                f_rads.append(max(0.06, rads[5] * 0.65 * (1.0 - 0.72 * u)))
            add_swept_tube(bm, f_pts, f_rads, segments=8, mat_idx=0, smooth=True, furrow_amp=0.08)
            canopy_anchors.append((f_pts[-1] + Vector((0, 0, 0.22)), 1.18, math.degrees(th_f)))

    # Central high crown pinnacle branches (Z = 8.6 .. 11.45m)
    for az_c in (25, 145, 265):
        th = math.radians(az_c)
        pts = []
        rads = []
        for i in range(8):
            t = i / 7.0
            r = 0.4 + 1.45 * t
            z = 8.55 + 2.65 * t + 0.18 * math.sin(t * math.pi)
            pts.append((r * math.cos(th), r * math.sin(th), z))
            rads.append(max(0.10, 0.46 * (1.0 - 0.74 * t)))
        add_swept_tube(bm, pts, rads, segments=10, mat_idx=0, smooth=True, furrow_amp=0.10)
        canopy_anchors.append((Vector(pts[-1]) + Vector((0, 0, 0.35)), 1.55, az_c))
        canopy_anchors.append((Vector(pts[4]) + Vector((0, 0, 0.45)), 1.40, az_c))
    # Very top sunlit oak crown peak
    canopy_anchors.append((Vector((0.0, 0.15, 11.45)), 1.60, 0.0))

    # --- 2. Three Living Oak Boughs Cradling the 2F Tea Balcony ---
    balc_targets = [
        # (trunk_ang_deg, z_trunk, target_under_balcony, r0, r1)
        (-56.0, 1.72, BALCONY_CENTER + Vector((-0.55, -0.45, -0.14)), 0.36, 0.18),
        (-36.0, 1.55, BALCONY_CENTER + Vector((0.15,  -0.35, -0.15)), 0.44, 0.22),
        (-12.0, 1.85, BALCONY_CENTER + Vector((0.68,   0.18, -0.14)), 0.38, 0.19),
    ]
    for ang_d, z_tr, tgt, r0, r1 in balc_targets:
        th = math.radians(ang_d)
        cx, cy = trunk_center_xy(z_tr)
        ro, _ = trunk_radii(z_tr)
        p0 = Vector((cx + (ro - 0.25) * math.cos(th), cy + (ro - 0.25) * math.sin(th), z_tr))
        p_mid = (p0 + tgt) * 0.5 + Vector((0.18, -0.12, -0.18))
        p_tip = tgt + (tgt - p0).normalized() * 0.42 + Vector((0, 0, 0.06))
        pts = []
        rads = []
        for i in range(10):
            t = i / 9.0
            # Quadratic Bezier p0 -> p_mid -> p_tip
            p = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p_mid + t ** 2 * p_tip
            pts.append(p)
            rads.append(r0 * (1.0 - t) + r1 * t)
        add_swept_tube(bm, pts, rads, segments=10, mat_idx=0, smooth=True, furrow_amp=0.12, twist=0.7)

    # --- 3. Sweeping Forked Right Outer Bough Supporting Forest Owl Mailbox Platform ---
    # Emerges from right trunk flank (Z = 1.65m), sweeps muscularly out under MAILBOX_PLATFORM,
    # then forks upward behind/above the mailbox into a charming leafy mini-crown!
    th_m = math.radians(-8.0)
    cxm, cym = trunk_center_xy(1.65)
    rom, _ = trunk_radii(1.65)
    mp0 = Vector((cxm + (rom - 0.20) * math.cos(th_m), cym + (rom - 0.20) * math.sin(th_m), 1.68))
    mp1 = Vector((3.85, -0.58, 2.32))
    mp2 = MAILBOX_PLATFORM + Vector((0.0, 0.0, -0.18))
    mp3 = MAILBOX_PLATFORM + Vector((0.45, 0.28, 0.55))

    main_bough_pts = []
    main_bough_rads = []
    for i in range(14):
        t = i / 13.0
        # Cubic Bezier
        p = ((1 - t) ** 3 * mp0 + 3 * (1 - t) ** 2 * t * mp1 +
             3 * (1 - t) * t ** 2 * mp2 + t ** 3 * mp3)
        main_bough_pts.append(p)
        main_bough_rads.append(max(0.14, 0.46 * (1.0 - 0.65 * t)))
    add_swept_tube(bm, main_bough_pts, main_bough_rads, segments=12, mat_idx=0, smooth=True, furrow_amp=0.12, twist=0.9)

    # Secondary upward fork rising behind mailbox platform to cradle a little leafy umbrella
    fork_base = main_bough_pts[11]
    for f_idx, (dx, dy, dz, r_f) in enumerate([
        (0.55,  0.48, 1.85, 0.16),
        (-0.32, 0.65, 1.95, 0.14),
        (0.88, -0.15, 1.50, 0.13),
    ]):
        pts = []
        rads = []
        for k in range(8):
            u = k / 7.0
            p = fork_base + Vector((dx * u + 0.12 * math.sin(u * 3.14), dy * u, dz * (u ** 0.85)))
            pts.append(p)
            rads.append(max(0.05, r_f * (1.0 - 0.68 * u)))
        add_swept_tube(bm, pts, rads, segments=8, mat_idx=0, smooth=True, furrow_amp=0.08)
        mailbox_anchors.append((pts[-1] + Vector((0, 0, 0.12)), 0.72))

    # Add a sturdy lower knee-brace branch under the outer mailbox bough
    kb0 = Vector((cxm + (rom - 0.2) * math.cos(math.radians(4.0)), cym + (rom - 0.2) * math.sin(math.radians(4.0)), 0.95))
    kb1 = Vector((3.35, -0.35, 1.65))
    kb2 = main_bough_pts[6]
    k_pts = [(1 - t) ** 2 * kb0 + 2 * (1 - t) * t * kb1 + t ** 2 * kb2 for t in [i / 8.0 for i in range(9)]]
    k_rads = [0.26 * (1.0 - 0.55 * i / 8.0) for i in range(9)]
    add_swept_tube(bm, k_pts, k_rads, segments=8, mat_idx=0, smooth=True, furrow_amp=0.10)

    obj = link_mesh_object("Tree_Crown_Boughs", bm, [M["bark"], M["bark_dark"]])
    return obj, canopy_anchors, mailbox_anchors


def _add_faceted_leaf_blade(bm, pos, rot_euler, length, width, mat_idx):
    """Add a crisp sculpted oak-leaf diamond blade with a subtle center fold (flat-shaded)."""
    xform = Matrix.Translation(Vector(pos)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    hw = width * 0.5
    v_base = bm.verts.new(xform @ Vector((0.0, 0.0, 0.0)))
    v_ml = bm.verts.new(xform @ Vector((-hw, length * 0.42, 0.03 * length)))
    v_mr = bm.verts.new(xform @ Vector((+hw, length * 0.42, 0.03 * length)))
    v_mid = bm.verts.new(xform @ Vector((0.0, length * 0.50, -0.025 * length)))
    v_tip = bm.verts.new(xform @ Vector((0.0, length, 0.04 * length)))

    for tri in ((v_base, v_ml, v_mid), (v_base, v_mid, v_mr), (v_ml, v_tip, v_mid), (v_mid, v_tip, v_mr)):
        f = bm.faces.new(tri)
        f.material_index = mat_idx
        f.smooth = False


def _pick_leaf_mat_idx(pos, rng):
    """Select among 4 botanical foliage shades (0=deep, 1=mid, 2=olive, 3=gold) by height & sun side."""
    # Sun comes from upper-left (-X, +Z)
    sun_score = (pos.z - 8.5) * 0.42 - pos.x * 0.14 + rng.uniform(-0.35, 0.35)
    if sun_score > 1.15:
        return 3  # sunlit golden leaf tips
    elif sun_score > 0.52:
        return 2  # warm olive-chartreuse
    elif sun_score > -0.15:
        return 1  # vibrant forest oak green
    return 0      # deep mossy woodland emerald


def build_canopy_leaf_clusters(M, canopy_anchors, mailbox_anchors):
    """Build the lush multi-tiered faceted botanical oak canopy crown + right bough crown +
    outer trailing mossy vines as a single animation-ready named object: Canopy_Leaf_Clusters.
    NEVER smooth gray/green blobs — crisp sculpted faceted botanical leaf rosettes & blades!
    """
    bm = bmesh.new()
    # Materials: 0=leaf_deep, 1=leaf_mid, 2=leaf_olive, 3=leaf_gold, 4=bark_dark
    rng = random.Random(1777)

    def populate_botanical_cluster(center, radius, is_main_crown=True):
        c = Vector(center)
        # Enforce strict front visibility clearance above Floor 3!
        if is_main_crown and c.y < -0.5 and abs(c.x) < 3.2:
            c.z = max(c.z, 8.95)
        # Keep a clean open breathing window around the left copper chimney cap (-4.15, 0.15, 10.15)!
        if is_main_crown and c.x < -3.35 and c.y > -0.8 and c.z > 9.1:
            c.x = max(c.x, -3.25)

        # Finer overlapping faceted botanical poly-tufts (tighter, organic, NEVER chunky crystals!)
        n_sub = 11 if is_main_crown else 7
        for s in range(n_sub):
            off = Vector((
                rng.uniform(-0.68, 0.68) * radius,
                rng.uniform(-0.62, 0.62) * radius,
                rng.uniform(-0.34, 0.46) * radius,
            ))
            p = c + off
            if is_main_crown and p.y < -0.75 and abs(p.x) < 2.9:
                p.z = max(p.z, 8.82)
            if is_main_crown and p.x < -3.55 and p.z > 9.35:
                p.x = -3.45
            scale_fac = 0.30 if is_main_crown else 0.32
            r_x = radius * rng.uniform(scale_fac, scale_fac + 0.14)
            r_y = radius * rng.uniform(scale_fac, scale_fac + 0.13)
            r_z = radius * rng.uniform(scale_fac * 0.68, scale_fac * 0.96)
            m_idx = _pick_leaf_mat_idx(p, rng)
            vs, _ = add_icosphere(
                bm, center=p, radius=(r_x, r_y, r_z), subdivisions=1,
                rot=(rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)),
                mat_idx=m_idx, smooth=False
            )
            for v in vs:
                v.co += Vector((rng.uniform(-0.045, 0.045), rng.uniform(-0.045, 0.045), rng.uniform(-0.035, 0.035))) * radius

        # Dense radiating sculpted oak-leaf diamond blades for unmistakably leafy botanical crown!
        n_blades = 54 if is_main_crown else 30
        for _ in range(n_blades):
            az = rng.uniform(0, 2.0 * math.pi)
            el = rng.uniform(-0.35, 0.90)
            dist = radius * rng.uniform(0.35, 1.04)
            off = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el) * 0.68)) * dist
            bp = c + off
            if is_main_crown and bp.y < -0.75 and abs(bp.x) < 2.9:
                bp.z = max(bp.z, 8.68)
            if is_main_crown and bp.x < -3.62 and bp.z > 9.40:
                continue
            m_idx = _pick_leaf_mat_idx(bp + Vector((0, 0, 0.25)), rng)
            blen = rng.uniform(0.24, 0.44) * (radius / 1.25)
            bwid = blen * rng.uniform(0.56, 0.80)
            rot = (
                rng.uniform(-0.55, 0.55),
                rng.uniform(-0.45, 0.45),
                az - math.pi * 0.5 + rng.uniform(-0.4, 0.4),
            )
            _add_faceted_leaf_blade(bm, bp, rot, blen, bwid, m_idx)

    # Populate all main crown bough anchors
    for pos, rad, _az in canopy_anchors:
        populate_botanical_cluster(pos, rad, is_main_crown=True)

    # Add lush extra mid-tier canopy crown fill ring (keeps silhouette full, billowing & layered up to Z=12.1m)
    extra_crown = [
        ((-2.6, 0.8, 10.7), 1.45),
        ((2.5,  0.9, 10.6), 1.45),
        ((-1.2, -1.6, 10.95), 1.38),
        ((1.4,  -1.5, 10.85), 1.38),
        ((0.0,  -0.4, 11.55), 1.52),
        ((-1.8, 2.2, 10.2), 1.45),
        ((1.9,  2.1, 10.3), 1.42),
        ((-3.8, -0.4, 9.65), 1.28),
        ((3.9,  -0.5, 9.55), 1.30),
        ((0.1,  2.8, 10.5), 1.48),
    ]
    for pos, rad in extra_crown:
        populate_botanical_cluster(pos, rad, is_main_crown=True)

    # Populate right outer mailbox bough mini-canopy
    for pos, rad in mailbox_anchors:
        populate_botanical_cluster(pos, rad, is_main_crown=False)

    # Trailing mossy leafy vines draping gracefully down outer flanks (NEVER crossing in front of cutaway rooms!)
    vine_starts = [
        Vector((-4.25, -0.75, 9.10)),
        Vector((-3.75, -1.45, 9.25)),
        Vector((-3.45,  1.25, 9.15)),
        Vector((4.15,  -0.85, 9.05)),
        Vector((3.70,  -1.55, 9.20)),
        Vector((4.55,   0.45, 8.95)),
        Vector((6.45,  -0.65, 4.95)),  # Cute vine draping beside outer mailbox bough
    ]
    for v_idx, vs in enumerate(vine_starts):
        v_len = rng.uniform(1.65, 2.65) if v_idx < 6 else 1.25
        n_seg = 12
        v_pts = []
        v_rads = []
        for k in range(n_seg):
            t = k / (n_seg - 1)
            p = vs + Vector((
                0.14 * math.sin(t * 5.2 + v_idx),
                0.10 * math.cos(t * 4.4 + v_idx),
                -v_len * t
            ))
            v_pts.append(p)
            v_rads.append(0.024 * (1.0 - 0.55 * t))
        add_swept_tube(bm, v_pts, v_rads, segments=5, mat_idx=0, smooth=False)
        # Small faceted leaves sprouting along the hanging vine
        for k in range(1, n_seg):
            for side in (-1, 1):
                lp = v_pts[k]
                _add_faceted_leaf_blade(
                    bm, lp,
                    rot_euler=(0.45, side * 0.4, rng.uniform(0, 6.28)),
                    length=rng.uniform(0.18, 0.28),
                    width=rng.uniform(0.11, 0.17),
                    mat_idx=1 if k % 2 == 0 else 2
                )

    return link_mesh_object(
        "Canopy_Leaf_Clusters", bm,
        [M["leaf_deep"], M["leaf_mid"], M["leaf_olive"], M["leaf_gold"], M["bark_dark"]]
    )


def build_woodland_ground_flora(M):
    """Build red-capped white-spotted Amanita mushrooms and arching multi-frond forest ferns
    nestled between the mossy buttress roots.
    """
    bm = bmesh.new()
    # Materials: 0=mush_red, 1=mush_cream, 2=fern, 3=leaf_olive
    rng = random.Random(1742)

    def add_mushroom(base_pos, height, cap_r, lean_xy=(0.04, -0.02)):
        bp = Vector(base_pos)
        top = bp + Vector((lean_xy[0], lean_xy[1], height))
        mid = (bp + top) * 0.5 + Vector((lean_xy[0] * 0.4, lean_xy[1] * 0.4, 0.02))
        # Curved cream stem
        add_swept_tube(
            bm, [bp, mid, top],
            [cap_r * 0.34, cap_r * 0.24, cap_r * 0.22],
            segments=10, mat_idx=1, smooth=True
        )
        # Cream gill underside cushion
        add_uv_sphere(
            bm, center=top - Vector((0, 0, cap_r * 0.06)),
            radius=(cap_r * 0.90, cap_r * 0.90, cap_r * 0.22),
            u_seg=14, v_seg=8, mat_idx=1, smooth=True
        )
        # Vibrant red domed cap
        cap_c = top + Vector((0, 0, cap_r * 0.12))
        vs, _ = add_uv_sphere(
            bm, center=cap_c,
            radius=(cap_r, cap_r, cap_r * 0.62),
            u_seg=16, v_seg=10, mat_idx=0, smooth=True
        )
        # Flatten bottom rim of red cap nicely
        for v in vs:
            if v.co.z < cap_c.z - cap_r * 0.12:
                v.co.z = cap_c.z - cap_r * 0.12
        # Raised ivory spots scattered on top of red cap
        n_spots = 9
        for s in range(n_spots):
            if s == 0:
                sp = cap_c + Vector((0, 0, cap_r * 0.59))
                sr = cap_r * 0.14
            else:
                az = 2.0 * math.pi * (s - 1) / (n_spots - 1) + rng.uniform(-0.2, 0.2)
                el = rng.uniform(0.32, 0.85)
                sp = cap_c + Vector((
                    cap_r * 0.94 * math.cos(el) * math.cos(az),
                    cap_r * 0.94 * math.cos(el) * math.sin(az),
                    cap_r * 0.58 * math.sin(el),
                ))
                sr = cap_r * rng.uniform(0.09, 0.15)
            add_icosphere(bm, center=sp, radius=(sr, sr, sr * 0.65), subdivisions=1, mat_idx=1, smooth=True)

    # 3 charming mushroom clusters around front-left, front-center-right, and right roots
    mushroom_specs = [
        # Cluster 1: Front-left near Hobbit steps
        ((-3.08, -1.95, 0.10), 0.44, 0.24, (-0.06, -0.04)),
        ((-2.86, -2.18, 0.12), 0.30, 0.16, (0.04, -0.05)),
        ((-3.24, -1.72, 0.12), 0.22, 0.12, (-0.03, 0.03)),
        # Cluster 2: Front-center-left & front-right mossy rim
        ((-1.48, -2.92, 0.14), 0.38, 0.21, (-0.04, -0.05)),
        ((-1.24, -3.05, 0.12), 0.24, 0.14, (0.05, -0.03)),
        ((1.38,  -2.85, 0.16), 0.42, 0.23, (0.05, -0.05)),
        ((1.65,  -2.70, 0.15), 0.28, 0.16, (0.04, 0.02)),
        ((1.18,  -3.02, 0.12), 0.20, 0.11, (-0.03, -0.04)),
        # Cluster 3: Far right root flank
        ((2.98,  -1.85, 0.14), 0.36, 0.19, (0.06, -0.03)),
        ((3.18,  -1.65, 0.12), 0.22, 0.12, (0.03, 0.04)),
    ]
    for pos, h, r, lean in mushroom_specs:
        add_mushroom(pos, h, r, lean)

    # Graceful multi-frond forest ferns
    def add_fern_clump(base_pos, scale=1.0, n_fronds=7):
        bp = Vector(base_pos)
        for i in range(n_fronds):
            az = 2.0 * math.pi * i / n_fronds + rng.uniform(-0.22, 0.22)
            flen = rng.uniform(0.55, 0.85) * scale
            # Arching central stem + paired diamond leaflets
            dir_xy = Vector((math.cos(az), math.sin(az), 0.0))
            side_xy = Vector((-math.sin(az), math.cos(az), 0.0))
            pts = []
            for k in range(7):
                t = k / 6.0
                p = bp + dir_xy * (flen * t) + Vector((0, 0, flen * (0.48 * math.sin(t * math.pi * 0.78) + 0.08 * t)))
                pts.append(p)
            add_swept_tube(bm, pts, [0.015 * scale * (1.0 - 0.65 * k / 6.0) for k in range(7)], segments=4, mat_idx=2, smooth=False)
            for k in range(1, 6):
                t = k / 6.0
                llen = 0.24 * scale * math.sin(t * math.pi) + 0.06 * scale
                for s in (-1, 1):
                    rot_z = az + s * 1.15 - math.pi * 0.5
                    _add_faceted_leaf_blade(
                        bm, pts[k] + side_xy * (s * 0.015),
                        rot_euler=(0.25 * t, s * 0.18, rot_z),
                        length=llen, width=llen * 0.42, mat_idx=2 if k % 2 == 0 else 3
                    )

    fern_locs = [
        ((-2.32, -2.55, 0.16), 0.95),
        ((-3.38, -0.95, 0.16), 1.05),
        ((-0.42, -3.12, 0.15), 0.82),
        ((0.72,  -3.05, 0.16), 0.90),
        ((2.22,  -2.45, 0.18), 1.05),
        ((3.35,  -0.65, 0.16), 1.00),
        ((-2.95,  1.25, 0.18), 1.05),
    ]
    for fp, sc in fern_locs:
        add_fern_clump(fp, scale=sc, n_fronds=7)

    return link_mesh_object(
        "Woodland_Ground_Flora", bm,
        [M["mush_red"], M["mush_cream"], M["fern"], M["leaf_olive"]]
    )
