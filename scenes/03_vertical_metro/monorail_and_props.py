"""Tier 3 Monorail Guideway, Twin V-Tapered Concrete Piers, Monorail_Train_Body,
Neon_Sign_Panels ("轻轨穿楼", "山城茶馆", "24H 夜市"), and Hillside Street Props.
"""

import math
import bmesh
from mathutils import Vector, Matrix
from materials import (
    add_box,
    add_box_bounds,
    add_cylinder,
    add_sign_panel,
    finalize_mesh,
)


def _add_chamfered_loft(bm, cx, cy, z0, z1, hx0, hy0, hx1, hy1, ch0, ch1, mat_idx):
    """Build a razor-smooth chamfered 8-sided frustum/loft (ZERO Minecraft stair-stepping!)."""
    def ring_pts(z, hx, hy, ch):
        return [
            (cx - hx + ch, cy - hy, z),
            (cx + hx - ch, cy - hy, z),
            (cx + hx, cy - hy + ch, z),
            (cx + hx, cy + hy - ch, z),
            (cx + hx - ch, cy + hy, z),
            (cx - hx + ch, cy + hy, z),
            (cx - hx, cy + hy - ch, z),
            (cx - hx, cy - hy + ch, z),
        ]
    v0 = [bm.verts.new(p) for p in ring_pts(z0, hx0, hy0, ch0)]
    v1 = [bm.verts.new(p) for p in ring_pts(z1, hx1, hy1, ch1)]
    n = len(v0)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([v0[i], v0[j], v1[j], v1[i]])
        f.material_index = mat_idx
    f_bot = bm.faces.new(list(reversed(v0)))
    f_bot.material_index = mat_idx
    f_top = bm.faces.new(v1)
    f_top.material_index = mat_idx


def _add_v_tapered_pier(bm, cx, cy, z_base, z_top, mat_conc, mat_dark):
    """Build an authentic Chongqing sleek smoothly-lofted V-tapered reinforced-concrete monorail pier."""
    # Ground chamfered pedestal plinth
    _add_chamfered_loft(bm, cx, cy, z_base, z_base + 0.24, 0.34, 0.31, 0.30, 0.28, 0.05, 0.05, mat_conc)
    # Dark bumper safety collar band near base
    _add_chamfered_loft(bm, cx, cy, z_base + 0.24, z_base + 0.40, 0.27, 0.25, 0.26, 0.24, 0.04, 0.04, mat_dark)

    # Smooth gently-tapered vertical octagonal/chamfered shaft rising to V-flare transition
    z_split = z_top - 1.05
    _add_chamfered_loft(bm, cx, cy, z_base + 0.40, z_split, 0.23, 0.22, 0.20, 0.21, 0.045, 0.045, mat_conc)
    # Recessed architectural vertical shadow flute on front & back faces of shaft
    for fy in (cy - 0.215, cy + 0.215):
        add_box_bounds(bm, cx - 0.045, cx + 0.045, fy - 0.012, fy + 0.012, z_base + 0.56, z_split - 0.06, mat_idx=mat_dark)

    # Sculptural SMOOTH V-TAPERED HAMMERHEAD CAPITAL (continuous angled concrete slopes, ZERO stepping!)
    _add_chamfered_loft(bm, cx, cy, z_split, z_top - 0.14, 0.20, 0.21, 0.46, 0.28, 0.045, 0.055, mat_conc)
    # Crisp architectural crown coping cap
    _add_chamfered_loft(bm, cx, cy, z_top - 0.14, z_top - 0.04, 0.47, 0.29, 0.47, 0.29, 0.055, 0.055, mat_conc)
    # Heavy dark elastomeric bearing saddle directly under straddle beam
    add_box_bounds(bm, cx - 0.32, cx + 0.32, cy - 0.28, cy + 0.28, z_top - 0.04, z_top + 0.04, mat_idx=mat_dark, bevel=0.01)


def _add_guideway_and_piers(mats):
    """Build the elevated PC concrete straddle-beam guideway and twin heavy V-tapered piers."""
    mat_list = [
        mats["concrete_pier"], # 0
        mats["dark_metal"],    # 1
        mats["copper_rail"],   # 2
        mats["brushed_steel"], # 3
        mats["teal_iron"],     # 4
    ]
    bm = bmesh.new()

    cx = 0.45
    # --- 1. Heavy Sculpted V-Tapered Concrete Piers ---
    # Pier A (Front V-Pier standing prominently on street plaza)
    _add_v_tapered_pier(bm, cx, -3.02, -0.22, 3.50, mat_conc=0, mat_dark=1)
    # Pier B (Mid V-Pier outside the tower facade, cleanly separating noodle shop from stairs)
    _add_v_tapered_pier(bm, cx, -1.34, -0.22, 3.50, mat_conc=0, mat_dark=1)
    # Pier C (Rear Pier supporting the guideway emerging out the +Y back of the tower!)
    _add_v_tapered_pier(bm, cx, 3.36, -0.22, 3.50, mat_conc=0, mat_dark=1)

    # --- 2. Continuous Sculptural Elevated PC Straddle-Beam Guideway (Y = -3.86 .. +3.65) ---
    # Pierces cleanly through the hollow tower tunnel (Y = -0.85 .. +3.15) with ZERO wall collision!
    # Main PC concrete track beam (X in [0.21, 0.69], Z in [3.50, 4.10])
    add_box_bounds(bm, cx - 0.24, cx + 0.24, -3.86, 3.65, 3.50, 4.10, mat_idx=0, bevel=0.03)
    # Darker vulcanized rubber/concrete tire running surface cap on top of beam
    add_box_bounds(bm, cx - 0.21, cx + 0.21, -3.84, 3.63, 4.09, 4.12, mat_idx=1)

    # Twin recessed copper power conductor rails + insulator brackets along BOTH beam flanks!
    for side in (-1.0, 1.0):
        rx = cx + side * 0.255
        add_box_bounds(bm, rx - 0.018, rx + 0.018, -3.82, 3.60, 3.74, 3.80, mat_idx=2)
        add_box_bounds(bm, rx - 0.018, rx + 0.018, -3.82, 3.60, 3.88, 3.94, mat_idx=2)
        # Expansion joint bands & insulator brackets every 0.85m
        for iy in range(9):
            by = -3.65 + iy * 0.88
            add_box_bounds(bm, cx - 0.26, cx + 0.26, by - 0.02, by + 0.02, 3.52, 4.08, mat_idx=1)

    # Cantilevered narrow steel emergency inspection catwalk grate along the right (+X) underside of front beam
    for wy in (-3.65, -2.95, -2.25, -1.55):
        add_box_bounds(bm, cx + 0.24, cx + 0.62, wy - 0.025, wy + 0.025, 3.54, 3.60, mat_idx=1)
    add_box_bounds(bm, cx + 0.26, cx + 0.60, -3.84, -1.06, 3.60, 3.64, mat_idx=3)
    # Sleek safety handrail on outer edge of catwalk (low enough to NEVER block monorail side view!)
    add_cylinder(bm, (cx + 0.58, -3.82, 3.86), (cx + 0.58, -1.08, 3.86), 0.012, segments=8, mat_idx=4)
    for wy in (-3.80, -3.12, -2.44, -1.76, -1.10):
        add_cylinder(bm, (cx + 0.58, wy, 3.62), (cx + 0.58, wy, 3.86), 0.012, segments=8, mat_idx=4)

    return finalize_mesh(bm, "Monorail_Guideway_And_Piers", mat_list, "Tier3_Monorail")


def _add_monorail_car(bm, uv_layer, cx, y0, y1, is_lead, mat_ids):
    """Build a single gleaming mint-green-and-ivory straddle monorail car with TRUE hollow
    underside beam straddle slot, panoramic windows, and warmly glowing interior cabin!
    """
    m_mint, m_ivory, m_dark, m_glass, m_head, m_tail, m_cabin, m_seat, m_steel, m_dest, m_wall = mat_ids

    # Clear of PC beam (X in [0.21, 0.69], Z in [3.50, 4.10])!
    # Train outer width: X in [cx - 0.58, cx + 0.58] = [-0.13, +1.03] (1.16m wide, easily clears tunnel [-0.65, +1.55]!)
    # Train Z: lower skirts hang down to Z = 3.66 around beam; floor above beam Z = 4.14; roof Z = 4.90 (clears tunnel 4.96!)
    x0, x1 = cx - 0.58, cx + 0.58
    y_body0 = y0 + (0.48 if is_lead else 0.0)
    z_skirt = 3.68
    z_floor = 4.15
    z_sill = 4.34
    z_wtop = 4.74
    z_roof = 4.90

    # --- 1. Lower Straddle Skirts Wrapping Left & Right of Concrete Beam (Hollow Slot in Center!) ---
    # Left skirt (-X side of beam, X in [x0, cx - 0.27])
    add_box_bounds(bm, x0, cx - 0.27, y_body0, y1, z_skirt, z_floor + 0.02, mat_idx=m_mint, bevel=0.02)
    # Right skirt (+X side of beam, X in [cx + 0.27, x1])
    add_box_bounds(bm, cx + 0.27, x1, y_body0, y1, z_skirt, z_floor + 0.02, mat_idx=m_mint, bevel=0.02)
    # Dark rubber bogie apron trim at bottom of both skirts
    add_box_bounds(bm, x0 + 0.01, cx - 0.28, y_body0 + 0.04, y1 - 0.04, z_skirt - 0.06, z_skirt + 0.02, mat_idx=m_dark)
    add_box_bounds(bm, cx + 0.28, x1 - 0.01, y_body0 + 0.04, y1 - 0.04, z_skirt - 0.06, z_skirt + 0.02, mat_idx=m_dark)

    # --- 2. Cabin Floor, Warmly Lit Interior Seats, Grab Poles & Glowing Ceiling Bar (NO white blowout!) ---
    add_box_bounds(bm, x0 + 0.02, x1 - 0.02, y_body0, y1, z_floor, z_floor + 0.05, mat_idx=m_dark)
    # Warm glowing overhead interior light bar running full car length
    add_box_bounds(bm, cx - 0.24, cx + 0.24, y_body0 + 0.12, y1 - 0.10, z_roof - 0.10, z_roof - 0.05, mat_idx=m_cabin)
    # Warm matte inner ceiling deck & end bulkhead liner so interior glows warmly without blowing out windows!
    add_box_bounds(bm, x0 + 0.06, x1 - 0.06, y_body0 + 0.10, y1 - 0.08, z_roof - 0.06, z_roof - 0.03, mat_idx=m_wall)
    # Twin longitudinal teal passenger seats facing inward (clearly visible through panoramic windows!)
    add_box_bounds(bm, x0 + 0.08, x0 + 0.28, y_body0 + 0.14, y1 - 0.12, z_floor + 0.05, z_sill + 0.04, mat_idx=m_seat, bevel=0.015)
    add_box_bounds(bm, x1 - 0.28, x1 - 0.08, y_body0 + 0.14, y1 - 0.12, z_floor + 0.05, z_sill + 0.04, mat_idx=m_seat, bevel=0.015)
    # Brushed-steel vertical cabin grab poles & overhead handrail
    n_poles = 4
    for p in range(n_poles):
        py = y_body0 + 0.28 + p * ((y1 - y_body0 - 0.50) / max(1, n_poles - 1))
        add_cylinder(bm, (cx - 0.16, py, z_floor + 0.05), (cx - 0.16, py, z_roof - 0.08), 0.014, segments=6, mat_idx=m_steel)
        add_cylinder(bm, (cx + 0.16, py, z_floor + 0.05), (cx + 0.16, py, z_roof - 0.08), 0.014, segments=6, mat_idx=m_steel)
    add_cylinder(bm, (cx - 0.18, y_body0 + 0.20, z_roof - 0.16), (cx - 0.18, y1 - 0.18, z_roof - 0.16), 0.012, segments=6, mat_idx=m_steel)
    add_cylinder(bm, (cx + 0.18, y_body0 + 0.20, z_roof - 0.16), (cx + 0.18, y1 - 0.18, z_roof - 0.16), 0.012, segments=6, mat_idx=m_steel)

    # --- 3. Gleaming Ivory & Mint-Green Upper Shell, Side Pillars & Panoramic Windows ---
    # Lower side sill band (mint-green lower + ivory waist pinstripe)
    for sx0, sx1 in [(x0, x0 + 0.06), (x1 - 0.06, x1)]:
        add_box_bounds(bm, sx0, sx1, y_body0, y1, z_floor, z_sill, mat_idx=m_mint)
        add_box_bounds(bm, sx0 - 0.005, sx1 + 0.005, y_body0, y1, z_sill - 0.06, z_sill, mat_idx=m_ivory)
        # Upper ivory cantrail above windows
        add_box_bounds(bm, sx0, sx1, y_body0, y1, z_wtop, z_roof, mat_idx=m_ivory)

    # Sculpted rounded ivory roof crown + streamlined HVAC pod
    add_box_bounds(bm, x0 + 0.04, x1 - 0.04, y_body0, y1, z_roof - 0.06, z_roof + 0.03, mat_idx=m_ivory, bevel=0.035, bevel_segs=3)
    add_box_bounds(bm, cx - 0.34, cx + 0.34, y_body0 + 0.40, y1 - 0.35, z_roof + 0.02, z_roof + 0.09, mat_idx=m_dark, bevel=0.018)

    # Window pillars & flush panoramic dark-framed side glass panels on BOTH -X and +X flanks!
    body_len = y1 - y_body0
    n_wins = 4
    w_step = body_len / n_wins
    for i in range(n_wins + 1):
        py = y_body0 + i * w_step
        pw = 0.075 if 0 < i < n_wins else 0.09
        for sx0, sx1 in [(x0, x0 + 0.06), (x1 - 0.06, x1)]:
            add_box_bounds(bm, sx0, sx1, max(y_body0, py - pw), min(y1, py + pw), z_sill, z_wtop, mat_idx=m_ivory)
    for i in range(n_wins):
        wy0 = y_body0 + i * w_step + 0.07
        wy1 = y_body0 + (i + 1) * w_step - 0.07
        if wy1 <= wy0 + 0.05:
            continue
        for sx in (x0 + 0.02, x1 - 0.02):
            add_box_bounds(bm, sx - 0.012, sx + 0.012, wy0, wy1, z_sill, z_wtop, mat_idx=m_glass)
            # Sleek black top/bottom window frames
            add_box_bounds(bm, sx - 0.022, sx + 0.022, wy0, wy1, z_sill - 0.01, z_sill + 0.025, mat_idx=m_dark)
            add_box_bounds(bm, sx - 0.022, sx + 0.022, wy0, wy1, z_wtop - 0.025, z_wtop + 0.01, mat_idx=m_dark)

    # Solid rear bulkhead on non-lead end
    add_box_bounds(bm, x0 + 0.04, x1 - 0.04, y1 - 0.06, y1, z_floor, z_roof, mat_idx=m_dark)

    # --- 4. Aerodynamic Sculpted Lead Cab Nose (Facing -Y Toward the Viewer!) ---
    if is_lead:
        # Lower mint-green wraparound front skirt (with hollow center beam clearance slot up to Z=4.14!)
        add_box_bounds(bm, x0 + 0.02, cx - 0.27, y0 + 0.06, y_body0 + 0.04, z_skirt + 0.02, z_floor + 0.02, mat_idx=m_mint, bevel=0.04, bevel_segs=2)
        add_box_bounds(bm, cx + 0.27, x1 - 0.02, y0 + 0.06, y_body0 + 0.04, z_skirt + 0.02, z_floor + 0.02, mat_idx=m_mint, bevel=0.04, bevel_segs=2)
        # Sculpted nose apron bridging smoothly right ABOVE the beam (Z = 4.14 .. 4.38)
        add_box_bounds(bm, x0 + 0.03, x1 - 0.03, y0, y_body0 + 0.04, z_floor, z_sill + 0.05, mat_idx=m_mint, bevel=0.07, bevel_segs=3)
        # Ivory sport nose chevron trim band
        add_box_bounds(bm, x0 + 0.05, x1 - 0.05, y0 - 0.015, y0 + 0.16, z_floor + 0.12, z_sill + 0.04, mat_idx=m_ivory, bevel=0.03)
        # Slanted dark wraparound panoramic driver cab windshield mask!
        add_box(bm, (cx, y0 + 0.24, 4.60), (1.06, 0.44, 0.56), mat_idx=m_dark, rot_euler=(-0.34, 0.0, 0.0), bevel=0.045, bevel_segs=2)
        add_box(bm, (cx, y0 + 0.19, 4.59), (0.92, 0.38, 0.40), mat_idx=m_glass, rot_euler=(-0.34, 0.0, 0.0), bevel=0.03)
        # Illuminated cockpit dash glow visible right through panoramic cab glass!
        add_box(bm, (cx, y0 + 0.36, 4.44), (0.68, 0.16, 0.14), mat_idx=m_cabin)
        # Sleek ivory aerodynamic nose roof brow
        add_box(bm, (cx, y0 + 0.34, 4.86), (1.02, 0.38, 0.16), mat_idx=m_ivory, rot_euler=(-0.18, 0.0, 0.0), bevel=0.04, bevel_segs=2)

        # Twin BLAZING warm-white LED headlights + sleek red marker accents on nose!
        for hx in (cx - 0.34, cx + 0.34):
            add_box(bm, (hx, y0 - 0.01, 4.24), (0.20, 0.06, 0.09), mat_idx=m_head, bevel=0.015)
            add_box(bm, (hx, y0, 4.16), (0.14, 0.04, 0.035), mat_idx=m_tail, bevel=0.008)

        # Crisp Glowing LED Destination Banner ("2号线 · 李子坝") proud & crisp on outer cab header facing -Y!
        add_sign_panel(bm, uv_layer, (cx, y0 + 0.04, 4.78), width=0.68, height=0.14, thickness=0.035, facing="-Y", mat_frame=m_dark, mat_face=m_dest)


def _add_monorail_train(mats):
    """Build animation-ready separate named object: Monorail_Train_Body.
    Two articulated mint-green-and-ivory straddle monorail cars emerging boldly out of
    the hollow residential tower tunnel portal!
    """
    mat_list = [
        mats["monorail_mint"],    # 0
        mats["monorail_ivory"],   # 1
        mats["dark_metal"],       # 2
        mats["glass_train"],      # 3
        mats["emit_headlight"],   # 4
        mats["emit_taillight"],   # 5
        mats["emit_train_cabin"], # 6
        mats["train_seat_teal"],  # 7
        mats["brushed_steel"],    # 8
        mats["sign_train_dest"],  # 9
        mats["train_cabin_wall"], # 10
    ]
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    mat_ids = tuple(range(11))

    cx = 0.45
    # Lead Car emerging 2.88m out in front of the tower facade (Y = -3.72 .. -1.04) cleanly framing beam nose!
    _add_monorail_car(bm, uv_layer, cx, y0=-3.72, y1=-1.04, is_lead=True, mat_ids=mat_ids)

    # Articulated ribbed flexible accordion gangway right at the tunnel threshold (Y = -1.04 .. -0.86)
    for k in range(4):
        gy = -1.02 + k * 0.048
        add_box_bounds(bm, cx - 0.50, cx + 0.50, gy, gy + 0.030, 4.15, 4.86, mat_idx=2, bevel=0.006)

    # Second Car gliding half-inside the illuminated hollow building tunnel (Y = -0.86 .. +1.85)!
    _add_monorail_car(bm, uv_layer, cx, y0=-0.86, y1=1.85, is_lead=False, mat_ids=mat_ids)

    return finalize_mesh(bm, "Monorail_Train_Body", mat_list, "Tier3_Monorail", origin=(cx, -1.20, 4.35))


def _add_neon_sign_panels(mats):
    """Build animation-ready separate named object: Neon_Sign_Panels.
    Vibrant double-sided vertical PIL neon blade signs ("轻轨穿楼", "山城茶馆", "24H 夜市")
    mounted on projecting dark-steel truss brackets with glowing perimeter neon rail accents.
    """
    mat_list = [
        mats["dark_metal"],            # 0
        mats["sign_neon_monorail"],    # 1
        mats["sign_neon_teahouse"],    # 2
        mats["sign_neon_nightmarket"], # 3
        mats["emit_neon_coral"],       # 4
        mats["emit_neon_cyan"],        # 5
        mats["emit_neon_amber"],       # 6
    ]
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Hero Vertical Neon Blade Sign: "轻轨穿楼" (Coral-Red, Upper Right Tower Corner!)
    # Raised to Z=4.38..6.76 & X=3.58 so ALL FOUR CHARACTERS are 100% UNOBSTRUCTED above the monorail nose in hero, close2 & alt!
    sx1, sy1, sz1 = 3.58, -0.80, 5.56
    sw1, sh1 = 0.78, 2.38
    add_sign_panel(bm, uv_layer, (sx1, sy1, sz1), sw1, sh1, 0.11, "-Y", mat_frame=0, mat_face=1, double_sided=True)
    # Glowing coral edge accent neon tube strips along outer vertical rim
    add_cylinder(bm, (sx1 + sw1 * 0.5 + 0.035, sy1, sz1 - sh1 * 0.48), (sx1 + sw1 * 0.5 + 0.035, sy1, sz1 + sh1 * 0.48), 0.022, segments=10, mat_idx=4)
    # Projecting dark-steel mounting trusses anchoring to tower wall X = +3.04
    for bz in (sz1 - 0.88, sz1, sz1 + 0.88):
        add_box_bounds(bm, 2.98, sx1 - sw1 * 0.5, sy1 - 0.04, sy1 + 0.04, bz - 0.03, bz + 0.03, mat_idx=0)
        add_cylinder(bm, (3.00, sy1, bz - 0.24), (sx1 - sw1 * 0.5, sy1, bz), 0.016, segments=6, mat_idx=0)

    # 2. Vertical Neon Blade Sign: "山城茶馆" (Emerald-Cyan, Front-Left Tower Corner!)
    sx2, sy2, sz2 = -2.38, -0.84, 4.55
    sw2, sh2 = 0.66, 2.06
    add_sign_panel(bm, uv_layer, (sx2, sy2, sz2), sw2, sh2, 0.10, "-Y", mat_frame=0, mat_face=2, double_sided=True)
    add_cylinder(bm, (sx2 - sw2 * 0.5 - 0.035, sy2, sz2 - sh2 * 0.48), (sx2 - sw2 * 0.5 - 0.035, sy2, sz2 + sh2 * 0.48), 0.020, segments=10, mat_idx=5)
    for bz in (sz2 - 0.76, sz2 + 0.76):
        add_box_bounds(bm, sx2 + sw2 * 0.5, -1.92, sy2 - 0.04, sy2 + 0.04, bz - 0.03, bz + 0.03, mat_idx=0)
        add_cylinder(bm, (-1.94, sy2, bz - 0.22), (sx2 + sw2 * 0.5, sy2, bz), 0.016, segments=6, mat_idx=0)

    # 3. Vertical Neon Sign: "24H 夜市" (Amber/Coral, Mid-Left Staircase Corner — cleanly above streetlamp!)
    sx3, sy3, sz3 = -2.34, -0.92, 2.28
    sw3, sh3 = 0.56, 1.38
    add_sign_panel(bm, uv_layer, (sx3, sy3, sz3), sw3, sh3, 0.09, "-Y", mat_frame=0, mat_face=3, double_sided=True)
    add_cylinder(bm, (sx3 - sw3 * 0.5 - 0.03, sy3, sz3 - sh3 * 0.46), (sx3 - sw3 * 0.5 - 0.03, sy3, sz3 + sh3 * 0.46), 0.018, segments=10, mat_idx=6)
    for bz in (sz3 - 0.48, sz3 + 0.48):
        add_box_bounds(bm, sx3 + sw3 * 0.5, -1.92, sy3 - 0.035, sy3 + 0.035, bz - 0.028, bz + 0.028, mat_idx=0)

    return finalize_mesh(bm, "Neon_Sign_Panels", mat_list, "Tier3_Monorail", origin=(0.45, -0.88, 3.85))


def _add_street_props(mats):
    """Add vintage Chongqing teal-iron streetlamps, hillside wall sconces, and overhead alley wires."""
    mat_list = [
        mats["teal_iron"],       # 0
        mats["dark_metal"],      # 1
        mats["emit_streetlamp"], # 2
        mats["cutaway_concrete"],# 3
    ]
    bm = bmesh.new()

    # 1. Vintage Chongqing Curved Teal-Iron Streetlamp on Front-Left Wet Plaza (positioned cleanly below "24H 夜市"!)
    lx, ly, lz = -3.32, -3.28, -0.20
    add_cylinder(bm, (lx, ly, lz), (lx, ly, lz + 0.30), 0.070, segments=12, mat_idx=0)
    add_cylinder(bm, (lx, ly, lz + 0.30), (lx, ly, lz + 1.66), 0.038, segments=12, mat_idx=0)
    # Graceful curved bracket arm reaching inward over the wet plaza & noodle tables
    add_cylinder(bm, (lx, ly, lz + 1.64), (lx + 0.36, ly + 0.22, lz + 1.82), 0.024, segments=8, mat_idx=0)
    add_cylinder(bm, (lx + 0.36, ly + 0.22, lz + 1.82), (lx + 0.54, ly + 0.32, lz + 1.77), 0.022, segments=8, mat_idx=0)
    # Lantern hood + glowing warm tungsten globe
    add_cylinder(bm, (lx + 0.54, ly + 0.32, lz + 1.73), (lx + 0.54, ly + 0.32, lz + 1.79), 0.13, segments=14, mat_idx=1)
    ret = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=10, radius=0.088, matrix=Matrix.Translation((lx + 0.54, ly + 0.32, lz + 1.65)))
    for f in bm.faces:
        if all(v in set(ret["verts"]) for v in f.verts):
            f.material_index = 2
            f.smooth = True

    # 2. Mid-Hillside Stair Lamp Post on Left Switchback Landing (Z = +1.32)
    sx, sy, sz = -3.26, 0.85, 1.32
    add_cylinder(bm, (sx, sy, sz), (sx, sy, sz + 1.58), 0.036, segments=10, mat_idx=0)
    add_cylinder(bm, (sx, sy, sz + 1.56), (sx + 0.36, sy, sz + 1.66), 0.022, segments=8, mat_idx=0)
    add_cylinder(bm, (sx + 0.36, sy, sz + 1.62), (sx + 0.36, sy, sz + 1.67), 0.11, segments=12, mat_idx=1)
    ret2 = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.075, matrix=Matrix.Translation((sx + 0.36, sy, sz + 1.55)))
    for f in bm.faces:
        if all(v in set(ret2["verts"]) for v in f.verts):
            f.material_index = 2
            f.smooth = True

    # 3. Right-Flank Alley Wall Sconce Lamp (for warm alt view glow!)
    rx, ry, rz = 3.12, 0.45, 2.30
    add_cylinder(bm, (rx - 0.10, ry, rz), (rx + 0.16, ry, rz + 0.04), 0.018, segments=8, mat_idx=0)
    ret3 = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.068, matrix=Matrix.Translation((rx + 0.16, ry, rz - 0.03)))
    for f in bm.faces:
        if all(v in set(ret3["verts"]) for v in f.verts):
            f.material_index = 2
            f.smooth = True

    # 4. Subtle Chongqing Draped Overhead Alley Power Wires between lamp post & tower wall
    wire_pairs = [
        (Vector((lx, ly, lz + 1.50)), Vector((-1.96, -0.82, 2.72)), 0.14),
        (Vector((sx, sy, sz + 1.44)), Vector((-1.96, 1.15, 3.05)), 0.12),
    ]
    for p0, p1, sag in wire_pairs:
        n_w = 10
        pts = []
        for k in range(n_w + 1):
            t = k / n_w
            pt = p0.lerp(p1, t)
            pt.z -= sag * 4.0 * t * (1.0 - t)
            pts.append(pt)
        for k in range(n_w):
            add_cylinder(bm, pts[k], pts[k + 1], 0.008, segments=6, mat_idx=1)

    # 5. Tiny stone street bollards along plaza edge
    for bx in (-2.42, -1.78):
        add_cylinder(bm, (bx, -3.28, -0.20), (bx, -3.28, 0.16), 0.055, segments=12, mat_idx=3)
        add_cylinder(bm, (bx, -3.28, 0.12), (bx, -3.28, 0.165), 0.058, segments=12, mat_idx=0)

    return finalize_mesh(bm, "Hillside_Street_Props", mat_list, "Tier2_Hillside")


def build_monorail_and_props(mats):
    """Build the elevated monorail guideway, V-piers, Monorail_Train_Body, Neon_Sign_Panels, and props."""
    objs = []
    objs.append(_add_guideway_and_piers(mats))
    objs.append(_add_monorail_train(mats))
    objs.append(_add_neon_sign_panels(mats))
    objs.append(_add_street_props(mats))
    return objs
