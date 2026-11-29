"""Stylized street storytelling props: retro car, road/vintage bike, vending machine, kiosk stall, bus stop, traffic light, poles & catenary wires."""
import math
import random
import bpy
from mathutils import Vector
from env_base import ensure_collection, add_box, add_cylinder, add_uv_panel, add_tube_curve
from building import BLDG_X0, BLDG_Y0, Z_GROUND


def build_retro_car(loc, rot_z, mats, col):
    """Charming stylized retro Japanese compact car (mint lower body + cream roof + luggage rack)."""
    cx, cy, cz = loc
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def tw(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    # Local car faces -Y (front hood at -Y, rear at +Y)
    # Main lower body chassis + front sloped hood
    add_box("Car_Chassis", (1.44, 3.06, 0.56), tw(0, 0.0, 0.55), (0, 0, rot_z), mats["car_mint"], col, bevel=0.11, bevel_segments=3, smooth=True)
    add_box("Car_Hood", (1.28, 0.94, 0.22), tw(0, -0.98, 0.79), (0.07, 0, rot_z), mats["car_mint"], col, bevel=0.06, bevel_segments=3, smooth=True)
    # Chrome side beltline trim along both flanks
    for sx in (-0.725, 0.725):
        add_box(f"Car_Trim_{sx:.2f}", (0.025, 2.72, 0.045), tw(sx, 0.02, 0.60), (0, 0, rot_z), mats["metal_silver"], col, bevel=0.008)

    # Greenhouse: glossy dark-tinted glass core + sculpted cream roof cap + 6 slim A/B/C pillars!
    add_box("Car_Cabin_Glass", (1.18, 1.48, 0.44), tw(0, 0.28, 1.05), (0, 0, rot_z), mats["car_glass"], col, bevel=0.06, bevel_segments=2, smooth=True)
    add_box("Car_Roof_Cap", (1.24, 1.56, 0.12), tw(0, 0.28, 1.31), (0, 0, rot_z), mats["car_cream"], col, bevel=0.055, bevel_segments=3, smooth=True)
    # 6 pillars framing the dark windows
    for px_s in (-0.58, 0.58):
        add_box(f"Car_PillarA_{px_s:.2f}", (0.065, 0.08, 0.48), tw(px_s, -0.44, 1.05), (-0.18, 0, rot_z), mats["car_cream"], col, bevel=0.015)
        add_box(f"Car_PillarB_{px_s:.2f}", (0.065, 0.08, 0.46), tw(px_s, 0.24, 1.05), (0, 0, rot_z), mats["car_cream"], col, bevel=0.015)
        add_box(f"Car_PillarC_{px_s:.2f}", (0.065, 0.11, 0.48), tw(px_s, 0.98, 1.05), (0.16, 0, rot_z), mats["car_cream"], col, bevel=0.015)

    # Roof chrome luggage rack + vintage wooden suitcase!
    add_box("Car_Rack_FrameL", (0.03, 0.96, 0.03), tw(-0.44, 0.30, 1.42), (0, 0, rot_z), mats["metal_silver"], col)
    add_box("Car_Rack_FrameR", (0.03, 0.96, 0.03), tw(0.44, 0.30, 1.42), (0, 0, rot_z), mats["metal_silver"], col)
    for ry in (-0.12, 0.30, 0.72):
        add_box(f"Car_Rack_Bar_{ry:.2f}", (0.90, 0.03, 0.03), tw(0, ry, 1.40), (0, 0, rot_z), mats["metal_silver"], col)
    add_box("Car_Roof_Suitcase", (0.56, 0.40, 0.22), tw(0.06, 0.42, 1.52), (0, 0, rot_z + 0.14), mats["wood_warm"], col, bevel=0.025)
    add_box("Car_Roof_Strap1", (0.04, 0.42, 0.23), tw(-0.08, 0.42, 1.52), (0, 0, rot_z + 0.14), mats["wood_dark"], col)
    add_box("Car_Roof_Strap2", (0.04, 0.42, 0.23), tw(0.20, 0.42, 1.52), (0, 0, rot_z + 0.14), mats["wood_dark"], col)

    # Chrome bumpers, slatted front grille & retro license plate
    add_box("Car_Bumper_F", (1.48, 0.12, 0.11), tw(0, -1.55, 0.34), (0, 0, rot_z), mats["metal_silver"], col, bevel=0.03)
    add_box("Car_Bumper_R", (1.48, 0.12, 0.11), tw(0, 1.55, 0.34), (0, 0, rot_z), mats["metal_silver"], col, bevel=0.03)
    add_box("Car_Grille", (0.64, 0.05, 0.18), tw(0, -1.52, 0.56), (0, 0, rot_z), mats["metal_frame"], col, bevel=0.015)
    for gz in (0.51, 0.56, 0.61):
        add_box(f"Car_GrilleBar_{gz:.2f}", (0.60, 0.02, 0.018), tw(0, -1.545, gz), (0, 0, rot_z), mats["metal_silver"], col)
    add_box("Car_Plate_F", (0.30, 0.02, 0.12), tw(0, -1.56, 0.41), (0, 0, rot_z), mats["ceramic_cream"], col)

    # Round retro headlights & taillights
    for sx in (-0.48, 0.48):
        add_cylinder(f"Car_HL_Rim_{sx:.2f}", 0.115, 0.08, tw(sx, -1.51, 0.66), (math.pi / 2, 0, rot_z), mat=mats["metal_silver"], col=col)
        add_cylinder(f"Car_HL_Bulb_{sx:.2f}", 0.095, 0.06, tw(sx, -1.53, 0.66), (math.pi / 2, 0, rot_z), mat=mats["headlight"], col=col)
        add_cylinder(f"Car_TL_{sx:.2f}", 0.08, 0.06, tw(sx, 1.52, 0.66), (math.pi / 2, 0, rot_z), mat=mats["taillight"], col=col)
        # Side mirrors
        add_box(f"Car_Mirror_{sx:.2f}", (0.12, 0.08, 0.07), tw(sx * 1.54, -0.35, 0.94), (0, 0, rot_z), mats["metal_silver"], col, bevel=0.015)

    # 4 Wheels (tires + cream/chrome vintage hubcaps)
    for wx in (-0.68, 0.68):
        for wy in (-0.94, 0.94):
            add_cylinder(f"Car_Tire_{wx:.1f}_{wy:.1f}", 0.29, 0.19, tw(wx, wy, 0.29), (0, math.pi / 2, rot_z), segments=24, mat=mats["rubber"], col=col, bevel=0.03)
            add_cylinder(f"Car_Rim_{wx:.1f}_{wy:.1f}", 0.17, 0.21, tw(wx, wy, 0.29), (0, math.pi / 2, rot_z), segments=20, mat=mats["car_cream"], col=col)
            add_cylinder(f"Car_Cap_{wx:.1f}_{wy:.1f}", 0.09, 0.225, tw(wx, wy, 0.29), (0, math.pi / 2, rot_z), segments=16, mat=mats["metal_silver"], col=col)


def build_bicycle(loc, rot_z, mats, col):
    """Stylized vintage terracotta bicycle parked outside the bookstore."""
    cx, cy, cz = loc
    lean = 0.10
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def tw(lx, ly, lz):
        # Apply slight side lean around X-axis
        ly_l = ly + lz * math.sin(lean)
        lz_l = lz * math.cos(lean)
        return (cx + lx * ca - ly_l * sa, cy + lx * sa + ly_l * ca, cz + lz_l)

    r_wheel = 0.30
    for name, wx in [("Front", -0.50), ("Rear", 0.50)]:
        # Tire rim (torus-like polygonal loop via tube curve)
        pts = [tw(wx + r_wheel * math.cos(i * math.tau / 24), 0.0, r_wheel + r_wheel * math.sin(i * math.tau / 24)) for i in range(25)]
        add_tube_curve(f"Bike_Tire_{name}", pts, radius=0.024, mat=mats["rubber"], col=col)
        pts_r = [tw(wx + (r_wheel - 0.02) * math.cos(i * math.tau / 24), 0.0, r_wheel + (r_wheel - 0.02) * math.sin(i * math.tau / 24)) for i in range(25)]
        add_tube_curve(f"Bike_Rim_{name}", pts_r, radius=0.012, mat=mats["metal_silver"], col=col)
        # Hub & 6 spokes
        add_cylinder(f"Bike_Hub_{name}", 0.025, 0.08, tw(wx, 0, r_wheel), (math.pi / 2, 0, rot_z), mat=mats["metal_silver"], col=col)
        for s in range(6):
            a = s * math.pi / 6
            p0 = tw(wx - (r_wheel - 0.02) * math.cos(a), 0, r_wheel - (r_wheel - 0.02) * math.sin(a))
            p1 = tw(wx + (r_wheel - 0.02) * math.cos(a), 0, r_wheel + (r_wheel - 0.02) * math.sin(a))
            add_tube_curve(f"Bike_Spoke_{name}_{s}", [p0, p1], radius=0.004, bevel_res=2, mat=mats["metal_silver"], col=col)

    # Diamond frame tubes
    bb = tw(0.06, 0, 0.28)
    seat = tw(0.18, 0, 0.72)
    head_t = tw(-0.34, 0, 0.72)
    head_b = tw(-0.38, 0, 0.56)
    rear_hub = tw(0.50, 0, r_wheel)
    front_hub = tw(-0.50, 0, r_wheel)
    for idx, seg in enumerate([(bb, seat), (seat, head_t), (head_t, head_b), (head_b, bb), (bb, rear_hub), (seat, rear_hub), (head_b, front_hub)]):
        add_tube_curve(f"Bike_Tube_{idx}", list(seg), radius=0.016, mat=mats["bike_red"], col=col)
    # Handlebars & brown leather saddle
    add_tube_curve(
        "Bike_Handlebar",
        [tw(-0.32, -0.22, 0.84), tw(-0.36, -0.10, 0.82), tw(-0.36, 0.0, 0.82), tw(-0.36, 0.10, 0.82), tw(-0.32, 0.22, 0.84)],
        radius=0.013, mat=mats["metal_silver"], col=col,
    )
    add_tube_curve("Bike_Stem", [head_t, tw(-0.36, 0.0, 0.82)], radius=0.013, mat=mats["metal_silver"], col=col)
    add_box("Bike_Saddle", (0.22, 0.11, 0.045), tw(0.20, 0, 0.78), (0, 0, rot_z), mats["wood_dark"], col, bevel=0.015)
    # Front wicker/wire basket with books
    add_box("Bike_Basket", (0.22, 0.28, 0.18), tw(-0.52, 0, 0.68), (0, 0, rot_z), mats["wood_light"], col, bevel=0.012)
    add_box("Bike_Basket_Book", (0.14, 0.20, 0.06), tw(-0.52, 0, 0.78), (0.12, 0, rot_z + 0.2), mats["book_teal"], col)


def build_kiosk_stall(loc, mats, col):
    """Charming outdoor wooden second-hand book & flower stall on the far-left plaza."""
    cx, cy, cz = loc
    # Counter box & shelves
    add_box("Kiosk_Counter", (0.86, 1.56, 0.86), (cx, cy, cz + 0.43), mat=mats["wood_warm"], col=col, bevel=0.015)
    add_box("Kiosk_Top", (0.98, 1.68, 0.06), (cx, cy, cz + 0.89), mat=mats["wood_dark"], col=col, bevel=0.01)
    # 4 corner posts supporting sloped roof
    for dx, h in [(-0.40, 2.05), (0.40, 2.28)]:
        for dy in (-0.72, 0.72):
            add_box(f"Kiosk_Post_{dx:.1f}_{dy:.1f}", (0.07, 0.07, h), (cx + dx, cy + dy, cz + h * 0.5), mat=mats["wood_dark"], col=col)
    # Sloped canopy roof
    add_box("Kiosk_Roof", (1.22, 1.88, 0.08), (cx, cy, cz + 2.18), (0, -0.22, 0), mat=mats["metal_green"], col=col, bevel=0.012)
    # Wooden sign board facing -X
    add_box("Kiosk_Sign_Back", (0.06, 1.48, 0.36), (cx - 0.45, cy, cz + 1.88), mat=mats["wood_dark"], col=col)
    add_uv_panel("Kiosk_Sign_Face", 1.42, 0.32, (cx - 0.486, cy, cz + 1.88), (0, 0, -math.pi / 2), mats["stall_sign"], col)
    # Book stacks & terracotta flower pots on counter
    rng = random.Random(77)
    book_mats = [mats[k] for k in ("book_red", "book_teal", "book_ochre", "book_navy", "book_cream", "book_sage")]
    for stack_y in (cy - 0.52, cy - 0.22, cy + 0.08):
        z_cur = cz + 0.92
        for k in range(rng.randint(3, 5)):
            bh = 0.042
            add_box(f"Kiosk_Book_{stack_y:.2f}_{k}", (0.24, 0.18, bh), (cx - 0.10 + rng.uniform(-0.04, 0.04), stack_y, z_cur + bh * 0.5), (0, 0, rng.uniform(-0.2, 0.2)), rng.choice(book_mats), col)
            z_cur += bh
    # Terracotta flower buckets on right half of stall
    for fy in (cy + 0.42, cy + 0.62):
        add_cylinder(f"Kiosk_Pot_{fy:.2f}", 0.11, 0.22, (cx - 0.08, fy, cz + 1.03), radius2=0.14, mat=mats["terracotta"], col=col)
        add_cylinder(f"Kiosk_Flw_{fy:.2f}", 0.15, 0.14, (cx - 0.08, fy, cz + 1.18), radius2=0.10, mat=mats["flower_coral"] if fy < cy + 0.5 else mats["flower_cream"], col=col)


def build_vending_machine(loc, rot_z, mats, col):
    """Retro glowing Japanese drink vending machine."""
    cx, cy, cz = loc
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def tw(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    # Local front faces -Y
    add_box("Vending_Body", (0.98, 0.64, 1.82), tw(0, 0, 0.93), (0, 0, rot_z), mats["car_cream"], col, bevel=0.025)
    add_box("Vending_Plinth", (0.94, 0.60, 0.08), tw(0, 0, 0.04), (0, 0, rot_z), mats["metal_frame"], col)
    add_uv_panel("Vending_FrontPanel", 0.90, 1.66, tw(0, -0.326, 0.94), (0, 0, rot_z), mats["vending_front"], col)
    # Small canopy rim above vending machine
    add_box("Vending_TopTrim", (1.02, 0.68, 0.06), tw(0, -0.02, 1.85), (0, 0, rot_z), mats["metal_green"], col, bevel=0.01)


def build_bus_stop(loc, mats, col):
    """Stylized Japanese corner bus stop shelter + wooden slatted bench + round bus stop sign."""
    cx, cy, cz = loc
    # Shelter posts (dark green iron)
    for dx in (-1.05, 1.05):
        add_cylinder(f"Bus_PostB_{dx:.1f}", 0.04, 2.28, (cx + dx, cy + 0.36, cz + 1.14), mat=mats["metal_green"], col=col)
        add_cylinder(f"Bus_PostF_{dx:.1f}", 0.032, 2.15, (cx + dx, cy - 0.30, cz + 1.075), mat=mats["metal_green"], col=col)
        add_tube_curve(f"Bus_TopArm_{dx:.1f}", [(cx + dx, cy + 0.42, cz + 2.24), (cx + dx, cy - 0.48, cz + 2.12)], radius=0.032, mat=mats["metal_green"], col=col)
    # Sloped glass & metal roof
    add_box("Bus_Roof_Frame", (2.35, 1.06, 0.06), (cx, cy - 0.02, cz + 2.20), (-0.11, 0, 0), mat=mats["metal_green"], col=col, bevel=0.012)
    add_box("Bus_Roof_Glass", (2.15, 0.88, 0.03), (cx, cy - 0.02, cz + 2.22), (-0.11, 0, 0), mat=mats["glass_bus"], col=col)
    # Back windbreak glass panel
    add_box("Bus_Back_Glass", (2.06, 0.03, 1.68), (cx, cy + 0.36, cz + 1.18), mat=mats["glass_bus"], col=col)
    add_box("Bus_Back_RailB", (2.12, 0.05, 0.05), (cx, cy + 0.36, cz + 0.34), mat=mats["metal_green"], col=col)
    add_box("Bus_Back_RailT", (2.12, 0.05, 0.05), (cx, cy + 0.36, cz + 2.02), mat=mats["metal_green"], col=col)

    # Slatted wooden bench inside shelter
    for i in range(4):
        add_box(f"Bus_Seat_{i}", (1.58, 0.08, 0.035), (cx, cy - 0.08 + i * 0.095, cz + 0.44), mat=mats["wood_warm"], col=col, bevel=0.005)
    for i in range(3):
        add_box(f"Bus_BackSlat_{i}", (1.58, 0.035, 0.085), (cx, cy + 0.25, cz + 0.58 + i * 0.11), (-0.14, 0, 0), mat=mats["wood_warm"], col=col, bevel=0.005)
    for lx in (-0.64, 0.64):
        add_box(f"Bus_BenchLegF_{lx:.2f}", (0.05, 0.05, 0.44), (cx + lx, cy - 0.06, cz + 0.22), mat=mats["metal_frame"], col=col)
        add_box(f"Bus_BenchLegB_{lx:.2f}", (0.05, 0.05, 0.86), (cx + lx, cy + 0.22, cz + 0.43), mat=mats["metal_frame"], col=col)

    # Classic round lollipop Bus Stop Signpost beside shelter
    sx, sy = cx - 1.38, cy - 0.36
    add_cylinder("BusSign_Base", 0.18, 0.12, (sx, sy, cz + 0.06), mat=mats["concrete_trim"], col=col, bevel=0.02)
    add_cylinder("BusSign_Pole", 0.028, 2.05, (sx, sy, cz + 1.05), mat=mats["metal_silver"], col=col)
    add_cylinder("BusSign_Disc", 0.24, 0.03, (sx, sy, cz + 2.02), (math.pi / 2, 0, 0), segments=28, mat=mats["metal_green"], col=col)
    add_uv_panel("BusSign_Face", 0.44, 0.44, (sx, sy - 0.018, cz + 2.02), (0, 0, 0), mats["bus_stop_sign"], col)
    # Timetable box on pole
    add_box("BusSign_Schedule", (0.22, 0.04, 0.34), (sx, sy - 0.03, cz + 1.28), mat=mats["ceramic_cream"], col=col, bevel=0.006)


def build_street_infrastructure_and_props(mats):
    col = ensure_collection("04_Street_Props")

    # 1. Retro Mint-Cream Car parked neatly along Road A (bottom-left street)
    build_retro_car((-3.65, 1.65, 0.0), 0.0, mats, col)

    # 2. Wooden Book & Flower Kiosk Stall on far-left sidewalk
    build_kiosk_stall((-1.42, 4.05, Z_GROUND), mats, col)

    # 3. Vintage Terracotta Bicycle parked outside bookstore storefront
    build_bicycle((-1.48, 0.15, Z_GROUND), 0.42, mats, col)

    # 4. Warm-Lit Vending Machine tucked near front-right corner of storefront
    build_vending_machine((-0.96, -0.78, Z_GROUND), -math.pi / 2, mats, col)

    # 5. Cafe A-Frame Menu Chalkboard near entrance (clean joined V-apex!)
    m_rot = -math.pi / 2 - 0.22
    mcx, mcy = -1.52, 2.22
    mca, msa = math.cos(m_rot), math.sin(m_rot)
    def mtw(lx, ly, lz):
        return (mcx + lx * mca - ly * msa, mcy + lx * msa + ly * mca, Z_GROUND + lz)
    add_box("Menu_Board_Front", (0.54, 0.035, 0.78), mtw(0, -0.09, 0.38), (0.20, 0, m_rot), mats["wood_warm"], col, bevel=0.008)
    add_box("Menu_Board_Back", (0.54, 0.035, 0.78), mtw(0, 0.09, 0.38), (-0.20, 0, m_rot), mats["wood_warm"], col, bevel=0.008)
    add_uv_panel("Menu_Board_Face", 0.46, 0.68, mtw(0, -0.112, 0.38), (0.20, 0, m_rot), mats["menu_chalkboard"], col)

    # 6. Outdoor wooden book crate & terracotta potted plants flanking entrance
    add_box("Outdoor_BookCrate", (0.48, 0.72, 0.42), (-0.88, 3.05, Z_GROUND + 0.21), mat=mats["wood_warm"], col=col, bevel=0.01)
    for k, bm_k in enumerate(("book_ochre", "book_teal", "book_red", "book_cream", "book_navy")):
        add_box(f"Crate_Book_{k}", (0.20, 0.06, 0.26), (-0.88, 2.80 + k * 0.12, Z_GROUND + 0.46), (0.18, 0, 0), mats[bm_k], col)
    for px, py in [(-0.92, 0.82), (-0.92, 2.38), (0.85, -0.72)]:
        add_cylinder(f"Door_Pot_{px:.1f}_{py:.1f}", 0.16, 0.30, (px, py, Z_GROUND + 0.15), radius2=0.20, mat=mats["terracotta"], col=col, bevel=0.01)

    # 7. Bus Stop Shelter + Bench + Round Sign on front-right sidewalk
    build_bus_stop((2.28, -1.52, Z_GROUND), mats, col)

    # 8. Street Corner Traffic Light Pole (cleanly on sidewalk tiles between bus stop and planter!)
    tx, ty = 3.55, -2.14
    add_cylinder("Traffic_Base", 0.13, 0.22, (tx, ty, Z_GROUND + 0.11), mat=mats["metal_frame"], col=col, bevel=0.02)
    add_cylinder("Traffic_Pole", 0.056, 3.85, (tx, ty, Z_GROUND + 1.94), mat=mats["metal_frame"], col=col)
    add_tube_curve("Traffic_Arm", [(tx, ty, Z_GROUND + 3.68), (tx, ty - 1.25, Z_GROUND + 3.68)], radius=0.038, mat=mats["metal_frame"], col=col)
    add_box("Traffic_Head", (0.24, 0.74, 0.25), (tx, ty - 0.86, Z_GROUND + 3.56), mat=mats["metal_frame"], col=col, bevel=0.02)
    add_cylinder("Traffic_Lens_R", 0.072, 0.04, (tx - 0.12, ty - 0.65, Z_GROUND + 3.56), (0, math.pi / 2, 0), mat=mats["traffic_red"], col=col)
    add_cylinder("Traffic_Lens_Y", 0.072, 0.04, (tx - 0.12, ty - 0.86, Z_GROUND + 3.56), (0, math.pi / 2, 0), mat=mats["wire_dark"], col=col)
    add_cylinder("Traffic_Lens_G", 0.072, 0.04, (tx - 0.12, ty - 1.07, Z_GROUND + 3.56), (0, math.pi / 2, 0), mat=mats["traffic_green"], col=col)
    add_box("Ped_Signal_Box", (0.18, 0.16, 0.34), (tx + 0.13, ty, Z_GROUND + 2.42), mat=mats["metal_frame"], col=col, bevel=0.015)
    add_cylinder("Ped_Signal_G", 0.046, 0.03, (tx + 0.13, ty - 0.08, Z_GROUND + 2.33), (math.pi / 2, 0, 0), mat=mats["traffic_green"], col=col)

    # 9. Japanese Concrete Utility Poles framing LEFT & RIGHT edges (no pole blocking center storefront!)
    pole_coords = [
        (5.42, -1.96, 5.45),   # Right-front corner utility pole
        (4.55, -5.65, 5.20),   # Outer right road verge pole (right of crosswalk!)
        (-1.98, 5.38, 5.40),   # Far-left sidewalk utility pole behind kiosk
    ]
    for idx, (px, py, ph) in enumerate(pole_coords):
        add_cylinder(f"UtilPole_{idx}", 0.10, ph, (px, py, Z_GROUND + ph * 0.5), radius2=0.07, mat=mats["concrete_trim"], col=col)
        rot_arm = 0.0 if idx < 2 else math.pi / 2
        add_box(f"UtilArm_Top_{idx}", (0.07, 1.12, 0.07), (px, py, Z_GROUND + ph - 0.30), (0, 0, rot_arm), mat=mats["metal_frame"], col=col)
        add_box(f"UtilArm_Low_{idx}", (0.06, 0.90, 0.06), (px, py, Z_GROUND + ph - 0.82), (0, 0, rot_arm), mat=mats["metal_frame"], col=col)
        for off in (-0.42, 0.0, 0.42):
            ix = px - math.sin(rot_arm) * off
            iy = py + math.cos(rot_arm) * off
            add_cylinder(f"Insul_{idx}_{off:.2f}", 0.032, 0.085, (ix, iy, Z_GROUND + ph - 0.23), mat=mats["ceramic_cream"], col=col)
    # Pole-mounted transformer cylinder on right utility pole
    add_cylinder("Pole_Transformer", 0.19, 0.56, (5.42, -1.68, Z_GROUND + 3.85), mat=mats["concrete_wall"], col=col, bevel=0.02)

    # Charming vintage cast-iron street lamp on the left curb (clear of awning & kiosk, warmly lighting car & plaza!)
    lx_p, ly_p = -2.12, 2.35
    add_cylinder("LampPost_Base", 0.11, 0.35, (lx_p, ly_p, Z_GROUND + 0.175), radius2=0.06, mat=mats["metal_green"], col=col)
    add_cylinder("LampPost_Shaft", 0.036, 2.85, (lx_p, ly_p, Z_GROUND + 1.68), radius2=0.028, mat=mats["metal_green"], col=col)
    add_tube_curve("LampPost_Hook", [(lx_p, ly_p, Z_GROUND + 3.05), (lx_p - 0.22, ly_p, Z_GROUND + 3.24), (lx_p - 0.42, ly_p, Z_GROUND + 3.10)], radius=0.022, mat=mats["metal_green"], col=col)
    add_cylinder("LampPost_Shade", 0.15, 0.10, (lx_p - 0.42, ly_p, Z_GROUND + 3.04), radius2=0.04, mat=mats["metal_green"], col=col)
    add_cylinder("LampPost_Bulb", 0.08, 0.11, (lx_p - 0.42, ly_p, Z_GROUND + 2.95), mat=mats["warm_lamp"], col=col)

    # Graceful Catenary Power Lines sweeping around the right & left corners without obscuring storefront!
    wire_curves = []

    def add_catenary(name, p0, p1, sag=0.42, steps=16, radius=0.012):
        v0, v1 = Vector(p0), Vector(p1)
        pts = []
        for i in range(steps + 1):
            t = i / steps
            p = v0.lerp(v1, t)
            p.z -= sag * 4.0 * t * (1.0 - t)
            pts.append((p.x, p.y, p.z))
        add_tube_curve(name, pts, radius=radius, bevel_res=3, mat=mats["wire_dark"], col=col)
        wire_curves.append(pts)

    # Span 1: Right sidewalk pole <-> Right outer-road pole (frames the right street edge!)
    for k, (dz, dy, sag) in enumerate([(-0.24, -0.35, 0.32), (-0.24, 0.35, 0.28), (-0.78, 0.0, 0.42)]):
        add_catenary(f"Wire_RightRoad_{k}", (5.42, -1.96 + dy, Z_GROUND + 5.45 + dz), (4.55, -5.65 + dy * 0.6, Z_GROUND + 5.20 + dz), sag=sag)
    # Span 2: Right sidewalk pole -> Building right roof bracket
    for k, (dz, sag) in enumerate([(-0.24, 0.26), (-0.78, 0.32)]):
        add_catenary(f"Wire_ToBldgR_{k}", (5.42, -1.96, Z_GROUND + 5.45 + dz), (4.38, -0.35, 5.75 + dz * 0.4), sag=sag)
    # Span 3: Far-left pole -> Building left roof bracket
    for k, (dz, sag) in enumerate([(-0.24, 0.26), (-0.78, 0.32)]):
        add_catenary(f"Wire_ToBldgL_{k}", (-1.98, 5.38, Z_GROUND + 5.40 + dz), (-0.56, 4.28, 5.75 + dz * 0.4), sag=sag)
    # Delicate diagonal vine-draped overhead cable from Right pole to Traffic light / right eaves
    add_catenary("Wire_StreetDiag", (5.42, -1.96, Z_GROUND + 4.65), (3.68, -2.14, Z_GROUND + 3.85), sag=0.18, radius=0.010)

    # 10. Small street bollards along the rounded sidewalk corner
    for idx, (bx, by) in enumerate([(-2.08, -1.35), (-1.88, -1.78), (-1.45, -2.06)]):
        add_cylinder(f"Bollard_{idx}", 0.055, 0.68, (bx, by, Z_GROUND + 0.34), mat=mats["metal_green"], col=col, bevel=0.015)
        add_cylinder(f"Bollard_Cap_{idx}", 0.058, 0.04, (bx, by, Z_GROUND + 0.67), mat=mats["brass"], col=col)

    return col, wire_curves
