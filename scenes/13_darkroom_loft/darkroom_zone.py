import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler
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
    make_textured_plane,
)

COUNTER_Z = 0.88
DIVIDER_X = -0.45


def build_divider_and_curtain(M, col):
    # Half-height timber-and-ribbed-glass divider wall at X = -0.45, Y in [0.85, 3.88], Z in [FLOOR_Z, 2.32]
    y0, y1 = 0.85, 3.88
    ym = 0.5 * (y0 + y1)
    ylen = y1 - y0

    # Lower solid dark-timber paneled wainscot (Z = FLOOR_Z .. 1.06)
    make_box(
        "Divider_LowerPanel",
        size=(0.095, ylen, 1.03),
        loc=(DIVIDER_X, ym, FLOOR_Z + 0.515),
        mat=M["dark_baseboard"],
        bevel=0.008,
        col=col,
    )
    # Recessed decorative wainscoting moldings on both faces
    for idx in range(3):
        py = y0 + 0.50 + idx * 1.00
        make_box(
            f"Divider_WainscotFrame_{idx}",
            size=(0.112, 0.82, 0.72),
            loc=(DIVIDER_X, py, FLOOR_Z + 0.52),
            mat=M["walnut_hero"],
            bevel=0.006,
            col=col,
        )

    # Timber framing posts & horizontal rails for upper ribbed glass section (Z = 1.06 .. 2.32)
    make_box("Divider_MidRail", size=(0.115, ylen + 0.04, 0.075), loc=(DIVIDER_X, ym, 1.08), mat=M["cedar_rafter"], bevel=0.006, col=col)
    make_box("Divider_TopRail", size=(0.115, ylen + 0.04, 0.085), loc=(DIVIDER_X, ym, 2.28), mat=M["cedar_rafter"], bevel=0.006, col=col)
    for idx, py in enumerate([y0 + 0.04, y0 + 1.04, y0 + 2.04, y1 - 0.04]):
        make_box(f"Divider_VertPost_{idx}", size=(0.105, 0.08, 1.24), loc=(DIVIDER_X, py, 1.68), mat=M["cedar_rafter"], bevel=0.006, col=col)

    # Vertical Fluted / Ribbed Translucent Glass (built as tight cylindrical ribs in one bmesh!)
    bm = bmesh.new()
    flute_r = 0.017
    flute_step = 0.032
    z_bot, z_top = 1.11, 2.24
    y_cur = y0 + 0.09
    while y_cur < y1 - 0.09:
        # skip near vertical mullions
        if all(abs(y_cur - mp) > 0.045 for mp in [y0 + 1.04, y0 + 2.04]):
            res = bmesh.ops.create_cone(
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=10,
                radius1=flute_r,
                radius2=flute_r,
                depth=(z_top - z_bot),
            )
            bmesh.ops.translate(bm, verts=res["verts"], vec=(DIVIDER_X, y_cur, 0.5 * (z_bot + z_top)))
        y_cur += flute_step
    make_obj_from_bm("Divider_RibbedGlass", bm, mat=M["ribbed_glass"], col=col, smooth=True)

    # Cantilevered Matte-Black Steel Curtain Rod (neatly framing the pulled-back blackout curtain without a floating floor pole!)
    make_tube("Curtain_Rod", [(DIVIDER_X, 0.06, 2.28), (DIVIDER_X, 0.90, 2.28)], radius=0.017, verts=12, mat=M["matte_black_metal"], col=col)
    make_sphere("Curtain_RodFinial", radius=0.026, loc=(DIVIDER_X, 0.05, 2.28), mat=M["warm_brass"], col=col)
    # Clean diagonal structural iron brace supporting the cantilevered rod from the front divider post
    make_tube("Curtain_RodBrace", [(DIVIDER_X, 0.85, 1.88), (DIVIDER_X, 0.22, 2.28)], radius=0.010, verts=10, mat=M["matte_black_metal"], col=col)

    # Brass curtain rings along the gathered curtain section (Y = 0.16 .. 0.82)
    for k in range(8):
        ry = 0.18 + k * 0.088
        make_cyl(f"CurtainRing_{k}", radius=0.024, depth=0.008, loc=(DIVIDER_X, ry, 2.275), rot=(math.pi * 0.5, 0, 0), verts=14, mat=M["warm_brass"], col=col)

    # Sculpted Draped Matte-Black Darkroom Blackout Curtain (gathered & tied back gracefully toward Y = 0.55..0.84)
    bm_c = bmesh.new()
    ny = 44
    nz = 24
    y_start, y_end = 0.16, 0.83
    z_top_c, z_bot_c = 2.24, FLOOR_Z + 0.02
    verts_grid = []
    for iz in range(nz):
        tz = iz / float(nz - 1)  # 0 at top, 1 at floor
        z = z_top_c + tz * (z_bot_c - z_top_c)
        # Tie-back pinch around tz = 0.58 pulling curtain slightly toward +Y (divider wall)
        pinch = math.exp(-((tz - 0.58) / 0.18) ** 2)
        row_v = []
        for iy in range(ny):
            ty = iy / float(ny - 1)  # 0 = free front edge, 1 = edge next to divider
            # Pull front edge toward y_end near the tie-back waist, flaring back out softly near floor
            y_base = y_start + ty * (y_end - y_start)
            y_pulled = y_base + (1.0 - ty) * pinch * 0.42
            # Natural vertical sinusoidal pleats
            pleat = math.sin(ty * math.pi * 11.0) * (0.042 * (1.0 - 0.45 * pinch))
            # Soft sway toward darkroom side at bottom
            sway_x = -0.025 * math.sin(tz * math.pi)
            v = bm_c.verts.new((DIVIDER_X + pleat + sway_x, y_pulled, z))
            row_v.append(v)
        verts_grid.append(row_v)

    for iz in range(nz - 1):
        for iy in range(ny - 1):
            bm_c.faces.new((
                verts_grid[iz][iy],
                verts_grid[iz][iy + 1],
                verts_grid[iz + 1][iy + 1],
                verts_grid[iz + 1][iy],
            ))
    # Give curtain real cloth thickness via solidify-like extrusion
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    res_ext = bmesh.ops.extrude_face_region(bm_c, geom=bm_c.faces[:])
    ext_verts = [g for g in res_ext["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm_c, verts=ext_verts, vec=(0.014, 0.0, 0.0))
    make_obj_from_bm("Darkroom_BlackoutCurtain", bm_c, mat=M["blackout_curtain"], col=col, smooth=True)

    # Tan leather tie-back strap cinching the blackout curtain at Z ~ 0.96
    strap_pts = [
        (DIVIDER_X - 0.06, 0.84, 0.96),
        (DIVIDER_X - 0.07, 0.56, 0.94),
        (DIVIDER_X + 0.07, 0.56, 0.94),
        (DIVIDER_X + 0.06, 0.84, 0.96),
    ]
    make_tube("Curtain_LeatherTieback", strap_pts, radius=0.015, verts=10, mat=M["tan_leather"], col=col)


def build_darkroom_counters_and_sink(M, col):
    # 1. Back Enlarger Counter along +Y wall: X in [-4.05, -0.55], Y in [3.05, 3.88], top Z = COUNTER_Z (0.88)
    # Dark charcoal lower cabinet body
    make_box("Darkroom_BackCab_Body", size=(3.46, 0.78, 0.80), loc=(-2.30, 3.48, FLOOR_Z + 0.40), mat=M["darkroom_cabinet"], bevel=0.008, col=col)
    # Butcher-block walnut countertop
    make_box("Darkroom_BackCounter_Top", size=(3.54, 0.84, 0.052), loc=(-2.30, 3.46, COUNTER_Z - 0.026), mat=M["butcher_dark"], bevel=0.008, col=col)

    # Drawer fronts & brass pulls on front face (Y = 3.09)
    for col_i, dx in enumerate([-2.65, -1.90, -1.15]):
        for row_i, dz in enumerate([0.70, 0.48, 0.24]):
            make_box(f"DarkCab_Drawer_{col_i}_{row_i}", size=(0.68, 0.025, 0.18), loc=(dx, 3.08, dz), mat=M["darkroom_cabinet"], bevel=0.004, col=col)
            make_box(f"DarkCab_Pull_{col_i}_{row_i}", size=(0.14, 0.028, 0.016), loc=(dx, 3.06, dz + 0.01), mat=M["warm_brass"], bevel=0.003, col=col)

    # 2. Left Wet Sink Counter along -X edge: X in [-4.05, -3.08], Y in [-1.10, 3.05], top Z = COUNTER_Z (0.88)
    # Open steel/timber leg frame + lower storage shelf holding chemical jugs & photo paper boxes!
    make_box("WetSink_BaseFrame", size=(0.94, 4.10, 0.045), loc=(-3.56, 0.97, FLOOR_Z + 0.18), mat=M["butcher_dark"], bevel=0.005, col=col)
    for lx in [-3.98, -3.14]:
        for ly in [-1.02, 0.35, 1.72, 2.98]:
            make_box(f"WetSink_Leg_{lx:.1f}_{ly:.1f}", size=(0.055, 0.055, COUNTER_Z - FLOOR_Z - 0.04), loc=(lx, ly, FLOOR_Z + 0.5 * (COUNTER_Z - FLOOR_Z - 0.04)), mat=M["matte_black_metal"], bevel=0.004, col=col)

    # Recessed Stainless Steel Wet Sink Basin (X in [-4.02, -3.10], Y in [-1.08, 3.02], rim Z = 0.88, basin floor Z = 0.72)
    # Build basin bottom + 4 raised walls + lip in clean bmesh boxes
    sink_cx = -3.56
    sink_cy = 0.97
    make_box("WetSink_Floor", size=(0.92, 4.10, 0.03), loc=(sink_cx, sink_cy, 0.715), mat=M["brushed_steel"], col=col)
    make_box("WetSink_Wall_Left", size=(0.045, 4.12, 0.19), loc=(-4.02, sink_cy, 0.795), mat=M["brushed_steel"], bevel=0.005, col=col)
    make_box("WetSink_Wall_Right", size=(0.045, 4.12, 0.19), loc=(-3.10, sink_cy, 0.795), mat=M["brushed_steel"], bevel=0.005, col=col)
    make_box("WetSink_Wall_Front", size=(0.96, 0.045, 0.19), loc=(sink_cx, -1.08, 0.795), mat=M["brushed_steel"], bevel=0.005, col=col)
    make_box("WetSink_Wall_Back", size=(0.96, 0.045, 0.25), loc=(sink_cx, 3.02, 0.825), mat=M["brushed_steel"], bevel=0.005, col=col)

    # Wooden duckboard slats resting inside the wet sink basin (Z = 0.73..0.75)
    for k in range(6):
        sx = -3.90 + k * 0.135
        make_box(f"Sink_Duckboard_{k}", size=(0.075, 3.88, 0.018), loc=(sx, 0.96, 0.739), mat=M["oak_shelf"], bevel=0.003, col=col)

    # Tall Brushed-Brass Gooseneck Faucet with Dual Cross Handles at (-3.88, 2.68, 0.88)
    make_cyl("Faucet_Base", radius=0.032, depth=0.04, loc=(-3.90, 2.68, 0.90), verts=16, mat=M["warm_brass"], col=col)
    goose_pts = []
    for k in range(18):
        t = k / 17.0
        if t < 0.45:
            u = t / 0.45
            goose_pts.append(Vector((-3.90, 2.68, 0.91 + u * 0.34)))
        else:
            ang = (t - 0.45) / 0.55 * math.pi
            r_arc = 0.12
            goose_pts.append(Vector((-3.90 + r_arc * (1.0 - math.cos(ang)), 2.68, 1.25 + r_arc * math.sin(ang))))
    goose_pts.append(Vector((-3.66, 2.68, 1.18)))
    make_tube("Faucet_Gooseneck", goose_pts, radius=0.013, verts=12, mat=M["warm_brass"], col=col)
    # Cross handles
    for dy in (-0.11, 0.11):
        make_cyl(f"Faucet_Valve_{dy:.2f}", radius=0.018, depth=0.05, loc=(-3.90, 2.68 + dy, 0.91), verts=12, mat=M["warm_brass"], col=col)
        make_box(f"Faucet_CrossA_{dy:.2f}", size=(0.065, 0.012, 0.012), loc=(-3.90, 2.68 + dy, 0.94), mat=M["warm_brass"], col=col)
        make_box(f"Faucet_CrossB_{dy:.2f}", size=(0.012, 0.065, 0.012), loc=(-3.90, 2.68 + dy, 0.94), mat=M["warm_brass"], col=col)

    # 3 Developing / Stop / Fix Chemical Trays sitting on the wet sink duckboard (Z = 0.748)!
    tray_specs = [
        ("Tray_Developer", 1.72, M["tray_charcoal"], M["print_bw_01"]),
        ("Tray_StopBath", 0.78, M["tray_burgundy"], M["print_bw_04"]),
        ("Tray_Fixer", -0.18, M["tray_cream"], M["print_bw_05"]),
    ]
    for tname, ty, tmat, print_mat in tray_specs:
        tz = 0.748
        # Outer rim & hollow basin walls
        make_box(tname + "_Base", size=(0.64, 0.74, 0.018), loc=(-3.55, ty, tz + 0.009), mat=tmat, bevel=0.004, col=col)
        make_box(tname + "_WL", size=(0.025, 0.76, 0.085), loc=(-3.87, ty, tz + 0.044), mat=tmat, bevel=0.006, col=col)
        make_box(tname + "_WR", size=(0.025, 0.76, 0.085), loc=(-3.23, ty, tz + 0.044), mat=tmat, bevel=0.006, col=col)
        make_box(tname + "_WF", size=(0.66, 0.025, 0.085), loc=(-3.55, ty - 0.37, tz + 0.044), mat=tmat, bevel=0.006, col=col)
        make_box(tname + "_WB", size=(0.66, 0.025, 0.085), loc=(-3.55, ty + 0.37, tz + 0.044), mat=tmat, bevel=0.006, col=col)
        # Partially submerged B&W photo print resting slightly angled inside the tray
        make_textured_plane(
            tname + "_Print",
            width=0.42,
            height=0.52,
            loc=(-3.55, ty, tz + 0.036),
            rot=(-math.pi * 0.5 + 0.04, 0.03, 0.14),
            mat=print_mat,
            col=col,
        )
        # Glossy rippled translucent liquid plane right over the print!
        make_box(tname + "_Liquid", size=(0.61, 0.71, 0.006), loc=(-3.55, ty, tz + 0.056), mat=M["tray_liquid"], col=col)
        # Print tongs resting across right rim of tray
        make_tube(
            tname + "_Tongs",
            [(-3.36, ty - 0.14, tz + 0.07), (-3.22, ty - 0.04, tz + 0.095), (-3.15, ty + 0.08, tz + 0.08)],
            radius=0.007,
            verts=8,
            mat=M["oak_shelf"],
            col=col,
        )

    # Under-sink lower shelf props: large dark chemical jugs, Paterson developing tank, photo paper boxes!
    sh_z = FLOOR_Z + 0.205
    for j_idx, jy in enumerate([-0.68, -0.36, -0.04]):
        make_box(f"ChemJug_{j_idx}", size=(0.20, 0.24, 0.34), loc=(-3.56, jy, sh_z + 0.17), mat=M["darkroom_cabinet"] if j_idx != 1 else M["amber_glass"], bevel=0.025, col=col)
        make_cyl(f"ChemJugCap_{j_idx}", radius=0.032, depth=0.04, loc=(-3.56, jy, sh_z + 0.36), verts=12, mat=M["camera_red_ring"] if j_idx == 0 else M["tray_cream"], col=col)

    # Stacked Ilford / Kodak photographic paper boxes on under-sink shelf
    for b_idx, (bz, bmat) in enumerate([(0.03, M["photo_paper_white"]), (0.09, M["tray_burgundy"]), (0.15, M["kodak_yellow"])]):
        make_box(f"PaperBox_{b_idx}", size=(0.44, 0.54, 0.055), loc=(-3.56, 0.78, sh_z + bz), rot=(0, 0, b_idx * 0.04), mat=bmat, bevel=0.004, col=col)

    # Film developing tanks (Paterson-style black cylinders with white funnel tops)
    for t_idx, ty in enumerate([1.55, 1.88]):
        make_cyl(f"DevTank_{t_idx}", radius=0.085, depth=0.22, loc=(-3.52, ty, sh_z + 0.11), verts=20, mat=M["camera_body_black"], bevel=0.006, col=col)
        make_cyl(f"DevTankLid_{t_idx}", radius=0.090, depth=0.035, loc=(-3.52, ty, sh_z + 0.23), verts=20, mat=M["camera_red_ring"] if t_idx == 0 else M["tray_cream"], col=col)


def build_vintage_enlarger_and_timer(M, col):
    # Hero Vintage Film Enlarger (放大机) on the back counter at X = -2.22, Y = 3.44, Z = COUNTER_Z (0.88)
    ex, ey, ez = -2.22, 3.44, COUNTER_Z

    # Heavy laminated oak/walnut baseboard
    make_box("Enlarger_Baseboard", size=(0.64, 0.56, 0.042), loc=(ex, ey, ez + 0.021), mat=M["oak_shelf"], bevel=0.008, col=col)
    # 4-Blade adjustable metallic Print Easel + softly glowing photographic paper sheet!
    make_box("Enlarger_EaselBase", size=(0.44, 0.36, 0.016), loc=(ex, ey - 0.04, ez + 0.050), mat=M["matte_black_metal"], bevel=0.003, col=col)
    make_box("Enlarger_GlowPaper", size=(0.36, 0.28, 0.005), loc=(ex, ey - 0.04, ez + 0.060), mat=M["enlarger_paper_glow"], col=col)
    # Easel yellow/steel blades framing paper
    for bx, by, sx, sy in [
        (ex, ey - 0.18, 0.42, 0.022),
        (ex, ey + 0.10, 0.42, 0.022),
        (ex - 0.18, ey - 0.04, 0.022, 0.32),
        (ex + 0.18, ey - 0.04, 0.022, 0.32),
    ]:
        make_box(f"EaselBlade_{bx:.2f}_{by:.2f}", size=(sx, sy, 0.008), loc=(bx, by, ez + 0.064), mat=M["warm_brass"], col=col)

    # Inclined steel elevation column rising from back of baseboard (+Y side tilted slightly toward -Y)
    col_p0 = Vector((ex, ey + 0.22, ez + 0.04))
    col_p1 = Vector((ex, ey + 0.06, ez + 1.06))
    make_box("Enlarger_ColumnMount", size=(0.14, 0.12, 0.07), loc=(ex, ey + 0.21, ez + 0.07), mat=M["anodized_slate"], bevel=0.008, col=col)
    make_tube("Enlarger_MainColumn", [col_p0, col_p1], radius=0.024, verts=16, mat=M["brushed_steel"], col=col)
    # Parallel rack-and-pinion rail + carriage block + hand crank wheel
    make_tube("Enlarger_RackRail", [col_p0 + Vector((0.036, 0, 0)), col_p1 + Vector((0.036, 0, 0))], radius=0.009, verts=10, mat=M["matte_black_metal"], col=col)
    carr_z = ez + 0.66
    make_box("Enlarger_Carriage", size=(0.13, 0.16, 0.13), loc=(ex, ey + 0.08, carr_z), mat=M["anodized_slate"], bevel=0.008, col=col)
    # Elevation crank arm & handle on right side
    make_cyl("Enlarger_CrankShaft", radius=0.010, depth=0.14, loc=(ex + 0.12, ey + 0.08, carr_z), rot=(0, math.pi * 0.5, 0), verts=12, mat=M["chrome"], col=col)
    make_cyl("Enlarger_CrankKnob", radius=0.038, depth=0.022, loc=(ex + 0.19, ey + 0.08, carr_z), rot=(0, math.pi * 0.5, 0), verts=18, mat=M["camera_body_black"], bevel=0.004, col=col)
    # Horizontal cantilever arm projecting over the easel
    make_box("Enlarger_HeadArm", size=(0.11, 0.24, 0.055), loc=(ex, ey - 0.02, carr_z + 0.04), mat=M["anodized_slate"], bevel=0.006, col=col)

    # Sculpted Vintage Lamphouse Head (domed finned condenser head!) at (ex, ey - 0.06, carr_z + 0.22)
    hx, hy = ex, ey - 0.06
    make_cyl("Enlarger_CondenserBody", radius=0.105, depth=0.18, loc=(hx, hy, carr_z + 0.16), verts=24, mat=M["anodized_slate"], bevel=0.012, col=col)
    make_sphere("Enlarger_LampDome", radius=0.106, loc=(hx, hy, carr_z + 0.25), scale=(1.0, 1.0, 0.72), u_segs=24, v_segs=14, mat=M["matte_black_metal"], col=col)
    # Cooling fins around lamphouse
    for f_i in range(4):
        make_cyl(f"Enlarger_Fin_{f_i}", radius=0.116, depth=0.009, loc=(hx, hy, carr_z + 0.12 + f_i * 0.032), verts=24, mat=M["brushed_steel"], col=col)
    # Negative carrier stage with protruding amber film strip tail
    make_box("Enlarger_NegCarrier", size=(0.22, 0.18, 0.028), loc=(hx, hy, carr_z + 0.055), mat=M["matte_black_metal"], bevel=0.004, col=col)
    make_box("Enlarger_FilmTail", size=(0.34, 0.042, 0.003), loc=(hx, hy, carr_z + 0.055), mat=M["amber_glass"], col=col)

    # Genuine Accordion-Pleated Matte-Black Bellows (6 crisp folded pleats in bmesh!)
    bm_b = bmesh.new()
    z_top_b = carr_z + 0.04
    z_bot_b = carr_z - 0.14
    n_pleats = 6
    rings = []
    for i in range(n_pleats * 2 + 1):
        t = i / float(n_pleats * 2)
        zz = z_top_b + t * (z_bot_b - z_top_b)
        base_r = 0.088 * (1.0 - t) + 0.048 * t
        r_cur = base_r + (0.016 if i % 2 == 0 else -0.012)
        ring = [
            bm_b.verts.new((hx - r_cur, hy - r_cur, zz)),
            bm_b.verts.new((hx + r_cur, hy - r_cur, zz)),
            bm_b.verts.new((hx + r_cur, hy + r_cur, zz)),
            bm_b.verts.new((hx - r_cur, hy + r_cur, zz)),
        ]
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm_b.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    make_obj_from_bm("Enlarger_AccordionBellows", bm_b, mat=M["blackout_curtain"], col=col, smooth=False)

    # Lens Stage + Knurled Enlarging Lens + Ruby Swing-Away Filter Cap
    make_box("Enlarger_LensBoard", size=(0.11, 0.11, 0.022), loc=(hx, hy, z_bot_b - 0.01), mat=M["anodized_slate"], bevel=0.004, col=col)
    make_cyl("Enlarger_LensBarrel", radius=0.032, depth=0.068, loc=(hx, hy, z_bot_b - 0.052), verts=20, mat=M["camera_body_black"], bevel=0.004, col=col)
    make_cyl("Enlarger_LensRing", radius=0.034, depth=0.012, loc=(hx, hy, z_bot_b - 0.045), verts=20, mat=M["chrome"], col=col)
    make_cyl("Enlarger_LensGlass", radius=0.024, depth=0.008, loc=(hx, hy, z_bot_b - 0.086), verts=18, mat=M["lens_glass"], col=col)
    # Ruby-red swing-away safe filter beside lens
    make_tube("Enlarger_RedFilterArm", [(hx + 0.04, hy, z_bot_b - 0.03), (hx + 0.075, hy - 0.035, z_bot_b - 0.09)], radius=0.004, verts=8, mat=M["chrome"], col=col)
    make_cyl("Enlarger_RedFilterGlass", radius=0.028, depth=0.006, loc=(hx + 0.075, hy - 0.035, z_bot_b - 0.092), verts=16, mat=M["ruby_safelight_glow"], col=col)

    # GraLab 300 Darkroom Timer Clock beside enlarger at (-1.34, 3.44, COUNTER_Z)
    tx, ty, tz = -1.34, 3.46, COUNTER_Z
    make_box("DarkroomTimer_Body", size=(0.24, 0.12, 0.24), loc=(tx, ty, tz + 0.12), rot=(0, 0, -0.18), mat=M["anodized_slate"], bevel=0.012, col=col)
    # Crisp luminous PIL timer dial face on front (-Y rotated by -0.18)
    face_off = Vector((0.0, -0.062, 0.0))
    face_off.rotate(Euler((0, 0, -0.18), 'XYZ'))
    make_textured_plane(
        "DarkroomTimer_Face",
        width=0.215,
        height=0.215,
        loc=(tx + face_off.x, ty + face_off.y, tz + 0.12),
        rot=(0, 0, -0.18),
        mat=M["darkroom_timer"],
        col=col,
    )

    # Grain focuser & film canisters on enlarger counter (-3.10, 3.35)
    make_box("GrainFocuser_Base", size=(0.10, 0.12, 0.016), loc=(-2.88, 3.32, COUNTER_Z + 0.008), rot=(0, 0, 0.3), mat=M["matte_black_metal"], bevel=0.003, col=col)
    make_cyl("GrainFocuser_Tube", radius=0.016, depth=0.16, loc=(-2.88, 3.32, COUNTER_Z + 0.09), rot=(0.35, 0, 0.3), verts=14, mat=M["matte_black_metal"], col=col)
    # Scattered 35mm film canisters on counter
    for idx, (cx, cy, cmat) in enumerate([
        (-1.68, 3.22, M["kodak_yellow"]),
        (-1.58, 3.16, M["fuji_green"]),
        (-1.62, 3.28, M["camera_silver"]),
        (-2.72, 3.18, M["kodak_yellow"]),
    ]):
        make_cyl(f"CounterFilmCan_{idx}", radius=0.018, depth=0.055, loc=(cx, cy, COUNTER_Z + 0.0275), verts=16, mat=cmat, col=col)
        make_cyl(f"CounterFilmCap_{idx}", radius=0.019, depth=0.010, loc=(cx, cy, COUNTER_Z + 0.056), verts=16, mat=M["camera_body_black"], col=col)


def build_chemical_shelves_and_safelights(M, col):
    # Two rustic oak chemical shelves on +Y wall inside Zone A (Z = 1.48 and Z = 1.92)
    shelf_zs = [1.46, 1.90]
    for s_idx, sz in enumerate(shelf_zs):
        make_box(f"Darkroom_ChemShelf_{s_idx}", size=(2.90, 0.24, 0.036), loc=(-2.22, 3.76, sz), mat=M["oak_shelf"], bevel=0.005, col=col)
        for bx in [-3.40, -2.22, -1.04]:
            make_box(f"ChemShelf_Brk_{s_idx}_{bx:.1f}", size=(0.03, 0.18, 0.14), loc=(bx, 3.79, sz - 0.085), mat=M["matte_black_metal"], col=col)

    # Amber Glass Reagent Bottles on Lower Shelf (Z = 1.478) with PIL vintage chemical labels!
    bottles = [
        (-3.45, 0.055, 0.26, M["label_dev"]),
        (-3.26, 0.055, 0.26, M["label_stop"]),
        (-3.07, 0.055, 0.26, M["label_fix"]),
        (-2.86, 0.048, 0.22, M["label_dev"]),
        (-1.55, 0.052, 0.25, M["label_fix"]),
        (-1.36, 0.048, 0.21, M["label_stop"]),
        (-1.18, 0.042, 0.18, M["label_dev"]),
    ]
    z_bot1 = 1.478
    for idx, (bx, br, bh, lbl_mat) in enumerate(bottles):
        by = 3.74
        make_cyl(f"AmberBottle_Body_{idx}", radius=br, depth=bh * 0.72, loc=(bx, by, z_bot1 + bh * 0.36), verts=20, mat=M["amber_glass"], bevel=0.008, col=col)
        make_cyl(f"AmberBottle_Shoulder_{idx}", radius=br, r2=br * 0.38, depth=bh * 0.18, loc=(bx, by, z_bot1 + bh * 0.80), verts=20, mat=M["amber_glass"], col=col)
        make_cyl(f"AmberBottle_Cap_{idx}", radius=br * 0.42, depth=bh * 0.12, loc=(bx, by, z_bot1 + bh * 0.94), verts=16, mat=M["camera_body_black"], col=col)
        # Crisp curved/front chemical label facing -Y
        make_textured_plane(
            f"AmberBottle_Label_{idx}",
            width=br * 1.45,
            height=bh * 0.38,
            loc=(bx, by - br - 0.002, z_bot1 + bh * 0.38),
            rot=(0, 0, 0),
            mat=lbl_mat,
            col=col,
        )

    # 3 Graduated Glass Measuring Cylinders + Film Canisters on Upper Shelf (Z = 1.918)
    z_bot2 = 1.918
    for idx, (gx, gr, gh) in enumerate([(-3.35, 0.036, 0.28), (-3.18, 0.028, 0.22), (-3.04, 0.022, 0.17)]):
        make_cyl(f"GradCyl_Base_{idx}", radius=gr * 1.45, depth=0.012, loc=(gx, 3.74, z_bot2 + 0.006), verts=16, mat=M["cabinet_glass"], col=col)
        make_cyl(f"GradCyl_Tube_{idx}", radius=gr, depth=gh, loc=(gx, 3.74, z_bot2 + gh * 0.5 + 0.01), verts=18, mat=M["cabinet_glass"], col=col)
        # Inner liquid column
        make_cyl(f"GradCyl_Liq_{idx}", radius=gr * 0.82, depth=gh * 0.55, loc=(gx, 3.74, z_bot2 + gh * 0.28 + 0.01), verts=16, mat=M["amber_glass"], col=col)

    # Stack of Vintage Film Boxes & Canisters on Upper Right of Darkroom Shelf
    for idx, (fx, cmat) in enumerate([
        (-1.45, M["kodak_yellow"]),
        (-1.35, M["kodak_yellow"]),
        (-1.25, M["fuji_green"]),
        (-1.15, M["camera_silver"]),
        (-1.05, M["tray_burgundy"]),
        (-0.95, M["kodak_yellow"]),
    ]):
        make_box(f"ShelfFilmBox_{idx}", size=(0.068, 0.068, 0.105), loc=(fx, 3.75, z_bot2 + 0.0525), mat=cmat, bevel=0.004, col=col)

    # ============================================================
    # GLOWING RUBY-RED SAFELIGHTS (安全红灯)
    # ============================================================
    # 1. Hero Hanging Beehive/Bullet Ruby Safelight suspended from Loft_TieBeam_Darkroom at (-2.20, 1.55, 2.74)
    sx, sy, sz = -2.20, 1.55, 2.74
    make_tube("Safelight_Cord", [(sx, sy, 3.30), (sx, sy, sz + 0.18)], radius=0.008, verts=8, mat=M["matte_black_metal"], col=col)
    make_cyl("Safelight_HoodTop", radius=0.065, r2=0.145, depth=0.16, loc=(sx, sy, sz + 0.10), verts=24, mat=M["matte_black_metal"], bevel=0.006, col=col)
    make_cyl("Safelight_BrassRim", radius=0.148, depth=0.022, loc=(sx, sy, sz + 0.015), verts=24, mat=M["warm_brass"], col=col)
    make_sphere("Safelight_RubyDome", radius=0.128, loc=(sx, sy, sz - 0.02), scale=(1.0, 1.0, 1.15), u_segs=24, v_segs=16, mat=M["ruby_safelight_glow"], col=col)

    # 2. Secondary Wall-Mounted Rectangular Ruby Safelight Box on +Y wall above enlarger (-2.22, 3.83, 2.08)
    make_box("WallSafelight_Case", size=(0.34, 0.12, 0.20), loc=(-2.22, 3.84, 2.08), mat=M["matte_black_metal"], bevel=0.010, col=col)
    make_box("WallSafelight_RubyPanel", size=(0.28, 0.02, 0.14), loc=(-2.22, 3.775, 2.08), mat=M["ruby_safelight_glow"], bevel=0.004, col=col)


def build_clotheslines_and_hanging_prints(M, col):
    # 2 Diagonal Overhead Clotheslines holding 9 freshly printed B&W/sepia photos + 2 translucent 35mm film negative strips!
    lines = [
        # Line 1 (Rear higher): hangs 5 B&W & sepia prints
        {
            "p0": Vector((-4.00, 2.50, 2.26)),
            "p1": Vector((-0.52, 2.86, 2.24)),
            "sag": 0.12,
            "items": [
                (0.16, "print", M["print_bw_01"], 0.26, 0.33, 0.05),
                (0.33, "print", M["print_bw_02"], 0.26, 0.33, -0.04),
                (0.50, "print", M["print_bw_03"], 0.26, 0.33, 0.03),
                (0.67, "print", M["print_bw_04"], 0.26, 0.33, -0.05),
                (0.84, "print", M["print_bw_05"], 0.26, 0.33, 0.04),
            ],
        },
        # Line 2 (Front lower): hangs 4 prints + 2 translucent 35mm film negative strips (framing enlarger cleanly!)
        {
            "p0": Vector((-3.88, 0.18, 2.12)),
            "p1": Vector((-0.52, 1.38, 2.18)),
            "sag": 0.14,
            "items": [
                (0.14, "print", M["print_bw_06"], 0.30, 0.25, -0.04),
                (0.32, "film", M["film_strip"], 0.14, 0.58, 0.02),
                (0.46, "print", M["print_bw_02"], 0.24, 0.31, 0.04),
                (0.75, "film", M["film_strip"], 0.14, 0.58, -0.03),
                (0.89, "print", M["print_bw_03"], 0.24, 0.31, 0.03),
            ],
        },
    ]

    for l_idx, spec in enumerate(lines):
        p0, p1, sag = spec["p0"], spec["p1"], spec["sag"]
        line_vec = p1 - p0
        yaw = math.atan2(line_vec.y, line_vec.x)

        # Build natural catenary string
        pts = []
        steps = 20
        for k in range(steps + 1):
            t = k / float(steps)
            p = p0.lerp(p1, t)
            p.z -= sag * 4.0 * t * (1.0 - t)
            pts.append(p)
        make_tube(f"Darkroom_Clothesline_{l_idx}", pts, radius=0.0045, verts=8, mat=M["book_cream"], col=col)

        # Hanging items + tiny wooden clothespins!
        for i_idx, (t, kind, mat_item, w, h, sway) in enumerate(spec["items"]):
            p = p0.lerp(p1, t)
            p.z -= sag * 4.0 * t * (1.0 - t)

            # Wooden clothespins gripping top of print/film
            pin_offsets = [-w * 0.32, w * 0.32] if kind == "print" else [0.0]
            dir_u = Vector((math.cos(yaw), math.sin(yaw), 0.0))
            for po_i, po in enumerate(pin_offsets):
                pp = p + dir_u * po
                make_box(
                    f"Clothespin_{l_idx}_{i_idx}_{po_i}",
                    size=(0.016, 0.022, 0.068),
                    loc=(pp.x, pp.y, pp.z + 0.006),
                    rot=(0.08, 0.0, yaw),
                    mat=M["oak_shelf"],
                    bevel=0.002,
                    col=col,
                )

            # Hanging photo print or translucent film strip
            center = Vector((p.x, p.y, p.z - h * 0.5 - 0.012))
            if kind == "print":
                make_textured_plane(
                    f"HangingPrint_{l_idx}_{i_idx}",
                    width=w,
                    height=h,
                    loc=center,
                    rot=(sway, 0.0, yaw),
                    mat=mat_item,
                    double_sided_thickness=0.004,
                    back_mat=M["photo_paper_white"],
                    col=col,
                )
            else:
                make_textured_plane(
                    f"HangingFilmStrip_{l_idx}_{i_idx}",
                    width=w,
                    height=h,
                    loc=center,
                    rot=(sway, 0.0, yaw),
                    mat=mat_item,
                    col=col,
                )
                # Metal film weight clip at bottom of strip
                make_box(
                    f"FilmWeightClip_{l_idx}_{i_idx}",
                    size=(w * 0.95, 0.018, 0.028),
                    loc=(p.x, p.y, p.z - h - 0.02),
                    rot=(0, 0, yaw),
                    mat=M["brushed_steel"],
                    bevel=0.003,
                    col=col,
                )


def build_darkroom_foreground_props(M, col):
    # 1. Round Wooden Darkroom Stool at (-1.88, 1.85, FLOOR_Z)
    sx, sy = -1.88, 1.85
    seat_h = 0.56
    make_cyl("DarkroomStool_Seat", radius=0.185, depth=0.042, loc=(sx, sy, FLOOR_Z + seat_h), verts=24, mat=M["oak_shelf"], bevel=0.010, col=col)
    for k in range(4):
        ang = k * math.pi * 0.5 + 0.35
        p_top = Vector((sx + math.cos(ang) * 0.11, sy + math.sin(ang) * 0.11, FLOOR_Z + seat_h - 0.02))
        p_bot = Vector((sx + math.cos(ang) * 0.19, sy + math.sin(ang) * 0.19, FLOOR_Z))
        make_tube(f"DarkroomStool_Leg_{k}", [p_top, p_bot], radius=0.018, verts=10, mat=M["walnut_hero"], col=col)
    # Footrest ring
    ring_pts = [Vector((sx + math.cos(a) * 0.165, sy + math.sin(a) * 0.165, FLOOR_Z + 0.20)) for a in [i * 2 * math.pi / 20 for i in range(20)]]
    make_tube("DarkroomStool_Ring", ring_pts, radius=0.010, verts=8, mat=M["matte_black_metal"], closed=True, col=col)

    # 2. Anti-Fatigue Rubber Mat on floor in front of wet sink (-2.64, 0.72, FLOOR_Z)
    make_box("Darkroom_RubberMat", size=(0.58, 2.15, 0.014), loc=(-2.64, 0.72, FLOOR_Z + 0.007), mat=M["rubber_mat"], bevel=0.005, col=col)

    # 3. Vintage Wooden Photo Crate + Rolled Paper Tubes in front-left foreground (-3.25, -2.35, FLOOR_Z)
    cx, cy = -3.25, -2.35
    cw, cd, ch = 0.62, 0.44, 0.34
    # Slatted wooden crate (bottom + 4 corner posts + side slats)
    make_box("PhotoCrate_Bot", size=(cw, cd, 0.02), loc=(cx, cy, FLOOR_Z + 0.01), rot=(0, 0, 0.22), mat=M["crate_wood"], col=col)
    rot_e = Euler((0, 0, 0.22), 'XYZ')
    for dz in [0.07, 0.17, 0.27]:
        for side_y in (-cd * 0.48, cd * 0.48):
            off = Vector((0, side_y, dz))
            off.rotate(rot_e)
            make_box(f"CrateSlatFB_{dz:.2f}_{side_y:.2f}", size=(cw, 0.018, 0.072), loc=(cx + off.x, cy + off.y, FLOOR_Z + off.z), rot=(0, 0, 0.22), mat=M["crate_wood"], bevel=0.003, col=col)
        for side_x in (-cw * 0.48, cw * 0.48):
            off = Vector((side_x, 0, dz))
            off.rotate(rot_e)
            make_box(f"CrateSlatLR_{dz:.2f}_{side_x:.2f}", size=(0.018, cd, 0.072), loc=(cx + off.x, cy + off.y, FLOOR_Z + off.z), rot=(0, 0, 0.22), mat=M["crate_wood"], bevel=0.003, col=col)
    # Rolled photo print tubes & vintage photo albums sticking out of the crate
    for t_i, (ox, oy, rx, ry, tmat) in enumerate([
        (-0.16, 0.04, 0.12, -0.18, M["photo_paper_white"]),
        (-0.08, -0.05, -0.15, -0.10, M["book_cream"]),
        (-0.18, -0.07, 0.08, 0.14, M["photo_paper_white"]),
    ]):
        make_cyl(f"PrintTube_{t_i}", radius=0.036, depth=0.58, loc=(cx + ox, cy + oy, FLOOR_Z + 0.30), rot=(rx, ry, 0), verts=16, mat=tmat, col=col)
    for b_i, (ox, bmat) in enumerate([(0.06, M["book_rust"]), (0.13, M["book_navy"]), (0.20, M["book_ochre"])]):
        make_box(f"CrateAlbum_{b_i}", size=(0.048, 0.30, 0.36), loc=(cx + ox, cy + 0.02, FLOOR_Z + 0.21), rot=(0, -0.08, 0.22), mat=bmat, bevel=0.004, col=col)


def build_darkroom_zone(M):
    col = ensure_collection("02_Darkroom_ZoneA")
    build_divider_and_curtain(M, col)
    build_darkroom_counters_and_sink(M, col)
    build_vintage_enlarger_and_timer(M, col)
    build_chemical_shelves_and_safelights(M, col)
    build_clotheslines_and_hanging_prints(M, col)
    build_darkroom_foreground_props(M, col)
    return {
        "safelight_pos": (-2.20, 1.55, 2.66),
        "wall_safelight_pos": (-2.22, 3.72, 2.08),
    }
