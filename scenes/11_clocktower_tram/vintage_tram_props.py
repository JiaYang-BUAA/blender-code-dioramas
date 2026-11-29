"""Hero #3: Forest-Green Heritage Streetcar Tram, Overhead Wires, Gas Lamps & Cafe Terrace Props."""

import math
import random
import bmesh
import bpy
from mathutils import Vector, Matrix

from cobble_base import (
    ARC_CX, ARC_CY, TRACK_R, GAUGE_HALF, RAIL_TOP_Z, SIDEWALK_Z,
    make_mesh_obj, add_box, add_beveled_box, sample_track_curve, extrude_profile_along_path
)
from clocktower_bakery import add_cylinder, add_uv_quad, _add_arch_ring


def _add_tube_between(bm, p0, p1, r0, r1=None, segs=8):
    r1 = r0 if r1 is None else r1
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    if dv.length < 1e-4:
        return
    mid = (v0 + v1) * 0.5
    rot_q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r0, radius2=r1, depth=dv.length,
                          matrix=Matrix.Translation(mid) @ rot_q)


def _add_catenary_wire(bm, p0, p1, sag=0.18, radius=0.008, segs=16):
    """Return list of points along sagging catenary and add slender wire mesh."""
    v0, v1 = Vector(p0), Vector(p1)
    pts = []
    for i in range(segs + 1):
        t = i / segs
        p = v0.lerp(v1, t)
        p.z -= sag * 4.0 * t * (1.0 - t)
        pts.append(p)
    for i in range(segs):
        _add_tube_between(bm, pts[i], pts[i + 1], radius, radius, segs=6)
    return pts


def build_heritage_tram(mats, parent_col):
    """Forest-Green & Brass Heritage Lisbon/Prague Single-Truck Streetcar on recessed twin rails."""
    col = bpy.data.collections.new("04_Heritage_Tram")
    parent_col.children.link(col)

    tx = ARC_CX - TRACK_R   # -3.40 (dead-on track centerline!)
    ty = 0.55               # Front axle at Y = -0.35, Rear axle at Y = +1.45 (both cleanly on straight track!)
    w = 1.80
    hw = w * 0.5            # 0.90m (clears sidewalk curb X = -1.80 by 0.70m!)
    body_l = 4.24
    hl = body_l * 0.5       # 2.12m -> Y in [-1.57, +2.67]

    bm_green = bmesh.new()
    bm_cream = bmesh.new()
    bm_mahog = bmesh.new()
    bm_oak = bmesh.new()
    bm_brass = bmesh.new()
    bm_iron = bmesh.new()
    bm_steel = bmesh.new()
    bm_roof = bmesh.new()
    bm_glass = bmesh.new()
    bm_clere = bmesh.new()
    bm_glow = bmesh.new()
    bm_head = bmesh.new()

    # 1. Precision 4-Wheel Brill-21E Heritage Bogie Truck (Wheels FLUSH on Z = RAIL_TOP_Z = 0.016!)
    wheel_r = 0.295
    axle_z = RAIL_TOP_Z + wheel_r   # 0.311 -> wheel tread sits EXACTLY at Z = 0.016!
    for ay in (ty - 0.88, ty + 0.88):
        # Steel solid axle
        add_cylinder(bm_iron, (tx, ay, axle_z), 0.048, GAUGE_HALF * 2 + 0.14, segs=12, rot_y=math.pi / 2)
        for sx in (-1, 1):
            wx = tx + sx * GAUGE_HALF
            # Flanged cast-steel wheel tread + inner flange
            add_cylinder(bm_steel, (wx, ay, axle_z), wheel_r, 0.068, segs=28, rot_y=math.pi / 2)
            # Inner flange sitting inside the rail groove
            add_cylinder(bm_steel, (wx - sx * 0.036, ay, axle_z), wheel_r + 0.022, 0.016, segs=28, rot_y=math.pi / 2)
            # Spoked dark hub center
            add_cylinder(bm_iron, (wx + sx * 0.025, ay, axle_z), wheel_r * 0.68, 0.045, segs=16, rot_y=math.pi / 2)
            # Axlebox journal outside wheel
            add_beveled_box(bm_iron, (wx + sx * 0.09, ay, axle_z), (0.09, 0.16, 0.16), bevel=0.012)

    # Bogie side frames, longitudinal tie beams & coil springs
    for sx in (-1, 1):
        fx = tx + sx * (GAUGE_HALF + 0.11)
        add_box(bm_iron, (fx, ty, axle_z + 0.16), (0.065, 2.38, 0.09))
        add_box(bm_iron, (fx, ty, axle_z - 0.06), (0.055, 1.90, 0.055))
        for sy in (-0.52, 0.0, 0.52):
            add_cylinder(bm_iron, (fx, ty + sy, axle_z + 0.07), 0.058, 0.18, segs=12)

    # Main floor chassis deck (Z = 0.56 .. 0.64)
    add_box(bm_iron, (tx, ty, 0.59), (w - 0.10, body_l - 0.12, 0.08))
    add_box(bm_oak, (tx, ty, 0.64), (w - 0.16, body_l - 0.24, 0.05))

    # Front (-Y) and Rear (+Y) Vintage Slatted Cowcatcher Fenders & Brass Warning Bell
    for sy in (-1, 1):
        fy = ty + sy * (hl + 0.20)
        # Cast-iron curved bumper bar
        add_beveled_box(bm_iron, (tx, ty + sy * (hl + 0.14), 0.64), (w * 0.78, 0.10, 0.10), bevel=0.02)
        # Sloped oak-slat safety cowcatcher cradle hovering 0.14m above cobbles
        add_box(bm_iron, (tx, fy + sy * 0.14, 0.22), (w * 0.72, 0.42, 0.04))
        for k in range(-4, 5):
            add_box(bm_oak, (tx + k * 0.14, fy + sy * 0.15, 0.25), (0.055, 0.38, 0.025))
            # Vertical fender ribs
            add_box(bm_iron, (tx + k * 0.14, fy - sy * 0.02, 0.41), (0.025, 0.03, 0.34))
        # Brass bumper trim + front brass gong bell
        add_beveled_box(bm_brass, (tx, ty + sy * (hl + 0.19), 0.64), (w * 0.70, 0.04, 0.045), bevel=0.01)
    # Gleaming brass foot-gong bell underneath front vestibule
    add_cylinder(bm_brass, (tx + 0.26, ty - hl - 0.02, 0.48), 0.11, 0.06, segs=16, r_top=0.05)

    # Sidewalk (+X) Recessed Boarding Footsteps at Front & Rear Vestibules
    for sy in (-1, 1):
        step_y = ty + sy * (hl - 0.46)
        add_box(bm_iron, (tx + hw - 0.02, step_y, 0.36), (0.20, 0.68, 0.035))
        add_box(bm_oak, (tx + hw - 0.02, step_y, 0.385), (0.18, 0.64, 0.02))

    # 2. Iconic Sculpted Forest-Green & Cream Lower Body with Rounded Bow-Ends (Z = 0.64 .. 1.62)
    def add_curved_end_shell(bm, z_bot, z_top, r_x, y_base, sy, bow_depth, thick=0.075, segs=12):
        """Extruded curved bow-front/rear vestibule dashboard wall."""
        pts_out, pts_in = [], []
        for i in range(segs + 1):
            ang = math.pi * (i / segs)  # 0 (+X) -> pi (-X)
            px = tx + math.cos(ang) * r_x
            py = y_base + sy * math.sin(ang) * bow_depth
            # Outward radial approx
            nx = math.cos(ang)
            ny = sy * math.sin(ang)
            nl = math.hypot(nx, ny)
            nx, ny = nx / nl, ny / nl
            pts_out.append((px, py))
            pts_in.append((px - nx * thick, py - ny * thick))
        for i in range(segs):
            ox0, oy0 = pts_out[i]
            ox1, oy1 = pts_out[i + 1]
            ix0, iy0 = pts_in[i]
            ix1, iy1 = pts_in[i + 1]
            v00 = bm.verts.new((ox0, oy0, z_bot))
            v10 = bm.verts.new((ox1, oy1, z_bot))
            v11 = bm.verts.new((ox1, oy1, z_top))
            v01 = bm.verts.new((ox0, oy0, z_top))
            w00 = bm.verts.new((ix0, iy0, z_bot))
            w10 = bm.verts.new((ix1, iy1, z_bot))
            w11 = bm.verts.new((ix1, iy1, z_top))
            w01 = bm.verts.new((ix0, iy0, z_top))
            if sy < 0:
                bm.faces.new([v10, v00, v01, v11])
                bm.faces.new([w00, w10, w11, w01])
                bm.faces.new([v01, w01, w11, v11])
                bm.faces.new([w00, v00, v10, w10])
            else:
                bm.faces.new([v00, v10, v11, v01])
                bm.faces.new([w10, w00, w01, w11])
                bm.faces.new([w01, v01, v11, w11])
                bm.faces.new([v00, w00, w10, v10])

    # Straight side lower panels (leave open boarding doorways at +X front/rear ends!)
    saloon_l = 2.76   # Central passenger saloon Y in [ty-1.38, ty+1.38]
    # Left (-X) full closed lower wall (Y in [ty-1.76, ty+1.76])
    add_beveled_box(bm_green, (tx - hw + 0.04, ty, 1.02), (0.08, 3.52, 0.76), bevel=0.01)
    add_beveled_box(bm_cream, (tx - hw + 0.04, ty, 1.50), (0.085, 3.54, 0.22), bevel=0.008)
    add_box(bm_brass, (tx - hw - 0.006, ty, 1.38), (0.022, 3.56, 0.032))
    add_box(bm_brass, (tx - hw - 0.006, ty, 1.61), (0.022, 3.56, 0.028))

    # Right (+X, sidewalk side) central saloon lower panel + boarding entry gap
    add_beveled_box(bm_green, (tx + hw - 0.04, ty, 1.02), (0.08, saloon_l, 0.76), bevel=0.01)
    add_beveled_box(bm_cream, (tx + hw - 0.04, ty, 1.50), (0.085, saloon_l + 0.02, 0.22), bevel=0.008)
    add_box(bm_brass, (tx + hw + 0.006, ty, 1.38), (0.022, saloon_l + 0.04, 0.032))
    add_box(bm_brass, (tx + hw + 0.006, ty, 1.61), (0.022, saloon_l + 0.04, 0.028))

    # Curved rounded bow-front (-Y) and bow-rear (+Y) aprons (Z = 0.64 .. 1.62)
    for sy in (-1, 1):
        y_bow = ty + sy * 1.76
        add_curved_end_shell(bm_green, 0.64, 1.39, hw, y_bow, sy, bow_depth=0.38, thick=0.075)
        add_curved_end_shell(bm_cream, 1.39, 1.62, hw + 0.005, y_bow, sy, bow_depth=0.385, thick=0.075)
        # Raised brass pinstripe bands wrapping curved nose
        add_curved_end_shell(bm_brass, 1.37, 1.405, hw + 0.014, y_bow, sy, bow_depth=0.395, thick=0.025)
        add_curved_end_shell(bm_brass, 1.595, 1.625, hw + 0.014, y_bow, sy, bow_depth=0.395, thick=0.025)

    # 3. Arched Mahogany Side Windows, Vestibule Pillars & Crystal-Clear Glass (Z = 1.62 .. 2.74)
    # 5 arched passenger windows along central saloon on BOTH sides!
    n_win = 5
    win_pitch = saloon_l / n_win   # 0.552m
    for sx in (-1, 1):
        wx = tx + sx * (hw - 0.04)
        # Upper letterboard fascia above windows (Z = 2.48 .. 2.74)
        add_box(bm_green, (wx, ty, 2.61), (0.08, 3.54, 0.26))
        add_box(bm_brass, (wx + sx * 0.045, ty, 2.49), (0.02, 3.56, 0.025))
        add_box(bm_brass, (wx + sx * 0.045, ty, 2.73), (0.02, 3.56, 0.025))
        # Mahogany window mullions + arched mahogany top eyebrows
        for i in range(n_win + 1):
            py_m = ty - saloon_l * 0.5 + i * win_pitch
            add_box(bm_mahog, (wx, py_m, 2.06), (0.085, 0.075, 0.88))
        for i in range(n_win):
            wy = ty - saloon_l * 0.5 + (i + 0.5) * win_pitch
            # Arched window header molding
            _add_arch_ring(bm_mahog, (wx + sx * 0.02, wy, 2.26), (sx, 0, 0), 0.21, 0.26, 0.08, segs=12)
            # Clear glass window pane
            add_box(bm_glass, (wx, wy, 2.04), (0.012, win_pitch - 0.075, 0.82))
            # Iconic double brass exterior window guard rails
            for gz in (1.72, 1.84):
                add_cylinder(bm_brass, (wx + sx * 0.05, wy, gz), 0.008, win_pitch - 0.05, segs=6, rot_x=math.pi / 2)
        # Boarding vestibule vertical brass grab poles & mahogany door stiles
        for sy in (-1, 1):
            add_box(bm_mahog, (wx, ty + sy * 1.76, 2.06), (0.085, 0.085, 0.88))
            if sx > 0:
                add_cylinder(bm_brass, (tx + hw - 0.02, ty + sy * 1.40, 1.48), 0.015, 1.56, segs=8)
                add_cylinder(bm_brass, (tx + hw - 0.02, ty + sy * 1.75, 1.48), 0.015, 1.56, segs=8)

    # Front & Rear Curved Vestibule Upper Windows & Mahogany Mullions (Z = 1.62 .. 2.74)
    for sy in (-1, 1):
        y_bow = ty + sy * 1.76
        add_curved_end_shell(bm_green, 2.48, 2.74, hw, y_bow, sy, bow_depth=0.38, thick=0.075)
        # 4 mahogany vestibule window pillars around curved front/rear
        for ang_deg in (28, 68, 112, 152):
            ang = math.radians(ang_deg)
            px = tx + math.cos(ang) * (hw - 0.02)
            py_p = y_bow + sy * math.sin(ang) * 0.36
            add_box(bm_mahog, (px, py_p, 2.06), (0.065, 0.065, 0.88))
        # Curved clear front glass
        add_curved_end_shell(bm_glass, 1.64, 2.47, hw - 0.03, y_bow, sy, bow_depth=0.34, thick=0.012, segs=10)

    # 4. Warm Illuminated Mahogany & Oak Interior (visible through every clear arched window!)
    # Longitudinal varnished oak passenger benches along both sides
    for sx in (-1, 1):
        add_box(bm_oak, (tx + sx * 0.62, ty, 1.06), (0.34, 2.55, 0.06))
        add_box(bm_oak, (tx + sx * 0.76, ty, 1.32), (0.05, 2.55, 0.44))
        for ly in (-1.0, 0.0, 1.0):
            add_box(bm_iron, (tx + sx * 0.56, ty + ly, 0.85), (0.04, 0.04, 0.40))
    # Interior central brass vertical stanchions & overhead hand-rails
    for ly in (-0.90, 0.0, 0.90):
        add_cylinder(bm_brass, (tx - 0.34, ty + ly, 1.68), 0.016, 2.06, segs=8)
        add_cylinder(bm_brass, (tx + 0.34, ty + ly, 1.68), 0.016, 2.06, segs=8)
    for sx in (-0.34, 0.34):
        add_cylinder(bm_brass, (tx + sx, ty, 2.46), 0.014, 2.65, segs=8, rot_x=math.pi / 2)
    # Vintage Brass Motorman Controller Stand & Spoked Handbrake Wheel in Front Vestibule (-Y)!
    add_cylinder(bm_iron, (tx - 0.16, ty - 1.72, 1.18), 0.13, 0.96, segs=12)
    add_cylinder(bm_brass, (tx - 0.16, ty - 1.72, 1.68), 0.14, 0.05, segs=14)
    add_box(bm_brass, (tx - 0.06, ty - 1.72, 1.73), (0.22, 0.035, 0.025))
    add_cylinder(bm_brass, (tx + 0.24, ty - 1.78, 1.24), 0.022, 1.08, segs=8)
    add_cylinder(bm_brass, (tx + 0.24, ty - 1.78, 1.76), 0.15, 0.03, segs=14)
    # 3 Warm Glowing Opal-Glass Interior Ceiling Lamps
    for ly in (-0.95, 0.0, 0.95):
        bmesh.ops.create_icosphere(bm_glow, subdivisions=2, radius=0.11,
                                   matrix=Matrix.Translation((tx, ty + ly, 2.74)))

    # 5. Glowing Single Front Brass Headlamp (`(-3.40, -1.60, 1.16)`) — bright glowing lens cleanly proud of bezel!
    hl_y = ty - hl - 0.04
    add_cylinder(bm_brass, (tx, hl_y, 1.16), 0.178, 0.16, segs=24, rot_x=math.pi / 2, r_top=0.13)
    # Convex glowing golden headlamp glass lens seated flush at front mouth of brass bezel
    bmesh.ops.create_icosphere(bm_head, subdivisions=3, radius=0.145,
                               matrix=Matrix.Translation((tx, hl_y - 0.075, 1.16)) @ Matrix.Diagonal((1.0, 0.35, 1.0, 1.0)))
    # Brass rim visor hood over headlamp
    _add_arch_ring(bm_brass, (tx, hl_y - 0.10, 1.16), (0, -1, 0), 0.148, 0.184, 0.10, segs=18, start_ang=0.0, end_ang=math.pi)

    # 6. Illuminated Front Route Sign Box (`LINE 09 · CLOCKTOWER SQ.`) & Enameled Side Route Plates!
    for sy, s_name, norm in [(-1, "Tram_Route_Front", (0, -1, 0)), (1, "Tram_Route_Rear", (0, 1, 0))]:
        ry = ty + sy * (hl - 0.06)
        add_beveled_box(bm_green, (tx, ry, 2.86), (1.16, 0.22, 0.34), bevel=0.018)
        add_box(bm_brass, (tx, ry + sy * 0.10, 2.86), (1.18, 0.04, 0.36))
        add_uv_quad(s_name, (tx, ry + sy * 0.125, 2.86), norm, 1.06, 0.265, mats["tram_route_front"], col)

    # Side route boards (`09 OLD TOWN · CLOCKTOWER`)
    add_uv_quad("Tram_SidePlate_L", (tx - hw - 0.015, ty, 2.61), (-1, 0, 0), 1.48, 0.28, mats["tram_side_plate"], col)
    add_uv_quad("Tram_SidePlate_R", (tx + hw + 0.015, ty, 2.61), (1, 0, 0), 1.48, 0.28, mats["tram_side_plate"], col)

    # 7. Curved Clerestory Monitor Roof & Sleek Brass Trolley Pole Touching Overhead Wire at Z = 5.15!
    # Main curved dark roof deck (Z = 2.74 .. 2.98)
    add_beveled_box(bm_roof, (tx, ty, 2.84), (w + 0.12, body_l + 0.10, 0.18), bevel=0.06)
    # Raised central Clerestory Monitor (Z = 2.94 .. 3.24) with glowing amber transom windows!
    add_beveled_box(bm_green, (tx, ty, 3.06), (0.96, 3.16, 0.22), bevel=0.02)
    add_beveled_box(bm_roof, (tx, ty, 3.21), (1.12, 3.34, 0.10), bevel=0.035)
    for sx in (-1, 1):
        for k in range(-4, 5):
            add_box(bm_clere, (tx + sx * 0.485, ty + k * 0.32, 3.06), (0.02, 0.22, 0.12))
            add_box(bm_brass, (tx + sx * 0.492, ty + k * 0.32 + 0.16, 3.06), (0.02, 0.03, 0.15))

    # Rooftop oak duckboard & brass resistor grilles
    add_box(bm_oak, (tx, ty, 3.275), (0.64, 2.90, 0.03))
    add_box(bm_iron, (tx, ty - 0.95, 3.33), (0.42, 0.48, 0.09))
    add_box(bm_iron, (tx, ty + 1.05, 3.33), (0.42, 0.48, 0.09))

    # Sleek Swivel Base & Brass Trolley Pole reaching EXACTLY to overhead wire (tx, ty+2.10, 5.15)!
    pole_base = Vector((tx, ty + 0.10, 3.32))
    pole_tip = Vector((tx, ty + 2.18, 5.13))
    add_cylinder(bm_iron, (tx, ty + 0.10, 3.33), 0.14, 0.10, segs=14)
    add_box(bm_brass, (tx, ty + 0.10, 3.40), (0.14, 0.28, 0.08))
    _add_tube_between(bm_brass, pole_base + Vector((0, 0, 0.06)), pole_tip, 0.026, 0.015, segs=12)
    # Grooved brass trolley wheel harp kissing the overhead wire at Z = 5.15!
    add_cylinder(bm_brass, (tx, pole_tip.y, 5.115), 0.055, 0.032, segs=16, rot_y=math.pi / 2)
    # Taut retriever cord from pole tip down to rear dashboard reel
    _add_tube_between(bm_iron, pole_tip, (tx, ty + hl + 0.04, 1.32), 0.005, 0.005, segs=6)

    make_mesh_obj("Tram_ForestGreen", bm_green, mats["tram_green"], col)
    make_mesh_obj("Tram_CreamTrim", bm_cream, mats["tram_cream"], col)
    make_mesh_obj("Tram_Mahogany", bm_mahog, mats["mahogany"], col)
    make_mesh_obj("Tram_OakInterior", bm_oak, mats["warm_oak"], col)
    make_mesh_obj("Tram_Brass", bm_brass, mats["brass"], col, smooth=True)
    make_mesh_obj("Tram_IronBogie", bm_iron, mats["cast_iron"], col)
    make_mesh_obj("Tram_SteelWheels", bm_steel, mats["steel_rail"], col, smooth=True)
    make_mesh_obj("Tram_DarkRoof", bm_roof, mats["tram_roof_dark"], col)
    make_mesh_obj("Tram_ClearGlass", bm_glass, mats["clear_glass"], col)
    make_mesh_obj("Tram_ClerestoryGlow", bm_clere, mats["tram_clerestory_glow"], col)
    make_mesh_obj("Tram_InteriorLamps", bm_glow, mats["lantern_glow"], col, smooth=True)
    make_mesh_obj("Tram_HeadlampGlow", bm_head, mats["headlamp_glow"], col, smooth=True)
    return col


def build_overhead_wires_and_streetlamps(mats, parent_col):
    """Overhead trolley catenary wire, ornate cast-iron brackets & 2 Victorian gas streetlamps."""
    col = bpy.data.collections.new("05_Overhead_Lamps")
    parent_col.children.link(col)

    bm_iron = bmesh.new()
    bm_brass = bmesh.new()
    bm_glass = bmesh.new()
    bm_glow = bmesh.new()
    bm_copper = bmesh.new()

    # 1. Sleek Fine Overhead Tram Contact Wire at Z = 5.15 following exact track centerline!
    wire_z = 5.15
    wire_pts = sample_track_curve(TRACK_R, z=wire_z, n_arc=32, start_ext=5.95, end_ext=5.95)
    prof_w = [(math.cos(a) * 0.007, math.sin(a) * 0.007) for a in [i * math.pi / 3 for i in range(6)]]
    extrude_profile_along_path(bm_iron, wire_pts, prof_w)

    # 2. Ornate Black Cast-Iron Tram Cantilever Poles (ZERO foreground obstruction in any view!)
    def add_tram_pole(px, py, z_base, arm_target=None, top_z=5.65):
        add_cylinder(bm_iron, (px, py, z_base + 0.42), 0.145, 0.84, segs=8, r_top=0.105)
        add_cylinder(bm_iron, (px, py, z_base + 0.88), 0.135, 0.08, segs=8)
        mast_h = top_z - (z_base + 0.88)
        add_cylinder(bm_iron, (px, py, z_base + 0.88 + mast_h * 0.5), 0.082, mast_h, segs=12, r_top=0.052)
        add_cylinder(bm_brass, (px, py, top_z + 0.14), 0.06, 0.28, segs=10, r_top=0.012)
        if arm_target is not None:
            at = Vector(arm_target)
            _add_tube_between(bm_iron, (px, py, wire_z + 0.22), (at.x, at.y, wire_z + 0.22), 0.026, 0.020, segs=8)
            _add_tube_between(bm_iron, (px, py, wire_z - 0.55), (at.x * 0.72 + px * 0.28, at.y * 0.72 + py * 0.28, wire_z + 0.22), 0.018, 0.016, segs=8)
            _add_tube_between(bm_brass, (at.x, at.y, wire_z + 0.22), (at.x, at.y, wire_z), 0.022, 0.018, segs=8)

    # Pole 1: Back-left sidewalk curb supporting straight leg behind tram
    add_tram_pole(-1.58, 4.75, SIDEWALK_Z, arm_target=(-3.40, 4.75, wire_z))
    # Pole 2: Far front-right sidewalk curb edge (clears bakery, cafe & clocktower doorway completely!)
    add_tram_pole(5.30, -1.58, SIDEWALK_Z, arm_target=(5.30, -3.40, wire_z))
    # Authentic European wall-rosette span wires anchoring the curved corner wire from the Bakery corner eave!
    rosette_pos = Vector((-1.35, 0.65, 5.02))
    add_cylinder(bm_brass, rosette_pos, 0.07, 0.05, segs=12, rot_y=math.pi / 2)
    for ang_deg in (198, 225, 252):
        rad = math.radians(ang_deg)
        wx = ARC_CX + TRACK_R * math.cos(rad)
        wy = ARC_CY + TRACK_R * math.sin(rad)
        _add_tube_between(bm_iron, rosette_pos, (wx, wy, wire_z + 0.01), 0.006, 0.006, segs=6)
        add_cylinder(bm_brass, (wx, wy, wire_z + 0.015), 0.022, 0.045, segs=8)

    # 3. TWO Ornate Black Cast-Iron Victorian Gas Streetlamps with Glowing Hexagonal Lanterns
    # Corner lamp tucked cleanly to (-1.38, -1.38) so BOULANGERIE signboard is 100% unobstructed in close1!
    lamp_positions = [(-1.38, -1.38, SIDEWALK_Z), (3.78, -1.42, SIDEWALK_Z)]
    for lx, ly, lz in lamp_positions:
        # Molded octagonal Victorian base pedestal
        add_cylinder(bm_iron, (lx, ly, lz + 0.10), 0.22, 0.20, segs=8, r_top=0.17)
        add_cylinder(bm_iron, (lx, ly, lz + 0.48), 0.15, 0.62, segs=8, r_top=0.10)
        add_cylinder(bm_iron, (lx, ly, lz + 0.82), 0.13, 0.08, segs=8)
        # Fluted tapered column shaft (to Z = lz + 2.98)
        add_cylinder(bm_iron, (lx, ly, lz + 1.90), 0.072, 2.12, segs=12, r_top=0.046)
        # Decorative collar rings & ladder cross-bar rest
        add_cylinder(bm_brass, (lx, ly, lz + 2.86), 0.072, 0.05, segs=12)
        add_cylinder(bm_iron, (lx, ly, lz + 2.74), 0.018, 0.42, segs=8, rot_y=math.pi / 2)
        for sx in (-0.21, 0.21):
            bmesh.ops.create_icosphere(bm_brass, subdivisions=1, radius=0.026,
                                       matrix=Matrix.Translation((lx + sx, ly, lz + 2.74)))
        # Hexagonal Gas Lantern Cage (Z = lz + 2.98 .. lz + 3.58)
        lan_b = lz + 2.96
        lan_t = lz + 3.48
        add_cylinder(bm_iron, (lx, ly, lan_b), 0.14, 0.08, segs=6, r_top=0.17)
        # 6 slender corner cage ribs
        for i in range(6):
            ang = i * math.pi / 3.0
            ca, sa = math.cos(ang), math.sin(ang)
            _add_tube_between(bm_iron,
                              (lx + ca * 0.15, ly + sa * 0.15, lan_b + 0.02),
                              (lx + ca * 0.22, ly + sa * 0.22, lan_t), 0.011, 0.011, segs=6)
        # Tapered clear glass lantern panes + bright incandescent gas mantle inside!
        add_cylinder(bm_glass, (lx, ly, (lan_b + lan_t) * 0.5), 0.145, lan_t - lan_b, segs=6, r_top=0.21)
        bmesh.ops.create_icosphere(bm_glow, subdivisions=2, radius=0.085,
                                   matrix=Matrix.Translation((lx, ly, (lan_b + lan_t) * 0.52)))
        add_cylinder(bm_brass, (lx, ly, lan_b + 0.14), 0.022, 0.20, segs=8)
        # Stepped patinated-copper / cast-iron tiered pagoda crown hood & brass finial
        add_cylinder(bm_iron, (lx, ly, lan_t + 0.04), 0.26, 0.07, segs=6, r_top=0.22)
        add_cylinder(bm_copper, (lx, ly, lan_t + 0.18), 0.23, 0.22, segs=6, r_top=0.06)
        add_cylinder(bm_brass, (lx, ly, lan_t + 0.36), 0.04, 0.18, segs=8, r_top=0.008)

    make_mesh_obj("Overhead_IronPolesAndWire", bm_iron, mats["cast_iron"], col)
    make_mesh_obj("Overhead_BrassFittings", bm_brass, mats["brass"], col, smooth=True)
    make_mesh_obj("Streetlamps_Glass", bm_glass, mats["clear_glass"], col)
    make_mesh_obj("Streetlamps_GlowingMantles", bm_glow, mats["lantern_glow"], col, smooth=True)
    make_mesh_obj("Streetlamps_CopperCrowns", bm_copper, mats["verdigris_copper"], col)
    return col


def build_cafe_terrace_and_plaza_props(mats, parent_col):
    """Sidewalk bistro tables, florist stand, chalkboard menu, string lights, kiosk, bench, bollards & autumn leaves."""
    col = bpy.data.collections.new("06_Cafe_And_Plaza_Props")
    parent_col.children.link(col)

    z0 = SIDEWALK_Z
    bm_iron = bmesh.new()
    bm_marble = bmesh.new()
    bm_brass = bmesh.new()
    bm_oak = bmesh.new()
    bm_mahog = bmesh.new()
    bm_porc = bmesh.new()
    bm_coffee = bmesh.new()
    bm_crois = bmesh.new()
    bm_zinc = bmesh.new()
    bm_pot = bmesh.new()
    bm_sun_p = bmesh.new()
    bm_sun_c = bmesh.new()
    bm_lav = bmesh.new()
    bm_ivy = bmesh.new()
    bm_kiosk = bmesh.new()
    bm_copper = bmesh.new()
    bm_fairy = bmesh.new()
    bm_paper = bmesh.new()

    # 1. TWO Round Marble-Topped Wrought-Iron Bistro Tables + Curved Bentwood Chairs + Coffee & Croissants
    def add_bistro_chair(cx, cy, rot_z):
        ca, sa = math.cos(rot_z), math.sin(rot_z)
        # 4 slender splayed iron legs
        for lx, ly in [(-0.16, -0.16), (0.16, -0.16), (0.16, 0.16), (-0.16, 0.16)]:
            p0 = Vector((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, z0))
            p1 = Vector((cx + lx * 0.85 * ca - ly * 0.85 * sa, cy + lx * 0.85 * sa + ly * 0.85 * ca, z0 + 0.44))
            _add_tube_between(bm_iron, p0, p1, 0.012, 0.011, segs=6)
        # Round warm oak seat pad
        add_cylinder(bm_oak, (cx, cy, z0 + 0.45), 0.195, 0.032, segs=18)
        # Curved bentwood/iron hoop backrest
        back_pts = []
        for i in range(9):
            a = -0.75 * math.pi + (1.5 * math.pi) * (i / 8.0)
            lx = -0.17 - 0.04 * math.sin(i / 8.0 * math.pi)
            ly = 0.17 * math.cos(a)
            bz = z0 + 0.45 + 0.39 * math.sin(i / 8.0 * math.pi)
            back_pts.append(Vector((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, bz)))
        for i in range(len(back_pts) - 1):
            _add_tube_between(bm_iron, back_pts[i], back_pts[i + 1], 0.012, 0.012, segs=6)
        # Vertical backrest spindles
        for su in (-0.08, 0.0, 0.08):
            p_b = Vector((cx - 0.17 * ca - su * sa, cy - 0.17 * sa + su * ca, z0 + 0.46))
            p_t = Vector((cx - 0.20 * ca - su * sa, cy - 0.20 * sa + su * ca, z0 + 0.80))
            _add_tube_between(bm_iron, p_b, p_t, 0.008, 0.008, segs=6)

    tables = [
        (-0.56, -0.54, [(-1.02, -0.50, 0.08), (-0.12, -0.62, math.pi - 0.18)]),
        (0.68, -0.62, [(0.24, -0.66, 0.15), (1.12, -0.54, math.pi + 0.15)]),
    ]
    for tx_b, ty_b, chairs in tables:
        # Ornate 3-footed cast-iron pedestal + brass ring + round marble top
        add_cylinder(bm_iron, (tx_b, ty_b, z0 + 0.36), 0.036, 0.72, segs=10)
        for i in range(3):
            a = i * math.tau / 3.0 + 0.4
            _add_tube_between(bm_iron, (tx_b, ty_b, z0 + 0.16),
                              (tx_b + math.cos(a) * 0.26, ty_b + math.sin(a) * 0.26, z0 + 0.015), 0.022, 0.014, segs=6)
        add_cylinder(bm_brass, (tx_b, ty_b, z0 + 0.725), 0.345, 0.032, segs=24)
        add_cylinder(bm_marble, (tx_b, ty_b, z0 + 0.730), 0.330, 0.030, segs=24)
        # Coffee cups, saucers, plates with golden croissants & mini brass flower bud vase!
        for sx in (-0.13, 0.14):
            cx_c, cy_c = tx_b + sx, ty_b + sx * 0.25
            add_cylinder(bm_porc, (cx_c, cy_c, z0 + 0.750), 0.068, 0.010, segs=14)
            add_cylinder(bm_porc, (cx_c, cy_c, z0 + 0.785), 0.038, 0.065, segs=14, r_top=0.044)
            add_cylinder(bm_coffee, (cx_c, cy_c, z0 + 0.812), 0.038, 0.008, segs=12)
        # Croissant plate
        add_cylinder(bm_porc, (tx_b + 0.02, ty_b - 0.16, z0 + 0.752), 0.085, 0.012, segs=16)
        add_cylinder(bm_crois, (tx_b + 0.02, ty_b - 0.16, z0 + 0.782), 0.032, 0.11, segs=10, rot_y=math.pi / 2, rot_z=0.4)
        # Tiny brass vase with sunflower
        add_cylinder(bm_brass, (tx_b - 0.02, ty_b + 0.14, z0 + 0.795), 0.024, 0.10, segs=10, r_top=0.016)
        _add_tube_between(bm_ivy, (tx_b - 0.02, ty_b + 0.14, z0 + 0.84), (tx_b - 0.01, ty_b + 0.15, z0 + 0.94), 0.006, 0.005)
        add_cylinder(bm_sun_p, (tx_b - 0.01, ty_b + 0.15, z0 + 0.95), 0.045, 0.016, segs=10, rot_x=0.3)
        add_cylinder(bm_sun_c, (tx_b - 0.01, ty_b + 0.15, z0 + 0.955), 0.022, 0.018, segs=8, rot_x=0.3)
        for chx, chy, chrot in chairs:
            add_bistro_chair(chx, chy, chrot)

    # 2. Wooden Tiered Florist Stand brimming with Sunflowers & Lavender Buckets at (1.72, 0.65)!
    fx, fy = 1.72, 0.62
    add_box(bm_oak, (fx, fy, z0 + 0.24), (0.64, 0.68, 0.48))
    add_box(bm_oak, (fx, fy + 0.16, z0 + 0.56), (0.62, 0.34, 0.18))
    rng_f = random.Random(42)
    # 2 Zinc Lavender Buckets on upper tier + 2 Terracotta Sunflower Pots on lower tier
    for bx_off in (-0.15, 0.15):
        # Upper lavender bucket
        ux, uy, uz = fx + bx_off, fy + 0.14, z0 + 0.78
        add_cylinder(bm_zinc, (ux, uy, uz), 0.10, 0.26, segs=14, r_top=0.125)
        for _ in range(12):
            dx, dy = rng_f.uniform(-0.08, 0.08), rng_f.uniform(-0.08, 0.08)
            _add_tube_between(bm_ivy, (ux + dx * 0.4, uy + dy * 0.4, uz + 0.10),
                              (ux + dx * 1.4, uy + dy * 1.4, uz + 0.30 + rng_f.uniform(0.0, 0.12)), 0.006, 0.004)
            add_cylinder(bm_lav, (ux + dx * 1.45, uy + dy * 1.45, uz + 0.36 + rng_f.uniform(0.0, 0.10)),
                         0.018, 0.12, segs=6, r_top=0.008)
        # Lower sunflower pot
        sx_p, sy_p, sz_p = fx + bx_off, fy - 0.18, z0 + 0.60
        add_cylinder(bm_pot, (sx_p, sy_p, sz_p), 0.095, 0.22, segs=14, r_top=0.12)
        for _ in range(5):
            dx, dy = rng_f.uniform(-0.09, 0.09), rng_f.uniform(-0.09, 0.09)
            top_p = Vector((sx_p + dx * 1.5, sy_p + dy * 1.5, sz_p + 0.30 + rng_f.uniform(0.0, 0.10)))
            _add_tube_between(bm_ivy, (sx_p + dx * 0.3, sy_p + dy * 0.3, sz_p + 0.08), top_p, 0.009, 0.007)
            add_cylinder(bm_sun_p, top_p, 0.068, 0.020, segs=12, rot_x=0.65, rot_z=rng_f.uniform(0, 1.5))
            add_cylinder(bm_sun_c, top_p + Vector((0, -0.012, 0.006)), 0.034, 0.024, segs=10, rot_x=0.65)

    # 3. Vintage Wooden A-Frame Chalkboard Menu (`FRESH CROISSANTS & ESPRESSO`) at (-1.26, -0.26)
    ch_x, ch_y = -1.26, -0.22
    ch_rot = math.radians(-38)  # Angled warmly toward front-left hero & tram corner!
    ca, sa = math.cos(ch_rot), math.sin(ch_rot)
    # Front wooden frame & rear A-frame support leg
    n_front = Vector((-sa, -ca, 0)).normalized()
    up_tilt = Vector((n_front.x * -0.18, n_front.y * -0.18, 0.984)).normalized()
    n_tilt = Vector((n_front.x * 0.984, n_front.y * 0.984, 0.18)).normalized()
    # Frame box
    right_ch = up_tilt.cross(n_tilt).normalized()
    c_board = Vector((ch_x, ch_y, z0 + 0.52))
    frame_m = Matrix((right_ch, n_tilt, up_tilt)).transposed().to_4x4()
    bmesh.ops.create_cube(bm_mahog, size=1.0,
                          matrix=Matrix.Translation(c_board) @ frame_m @ Matrix.Diagonal((0.56, 0.045, 0.78, 1.0)))
    # Rear prop legs
    for su in (-0.24, 0.24):
        p_top = c_board + right_ch * su + up_tilt * 0.34 - n_front * 0.04
        p_bot = Vector((ch_x, ch_y, z0)) + right_ch * su - n_front * 0.36
        _add_tube_between(bm_mahog, p_top, p_bot, 0.022, 0.022, segs=6)
    add_uv_quad("Cafe_Chalkboard_Face", c_board + n_tilt * 0.028, n_tilt, 0.48, 0.68,
                mats["cafe_chalkboard"], col, up_hint=up_tilt)

    # 4. Warm Café Fairy String Lights draped across the terrace!
    garlands = [
        ((-1.25, 0.56, 2.74), (-1.38, -1.38, 3.04), 0.26, 9),
        ((0.05, 0.56, 2.74), (-1.38, -1.38, 3.04), 0.28, 10),
        ((1.22, 0.56, 2.74), (1.92, 1.24, 3.18), 0.20, 7),
    ]
    for p0, p1, sag, nb in garlands:
        pts = _add_catenary_wire(bm_iron, p0, p1, sag=sag, radius=0.006, segs=18)
        for i in range(1, nb):
            idx = int(i * (len(pts) - 1) / nb)
            bp = pts[idx] - Vector((0, 0, 0.04))
            add_cylinder(bm_brass, bp + Vector((0, 0, 0.025)), 0.011, 0.025, segs=6)
            bmesh.ops.create_icosphere(bm_fairy, subdivisions=1, radius=0.028, matrix=Matrix.Translation(bp))

    # 5. Vintage Green Cast-Iron European Morris Poster Column / Kiosk at (4.72, -0.22)
    kx, ky = 4.72, -0.22
    add_cylinder(bm_kiosk, (kx, ky, z0 + 0.14), 0.66, 0.28, segs=16, r_top=0.62)
    add_cylinder(bm_kiosk, (kx, ky, z0 + 0.42), 0.58, 0.30, segs=16)
    # Central poster drum (Z = z0 + 0.57 .. z0 + 2.02)
    add_cylinder(bm_kiosk, (kx, ky, z0 + 1.30), 0.51, 1.46, segs=24)
    # 3 Curved/Faceted Vintage Posters (`AUTUMN CONCERT · CLOCKTOWER SQUARE`) wrapped cleanly on front faces
    for ang_deg in (-135, -75, -15, 45):
        rad = math.radians(ang_deg)
        nm = Vector((math.cos(rad), math.sin(rad), 0))
        add_uv_quad(f"Kiosk_Poster_{ang_deg}", (kx + nm.x * 0.525, ky + nm.y * 0.525, z0 + 1.30),
                    nm, 0.56, 0.78, mats["kiosk_poster"], col)
    # Ornate cast-iron cornice canopy, patinated copper dome & gilded finial
    add_cylinder(bm_kiosk, (kx, ky, z0 + 2.12), 0.62, 0.20, segs=16, r_top=0.72)
    add_cylinder(bm_kiosk, (kx, ky, z0 + 2.26), 0.76, 0.10, segs=16, r_top=0.68)
    # Ribbed copper dome
    add_cylinder(bm_copper, (kx, ky, z0 + 2.48), 0.64, 0.36, segs=16, r_top=0.40)
    add_cylinder(bm_copper, (kx, ky, z0 + 2.74), 0.40, 0.20, segs=16, r_top=0.12)
    add_cylinder(bm_brass, (kx, ky, z0 + 3.04), 0.04, 0.44, segs=10, r_top=0.008)
    bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.075, matrix=Matrix.Translation((kx, ky, z0 + 2.90)))

    # 6. Vintage European Tram Stop Signpost (`TRAM 09`) + Directional Finger Signs at (1.68, -1.46)
    sx_p, sy_p = 1.68, -1.46
    add_cylinder(bm_iron, (sx_p, sy_p, z0 + 0.14), 0.10, 0.28, segs=8, r_top=0.065)
    add_cylinder(bm_iron, (sx_p, sy_p, z0 + 1.40), 0.036, 2.30, segs=10, r_top=0.030)
    bmesh.ops.create_icosphere(bm_brass, subdivisions=1, radius=0.055, matrix=Matrix.Translation((sx_p, sy_p, z0 + 2.58)))
    # Double-sided circular enameled `TRAM 09` sign plate
    add_cylinder(bm_brass, (sx_p, sy_p, z0 + 2.18), 0.24, 0.035, segs=24, rot_x=math.pi / 2)
    add_uv_quad("TramStop_Sign_Front", (sx_p, sy_p - 0.022, z0 + 2.18), (0, -1, 0), 0.42, 0.42, mats["tram_stop_sign"], col)
    add_uv_quad("TramStop_Sign_Back", (sx_p, sy_p + 0.022, z0 + 2.18), (0, 1, 0), 0.42, 0.42, mats["tram_stop_sign"], col)
    # Cast-iron directional finger blades
    add_box(bm_kiosk, (sx_p + 0.28, sy_p, z0 + 1.72), (0.52, 0.03, 0.11))
    add_box(bm_kiosk, (sx_p - 0.24, sy_p, z0 + 1.56), (0.46, 0.03, 0.11))

    # 7. Cast-Iron & Oak European Park Bench at (4.65, -1.24) + Folded Newspaper!
    bx, by = 4.65, -1.24
    for dx in (-0.56, 0.56):
        add_box(bm_iron, (bx + dx, by, z0 + 0.22), (0.06, 0.48, 0.44))
        add_box(bm_iron, (bx + dx, by + 0.20, z0 + 0.62), (0.06, 0.06, 0.46))
    for k in range(4):
        add_box(bm_oak, (bx, by - 0.16 + k * 0.105, z0 + 0.44), (1.36, 0.08, 0.032))
    for k in range(3):
        add_box(bm_oak, (bx, by + 0.19, z0 + 0.56 + k * 0.11), (1.36, 0.032, 0.085))
    # Folded vintage newspaper resting casually on bench seat
    add_box(bm_paper, (bx - 0.22, by - 0.02, z0 + 0.468), (0.28, 0.21, 0.018), rot_z=0.22)

    # 8. Cast-Iron Street Bollards & Draped Chains guarding the curved sidewalk edge
    bollard_pts = [
        (-1.64, 3.60), (-1.64, 2.35), (-1.64, 1.10), (-1.64, -0.15),
        (-1.58, -1.00), (-1.00, -1.58),
        (-0.05, -1.64), (0.95, -1.64),
    ]
    for bpx, bpy_b in bollard_pts:
        add_cylinder(bm_iron, (bpx, bpy_b, z0 + 0.34), 0.078, 0.68, segs=10, r_top=0.056)
        add_cylinder(bm_iron, (bpx, bpy_b, z0 + 0.08), 0.105, 0.16, segs=10)
        bmesh.ops.create_icosphere(bm_brass, subdivisions=1, radius=0.064,
                                   matrix=Matrix.Translation((bpx, bpy_b, z0 + 0.71)))
    # Graceful draped iron chains linking adjacent bollards
    for i in range(len(bollard_pts) - 1):
        p0 = (bollard_pts[i][0], bollard_pts[i][1], z0 + 0.56)
        p1 = (bollard_pts[i + 1][0], bollard_pts[i + 1][1], z0 + 0.56)
        _add_catenary_wire(bm_iron, p0, p1, sag=0.14, radius=0.012, segs=10)

    make_mesh_obj("Props_CastIron", bm_iron, mats["cast_iron"], col)
    make_mesh_obj("Props_BistroMarble", bm_marble, mats["marble"], col, smooth=True)
    make_mesh_obj("Props_Brass", bm_brass, mats["brass"], col, smooth=True)
    make_mesh_obj("Props_OakWood", bm_oak, mats["warm_oak"], col)
    make_mesh_obj("Props_Mahogany", bm_mahog, mats["mahogany"], col)
    make_mesh_obj("Props_Porcelain", bm_porc, mats["porcelain"], col, smooth=True)
    make_mesh_obj("Props_Coffee", bm_coffee, mats["coffee"], col)
    make_mesh_obj("Props_Croissants", bm_crois, mats["croissant"], col, smooth=True)
    make_mesh_obj("Props_ZincBuckets", bm_zinc, mats["zinc_bucket"], col, smooth=True)
    make_mesh_obj("Props_TerracottaPots", bm_pot, mats["terracotta_pot"], col, smooth=True)
    make_mesh_obj("Props_SunflowerPetals", bm_sun_p, mats["sunflower_petal"], col)
    make_mesh_obj("Props_SunflowerCenters", bm_sun_c, mats["sunflower_center"], col)
    make_mesh_obj("Props_Lavender", bm_lav, mats["lavender"], col)
    make_mesh_obj("Props_Stems", bm_ivy, mats["ivy_emerald"], col)
    make_mesh_obj("Props_KioskGreen", bm_kiosk, mats["kiosk_green"], col)
    make_mesh_obj("Props_KioskCopper", bm_copper, mats["verdigris_copper"], col)
    make_mesh_obj("Props_FairyBulbs", bm_fairy, mats["fairy_bulb"], col, smooth=True)
    make_mesh_obj("Props_Newspaper", bm_paper, mats["paper_news"], col)

    # 9. Scattered Crisp Autumn Leaves drifting along the cobbles, curb gutter & terrace!
    _build_scattered_autumn_leaves(mats, col)
    return col


def _build_scattered_autumn_leaves(mats, col):
    rng = random.Random(2026)
    bms = {
        "ivy_crimson": bmesh.new(),
        "ivy_amber": bmesh.new(),
        "ivy_gold": bmesh.new(),
    }
    keys = list(bms.keys())

    # Drift leaves naturally along granite curb gutter, front cobblestones, and cafe terrace edges
    spots = []
    # Along sidewalk curb gutter (Z = 0.012)
    for _ in range(95):
        if rng.random() < 0.55:
            x = rng.uniform(-2.35, -1.84)
            y = rng.uniform(-1.2, 5.4)
        else:
            x = rng.uniform(-1.2, 5.5)
            y = rng.uniform(-2.35, -1.84)
        spots.append((x, y, 0.012))
    # Outer cobble street scatter (avoid sitting right on steel rail top)
    for _ in range(70):
        if rng.random() < 0.5:
            x = rng.uniform(-5.7, -4.15)
            y = rng.uniform(-5.6, 5.5)
        else:
            x = rng.uniform(-4.5, 5.6)
            y = rng.uniform(-5.7, -4.15)
        spots.append((x, y, 0.012))
    # Raised plaza terrace edges (Z = SIDEWALK_Z + 0.008)
    for _ in range(65):
        x = rng.uniform(-1.55, 5.4)
        y = rng.uniform(-1.55, 0.45)
        spots.append((x, y, SIDEWALK_Z + 0.008))

    for lx, ly, lz in spots:
        bm = bms[rng.choice(keys)]
        sz = rng.uniform(0.055, 0.115)
        ang = rng.uniform(0, math.tau)
        ca, sa = math.cos(ang), math.sin(ang)
        u = Vector((ca, sa, 0.0))
        v = Vector((-sa, ca, 0.0))
        c = Vector((lx, ly, lz))
        pts = [
            c - v * (sz * 0.55),
            c + u * (sz * 0.45) + Vector((0, 0, sz * 0.12)),
            c + v * (sz * 0.65) + Vector((0, 0, sz * 0.05)),
            c - u * (sz * 0.45) + Vector((0, 0, sz * 0.12)),
        ]
        bm.faces.new([bm.verts.new(p) for p in pts])

    for k, bm in bms.items():
        make_mesh_obj(f"AutumnLeaves_Ground_{k}", bm, mats[k], col)
