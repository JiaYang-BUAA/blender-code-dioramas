"""Hero Enoden-style emerald-and-cream retro tram (with interior, bogies & pantograph) + unmanned wooden Sakura Hill station."""
import math
import bpy
import bmesh
from env_railway import (
    ensure_collection, add_box, add_cylinder, add_uv_panel, add_tube_curve,
    TRACK_Y, RAIL_GAUGE, Z_SIDEWALK, Z_RAIL_TOP,
)


def build_retro_tram(mats, col, cx=2.45):
    """Iconic Enoden-style single-car retro electric tram entering the sakura level crossing (facing -X)."""
    cy = TRACK_Y
    z_rail = Z_RAIL_TOP
    car_len = 6.20
    car_w = 2.02
    z_floor = z_rail + 0.72  # 0.98m above Z=0

    # ============================================================
    # 1. DUAL STEEL BOGIES & FLANGED WHEELS SITTING FLUSH ON RAILS
    # ============================================================
    for b_idx, bx in enumerate((cx - 1.85, cx + 1.85)):
        # Bogie side frames & bolster
        for sy in (-0.64, 0.64):
            add_box(f"Tram_BogieSide_{b_idx}_{sy:.1f}", (1.36, 0.08, 0.24), (bx, cy + sy, z_rail + 0.34), mat=mats["metal_dark"], col=col, bevel=0.012)
            # Coil springs
            for sx in (-0.24, 0.24):
                add_cylinder(f"Tram_Spring_{b_idx}_{sy:.1f}_{sx:.1f}", 0.075, 0.22, (bx + sx, cy + sy, z_rail + 0.42), segments=14, mat=mats["metal_silver"], col=col)
        add_box(f"Tram_Bolster_{b_idx}", (0.42, 1.38, 0.20), (bx, cy, z_rail + 0.48), mat=mats["metal_dark"], col=col)
        # 2 Wheelsets per bogie (flanged wheels touching Z = z_rail!)
        for ax in (-0.46, 0.46):
            add_cylinder(f"Tram_Axle_{b_idx}_{ax:.2f}", 0.055, 1.32, (bx + ax, cy, z_rail + 0.27), (math.pi / 2, 0, 0), mat=mats["metal_dark"], col=col)
            for wy in (-RAIL_GAUGE * 0.5, RAIL_GAUGE * 0.5):
                add_cylinder(f"Tram_Wheel_{b_idx}_{ax:.2f}_{wy:.2f}", 0.27, 0.09, (bx + ax, cy + wy, z_rail + 0.27), (math.pi / 2, 0, 0), segments=22, mat=mats["rail_steel"], col=col, bevel=0.01)
                add_cylinder(f"Tram_Flange_{b_idx}_{ax:.2f}_{wy:.2f}", 0.31, 0.025, (bx + ax, cy + wy * 0.90, z_rail + 0.27), (math.pi / 2, 0, 0), segments=22, mat=mats["metal_dark"], col=col)

    # Underframe skirt, equipment boxes & front/rear couplers
    add_box("Tram_Underframe", (car_len - 0.16, car_w - 0.18, 0.22), (cx, cy, z_floor - 0.08), mat=mats["metal_dark"], col=col, bevel=0.015)
    add_box("Tram_EquipBox_L", (1.20, 0.48, 0.34), (cx - 0.15, cy - 0.62, z_floor - 0.30), mat=mats["metal_dark"], col=col, bevel=0.015)
    add_box("Tram_EquipBox_R", (0.95, 0.48, 0.34), (cx + 0.20, cy + 0.62, z_floor - 0.30), mat=mats["metal_dark"], col=col, bevel=0.015)
    # Front/rear couplers & pilot skirt
    for sgn in (-1, 1):
        add_box(f"Tram_Cowcatcher_{sgn}", (0.18, 1.56, 0.24), (cx + sgn * (car_len * 0.5 - 0.02), cy, z_floor - 0.28), mat=mats["metal_dark"], col=col, bevel=0.015)
        add_box(f"Tram_Coupler_{sgn}", (0.36, 0.22, 0.14), (cx + sgn * (car_len * 0.5 + 0.14), cy, z_floor - 0.18), mat=mats["metal_silver"], col=col, bevel=0.01)

    # ============================================================
    # 2. ICONIC TWO-TONE EMERALD & BUTTER-CREAM CARRIAGE BODY
    # ============================================================
    # Lower Emerald Skirt Body (Z = z_floor .. z_floor + 0.98) — hollow open top so interior shines!
    h_low = 0.96
    z_waist = z_floor + h_low  # 1.94m
    # Left (-Y) & Right (+Y) lower emerald walls
    for sy in (-car_w * 0.5 + 0.06, car_w * 0.5 - 0.06):
        add_box(f"Tram_SideLow_{sy:.2f}", (car_len - 0.10, 0.11, h_low), (cx, cy + sy, z_floor + h_low * 0.5), mat=mats["tram_emerald"], col=col, bevel=0.015)
        # Golden accent pinstripe along the waist!
        add_box(f"Tram_GoldStripe_{sy:.2f}", (car_len - 0.06, 0.13, 0.065), (cx, cy + sy, z_waist - 0.02), mat=mats["tram_gold_stripe"], col=col, bevel=0.008)
    # Front (-X) & Rear (+X) lower emerald bulkheads
    for sgn in (-1, 1):
        ex = cx + sgn * (car_len * 0.5 - 0.06)
        add_box(f"Tram_EndLow_{sgn}", (0.12, car_w - 0.08, h_low), (ex, cy, z_floor + h_low * 0.5), mat=mats["tram_emerald"], col=col, bevel=0.02)
        add_box(f"Tram_EndGold_{sgn}", (0.14, car_w - 0.04, 0.065), (ex, cy, z_waist - 0.02), mat=mats["tram_gold_stripe"], col=col, bevel=0.008)

    # Upper Cream Window Band (Z = z_waist .. z_waist + 1.05) — built as sculpted pillars + header + clear glass!
    h_win = 1.02
    z_eave = z_waist + h_win  # 2.96m
    # Upper cream fascia header strip wrapping all 4 sides above windows
    for sy in (-car_w * 0.5 + 0.06, car_w * 0.5 - 0.06):
        add_box(f"Tram_HeaderSide_{sy:.2f}", (car_len - 0.08, 0.11, 0.24), (cx, cy + sy, z_eave - 0.10), mat=mats["tram_cream"], col=col, bevel=0.015)
        # Thin emerald upper hairline trim
        add_box(f"Tram_TopTrim_{sy:.2f}", (car_len - 0.06, 0.125, 0.045), (cx, cy + sy, z_eave + 0.01), mat=mats["tram_emerald"], col=col)
    for sgn in (-1, 1):
        ex = cx + sgn * (car_len * 0.5 - 0.06)
        add_box(f"Tram_HeaderEnd_{sgn}", (0.12, car_w - 0.08, 0.28), (ex, cy, z_eave - 0.12), mat=mats["tram_cream"], col=col, bevel=0.02)

    # Cream window pillars along both flanks + sliding double-door frames
    pillar_xs = [-3.04, -2.28, -1.45, -0.58, 0.58, 1.45, 2.28, 3.04]
    for sy in (-car_w * 0.5 + 0.06, car_w * 0.5 - 0.06):
        for p_idx, dx in enumerate(pillar_xs):
            pw = 0.16 if p_idx in (0, len(pillar_xs) - 1) else 0.11
            add_box(f"Tram_Pillar_{sy:.2f}_{p_idx}", (pw, 0.11, h_win - 0.16), (cx + dx, cy + sy, z_waist + (h_win - 0.16) * 0.5), mat=mats["tram_cream"], col=col, bevel=0.012)
        # Clear window glass sheets spanning inside the side pillars
        add_box(f"Tram_SideGlass_{sy:.2f}", (car_len - 0.24, 0.025, h_win - 0.18), (cx, cy + sy * 0.97, z_waist + (h_win - 0.18) * 0.5), mat=mats["glass_tram"], col=col)
        # Two recessed double-sliding doors (center-left & center-right bays) with silver vertical seam
        for dx_d in (-1.86, 1.86):
            add_box(f"Tram_DoorSeam_{sy:.2f}_{dx_d:.1f}", (0.025, 0.12, h_low + h_win - 0.22), (cx + dx_d, cy + sy, z_floor + (h_low + h_win - 0.22) * 0.5), mat=mats["metal_silver"], col=col)

    # Front (-X) & Rear (+X) 3-pane retro windshields + cream mullions!
    for sgn in (-1, 1):
        ex = cx + sgn * (car_len * 0.5 - 0.06)
        for dy in (-0.94, -0.34, 0.34, 0.94):
            add_box(f"Tram_EndMullion_{sgn}_{dy:.2f}", (0.11, 0.10, h_win - 0.18), (ex, cy + dy, z_waist + (h_win - 0.18) * 0.5), mat=mats["tram_cream"], col=col, bevel=0.012)
        add_box(f"Tram_EndGlass_{sgn}", (0.025, car_w - 0.24, h_win - 0.20), (ex - sgn * 0.02, cy, z_waist + (h_win - 0.20) * 0.5), mat=mats["glass_tram"], col=col)

    # Front (-X) Hero Face Details: Illuminated destination rollsign, classic center chrome headlight, wiper blades, tail markers!
    fx = cx - car_len * 0.5
    # Illuminated Headsign above front windshield (facing -X -> rot_z = -pi/2)
    add_box("Tram_Headsign_Box", (0.12, 0.98, 0.26), (fx - 0.02, cy, z_eave + 0.02), mat=mats["metal_dark"], col=col, bevel=0.015)
    add_uv_panel("Tram_Headsign_Face", 0.90, 0.21, (fx - 0.086, cy, z_eave + 0.02), (0, 0, -math.pi / 2), mats["tram_headsign"], col)
    # Iconic single round retro Enoden chrome cyclops headlight above brow + twin lower amber/red marker lights!
    add_cylinder("Tram_Headlight_Housing", 0.15, 0.22, (fx - 0.04, cy, z_eave + 0.28), (0, math.pi / 2, 0), mat=mats["tram_emerald"], col=col, bevel=0.02)
    add_cylinder("Tram_Headlight_Rim", 0.155, 0.05, (fx - 0.14, cy, z_eave + 0.28), (0, math.pi / 2, 0), mat=mats["metal_silver"], col=col)
    add_cylinder("Tram_Headlight_Lens", 0.125, 0.03, (fx - 0.16, cy, z_eave + 0.28), (0, math.pi / 2, 0), mat=mats["tram_headlight"], col=col)
    for dy in (-0.68, 0.68):
        add_cylinder(f"Tram_FrontMarker_{dy:.2f}", 0.062, 0.05, (fx - 0.04, cy + dy, z_floor + 0.42), (0, math.pi / 2, 0), mat=mats["tram_headlight"], col=col)
        add_cylinder(f"Tram_RearTail_{dy:.2f}", 0.065, 0.05, (cx + car_len * 0.5 + 0.04, cy + dy, z_floor + 0.42), (0, math.pi / 2, 0), mat=mats["car_brake"], col=col)
        # Windshield wipers
        add_box(f"Tram_Wiper_{dy:.2f}", (0.02, 0.02, 0.34), (fx - 0.04, cy + dy * 0.82, z_waist + 0.22), (0.35, 0, 0), mat=mats["metal_dark"], col=col)

    # ============================================================
    # 3. WARM COZY VISIBLE TRAM INTERIOR (FLOOR, BENCH SEATS, HAND STRAPS, LIGHTS)
    # ============================================================
    add_box("Tram_WoodFloor", (car_len - 0.26, car_w - 0.24, 0.05), (cx, cy, z_floor + 0.03), mat=mats["wood_light"], col=col)
    # Longitudinal emerald velvet bench seats along both interior walls
    for sy in (-0.68, 0.68):
        add_box(f"Tram_BenchSeat_{sy:.2f}", (4.20, 0.42, 0.12), (cx, cy + sy, z_floor + 0.44), mat=mats["tram_seat"], col=col, bevel=0.03)
        add_box(f"Tram_BenchBack_{sy:.2f}", (4.20, 0.10, 0.42), (cx, cy + sy * 1.18, z_floor + 0.68), mat=mats["tram_seat"], col=col, bevel=0.025)
        # Overhead grab rails + hanging cream hand straps (visible right through clear windows!)
        add_tube_curve(f"Tram_GrabRail_{sy:.2f}", [(cx - 2.1, cy + sy * 0.65, z_eave - 0.18), (cx + 2.1, cy + sy * 0.65, z_eave - 0.18)], radius=0.014, mat=mats["metal_silver"], col=col)
        for k in range(7):
            hx = cx - 1.80 + k * 0.60
            add_cylinder(f"Tram_Strap_{sy:.2f}_{k}", 0.045, 0.015, (hx, cy + sy * 0.65, z_eave - 0.34), (math.pi / 2, 0, 0), segments=12, mat=mats["ceramic_white"], col=col)
    # Driver cab console at front (-X)
    add_box("Tram_CabDesk", (0.42, 1.25, 0.85), (cx - 2.65, cy, z_floor + 0.44), mat=mats["metal_dark"], col=col, bevel=0.015)
    # Warm interior ceiling strip lamps
    for lx in (cx - 1.65, cx, cx + 1.65):
        add_box(f"Tram_CeilLamp_{lx:.1f}", (0.85, 0.20, 0.04), (lx, cy, z_eave + 0.06), mat=mats["lamp_warm"], col=col)

    # ============================================================
    # 4. CURVED ROOF, AC PODS & ARTICULATED DIAMOND PANTOGRAPH (TOUCHES WIRE AT Z=4.58!)
    # ============================================================
    # Smooth arched roof shell built cleanly with bmesh
    bm_rf = bmesh.new()
    segs_arc = 14
    x0, x1 = cx - car_len * 0.5 - 0.04, cx + car_len * 0.5 + 0.04
    ring0, ring1 = [], []
    for i in range(segs_arc + 1):
        t = i / segs_arc
        ang = math.pi * t
        py = cy - math.cos(ang) * (car_w * 0.5 + 0.02)
        pz = z_eave + math.sin(ang) * 0.34
        ring0.append(bm_rf.verts.new((x0, py, pz)))
        ring1.append(bm_rf.verts.new((x1, py, pz)))
    for i in range(segs_arc):
        bm_rf.faces.new((ring0[i], ring1[i], ring1[i + 1], ring0[i + 1]))
    bm_rf.faces.new(list(reversed(ring0)))
    bm_rf.faces.new(ring1)
    bmesh.ops.recalc_face_normals(bm_rf, faces=bm_rf.faces)
    me_rf = bpy.data.meshes.new("Tram_ArchedRoof")
    bm_rf.to_mesh(me_rf)
    bm_rf.free()
    me_rf.polygons.foreach_set("use_smooth", [True] * len(me_rf.polygons))
    ob_rf = bpy.data.objects.new("Tram_ArchedRoof", me_rf)
    ob_rf.data.materials.append(mats["tram_roof"])
    col.objects.link(ob_rf)

    # Roof AC units & ventilators
    for ax in (cx - 1.35, cx + 1.45):
        add_box(f"Tram_AC_{ax:.1f}", (1.15, 1.12, 0.24), (ax, cy, z_eave + 0.42), mat=mats["ceramic_white"], col=col, bevel=0.04)
        add_box(f"Tram_AC_Grille_{ax:.1f}", (0.76, 0.82, 0.03), (ax, cy, z_eave + 0.54), mat=mats["metal_dark"], col=col)

    # Iconic Sculpted Diamond Pantograph (`受电弓`) rising from roof (Z=3.30) precisely to overhead contact wire (Z=4.58)!
    px = cx + 0.05
    z_p0 = z_eave + 0.36   # 3.32
    z_pm = 3.96
    z_p1 = 4.56            # touches wire at 4.58!
    add_box("Panto_Base", (0.78, 0.86, 0.08), (px, cy, z_p0), mat=mats["metal_dark"], col=col, bevel=0.01)
    for dy in (-0.34, 0.34):
        # Lower arms fanning out then upper arms converging to contact shoe
        add_tube_curve(f"Panto_L_{dy:.2f}", [(px - 0.22, cy + dy, z_p0 + 0.04), (px - 0.68, cy + dy, z_pm), (px - 0.10, cy + dy, z_p1 - 0.04)], radius=0.018, mat=mats["metal_silver"], col=col)
        add_tube_curve(f"Panto_R_{dy:.2f}", [(px + 0.22, cy + dy, z_p0 + 0.04), (px + 0.68, cy + dy, z_pm), (px + 0.10, cy + dy, z_p1 - 0.04)], radius=0.018, mat=mats["metal_silver"], col=col)
    # Crossbars & copper/steel collector contact shoe touching contact wire!
    add_tube_curve("Panto_MidBarL", [(px - 0.68, cy - 0.36, z_pm), (px - 0.68, cy + 0.36, z_pm)], radius=0.015, mat=mats["metal_silver"], col=col)
    add_tube_curve("Panto_MidBarR", [(px + 0.68, cy - 0.36, z_pm), (px + 0.68, cy + 0.36, z_pm)], radius=0.015, mat=mats["metal_silver"], col=col)
    for ox in (-0.10, 0.10):
        add_tube_curve(f"Panto_Shoe_{ox:.2f}", [(px + ox, cy - 0.64, z_p1 - 0.08), (px + ox, cy - 0.44, z_p1), (px + ox, cy + 0.44, z_p1), (px + ox, cy + 0.64, z_p1 - 0.08)], radius=0.020, mat=mats["metal_dark"], col=col)


def build_wooden_station(mats, col):
    """Charming rural Japanese unmanned timber station ('樱花丘站') on the back-right platform."""
    x0, x1 = 1.15, 5.85
    y0, y1 = 2.66, 5.45
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    w_p, d_p = x1 - x0, y1 - y0
    z_plat = 0.86

    # 1. Raised concrete platform deck + yellow tactile warning strip along track edge (-Y)!
    add_box("Station_Platform", (w_p, d_p, z_plat - Z_SIDEWALK), (cx, cy, 0.5 * (Z_SIDEWALK + z_plat)), mat=mats["concrete_wall"], col=col, bevel=0.02)
    add_box("Station_EdgeCoping", (w_p + 0.08, 0.24, 0.08), (cx, y0 + 0.08, z_plat - 0.02), mat=mats["sidewalk"], col=col, bevel=0.01)
    # Bright yellow tactile braille warning tiles lining the entire platform front edge!
    for i in range(14):
        tx = x0 + 0.24 + i * ((w_p - 0.48) / 13.0)
        add_box(f"TactileTile_{i}", (0.29, 0.24, 0.016), (tx, y0 + 0.36, z_plat + 0.008), mat=mats["tactile_yellow"], col=col, bevel=0.004)
    # Access concrete steps descending from left side of platform toward road crossing
    for s in range(4):
        sz = Z_SIDEWALK + (s + 0.5) * ((z_plat - Z_SIDEWALK) / 4.0)
        add_box(f"Station_Step_{s}", (0.34, 1.35, 0.18), (x0 - 0.16 - (3 - s) * 0.28, 3.85, sz), mat=mats["curb_stone"], col=col, bevel=0.01)
    # Metal safety handrail along steps & back edge of platform
    add_tube_curve("Station_StepRail", [(x0 - 1.05, 3.22, Z_SIDEWALK + 0.88), (x0 + 0.05, 3.22, z_plat + 0.88)], radius=0.022, mat=mats["catenary_green"], col=col)
    add_box("Station_BackFence_Top", (w_p, 0.06, 0.07), (cx, y1 - 0.08, z_plat + 0.98), mat=mats["wood_station"], col=col)
    add_box("Station_BackFence_Mid", (w_p, 0.05, 0.06), (cx, y1 - 0.08, z_plat + 0.52), mat=mats["wood_station"], col=col)
    for i in range(6):
        px = x0 + 0.12 + i * ((w_p - 0.24) / 5.0)
        add_box(f"Station_BackPost_{i}", (0.09, 0.09, 1.04), (px, y1 - 0.08, z_plat + 0.52), mat=mats["wood_station"], col=col)

    # 2. Timber Waiting Shelter (weathered dark cedar posts, back windbreak wall, sloped slate roof)
    sh_x0, sh_x1 = 1.65, 5.25
    sh_cx = 0.5 * (sh_x0 + sh_x1)
    sh_w = sh_x1 - sh_x0  # 3.60m
    sh_y_back = 5.08
    sh_y_front = 3.62
    h_back, h_front = 2.45, 2.86

    # 6 Heavy cedar posts
    for px in (sh_x0 + 0.12, sh_cx, sh_x1 - 0.12):
        add_box(f"Shelter_PostB_{px:.1f}", (0.14, 0.14, h_back), (px, sh_y_back, z_plat + h_back * 0.5), mat=mats["wood_station"], col=col, bevel=0.01)
        add_box(f"Shelter_PostF_{px:.1f}", (0.14, 0.14, h_front), (px, sh_y_front, z_plat + h_front * 0.5), mat=mats["wood_station"], col=col, bevel=0.01)
        # Diagonal knee braces & roof rafters
        add_tube_curve(f"Shelter_Rafter_{px:.1f}", [(px, sh_y_back + 0.35, z_plat + h_back - 0.04), (px, sh_y_front - 0.65, z_plat + h_front + 0.14)], radius=0.055, mat=mats["wood_station"], col=col)
    # Horizontal roof beams
    add_box("Shelter_BeamB", (sh_w + 0.30, 0.14, 0.14), (sh_cx, sh_y_back, z_plat + h_back), mat=mats["wood_station"], col=col)
    add_box("Shelter_BeamF", (sh_w + 0.30, 0.14, 0.14), (sh_cx, sh_y_front, z_plat + h_front), mat=mats["wood_station"], col=col)
    # Sloped dark corrugated slate roof overhanging toward track
    roof_pitch = math.atan2(h_front - h_back, sh_y_back - sh_y_front)
    add_box("Shelter_Roof", (sh_w + 0.55, 2.45, 0.10), (sh_cx, 4.18, z_plat + 2.74), (-roof_pitch, 0, 0), mat=mats["roof_slate"], col=col, bevel=0.015)
    # Standing roof ribs for tactile miniature detail
    for i in range(11):
        rx = sh_x0 - 0.18 + i * ((sh_w + 0.36) / 10.0)
        add_box(f"Shelter_RoofRib_{i}", (0.04, 2.46, 0.045), (rx, 4.18, z_plat + 2.79), (-roof_pitch, 0, 0), mat=mats["metal_dark"], col=col)

    # Back timber wainscot + clear frosted windbreak window
    add_box("Shelter_BackLow", (sh_w - 0.10, 0.09, 1.05), (sh_cx, sh_y_back, z_plat + 0.52), mat=mats["wood_station"], col=col)
    add_box("Shelter_BackGlass", (sh_w - 0.18, 0.03, 1.15), (sh_cx, sh_y_back, z_plat + 1.68), mat=mats["glass_tram"], col=col)

    # 3. Signature Illuminated Station Signboard ("樱花丘站 · SAKURA HILL") hanging prominently under roof overhang!
    add_box("StationSign_Frame", (2.15, 0.10, 0.68), (sh_cx - 0.15, sh_y_front - 0.25, z_plat + 2.38), mat=mats["catenary_green"], col=col, bevel=0.012)
    add_uv_panel("StationSign_Face", 2.06, 0.62, (sh_cx - 0.15, sh_y_front - 0.306, z_plat + 2.38), (0, 0, 0), mats["station_sign"], col)
    for sx in (sh_cx - 0.85, sh_cx + 0.55):
        add_cylinder(f"StationSign_Hanger_{sx:.1f}", 0.016, 0.32, (sx, sh_y_front - 0.25, z_plat + 2.80), mat=mats["metal_dark"], col=col)

    # Retro round station clock (16:15) mounted cleanly on front-left shelter post
    add_cylinder("StationClock_Case", 0.26, 0.08, (sh_x0 + 0.12, sh_y_front - 0.10, z_plat + 2.26), (math.pi / 2, 0, 0), segments=28, mat=mats["catenary_green"], col=col)
    add_uv_panel("StationClock_Face", 0.44, 0.44, (sh_x0 + 0.12, sh_y_front - 0.145, z_plat + 2.26), (0, 0, 0), mats["station_clock"], col)

    # Slatted wooden waiting bench + timetable board + automatic ticket machine + IC card tap pillar!
    for i in range(4):
        add_box(f"StBench_Seat_{i}", (1.85, 0.09, 0.04), (sh_cx + 0.45, 4.62 + i * 0.10, z_plat + 0.45), mat=mats["wood_light"], col=col, bevel=0.006)
    for lx in (sh_cx - 0.30, sh_cx + 1.20):
        add_box(f"StBench_Leg_{lx:.1f}", (0.06, 0.40, 0.44), (lx, 4.76, z_plat + 0.22), mat=mats["metal_dark"], col=col)
    # Timetable notice board
    add_box("Timetable_Box", (0.94, 0.06, 0.68), (sh_cx + 0.45, sh_y_back - 0.07, z_plat + 1.48), mat=mats["wood_station"], col=col, bevel=0.008)
    add_uv_panel("Timetable_Face", 0.86, 0.60, (sh_cx + 0.45, sh_y_back - 0.106, z_plat + 1.48), (0, 0, 0), mats["timetable_board"], col)
    # Ticket vending machine on left side of waiting shelter
    add_box("TicketMach_Body", (0.76, 0.54, 1.42), (sh_x0 + 0.62, 4.74, z_plat + 0.71), mat=mats["catenary_green"], col=col, bevel=0.02)
    add_uv_panel("TicketMach_Face", 0.66, 1.04, (sh_x0 + 0.62, 4.462, z_plat + 0.80), (0, 0, 0), mats["ticket_machine"], col)
    # Slim IC Card Tap Post near platform entrance steps
    add_box("IC_Post", (0.20, 0.20, 1.02), (x0 + 0.32, 3.85, z_plat + 0.51), mat=mats["catenary_green"], col=col, bevel=0.015)
    add_box("IC_Pad", (0.16, 0.16, 0.03), (x0 + 0.32, 3.85, z_plat + 1.03), (0.35, 0, 0), mat=mats["bike_sky"], col=col)
    # Warm glowing station pendant lamps under the roof
    for lx in (sh_cx - 0.90, sh_cx + 0.90):
        add_cylinder(f"StLamp_Shade_{lx:.1f}", 0.18, 0.10, (lx, 4.25, z_plat + 2.48), radius2=0.05, mat=mats["catenary_green"], col=col)
        add_cylinder(f"StLamp_Bulb_{lx:.1f}", 0.07, 0.08, (lx, 4.25, z_plat + 2.40), mat=mats["lamp_warm"], col=col)


def build_tram_and_station(mats):
    col = ensure_collection("02_Tram_And_Station")
    build_retro_tram(mats, col, cx=1.90)
    build_wooden_station(mats, col)
    return col
