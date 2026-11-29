"""Rainy-night street storytelling props: White Kei-van, 2 glowing vending machines, clear umbrella stand + open umbrella, payphone booth, red mailbox, traffic light, utility poles/wires, wet foliage & subtle rain streaks."""
import math
import random
import bpy
import bmesh
from mathutils import Vector
from env_base import ensure_collection, add_box, add_cylinder, add_uv_panel, add_tube_curve
from viaduct_store import Z_GROUND, PIER_L_X, PIER_R_X, VIADUCT_YC


def build_kei_van(loc, rot_z, mats, col):
    """Retro white Japanese Kei-Van (sculpted dark reflective greenhouse + slim pillars + glowing headlights & red taillights)."""
    cx, cy, cz = loc
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def tw(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    # Local faces -Y (front cab at -Y, rear hatch at +Y)
    # 1. Boxy-cute rounded pearl-white lower body & snub-nose front face
    add_box("Kei_LowerBody", (1.44, 3.04, 0.66), tw(0, 0.0, 0.58), (0, 0, rot_z), mats["car_white"], col, bevel=0.09, bevel_segments=3, smooth=True)
    # Subtle charcoal side rubbing strip & sliding door rail groove
    for sx in (-0.725, 0.725):
        add_box(f"Kei_RubStrip_{sx:.2f}", (0.025, 2.74, 0.065), tw(sx, 0.02, 0.44), (0, 0, rot_z), mats["metal_dark"], col, bevel=0.008)
        add_box(f"Kei_DoorRail_{sx:.2f}", (0.018, 1.38, 0.025), tw(sx, 0.68, 0.86), (0, 0, rot_z), mats["metal_dark"], col)

    # 2. Greenhouse: Continuous glossy dark reflective cabin glass core + sculpted pearl-white roof + 8 slim A/B/C/D pillars!
    add_box("Kei_GlassCore", (1.30, 2.70, 0.56), tw(0, 0.06, 1.15), (0, 0, rot_z), mats["car_glass"], col, bevel=0.06, bevel_segments=2, smooth=True)
    add_box("Kei_RoofCap", (1.36, 2.78, 0.14), tw(0, 0.06, 1.48), (0, 0, rot_z), mats["car_white"], col, bevel=0.06, bevel_segments=3, smooth=True)
    for px_s in (-0.64, 0.64):
        add_box(f"Kei_PA_{px_s:.2f}", (0.065, 0.08, 0.60), tw(px_s, -1.24, 1.16), (-0.16, 0, rot_z), mats["car_white"], col, bevel=0.015)
        add_box(f"Kei_PB_{px_s:.2f}", (0.065, 0.08, 0.58), tw(px_s, -0.34, 1.16), (0, 0, rot_z), mats["car_white"], col, bevel=0.015)
        add_box(f"Kei_PC_{px_s:.2f}", (0.065, 0.09, 0.58), tw(px_s, 0.54, 1.16), (0, 0, rot_z), mats["car_white"], col, bevel=0.015)
        add_box(f"Kei_PD_{px_s:.2f}", (0.065, 0.10, 0.59), tw(px_s, 1.38, 1.16), (0.08, 0, rot_z), mats["car_white"], col, bevel=0.015)
    # Windshield wipers on front glass
    for wx in (-0.28, 0.24):
        add_box(f"Kei_Wiper_{wx:.2f}", (0.38, 0.02, 0.02), tw(wx, -1.31, 0.96), (0, 0.28, rot_z), mats["metal_dark"], col)

    # 3. Roof Utility Rack & Waterproof Blue-Tarp Delivery Crate
    for rx in (-0.48, 0.48):
        add_box(f"Kei_RackRail_{rx:.2f}", (0.03, 1.72, 0.03), tw(rx, 0.26, 1.61), (0, 0, rot_z), mats["metal_dark"], col)
        for ry_f in (-0.52, 0.26, 1.04):
            add_box(f"Kei_RackFoot_{rx:.2f}_{ry_f:.2f}", (0.03, 0.04, 0.08), tw(rx, ry_f, 1.56), (0, 0, rot_z), mats["metal_dark"], col)
    for ry_b in (-0.44, 0.02, 0.48, 0.96):
        add_box(f"Kei_RackCross_{ry_b:.2f}", (0.98, 0.03, 0.03), tw(0, ry_b, 1.60), (0, 0, rot_z), mats["metal_dark"], col)
    add_box("Kei_RoofBox", (0.68, 0.86, 0.24), tw(-0.04, 0.48, 1.73), (0, 0, rot_z + 0.05), mats["tarp_blue"], col, bevel=0.035)
    for sy_s in (0.24, 0.72):
        add_box(f"Kei_Strap_{sy_s:.2f}", (0.71, 0.04, 0.25), tw(-0.04, sy_s, 1.73), (0, 0, rot_z + 0.05), mats["curb_yellow"], col)

    # 4. Bumpers, Grille, Kei Yellow License Plate, Mirrors & Vivid Glowing Headlights / Taillights!
    add_box("Kei_BumperF", (1.48, 0.14, 0.18), tw(0, -1.53, 0.34), (0, 0, rot_z), mats["metal_dark"], col, bevel=0.035)
    add_box("Kei_BumperR", (1.48, 0.14, 0.18), tw(0, 1.53, 0.34), (0, 0, rot_z), mats["metal_dark"], col, bevel=0.035)
    add_box("Kei_Grille", (0.66, 0.04, 0.18), tw(0, -1.52, 0.62), (0, 0, rot_z), mats["metal_dark"], col, bevel=0.012)
    for gz in (0.57, 0.62, 0.67):
        add_box(f"Kei_GrilleBar_{gz:.2f}", (0.62, 0.02, 0.016), tw(0, -1.54, gz), (0, 0, rot_z), mats["galv_steel"], col)
    # Iconic Japanese yellow Kei-car license plates front & rear
    add_box("Kei_PlateF", (0.30, 0.02, 0.13), tw(0, -1.60, 0.36), (0, 0, rot_z), mats["curb_yellow"], col)
    add_box("Kei_PlateR", (0.30, 0.02, 0.13), tw(0, 1.60, 0.42), (0, 0, rot_z), mats["curb_yellow"], col)

    for sx in (-0.50, 0.50):
        # Round-square retro glowing headlights
        add_box(f"Kei_HL_Housing_{sx:.2f}", (0.24, 0.07, 0.17), tw(sx, -1.51, 0.64), (0, 0, rot_z), mats["galv_steel"], col, bevel=0.02)
        add_box(f"Kei_HL_Lens_{sx:.2f}", (0.19, 0.04, 0.13), tw(sx, -1.54, 0.64), (0, 0, rot_z), mats["headlight"], col, bevel=0.015)
        # Tall vertical glowing ruby taillights
        add_box(f"Kei_TL_Housing_{sx:.2f}", (0.15, 0.06, 0.34), tw(sx * 1.18, 1.51, 0.66), (0, 0, rot_z), mats["metal_dark"], col, bevel=0.015)
        add_box(f"Kei_TL_Lens_{sx:.2f}", (0.11, 0.04, 0.28), tw(sx * 1.18, 1.54, 0.66), (0, 0, rot_z), mats["taillight"], col, bevel=0.012)
        # Side mirrors
        add_box(f"Kei_MirrorArm_{sx:.2f}", (0.12, 0.03, 0.03), tw(sx * 1.48, -1.04, 0.94), (0, 0, rot_z), mats["metal_dark"], col)
        add_box(f"Kei_Mirror_{sx:.2f}", (0.08, 0.11, 0.14), tw(sx * 1.58, -1.06, 0.98), (0, 0, rot_z), mats["metal_dark"], col, bevel=0.015)

    # 5. Four Wheels (rubber tires + silver rims + dark center caps)
    for wx in (-0.68, 0.68):
        for wy in (-0.98, 0.96):
            add_cylinder(f"Kei_Tire_{wx:.1f}_{wy:.1f}", 0.28, 0.18, tw(wx, wy, 0.28), (0, math.pi / 2, rot_z), segments=24, mat=mats["rubber"], col=col, bevel=0.028)
            add_cylinder(f"Kei_Rim_{wx:.1f}_{wy:.1f}", 0.16, 0.20, tw(wx, wy, 0.28), (0, math.pi / 2, rot_z), segments=18, mat=mats["galv_steel"], col=col)
            add_cylinder(f"Kei_Cap_{wx:.1f}_{wy:.1f}", 0.065, 0.215, tw(wx, wy, 0.28), (0, math.pi / 2, rot_z), segments=14, mat=mats["metal_dark"], col=col)


def build_vending_machine(name, loc, rot_z, body_mat, front_mat, trim_mat, mats, col):
    """Brightly illuminated Japanese drink vending machine."""
    cx, cy, cz = loc
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def tw(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    add_box(f"{name}_Plinth", (0.94, 0.62, 0.08), tw(0, 0, 0.04), (0, 0, rot_z), mats["metal_dark"], col)
    add_box(f"{name}_Body", (0.98, 0.66, 1.84), tw(0, 0, 0.96), (0, 0, rot_z), body_mat, col, bevel=0.025)
    add_uv_panel(f"{name}_Front", 0.90, 1.68, tw(0, -0.336, 0.97), (0, 0, rot_z), front_mat, col)
    add_box(f"{name}_Canopy", (1.02, 0.74, 0.06), tw(0, -0.04, 1.89), (0, 0, rot_z), trim_mat, col, bevel=0.012)


def build_umbrella_stand_and_open_umbrella(mats, col):
    """Clear tubular umbrella stand with 5 folded umbrellas + 1 open translucent clear vinyl umbrella beside entrance."""
    ux, uy, uz = -0.96, 0.56, Z_GROUND
    # Drip tray + brushed steel frame rack
    add_box("UmbStand_Tray", (0.34, 0.56, 0.06), (ux, uy, uz + 0.03), mat=mats["metal_dark"], col=col, bevel=0.01)
    for dx in (-0.14, 0.14):
        for dy in (-0.25, 0.25):
            add_cylinder(f"UmbStand_Post_{dx:.2f}_{dy:.2f}", 0.014, 0.54, (ux + dx, uy + dy, uz + 0.29), mat=mats["galv_steel"], col=col)
    # Upper perimeter rail & grid dividers
    for dy in (-0.25, 0.25):
        add_box(f"UmbStand_RailX_{dy:.2f}", (0.30, 0.022, 0.022), (ux, uy + dy, uz + 0.55), mat=mats["galv_steel"], col=col)
    for dx in (-0.14, 0.0, 0.14):
        add_box(f"UmbStand_RailY_{dx:.2f}", (0.022, 0.52, 0.022), (ux + dx, uy, uz + 0.55), mat=mats["galv_steel"], col=col)

    # 5 Folded umbrellas tucked inside rack (clear vinyl, navy, yellow, coral)
    folded_specs = [
        (-0.06, -0.17, 0.06, -0.08, mats["glass_umbrella"]),
        (0.06, -0.09, -0.05, 0.06, mats["umb_navy"]),
        (-0.05, 0.02, 0.08, 0.04, mats["glass_umbrella"]),
        (0.06, 0.12, -0.07, -0.05, mats["umb_yellow"]),
        (-0.04, 0.19, 0.04, 0.08, mats["umb_coral"]),
    ]
    for i, (ox, oy, rx, ry, umat) in enumerate(folded_specs):
        add_cylinder(f"FoldUmb_Body_{i}", 0.032, 0.64, (ux + ox, uy + oy, uz + 0.36), (rx, ry, 0), radius2=0.014, mat=umat, col=col)
        add_cylinder(f"FoldUmb_Shaft_{i}", 0.008, 0.78, (ux + ox, uy + oy, uz + 0.44), (rx, ry, 0), mat=mats["galv_steel"], col=col)
        # Cute J-curve handle top
        top_x = ux + ox + math.sin(ry) * 0.40
        top_y = uy + oy - math.sin(rx) * 0.40
        add_tube_curve(
            f"FoldUmb_Handle_{i}",
            [(top_x, top_y, uz + 0.78), (top_x, top_y, uz + 0.87), (top_x + 0.04, top_y, uz + 0.90), (top_x + 0.075, top_y, uz + 0.85)],
            radius=0.011, bevel_res=3, mat=mats["ceramic_white"] if i % 2 == 0 else mats["metal_dark"], col=col,
        )

    # 1 Open Translucent Clear Vinyl Umbrella resting tilted playfully on wet tile in front of -Y storefront glow!
    cx, cy, cz = 0.62, -0.98, Z_GROUND + 0.25
    tilt = (0.58, -0.42, 0.45)
    # Build sculpted 8-panel dome canopy + crisp thin wireframe ribs via bmesh
    bm = bmesh.new()
    segs = 8
    r_outer = 0.46
    h_dome = 0.22
    apex = bm.verts.new((0.0, 0.0, h_dome))
    mid_ring = []
    rim_ring = []
    for i in range(segs):
        a = i * math.tau / segs
        mid_ring.append(bm.verts.new((r_outer * 0.56 * math.cos(a), r_outer * 0.56 * math.sin(a), h_dome * 0.68)))
        rim_ring.append(bm.verts.new((r_outer * math.cos(a), r_outer * math.sin(a), 0.0)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((apex, mid_ring[i], mid_ring[j]))
        bm.faces.new((mid_ring[i], rim_ring[i], rim_ring[j], mid_ring[j]))
    mesh = bpy.data.meshes.new("OpenUmbrella_Canopy")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    u_obj = bpy.data.objects.new("OpenUmbrella_Canopy", mesh)
    u_obj.location = (cx, cy, cz)
    u_obj.rotation_euler = tilt
    u_obj.data.materials.append(mats["glass_umbrella"])
    col.objects.link(u_obj)

    # Central shaft + white handle & 8 delicate silver umbrella ribs so the open umbrella reads unmistakably!
    from mathutils import Euler
    rot_m = Euler(tilt, "XYZ").to_matrix()
    center_v = Vector((cx, cy, cz))
    p_apex = center_v + rot_m @ Vector((0, 0, h_dome + 0.05))
    p_handle = center_v + rot_m @ Vector((0, 0, -0.40))
    add_tube_curve("OpenUmbrella_Shaft", [p_handle, p_apex], radius=0.008, bevel_res=3, mat=mats["galv_steel"], col=col)
    for i in range(segs):
        a = i * math.tau / segs
        p_mid = center_v + rot_m @ Vector((r_outer * 0.56 * math.cos(a), r_outer * 0.56 * math.sin(a), h_dome * 0.68))
        p_rim = center_v + rot_m @ Vector((r_outer * math.cos(a), r_outer * math.sin(a), 0.0))
        add_tube_curve(f"OpenUmbrella_Rib_{i}", [center_v + rot_m @ Vector((0, 0, h_dome)), p_mid, p_rim], radius=0.004, bevel_res=2, mat=mats["ceramic_white"], col=col)


def build_payphone_booth(loc, mats, col):
    """Illuminated retro emerald-silver glass Japanese public payphone booth."""
    cx, cy, cz = loc
    w, d, h = 0.92, 0.92, 2.26
    # Base plinth & 4 corner emerald aluminum mullions
    add_box("Booth_Base", (w + 0.06, d + 0.06, 0.09), (cx, cy, cz + 0.045), mat=mats["store_plinth"], col=col, bevel=0.012)
    for dx in (-w * 0.46, w * 0.46):
        for dy in (-d * 0.46, d * 0.46):
            add_box(f"Booth_Post_{dx:.2f}_{dy:.2f}", (0.065, 0.065, h - 0.22), (cx + dx, cy + dy, cz + 0.08 + (h - 0.22) * 0.5), mat=mats["booth_teal"], col=col, bevel=0.008)
    # Kick panels & clear glass walls (3 sides + half door front)
    add_box("Booth_BackGlass", (w - 0.10, 0.02, h - 0.44), (cx, cy + d * 0.46, cz + 1.06), mat=mats["glass_booth"], col=col)
    add_box("Booth_LeftGlass", (0.02, d - 0.10, h - 0.44), (cx - w * 0.46, cy, cz + 1.06), mat=mats["glass_booth"], col=col)
    add_box("Booth_RightGlass", (0.02, d - 0.10, h - 0.44), (cx + w * 0.46, cy, cz + 1.06), mat=mats["glass_booth"], col=col)
    add_box("Booth_FrontGlass", (w * 0.62, 0.02, h - 0.48), (cx - 0.12, cy - d * 0.46, cz + 1.06), mat=mats["glass_booth"], col=col)
    # Glowing Roof Fascia Box with "公用电话 · TEL" sign on -Y and -X!
    add_box("Booth_RoofBox", (w + 0.08, d + 0.08, 0.30), (cx, cy, cz + h - 0.12), mat=mats["booth_teal"], col=col, bevel=0.02)
    add_uv_panel("Booth_SignF", w - 0.04, 0.24, (cx, cy - d * 0.5 - 0.045, cz + h - 0.12), (0, 0, 0), mats["phone_sign"], col)
    add_uv_panel("Booth_SignL", d - 0.04, 0.24, (cx - w * 0.5 - 0.045, cy, cz + h - 0.12), (0, 0, -math.pi / 2), mats["phone_sign"], col)
    # Interior warm ceiling lamp + green payphone unit & shelf
    add_box("Booth_CeilLamp", (0.48, 0.48, 0.04), (cx, cy, cz + h - 0.29), mat=mats["ceiling_led"], col=col)
    add_box("Booth_Shelf", (0.68, 0.26, 0.04), (cx, cy + 0.24, cz + 0.96), mat=mats["galv_steel"], col=col)
    add_box("Booth_PhoneUnit", (0.28, 0.22, 0.42), (cx, cy + 0.26, cz + 1.32), mat=mats["fascia_green"], col=col, bevel=0.02)
    add_box("Booth_Keypad", (0.16, 0.03, 0.16), (cx, cy + 0.145, cz + 1.28), mat=mats["ceramic_white"], col=col)
    add_box("Booth_Handset", (0.06, 0.08, 0.24), (cx - 0.15, cy + 0.22, cz + 1.34), mat=mats["metal_dark"], col=col, bevel=0.015)


def build_red_mailbox(loc, mats, col):
    """Iconic glossy vermilion-red Japanese corner postbox."""
    cx, cy, cz = loc
    add_cylinder("Post_Base", 0.20, 0.10, (cx, cy, cz + 0.05), mat=mats["store_plinth"], col=col, bevel=0.015)
    add_cylinder("Post_Leg", 0.085, 0.56, (cx, cy, cz + 0.34), mat=mats["metal_dark"], col=col)
    add_box("Post_Body", (0.42, 0.38, 0.68), (cx, cy, cz + 0.94), mat=mats["postbox_red"], col=col, bevel=0.035)
    add_box("Post_Cap", (0.48, 0.44, 0.08), (cx, cy, cz + 1.31), mat=mats["postbox_red"], col=col, bevel=0.025)
    # Twin mail slots facing -Y
    for ox in (-0.10, 0.10):
        add_box(f"Post_Slot_{ox:.2f}", (0.14, 0.04, 0.045), (cx + ox, cy - 0.19, cz + 1.14), mat=mats["metal_dark"], col=col)
    add_box("Post_Label", (0.22, 0.02, 0.18), (cx, cy - 0.195, cz + 0.90), mat=mats["ceramic_white"], col=col)


def build_wet_foliage_and_planters(mats, col):
    """Layered wet midnight Japanese shrubs & leafy fern/weed tufts (real ruffled foliage blades, never plastic balls!)."""
    rng = random.Random(88)

    def add_shrub_cluster(prefix, cx, cy, cz, count=26, spread=0.36, leaf_len=(0.14, 0.28), mat_key="shrub_wet"):
        bm = bmesh.new()
        for i in range(count):
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(0.0, spread)
            bx = cx + math.cos(ang) * dist
            by = cy + math.sin(ang) * dist
            L = rng.uniform(*leaf_len)
            W = L * rng.uniform(0.32, 0.48)
            yaw = rng.uniform(0, math.tau)
            pitch = rng.uniform(0.38, 1.05)
            cyw, syw = math.cos(yaw), math.sin(yaw)
            cp, sp = math.cos(pitch), math.sin(pitch)
            # Sculpted arched 4-vert diamond leaf blade radiating upward & outward
            p0 = Vector((bx, by, cz + rng.uniform(0.0, 0.06)))
            fwd = Vector((cyw * cp, syw * cp, sp))
            side = Vector((-syw, cyw, 0.0))
            p_l = p0 + fwd * (L * 0.48) - side * (W * 0.5)
            p_r = p0 + fwd * (L * 0.48) + side * (W * 0.5)
            p_tip = p0 + fwd * L + Vector((0, 0, -L * 0.16))
            v0 = bm.verts.new(p0)
            v1 = bm.verts.new(p_l)
            v2 = bm.verts.new(p_tip)
            v3 = bm.verts.new(p_r)
            bm.faces.new((v0, v1, v2, v3))
        mesh = bpy.data.meshes.new(f"{prefix}_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(prefix, mesh)
        obj.data.materials.append(mats[mat_key])
        col.objects.link(obj)

    # Mossy wet fern/weed tufts hugging Left & Right bridge pier bases!
    add_shrub_cluster("PierL_WeedsF", PIER_L_X - 0.44, VIADUCT_YC - 0.85, Z_GROUND, count=36, spread=0.34, leaf_len=(0.16, 0.34), mat_key="moss_wet")
    add_shrub_cluster("PierL_WeedsB", PIER_L_X + 0.44, VIADUCT_YC - 0.90, Z_GROUND, count=30, spread=0.30, leaf_len=(0.14, 0.28), mat_key="shrub_wet")
    add_shrub_cluster("PierR_WeedsF", PIER_R_X - 0.36, VIADUCT_YC - 0.96, Z_GROUND, count=40, spread=0.38, leaf_len=(0.16, 0.36), mat_key="shrub_wet")
    add_shrub_cluster("PierR_Moss", PIER_R_X + 0.38, VIADUCT_YC - 0.82, Z_GROUND, count=30, spread=0.30, leaf_len=(0.14, 0.28), mat_key="moss_wet")

    # Small concrete sidewalk planter beside right corner + outer verge shrub strip
    planters = [
        ("Planter_RightSide", (0.58, 1.28, 0.36), (5.24, 1.15, Z_GROUND + 0.18)),
        ("Planter_OuterL", (0.34, 1.56, 0.24), (-5.78, -3.55, 0.21)),
    ]
    for pname, psz, ploc in planters:
        add_box(pname, psz, ploc, mat=mats["viaduct_concrete"], col=col, bevel=0.02)
        add_box(pname + "_Soil", (psz[0] - 0.10, psz[1] - 0.10, 0.05), (ploc[0], ploc[1], ploc[2] + psz[2] * 0.5 - 0.02), mat=mats["wet_soil"], col=col)
        # Distribute lush leafy tufts along the length of the planter box!
        for oy in (-0.42, 0.0, 0.42):
            add_shrub_cluster(f"{pname}_Bush_{oy:.1f}", ploc[0], ploc[1] + oy, ploc[2] + psz[2] * 0.5, count=28, spread=0.14, leaf_len=(0.18, 0.34), mat_key="shrub_wet")

    # 2 Wet Ceramic Potted Shrubs flanking the store's left-rear entrance edge
    for idx, (px, py) in enumerate([(-0.92, 2.88), (-0.92, 3.68)]):
        add_cylinder(f"StorePot_{idx}", 0.16, 0.32, (px, py, Z_GROUND + 0.16), radius2=0.20, mat=mats["store_plinth"], col=col, bevel=0.015)
        add_shrub_cluster(f"StorePotBush_{idx}", px, py, Z_GROUND + 0.30, count=32, spread=0.11, leaf_len=(0.18, 0.32), mat_key="shrub_wet")


def build_subtle_rain_streaks(mats, col):
    """Ultra-delicate sparse wind-slanted rain streaks concentrated near light sources (never thick clutter!)."""
    rng = random.Random(202611)
    bm = bmesh.new()
    zones = [
        (-1.8, -0.4, -1.6, 3.2, 0.6, 4.4, 34),
        (-4.6, -2.2, -3.8, 2.2, 0.5, 4.6, 26),
        (0.2, 4.6, -3.6, -0.6, 0.6, 4.2, 24),
        (-4.2, 4.2, 1.8, 5.2, 6.4, 9.0, 22),
    ]
    wind_x = 0.10
    wind_y = -0.06
    for x0, x1, y0, y1, z0, z1, count in zones:
        for _ in range(count):
            rx = rng.uniform(x0, x1)
            ry = rng.uniform(y0, y1)
            rz = rng.uniform(z0, z1)
            length = rng.uniform(0.26, 0.52)
            w = 0.0026
            p_bot = Vector((rx, ry, rz))
            p_top = Vector((rx + wind_x * length, ry + wind_y * length, rz + length))
            for ox, oy in ((w, -w), (w, w)):
                v0 = bm.verts.new((p_bot.x - ox, p_bot.y - oy, p_bot.z))
                v1 = bm.verts.new((p_bot.x + ox, p_bot.y + oy, p_bot.z))
                v2 = bm.verts.new((p_top.x + ox * 0.35, p_top.y + oy * 0.35, p_top.z))
                v3 = bm.verts.new((p_top.x - ox * 0.35, p_top.y - oy * 0.35, p_top.z))
                bm.faces.new((v0, v1, v2, v3))

    mesh = bpy.data.meshes.new("Rain_Streaks_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Rain_Streaks", mesh)
    obj.data.materials.append(mats["rain_streak"])
    col.objects.link(obj)


def build_street_props(mats):
    col = ensure_collection("04_Street_Props")

    # 1. Retro White Japanese Kei-Van parked cleanly on wet left street facing -Y
    build_kei_van((-3.58, 0.15, 0.0), 0.0, mats, col)

    # 2. Two Glowing Illuminated Drink Vending Machines neatly tucked along -Y store tile wall!
    build_vending_machine(
        "Vending_Cold", (2.86, -0.78, Z_GROUND), 0.0,
        mats["vending_white"], mats["vending_cold"], mats["metal_pole"], mats, col,
    )
    build_vending_machine(
        "Vending_Hot", (3.92, -0.78, Z_GROUND), 0.0,
        mats["vending_red"], mats["vending_hot"], mats["metal_dark"], mats, col,
    )

    # 3. Wet Sidewalk Trash & Bottle-Recycling Bins beside vending machines
    for idx, (bx, bmat) in enumerate([(4.60, mats["bin_green"]), (4.96, mats["bin_grey"])]):
        add_box(f"TrashBin_{idx}", (0.32, 0.38, 0.78), (bx, -0.68, Z_GROUND + 0.39), mat=bmat, col=col, bevel=0.02)
        add_box(f"TrashBin_Hood_{idx}", (0.34, 0.40, 0.16), (bx, -0.68, Z_GROUND + 0.82), mat=bmat, col=col, bevel=0.02)
        add_box(f"TrashBin_Slot_{idx}", (0.20, 0.04, 0.08), (bx, -0.87, Z_GROUND + 0.76), mat=mats["metal_dark"], col=col)

    # 4. Clear Umbrella Stand + Open Translucent Vinyl Umbrella beside entrance
    build_umbrella_stand_and_open_umbrella(mats, col)

    # 5. Illuminated Retro Glass Payphone Booth (right-front sidewalk) & Classic Red Street Mailbox (front-right curb, clear of neon sign!)
    build_payphone_booth((5.02, -1.52, Z_GROUND), mats, col)
    build_red_mailbox((-0.36, -1.84, Z_GROUND), mats, col)

    # 6. Overhanging Street Traffic Light — positioned cleanly at X = 3.45 so it NEVER blocks signboard or vending machines!
    tx, ty = 3.45, -2.06
    add_cylinder("Traffic_Base", 0.13, 0.24, (tx, ty, Z_GROUND + 0.12), mat=mats["metal_pole"], col=col, bevel=0.02)
    add_cylinder("Traffic_Pole", 0.056, 3.85, (tx, ty, Z_GROUND + 1.96), mat=mats["metal_pole"], col=col)
    add_tube_curve("Traffic_Arm", [(tx, ty, Z_GROUND + 3.68), (tx, ty - 1.45, Z_GROUND + 3.68)], radius=0.038, mat=mats["metal_pole"], col=col)
    add_box("Traffic_Head", (0.24, 0.78, 0.26), (tx, ty - 0.98, Z_GROUND + 3.55), mat=mats["metal_dark"], col=col, bevel=0.02)
    # 3 Traffic lenses facing -X (toward oncoming crosswalk traffic & Hero Iso camera!)
    add_cylinder("Traffic_Lens_R", 0.078, 0.04, (tx - 0.125, ty - 0.76, Z_GROUND + 3.55), (0, math.pi / 2, 0), mat=mats["traffic_red"], col=col)
    add_cylinder("Traffic_Lens_Y", 0.075, 0.04, (tx - 0.125, ty - 0.98, Z_GROUND + 3.55), (0, math.pi / 2, 0), mat=mats["metal_dark"], col=col)
    add_cylinder("Traffic_Lens_G", 0.075, 0.04, (tx - 0.125, ty - 1.20, Z_GROUND + 3.55), (0, math.pi / 2, 0), mat=mats["metal_dark"], col=col)
    # Signal visors over lenses
    for vy in (-0.76, -0.98, -1.20):
        add_box(f"Traffic_Visor_{vy:.2f}", (0.14, 0.18, 0.02), (tx - 0.18, ty + vy, Z_GROUND + 3.65), mat=mats["metal_dark"], col=col)
    # Pedestrian crossing signal box facing -Y
    add_box("Ped_Signal_Box", (0.20, 0.18, 0.38), (tx + 0.14, ty, Z_GROUND + 2.42), mat=mats["metal_dark"], col=col, bevel=0.015)
    add_cylinder("Ped_Signal_G", 0.052, 0.03, (tx + 0.14, ty - 0.095, Z_GROUND + 2.32), (math.pi / 2, 0, 0), mat=mats["traffic_green"], col=col)

    # 7. Concrete Utility Poles framing outer edges cleanly (ZERO poles blocking Kei-van, storefront, or vending machines!)
    poles = [
        ("Pole_RightCorner", 5.62, -2.02, Z_GROUND, 5.05, 0.0),
        ("Pole_OuterRight",  5.32, -5.68, 0.12,     4.85, 0.0),
        ("Pole_OuterLeft",  -5.64,  1.25, 0.12,     5.05, math.pi / 2),
    ]
    for pname, px, py, pz, ph, rot_arm in poles:
        add_cylinder(pname, 0.105, ph, (px, py, pz + ph * 0.5), radius2=0.072, mat=mats["concrete_pole"], col=col)
        add_box(f"{pname}_ArmTop", (0.07, 1.10, 0.07), (px, py, pz + ph - 0.28), (0, 0, rot_arm), mat=mats["metal_dark"], col=col)
        add_box(f"{pname}_ArmLow", (0.06, 0.86, 0.06), (px, py, pz + ph - 0.78), (0, 0, rot_arm), mat=mats["metal_dark"], col=col)
        for off in (-0.42, 0.0, 0.42):
            ix = px - math.sin(rot_arm) * off
            iy = py + math.cos(rot_arm) * off
            add_cylinder(f"{pname}_Ins_{off:.2f}", 0.032, 0.085, (ix, iy, pz + ph - 0.21), mat=mats["ceramic_white"], col=col)

    # Cylindrical utility transformer on right corner pole
    add_cylinder("Pole_Transformer", 0.19, 0.56, (5.62, -1.72, Z_GROUND + 3.72), mat=mats["metal_pole"], col=col, bevel=0.02)

    # Warm Cobra-Head Streetlamp Arm jutting from Left Outer Utility Pole cleanly above the wet left road!
    add_tube_curve(
        "LeftStreetLamp_Arm",
        [(-5.64, 1.25, 4.45), (-5.15, 1.25, 4.78), (-4.42, 1.25, 4.86)],
        radius=0.032, mat=mats["galv_steel"], col=col,
    )
    add_box("LeftStreetLamp_Head", (0.42, 0.22, 0.09), (-4.32, 1.25, 4.85), (0, 0.08, 0), mat=mats["metal_pole"], col=col, bevel=0.025)
    add_box("LeftStreetLamp_Bulb", (0.30, 0.16, 0.04), (-4.32, 1.25, 4.79), (0, 0.08, 0), mat=mats["highway_lamp"], col=col)

    # Graceful Sagging Wet Power Wires framing edges without crossing the storefront!
    def add_catenary(name, p0, p1, sag=0.35, steps=16, radius=0.011):
        v0, v1 = Vector(p0), Vector(p1)
        pts = []
        for i in range(steps + 1):
            t = i / steps
            p = v0.lerp(v1, t)
            p.z -= sag * 4.0 * t * (1.0 - t)
            pts.append((p.x, p.y, p.z))
        add_tube_curve(name, pts, radius=radius, bevel_res=3, mat=mats["wire_black"], col=col)

    # Right street span (Pole_RightCorner <-> Pole_OuterRight)
    for k, (dz, dy, sag) in enumerate([(-0.22, -0.36, 0.30), (-0.22, 0.36, 0.26), (-0.74, 0.0, 0.38)]):
        add_catenary(f"Wire_RightRoad_{k}", (5.62, -2.02 + dy, Z_GROUND + 5.05 + dz), (5.32, -5.68 + dy * 0.6, 0.12 + 4.85 + dz), sag=sag)
    # Right corner pole -> Store roof bracket
    for k, (dz, sag) in enumerate([(-0.22, 0.24), (-0.74, 0.30)]):
        add_catenary(f"Wire_RightToStore_{k}", (5.62, -2.02, Z_GROUND + 5.05 + dz), (4.35, -0.30, 3.85 + dz * 0.2), sag=sag)
    # Left outer pole -> Viaduct left fascia bracket (frames left edge cleanly!)
    for k, (dz, dx, sag) in enumerate([(-0.22, -0.32, 0.24), (-0.22, 0.32, 0.22), (-0.74, 0.0, 0.28)]):
        add_catenary(f"Wire_LeftToViaduct_{k}", (-5.64 + dx, 1.25, 0.12 + 5.05 + dz), (-5.20 + dx * 0.5, 2.02, 5.75 + dz * 0.3), sag=sag)

    # 8. Street Corner Stainless Bollards protecting the rounded sidewalk corner
    for idx, (bx, by) in enumerate([(-2.00, -1.32), (-1.82, -1.78), (-1.36, -2.00)]):
        add_cylinder(f"Bollard_{idx}", 0.052, 0.68, (bx, by, Z_GROUND + 0.34), mat=mats["galv_steel"], col=col, bevel=0.015)
        add_cylinder(f"Bollard_Band_{idx}", 0.056, 0.08, (bx, by, Z_GROUND + 0.58), mat=mats["curb_yellow"], col=col)

    # 9. Wet Foliage & Mossy Weeds + Subtle Falling Rain Streaks
    build_wet_foliage_and_planters(mats, col)
    build_subtle_rain_streaks(mats, col)

    return col
