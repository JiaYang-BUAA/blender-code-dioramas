import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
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

DESK_Z = 0.76
WALL_X = 3.88
WALL_Y = 3.88


def build_hero_walnut_desk(M, col):
    # Main Desk Wing along +X brick wall: X in [3.02, 3.86], Y in [-0.95, 3.84], top Z = DESK_Z (0.76)
    make_box("WalnutDesk_MainTop", size=(0.84, 4.79, 0.052), loc=(3.44, 1.445, DESK_Z - 0.026), mat=M["walnut_hero"], bevel=0.010, col=col)
    # Return Desk Wing along +Y plaster wall: X in [0.46, 3.02], Y in [3.10, 3.84], top Z = DESK_Z (0.76)
    make_box("WalnutDesk_ReturnTop", size=(2.58, 0.74, 0.052), loc=(1.74, 3.47, DESK_Z - 0.026), mat=M["walnut_hero"], bevel=0.010, col=col)

    # 3-Drawer Alex-style Pedestal Cabinet under -Y end of main desk (X in [3.10, 3.82], Y in [-0.90, -0.34])
    ped_h = DESK_Z - 0.052 - FLOOR_Z
    make_box("DeskPedestal_Body", size=(0.72, 0.56, ped_h), loc=(3.46, -0.62, FLOOR_Z + ped_h * 0.5), mat=M["darkroom_cabinet"], bevel=0.008, col=col)
    for idx, dz in enumerate([0.16, 0.38, 0.58]):
        make_box(f"DeskPedestal_Drawer_{idx}", size=(0.024, 0.50, 0.17), loc=(3.095, -0.62, FLOOR_Z + dz), mat=M["walnut_hero"], bevel=0.004, col=col)
        make_box(f"DeskPedestal_Pull_{idx}", size=(0.022, 0.12, 0.014), loc=(3.078, -0.62, FLOOR_Z + dz + 0.01), mat=M["warm_brass"], bevel=0.003, col=col)

    # Matte-Black Steel Trapezoid Desk Legs (front-left return leg & middle/corner legs)
    def make_steel_frame_leg(name, lx, ly, w_x, w_y):
        h = DESK_Z - 0.052 - FLOOR_Z
        z0 = FLOOR_Z + 0.02
        z1 = FLOOR_Z + h - 0.02
        pts = [
            (lx - w_x * 0.5, ly - w_y * 0.5, z0),
            (lx - w_x * 0.5, ly - w_y * 0.5, z1),
            (lx + w_x * 0.5, ly + w_y * 0.5, z1),
            (lx + w_x * 0.5, ly + w_y * 0.5, z0),
        ]
        make_tube(name, pts, radius=0.022, verts=8, mat=M["matte_black_metal"], closed=True, col=col)

    make_steel_frame_leg("DeskLeg_ReturnEnd", 0.58, 3.47, 0.0, 0.62)
    make_steel_frame_leg("DeskLeg_MidCorner", 3.06, 3.16, 0.0, 0.04)
    make_cyl("DeskLeg_CornerPost", radius=0.024, depth=ped_h, loc=(3.78, 3.76, FLOOR_Z + ped_h * 0.5), verts=12, mat=M["matte_black_metal"], col=col)
    make_cyl("DeskLeg_MidMain", radius=0.024, depth=ped_h, loc=(3.78, 1.55, FLOOR_Z + ped_h * 0.5), verts=12, mat=M["matte_black_metal"], col=col)

    # Subtle Warm Amber LED Bias Strip along back edge of main desk (glowing up the exposed red brick!)
    make_box("Desk_BiasLedStrip", size=(0.016, 3.40, 0.016), loc=(3.86, 1.15, DESK_Z - 0.012), mat=M["warm_led_strip"], col=col)


def build_monitors_keyboard_and_desk_gear(M, col):
    # 1. Dual Thin-Bezel Monitors on Articulated Monitor Arm!
    # Rear desk clamp & dual gas-spring arms at (3.80, 1.38, DESK_Z)
    make_box("MonitorArm_Clamp", size=(0.10, 0.12, 0.09), loc=(3.82, 1.38, DESK_Z + 0.03), mat=M["matte_black_metal"], bevel=0.006, col=col)
    make_cyl("MonitorArm_Post", radius=0.022, depth=0.38, loc=(3.80, 1.38, DESK_Z + 0.22), verts=16, mat=M["matte_black_metal"], col=col)
    make_tube("MonitorArm_Main", [(3.80, 1.38, DESK_Z + 0.34), (3.74, 1.10, DESK_Z + 0.39), (3.65, 0.88, DESK_Z + 0.39)], radius=0.016, verts=12, mat=M["anodized_slate"], col=col)
    make_tube("MonitorArm_Sec", [(3.80, 1.38, DESK_Z + 0.36), (3.72, 1.54, DESK_Z + 0.42), (3.58, 1.64, DESK_Z + 0.42)], radius=0.015, verts=12, mat=M["anodized_slate"], col=col)

    # Main 32" Horizontal Monitor facing -X (angled slightly toward camera!)
    m1_pos = Vector((3.62, 0.88, DESK_Z + 0.39))
    m1_yaw = -math.pi * 0.5 - 0.08
    m1_w, m1_h = 0.78, 0.46
    # Thin bezel aluminum chassis (local X=width, local Y=thickness, local Z=height)
    make_box("MonitorMain_Chassis", size=(m1_w + 0.024, 0.028, m1_h + 0.026), loc=m1_pos, rot=(0, 0, m1_yaw), mat=M["anodized_slate"], bevel=0.005, col=col)
    # Screen quad slightly in front of local -Y face
    off_front = Vector((0.0, -0.016, 0.0))
    off_front.rotate(Euler((0, 0, m1_yaw), 'XYZ'))
    make_textured_plane(
        "MonitorMain_Screen",
        width=m1_w,
        height=m1_h,
        loc=m1_pos + off_front,
        rot=(0, 0, m1_yaw),
        mat=M["screen_lightroom"],
        col=col,
    )

    # Sleek Monitor Light Bar (屏幕挂灯) clamped cleanly on top bezel of main 32" monitor!
    bar_off = Vector((0.0, -0.036, m1_h * 0.5 + 0.026))
    bar_off.rotate(Euler((0, 0, m1_yaw), 'XYZ'))
    bar_loc = m1_pos + bar_off
    make_cyl("MonitorLightBar_Tube", radius=0.015, depth=0.48, loc=bar_loc, rot=(0.0, math.pi * 0.5, m1_yaw), verts=18, mat=M["matte_black_metal"], bevel=0.003, col=col)
    # Warm emitting diffuser strip along underside of light bar
    led_off = Vector((0.0, -0.036, m1_h * 0.5 + 0.012))
    led_off.rotate(Euler((0, 0, m1_yaw), 'XYZ'))
    make_box("MonitorLightBar_Glow", size=(0.44, 0.012, 0.006), loc=m1_pos + led_off, rot=(0, 0, m1_yaw), mat=M["warm_led_strip"], col=col)
    # Rear counterweight clip
    clip_off = Vector((0.0, 0.015, m1_h * 0.5 + 0.022))
    clip_off.rotate(Euler((0, 0, m1_yaw), 'XYZ'))
    make_box("MonitorLightBar_Clip", size=(0.065, 0.065, 0.035), loc=m1_pos + clip_off, rot=(0, 0, m1_yaw), mat=M["matte_black_metal"], bevel=0.004, col=col)

    # Vertical 24" Secondary Monitor placed cleanly beside Main Monitor & facing camera cleanly!
    m2_pos = Vector((3.56, 1.64, DESK_Z + 0.42))
    m2_yaw = -math.pi * 0.5 - 0.24  # clearly readable in BOTH hero & close1!
    m2_w, m2_h = 0.35, 0.58
    make_box("MonitorSec_Chassis", size=(m2_w + 0.022, 0.026, m2_h + 0.024), loc=m2_pos, rot=(0, 0, m2_yaw), mat=M["anodized_slate"], bevel=0.005, col=col)
    off2 = Vector((0.0, -0.015, 0.0))
    off2.rotate(Euler((0, 0, m2_yaw), 'XYZ'))
    make_textured_plane(
        "MonitorSec_Screen",
        width=m2_w,
        height=m2_h,
        loc=m2_pos + off2,
        rot=(0, 0, m2_yaw),
        mat=M["screen_code_3d"],
        col=col,
    )

    # 2. Charcoal Wool Felt Desk Mat (Z = DESK_Z .. DESK_Z + 0.005)
    make_box("Desk_FeltMat", size=(0.42, 1.04, 0.005), loc=(3.28, 0.94, DESK_Z + 0.0025), mat=M["felt_deskmat"], bevel=0.002, col=col)

    # 3. Ultra-Detailed Custom 75% Aluminum Mechanical Keyboard at (3.26, 0.98, DESK_Z + 0.005)
    # Faces -X (user sits at -X looking toward +X), so keyboard length runs along Y!
    kx, ky, kz = 3.26, 0.98, DESK_Z + 0.005
    kb_len_y = 0.345
    kb_dep_x = 0.145
    # Sculpted anodized aluminum wedge case (tilted 5 deg toward user)
    make_box("MechKB_Case", size=(kb_dep_x, kb_len_y, 0.022), loc=(kx, ky, kz + 0.011), rot=(0.0, -0.085, 0.0), mat=M["anodized_slate"], bevel=0.004, col=col)
    # Recessed brass badge & rotary volume knob at top-right corner (+X, -Y corner from user view)
    make_cyl("MechKB_RotaryKnob", radius=0.011, depth=0.016, loc=(kx + 0.050, ky - 0.150, kz + 0.029), verts=18, mat=M["warm_brass"], bevel=0.002, col=col)

    # 68 Individual 3D Sculpted Beveled Keycaps in ONE multi-material bmesh!
    # Mat indices: 0 = cream alphas, 1 = charcoal mods, 2 = coral accents (ESC, ENTER, arrows)
    bm_k = bmesh.new()
    pitch = 0.0195
    rows_layout = [
        # (row_idx, [(units, mat_idx), ...]) from left (+Y) to right (-Y)
        (0, [(1.0, 2)] + [(1.0, 1)] * 12 + [(1.0, 1)]),  # F-row (ESC coral!)
        (1, [(1.0, 1)] + [(1.0, 0)] * 12 + [(2.0, 1)]),  # Number row
        (2, [(1.5, 1)] + [(1.0, 0)] * 12 + [(1.5, 1)]),  # QWERTY
        (3, [(1.75, 1)] + [(1.0, 0)] * 11 + [(2.25, 2)]),  # Home row (ENTER coral!)
        (4, [(2.25, 1)] + [(1.0, 0)] * 10 + [(1.75, 1), (1.0, 2)]),  # Shift + Up arrow coral
        (5, [(1.25, 1), (1.25, 1), (1.25, 1), (6.25, 0), (1.0, 1), (1.0, 1), (1.0, 2), (1.0, 2), (1.0, 2)]),  # Spacebar + arrows
    ]
    kb_rot = Euler((0.0, -0.085, 0.0), 'XYZ')
    for r_i, keys in rows_layout:
        # r_i=0 is top (+X), r_i=5 is bottom (-X)
        local_x = (2.5 - r_i) * pitch
        y_cursor = 0.5 * (15.0 * pitch)  # start from left (+Y)
        for u_w, m_idx in keys:
            kw = u_w * pitch
            local_y = y_cursor - kw * 0.5
            y_cursor -= kw
            p_loc = Vector((local_x, local_y, 0.017))
            p_loc.rotate(kb_rot)
            add_beveled_box_to_bm(
                bm_k,
                size=(pitch - 0.0028, kw - 0.0028, 0.011),
                center=(kx + p_loc.x, ky + p_loc.y, kz + 0.010 + p_loc.z),
                rot=(0.0, -0.085, 0.0),
                bevel=0.0018,
                segments=1,
                mat_idx=m_idx,
            )
    make_obj_from_bm("MechKB_Keycaps", bm_k, mat=[M["keycap_cream"], M["keycap_charcoal"], M["keycap_coral"]], col=col)

    # Real Helical Coiled Aviator USB Cable running from back of keyboard across desk mat!
    # Lead from keyboard back -> tight helical coil running along Y -> metallic GX16 aviator plug -> rear desk edge
    coil_pts = [
        Vector((kx + 0.072, ky + 0.11, kz + 0.014)),
        Vector((kx + 0.145, ky + 0.11, kz + 0.012)),
        Vector((kx + 0.158, ky + 0.095, kz + 0.012)),
    ]
    n_turns = 18
    coil_y0, coil_y1 = ky + 0.09, ky - 0.11
    coil_r = 0.011
    for s in range(n_turns * 10 + 1):
        t = s / float(n_turns * 10)
        ang = t * n_turns * 2.0 * math.pi
        cy_c = coil_y0 + t * (coil_y1 - coil_y0)
        cx_c = kx + 0.160 + math.cos(ang) * coil_r
        cz_c = kz + 0.013 + math.sin(ang) * coil_r
        coil_pts.append(Vector((cx_c, cy_c, cz_c)))
    coil_pts.extend([
        Vector((kx + 0.160, coil_y1 - 0.06, kz + 0.010)),
        Vector((3.78, coil_y1 - 0.12, kz + 0.010)),
    ])
    make_tube("MechKB_CoiledCable", coil_pts, radius=0.0038, verts=8, mat=M["cable_coil"], col=col)
    # Brushed-steel GX16 Aviator Connector inline!
    make_cyl("MechKB_AviatorPlug", radius=0.0095, depth=0.056, loc=(kx + 0.160, coil_y1 - 0.032, kz + 0.012), rot=(math.pi * 0.5, 0, 0), verts=14, mat=M["chrome"], col=col)

    # 4. Ergonomic Wireless Mouse at (3.24, 0.54, kz)
    make_sphere("Desk_WirelessMouse", radius=0.052, loc=(3.24, 0.54, kz + 0.016), scale=(1.15, 0.68, 0.45), u_segs=18, v_segs=12, mat=M["camera_body_black"], col=col)
    make_cyl("Desk_MouseWheel", radius=0.008, depth=0.007, loc=(3.27, 0.54, kz + 0.034), rot=(math.pi * 0.5, 0, 0), verts=12, mat=M["brushed_steel"], col=col)

    # 5. Desktop Tube DAC/Headphone Amp + Walnut Headphone Stand & Over-Ear Studio Headphones!
    dx, dy = 3.36, 0.22
    make_box("DeskDAC_Chassis", size=(0.15, 0.16, 0.052), loc=(dx, dy, DESK_Z + 0.026), mat=M["anodized_slate"], bevel=0.005, col=col)
    make_cyl("DeskDAC_VolKnob", radius=0.018, depth=0.022, loc=(dx - 0.082, dy - 0.04, DESK_Z + 0.026), rot=(0, math.pi * 0.5, 0), verts=18, mat=M["warm_brass"], col=col)
    # Two glowing warm-amber vacuum tubes protruding from top of DAC!
    for ty_off in (-0.035, 0.035):
        make_cyl(f"DeskDAC_TubeGlass_{ty_off:.2f}", radius=0.014, depth=0.048, loc=(dx + 0.01, dy + ty_off, DESK_Z + 0.072), verts=14, mat=M["cabinet_glass"], col=col)
        make_cyl(f"DeskDAC_TubeGlow_{ty_off:.2f}", radius=0.006, depth=0.030, loc=(dx + 0.01, dy + ty_off, DESK_Z + 0.068), verts=10, mat=M["dac_tube_glow"], col=col)

    # Walnut Headphone Stand + Audiophile Over-Ear Headphones at (3.32, -0.02, DESK_Z)
    hx, hy = 3.32, -0.02
    make_cyl("HPStand_Base", radius=0.062, depth=0.016, loc=(hx, hy, DESK_Z + 0.008), verts=20, mat=M["walnut_hero"], bevel=0.004, col=col)
    make_cyl("HPStand_Post", radius=0.009, depth=0.24, loc=(hx, hy, DESK_Z + 0.13), verts=14, mat=M["warm_brass"], col=col)
    make_box("HPStand_Cradle", (0.042, 0.075, 0.014), (hx, hy, DESK_Z + 0.252), mat=M["walnut_hero"], bevel=0.004, col=col)
    # Arched leather headband + dual walnut/black earcups
    band_pts = [
        (hx - 0.08, hy, DESK_Z + 0.12),
        (hx - 0.085, hy, DESK_Z + 0.20),
        (hx - 0.045, hy, DESK_Z + 0.255),
        (hx, hy, DESK_Z + 0.268),
        (hx + 0.045, hy, DESK_Z + 0.255),
        (hx + 0.085, hy, DESK_Z + 0.20),
        (hx + 0.08, hy, DESK_Z + 0.12),
    ]
    make_tube("Headphones_Band", band_pts, radius=0.012, verts=10, mat=M["tan_leather"], col=col)
    for side_x in (-0.072, 0.072):
        make_cyl(f"Headphones_Cup_{side_x:.2f}", radius=0.048, depth=0.032, loc=(hx + side_x, hy, DESK_Z + 0.115), rot=(0, math.pi * 0.5, 0), verts=22, mat=M["walnut_hero"], bevel=0.006, col=col)
        make_cyl(f"Headphones_Pad_{side_x:.2f}", radius=0.046, depth=0.018, loc=(hx + side_x * 0.72, hy, DESK_Z + 0.115), rot=(0, math.pi * 0.5, 0), verts=22, mat=M["camera_body_black"], bevel=0.006, col=col)

    # Ceramic Coffee Mug with Latte Crema + Brass Coaster at (3.16, 1.38, DESK_Z)
    mx, my = 3.16, 1.38
    make_cyl("Coffee_Coaster", radius=0.056, depth=0.006, loc=(mx, my, DESK_Z + 0.003), verts=20, mat=M["warm_brass"], col=col)
    make_cyl("Coffee_Mug", radius=0.042, depth=0.092, loc=(mx, my, DESK_Z + 0.052), verts=22, mat=M["ceramic_cream"], bevel=0.005, col=col)
    make_cyl("Coffee_Liquid", radius=0.036, depth=0.006, loc=(mx, my, DESK_Z + 0.091), verts=20, mat=M["coffee_crema"], col=col)
    make_tube("Coffee_Handle", [
        (mx, my + 0.040, DESK_Z + 0.076),
        (mx, my + 0.068, DESK_Z + 0.066),
        (mx, my + 0.068, DESK_Z + 0.036),
        (mx, my + 0.040, DESK_Z + 0.028),
    ], radius=0.007, verts=10, mat=M["ceramic_cream"], col=col)

    # 6. Pair of Wooden Bookshelf Studio Monitor Speakers flanking monitors on isolation stands!
    for s_idx, (sx, sy, syaw) in enumerate([(3.58, -0.36, 0.28), (3.54, 2.28, -0.28)]):
        # Isolation stand
        make_box(f"SpeakerStand_{s_idx}", size=(0.20, 0.16, 0.085), loc=(sx, sy, DESK_Z + 0.0425), rot=(0, 0, syaw), mat=M["matte_black_metal"], bevel=0.004, col=col)
        # Walnut speaker cabinet
        cz = DESK_Z + 0.085 + 0.155
        make_box(f"SpeakerCab_{s_idx}", size=(0.24, 0.20, 0.31), loc=(sx, sy, cz), rot=(0, 0, syaw), mat=M["walnut_hero"], bevel=0.010, col=col)
        # Matte-black front baffle facing -X rotated by syaw
        b_rot = Euler((0, 0, syaw), 'XYZ')
        def s_pt(lx, ly, lz):
            v = Vector((lx, ly, lz))
            v.rotate(b_rot)
            return Vector((sx, sy, cz)) + v
        make_box(f"SpeakerBaffle_{s_idx}", size=(0.016, 0.18, 0.285), loc=s_pt(-0.118, 0, 0), rot=(0, 0, syaw), mat=M["camera_body_black"], bevel=0.003, col=col)
        # Woven Kevlar Gold Woofer Cone + Dust Cap
        make_cyl(f"SpeakerWooferRing_{s_idx}", radius=0.070, depth=0.014, loc=s_pt(-0.125, 0, -0.055), rot=(0, math.pi * 0.5, syaw), verts=24, mat=M["matte_black_metal"], col=col)
        make_cyl(f"SpeakerWooferCone_{s_idx}", radius=0.060, r2=0.025, depth=0.016, loc=s_pt(-0.124, 0, -0.055), rot=(0, math.pi * 0.5, syaw), verts=24, mat=M["speaker_kevlar"], col=col)
        make_sphere(f"SpeakerDustCap_{s_idx}", radius=0.019, loc=s_pt(-0.126, 0, -0.055), u_segs=14, v_segs=10, mat=M["camera_body_black"], col=col)
        # Silk dome tweeter above woofer
        make_cyl(f"SpeakerTweeter_{s_idx}", radius=0.032, depth=0.012, loc=s_pt(-0.125, 0, 0.078), rot=(0, math.pi * 0.5, syaw), verts=18, mat=M["anodized_slate"], col=col)
        make_sphere(f"SpeakerTweeterDome_{s_idx}", radius=0.016, loc=s_pt(-0.129, 0, 0.078), u_segs=14, v_segs=10, mat=M["matte_black_metal"], col=col)

    # 7. Warm Brass Articulated Architect Desk Lamp at back corner of desk (3.64, 2.86, DESK_Z)
    lx, ly = 3.64, 2.86
    make_cyl("DeskLamp_Base", radius=0.088, depth=0.026, loc=(lx, ly, DESK_Z + 0.013), verts=22, mat=M["warm_brass"], bevel=0.005, col=col)
    p_base = Vector((lx, ly, DESK_Z + 0.026))
    p_elbow = Vector((lx + 0.06, ly + 0.06, DESK_Z + 0.42))
    p_wrist = Vector((lx - 0.34, ly - 0.24, DESK_Z + 0.64))
    # Twin parallel brass arm struts
    for da in (-0.014, 0.014):
        make_tube(f"DeskLamp_LowerArm_{da:.3f}", [p_base + Vector((da, 0, 0)), p_elbow + Vector((da, 0, 0))], radius=0.0065, verts=10, mat=M["warm_brass"], col=col)
    make_sphere("DeskLamp_Elbow", radius=0.022, loc=p_elbow, mat=M["matte_black_metal"], col=col)
    make_tube("DeskLamp_UpperArm", [p_elbow, p_wrist], radius=0.008, verts=10, mat=M["warm_brass"], col=col)
    # Spun-brass dome shade + warm glowing bulb inside
    shade_loc = p_wrist + Vector((-0.02, -0.02, -0.075))
    make_cyl("DeskLamp_Shade", radius=0.115, r2=0.042, depth=0.13, loc=shade_loc, rot=(0.22, -0.25, 0), verts=24, mat=M["warm_brass"], bevel=0.006, col=col)
    make_sphere("DeskLamp_Bulb", radius=0.036, loc=shade_loc + Vector((-0.02, -0.02, -0.04)), u_segs=14, v_segs=10, mat=M["edison_filament"], col=col)

    # 8. Turntable Vinyl Player & Colorful Propped Vinyl Album Sleeves on Return Desk (+Y wing, clearly visible in hero & alt!)
    tx, ty = 2.02, 3.46
    make_box("Turntable_Plinth", size=(0.46, 0.36, 0.055), loc=(tx, ty, DESK_Z + 0.0275), mat=M["walnut_hero"], bevel=0.008, col=col)
    # Brushed aluminum platter & spinning black vinyl LP with warm label
    make_cyl("Turntable_Platter", radius=0.158, depth=0.018, loc=(tx - 0.04, ty, DESK_Z + 0.064), verts=32, mat=M["brushed_steel"], col=col)
    make_cyl("Turntable_VinylLP", radius=0.152, depth=0.005, loc=(tx - 0.04, ty, DESK_Z + 0.075), verts=32, mat=M["vinyl_disc"], col=col)
    make_cyl("Turntable_CenterLabel", radius=0.052, depth=0.006, loc=(tx - 0.04, ty, DESK_Z + 0.076), verts=24, mat=M["keycap_coral"], col=col)
    make_cyl("Turntable_Spindle", radius=0.005, depth=0.022, loc=(tx - 0.04, ty, DESK_Z + 0.084), verts=10, mat=M["chrome"], col=col)
    # S-shaped tonearm + gimbal + cartridge
    make_cyl("Turntable_Gimbal", radius=0.028, depth=0.036, loc=(tx + 0.16, ty + 0.10, DESK_Z + 0.074), verts=16, mat=M["chrome"], col=col)
    make_tube("Turntable_Tonearm", [
        (tx + 0.16, ty + 0.14, DESK_Z + 0.092),
        (tx + 0.16, ty + 0.02, DESK_Z + 0.092),
        (tx + 0.13, ty - 0.06, DESK_Z + 0.088),
        (tx + 0.08, ty - 0.09, DESK_Z + 0.082),
    ], radius=0.0045, verts=10, mat=M["chrome"], col=col)
    # Propped-open clear acrylic dust cover tilted back at 42 deg
    make_box("Turntable_DustCover", size=(0.45, 0.35, 0.008), loc=(tx, ty + 0.24, DESK_Z + 0.18), rot=(-0.78, 0, 0), mat=M["cabinet_glass"], col=col)

    # 3 Colorful Propped Vinyl Album Sleeves standing prominently on walnut rack beside turntable (X = 1.12..1.65, Y = 3.44..3.62)
    make_box("VinylRack_Base", size=(0.64, 0.26, 0.024), loc=(1.36, 3.55, DESK_Z + 0.012), mat=M["oak_shelf"], bevel=0.004, col=col)
    for v_i, (vx, vy, vyaw, vmat) in enumerate([
        (1.12, 3.48, -0.22, M["vinyl_01"]),
        (1.36, 3.54, -0.10, M["vinyl_02"]),
        (1.60, 3.60, 0.04, M["vinyl_03"]),
    ]):
        make_textured_plane(
            f"VinylSleeve_{v_i}",
            width=0.33,
            height=0.33,
            loc=(vx, vy, DESK_Z + 0.19),
            rot=(-0.16, 0.0, vyaw),
            mat=vmat,
            double_sided_thickness=0.007,
            back_mat=M["darkroom_cabinet"],
            col=col,
        )

    # Casual Silver Retro Rangefinder Camera resting on a tan-leather valet tray on return desk (2.72, 3.44, DESK_Z)
    make_box("ReturnDesk_LeatherPad", size=(0.36, 0.26, 0.008), loc=(2.72, 3.44, DESK_Z + 0.004), mat=M["tan_leather"], bevel=0.003, col=col)
    build_stylized_camera(M, col, "DeskRangefinder", (2.72, 3.44, DESK_Z + 0.008), yaw=0.32, style="rangefinder", scale=1.22)

    return {
        "lamp_bulb_pos": tuple(shade_loc + Vector((-0.02, -0.02, -0.06))),
        "lightbar_pos": tuple(m1_pos + led_off - Vector((0.08, 0.0, 0.02))),
    }


def build_stylized_camera(M, col, name, base_loc, yaw=0.0, style="dslr", scale=1.0):
    """Build ultra-crisp stylized cameras (dslr, rangefinder, tlr, cinema) sitting strictly on base_loc.z."""
    cx, cy, cz = base_loc
    rot_e = Euler((0, 0, yaw), 'XYZ')

    def place_pt(lx, ly, lz):
        v = Vector((lx * scale, ly * scale, lz * scale))
        v.rotate(rot_e)
        return Vector((cx, cy, cz)) + v

    if style == "dslr":
        # Pro Black DSLR/Mirrorless (Nikon Z8 inspired: body, deep grip, red accent stripe, pentaprism, optical lens + gold ring!)
        make_box(name + "_Body", (0.145 * scale, 0.062 * scale, 0.105 * scale), place_pt(0, 0, 0.0525), (0, 0, yaw), M["camera_body_black"], bevel=0.008 * scale, col=col)
        make_box(name + "_Grip", (0.038 * scale, 0.082 * scale, 0.102 * scale), place_pt(0.058, -0.015, 0.051), (0, 0, yaw), M["camera_body_black"], bevel=0.008 * scale, col=col)
        make_box(name + "_RedStripe", (0.008 * scale, 0.012 * scale, 0.048 * scale), place_pt(0.044, -0.048, 0.058), (0, 0, yaw), M["camera_red_ring"], col=col)
        # Pentaprism viewfinder hump
        make_box(name + "_Prism", (0.056 * scale, 0.068 * scale, 0.036 * scale), place_pt(-0.004, -0.004, 0.118), (0, 0, yaw), M["camera_body_black"], bevel=0.007 * scale, col=col)
        make_cyl(name + "_ModeDial", 0.014 * scale, 0.014 * scale, place_pt(-0.046, 0.0, 0.111), (0, 0, yaw), verts=16, mat=M["anodized_slate"], col=col)
        # Multi-element lens barrel facing local -Y
        make_cyl(name + "_LensBase", 0.040 * scale, 0.082 * scale, place_pt(-0.004, -0.068, 0.052), (math.pi * 0.5, 0, yaw), verts=24, mat=M["camera_body_black"], bevel=0.004 * scale, col=col)
        make_cyl(name + "_GoldRing", 0.0415 * scale, 0.008 * scale, place_pt(-0.004, -0.095, 0.052), (math.pi * 0.5, 0, yaw), verts=24, mat=M["camera_gold_ring"], col=col)
        make_cyl(name + "_LensGlass", 0.033 * scale, 0.010 * scale, place_pt(-0.004, -0.108, 0.052), (math.pi * 0.5, 0, yaw), verts=22, mat=M["lens_glass"], col=col)

    elif style == "rangefinder":
        # Classic Silver Retro Rangefinder (silver top & bottom plates, black leatherette middle, red shutter button!)
        make_box(name + "_MidBody", (0.140 * scale, 0.046 * scale, 0.058 * scale), place_pt(0, 0, 0.042), (0, 0, yaw), M["camera_body_black"], bevel=0.006 * scale, col=col)
        make_box(name + "_TopPlate", (0.142 * scale, 0.048 * scale, 0.024 * scale), place_pt(0, 0, 0.081), (0, 0, yaw), M["camera_silver"], bevel=0.005 * scale, col=col)
        make_box(name + "_BotPlate", (0.142 * scale, 0.048 * scale, 0.014 * scale), place_pt(0, 0, 0.007), (0, 0, yaw), M["camera_silver"], bevel=0.004 * scale, col=col)
        # Viewfinder windows + red shutter button + rewind crank
        make_box(name + "_VF", (0.022 * scale, 0.008 * scale, 0.014 * scale), place_pt(-0.042, -0.024, 0.082), (0, 0, yaw), M["lens_glass"], col=col)
        make_cyl(name + "_Shutter", 0.008 * scale, 0.012 * scale, place_pt(0.046, 0.0, 0.098), (0, 0, yaw), verts=14, mat=M["camera_red_ring"], col=col)
        make_cyl(name + "_Dial", 0.013 * scale, 0.012 * scale, place_pt(0.018, 0.0, 0.097), (0, 0, yaw), verts=16, mat=M["camera_silver"], col=col)
        # Compact silver/black prime lens
        make_cyl(name + "_LensSilver", 0.030 * scale, 0.044 * scale, place_pt(0.0, -0.042, 0.044), (math.pi * 0.5, 0, yaw), verts=22, mat=M["camera_silver"], bevel=0.003 * scale, col=col)
        make_cyl(name + "_LensTip", 0.028 * scale, 0.018 * scale, place_pt(0.0, -0.068, 0.044), (math.pi * 0.5, 0, yaw), verts=22, mat=M["camera_body_black"], col=col)
        make_cyl(name + "_LensGlass", 0.022 * scale, 0.008 * scale, place_pt(0.0, -0.076, 0.044), (math.pi * 0.5, 0, yaw), verts=20, mat=M["lens_glass"], col=col)

    elif style == "tlr":
        # Vintage Medium-Format Twin-Lens Reflex (Rolleiflex silhouette: tall boxy body + 2 stacked vertical glass lenses!)
        make_box(name + "_Body", (0.096 * scale, 0.096 * scale, 0.148 * scale), place_pt(0, 0, 0.074), (0, 0, yaw), M["camera_body_black"], bevel=0.006 * scale, col=col)
        make_box(name + "_SilverTrim", (0.098 * scale, 0.010 * scale, 0.140 * scale), place_pt(0, -0.048, 0.074), (0, 0, yaw), M["camera_silver"], bevel=0.003 * scale, col=col)
        make_box(name + "_Hood", (0.088 * scale, 0.088 * scale, 0.028 * scale), place_pt(0, 0, 0.160), (0, 0, yaw), M["anodized_slate"], bevel=0.004 * scale, col=col)
        # Twin vertically stacked lenses!
        for lz_off in (0.048, 0.106):
            make_cyl(f"{name}_Ring_{lz_off:.2f}", 0.024 * scale, 0.022 * scale, place_pt(0, -0.058, lz_off), (math.pi * 0.5, 0, yaw), verts=20, mat=M["chrome"], col=col)
            make_cyl(f"{name}_Glass_{lz_off:.2f}", 0.019 * scale, 0.010 * scale, place_pt(0, -0.068, lz_off), (math.pi * 0.5, 0, yaw), verts=18, mat=M["lens_glass"], col=col)
        # Side focus knob
        make_cyl(name + "_FocusKnob", 0.020 * scale, 0.018 * scale, place_pt(-0.055, 0, 0.068), (0, math.pi * 0.5, yaw), verts=16, mat=M["camera_silver"], col=col)

    else:  # cinema / wooden-grip SLR
        make_box(name + "_Body", (0.148 * scale, 0.068 * scale, 0.102 * scale), place_pt(0, 0, 0.051), (0, 0, yaw), M["anodized_slate"], bevel=0.007 * scale, col=col)
        make_box(name + "_WoodGrip", (0.036 * scale, 0.072 * scale, 0.098 * scale), place_pt(0.064, -0.008, 0.050), (0, 0, yaw), M["walnut_hero"], bevel=0.007 * scale, col=col)
        make_cyl(name + "_Lens", 0.038 * scale, 0.096 * scale, place_pt(-0.006, -0.076, 0.051), (math.pi * 0.5, 0, yaw), verts=22, mat=M["matte_black_metal"], col=col)
        make_cyl(name + "_RedRing", 0.0395 * scale, 0.008 * scale, place_pt(-0.006, -0.106, 0.051), (math.pi * 0.5, 0, yaw), verts=22, mat=M["camera_red_ring"], col=col)
        make_cyl(name + "_Glass", 0.032 * scale, 0.010 * scale, place_pt(-0.006, -0.123, 0.051), (math.pi * 0.5, 0, yaw), verts=20, mat=M["lens_glass"], col=col)


def build_gear_wall_shelves_and_dry_cabinet(M, col):
    # 1. Two Floating Oak Wall Shelves on tall +X exposed-brick wall (Z = 1.90 and Z = 2.46)
    shelf_zs = [1.90, 2.46]
    for s_idx, sz in enumerate(shelf_zs):
        make_box(f"GearWall_OakShelf_{s_idx}", size=(0.30, 3.05, 0.044), loc=(WALL_X - 0.15, 1.15, sz), mat=M["oak_shelf"], bevel=0.006, col=col)
        # Hidden warm LED light bar recessed under each shelf
        make_box(f"GearWall_ShelfLED_{s_idx}", size=(0.018, 2.85, 0.010), loc=(WALL_X - 0.06, 1.15, sz - 0.024), mat=M["warm_led_strip"], col=col)

    # Lower Floating Shelf Showcase (Z_top = 1.922): Cameras & Tall 70-200mm Telephoto Lens!
    z1 = 1.922
    # Pro Black DSLR facing -X (yaw = -pi/2 -> local -Y points -X!)
    build_stylized_camera(M, col, "ShelfCam_ProDSLR", (3.72, 1.48, z1), yaw=-math.pi * 0.5 - 0.18, style="dslr", scale=1.35)
    # Classic Silver Retro Rangefinder
    build_stylized_camera(M, col, "ShelfCam_Rangefinder", (3.72, 1.98, z1), yaw=-math.pi * 0.5 - 0.25, style="rangefinder", scale=1.35)
    # Vintage Medium-Format TLR (Rolleiflex)
    build_stylized_camera(M, col, "ShelfCam_TLR", (3.72, 2.42, z1), yaw=-math.pi * 0.5 - 0.15, style="tlr", scale=1.35)
    # Cinema / Wood-Grip SLR
    build_stylized_camera(M, col, "ShelfCam_WoodSLR", (3.72, 0.22, z1), yaw=-math.pi * 0.5 + 0.15, style="cinema", scale=1.30)

    # Tall White/Silver 70-200mm f/2.8 Telephoto Lens standing proudly at (3.72, 0.88, z1)!
    tx, ty = 3.72, 0.88
    make_cyl("Tele70200_Mount", radius=0.046, depth=0.045, loc=(tx, ty, z1 + 0.0225), verts=24, mat=M["camera_body_black"], col=col)
    make_cyl("Tele70200_Barrel", radius=0.055, r2=0.062, depth=0.26, loc=(tx, ty, z1 + 0.172), verts=24, mat=M["telephoto_white"], bevel=0.005, col=col)
    make_cyl("Tele70200_FocusGrip", radius=0.063, depth=0.055, loc=(tx, ty, z1 + 0.18), verts=24, mat=M["camera_body_black"], col=col)
    make_cyl("Tele70200_RedRing", radius=0.0635, depth=0.010, loc=(tx, ty, z1 + 0.275), verts=24, mat=M["camera_red_ring"], col=col)
    make_cyl("Tele70200_Hood", radius=0.064, depth=0.085, loc=(tx, ty, z1 + 0.34), verts=24, mat=M["telephoto_white"], bevel=0.004, col=col)
    make_cyl("Tele70200_Glass", radius=0.052, depth=0.010, loc=(tx, ty, z1 + 0.34), verts=22, mat=M["lens_glass"], col=col)
    # Tripod collar foot
    make_box("Tele70200_Foot", size=(0.045, 0.024, 0.065), loc=(tx - 0.072, ty, z1 + 0.11), mat=M["telephoto_white"], bevel=0.004, col=col)

    # Prime lenses flanking telephoto
    for p_idx, (py, ph, pr) in enumerate([(0.62, 0.13, 0.044), (1.14, 0.15, 0.046)]):
        make_cyl(f"PrimeLens_{p_idx}", radius=pr, depth=ph, loc=(3.72, py, z1 + ph * 0.5), verts=22, mat=M["camera_body_black"], bevel=0.004, col=col)
        make_cyl(f"PrimeLensRing_{p_idx}", radius=pr + 0.0015, depth=0.009, loc=(3.72, py, z1 + ph * 0.78), verts=22, mat=M["camera_gold_ring"], col=col)
        make_cyl(f"PrimeLensGlass_{p_idx}", radius=pr * 0.76, depth=0.008, loc=(3.72, py, z1 + ph + 0.002), verts=20, mat=M["lens_glass"], col=col)

    # Upper Floating Shelf (Z_top = 2.482): Photo Art Books, Vintage Wooden Lens Boxes, Small Ceramic Succulent!
    z2 = 2.482
    # Vertical row of photography monographs
    book_specs = [
        (0.05, 0.30, M["book_navy"]),
        (0.10, 0.28, M["book_rust"]),
        (0.15, 0.31, M["book_cream"]),
        (0.20, 0.27, M["book_ochre"]),
        (0.25, 0.30, M["book_olive"]),
        (0.30, 0.29, M["darkroom_cabinet"]),
        (0.36, 0.26, M["book_rust"]),
    ]
    for b_i, (by, bh, bmat) in enumerate(book_specs):
        make_box(f"PhotoBook_{b_i}", size=(0.21, 0.042, bh), loc=(3.73, -0.20 + by, z2 + bh * 0.5), mat=bmat, bevel=0.004, col=col)

    # Horizontal stack of large coffee-table photobooks + brass film canister decor
    for h_i, (hz, hmat) in enumerate([(0.022, M["book_navy"]), (0.064, M["book_cream"]), (0.104, M["book_rust"])]):
        make_box(f"HorizBook_{h_i}", size=(0.24, 0.34, 0.040), loc=(3.72, 0.72, z2 + hz), rot=(0, 0, h_i * 0.05), mat=hmat, bevel=0.004, col=col)

    # Vintage wooden lens storage boxes
    make_box("WoodLensBox_1", size=(0.20, 0.28, 0.16), loc=(3.72, 1.38, z2 + 0.08), mat=M["walnut_hero"], bevel=0.006, col=col)
    make_box("WoodLensBox_Clasp1", size=(0.012, 0.042, 0.024), loc=(3.615, 1.38, z2 + 0.11), mat=M["warm_brass"], col=col)
    make_box("WoodLensBox_2", size=(0.18, 0.22, 0.12), loc=(3.72, 1.72, z2 + 0.06), mat=M["crate_wood"], bevel=0.005, col=col)

    # Small Potted Trailing Succulent on upper right of shelf (3.72, 2.38, z2)
    make_cyl("ShelfPot", radius=0.070, r2=0.085, depth=0.12, loc=(3.72, 2.38, z2 + 0.06), verts=18, mat=M["ceramic_cream"], col=col)
    for l_i in range(9):
        ang = l_i * 2.0 * math.pi / 9.0
        make_sphere(
            f"ShelfPlantLeaf_{l_i}",
            radius=0.048,
            loc=(3.72 + math.cos(ang) * 0.055, 2.38 + math.sin(ang) * 0.055, z2 + 0.14 + (l_i % 2) * 0.025),
            scale=(1.2, 0.65, 0.55),
            u_segs=10,
            v_segs=8,
            mat=M["leaf_ivy_light"] if l_i % 2 == 0 else M["leaf_monstera"],
            col=col,
        )

    # 2. Framed Wall Photography Prints (Gallery Prints on +X Brick Gable & +Y Cream Plaster Wall!)
    def make_framed_art(name, w, h, loc, rot, img_mat, frame_mat):
        # Outer thin walnut/black frame + crisp white mat backing + PIL print quad
        make_box(name + "_Frame", (w + 0.065, 0.036, h + 0.065), loc, rot, frame_mat, bevel=0.005, col=col)
        off = Vector((0.0, -0.020, 0.0))
        off.rotate(Euler(rot, 'XYZ'))
        make_textured_plane(name + "_Print", w, h, Vector(loc) + off, rot, img_mat, col=col)

    # 3 Gallery Prints high on the exposed-brick +X gable wall (Z = 3.25..3.70, facing -X: rot_z = -pi/2)
    make_framed_art("BrickGallery_1", 0.56, 0.70, (WALL_X - 0.022, 1.55, 3.45), (0, 0, -math.pi * 0.5), M["gallery_01"], M["walnut_hero"])
    make_framed_art("BrickGallery_2", 0.72, 0.58, (WALL_X - 0.022, 0.58, 3.38), (0, 0, -math.pi * 0.5), M["gallery_02"], M["matte_black_metal"])
    make_framed_art("BrickGallery_3", 0.52, 0.64, (WALL_X - 0.022, -0.32, 3.28), (0, 0, -math.pi * 0.5), M["gallery_03"], M["walnut_hero"])
    # 2 Gallery Prints on the +Y cream plaster wall above the turntable & return desk (facing -Y: rot = (0,0,0))
    make_framed_art("PlasterGallery_1", 0.56, 0.56, (1.18, WALL_Y - 0.022, 1.56), (0, 0, 0), M["gallery_04"], M["walnut_hero"])
    make_framed_art("PlasterGallery_2", 0.52, 0.64, (2.10, WALL_Y - 0.022, 1.56), (0, 0, 0), M["gallery_01"], M["matte_black_metal"])

    # 3. Sleek Glass-Door Camera Dry Cabinet (防潮箱) at X in [3.32, 3.88], Y in [-1.82, -1.12], Z = FLOOR_Z .. 1.32
    dc_x, dc_y = 3.60, -1.47
    dc_w, dc_d, dc_h = 0.56, 0.68, 1.28
    # Open-front hollow black powder-coated steel cabinet box (back, top, bottom, left, right walls!)
    t_wall = 0.036
    make_box("DryCab_Back", (t_wall, dc_d, dc_h), (dc_x + dc_w * 0.5 - t_wall * 0.5, dc_y, FLOOR_Z + dc_h * 0.5), mat=M["matte_black_metal"], col=col)
    make_box("DryCab_Top", (dc_w, dc_d, t_wall), (dc_x, dc_y, FLOOR_Z + dc_h - t_wall * 0.5), mat=M["matte_black_metal"], bevel=0.005, col=col)
    make_box("DryCab_Bot", (dc_w, dc_d, t_wall + 0.03), (dc_x, dc_y, FLOOR_Z + (t_wall + 0.03) * 0.5), mat=M["matte_black_metal"], bevel=0.005, col=col)
    make_box("DryCab_SideL", (dc_w, t_wall, dc_h), (dc_x, dc_y + dc_d * 0.5 - t_wall * 0.5, FLOOR_Z + dc_h * 0.5), mat=M["matte_black_metal"], bevel=0.005, col=col)
    make_box("DryCab_SideR", (dc_w, t_wall, dc_h), (dc_x, dc_y - dc_d * 0.5 + t_wall * 0.5, FLOOR_Z + dc_h * 0.5), mat=M["matte_black_metal"], bevel=0.005, col=col)

    # Upper Bezel Panel housing the Glowing Cyan Digital Humidity Readout (45% RH 22.5°C)!
    make_box("DryCab_HeaderPanel", (0.04, dc_d - 0.02, 0.16), (dc_x - dc_w * 0.5 + 0.02, dc_y, FLOOR_Z + dc_h - 0.10), mat=M["anodized_slate"], bevel=0.004, col=col)
    make_textured_plane(
        "DryCab_LCDDisplay",
        width=0.34,
        height=0.106,
        loc=(dc_x - dc_w * 0.5 - 0.002, dc_y, FLOOR_Z + dc_h - 0.10),
        rot=(0, 0, -math.pi * 0.5),
        mat=M["dry_cabinet_lcd"],
        col=col,
    )

    # Tempered Glass Front Door Frame + Clear Glass Pane + Brushed Handle
    door_x = dc_x - dc_w * 0.5 + 0.015
    door_h = dc_h - 0.22
    door_zc = FLOOR_Z + 0.06 + door_h * 0.5
    make_box("DryCab_DoorGlass", (0.010, dc_d - 0.10, door_h - 0.08), (door_x, dc_y, door_zc), mat=M["cabinet_glass"], col=col)
    # Slim aluminum door frame bars
    make_box("DryCab_FrameT", (0.026, dc_d - 0.02, 0.036), (door_x, dc_y, FLOOR_Z + 0.06 + door_h - 0.018), mat=M["anodized_slate"], col=col)
    make_box("DryCab_FrameB", (0.026, dc_d - 0.02, 0.036), (door_x, dc_y, FLOOR_Z + 0.078), mat=M["anodized_slate"], col=col)
    make_box("DryCab_FrameL", (0.026, 0.036, door_h), (door_x, dc_y + dc_d * 0.5 - 0.028, door_zc), mat=M["anodized_slate"], col=col)
    make_box("DryCab_FrameR", (0.026, 0.036, door_h), (door_x, dc_y - dc_d * 0.5 + 0.028, door_zc), mat=M["anodized_slate"], col=col)
    make_cyl("DryCab_Handle", radius=0.008, depth=0.18, loc=(door_x - 0.024, dc_y - dc_d * 0.5 + 0.06, door_zc), verts=12, mat=M["brushed_steel"], col=col)

    # 3 Internal Shelves + Interior LED Strips + Stored Cameras & Lenses clearly visible inside!
    for sh_i, sh_z in enumerate([FLOOR_Z + 0.42, FLOOR_Z + 0.78]):
        make_box(f"DryCab_Shelf_{sh_i}", (dc_w - 0.10, dc_d - 0.08, 0.016), (dc_x + 0.01, dc_y, sh_z), mat=M["anodized_slate"], col=col)
        make_box(f"DryCab_LED_{sh_i}", (0.012, dc_d - 0.14, 0.010), (dc_x - 0.20, dc_y, sh_z - 0.014), mat=M["cool_led_strip"], col=col)
    make_box("DryCab_TopLED", (0.012, dc_d - 0.14, 0.010), (dc_x - 0.20, dc_y, FLOOR_Z + dc_h - 0.19), mat=M["cool_led_strip"], col=col)

    # Gear inside Dry Cabinet
    build_stylized_camera(M, col, "DryCab_Cam1", (dc_x + 0.02, dc_y + 0.12, FLOOR_Z + 0.788), yaw=-math.pi * 0.5 - 0.2, style="dslr", scale=1.22)
    build_stylized_camera(M, col, "DryCab_Cam2", (dc_x + 0.02, dc_y - 0.12, FLOOR_Z + 0.428), yaw=-math.pi * 0.5 + 0.1, style="rangefinder", scale=1.25)
    # Standing lenses inside dry cabinet
    for idx, (ly, lz, lh, lmat) in enumerate([
        (dc_y - 0.14, FLOOR_Z + 0.788, 0.20, M["telephoto_white"]),
        (dc_y + 0.14, FLOOR_Z + 0.428, 0.16, M["camera_body_black"]),
        (dc_y - 0.12, FLOOR_Z + 0.068, 0.24, M["camera_body_black"]),
        (dc_y + 0.10, FLOOR_Z + 0.068, 0.19, M["telephoto_white"]),
    ]):
        make_cyl(f"DryCab_Lens_{idx}", radius=0.048, depth=lh, loc=(dc_x + 0.02, ly, lz + lh * 0.5), verts=20, mat=lmat, col=col)
        make_cyl(f"DryCab_LensRing_{idx}", radius=0.050, depth=0.010, loc=(dc_x + 0.02, ly, lz + lh * 0.8), verts=20, mat=M["camera_red_ring"] if idx % 2 == 0 else M["camera_gold_ring"], col=col)

    return {"drycab_center": (dc_x - 0.04, dc_y, FLOOR_Z + 0.64)}


def build_rug_and_swivel_chair(M, col):
    # 1. Cozy Patterned Woven Area Rug lying cleanly on oak floorboards (X in [0.15, 2.90], Y in [-1.45, 2.40])
    rug_cx, rug_cy = 1.525, 0.475
    rug_w, rug_l = 2.75, 3.85
    rug_z = FLOOR_Z + 0.008
    # Subtle fabric backing slab + crisp UV-mapped PIL rug top face facing +Z (rot_x = -pi/2)
    make_box("WovenRug_Base", size=(rug_w, rug_l, 0.012), loc=(rug_cx, rug_cy, FLOOR_Z + 0.006), mat=M["book_cream"], bevel=0.004, col=col)
    make_textured_plane(
        "WovenRug_Top",
        width=rug_w - 0.01,
        height=rug_l - 0.01,
        loc=(rug_cx, rug_cy, FLOOR_Z + 0.013),
        rot=(-math.pi * 0.5, 0.0, 0.0),
        mat=M["woven_rug"],
        col=col,
    )
    # Delicate cream fringe tassels along both +Y and -Y ends of the rug
    bm_f = bmesh.new()
    for end_y in (rug_cy - rug_l * 0.5 - 0.035, rug_cy + rug_l * 0.5 + 0.035):
        x_cur = rug_cx - rug_w * 0.5 + 0.04
        while x_cur < rug_cx + rug_w * 0.5 - 0.03:
            add_beveled_box_to_bm(bm_f, size=(0.014, 0.072, 0.006), center=(x_cur, end_y, FLOOR_Z + 0.004))
            x_cur += 0.062
    make_obj_from_bm("WovenRug_Fringes", bm_f, mat=M["book_cream"], col=col)

    # 2. Mid-Century Tan-Leather Swivel Desk Chair at (2.18, 0.90, FLOOR_Z + 0.013)
    cx, cy, cz = 2.18, 0.90, FLOOR_Z + 0.013
    chair_yaw = 0.36  # angled naturally as if photographer just turned toward darkroom!
    rot_c = Euler((0, 0, chair_yaw), 'XYZ')

    def c_pt(lx, ly, lz):
        v = Vector((lx, ly, lz))
        v.rotate(rot_c)
        return Vector((cx, cy, cz)) + v

    # 5-Star Chrome Caster Base
    make_cyl("Chair_GasLift", radius=0.026, depth=0.32, loc=(cx, cy, cz + 0.25), verts=16, mat=M["chrome"], col=col)
    for k in range(5):
        ang = k * 2.0 * math.pi / 5.0 + chair_yaw
        p_in = Vector((cx, cy, cz + 0.11))
        p_out = Vector((cx + math.cos(ang) * 0.31, cy + math.sin(ang) * 0.31, cz + 0.055))
        make_tube(f"Chair_StarLeg_{k}", [p_in, p_out], radius=0.016, verts=10, mat=M["chrome"], col=col)
        make_cyl(f"Chair_Caster_{k}", radius=0.026, depth=0.036, loc=(p_out.x, p_out.y, cz + 0.026), rot=(math.pi * 0.5, 0, ang), verts=14, mat=M["matte_black_metal"], col=col)

    # Molded Bent-Walnut Outer Seat & Backrest Shell (facing +X rotated by chair_yaw -> toward main desk!)
    seat_z = 0.45
    make_box("Chair_WalnutSeatShell", (0.50, 0.54, 0.034), c_pt(0.0, 0.0, seat_z - 0.02), (0, -0.04, chair_yaw), M["walnut_hero"], bevel=0.012, col=col)
    make_box("Chair_WalnutBackShell", (0.036, 0.52, 0.56), c_pt(-0.26, 0.0, seat_z + 0.28), (0, -0.18, chair_yaw), M["walnut_hero"], bevel=0.014, col=col)
    # Brushed steel spine brackets connecting seat to backrest
    for dy in (-0.14, 0.14):
        make_tube(f"Chair_Spine_{dy:.2f}", [c_pt(-0.10, dy, seat_z - 0.04), c_pt(-0.24, dy, seat_z - 0.02), c_pt(-0.29, dy, seat_z + 0.24)], radius=0.013, verts=10, mat=M["chrome"], col=col)

    # Plush Tufted Cognac Tan-Leather Seat & Ribbed Backrest Cushions!
    make_box("Chair_SeatCushion", (0.48, 0.52, 0.082), c_pt(0.02, 0.0, seat_z + 0.036), (0, -0.04, chair_yaw), M["tan_leather"], bevel=0.028, segments=3, col=col)
    # 3 Horizontal Plush Leather Ribbed Bolsters on Backrest
    for idx, bz in enumerate([0.14, 0.30, 0.46]):
        make_box(f"Chair_BackRib_{idx}", (0.078, 0.50, 0.15), c_pt(-0.21 - idx * 0.028, 0.0, seat_z + bz), (0, -0.18, chair_yaw), M["tan_leather"], bevel=0.026, segments=3, col=col)

    # Curved Brushed-Chrome Armrests with Tan-Leather Arm Pads
    for s_i, sy in enumerate((-0.28, 0.28)):
        make_tube(f"Chair_ArmLoop_{s_i}", [
            c_pt(0.14, sy, seat_z + 0.02),
            c_pt(0.16, sy, seat_z + 0.21),
            c_pt(-0.18, sy, seat_z + 0.21),
            c_pt(-0.22, sy, seat_z + 0.12),
        ], radius=0.012, verts=10, mat=M["chrome"], col=col)
        make_box(f"Chair_ArmPad_{s_i}", (0.28, 0.046, 0.024), c_pt(-0.01, sy, seat_z + 0.224), (0, 0, chair_yaw), M["tan_leather"], bevel=0.009, col=col)


def build_road_bike_and_foreground_lifestyle(M, col):
    # 1. Sleek Drop-Bar Road Bicycle leaning neatly against the right-front exposed brick wall (X ~ 3.55, Y in [-3.72, -2.02])
    # Tires rest strictly on FLOOR_Z! Slight 6-degree lean toward +X brick wall.
    bx, by, bz = 3.56, -2.86, FLOOR_Z
    lean_y = 0.105  # radians leaning toward +X brick wall (positive rot around Y tilts +Z toward +X!)
    rot_b = Euler((0.0, lean_y, 0.0), 'XYZ')

    def b_pt(lx, ly, lz):
        # local Y along bike length (-Y = rear, +Y = front), local Z up, local X lateral
        v = Vector((lx, ly, lz))
        v.rotate(rot_b)
        return Vector((bx, by, bz)) + v

    wheel_r = 0.34  # 700c road wheel radius
    rear_hub = Vector((0.0, -0.51, wheel_r))
    front_hub = Vector((0.0, 0.51, wheel_r))
    bb = Vector((0.0, -0.09, 0.28))       # bottom bracket
    seat_top = Vector((0.0, -0.23, 0.78))  # seat cluster
    head_top = Vector((0.0, 0.36, 0.80))   # head tube top
    head_bot = Vector((0.0, 0.40, 0.64))   # head tube bottom

    # Build BOTH 700c Road Wheels (deep carbon rim + tanwall tire + thin metallic spokes + hub!)
    for wname, hub in [("RearWheel", rear_hub), ("FrontWheel", front_hub)]:
        n_ring = 36
        tire_pts = []
        rim_pts = []
        for k in range(n_ring):
            ang = 2.0 * math.pi * k / n_ring
            dy = math.cos(ang)
            dz = math.sin(ang)
            tire_pts.append(b_pt(0.0, hub.y + dy * (wheel_r - 0.015), hub.z + dz * (wheel_r - 0.015)))
            rim_pts.append(b_pt(0.0, hub.y + dy * (wheel_r - 0.042), hub.z + dz * (wheel_r - 0.042)))
        make_tube(f"Bike_{wname}_Tire", tire_pts, radius=0.017, verts=10, mat=M["bike_tire"], closed=True, col=col)
        make_tube(f"Bike_{wname}_CarbonRim", rim_pts, radius=0.018, verts=10, mat=M["matte_black_metal"], closed=True, col=col)
        # Hub & 16 thin steel spokes
        make_cyl(f"Bike_{wname}_Hub", radius=0.020, depth=0.10, loc=b_pt(0.0, hub.y, hub.z), rot=(0.0, math.pi * 0.5 + lean_y, 0.0), verts=14, mat=M["chrome"], col=col)
        bm_sp = bmesh.new()
        for k in range(16):
            ang = 2.0 * math.pi * k / 16.0
            side_x = 0.025 if k % 2 == 0 else -0.025
            p0 = b_pt(side_x, hub.y, hub.z)
            p1 = b_pt(0.0, hub.y + math.cos(ang) * (wheel_r - 0.045), hub.z + math.sin(ang) * (wheel_r - 0.045))
            add_tube_to_bm(bm_sp, [p0, p1], radius=0.0022, verts=6)
        make_obj_from_bm(f"Bike_{wname}_Spokes", bm_sp, mat=M["brushed_steel"], col=col)

    # Aero Dark-Teal Metallic Carbon Frame Tubes
    bm_fr = bmesh.new()
    frame_segs = [
        (bb, seat_top, 0.018),       # seat tube
        (seat_top, head_top, 0.016), # top tube
        (bb, head_bot, 0.022),       # aero down tube
        (head_bot, head_top, 0.020), # head tube
    ]
    for p0, p1, r in frame_segs:
        add_tube_to_bm(bm_fr, [b_pt(*p0), b_pt(*p1)], radius=r, verts=12)
    # Twin rear stays & front fork blades
    for sx in (-0.048, 0.048):
        add_tube_to_bm(bm_fr, [b_pt(sx * 0.4, bb.y, bb.z), b_pt(sx, rear_hub.y, rear_hub.z)], radius=0.010, verts=8)
        add_tube_to_bm(bm_fr, [b_pt(sx * 0.35, seat_top.y, seat_top.z - 0.04), b_pt(sx, rear_hub.y, rear_hub.z)], radius=0.0085, verts=8)
        add_tube_to_bm(bm_fr, [b_pt(sx * 0.4, head_bot.y, head_bot.z), b_pt(sx, front_hub.y, front_hub.z)], radius=0.012, verts=8)
    make_obj_from_bm("Bike_TealCarbonFrame", bm_fr, mat=M["bike_teal"], col=col, smooth=True)

    # Seatpost + Slim Tan-Leather Racing Saddle
    saddle_pos = seat_top + Vector((0.0, -0.04, 0.14))
    make_tube("Bike_Seatpost", [b_pt(*seat_top), b_pt(*saddle_pos)], radius=0.013, verts=10, mat=M["matte_black_metal"], col=col)
    make_sphere("Bike_LeatherSaddle", radius=0.11, loc=b_pt(0.0, saddle_pos.y + 0.01, saddle_pos.z + 0.02), scale=(0.56, 1.32, 0.24), u_segs=16, v_segs=10, mat=M["tan_leather"], col=col)

    # Stem + Classic Road Drop Handlebars wrapped in dark/tan tape + Brake Hoods!
    stem_tip = head_top + Vector((0.0, 0.10, 0.055))
    make_tube("Bike_Stem", [b_pt(*head_top), b_pt(*stem_tip)], radius=0.013, verts=10, mat=M["matte_black_metal"], col=col)
    for sx in (-1.0, 1.0):
        drop_pts = [
            b_pt(0.0, stem_tip.y, stem_tip.z),
            b_pt(sx * 0.18, stem_tip.y, stem_tip.z),
            b_pt(sx * 0.20, stem_tip.y + 0.08, stem_tip.z - 0.01),
            b_pt(sx * 0.20, stem_tip.y + 0.11, stem_tip.z - 0.07),
            b_pt(sx * 0.20, stem_tip.y + 0.03, stem_tip.z - 0.13),
            b_pt(sx * 0.20, stem_tip.y - 0.03, stem_tip.z - 0.13),
        ]
        make_tube(f"Bike_DropBar_{sx:.0f}", drop_pts, radius=0.012, verts=10, mat=M["tan_leather"], col=col)
        # Brake hood
        make_box(f"Bike_Hood_{sx:.0f}", (0.026, 0.042, 0.062), b_pt(sx * 0.20, stem_tip.y + 0.10, stem_tip.z + 0.01), (0.2, lean_y, 0), M["camera_body_black"], bevel=0.005, col=col)

    # Crankset, Chainring & Water Bottle in Cage on Down Tube!
    make_cyl("Bike_Chainring", radius=0.095, depth=0.010, loc=b_pt(-0.045, bb.y, bb.z), rot=(0, math.pi * 0.5 + lean_y, 0), verts=24, mat=M["anodized_slate"], col=col)
    make_tube("Bike_CrankArm", [b_pt(-0.052, bb.y, bb.z), b_pt(-0.052, bb.y + 0.14, bb.z - 0.08)], radius=0.010, verts=8, mat=M["matte_black_metal"], col=col)
    # Bidon water bottle mounted inside triangle
    make_cyl("Bike_WaterBottle", radius=0.036, depth=0.19, loc=b_pt(0.0, 0.13, 0.49), rot=(0.78, lean_y, 0.0), verts=16, mat=M["ceramic_cream"], bevel=0.008, col=col)
    make_cyl("Bike_BottleCap", radius=0.026, depth=0.028, loc=b_pt(0.0, 0.20, 0.56), rot=(0.78, lean_y, 0.0), verts=14, mat=M["camera_body_black"], col=col)

    # 2. Lush Potted Monstera / Fiddle-Leaf Fig Plant at (0.68, -2.52, FLOOR_Z)
    px, py = 0.68, -2.52
    # Mid-century walnut crossed plant stand + fluted cream ceramic planter!
    for k in range(4):
        ang = k * math.pi * 0.5 + 0.4
        make_tube(f"PlantStand_Leg_{k}", [
            (px + math.cos(ang) * 0.22, py + math.sin(ang) * 0.22, FLOOR_Z),
            (px + math.cos(ang) * 0.20, py + math.sin(ang) * 0.20, FLOOR_Z + 0.40),
        ], radius=0.016, verts=10, mat=M["walnut_hero"], col=col)
    make_box("PlantStand_CrossA", (0.42, 0.032, 0.032), (px, py, FLOOR_Z + 0.16), (0, 0, 0.4), M["walnut_hero"], col=col)
    make_box("PlantStand_CrossB", (0.032, 0.42, 0.032), (px, py, FLOOR_Z + 0.16), (0, 0, 0.4), M["walnut_hero"], col=col)
    make_cyl("Monstera_Pot", radius=0.17, r2=0.20, depth=0.34, loc=(px, py, FLOOR_Z + 0.34), verts=28, mat=M["ceramic_cream"], bevel=0.012, col=col)
    make_cyl("Monstera_Soil", radius=0.185, depth=0.03, loc=(px, py, FLOOR_Z + 0.49), verts=22, mat=M["soil_dark"], col=col)

    # Organic curved stems & 16 lush curved Monstera leaves arching organically outward!
    rng = random.Random(515)
    bm_st = bmesh.new()
    bm_lf = bmesh.new()
    for i in range(16):
        ang = i * (2.0 * math.pi / 16.0) + rng.uniform(-0.15, 0.15)
        tier = i % 3
        height = 0.28 + tier * 0.20 + rng.uniform(0.0, 0.08)
        reach = 0.22 + (2 - tier) * 0.14 + rng.uniform(0.0, 0.06)
        p0 = Vector((px + math.cos(ang) * 0.04, py + math.sin(ang) * 0.04, FLOOR_Z + 0.48))
        p1 = Vector((px + math.cos(ang) * (reach * 0.48), py + math.sin(ang) * (reach * 0.48), FLOOR_Z + 0.48 + height * 0.80))
        p2 = Vector((px + math.cos(ang) * reach, py + math.sin(ang) * reach, FLOOR_Z + 0.48 + height))
        add_tube_to_bm(bm_st, [p0, p1, p2], radius=0.0085, verts=8)

        # Build smoothly arched multi-segment botanical leaf blade with graceful droop & midrib
        fwd = Vector((math.cos(ang), math.sin(ang), -0.25 - 0.14 * (2 - tier))).normalized()
        side = Vector((-math.sin(ang), math.cos(ang), 0.0)).normalized()
        up = side.cross(fwd).normalized()
        lw = rng.uniform(0.14, 0.19)
        ll = rng.uniform(0.24, 0.32)
        profile = [
            (0.00, 0.08, 0.00),
            (0.18, 0.62, 0.022),
            (0.42, 0.92, 0.030),
            (0.68, 0.78, 0.012),
            (0.88, 0.38, -0.020),
            (1.00, 0.00, -0.055),
        ]
        rows = []
        for s_frac, w_frac, arch_z in profile:
            center_p = p2 + fwd * (ll * s_frac) + up * arch_z
            if w_frac < 0.01:
                v_tip = bm_lf.verts.new(center_p)
                rows.append((v_tip,))
            else:
                vl = bm_lf.verts.new(center_p - side * (lw * w_frac) + up * (0.016 * w_frac))
                vm = bm_lf.verts.new(center_p - up * (0.008 * w_frac))
                vr = bm_lf.verts.new(center_p + side * (lw * w_frac) + up * (0.016 * w_frac))
                rows.append((vl, vm, vr))
        for k in range(len(rows) - 1):
            r0, r1 = rows[k], rows[k + 1]
            if len(r1) == 1:
                bm_lf.faces.new((r0[0], r1[0], r0[1]))
                bm_lf.faces.new((r0[1], r1[0], r0[2]))
            else:
                bm_lf.faces.new((r0[0], r1[0], r1[1], r0[1]))
                bm_lf.faces.new((r0[1], r1[1], r1[2], r0[2]))
    make_obj_from_bm("Monstera_Stems", bm_st, mat=M["plant_stem"], col=col, smooth=True)
    make_obj_from_bm("Monstera_Leaves", bm_lf, mat=M["leaf_monstera"], col=col, smooth=True)

    # 3. Folded Carbon-Fiber Studio Tripod with Ball Head standing neatly at (-0.08, -1.92, FLOOR_Z)
    tx, ty = -0.08, -1.92
    head_z = FLOOR_Z + 1.08
    for k in range(3):
        ang = k * 2.0 * math.pi / 3.0 + 0.45
        p_foot = Vector((tx + math.cos(ang) * 0.18, ty + math.sin(ang) * 0.18, FLOOR_Z))
        p_apex = Vector((tx + math.cos(ang) * 0.032, ty + math.sin(ang) * 0.032, head_z - 0.12))
        make_tube(f"Tripod_Leg_{k}", [p_foot, p_apex], radius=0.014, verts=12, mat=M["camera_body_black"], col=col)
        # Twist lock collars
        for frac in (0.35, 0.68):
            cp = p_foot.lerp(p_apex, frac)
            make_cyl(f"Tripod_Lock_{k}_{frac:.2f}", radius=0.017, depth=0.028, loc=cp, verts=12, mat=M["anodized_slate"], col=col)
    make_cyl("Tripod_Spider", radius=0.044, depth=0.045, loc=(tx, ty, head_z - 0.10), verts=18, mat=M["anodized_slate"], col=col)
    make_cyl("Tripod_CenterCol", radius=0.016, depth=0.14, loc=(tx, ty, head_z - 0.03), verts=16, mat=M["matte_black_metal"], col=col)
    make_sphere("Tripod_BallHead", radius=0.034, loc=(tx, ty, head_z + 0.04), u_segs=18, v_segs=12, mat=M["anodized_slate"], col=col)
    make_box("Tripod_QRPlate", (0.068, 0.052, 0.018), (tx, ty, head_z + 0.075), mat=M["camera_red_ring"], bevel=0.003, col=col)

    # 4. Slatted Vintage Photo Crate + Stacked Photography Art Books & Vintage Lens at (1.74, -2.90, FLOOR_Z)
    fx, fy = 1.74, -2.90
    fyaw = -0.24
    frot = Euler((0, 0, fyaw), 'XYZ')
    cw, cd = 0.58, 0.42
    make_box("StudioCrate_Bot", (cw, cd, 0.02), (fx, fy, FLOOR_Z + 0.01), (0, 0, fyaw), M["crate_wood"], col=col)
    make_box("StudioCrate_Lid", (cw - 0.02, cd - 0.02, 0.022), (fx, fy, FLOOR_Z + 0.295), (0, 0, fyaw), M["walnut_hero"], bevel=0.004, col=col)
    for dz in [0.07, 0.16, 0.25]:
        for sy in (-cd * 0.48, cd * 0.48):
            off = Vector((0, sy, dz)); off.rotate(frot)
            make_box(f"StudioCrateFB_{dz:.2f}_{sy:.2f}", (cw, 0.018, 0.065), (fx + off.x, fy + off.y, FLOOR_Z + off.z), (0, 0, fyaw), M["crate_wood"], bevel=0.003, col=col)
        for sx in (-cw * 0.48, cw * 0.48):
            off = Vector((sx, 0, dz)); off.rotate(frot)
            make_box(f"StudioCrateLR_{dz:.2f}_{sx:.2f}", (0.018, cd, 0.065), (fx + off.x, fy + off.y, FLOOR_Z + off.z), (0, 0, fyaw), M["crate_wood"], bevel=0.003, col=col)
    # Propped art books & vintage lens resting on top of the wooden crate
    make_box("CrateTop_Book1", (0.28, 0.22, 0.038), (fx - 0.06, fy + 0.02, FLOOR_Z + 0.325), (0, 0, -0.15), M["book_navy"], bevel=0.004, col=col)
    make_box("CrateTop_Book2", (0.25, 0.20, 0.032), (fx - 0.05, fy + 0.01, FLOOR_Z + 0.360), (0, 0, -0.32), M["book_cream"], bevel=0.004, col=col)
    make_cyl("CrateTop_LensDecor", radius=0.042, depth=0.10, loc=(fx + 0.14, fy - 0.04, FLOOR_Z + 0.356), verts=20, mat=M["camera_body_black"], col=col)
    make_cyl("CrateTop_LensGlass", radius=0.034, depth=0.008, loc=(fx + 0.14, fy - 0.04, FLOOR_Z + 0.407), verts=18, mat=M["lens_glass"], col=col)


def build_desk_camera_zone(M):
    col = ensure_collection("03_Desk_Camera_ZoneB")
    build_hero_walnut_desk(M, col)
    gear_info = build_monitors_keyboard_and_desk_gear(M, col)
    cab_info = build_gear_wall_shelves_and_dry_cabinet(M, col)
    build_rug_and_swivel_chair(M, col)
    build_road_bike_and_foreground_lifestyle(M, col)
    gear_info.update(cab_info)
    return gear_info
