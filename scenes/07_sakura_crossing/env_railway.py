"""Shared bmesh primitives + Diorama #6 cutaway base, asphalt road, railway ballast, sleepers, steel rails, and overhead catenary."""
import math
import random
import bpy
import bmesh
from mathutils import Vector

# Shared layout constants (synced across all modules!)
BASE_HALF = 6.20
TRACK_Y = 1.55
RAIL_GAUGE = 1.12       # Visually crisp stylized narrow-gauge Enoden track
Z_ROAD = 0.00
Z_SIDEWALK = 0.16
Z_BALLAST = 0.14
Z_RAIL_TOP = 0.26
ROAD_X0, ROAD_X1 = -3.15, 0.85   # 4.0m wide 2-lane Japanese street crossing the railway!


def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def set_smooth(mesh, smooth=True):
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def add_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col=None, bevel=0.0, bevel_segments=2, smooth=False, uv_box=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segments, affect="EDGES", clamp_overlap=True)
    if uv_box:
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            n = f.normal
            for lp in f.loops:
                co = lp.vert.co
                if abs(n.z) > 0.7:
                    lp[uv_layer].uv = (co.x / max(0.1, sx) + 0.5, co.y / max(0.1, sy) + 0.5)
                elif abs(n.x) > 0.7:
                    lp[uv_layer].uv = (co.y / max(0.1, sy) + 0.5, co.z / max(0.1, sz) + 0.5)
                else:
                    lp[uv_layer].uv = (co.x / max(0.1, sx) + 0.5, co.z / max(0.1, sz) + 0.5)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        set_smooth(mesh, True)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(obj)
    return obj


def add_cylinder(name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), segments=20, mat=None, col=None, radius2=None, bevel=0.0, smooth=True, uv_cyl=False):
    bm = bmesh.new()
    r2 = radius if radius2 is None else radius2
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=r2, depth=depth)
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    if uv_cyl:
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for lp in f.loops:
                co = lp.vert.co
                ang = (math.atan2(co.y, co.x) / math.tau) + 0.5
                v_coord = (co.z / max(0.01, depth)) + 0.5
                lp[uv_layer].uv = (ang * 2.0, v_coord * max(1.0, depth / (radius * 4.5)))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        set_smooth(mesh, True)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(obj)
    return obj


def add_uv_panel(name, width, height, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col=None):
    """Textured quad in local XZ plane facing -Y."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    for lp, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        lp[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(obj)
    return obj


def add_tube_curve(name, points, radius=0.04, radii=None, bevel_res=4, mat=None, col=None):
    cu = bpy.data.curves.new(name=name + "_Curve", type="CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 8
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = True
    spline = cu.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for idx, p in enumerate(points):
        spline.points[idx].co = (p[0], p[1], p[2], 1.0)
        if radii is not None:
            spline.points[idx].radius = radii[idx]
    obj = bpy.data.objects.new(name, cu)
    if mat is not None:
        obj.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(obj)
    return obj


def build_environment_and_railway(mats):
    col = ensure_collection("01_Env_And_Railway")
    S = BASE_HALF * 2.0  # 12.4m

    # ============================================================
    # 1. CUTAWAY DIORAMA PLINTH & ROADWAY
    # ============================================================
    add_box("Base_Soil_Block", (S - 0.06, S - 0.06, 0.56), (0.0, 0.0, -0.58), mat=mats["base_earth"], col=col, bevel=0.04)
    add_box("Base_Stone_Lip", (S + 0.06, S + 0.06, 0.24), (0.0, 0.0, -0.18), mat=mats["base_stone"], col=col, bevel=0.03)
    add_box("Base_Plinth_Foot", (S - 0.20, S - 0.20, 0.08), (0.0, 0.0, -0.88), mat=mats["metal_dark"], col=col, bevel=0.02)

    # Full road asphalt top slab (Z = -0.06..0.00)
    add_box("Road_Asphalt", (S - 0.08, S - 0.08, 0.08), (0.0, 0.0, -0.04), mat=mats["asphalt"], col=col, bevel=0.01)

    # Road Markings along the crossing street (X in [-3.15, +0.85], center X = -1.15)
    road_cx = 0.5 * (ROAD_X0 + ROAD_X1)
    # Outer solid white shoulder edge lines
    for rx in (ROAD_X0 + 0.20, ROAD_X1 - 0.20):
        add_box(f"Road_EdgeS_{rx:.1f}", (0.09, 6.20, 0.008), (rx, -3.05, 0.004), mat=mats["road_paint"], col=col)
        add_box(f"Road_EdgeN_{rx:.1f}", (0.09, 3.25, 0.008), (rx, 4.45, 0.004), mat=mats["road_paint"], col=col)
    # Dashed center line on front approach road & far side
    for y_dash in (-5.35, -3.85, -2.35, 4.15, 5.45):
        add_box(f"Road_Dash_{y_dash:.1f}", (0.09, 0.85, 0.008), (road_cx, y_dash, 0.004), mat=mats["road_paint"], col=col)
    # Crisp white STOP bars before crossing on both sides!
    add_box("StopBar_South", (1.72, 0.24, 0.009), (ROAD_X0 + 1.05, -0.85, 0.0045), mat=mats["road_paint"], col=col)
    add_box("StopBar_North", (1.72, 0.24, 0.009), (ROAD_X1 - 1.05, 3.35, 0.0045), mat=mats["road_paint"], col=col)
    # Crosswalk / zebra bars near front-bottom approach for rich urban storytelling
    for i in range(6):
        xp = ROAD_X0 + 0.50 + i * 0.58
        add_box(f"Zebra_{i}", (0.28, 1.05, 0.008), (xp, -5.05, 0.004), mat=mats["road_paint"], col=col)

    # Concrete roadside gutter channels flanking road edges
    for rx in (ROAD_X0 - 0.12, ROAD_X1 + 0.12):
        add_box(f"Gutter_S_{rx:.1f}", (0.22, 6.35, 0.025), (rx, -2.95, 0.012), mat=mats["curb_stone"], col=col)

    # ============================================================
    # 2. FOUR RAISED CORNER QUADRANTS (SIDEWALKS, GARDENS & WALLS)
    # ============================================================
    # Q1: Front-Left Sidewalk Plaza (X in [-6.14, -3.22], Y in [-6.14, 0.35]) -> crossing pole, vending machine, postbox, waiting bike!
    add_box("Sidewalk_FL", (2.92, 6.49, Z_SIDEWALK), (-4.68, -2.90, Z_SIDEWALK * 0.5), mat=mats["sidewalk"], col=col, bevel=0.02)
    # Concrete curb along road edge
    add_box("Curb_FL", (0.16, 6.49, 0.18), (-3.22, -2.90, 0.095), mat=mats["curb_stone"], col=col, bevel=0.015)
    # Raised spring grass planter terrace at far left edge
    add_box("Garden_FL_Bed", (1.45, 5.20, 0.28), (-5.35, -3.25, Z_SIDEWALK + 0.14), mat=mats["concrete_wall"], col=col, bevel=0.02)
    add_box("Garden_FL_Grass", (1.28, 5.02, 0.08), (-5.35, -3.25, Z_SIDEWALK + 0.29), mat=mats["grass_spring"], col=col, bevel=0.015)

    # Q2: Front-Right Sidewalk + Japanese Neighborhood Block Wall & Sakura Garden #2 (X in [0.92, 6.14], Y in [-6.14, 0.35])
    add_box("Sidewalk_FR", (5.22, 6.49, Z_SIDEWALK), (3.53, -2.90, Z_SIDEWALK * 0.5), mat=mats["sidewalk"], col=col, bevel=0.02)
    add_box("Curb_FR", (0.16, 6.49, 0.18), (0.92, -2.90, 0.095), mat=mats["curb_stone"], col=col, bevel=0.015)
    # Classic Japanese neighborhood concrete block garden retaining wall (ブロック塀) + spring garden terrace for Sakura Tree #2!
    add_box("Garden_FR_Soil", (3.65, 4.95, 0.42), (4.22, -3.25, Z_SIDEWALK + 0.21), mat=mats["grass_spring"], col=col, bevel=0.02)
    # Low weathered block wall framing the right garden corner (clear of sidewalk path!)
    add_box("BlockWall_FR_Front", (3.76, 0.20, 0.92), (4.22, -5.68, Z_SIDEWALK + 0.46), mat=mats["concrete_wall"], col=col, bevel=0.018)
    add_box("BlockWall_FR_Side", (0.20, 4.95, 0.92), (2.42, -3.25, Z_SIDEWALK + 0.46), mat=mats["concrete_wall"], col=col, bevel=0.018)
    # Warm timber fence cap rails on block wall
    add_box("BlockWall_Cap_Front", (3.82, 0.26, 0.07), (4.22, -5.68, Z_SIDEWALK + 0.95), mat=mats["wood_station"], col=col, bevel=0.01)
    add_box("BlockWall_Cap_Side", (0.26, 5.02, 0.07), (2.42, -3.25, Z_SIDEWALK + 0.95), mat=mats["wood_station"], col=col, bevel=0.01)
    # Subtle sidewalk tile grid strictly inside FR & FL walkways!
    rng = random.Random(606)
    for gy in range(7):
        ty = -5.55 + gy * 0.85
        if ty < -0.15:
            add_box(f"Tile_FL_{gy}", (0.78, 0.78, 0.016), (-3.85, ty, Z_SIDEWALK + 0.008), mat=mats["sidewalk"] if gy % 2 == 0 else mats["curb_stone"], col=col, bevel=0.005)
            add_box(f"Tile_FR_{gy}", (0.78, 0.78, 0.016), (1.65, ty, Z_SIDEWALK + 0.008), mat=mats["sidewalk"] if gy % 2 == 1 else mats["curb_stone"], col=col, bevel=0.005)

    # Q3: Back-Left Sakura Embankment Terrace (X in [-6.14, -3.22], Y in [2.70, 6.14]) -> Hero Giant Sakura Tree #1!
    add_box("Embankment_BL_Wall", (2.92, 3.44, 0.56), (-4.68, 4.42, 0.28), mat=mats["concrete_wall"], col=col, bevel=0.025)
    add_box("Embankment_BL_Grass", (2.78, 3.28, 0.14), (-4.68, 4.42, 0.59), mat=mats["grass_spring"], col=col, bevel=0.02)
    # Mossy low stone retaining curb facing track
    add_box("Track_Retain_BL", (2.94, 0.22, 0.68), (-4.68, 2.74, 0.34), mat=mats["curb_stone"], col=col, bevel=0.02)

    # Q4: Back-Right Station Ground Apron (X in [0.92, 6.14], Y in [2.65, 6.14])
    add_box("Station_Apron_Base", (5.22, 3.49, Z_SIDEWALK), (3.53, 4.40, Z_SIDEWALK * 0.5), mat=mats["sidewalk"], col=col, bevel=0.02)
    # Charming slatted wood railway safety fence along the track borders outside crossing
    for fx0, fx1, fy in [(-6.0, -3.4, 0.34), (1.1, 6.0, 0.34), (-6.0, -3.4, 2.66)]:
        length = fx1 - fx0
        add_box(f"TrackFence_T_{fx0:.1f}_{fy:.1f}", (length, 0.05, 0.07), (0.5 * (fx0 + fx1), fy, Z_SIDEWALK + 0.78), mat=mats["wood_station"], col=col)
        add_box(f"TrackFence_M_{fx0:.1f}_{fy:.1f}", (length, 0.04, 0.06), (0.5 * (fx0 + fx1), fy, Z_SIDEWALK + 0.44), mat=mats["wood_station"], col=col)
        n_p = max(3, int(length / 1.15) + 1)
        for k in range(n_p):
            px = fx0 + (k / (n_p - 1)) * length
            add_box(f"TrackFence_P_{fx0:.1f}_{fy:.1f}_{k}", (0.08, 0.08, 0.88), (px, fy, Z_SIDEWALK + 0.44), mat=mats["concrete_wall"], col=col, bevel=0.01)

    # ============================================================
    # 3. SINGLE-TRACK BALLAST BED, TIMBER SLEEPERS, STEEL RAILS & LEVEL CROSSING DECK
    # ============================================================
    # Trapezoidal crushed-gravel ballast bed running full X span [-6.14, +6.14] (recessed cleanly under crossing planks!)
    bm = bmesh.new()
    for seg_x0, seg_x1 in [(-6.14, ROAD_X0 - 0.02), (ROAD_X1 + 0.02, 6.14)]:
        yb_out = 1.05
        yb_top = 0.78
        v0 = bm.verts.new((seg_x0, TRACK_Y - yb_out, 0.0))
        v1 = bm.verts.new((seg_x1, TRACK_Y - yb_out, 0.0))
        v2 = bm.verts.new((seg_x1, TRACK_Y + yb_out, 0.0))
        v3 = bm.verts.new((seg_x0, TRACK_Y + yb_out, 0.0))
        v4 = bm.verts.new((seg_x0, TRACK_Y - yb_top, Z_BALLAST))
        v5 = bm.verts.new((seg_x1, TRACK_Y - yb_top, Z_BALLAST))
        v6 = bm.verts.new((seg_x1, TRACK_Y + yb_top, Z_BALLAST))
        v7 = bm.verts.new((seg_x0, TRACK_Y + yb_top, Z_BALLAST))
        bm.faces.new((v4, v5, v6, v7))
        bm.faces.new((v0, v1, v5, v4))
        bm.faces.new((v2, v3, v7, v6))
        bm.faces.new((v3, v0, v4, v7))
        bm.faces.new((v1, v2, v6, v5))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_bal = bpy.data.meshes.new("Railway_Ballast")
    bm.to_mesh(me_bal)
    bm.free()
    ob_bal = bpy.data.objects.new("Railway_Ballast", me_bal)
    ob_bal.data.materials.append(mats["ballast"])
    col.objects.link(ob_bal)

    # 32 Weathered Timber Sleepers + steel tie clips (merged cleanly into one crisp bmesh!)
    bm_slp = bmesh.new()
    n_sleepers = 34
    for i in range(n_sleepers):
        sx = -5.95 + i * (11.90 / (n_sleepers - 1))
        # Skip inside concrete road crossing deck
        if ROAD_X0 + 0.05 < sx < ROAD_X1 - 0.05:
            continue
        m_box = bmesh.ops.create_cube(bm_slp, size=1.0)
        dz = rng.uniform(-0.005, 0.005)
        for v in m_box["verts"]:
            v.co.x = sx + v.co.x * 0.18
            v.co.y = TRACK_Y + v.co.y * 1.82
            v.co.z = Z_BALLAST + 0.025 + dz + v.co.z * 0.09
    me_slp = bpy.data.meshes.new("Railway_Sleepers")
    bm_slp.to_mesh(me_slp)
    bm_slp.free()
    ob_slp = bpy.data.objects.new("Railway_Sleepers", me_slp)
    ob_slp.data.materials.append(mats["sleeper_wood"])
    col.objects.link(ob_slp)

    # Twin Continuous Brushed-Steel Rails (rail foot + web + shiny head!) spanning full 12.28m
    for r_idx, ry in enumerate((TRACK_Y - RAIL_GAUGE * 0.5, TRACK_Y + RAIL_GAUGE * 0.5)):
        add_box(f"Rail_Foot_{r_idx}", (12.28, 0.11, 0.022), (0.0, ry, Z_RAIL_TOP - 0.085), mat=mats["metal_dark"], col=col)
        add_box(f"Rail_Web_{r_idx}",  (12.28, 0.036, 0.065), (0.0, ry, Z_RAIL_TOP - 0.045), mat=mats["metal_dark"], col=col)
        add_box(f"Rail_Head_{r_idx}", (12.28, 0.068, 0.032), (0.0, ry, Z_RAIL_TOP - 0.012), mat=mats["rail_steel"], col=col, bevel=0.006)

    # Level-Crossing Timber/Concrete Deck Planks cleanly flush between rails across the road (X in [ROAD_X0, ROAD_X1])!
    cross_w = ROAD_X1 - ROAD_X0 + 0.08
    cross_cx = 0.5 * (ROAD_X0 + ROAD_X1)
    # Center planks between the two rails
    for k in range(4):
        py = TRACK_Y - 0.36 + k * 0.24
        add_box(f"CrossDeck_Mid_{k}", (cross_w, 0.21, 0.23), (cross_cx, py, 0.125), mat=mats["curb_stone"], col=col, bevel=0.012)
    # Outer sloped ramps leading from asphalt (Z=0) smoothly up to rail level (Z=0.23)
    for sgn, y_off in [(-1, TRACK_Y - 0.88), (1, TRACK_Y + 0.88)]:
        add_box(f"CrossDeck_Ramp_{sgn}", (cross_w, 0.58, 0.18), (cross_cx, y_off, 0.11), (sgn * -0.22, 0, 0), mat=mats["curb_stone"], col=col, bevel=0.012)

    # ============================================================
    # 4. OVERHEAD RAILWAY CATENARY MASTS & CONTACT WIRE (HITS TRAM PANTOGRAPH AT Z=4.55!)
    # ============================================================
    wire_curves = []
    Z_CONTACT = 4.58
    Z_MESSENGER = 5.22

    # Two sleek green-steel railway catenary masts (at far-left X=-5.45 and far-right X=+5.65 on north track edge Y=2.62)
    for idx, mx in enumerate((-5.45, 5.65)):
        my = 2.68
        add_box(f"CatMast_Base_{idx}", (0.32, 0.32, 0.34), (mx, my, Z_SIDEWALK + 0.17), mat=mats["concrete_wall"], col=col, bevel=0.02)
        add_box(f"CatMast_Pole_{idx}", (0.14, 0.14, 5.65), (mx, my, Z_SIDEWALK + 2.85), mat=mats["catenary_green"], col=col, bevel=0.012)
        # Cantilevered bracket arm reaching over track centerline (Y = 1.55)
        add_tube_curve(f"CatMast_ArmTop_{idx}", [(mx, my, Z_MESSENGER + 0.12), (mx, TRACK_Y - 0.25, Z_MESSENGER)], radius=0.032, mat=mats["catenary_green"], col=col)
        add_tube_curve(f"CatMast_ArmBot_{idx}", [(mx, my, Z_CONTACT - 0.15), (mx, TRACK_Y - 0.15, Z_CONTACT + 0.08)], radius=0.026, mat=mats["catenary_green"], col=col)
        add_tube_curve(f"CatMast_Stay_{idx}", [(mx, my, Z_MESSENGER + 0.52), (mx, TRACK_Y + 0.10, Z_MESSENGER + 0.02)], radius=0.016, mat=mats["metal_dark"], col=col)
        # Ceramic insulator beads
        add_cylinder(f"CatInsul_{idx}", 0.055, 0.14, (mx, my - 0.32, Z_MESSENGER + 0.08), (math.pi / 2, 0, 0), mat=mats["ceramic_white"], col=col)

    # Overhead Contact Wire (taut horizontal at Z = 4.58) & Sagging Messenger Cable above it + vertical droppers!
    add_tube_curve("Catenary_ContactWire", [(-5.85, TRACK_Y, Z_CONTACT), (5.95, TRACK_Y, Z_CONTACT)], radius=0.014, bevel_res=3, mat=mats["wire_dark"], col=col)
    msg_pts = []
    for i in range(17):
        t = i / 16.0
        px = -5.45 + t * (5.65 - (-5.45))
        pz = Z_MESSENGER - 0.32 * 4.0 * t * (1.0 - t)
        msg_pts.append((px, TRACK_Y, pz))
    add_tube_curve("Catenary_MessengerWire", msg_pts, radius=0.013, bevel_res=3, mat=mats["wire_dark"], col=col)
    wire_curves.append(msg_pts)
    # Vertical dropper wires tying messenger to contact wire
    for i in range(2, 15, 2):
        p = msg_pts[i]
        add_tube_curve(f"CatDropper_{i}", [(p[0], p[1], p[2]), (p[0], p[1], Z_CONTACT)], radius=0.006, bevel_res=2, mat=mats["wire_dark"], col=col)

    return col, wire_curves
