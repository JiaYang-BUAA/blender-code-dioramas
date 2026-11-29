"""Shared geometry utilities + cutaway base, wet asphalt roads, tiled sidewalk, yellow-black curbs, crosswalk & mirror rain puddles."""
import math
import random
import bpy
import bmesh
from mathutils import Vector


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


def add_box(
    name,
    size,
    loc=(0, 0, 0),
    rot=(0, 0, 0),
    mat=None,
    col=None,
    bevel=0.0,
    bevel_segments=2,
    smooth=False,
):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=bevel_segments,
            affect="EDGES",
            clamp_overlap=True,
        )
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
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def add_cylinder(
    name,
    radius,
    depth,
    loc=(0, 0, 0),
    rot=(0, 0, 0),
    segments=20,
    mat=None,
    col=None,
    radius2=None,
    bevel=0.0,
    smooth=True,
):
    bm = bmesh.new()
    r2 = radius if radius2 is None else radius2
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=r2,
        depth=depth,
    )
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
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
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def add_uv_panel(name, width, height, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col=None):
    """Single-sided textured quad in local XZ plane facing -Y (U along +X, V along +Z)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def add_tube_curve(name, points, radius=0.05, radii=None, bevel_res=4, mat=None, col=None):
    """Create a smooth 3D tube along points."""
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
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def add_organic_puddle(name, cx, cy, rx, ry, z_water, z_rim, rot_z, mats, col, seed=10):
    """Create a mirror-like organic rain puddle with darker wet-asphalt perimeter rim."""
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    p1 = (seed * 0.73) % math.tau
    p2 = (seed * 1.41) % math.tau
    for suffix, scale_r, z_p, p_mat in [
        ("_WetRim", 1.15, z_rim, mats["asphalt_wet_rim"]),
        ("_Mirror", 1.00, z_water, mats["puddle"]),
    ]:
        bm = bmesh.new()
        pts = []
        segs = 32
        for i in range(segs):
            a = (i / segs) * math.tau
            wob = 1.0 + 0.16 * math.sin(a * 2.0 + p1) + 0.09 * math.cos(a * 3.0 - p2) + 0.05 * math.sin(a * 5.0 + p1)
            lx = rx * wob * scale_r * math.cos(a)
            ly = ry * wob * scale_r * math.sin(a)
            wx = cx + lx * ca - ly * sa
            wy = cy + lx * sa + ly * ca
            # Keep strictly inside road asphalt bounds [-5.58, 5.88]
            wx = max(-5.55, min(5.85, wx))
            wy = max(-5.55, min(5.85, wy))
            pts.append(bm.verts.new((wx, wy, z_p)))
        bm.faces.new(pts)
        mesh = bpy.data.meshes.new(name + suffix)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name + suffix, mesh)
        obj.data.materials.append(p_mat)
        col.objects.link(obj)


def build_environment(mats):
    col = ensure_collection("01_Environment")

    # 1. Cutaway Diorama Slab (12m x 12m, X,Y in [-6, 6])
    add_box("Base_Soil_Block", (11.96, 11.96, 0.56), (0.0, 0.0, -0.58), mat=mats["base_earth"], col=col, bevel=0.04)
    add_box("Base_Concrete_Lip", (12.06, 12.06, 0.24), (0.0, 0.0, -0.18), mat=mats["base_stone_lip"], col=col, bevel=0.03)
    add_box("Base_Plinth_Foot", (11.84, 11.84, 0.08), (0.0, 0.0, -0.88), mat=mats["plinth_dark"], col=col, bevel=0.02)

    # 2. Wet Glossy Asphalt Road Surface (Z = -0.06..0.0)
    add_box("Road_Wet_Asphalt", (11.94, 11.94, 0.08), (0.0, 0.0, -0.04), mat=mats["asphalt_road"], col=col, bevel=0.01)

    # 3. Slim Outer Roadside Verges along -X and -Y edges
    add_box("Outer_Verge_Left_Curb", (0.36, 11.94, 0.14), (-5.78, 0.0, 0.05), mat=mats["curb_stone"], col=col, bevel=0.02)
    add_box("Outer_Verge_Right_Curb", (11.94, 0.36, 0.14), (0.0, -5.78, 0.05), mat=mats["curb_stone"], col=col, bevel=0.02)
    add_box("Outer_Verge_Left_Soil", (0.22, 11.56, 0.03), (-5.80, 0.10, 0.12), mat=mats["wet_soil"], col=col)
    add_box("Outer_Verge_Right_Soil", (11.56, 0.22, 0.03), (0.10, -5.80, 0.12), mat=mats["wet_soil"], col=col)

    # 4. Raised Tiled Sidewalk Island (X in [-2.25, 5.95], Y in [-2.25, 5.95], top Z = 0.16)
    bm = bmesh.new()
    r_corner = 0.95
    x_min, x_max = -2.25, 5.95
    y_min, y_max = -2.25, 5.95
    pts_2d = []
    cx_arc, cy_arc = x_min + r_corner, y_min + r_corner
    for i in range(12):
        ang = math.radians(270.0 - i * (90.0 / 11.0))
        pts_2d.append((cx_arc + r_corner * math.cos(ang), cy_arc + r_corner * math.sin(ang)))
    pts_2d.extend([(x_min, y_max), (x_max, y_max), (x_max, y_min)])

    z0, z1 = -0.02, 0.16
    bot_v = [bm.verts.new((px, py, z0)) for px, py in pts_2d]
    top_v = [bm.verts.new((px, py, z1)) for px, py in pts_2d]
    bm.faces.new(list(reversed(bot_v)))
    bm.faces.new(top_v)
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot_v[i], bot_v[j], top_v[j], top_v[i]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.02, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new("Sidewalk_Main")
    bm.to_mesh(mesh)
    bm.free()
    sw = bpy.data.objects.new("Sidewalk_Main", mesh)
    sw.data.materials.append(mats["sidewalk_tile"])
    col.objects.link(sw)

    # Sidewalk wet paving tiles strictly inside sidewalk & clear of rounded corner + store interior
    rng = random.Random(24)
    tile_sz = 0.78
    half_t = tile_sz * 0.5
    for gx in range(11):
        for gy in range(11):
            tx = -1.78 + gx * tile_sz
            ty = -1.78 + gy * tile_sz
            if tx + half_t > 5.82 or ty + half_t > 5.82:
                continue
            if tx - half_t < -2.14 or ty - half_t < -2.14:
                continue
            # Keep strictly inside rounded corner arc
            if tx < cx_arc and ty < cy_arc:
                # Check outermost corner of tile against arc circle
                dx = (tx - half_t) - cx_arc
                dy = (ty - half_t) - cy_arc
                if math.hypot(dx, dy) > r_corner - 0.08:
                    continue
            # Skip deep under convenience store footprint
            if -0.35 < tx < 4.15 and -0.15 < ty < 3.95:
                continue
            dz = rng.uniform(-0.0025, 0.0025)
            add_box(
                f"SidewalkTile_{gx}_{gy}",
                (tile_sz - 0.035, tile_sz - 0.035, 0.015),
                (tx, ty, 0.163 + dz),
                mat=mats["sidewalk_tile"] if (gx + gy) % 2 == 0 else mats["sidewalk_tile_alt"],
                col=col,
                bevel=0.004,
            )

    # Tactile Yellow Blind-Guide Paving Strips (盲道) framing sidewalk approach cleanly
    for i in range(9):
        ty = -1.10 + i * 0.62
        if ty < 4.4:
            add_box(f"Tactile_L_{i}", (0.28, 0.58, 0.014), (-1.80, ty, 0.167), mat=mats["tactile_yellow"], col=col, bevel=0.004)
    for i in range(10):
        tx = -1.10 + i * 0.62
        if tx < 4.8:
            add_box(f"Tactile_R_{i}", (0.58, 0.28, 0.014), (tx, -1.80, 0.167), mat=mats["tactile_yellow"], col=col, bevel=0.004)

    # Alternating Yellow-Black Curb Warning Stripes along both curbs & rounded corner!
    for idx in range(11):
        yc = -1.05 + idx * 0.66
        if yc < 5.75:
            c_mat = mats["curb_yellow"] if idx % 2 == 0 else mats["curb_black"]
            add_box(f"Curb_X_{idx}", (0.18, 0.63, 0.18), (-2.25, yc, 0.095), mat=c_mat, col=col, bevel=0.014)
        xc = -1.05 + idx * 0.66
        if xc < 5.75:
            c_mat = mats["curb_yellow"] if idx % 2 == 0 else mats["curb_black"]
            add_box(f"Curb_Y_{idx}", (0.63, 0.18, 0.18), (xc, -2.25, 0.095), mat=c_mat, col=col, bevel=0.014)
    # Corner curved hazard curb blocks
    for i in range(5):
        ang = math.radians(260.0 - i * 17.5)
        bx = cx_arc + (r_corner - 0.02) * math.cos(ang)
        by = cy_arc + (r_corner - 0.02) * math.sin(ang)
        c_mat = mats["curb_yellow"] if i % 2 == 0 else mats["curb_black"]
        add_box(f"Curb_Corner_{i}", (0.28, 0.17, 0.18), (bx, by, 0.095), (0, 0, ang - math.pi / 2), mat=c_mat, col=col, bevel=0.014)

    # 5. Road Markings: Zebra Crosswalk, Stop Line, Dashed Lane Divider & Curb Edge Line
    for i in range(6):
        yp = -5.18 + i * 0.48
        add_box(f"Crosswalk_{i}", (1.58, 0.24, 0.005), (1.02, yp, 0.0025), mat=mats["road_paint"], col=col)
    add_box("Stop_Line_B", (0.16, 2.86, 0.004), (-0.18, -3.98, 0.0020), mat=mats["road_paint"], col=col)
    # Left road dashed lane divider (runs under viaduct!)
    for i in range(6):
        add_box(f"RoadA_Dash_{i}", (0.10, 0.96, 0.004), (-4.05, -3.65 + i * 1.75, 0.0020), mat=mats["road_paint"], col=col)
    # Yellow no-parking shoulder line along front-right road
    add_box("Yellow_CurbLine_R", (2.60, 0.08, 0.004), (3.85, -2.50, 0.0020), mat=mats["road_yellow"], col=col)

    # 6. Large Mirror-Like Rain Puddles catching neon, headlight & storefront reflections!
    # Puddle 1: Hero intersection corner puddle (cleanly covers submerged road markings without poking!)
    add_organic_puddle("Puddle_CornerHero", -2.62, -3.28, 1.72, 1.24, 0.0075, 0.0048, 0.22, mats, col, seed=17)
    # Puddle 2: Left street puddle right in front of 24H storefront & behind Kei-van
    add_organic_puddle("Puddle_LeftStreet", -3.12, 2.55, 0.96, 1.52, 0.0075, 0.0048, -0.15, mats, col, seed=31)
    # Puddle 3: Front-right crosswalk/vending puddle (catches -Y storefront, vending machines & red traffic light!)
    add_organic_puddle("Puddle_FrontRight", 3.10, -3.55, 1.48, 1.02, 0.0075, 0.0048, 0.16, mats, col, seed=53)
    # Puddle 4: Subtle glossy rainwater sheet right on the wet sidewalk corner!
    add_organic_puddle("Puddle_SidewalkCorner", -1.42, -1.42, 0.56, 0.44, 0.1725, 0.1710, 0.55, mats, col, seed=79)

    # 7. Manhole Cover & Cast-Iron Storm Drain Grates
    add_cylinder("Manhole_Ring", 0.38, 0.012, (-4.68, -2.35, 0.006), segments=24, mat=mats["galv_steel"], col=col)
    add_cylinder("Manhole_Cover", 0.34, 0.016, (-4.68, -2.35, 0.008), segments=24, mat=mats["metal_dark"], col=col)
    for gx, gy, rotz in [(-2.46, 0.95, 0.0), (-0.45, -2.46, math.pi / 2)]:
        add_box(f"Drain_Frame_{gx:.1f}", (0.28, 0.54, 0.014), (gx, gy, 0.007), (0, 0, rotz), mat=mats["metal_dark"], col=col)
        for s in range(-3, 4):
            off = s * 0.068
            dx = 0.0 if rotz == 0.0 else off
            dy = off if rotz == 0.0 else 0.0
            add_box(f"Drain_Bar_{gx:.1f}_{s}", (0.22, 0.024, 0.018), (gx + dx, gy + dy, 0.009), (0, 0, rotz), mat=mats["galv_steel"], col=col)

    # 8. Low Wet Concrete Back Corner Retaining Wall anchoring the rear right corner cleanly
    add_box("Back_Retain_X", (0.24, 3.80, 1.15), (5.80, 3.95, 0.72), mat=mats["viaduct_concrete"], col=col, bevel=0.02)
    add_box("Back_Retain_Y", (3.80, 0.24, 1.15), (3.95, 5.80, 0.72), mat=mats["viaduct_concrete"], col=col, bevel=0.02)

    return col
