"""Authentic Japanese railway level-crossing gates, stopped butter-yellow kei-car, commuter bicycle, convex mirror, postbox, vending machine & utility poles."""
import math
import bpy
from mathutils import Vector
from env_railway import (
    ensure_collection, add_box, add_cylinder, add_uv_panel, add_tube_curve,
    Z_SIDEWALK, ROAD_X0, ROAD_X1, TRACK_Y,
)


def build_crossing_gate(name, loc, arm_dir_x, rot_face_z, mats, col, lit_left=True):
    """Authentic Japanese Fumikiri (踏切) railway crossing post with striped boom arm, crossbuck, twin flashing red lamps & direction arrow."""
    cx, cy, cz = loc
    # Concrete base plinth + striped yellow/black mast pole
    add_box(f"{name}_Base", (0.34, 0.34, 0.24), (cx, cy, cz + 0.12), mat=mats["concrete_wall"], col=col, bevel=0.02)
    add_cylinder(f"{name}_Pole", 0.068, 3.25, (cx, cy, cz + 1.65), segments=18, mat=mats["hazard_stripe"], col=col, uv_cyl=True)
    # Top alarm bell cap
    add_cylinder(f"{name}_Bell", 0.12, 0.08, (cx, cy, cz + 3.30), radius2=0.09, mat=mats["metal_dark"], col=col)

    # Boom barrier pivot gearbox + counterweight + lowered striped yellow/black barrier arm across road!
    gx = cx + arm_dir_x * 0.16
    add_box(f"{name}_Gearbox", (0.28, 0.24, 0.34), (gx, cy, cz + 0.92), mat=mats["crossing_yellow"], col=col, bevel=0.02)
    add_box(f"{name}_CounterWt", (0.42, 0.10, 0.14), (gx - arm_dir_x * 0.32, cy, cz + 0.92), mat=mats["metal_dark"], col=col, bevel=0.015)

    arm_len = 2.45
    arm_cx = gx + arm_dir_x * (arm_len * 0.5)
    add_cylinder(
        f"{name}_BoomArm", 0.040, arm_len,
        (arm_cx, cy, cz + 0.92),
        (0, math.pi / 2, 0), segments=14,
        mat=mats["hazard_stripe"], col=col, uv_cyl=True,
    )
    # Red reflector tips & hanging warning fringe strips underneath boom arm
    for k in range(5):
        fx = gx + arm_dir_x * (0.45 + k * 0.44)
        add_box(f"{name}_Fringe_{k}", (0.04, 0.015, 0.26), (fx, cy, cz + 0.77), mat=mats["crossing_yellow"], col=col)
    add_cylinder(f"{name}_TipLamp", 0.048, 0.08, (gx + arm_dir_x * (arm_len - 0.12), cy, cz + 0.92), (0, math.pi / 2, 0), mat=mats["signal_red_on"], col=col)

    # Crossbuck X-sign ("踏切警標") near upper mast + "注意电车" plaque!
    ca, sa = math.cos(rot_face_z), math.sin(rot_face_z)

    def tw(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    # X-Crossbuck blades
    for tilt in (0.58, -0.58):
        add_box(f"{name}_CrossX_{tilt:.1f}", (0.96, 0.04, 0.11), tw(0, -0.10, 2.86), (0, tilt, rot_face_z), mat=mats["hazard_stripe"], col=col, uv_box=True, bevel=0.008)

    # Yellow "注意电车" sign plate
    add_box(f"{name}_SignBack", (0.64, 0.04, 0.26), tw(0, -0.11, 2.38), (0, 0, rot_face_z), mat=mats["metal_dark"], col=col)
    add_uv_panel(f"{name}_SignFace", 0.60, 0.24, tw(0, -0.135, 2.38), (0, 0, rot_face_z), mats["crossing_sign"], col)

    # Twin alternating glowing crimson warning lamps (left & right with dark hoods!)
    add_box(f"{name}_LampBar", (0.72, 0.06, 0.07), tw(0, -0.09, 1.96), (0, 0, rot_face_z), mat=mats["metal_dark"], col=col)
    for s_idx, sx in enumerate((-0.26, 0.26)):
        is_on = (s_idx == 0) if lit_left else (s_idx == 1)
        l_mat = mats["signal_red_on"] if is_on else mats["signal_red_dim"]
        add_cylinder(f"{name}_LampCase_{s_idx}", 0.12, 0.16, tw(sx, -0.13, 1.96), (math.pi / 2, 0, rot_face_z), mat=mats["metal_dark"], col=col)
        add_cylinder(f"{name}_LampLens_{s_idx}", 0.095, 0.04, tw(sx, -0.20, 1.96), (math.pi / 2, 0, rot_face_z), mat=l_mat, col=col)
        # Top visor hood
        add_box(f"{name}_LampHood_{s_idx}", (0.22, 0.14, 0.03), tw(sx, -0.20, 2.06), (0, 0, rot_face_z), mat=mats["metal_dark"], col=col)

    # Illuminated train-direction indicator box ("←") right below twin lamps
    add_box(f"{name}_ArrowBox", (0.34, 0.08, 0.18), tw(0, -0.11, 1.62), (0, 0, rot_face_z), mat=mats["metal_dark"], col=col, bevel=0.01)
    add_box(f"{name}_ArrowGlow", (0.18, 0.02, 0.05), tw(0, -0.155, 1.62), (0, 0, rot_face_z), mat=mats["signal_arrow"], col=col)


def build_butter_kei_car(loc, rot_z, mats, col):
    """Charming compact butter-yellow Japanese kei-hatchback stopped neatly behind the crossing stop line!"""
    cx, cy, cz = loc
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def tw(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    # Local car faces +Y (front hood at +Y approaching crossing, rear brake lights at -Y facing camera!)
    add_box("Kei_Chassis", (1.42, 2.86, 0.56), tw(0, 0.0, 0.54), (0, 0, rot_z), mats["car_butter"], col, bevel=0.11, bevel_segments=3, smooth=True)
    add_box("Kei_Hood", (1.26, 0.78, 0.22), tw(0, 0.94, 0.77), (-0.07, 0, rot_z), mats["car_butter"], col, bevel=0.06, bevel_segments=3, smooth=True)
    # Dark reflective glass greenhouse + cream roof cap + 6 sculpted slim pillars (NEVER solid opaque block!)
    add_box("Kei_Glass", (1.18, 1.48, 0.48), tw(0, -0.18, 1.04), (0, 0, rot_z), mats["car_glass"], col, bevel=0.06, bevel_segments=2, smooth=True)
    add_box("Kei_Roof", (1.24, 1.56, 0.11), tw(0, -0.18, 1.32), (0, 0, rot_z), mats["car_cream"], col, bevel=0.05, bevel_segments=3, smooth=True)
    for sx in (-0.58, 0.58):
        add_box(f"Kei_PA_{sx:.2f}", (0.06, 0.075, 0.50), tw(sx, 0.52, 1.04), (0.16, 0, rot_z), mats["car_cream"], col, bevel=0.012)
        add_box(f"Kei_PB_{sx:.2f}", (0.06, 0.075, 0.48), tw(sx, -0.16, 1.04), (0, 0, rot_z), mats["car_cream"], col, bevel=0.012)
        add_box(f"Kei_PC_{sx:.2f}", (0.06, 0.10, 0.49), tw(sx, -0.88, 1.04), (-0.14, 0, rot_z), mats["car_cream"], col, bevel=0.012)
        add_box(f"Kei_Mirror_{sx:.2f}", (0.11, 0.07, 0.065), tw(sx * 1.48, 0.44, 0.92), (0, 0, rot_z), mats["car_cream"], col, bevel=0.012)

    # Bumpers, yellow kei license plate, headlights (+Y) & glowing ruby brake lights (-Y, stopped at crossing!)
    add_box("Kei_BumperF", (1.46, 0.11, 0.11), tw(0, 1.44, 0.34), (0, 0, rot_z), mats["metal_silver"], col, bevel=0.025)
    add_box("Kei_BumperR", (1.46, 0.11, 0.11), tw(0, -1.44, 0.34), (0, 0, rot_z), mats["metal_silver"], col, bevel=0.025)
    add_box("Kei_PlateR", (0.30, 0.02, 0.13), tw(0, -1.45, 0.49), (0, 0, rot_z), mats["crossing_yellow"], col)
    for sx in (-0.48, 0.48):
        add_cylinder(f"Kei_HL_{sx:.2f}", 0.105, 0.06, tw(sx, 1.42, 0.65), (math.pi / 2, 0, rot_z), mat=mats["car_headlight"], col=col)
        add_box(f"Kei_TL_{sx:.2f}", (0.20, 0.05, 0.12), tw(sx, -1.42, 0.66), (0, 0, rot_z), mats["car_brake"], col, bevel=0.015)

    # 4 Wheels
    for wx in (-0.67, 0.67):
        for wy in (-0.88, 0.88):
            add_cylinder(f"Kei_Tire_{wx:.1f}_{wy:.1f}", 0.27, 0.18, tw(wx, wy, 0.27), (0, math.pi / 2, rot_z), segments=22, mat=mats["rubber"], col=col, bevel=0.025)
            add_cylinder(f"Kei_Rim_{wx:.1f}_{wy:.1f}", 0.16, 0.20, tw(wx, wy, 0.27), (0, math.pi / 2, rot_z), segments=18, mat=mats["car_cream"], col=col)
            add_cylinder(f"Kei_Cap_{wx:.1f}_{wy:.1f}", 0.08, 0.215, tw(wx, wy, 0.27), (0, math.pi / 2, rot_z), segments=14, mat=mats["metal_silver"], col=col)


def build_school_bicycle(loc, rot_z, mats, col):
    """Pastel sky-blue Japanese mamachari bicycle with wicker basket & navy schoolbag parked near crossing."""
    cx, cy, cz = loc
    lean = 0.09
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def tw(lx, ly, lz):
        ly_l = ly + lz * math.sin(lean)
        lz_l = lz * math.cos(lean)
        return (cx + lx * ca - ly_l * sa, cy + lx * sa + ly_l * ca, cz + lz_l)

    rw = 0.29
    for tag, wx in (("F", -0.48), ("R", 0.48)):
        pts = [tw(wx + rw * math.cos(i * math.tau / 22), 0.0, rw + rw * math.sin(i * math.tau / 22)) for i in range(23)]
        add_tube_curve(f"Bike_Tire_{tag}", pts, radius=0.022, mat=mats["rubber"], col=col)
        pts_r = [tw(wx + (rw - 0.02) * math.cos(i * math.tau / 22), 0.0, rw + (rw - 0.02) * math.sin(i * math.tau / 22)) for i in range(23)]
        add_tube_curve(f"Bike_Rim_{tag}", pts_r, radius=0.011, mat=mats["metal_silver"], col=col)
        add_cylinder(f"Bike_Hub_{tag}", 0.024, 0.075, tw(wx, 0, rw), (math.pi / 2, 0, rot_z), mat=mats["metal_silver"], col=col)
        for s in range(6):
            a = s * math.pi / 6
            add_tube_curve(f"Bike_Spoke_{tag}_{s}", [tw(wx - 0.26 * math.cos(a), 0, rw - 0.26 * math.sin(a)), tw(wx + 0.26 * math.cos(a), 0, rw + 0.26 * math.sin(a))], radius=0.004, bevel_res=2, mat=mats["metal_silver"], col=col)

    bb, seat, ht, hb = tw(0.05, 0, 0.27), tw(0.18, 0, 0.70), tw(-0.33, 0, 0.70), tw(-0.37, 0, 0.54)
    rh, fh = tw(0.48, 0, rw), tw(-0.48, 0, rw)
    for i, seg in enumerate([(bb, seat), (bb, hb), (ht, hb), (bb, rh), (seat, rh), (hb, fh)]):
        add_tube_curve(f"Bike_Frame_{i}", list(seg), radius=0.016, mat=mats["bike_sky"], col=col)
    add_tube_curve("Bike_Bars", [tw(-0.28, -0.22, 0.84), tw(-0.35, -0.09, 0.82), tw(-0.35, 0.09, 0.82), tw(-0.28, 0.22, 0.84)], radius=0.013, mat=mats["metal_silver"], col=col)
    add_tube_curve("Bike_Stem", [ht, tw(-0.35, 0, 0.82)], radius=0.013, mat=mats["metal_silver"], col=col)
    add_box("Bike_Saddle", (0.21, 0.12, 0.045), tw(0.20, 0, 0.76), (0, 0, rot_z), mats["wood_station"], col, bevel=0.015)
    # Front wicker basket + navy Japanese student schoolbag inside!
    add_box("Bike_Basket", (0.24, 0.30, 0.19), tw(-0.50, 0, 0.67), (0, 0, rot_z), mats["wood_light"], col, bevel=0.012)
    add_box("Bike_Schoolbag", (0.18, 0.24, 0.20), tw(-0.50, 0, 0.76), (0.08, 0, rot_z), mats["bag_navy"], col, bevel=0.025)


def build_crossing_and_props(mats, wire_curves=None):
    col = ensure_collection("03_Crossing_And_Props")
    if wire_curves is None:
        wire_curves = []

    # 1. Twin Diagonal Authentic Japanese Railway Crossing Gates (Fumikiri!)
    # Front-Left Crossing Gate (faces -Y toward waiting car & hero camera; boom lowers rightward across south lane!)
    build_crossing_gate("Crossing_FL", (-3.45, -0.18, Z_SIDEWALK), arm_dir_x=+1.0, rot_face_z=0.0, mats=mats, col=col, lit_left=True)
    # Back-Right Crossing Gate (faces +Y toward north lane, boom lowers leftward across north lane!)
    build_crossing_gate("Crossing_BR", (1.02, 2.98, Z_SIDEWALK), arm_dir_x=-1.0, rot_face_z=math.pi, mats=mats, col=col, lit_left=False)

    # 2. Butter-Yellow Kei-Car stopped neatly behind South Stop Line (X = -2.10, Y = -2.65)
    build_butter_kei_car((-2.10, -2.65, 0.0), 0.0, mats, col)

    # 3. Pastel Sky-Blue Commuter Bicycle parked on Front-Left sidewalk waiting area
    build_school_bicycle((-3.95, -1.55, Z_SIDEWALK), -math.pi / 2 + 0.22, mats, col)

    # 4. Iconic Japanese Convex Traffic Safety Mirror (`广角反光镜`) on orange-striped pole (Front-Right corner!)
    mx, my = 1.38, -0.35
    add_cylinder("Mirror_Pole", 0.042, 2.75, (mx, my, Z_SIDEWALK + 1.38), mat=mats["mirror_orange"], col=col)
    add_cylinder("Mirror_Band1", 0.045, 0.22, (mx, my, Z_SIDEWALK + 0.85), mat=mats["ceramic_white"], col=col)
    add_cylinder("Mirror_Band2", 0.045, 0.22, (mx, my, Z_SIDEWALK + 1.45), mat=mats["ceramic_white"], col=col)
    # Orange hooded circular mirror dish angled toward the crossing & camera!
    m_rot = (math.radians(78), 0.0, math.radians(-38))
    add_cylinder("Mirror_Hood", 0.34, 0.14, (mx - 0.06, my - 0.06, Z_SIDEWALK + 2.66), m_rot, segments=28, mat=mats["mirror_orange"], col=col, bevel=0.02)
    add_cylinder("Mirror_Glass", 0.29, 0.04, (mx - 0.11, my - 0.11, Z_SIDEWALK + 2.64), m_rot, segments=28, mat=mats["mirror_chrome"], col=col)

    # 5. Classic Bright-Red Japanese Cylindrical Postbox (`邮筒`) on Front-Left sidewalk corner!
    px, py = -4.05, -3.55
    add_cylinder("Postbox_Plinth", 0.22, 0.10, (px, py, Z_SIDEWALK + 0.05), mat=mats["concrete_wall"], col=col)
    add_cylinder("Postbox_Stand", 0.11, 0.56, (px, py, Z_SIDEWALK + 0.38), mat=mats["metal_dark"], col=col)
    add_cylinder("Postbox_Body", 0.22, 0.72, (px, py, Z_SIDEWALK + 0.96), segments=24, mat=mats["postbox_red"], col=col, bevel=0.02)
    add_cylinder("Postbox_Cap", 0.26, 0.10, (px, py, Z_SIDEWALK + 1.35), radius2=0.18, segments=24, mat=mats["postbox_red"], col=col, bevel=0.02)
    add_box("Postbox_Slot", (0.20, 0.06, 0.07), (px + 0.19, py, Z_SIDEWALK + 1.16), (0, 0, math.pi / 2), mats["metal_dark"], col)

    # 6. Pastel Sakura Drink Vending Machine tucked cleanly against the Front-Right garden wall facing -X (straight toward hero camera!)
    vx, vy = 1.96, -2.65
    v_rot = -math.pi / 2  # local -Y rotated -90 deg -> (-1, 0, 0) facing road & hero camera!
    add_box("Vending_Body", (0.98, 0.62, 1.80), (vx, vy, Z_SIDEWALK + 0.92), (0, 0, v_rot), mats["vending_sky"], col, bevel=0.025)
    add_box("Vending_Plinth", (0.94, 0.58, 0.08), (vx, vy, Z_SIDEWALK + 0.04), (0, 0, v_rot), mats["metal_dark"], col)
    add_uv_panel("Vending_Face", 0.90, 1.64, (vx - 0.316, vy, Z_SIDEWALK + 0.93), (0, 0, v_rot), mats["vending_sakura"], col)
    add_box("Vending_TopCap", (1.02, 0.66, 0.06), (vx, vy, Z_SIDEWALK + 1.84), (0, 0, v_rot), mats["bike_sky"], col, bevel=0.01)
    # Recycling bin tucked neatly right next to vending machine
    add_box("Recycle_Bin", (0.42, 0.42, 0.76), (vx - 0.04, vy - 0.76, Z_SIDEWALK + 0.38), mat=mats["ceramic_white"], col=col, bevel=0.02)
    add_box("Recycle_Lid", (0.44, 0.44, 0.08), (vx - 0.04, vy - 0.76, Z_SIDEWALK + 0.78), mat=mats["bike_sky"], col=col, bevel=0.015)

    # Wooden waiting bench on Front-Left sidewalk facing road (replaces old vending spot cleanly!)
    for i in range(3):
        add_box(f"RoadBench_Seat_{i}", (0.10, 1.32, 0.04), (-4.12 + i * 0.11, -4.85, Z_SIDEWALK + 0.44), mat=mats["wood_light"], col=col, bevel=0.006)
    for by in (-5.35, -4.35):
        add_box(f"RoadBench_Leg_{by:.2f}", (0.34, 0.06, 0.42), (-4.01, by, Z_SIDEWALK + 0.21), mat=mats["metal_dark"], col=col)

    # 7. White Steel Pedestrian Guardrail along Front-Right sidewalk curve (split cleanly around vending spot!)
    add_tube_curve("Guardrail_FR_Top", [(1.12, -5.25, Z_SIDEWALK + 0.76), (1.12, -3.75, Z_SIDEWALK + 0.76)], radius=0.026, mat=mats["ceramic_white"], col=col)
    add_tube_curve("Guardrail_FR_Mid", [(1.12, -5.25, Z_SIDEWALK + 0.40), (1.12, -3.75, Z_SIDEWALK + 0.40)], radius=0.022, mat=mats["ceramic_white"], col=col)
    for gy in (-5.25, -4.50, -3.75):
        add_cylinder(f"GuardPost_FR_{gy:.1f}", 0.030, 0.78, (1.12, gy, Z_SIDEWALK + 0.39), mat=mats["ceramic_white"], col=col)

    # 8. Edge-Framing Japanese Utility Poles (ONLY at far-right & far-left outer edges — ZERO pole in front-bottom foreground!)
    pole_specs = [
        (5.68,  -5.45, 5.50, 0.0),
        (-5.65,  5.55, 5.55, math.pi / 2),
    ]
    for idx, (ux, uy, uh, rot_a) in enumerate(pole_specs):
        add_cylinder(f"UtilPole_{idx}", 0.105, uh, (ux, uy, Z_SIDEWALK + uh * 0.5), radius2=0.072, mat=mats["concrete_wall"], col=col)
        add_box(f"UtilArm1_{idx}", (0.07, 1.15, 0.07), (ux, uy, Z_SIDEWALK + uh - 0.30), (0, 0, rot_a), mat=mats["metal_dark"], col=col)
        add_box(f"UtilArm2_{idx}", (0.06, 0.92, 0.06), (ux, uy, Z_SIDEWALK + uh - 0.84), (0, 0, rot_a), mat=mats["metal_dark"], col=col)
        for off in (-0.42, 0.0, 0.42):
            ix = ux - math.sin(rot_a) * off
            iy = uy + math.cos(rot_a) * off
            add_cylinder(f"UtilInsul_{idx}_{off:.2f}", 0.032, 0.085, (ix, iy, Z_SIDEWALK + uh - 0.23), mat=mats["ceramic_white"], col=col)
    add_cylinder("Pole_Transformer", 0.19, 0.54, (5.68, -5.18, Z_SIDEWALK + 3.92), mat=mats["concrete_wall"], col=col, bevel=0.02)

    # Graceful sagging overhead power lines framing the left & right edges cleanly!
    def add_cat(wname, p0, p1, sag=0.40):
        v0, v1 = Vector(p0), Vector(p1)
        pts = [(v0.lerp(v1, i / 16.0).x, v0.lerp(v1, i / 16.0).y, v0.lerp(v1, i / 16.0).z - sag * 4.0 * (i / 16.0) * (1.0 - i / 16.0)) for i in range(17)]
        add_tube_curve(wname, pts, radius=0.012, bevel_res=3, mat=mats["wire_dark"], col=col)
        wire_curves.append(pts)

    # Far-left edge span: (-5.65, 5.55) -> left catenary mast (-5.45, 2.68)
    for k, (dz, sag) in enumerate([(-0.24, 0.28), (-0.80, 0.34)]):
        add_cat(f"PowerWire_L_{k}", (-5.65, 5.55, Z_SIDEWALK + 5.55 + dz), (-5.45, 2.68, Z_SIDEWALK + 5.45 + dz), sag=sag)
    # Far-right edge span: (5.68, -5.45) -> right catenary mast (5.65, 2.68)
    for k, (dz, sag) in enumerate([(-0.24, 0.42), (-0.80, 0.50)]):
        add_cat(f"PowerWire_R_{k}", (5.68, -5.45, Z_SIDEWALK + 5.50 + dz), (5.65, 2.68, Z_SIDEWALK + 5.45 + dz), sag=sag)

    return col, wire_curves
