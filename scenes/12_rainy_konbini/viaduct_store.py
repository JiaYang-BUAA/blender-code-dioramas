"""Hero Architecture: 24H Convenience Store nestled warmly underneath a Massive Elevated Highway Viaduct."""
import math
import random
import bpy
import bmesh
from env_base import ensure_collection, add_box, add_cylinder, add_uv_panel, add_tube_curve

Z_GROUND = 0.16
STORE_X0, STORE_X1 = -0.60, 4.40
STORE_Y0, STORE_Y1 = -0.40, 4.20
STORE_H = 3.48
Z_STORE_TOP = Z_GROUND + STORE_H  # 3.64

VIADUCT_Y0, VIADUCT_Y1 = 1.90, 5.90
VIADUCT_YC = 3.90
VIADUCT_Z_BOT = 5.38
VIADUCT_Z_TOP = 6.26
PIER_L_X = -1.52
PIER_R_X = 5.18


def _build_viaduct_taxi(loc, rot_z, mats, col):
    """Stylized midnight Japanese taxi crossing the upper wet highway deck."""
    cx, cy, cz = loc
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def tw(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    # Local faces -Y (so rot_z = -pi/2 faces +X, +pi/2 faces -X)
    add_box("Taxi_Body", (1.46, 3.36, 0.54), tw(0, 0.0, 0.52), (0, 0, rot_z), mats["car_taxi"], col, bevel=0.10, bevel_segments=3, smooth=True)
    add_box("Taxi_Hood", (1.32, 0.92, 0.18), tw(0, -1.06, 0.76), (0.06, 0, rot_z), mats["car_taxi"], col, bevel=0.05, bevel_segments=3, smooth=True)
    # Iconic amber-gold taxi side stripe
    for sx in (-0.735, 0.735):
        add_box(f"Taxi_Stripe_{sx:.2f}", (0.02, 2.96, 0.075), tw(sx, 0.0, 0.54), (0, 0, rot_z), mats["curb_yellow"], col)
    # Dark reflective glass greenhouse + slim pillars + contrasting two-tone silver-white roof cap!
    add_box("Taxi_Glass", (1.22, 1.54, 0.42), tw(0, 0.12, 0.98), (0, 0, rot_z), mats["car_glass"], col, bevel=0.07, bevel_segments=2, smooth=True)
    add_box("Taxi_Roof", (1.24, 1.48, 0.11), tw(0, 0.14, 1.22), (0, 0, rot_z), mats["car_taxi_top"], col, bevel=0.045, bevel_segments=3, smooth=True)
    for px_s in (-0.59, 0.59):
        add_box(f"Taxi_PA_{px_s:.2f}", (0.055, 0.07, 0.44), tw(px_s, -0.58, 0.98), (-0.28, 0, rot_z), mats["car_taxi_top"], col)
        add_box(f"Taxi_PB_{px_s:.2f}", (0.055, 0.07, 0.43), tw(px_s, 0.12, 0.98), (0, 0, rot_z), mats["car_taxi_top"], col)
        add_box(f"Taxi_PC_{px_s:.2f}", (0.055, 0.09, 0.44), tw(px_s, 0.80, 0.98), (0.28, 0, rot_z), mats["car_taxi_top"], col)
    # Glowing amber TAXI roof lantern
    add_box("Taxi_Lantern", (0.34, 0.16, 0.14), tw(0, -0.05, 1.33), (0, 0, rot_z), mats["taxi_sign"], col, bevel=0.03)
    # Bumpers & glowing headlights / ruby taillights
    add_box("Taxi_BumperF", (1.48, 0.12, 0.12), tw(0, -1.68, 0.34), (0, 0, rot_z), mats["metal_dark"], col, bevel=0.03)
    add_box("Taxi_BumperR", (1.48, 0.12, 0.12), tw(0, 1.68, 0.34), (0, 0, rot_z), mats["metal_dark"], col, bevel=0.03)
    for sx in (-0.48, 0.48):
        add_box(f"Taxi_HL_{sx:.2f}", (0.22, 0.06, 0.11), tw(sx, -1.67, 0.58), (0, 0, rot_z), mats["headlight"], col, bevel=0.015)
        add_box(f"Taxi_TL_{sx:.2f}", (0.26, 0.06, 0.12), tw(sx, 1.67, 0.58), (0, 0, rot_z), mats["taillight"], col, bevel=0.015)
    # 4 Wheels
    for wx in (-0.69, 0.69):
        for wy in (-1.04, 1.04):
            add_cylinder(f"Taxi_Tire_{wx:.1f}_{wy:.1f}", 0.28, 0.18, tw(wx, wy, 0.28), (0, math.pi / 2, rot_z), segments=22, mat=mats["rubber"], col=col, bevel=0.025)
            add_cylinder(f"Taxi_Rim_{wx:.1f}_{wy:.1f}", 0.16, 0.20, tw(wx, wy, 0.28), (0, math.pi / 2, rot_z), segments=18, mat=mats["galv_steel"], col=col)


def _build_pier(name, px, py, mats, col):
    """Sculpted tapered brutalist concrete viaduct pier with hammerhead cap, steel bearings & rain downpipe."""
    # 1. Stepped chamfered concrete base pedestal (Z = 0.16..0.68)
    add_box(f"{name}_BaseLow", (1.22, 1.82, 0.28), (px, py, Z_GROUND + 0.14), mat=mats["viaduct_pier"], col=col, bevel=0.04)
    add_box(f"{name}_BaseMid", (1.08, 1.64, 0.26), (px, py, Z_GROUND + 0.40), mat=mats["viaduct_pier"], col=col, bevel=0.03)

    # 2. Tapered brutalist concrete column shaft via custom bmesh (Z = 0.52..4.48)
    bm = bmesh.new()
    z_lo, z_hi = Z_GROUND + 0.50, 4.50
    w_lo, d_lo = 0.49, 0.75
    w_hi, d_hi = 0.41, 0.64
    v0 = [
        bm.verts.new((-w_lo, -d_lo, z_lo)),
        bm.verts.new((w_lo, -d_lo, z_lo)),
        bm.verts.new((w_lo, d_lo, z_lo)),
        bm.verts.new((-w_lo, d_lo, z_lo)),
    ]
    v1 = [
        bm.verts.new((-w_hi, -d_hi, z_hi)),
        bm.verts.new((w_hi, -d_hi, z_hi)),
        bm.verts.new((w_hi, d_hi, z_hi)),
        bm.verts.new((-w_hi, d_hi, z_hi)),
    ]
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.07, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(f"{name}_Shaft")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}_Shaft", mesh)
    obj.location = (px, py, 0.0)
    obj.data.materials.append(mats["viaduct_pier"])
    col.objects.link(obj)

    # Horizontal concrete formwork seam bands along pier shaft
    for rz in (1.55, 2.55, 3.55):
        t = (rz - z_lo) / (z_hi - z_lo)
        sx = (w_lo * (1 - t) + w_hi * t) * 2.0 + 0.03
        sy = (d_lo * (1 - t) + d_hi * t) * 2.0 + 0.03
        add_box(f"{name}_Seam_{rz:.1f}", (sx, sy, 0.04), (px, py, rz), mat=mats["metal_dark"], col=col)

    # Pedestrian height yellow-black reflective safety collar on pier
    for k, cz in enumerate((0.80, 0.96, 1.12)):
        add_box(f"{name}_Hazard_{k}", (1.00, 1.50, 0.14), (px, py, cz), mat=mats["curb_yellow"] if k % 2 == 0 else mats["curb_black"], col=col, bevel=0.01)

    # 3. Sculpted Flared Brutalist Hammerhead Pier Cap (Z = 4.46..5.24, spanning Y = 2.25..5.55)
    bm_cap = bmesh.new()
    zc0, zc1, zc2 = 4.46, 4.92, 5.24
    # Bottom matches pier top, flares out gracefully along Y
    b0 = [
        bm_cap.verts.new((-0.46, -0.70, zc0)),
        bm_cap.verts.new((0.46, -0.70, zc0)),
        bm_cap.verts.new((0.46, 0.70, zc0)),
        bm_cap.verts.new((-0.46, 0.70, zc0)),
    ]
    b1 = [
        bm_cap.verts.new((-0.56, -1.68, zc1)),
        bm_cap.verts.new((0.56, -1.68, zc1)),
        bm_cap.verts.new((0.56, 1.68, zc1)),
        bm_cap.verts.new((-0.56, 1.68, zc1)),
    ]
    b2 = [
        bm_cap.verts.new((-0.56, -1.68, zc2)),
        bm_cap.verts.new((0.56, -1.68, zc2)),
        bm_cap.verts.new((0.56, 1.68, zc2)),
        bm_cap.verts.new((-0.56, 1.68, zc2)),
    ]
    bm_cap.faces.new(list(reversed(b0)))
    bm_cap.faces.new(b2)
    for ring_a, ring_b in ((b0, b1), (b1, b2)):
        for i in range(4):
            j = (i + 1) % 4
            bm_cap.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i]))
    bmesh.ops.bevel(bm_cap, geom=list(bm_cap.edges), offset=0.045, segments=2, affect="EDGES", clamp_overlap=True)
    m_cap = bpy.data.meshes.new(f"{name}_HammerCap")
    bm_cap.to_mesh(m_cap)
    bm_cap.free()
    o_cap = bpy.data.objects.new(f"{name}_HammerCap", m_cap)
    o_cap.location = (px, py, 0.0)
    o_cap.data.materials.append(mats["viaduct_concrete"])
    col.objects.link(o_cap)

    # 4. Four Dark Steel Elastomeric Bridge Bearing Pads (Z = 5.24..5.40)
    for by_off in (-1.28, -0.45, 0.45, 1.28):
        add_box(f"{name}_BearingBase_{by_off:.2f}", (0.64, 0.44, 0.06), (px, py + by_off, 5.27), mat=mats["steel_bearing"], col=col, bevel=0.008)
        add_box(f"{name}_BearingPad_{by_off:.2f}", (0.52, 0.36, 0.09), (px, py + by_off, 5.34), mat=mats["rubber"], col=col, bevel=0.006)
        add_box(f"{name}_BearingTop_{by_off:.2f}", (0.60, 0.42, 0.04), (px, py + by_off, 5.39), mat=mats["steel_bearing"], col=col, bevel=0.006)

    # 5. Vertical Rainwater Drainage Downpipe with steel clamps running down front-left face of pier!
    dx_pipe = -0.52 if px < 0 else 0.52
    dy_pipe = -0.48
    pts_pipe = [
        (px + dx_pipe * 0.65, py - 1.55, 5.55),
        (px + dx_pipe * 0.90, py - 1.48, 5.12),
        (px + dx_pipe, py + dy_pipe, 4.48),
        (px + dx_pipe, py + dy_pipe, Z_GROUND + 0.32),
        (px + dx_pipe * 1.18, py + dy_pipe - 0.14, Z_GROUND + 0.10),
    ]
    add_tube_curve(f"{name}_Downpipe", pts_pipe, radius=0.055, bevel_res=4, mat=mats["galv_steel"], col=col)
    for cz in (1.2, 2.2, 3.2, 4.15):
        add_cylinder(f"{name}_PipeClamp_{cz:.1f}", 0.072, 0.06, (px + dx_pipe, py + dy_pipe, cz), mat=mats["metal_dark"], col=col)


def build_viaduct(mats, col):
    """Massive Elevated Highway Viaduct spanning across the upper-back of the diorama."""
    # 1. Two Sculpted Tapered Brutalist Concrete Bridge Piers
    _build_pier("Pier_L", PIER_L_X, VIADUCT_YC, mats, col)
    _build_pier("Pier_R", PIER_R_X, VIADUCT_YC, mats, col)

    # 2. Multi-Girder Precast Concrete Highway Deck (X in [-6.0, 6.0], Y in [1.90, 5.90], Z = 5.38..6.26)
    # Sculpted chamfered main box girder core
    bm = bmesh.new()
    x0, x1 = -6.00, 6.00
    # Cross-section profile in YZ plane (trapezoidal concrete box girder with overhanging deck wings!)
    prof = [
        (2.45, VIADUCT_Z_BOT),
        (5.35, VIADUCT_Z_BOT),
        (5.58, VIADUCT_Z_BOT + 0.52),
        (VIADUCT_Y1, VIADUCT_Z_BOT + 0.60),
        (VIADUCT_Y1, VIADUCT_Z_TOP),
        (VIADUCT_Y0, VIADUCT_Z_TOP),
        (VIADUCT_Y0, VIADUCT_Z_BOT + 0.60),
        (2.22, VIADUCT_Z_BOT + 0.52),
    ]
    ring_l = [bm.verts.new((x0, py, pz)) for py, pz in prof]
    ring_r = [bm.verts.new((x1, py, pz)) for py, pz in prof]
    bm.faces.new(list(reversed(ring_l)))
    bm.faces.new(ring_r)
    m_n = len(prof)
    for i in range(m_n):
        j = (i + 1) % m_n
        bm.faces.new((ring_l[i], ring_l[j], ring_r[j], ring_r[i]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.03, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new("Viaduct_BoxGirder")
    bm.to_mesh(mesh)
    bm.free()
    deck_obj = bpy.data.objects.new("Viaduct_BoxGirder", mesh)
    deck_obj.data.materials.append(mats["viaduct_concrete"])
    col.objects.link(deck_obj)

    # Underside transverse stiffening ribs & concrete fascia drip groove (strong architectural rhythm!)
    for rx in (-5.2, -3.4, -1.52, 0.35, 2.25, 4.10, 5.18):
        add_box(f"Viaduct_Rib_{rx:.1f}", (0.22, 3.68, 0.16), (rx, VIADUCT_YC, VIADUCT_Z_BOT + 0.44), mat=mats["viaduct_concrete"], col=col, bevel=0.015)
    # Front concrete fascia shadow recess strip
    add_box("Viaduct_FrontTrim", (12.02, 0.08, 0.10), (0.0, VIADUCT_Y0 - 0.02, VIADUCT_Z_TOP - 0.06), mat=mats["metal_dark"], col=col)

    # 3. Wet Glossy Highway Asphalt Surface + Lane Markings + Steel Expansion Joints
    add_box("Viaduct_Asphalt", (11.98, 3.68, 0.05), (0.0, VIADUCT_YC, VIADUCT_Z_TOP + 0.015), mat=mats["viaduct_asphalt"], col=col)
    # Dashed white centerline between the 2 lanes
    for i in range(6):
        add_box(f"Viaduct_Dash_{i}", (1.10, 0.12, 0.008), (-4.75 + i * 1.92, VIADUCT_YC, VIADUCT_Z_TOP + 0.044), mat=mats["road_paint"], col=col)
    # Solid yellow highway shoulder lines
    for sy in (VIADUCT_Y0 + 0.32, VIADUCT_Y1 - 0.32):
        add_box(f"Viaduct_Yellow_{sy:.2f}", (11.96, 0.09, 0.008), (0.0, sy, VIADUCT_Z_TOP + 0.044), mat=mats["road_yellow"], col=col)
    # Steel finger expansion joints aligned with piers
    for ex in (PIER_L_X, PIER_R_X):
        add_box(f"Viaduct_ExpJoint_{ex:.1f}", (0.14, 3.68, 0.014), (ex, VIADUCT_YC, VIADUCT_Z_TOP + 0.042), mat=mats["steel_bearing"], col=col)

    # 4. Concrete Jersey Barriers + Galvanized Steel Tubular Guardrails + Reflectors
    for side, by in [("Front", VIADUCT_Y0 + 0.12), ("Back", VIADUCT_Y1 - 0.12)]:
        # Lower sloped curb toe + main concrete parapet wall
        add_box(f"Viaduct_BarrierToe_{side}", (12.00, 0.30, 0.24), (0.0, by, VIADUCT_Z_TOP + 0.12), mat=mats["viaduct_concrete"], col=col, bevel=0.03)
        add_box(f"Viaduct_BarrierWall_{side}", (12.00, 0.20, 0.68), (0.0, by, VIADUCT_Z_TOP + 0.40), mat=mats["viaduct_concrete"], col=col, bevel=0.025)
        # Galvanized steel guardrail posts + twin horizontal rail tubes on top!
        for px_g in (-5.5, -4.0, -2.5, -1.0, 0.5, 2.0, 3.5, 5.0):
            add_box(f"Viaduct_RailPost_{side}_{px_g:.1f}", (0.06, 0.06, 0.42), (px_g, by, VIADUCT_Z_TOP + 0.92), mat=mats["galv_steel"], col=col)
        add_cylinder(f"Viaduct_RailTop_{side}", 0.028, 12.0, (0.0, by, VIADUCT_Z_TOP + 1.10), (0, math.pi / 2, 0), segments=12, mat=mats["galv_steel"], col=col)
        add_cylinder(f"Viaduct_RailMid_{side}", 0.022, 12.0, (0.0, by, VIADUCT_Z_TOP + 0.90), (0, math.pi / 2, 0), segments=12, mat=mats["galv_steel"], col=col)
    # Glowing amber cat-eye reflector markers along front barrier
    for rx in (-4.8, -3.2, -1.6, 0.0, 1.6, 3.2, 4.8):
        add_box(f"Viaduct_Refl_{rx:.1f}", (0.14, 0.03, 0.06), (rx, VIADUCT_Y0 - 0.005, VIADUCT_Z_TOP + 0.54), mat=mats["neon_amber"], col=col)

    # 5. Highway Signage: Green Directional Sign ("东环高架 · 出口 200m") + Clearance Plaque ("限高 4.5m")
    # Clearance plaque bolted directly onto front deck fascia above the left street!
    add_box("Clearance_PlateBack", (1.28, 0.05, 0.52), (-3.88, VIADUCT_Y0 - 0.03, 5.88), mat=mats["metal_dark"], col=col, bevel=0.01)
    add_uv_panel("Clearance_PlateFace", 1.22, 0.48, (-3.88, VIADUCT_Y0 - 0.062, 5.88), (0, 0, 0), mats["clearance_sign"], col)

    # Green illuminated highway direction sign mounted cleanly above front barrier at X = 2.15
    sx_hw, sy_hw, sz_hw = 2.15, VIADUCT_Y0 + 0.05, VIADUCT_Z_TOP + 1.48
    for ox in (-0.82, 0.82):
        add_cylinder(f"HwSign_Post_{ox:.2f}", 0.042, 1.32, (sx_hw + ox, sy_hw + 0.08, VIADUCT_Z_TOP + 1.12), mat=mats["galv_steel"], col=col)
    add_box("HwSign_Board", (2.36, 0.08, 0.86), (sx_hw, sy_hw - 0.02, sz_hw), mat=mats["metal_dark"], col=col, bevel=0.015)
    add_uv_panel("HwSign_Face", 2.28, 0.80, (sx_hw, sy_hw - 0.065, sz_hw), (0, 0, 0), mats["highway_sign"], col)
    # Small downward sign-illuminator lamps above highway sign
    for ox in (-0.65, 0.65):
        add_tube_curve(f"HwSign_Arm_{ox:.2f}", [(sx_hw + ox, sy_hw, sz_hw + 0.42), (sx_hw + ox, sy_hw - 0.34, sz_hw + 0.48)], radius=0.015, mat=mats["galv_steel"], col=col)
        add_box(f"HwSign_Lamp_{ox:.2f}", (0.14, 0.09, 0.04), (sx_hw + ox, sy_hw - 0.34, sz_hw + 0.46), mat=mats["ceiling_led"], col=col)

    # 6. Two Curved Highway Cobra-Head Streetlights glowing warm sodium amber!
    for idx, lx in enumerate((-3.05, 2.75)):
        base_y = VIADUCT_Y1 - 0.14
        pts_pole = [
            (lx, base_y, VIADUCT_Z_TOP + 0.65),
            (lx, base_y, VIADUCT_Z_TOP + 2.45),
            (lx, base_y - 0.25, VIADUCT_Z_TOP + 2.82),
            (lx, base_y - 0.85, VIADUCT_Z_TOP + 2.98),
            (lx, base_y - 1.55, VIADUCT_Z_TOP + 2.88),
        ]
        add_tube_curve(f"Viaduct_LampPole_{idx}", pts_pole, radius=0.048, radii=[1.25, 1.0, 0.88, 0.78, 0.68], mat=mats["galv_steel"], col=col)
        add_box(f"Viaduct_LampHead_{idx}", (0.24, 0.52, 0.11), (lx, base_y - 1.66, VIADUCT_Z_TOP + 2.86), (0.10, 0, 0), mat=mats["metal_pole"], col=col, bevel=0.03)
        add_box(f"Viaduct_LampBulb_{idx}", (0.18, 0.38, 0.04), (lx, base_y - 1.66, VIADUCT_Z_TOP + 2.79), (0.10, 0, 0), mat=mats["highway_lamp"], col=col, bevel=0.01)

    # 7. Stylized Midnight Taxi driving across upper wet highway deck (facing -X)!
    _build_viaduct_taxi((-0.45, 3.06, VIADUCT_Z_TOP + 0.04), math.pi / 2, mats, col)


def _build_store_interior(mats, col):
    """Brightly lit, hyper-detailed 24H convenience store interior visible straight through wide glass walls."""
    z0 = Z_GROUND + 0.04  # Interior floor top (0.20)

    # 1. Warm Glossy Interior Tile Floor & Ceiling Slab
    add_box("Store_Floor_Tile", (4.92, 4.52, 0.06), (1.90, 1.90, Z_GROUND + 0.02), mat=mats["store_floor"], col=col)
    add_box("Store_Ceiling_Panel", (4.86, 4.46, 0.08), (1.90, 1.90, Z_GROUND + 2.96), mat=mats["store_wall_in"], col=col)

    # 3 Bright Linear Ceiling LED Light Strips (creates iconic radiant konbini interior glow!)
    for idx, cy in enumerate((0.55, 1.85, 3.15)):
        add_box(f"Store_LED_Housing_{idx}", (3.80, 0.24, 0.05), (1.85, cy, Z_GROUND + 2.90), mat=mats["shelf_white"], col=col)
        add_box(f"Store_LED_Strip_{idx}", (3.70, 0.16, 0.03), (1.85, cy, Z_GROUND + 2.87), mat=mats["ceiling_led"], col=col)

    # 2. Glowing Back-Wall Refrigerated Drink Coolers along +X wall & +Y wall!
    # Back +X Cooler Wall (facing -X toward main entrance glass!)
    add_box("Cooler_BackX_Body", (0.58, 3.35, 2.28), (4.05, 2.02, z0 + 1.14), mat=mats["metal_dark"], col=col, bevel=0.02)
    add_uv_panel("Cooler_BackX_Drinks", 3.18, 2.06, (3.75, 2.02, z0 + 1.16), (0, 0, -math.pi / 2), mats["cooler_drinks"], col)
    # Back +Y Cooler Wall (facing -Y toward front-right glass!)
    add_box("Cooler_BackY_Body", (3.25, 0.56, 2.28), (1.85, 3.84, z0 + 1.14), mat=mats["metal_dark"], col=col, bevel=0.02)
    add_uv_panel("Cooler_BackY_Drinks", 3.10, 2.06, (1.85, 3.55, z0 + 1.16), (0, 0, 0), mats["cooler_drinks"], col)

    # 3. Checkout Counter + POS Register + Steaming Oden Case + Bun Warmer + Coffee Machine!
    # Positioned near front-right interior (X = 0.25..2.35, Y = 0.02..0.72) — visible from BOTH -X and -Y windows!
    add_box("Counter_Base", (2.20, 0.64, 0.88), (1.35, 0.42, z0 + 0.44), mat=mats["counter_wood"], col=col, bevel=0.015)
    add_box("Counter_Top", (2.28, 0.72, 0.06), (1.35, 0.42, z0 + 0.90), mat=mats["counter_top"], col=col, bevel=0.01)
    # Emerald accent stripe along front of counter
    add_box("Counter_Stripe", (2.22, 0.02, 0.09), (1.35, 0.09, z0 + 0.74), mat=mats["fascia_green"], col=col)
    # POS Cash Register + Screen at left end of counter
    add_box("POS_Base", (0.36, 0.34, 0.12), (0.48, 0.42, z0 + 0.99), mat=mats["metal_dark"], col=col, bevel=0.01)
    add_box("POS_Screen", (0.28, 0.04, 0.22), (0.48, 0.46, z0 + 1.18), (-0.20, 0, 0), mat=mats["metal_dark"], col=col, bevel=0.01)
    add_box("POS_Glow", (0.23, 0.02, 0.17), (0.48, 0.44, z0 + 1.18), (-0.20, 0, 0), mats["neon_cyan"], col=col)

    # Glowing Steaming Hot Oden (关东煮) Display Case!
    ox, oy = 1.05, 0.36
    add_box("Oden_Tub", (0.56, 0.40, 0.18), (ox, oy, z0 + 1.02), mat=mats["galv_steel"], col=col, bevel=0.01)
    add_box("Oden_Broth", (0.50, 0.34, 0.04), (ox, oy, z0 + 1.10), mat=mats["broth_amber"], col=col)
    # Partition dividers + cute oden items (daikon rounds, eggs, fishcakes)
    for dx in (-0.08, 0.08):
        add_box(f"Oden_Div_{dx:.2f}", (0.015, 0.34, 0.08), (ox + dx, oy, z0 + 1.11), mat=mats["galv_steel"], col=col)
    oden_items = [
        (-0.16, -0.07, mats["snack_cream"]), (-0.16, 0.07, mats["snack_orange"]),
        (0.0, -0.07, mats["snack_yellow"]), (0.0, 0.07, mats["snack_brown"]),
        (0.16, -0.07, mats["snack_orange"]), (0.16, 0.07, mats["snack_cream"]),
    ]
    for idx, (dx, dy, imat) in enumerate(oden_items):
        add_cylinder(f"Oden_Food_{idx}", 0.042, 0.055, (ox + dx, oy + dy, z0 + 1.13), mat=imat, col=col)
    # Warm sneeze guard glass + glowing amber food-warmer light strip!
    add_box("Oden_GlassFront", (0.56, 0.02, 0.28), (ox, oy - 0.19, z0 + 1.24), mat=mats["glass_clear"], col=col)
    add_box("Oden_GlassTop", (0.56, 0.34, 0.02), (ox, oy - 0.02, z0 + 1.38), mat=mats["glass_clear"], col=col)
    add_box("Oden_WarmBar", (0.50, 0.05, 0.04), (ox, oy - 0.04, z0 + 1.35), mat=mats["oden_warm"], col=col)
    # Subtle warm rising steam wisps above oden case
    for i, (sx, sy, sh) in enumerate([(-0.14, 0.0, 0.28), (0.02, 0.04, 0.36), (0.15, -0.03, 0.26)]):
        add_cylinder(f"Oden_Steam_{i}", 0.028, sh, (ox + sx, oy + sy, z0 + 1.32 + sh * 0.45), (0.12, -0.08, 0), radius2=0.065, mat=mats["steam"], col=col)

    # Steamed Bun (包子) Glowing Warmer Cabinet
    bx_w, by_w = 1.62, 0.36
    add_box("BunWarmer_Base", (0.36, 0.36, 0.10), (bx_w, by_w, z0 + 0.98), mat=mats["fascia_orange"], col=col, bevel=0.01)
    add_box("BunWarmer_Top", (0.36, 0.36, 0.07), (bx_w, by_w, z0 + 1.46), mat=mats["fascia_orange"], col=col, bevel=0.01)
    add_box("BunWarmer_Glow", (0.30, 0.30, 0.03), (bx_w, by_w, z0 + 1.41), mat=mats["oden_warm"], col=col)
    add_box("BunWarmer_Glass", (0.34, 0.34, 0.40), (bx_w, by_w, z0 + 1.22), mat=mats["glass_clear"], col=col)
    for tz in (1.10, 1.26):
        add_box(f"Bun_Tray_{tz:.2f}", (0.28, 0.28, 0.015), (bx_w, by_w, z0 + tz), mat=mats["galv_steel"], col=col)
        for dx in (-0.07, 0.07):
            for dy in (-0.07, 0.07):
                add_cylinder(f"Bun_{tz:.2f}_{dx:.2f}_{dy:.2f}", 0.042, 0.045, (bx_w + dx, by_w + dy, z0 + tz + 0.03), radius2=0.028, mat=mats["ceramic_white"], col=col)

    # Self-Serve Hot Coffee Dispenser at right end of counter
    cx_m, cy_m = 2.12, 0.40
    add_box("Coffee_MachBody", (0.34, 0.38, 0.56), (cx_m, cy_m, z0 + 1.21), mat=mats["metal_dark"], col=col, bevel=0.015)
    add_box("Coffee_MachTrim", (0.30, 0.03, 0.44), (cx_m, cy_m - 0.18, z0 + 1.22), mat=mats["galv_steel"], col=col)
    add_box("Coffee_MachLED", (0.20, 0.02, 0.07), (cx_m, cy_m - 0.195, z0 + 1.38), mat=mats["neon_amber"], col=col)
    add_cylinder("Coffee_CupStack", 0.042, 0.26, (cx_m + 0.24, cy_m - 0.06, z0 + 1.06), radius2=0.048, mat=mats["ceramic_white"], col=col)

    # 4. Three Rows of Brightly Lit, Packed Convenience Store Snack / Grocery Gondola Shelves!
    rng = random.Random(2026)
    snack_mats = [
        mats["snack_red"], mats["snack_orange"], mats["snack_yellow"],
        mats["snack_green"], mats["snack_blue"], mats["snack_pink"],
        mats["snack_purple"], mats["snack_cream"],
    ]
    gondola_ys = [1.46, 2.26, 3.04]
    for gi, gy in enumerate(gondola_ys):
        gx0, gx1 = 0.62, 2.86
        g_len = gx1 - gx0
        gx_mid = (gx0 + gx1) * 0.5
        # Central spine & end panels
        add_box(f"Gondola_Spine_{gi}", (g_len, 0.05, 1.46), (gx_mid, gy, z0 + 0.73), mat=mats["shelf_white"], col=col)
        add_box(f"Gondola_Base_{gi}", (g_len + 0.06, 0.54, 0.12), (gx_mid, gy, z0 + 0.06), mat=mats["metal_dark"], col=col)
        # Bright end-cap promotion sign facing -X entrance!
        add_box(f"Gondola_EndCap_{gi}", (0.06, 0.54, 1.48), (gx0 - 0.03, gy, z0 + 0.74), mat=mats["shelf_white"], col=col)
        add_box(f"Gondola_EndBand_{gi}", (0.07, 0.52, 0.14), (gx0 - 0.035, gy, z0 + 1.38), mat=mats["fascia_orange"] if gi % 2 == 0 else mats["fascia_green"], col=col)
        # 4 shelf tiers on both sides of gondola packed with colorful goods!
        for ti, tz in enumerate((0.14, 0.50, 0.86, 1.20)):
            add_box(f"Gondola_Shelf_{gi}_{ti}", (g_len, 0.52, 0.03), (gx_mid, gy, z0 + tz), mat=mats["shelf_white"], col=col)
            # Emerald/orange price strip along shelf front
            for sy_s in (-0.262, 0.262):
                add_box(f"Gondola_Price_{gi}_{ti}_{sy_s:.1f}", (g_len, 0.012, 0.032), (gx_mid, gy + sy_s, z0 + tz), mat=mats["fascia_green"] if ti % 2 == 0 else mats["fascia_orange"], col=col)
            # Colorful snack boxes, cup noodles & bento items along both faces!
            for side_y in (-0.15, 0.15):
                x_cur = gx0 + 0.12
                k_item = 0
                while x_cur < gx1 - 0.10:
                    iw = rng.uniform(0.11, 0.20)
                    ih = rng.uniform(0.14, 0.25)
                    id_ = rng.uniform(0.11, 0.16)
                    imat = rng.choice(snack_mats)
                    if k_item % 5 == 0:
                        add_cylinder(
                            f"CupNoodle_{gi}_{ti}_{side_y:.1f}_{k_item}",
                            iw * 0.42, ih * 0.82,
                            (x_cur + iw * 0.5, gy + side_y, z0 + tz + 0.015 + ih * 0.41),
                            radius2=iw * 0.48, segments=12, mat=imat, col=col,
                        )
                    else:
                        add_box(
                            f"Snack_{gi}_{ti}_{side_y:.1f}_{k_item}",
                            (iw, id_, ih),
                            (x_cur + iw * 0.5, gy + side_y, z0 + tz + 0.015 + ih * 0.5),
                            (0, 0, rng.uniform(-0.08, 0.08)),
                            mat=imat, col=col, bevel=0.008,
                        )
                    x_cur += iw + rng.uniform(0.03, 0.06)
                    k_item += 1

    # 5. Low Window Magazine Reading Rack along -Y window sill!
    add_box("MagRack_Body", (1.85, 0.22, 0.56), (1.05, -0.22, z0 + 0.28), mat=mats["shelf_white"], col=col, bevel=0.01)
    for mi in range(9):
        add_box(
            f"Mag_{mi}",
            (0.16, 0.03, 0.24),
            (0.24 + mi * 0.20, -0.25, z0 + 0.64),
            (-0.22, 0, 0),
            mat=snack_mats[mi % len(snack_mats)],
            col=col,
        )


def build_convenience_store(mats, col):
    """Warmly glowing 24H convenience store tucked underneath the elevated viaduct."""
    z0 = Z_GROUND
    cx = (STORE_X0 + STORE_X1) * 0.5  # 1.90
    cy = (STORE_Y0 + STORE_Y1) * 0.5  # 1.90

    # 1. Solid Rear Walls (+X = 4.40, +Y = 4.20) & Solid Right Utility Wall on -Y (X = 2.40..4.40) for Vending Machines!
    add_box("Store_BackWall_X", (0.22, 4.64, STORE_H), (STORE_X1 - 0.09, cy, z0 + STORE_H * 0.5), mat=mats["store_tile"], col=col, bevel=0.015)
    add_box("Store_BackWall_Y", (5.04, 0.22, STORE_H), (cx, STORE_Y1 - 0.09, z0 + STORE_H * 0.5), mat=mats["store_tile"], col=col, bevel=0.015)
    # Right solid utility wall on -Y face behind the 2 vending machines (X = 2.38..4.40)
    add_box("Store_UtilWall_Y", (2.06, 0.22, STORE_H), (3.38, STORE_Y0 + 0.09, z0 + STORE_H * 0.5), mat=mats["store_tile"], col=col, bevel=0.015)
    # Corner structural columns (crisp dark anodized aluminum / charcoal plinth)
    for col_x, col_y in [(STORE_X0 + 0.08, STORE_Y0 + 0.08), (STORE_X0 + 0.08, STORE_Y1 - 0.08), (2.36, STORE_Y0 + 0.08)]:
        add_box(f"Store_Col_{col_x:.1f}_{col_y:.1f}", (0.18, 0.18, STORE_H), (col_x, col_y, z0 + STORE_H * 0.5), mat=mats["store_plinth"], col=col, bevel=0.012)

    # 2. Low Charcoal Plinth Bases under Wide Display Glass Walls
    # -X display plinths flanking sliding door (door at Y = 1.05..2.55)
    add_box("Store_Plinth_XL1", (0.16, 1.38, 0.36), (STORE_X0 + 0.06, 0.36, z0 + 0.18), mat=mats["store_plinth"], col=col, bevel=0.01)
    add_box("Store_Plinth_XL2", (0.16, 1.62, 0.36), (STORE_X0 + 0.06, 3.36, z0 + 0.18), mat=mats["store_plinth"], col=col, bevel=0.01)
    # -Y display plinth (X = -0.52..2.36)
    add_box("Store_Plinth_Y", (2.88, 0.16, 0.36), (0.92, STORE_Y0 + 0.06, z0 + 0.18), mat=mats["store_plinth"], col=col, bevel=0.01)

    # 3. Wide Crystal-Clear Storefront Glass Walls + Slim Aluminum Mullions!
    # -X Left & Right Display Windows (Z = 0.52..2.66)
    add_box("Store_Glass_X1", (0.024, 1.32, 2.14), (STORE_X0 + 0.04, 0.36, z0 + 1.43), mat=mats["glass_clear"], col=col)
    add_box("Store_Glass_X2", (0.024, 1.56, 2.14), (STORE_X0 + 0.04, 3.36, z0 + 1.43), mat=mats["glass_clear"], col=col)
    # -X Automatic Sliding Glass Doors (Y = 1.05..2.55, slightly cracked open by 0.14m for welcoming feel!)
    add_box("Store_DoorFrame_L", (0.07, 0.07, 2.48), (STORE_X0 + 0.04, 1.06, z0 + 1.24), mat=mats["galv_steel"], col=col)
    add_box("Store_DoorFrame_R", (0.07, 0.07, 2.48), (STORE_X0 + 0.04, 2.54, z0 + 1.24), mat=mats["galv_steel"], col=col)
    add_box("Store_DoorHeader", (0.14, 1.56, 0.16), (STORE_X0 + 0.02, 1.80, z0 + 2.46), mat=mats["metal_dark"], col=col, bevel=0.01)
    add_box("Store_DoorSensor", (0.08, 0.24, 0.06), (STORE_X0 - 0.05, 1.80, z0 + 2.52), mat=mats["metal_dark"], col=col)
    # Sliding door leaves with slim chrome frames & green/white safety decals
    for dy_leaf, sname in [(1.38, "L"), (2.22, "R")]:
        add_box(f"Store_DoorGlass_{sname}", (0.02, 0.66, 2.30), (STORE_X0 + 0.02, dy_leaf, z0 + 1.18), mat=mats["glass_clear"], col=col)
        add_box(f"Store_DoorTrimB_{sname}", (0.045, 0.68, 0.10), (STORE_X0 + 0.02, dy_leaf, z0 + 0.07), mat=mats["galv_steel"], col=col)
        add_box(f"Store_DoorTrimT_{sname}", (0.045, 0.68, 0.06), (STORE_X0 + 0.02, dy_leaf, z0 + 2.33), mat=mats["galv_steel"], col=col)
        add_box(f"Store_DoorDecalG_{sname}", (0.03, 0.62, 0.055), (STORE_X0 + 0.015, dy_leaf, z0 + 1.18), mat=mats["fascia_green"], col=col)
        add_box(f"Store_DoorDecalO_{sname}", (0.03, 0.62, 0.035), (STORE_X0 + 0.015, dy_leaf, z0 + 1.11), mat=mats["fascia_orange"], col=col)
    # Dark wet rubber entrance doormat outside sliding doors
    add_box("Store_DoorMat", (0.58, 1.38, 0.016), (STORE_X0 - 0.34, 1.80, z0 + 0.008), mat=mats["rubber"], col=col, bevel=0.005)

    # -Y Wide Display Glass Window (X = -0.48..2.32, Z = 0.52..2.66) + 2 slim mullions
    add_box("Store_Glass_Y", (2.78, 0.024, 2.14), (0.92, STORE_Y0 + 0.04, z0 + 1.43), mat=mats["glass_clear"], col=col)
    for mx in (0.45, 1.40):
        add_box(f"Store_MullionY_{mx:.2f}", (0.05, 0.08, 2.18), (mx, STORE_Y0 + 0.04, z0 + 1.43), mat=mats["galv_steel"], col=col)
    add_box("Store_MullionX_Mid", (0.08, 0.05, 2.18), (STORE_X0 + 0.04, 3.36, z0 + 1.43), mat=mats["galv_steel"], col=col)
    # Horizontal sill rails
    add_box("Store_SillRail_Y", (2.82, 0.09, 0.05), (0.92, STORE_Y0 + 0.04, z0 + 0.38), mat=mats["galv_steel"], col=col)
    add_box("Store_SillRail_X1", (0.09, 1.36, 0.05), (STORE_X0 + 0.04, 0.36, z0 + 0.38), mat=mats["galv_steel"], col=col)
    add_box("Store_SillRail_X2", (0.09, 1.60, 0.05), (STORE_X0 + 0.04, 3.36, z0 + 0.38), mat=mats["galv_steel"], col=col)

    # Window promo poster inside front-left glass pane ("深夜暖心热食 · 关东煮")
    add_uv_panel("Store_WindowPoster", 0.52, 0.74, (STORE_X0 + 0.08, 0.38, z0 + 1.50), (0, 0, -math.pi / 2), mats["store_poster"], col)

    # 4. Signature Illuminated Tri-Color Overhanging Fascia Canopy (Z = 2.66..3.64)
    # Projects 0.28m past -X and -Y walls to shelter customers from rain!
    fx0, fx1 = STORE_X0 - 0.28, STORE_X1 + 0.06
    fy0, fy1 = STORE_Y0 - 0.28, STORE_Y1 + 0.06
    fw, fd = fx1 - fx0, fy1 - fy0
    fcx, fcy = (fx0 + fx1) * 0.5, (fy0 + fy1) * 0.5

    # Fascia structural housing box (Z = 2.66..3.58)
    add_box("Fascia_Housing", (fw, fd, 0.90), (fcx, fcy, z0 + 2.95), mat=mats["store_plinth"], col=col, bevel=0.02)
    # Top glowing emerald-green continuous band wrap (Z = 3.38..3.52)
    add_box("Fascia_Band_Green", (fw + 0.04, fd + 0.04, 0.13), (fcx, fcy, z0 + 3.32), mat=mats["fascia_green"], col=col, bevel=0.01)
    # Bottom glowing coral-orange continuous band wrap (Z = 2.69..2.81)
    add_box("Fascia_Band_Orange", (fw + 0.04, fd + 0.04, 0.11), (fcx, fcy, z0 + 2.58), mat=mats["fascia_orange"], col=col, bevel=0.01)
    # Middle white backlit fascia glow band wrap
    add_box("Fascia_Band_White", (fw + 0.02, fd + 0.02, 0.62), (fcx, fcy, z0 + 2.95), mat=mats["fascia_white"], col=col, bevel=0.008)

    # Crisp Backlit PIL Signboard Panels on BOTH -X and -Y Fascia Faces!
    # -X Main Signboard ("24H 便利店 · 深夜食堂")
    add_uv_panel(
        "Signboard_Main_X",
        4.60, 0.88,
        (fx0 - 0.025, fcy - 0.02, z0 + 2.95),
        (0, 0, -math.pi / 2),
        mats["signboard_main"],
        col,
    )
    # -Y Side Signboard ("24H 便利店 · 关东煮 · 热咖啡")
    add_uv_panel(
        "Signboard_Side_Y",
        4.96, 0.88,
        (fcx + 0.02, fy0 - 0.025, z0 + 2.95),
        (0, 0, 0.0),
        mats["signboard_side"],
        col,
    )

    # Recessed Warm Soffit Downlights under the overhanging rain canopy (Z = 2.64)
    for dy_l in (0.20, 1.35, 2.35, 3.45):
        add_cylinder(f"Soffit_LampX_{dy_l:.1f}", 0.075, 0.03, (STORE_X0 - 0.14, dy_l, z0 + 2.50), mat=mats["ceiling_led"], col=col)
    for dx_l in (0.15, 1.35, 2.85, 3.92):
        add_cylinder(f"Soffit_LampY_{dx_l:.1f}", 0.075, 0.03, (dx_l, STORE_Y0 - 0.14, z0 + 2.50), mat=mats["ceiling_led"], col=col)

    # 5. Vertical Glowing Neon Blade Sign at Front-Left Corner ("24H 营业中 / 关东煮 · 热咖啡")
    # Mounted cleanly BELOW the overhanging tri-color fascia (Z = 0.94..2.62) so BOTH horizontal signboards
    # stay 100% unobstructed while the vertical neon sign reflects vividly down into the huge corner puddle!
    nx, ny, nz = -1.04, -0.44, 1.88
    nw, nd, nh = 0.52, 0.13, 1.62
    # Heavy steel wall brackets anchoring blade sign to store corner column
    for bz in (1.32, 2.42):
        add_box(f"Neon_Bracket_{bz:.1f}", (0.36, 0.07, 0.07), (-0.72, ny, bz), mat=mats["metal_dark"], col=col)
    # Dark metallic lightbox body
    add_box("Neon_Blade_Box", (nw, nd, nh), (nx, ny, nz), mat=mats["metal_dark"], col=col, bevel=0.018)
    # Backlit neon PIL face on -Y (front toward Hero/Alt) AND +Y (back toward -X closeup)
    add_uv_panel("Neon_Blade_Front", nw - 0.04, nh - 0.04, (nx, ny - nd * 0.5 - 0.008, nz), (0, 0, 0.0), mats["neon_vertical"], col)
    add_uv_panel("Neon_Blade_Back", nw - 0.04, nh - 0.04, (nx, ny + nd * 0.5 + 0.008, nz), (0, 0, math.pi), mats["neon_vertical"], col)
    # Real 3D glowing cyan neon perimeter frame tubes around the vertical sign edges!
    for sy_t in (-nd * 0.5 - 0.014, nd * 0.5 + 0.014):
        pts_frame = [
            (nx - nw * 0.49, ny + sy_t, nz - nh * 0.49),
            (nx + nw * 0.49, ny + sy_t, nz - nh * 0.49),
            (nx + nw * 0.49, ny + sy_t, nz + nh * 0.49),
            (nx - nw * 0.49, ny + sy_t, nz + nh * 0.49),
            (nx - nw * 0.49, ny + sy_t, nz - nh * 0.49),
        ]
        add_tube_curve(f"Neon_TubeFrame_{sy_t:.2f}", pts_frame, radius=0.014, bevel_res=3, mat=mats["neon_cyan"], col=col)
    # Glowing coral accent neon side strip along outer vertical edge (-X)
    add_tube_curve(
        "Neon_EdgeStrip",
        [(nx - nw * 0.52, ny, nz - nh * 0.46), (nx - nw * 0.52, ny, nz + nh * 0.46)],
        radius=0.018, bevel_res=3, mat=mats["neon_coral"], col=col,
    )
    # Small glowing neon horizontal accent bar hanging inside top of -Y window glass!
    add_tube_curve(
        "Window_NeonBar_Y",
        [(0.58, STORE_Y0 + 0.14, z0 + 2.28), (1.32, STORE_Y0 + 0.14, z0 + 2.28)],
        radius=0.016, bevel_res=3, mat=mats["neon_coral"], col=col,
    )

    # 6. Rooftop Parapet & Mechanical HVAC Units (tucked cleanly beneath viaduct box girder!)
    z_roof = Z_STORE_TOP  # 3.64
    add_box("Store_Roof_Slab", (5.16, 4.76, 0.14), (cx - 0.06, cy - 0.06, z_roof - 0.02), mat=mats["viaduct_concrete"], col=col, bevel=0.015)
    # Low perimeter roof parapet lip
    add_box("Store_Parapet_N", (5.20, 0.14, 0.24), (cx - 0.06, STORE_Y1 - 0.02, z_roof + 0.14), mat=mats["store_plinth"], col=col)
    add_box("Store_Parapet_E", (0.14, 4.78, 0.24), (STORE_X1 - 0.02, cy - 0.06, z_roof + 0.14), mat=mats["store_plinth"], col=col)
    # Twin galvanized rooftop HVAC chiller/condenser boxes + fan grilles + ducting
    for idx, (hx, hy) in enumerate([(0.85, 0.72), (2.25, 0.72)]):
        add_box(f"Roof_HVAC_{idx}", (0.98, 0.68, 0.62), (hx, hy, z_roof + 0.36), mat=mats["galv_steel"], col=col, bevel=0.02)
        add_cylinder(f"Roof_HVAC_Fan_{idx}", 0.24, 0.06, (hx - 0.18, hy - 0.34, z_roof + 0.36), (math.pi / 2, 0, 0), mat=mats["metal_dark"], col=col)
        add_box(f"Roof_HVAC_Louvre_{idx}", (0.34, 0.04, 0.42), (hx + 0.24, hy - 0.34, z_roof + 0.36), mat=mats["metal_dark"], col=col)
    # Exhaust duct running back toward viaduct shadow
    add_box("Roof_ExhaustDuct", (0.36, 2.20, 0.30), (3.45, 1.55, z_roof + 0.24), mat=mats["galv_steel"], col=col, bevel=0.015)

    # 7. Populate Warm Bright Interior
    _build_store_interior(mats, col)


def build_viaduct_and_store(mats):
    col_store = ensure_collection("02_Convenience_Store")
    col_viaduct = ensure_collection("03_Highway_Viaduct")
    build_convenience_store(mats, col_store)
    build_viaduct(mats, col_viaduct)
    return col_store, col_viaduct
