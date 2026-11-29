import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from materials import (
    FLOOR_Z,
    ensure_collection,
    make_obj_from_bm,
    add_beveled_box_to_bm,
    make_box,
    make_cyl,
    make_sphere,
    make_tube,
    add_tube_to_bm,
)

# Shared architectural constants
ROOM_X_MIN, ROOM_X_MAX = -4.20, 4.20
ROOM_Y_MIN, ROOM_Y_MAX = -4.00, 4.00
WALL_IN_X = 3.90   # interior face of +X brick wall
WALL_IN_Y = 3.90   # interior face of +Y cream plaster wall
WALL_THICK = 0.30

# Slanted attic roof geometry along +Y side:
# Rises from eave (Y=4.00, Z=2.30) up to cutaway ridge peak (Y=1.40, Z=5.29) -> slope 1.15
ROOF_Y_EAVE = 4.00
ROOF_Y_RIDGE = 1.40
ROOF_Z_EAVE = 2.30
ROOF_SLOPE = 1.15
ROOF_Z_RIDGE = ROOF_Z_EAVE + ROOF_SLOPE * (ROOF_Y_EAVE - ROOF_Y_RIDGE)  # 5.29

# Front gable cutaway slope on +X brick wall (Y from 1.40 down to -4.00)
GABLE_FRONT_Z = 2.65
GABLE_FRONT_SLOPE = (ROOF_Z_RIDGE - GABLE_FRONT_Z) / (ROOF_Y_RIDGE - ROOM_Y_MIN)  # ~0.489

# Skylight opening in slanted roof over Zone B
SKY_X0, SKY_X1 = 0.60, 2.95
SKY_Y0, SKY_Y1 = 1.92, 3.48


def roof_z_at_y(y):
    return ROOF_Z_EAVE + ROOF_SLOPE * (ROOF_Y_EAVE - y)


def gable_z_at_y(y):
    if y >= ROOF_Y_RIDGE:
        return roof_z_at_y(y)
    return ROOF_Z_RIDGE - GABLE_FRONT_SLOPE * (ROOF_Y_RIDGE - y)


def build_plinth_and_floor(M, col):
    # Thick chamfered dark-wood diorama plinth base (Z = -0.55..0.0)
    make_box(
        "DioramaPlinth_Main",
        size=(8.85, 8.45, 0.52),
        loc=(0.0, 0.0, -0.28),
        mat=M["plinth_espresso"],
        bevel=0.055,
        segments=3,
        col=col,
    )
    # Recessed brass inlay trim ring around plinth perimeter
    make_box(
        "DioramaPlinth_BrassTrim",
        size=(8.88, 8.48, 0.032),
        loc=(0.0, 0.0, -0.085),
        mat=M["plinth_brass"],
        bevel=0.008,
        segments=2,
        col=col,
    )
    # Subfloor dark backing slab (prevents any light leaks between oak planks)
    make_box(
        "Subfloor_Slab",
        size=(8.42, 8.02, 0.04),
        loc=(0.0, 0.0, -0.015),
        mat=M["plinth_espresso"],
        col=col,
    )

    # Individual beveled oak plank floorboards (Z = 0.0..FLOOR_Z = 0.03)
    rng = random.Random(2026)
    bm = bmesh.new()
    plank_w = 0.24
    gap = 0.004
    y_cur = ROOM_Y_MIN
    row_idx = 0
    while y_cur < ROOM_Y_MAX - 0.01:
        pw = min(plank_w, ROOM_Y_MAX - y_cur)
        x_cur = ROOM_X_MIN - (row_idx % 3) * 0.62
        while x_cur < ROOM_X_MAX - 0.01:
            plen = rng.uniform(1.65, 2.75)
            x0 = max(ROOM_X_MIN, x_cur)
            x1 = min(ROOM_X_MAX, x_cur + plen)
            if x1 - x0 > 0.08:
                mat_idx = rng.choice([0, 0, 1, 2])
                cx = 0.5 * (x0 + x1)
                cy = y_cur + 0.5 * pw
                # Tiny z jitter for hand-laid realism (max 0.6mm)
                dz = rng.uniform(-0.0005, 0.0005)
                add_beveled_box_to_bm(
                    bm,
                    size=(x1 - x0 - gap, pw - gap, FLOOR_Z),
                    center=(cx, cy, FLOOR_Z * 0.5 + dz),
                    bevel=0.0035,
                    segments=1,
                    mat_idx=mat_idx,
                )
            x_cur += plen
        y_cur += plank_w
        row_idx += 1

    make_obj_from_bm(
        "OakFloorboards",
        bm,
        mat=[M["oak_floor_1"], M["oak_floor_2"], M["oak_floor_3"]],
        col=col,
        smooth=False,
    )


def build_walls_and_brick(M, col):
    # 1. +Y Back-Left Knee Wall (Y in [3.90, 4.20], X in [-4.20, 4.20], Z in [0.0, 2.40])
    # Interior warm cream plaster face + exterior dark slate cutaway shell
    make_box(
        "Wall_BackLeft_Plaster",
        size=(8.10, 0.14, ROOF_Z_EAVE + 0.10),
        loc=(-0.15, WALL_IN_Y + 0.07, (ROOF_Z_EAVE + 0.10) * 0.5),
        mat=M["cream_plaster"],
        col=col,
    )
    make_box(
        "Wall_BackLeft_Exterior",
        size=(8.44, 0.18, ROOF_Z_EAVE + 0.12),
        loc=(0.0, WALL_IN_Y + 0.22, (ROOF_Z_EAVE + 0.12) * 0.5),
        mat=M["exterior_slate"],
        bevel=0.015,
        col=col,
    )
    # Dark timber baseboard along +Y wall
    make_box(
        "Baseboard_BackLeft",
        size=(8.12, 0.032, 0.14),
        loc=(-0.14, WALL_IN_Y - 0.014, FLOOR_Z + 0.07),
        mat=M["dark_baseboard"],
        bevel=0.005,
        col=col,
    )

    # 2. +X Back-Right Gable Wall (X in [3.90, 4.20], Y in [-4.00, 4.20])
    # Build exact polygonal gable wall silhouette (mortar backing + exterior slate shell)
    def build_gable_slab(name, x0, x1, mat):
        bm = bmesh.new()
        profile_yz = [
            (ROOM_Y_MIN, 0.0),
            (ROOM_Y_MAX + 0.20, 0.0),
            (ROOM_Y_MAX + 0.20, ROOF_Z_EAVE + 0.05),
            (ROOF_Y_EAVE, ROOF_Z_EAVE + 0.05),
            (ROOF_Y_RIDGE, ROOF_Z_RIDGE + 0.12),
            (ROOM_Y_MIN, GABLE_FRONT_Z + 0.08),
        ]
        v_in = [bm.verts.new((x0, y, z)) for (y, z) in profile_yz]
        v_out = [bm.verts.new((x1, y, z)) for (y, z) in profile_yz]
        bm.faces.new(list(reversed(v_in)))
        bm.faces.new(v_out)
        n = len(profile_yz)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((v_in[i], v_in[j], v_out[j], v_out[i]))
        return make_obj_from_bm(name, bm, mat=mat, col=col)

    build_gable_slab("Wall_BackRight_Mortar", WALL_IN_X, WALL_IN_X + 0.10, M["brick_mortar"])
    build_gable_slab("Wall_BackRight_Exterior", WALL_IN_X + 0.10, ROOM_X_MAX + 0.02, M["exterior_slate"])

    # Geometric 3D Exposed Red-Brown Brick Courses on interior face of +X wall (X = 3.90)
    rng = random.Random(314)
    bm = bmesh.new()
    vcol = bm.loops.layers.color.new("BrickTint")
    bh = 0.072
    bw = 0.225
    mortar = 0.011
    brick_depth = 0.022
    z_cur = FLOOR_Z + 0.145
    row = 0
    while z_cur < ROOF_Z_RIDGE - 0.04:
        y_off = (bw * 0.5) if (row % 2 == 1) else 0.0
        y_cur = ROOM_Y_MIN + 0.02 - y_off
        while y_cur < WALL_IN_Y - 0.01:
            y0 = max(ROOM_Y_MIN + 0.02, y_cur)
            y1 = min(WALL_IN_Y - 0.01, y_cur + bw - mortar)
            if y1 - y0 > 0.04:
                ym = 0.5 * (y0 + y1)
                z_lim = gable_z_at_y(ym) - 0.05
                if z_cur + bh - mortar < z_lim:
                    # Slight individual brick relief & warm terracotta/red-brown palette
                    dx = rng.uniform(-0.003, 0.004)
                    verts = add_beveled_box_to_bm(
                        bm,
                        size=(brick_depth, y1 - y0, bh - mortar),
                        center=(WALL_IN_X - brick_depth * 0.45 + dx, ym, z_cur + (bh - mortar) * 0.5),
                        bevel=0.004,
                        segments=1,
                    )
                    # Warm red-brown aged brick color variation
                    t = rng.random()
                    r = 0.28 + 0.16 * t + rng.uniform(-0.03, 0.03)
                    g = 0.10 + 0.07 * t + rng.uniform(-0.015, 0.015)
                    b = 0.065 + 0.04 * t + rng.uniform(-0.01, 0.01)
                    col_rgba = (max(0.05, r), max(0.03, g), max(0.02, b), 1.0)
                    for v in verts:
                        for f in v.link_faces:
                            for l in f.loops:
                                l[vcol] = col_rgba
            y_cur += bw
        z_cur += bh
        row += 1

    make_obj_from_bm("Wall_BackRight_3DBricks", bm, mat=M["exposed_brick"], col=col)

    # Dark timber baseboard along +X wall
    make_box(
        "Baseboard_BackRight",
        size=(0.036, 7.90, 0.14),
        loc=(WALL_IN_X - 0.016, -0.05, FLOOR_Z + 0.07),
        mat=M["dark_baseboard"],
        bevel=0.005,
        col=col,
    )

    # Gable verge dark timber cap beams along the front cutaway slope of +X brick wall (cleanly overlapping top bricks!)
    p_peak = Vector((WALL_IN_X + 0.04, ROOF_Y_RIDGE, ROOF_Z_RIDGE + 0.07))
    p_front = Vector((WALL_IN_X + 0.04, ROOM_Y_MIN - 0.02, GABLE_FRONT_Z + 0.03))
    d_vec = p_front - p_peak
    ang_x = math.atan2(d_vec.z, d_vec.y)
    mid = (p_peak + p_front) * 0.5
    make_box(
        "Gable_FrontVergeBeam",
        size=(0.42, d_vec.length + 0.16, 0.24),
        loc=mid,
        rot=(ang_x, 0.0, 0.0),
        mat=M["cedar_rafter"],
        bevel=0.012,
        col=col,
    )
    # Cutaway dark trim strip capping the vertical front edge of +X wall (Y = -4.0)
    make_box(
        "Wall_FrontRight_CutawayCap",
        size=(0.34, 0.04, GABLE_FRONT_Z + 0.08),
        loc=(WALL_IN_X + 0.15, ROOM_Y_MIN - 0.01, (GABLE_FRONT_Z + 0.08) * 0.5),
        mat=M["exterior_slate"],
        bevel=0.008,
        col=col,
    )
    # Cutaway trim strip capping the left edge of +Y wall (X = -4.2)
    make_box(
        "Wall_BackLeft_CutawayCap",
        size=(0.04, 0.34, ROOF_Z_EAVE + 0.12),
        loc=(ROOM_X_MIN - 0.01, WALL_IN_Y + 0.15, (ROOF_Z_EAVE + 0.12) * 0.5),
        mat=M["exterior_slate"],
        bevel=0.008,
        col=col,
    )


def build_slanted_roof_and_skylight(M, col):
    # Roof slope vector from ridge (Y=1.40, Z=5.29) down to eave (Y=4.00, Z=2.30)
    pitch_angle = -math.atan(ROOF_SLOPE)  # negative X rotation tilts +Y downward toward -Z!
    # Verify: rotate (0, 1, 0) by rot_x = -atan(1.15): (0, cos, -sin) -> as Y increases, Z decreases by 1.15! Exact!
    cos_p = math.cos(abs(pitch_angle))
    sin_p = math.sin(abs(pitch_angle))
    # Outward roof normal pointing up and toward +Y: (0, sin_p, cos_p)
    n_out = Vector((0.0, sin_p, cos_p))
    # Tangent down slope (increasing Y, decreasing Z): (0, cos_p, -sin_p)
    t_down = Vector((0.0, cos_p, -sin_p))

    def roof_pt(x, y, offset_n=0.0):
        return Vector((x, y, roof_z_at_y(y))) + n_out * offset_n

    def add_roof_panel_piece(name, x0, x1, y0, y1, off_in, off_out, mat, bevel=0.006):
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (y0 + y1)
        slope_len = (y1 - y0) / cos_p
        thick = off_out - off_in
        center = roof_pt(cx, cy, 0.5 * (off_in + off_out))
        return make_box(
            name,
            size=(x1 - x0, slope_len, thick),
            loc=center,
            rot=(pitch_angle, 0.0, 0.0),
            mat=mat,
            bevel=bevel,
            col=col,
        )

    # 4 Solid Roof Sections framing the Recessed Skylight Window [SKY_X0..SKY_X1, SKY_Y0..SKY_Y1]
    y_min_r = ROOF_Y_RIDGE - 0.06
    y_max_r = ROOF_Y_EAVE + 0.24
    x_min_r = ROOM_X_MIN - 0.04
    x_max_r = ROOM_X_MAX + 0.04

    sections = [
        ("Roof_LeftDarkroom", x_min_r, SKY_X0, y_min_r, y_max_r),
        ("Roof_RightStrip", SKY_X1, x_max_r, y_min_r, y_max_r),
        ("Roof_AboveSkylight", SKY_X0, SKY_X1, y_min_r, SKY_Y0),
        ("Roof_BelowSkylight", SKY_X0, SKY_X1, SKY_Y1, y_max_r),
    ]
    for sname, sx0, sx1, sy0, sy1 in sections:
        # Interior cedar ceiling planking
        add_roof_panel_piece(sname + "_Cedar", sx0, sx1, sy0, sy1, 0.0, 0.07, M["cedar_plank"], bevel=0.004)
        # Exterior standing-seam dark charcoal roof shell
        add_roof_panel_piece(sname + "_Outer", sx0, sx1, sy0, sy1, 0.07, 0.24, M["roof_metal"], bevel=0.010)

    # Standing-seam roof metal ribs on the exterior top face for crisp architectural detail
    for rx in [-3.8, -3.1, -2.4, -1.7, -1.0, -0.3, 0.4, 3.15, 3.85]:
        add_roof_panel_piece(f"RoofSeam_{rx:.1f}", rx - 0.02, rx + 0.02, y_min_r + 0.02, y_max_r - 0.02, 0.24, 0.28, M["roof_metal"], bevel=0.004)

    # Heavy Exposed Cedar Roof Rafters underneath the slanted ceiling
    rafter_xs = [-4.02, -2.85, -1.65, -0.45, SKY_X0 - 0.06, SKY_X1 + 0.06, 3.82]
    for idx, rx in enumerate(rafter_xs):
        add_roof_panel_piece(f"CedarRafter_{idx}", rx - 0.065, rx + 0.065, ROOF_Y_RIDGE + 0.02, ROOF_Y_EAVE - 0.02, -0.17, 0.01, M["cedar_rafter"], bevel=0.008)

    # Horizontal Ridge Beam (Y = 1.44) & Eave Wall-Plate Beam (Y = 3.92) & Mid-Purlin (split at skylight)
    make_box(
        "RidgeBeam_Main",
        size=(8.42, 0.16, 0.22),
        loc=(0.0, ROOF_Y_RIDGE + 0.05, ROOF_Z_RIDGE - 0.12),
        mat=M["cedar_rafter"],
        bevel=0.012,
        col=col,
    )
    make_box(
        "EavePlate_Beam",
        size=(8.12, 0.16, 0.14),
        loc=(-0.14, WALL_IN_Y - 0.04, ROOF_Z_EAVE - 0.05),
        mat=M["cedar_rafter"],
        bevel=0.008,
        col=col,
    )
    # Decorative cutaway collar/tie-beam stub in Zone B high ceiling (gives rich loft structure without blocking views!)
    make_box(
        "Loft_TieBeam_Darkroom",
        size=(3.65, 0.13, 0.15),
        loc=(-2.25, 2.35, 3.32),
        mat=M["cedar_rafter"],
        bevel=0.008,
        col=col,
    )
    # Cross rafter tie connecting divider top to loft tie-beam
    make_box(
        "Loft_TiePost_Center",
        size=(0.13, 0.13, 1.48),
        loc=(-0.45, 2.35, 2.98),
        mat=M["cedar_rafter"],
        bevel=0.008,
        col=col,
    )

    # ============================================================
    # RECESSED SKYLIGHT WINDOW (天窗)
    # ============================================================
    # Deep timber reveal lining around the 4 inner walls of the skylight shaft
    add_roof_panel_piece("SkylightWell_Left", SKY_X0 - 0.04, SKY_X0 + 0.02, SKY_Y0, SKY_Y1, -0.16, 0.28, M["oak_shelf"], bevel=0.005)
    add_roof_panel_piece("SkylightWell_Right", SKY_X1 - 0.02, SKY_X1 + 0.04, SKY_Y0, SKY_Y1, -0.16, 0.28, M["oak_shelf"], bevel=0.005)
    add_roof_panel_piece("SkylightWell_Top", SKY_X0 - 0.04, SKY_X1 + 0.04, SKY_Y0 - 0.05, SKY_Y0 + 0.02, -0.16, 0.28, M["oak_shelf"], bevel=0.005)
    add_roof_panel_piece("SkylightWell_Bot", SKY_X0 - 0.04, SKY_X1 + 0.04, SKY_Y1 - 0.02, SKY_Y1 + 0.05, -0.16, 0.28, M["oak_shelf"], bevel=0.005)

    # Dark bronze window frame + center vertical & horizontal mullions
    frame_off_in, frame_off_out = 0.06, 0.16
    add_roof_panel_piece("SkyFrame_L", SKY_X0 + 0.02, SKY_X0 + 0.08, SKY_Y0 + 0.02, SKY_Y1 - 0.02, frame_off_in, frame_off_out, M["dark_bronze"], bevel=0.004)
    add_roof_panel_piece("SkyFrame_R", SKY_X1 - 0.08, SKY_X1 - 0.02, SKY_Y0 + 0.02, SKY_Y1 - 0.02, frame_off_in, frame_off_out, M["dark_bronze"], bevel=0.004)
    add_roof_panel_piece("SkyFrame_T", SKY_X0 + 0.02, SKY_X1 - 0.02, SKY_Y0 + 0.02, SKY_Y0 + 0.08, frame_off_in, frame_off_out, M["dark_bronze"], bevel=0.004)
    add_roof_panel_piece("SkyFrame_B", SKY_X0 + 0.02, SKY_X1 - 0.02, SKY_Y1 - 0.08, SKY_Y1 - 0.02, frame_off_in, frame_off_out, M["dark_bronze"], bevel=0.004)
    sky_xm = 0.5 * (SKY_X0 + SKY_X1)
    sky_ym = 0.5 * (SKY_Y0 + SKY_Y1)
    add_roof_panel_piece("SkyMullion_V", sky_xm - 0.028, sky_xm + 0.028, SKY_Y0 + 0.06, SKY_Y1 - 0.06, frame_off_in, frame_off_out, M["dark_bronze"], bevel=0.003)
    add_roof_panel_piece("SkyMullion_H", SKY_X0 + 0.06, SKY_X1 - 0.06, sky_ym - 0.022, sky_ym + 0.022, frame_off_in, frame_off_out, M["dark_bronze"], bevel=0.003)

    # Exterior Velux-style dark-bronze skylight curb trim around outer roof opening
    add_roof_panel_piece("SkyCurb_L", SKY_X0 - 0.06, SKY_X0 + 0.04, SKY_Y0 - 0.06, SKY_Y1 + 0.06, 0.22, 0.32, M["dark_bronze"], bevel=0.005)
    add_roof_panel_piece("SkyCurb_R", SKY_X1 - 0.04, SKY_X1 + 0.06, SKY_Y0 - 0.06, SKY_Y1 + 0.06, 0.22, 0.32, M["dark_bronze"], bevel=0.005)
    add_roof_panel_piece("SkyCurb_T", SKY_X0 - 0.06, SKY_X1 + 0.06, SKY_Y0 - 0.06, SKY_Y0 + 0.04, 0.22, 0.32, M["dark_bronze"], bevel=0.005)
    add_roof_panel_piece("SkyCurb_B", SKY_X0 - 0.06, SKY_X1 + 0.06, SKY_Y1 - 0.04, SKY_Y1 + 0.06, 0.22, 0.32, M["dark_bronze"], bevel=0.005)

    # Skylight glass pane (shadow-transparent shader!)
    add_roof_panel_piece("Skylight_GlassPane", SKY_X0 + 0.06, SKY_X1 - 0.06, SKY_Y0 + 0.06, SKY_Y1 - 0.06, 0.10, 0.115, M["skylight_glass"], bevel=0.0)

    # Subtle glowing twilight sky card tucked FLUSH INSIDE the skylight frame (never peeking above roof!)
    sky_card = add_roof_panel_piece("Skylight_TwilightGlow", SKY_X0 + 0.06, SKY_X1 - 0.06, SKY_Y0 + 0.06, SKY_Y1 - 0.06, 0.18, 0.195, M["twilight_sky_glow"], bevel=0.0)
    sky_card.visible_shadow = False
    sky_card.visible_diffuse = False


def build_trailing_vines_and_edison_bulbs(M, col):
    rng = random.Random(707)

    # 1. Rafter Plant Shelf tucked just below the skylight sill along +Y wall (Z = 2.15, Y = 3.68..3.88, X in [0.55, 2.95])
    # Wait: let's place a slim oak plant ledge right on the upper wall eave (Z = 2.18, Y = 3.74) + small hanging planter pots near skylight top corners!
    make_box(
        "Rafter_PlantLedge",
        size=(2.48, 0.22, 0.045),
        loc=(1.78, 3.77, 2.18),
        mat=M["oak_shelf"],
        bevel=0.005,
        col=col,
    )
    # Two small terracotta pots on the eave ledge + two mounted rafter planters flanking the skylight top
    pot_positions = [
        (0.85, 3.74, 2.20, 0.085),
        (2.65, 3.74, 2.20, 0.090),
        (0.56, 2.15, roof_z_at_y(2.15) - 0.24, 0.080),
        (2.98, 2.15, roof_z_at_y(2.15) - 0.24, 0.080),
    ]
    bm_stems = bmesh.new()
    bm_leaves_d = bmesh.new()
    bm_leaves_l = bmesh.new()

    def add_heart_leaf(bm_target, pos, dir_vec, size):
        d = dir_vec.normalized()
        up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        side = d.cross(up).normalized()
        nrm = side.cross(d).normalized()
        # 5-vert diamond/heart leaf with slight cup bend
        p0 = pos
        p1 = pos + d * (size * 0.45) + side * (size * 0.42) + nrm * (size * 0.08)
        p2 = pos + d * (size * 1.15) - nrm * (size * 0.05)
        p3 = pos + d * (size * 0.45) - side * (size * 0.42) + nrm * (size * 0.08)
        vs = [bm_target.verts.new(p) for p in (p0, p1, p2, p3)]
        bm_target.faces.new(vs)

    for idx, (px, py, pz, pr) in enumerate(pot_positions):
        # Small terracotta pot + soil
        make_cyl(f"VinePot_{idx}", radius=pr * 0.78, r2=pr, depth=0.14, loc=(px, py, pz + 0.07), verts=18, mat=M["terracotta"], col=col)
        make_cyl(f"VineSoil_{idx}", radius=pr * 0.90, depth=0.02, loc=(px, py, pz + 0.13), verts=14, mat=M["soil_dark"], col=col)
        # 4-5 trailing pothos vines cascading organically downward
        n_strands = 5
        for s in range(n_strands):
            ang = rng.uniform(-math.pi * 0.85, -math.pi * 0.15) if py > 3.0 else rng.uniform(-math.pi, math.pi)
            sx = px + math.cos(ang) * pr * 0.55
            sy = py - 0.08 if py > 3.0 else py + math.sin(ang) * pr * 0.55
            sz = pz + 0.13
            length = rng.uniform(0.55, 1.25)
            segs = 11
            pts = []
            for k in range(segs):
                t = k / float(segs - 1)
                sway_x = math.sin(t * 5.2 + s * 1.9 + idx) * 0.09
                sway_y = -0.06 * math.sin(t * 2.5) if py > 3.0 else math.cos(t * 4.0 + s) * 0.07
                p = Vector((sx + sway_x + (s - 2) * 0.06 * t, sy + sway_y, sz - t * length))
                pts.append(p)
                if k >= 1:
                    for side_sign in (-1, 1):
                        if rng.random() < 0.78:
                            ldir = Vector((side_sign * 0.65 + rng.uniform(-0.2, 0.2), -0.55 + rng.uniform(-0.2, 0.2), -0.65))
                            lsize = rng.uniform(0.055, 0.095) * (1.0 - 0.25 * t)
                            bm_tgt = bm_leaves_d if rng.random() < 0.58 else bm_leaves_l
                            add_heart_leaf(bm_tgt, p, ldir, lsize)
            add_tube_to_bm(bm_stems, pts, radius=0.0055, verts=6)

    make_obj_from_bm("TrailingVines_Stems", bm_stems, mat=M["plant_stem"], col=col, smooth=True)
    make_obj_from_bm("TrailingVines_LeavesDark", bm_leaves_d, mat=M["leaf_ivy_dark"], col=col, smooth=False)
    make_obj_from_bm("TrailingVines_LeavesLight", bm_leaves_l, mat=M["leaf_ivy_light"], col=col, smooth=False)

    # 2. Warm Edison Filament String Bulbs draped across the Zone B exposed rafters!
    anchors = [
        Vector((-0.42, 1.56, 4.92)),
        Vector((0.54, 1.62, 4.86)),
        Vector((1.75, 1.58, 4.90)),
        Vector((3.00, 1.62, 4.86)),
        Vector((3.82, 1.56, 4.92)),
    ]
    bm_wire = bmesh.new()
    bulb_locs = []
    for i in range(len(anchors) - 1):
        p0, p1 = anchors[i], anchors[i + 1]
        pts = []
        steps = 16
        sag = 0.26
        for k in range(steps + 1):
            t = k / float(steps)
            p = p0.lerp(p1, t)
            p.z -= sag * 4.0 * t * (1.0 - t)
            pts.append(p)
            if k in (4, 8, 12):
                bulb_locs.append(p.copy())
        add_tube_to_bm(bm_wire, pts, radius=0.006, verts=6)
    make_obj_from_bm("EdisonString_Wire", bm_wire, mat=M["matte_black_metal"], col=col, smooth=True)

    for idx, bp in enumerate(bulb_locs):
        # Brass socket + glowing glass teardrop + bright inner filament core
        make_cyl(f"EdisonSocket_{idx}", radius=0.018, depth=0.042, loc=(bp.x, bp.y, bp.z - 0.025), verts=12, mat=M["warm_brass"], col=col)
        make_sphere(f"EdisonGlobe_{idx}", radius=0.036, loc=(bp.x, bp.y, bp.z - 0.075), scale=(0.82, 0.82, 1.25), u_segs=14, v_segs=10, mat=M["edison_glass"], col=col)
        make_cyl(f"EdisonFilament_{idx}", radius=0.005, depth=0.045, loc=(bp.x, bp.y, bp.z - 0.075), verts=8, mat=M["edison_filament"], col=col)

    return bulb_locs


def build_loft_shell(M):
    col = ensure_collection("01_Loft_Architecture")
    build_plinth_and_floor(M, col)
    build_walls_and_brick(M, col)
    build_slanted_roof_and_skylight(M, col)
    bulb_locs = build_trailing_vines_and_edison_bulbs(M, col)
    return {"bulb_locs": bulb_locs}
