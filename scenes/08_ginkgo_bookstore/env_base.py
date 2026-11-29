"""Shared geometry utilities + diorama cutaway base, road, sidewalk, curbs, crosswalk, and puddle."""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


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
    """Single-sided textured quad in local XZ plane facing -Y (so U goes +X, V goes +Z)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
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


def add_tube_curve(name, points, radius=0.05, radii=None, bevel_res=4, mat=None, col=None, smooth=True):
    """Create a smooth 3D tube along points with optional per-point radii."""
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


def build_environment(mats):
    col = ensure_collection("01_Environment")

    # 1. Cutaway diorama earth/concrete block (12.0 x 12.0 m)
    # Lower soil strata
    add_box("Base_Soil_Block", (11.96, 11.96, 0.56), (0.0, 0.0, -0.58), mat=mats["base_earth"], col=col, bevel=0.04)
    # Upper concrete foundation lip
    add_box("Base_Concrete_Lip", (12.06, 12.06, 0.24), (0.0, 0.0, -0.18), mat=mats["base_stone_lip"], col=col, bevel=0.03)
    # Subtle bevelled dark trim under base for gallery diorama plinth look
    add_box("Base_Plinth_Foot", (11.82, 11.82, 0.08), (0.0, 0.0, -0.88), mat=mats["metal_frame"], col=col, bevel=0.02)

    # 2. Asphalt road surface spanning full cutaway top (Z = -0.06..0.0)
    add_box("Road_Asphalt", (11.92, 11.92, 0.08), (0.0, 0.0, -0.04), mat=mats["asphalt"], col=col, bevel=0.01)

    # 3. Outer thin roadside verges along the front-left (-X) and front-right (-Y) edges
    # Keep them very slim so road feels open and authentic
    add_box("Outer_Verge_Left_Curb", (0.36, 11.92, 0.14), (-5.78, 0.0, 0.05), mat=mats["curb_stone"], col=col, bevel=0.02)
    add_box("Outer_Verge_Right_Curb", (11.92, 0.36, 0.14), (0.0, -5.78, 0.05), mat=mats["curb_stone"], col=col, bevel=0.02)
    add_box("Outer_Verge_Left_Soil", (0.24, 11.6, 0.04), (-5.80, 0.1, 0.12), mat=mats["grass_soil"], col=col)
    add_box("Outer_Verge_Right_Soil", (11.6, 0.24, 0.04), (0.1, -5.80, 0.12), mat=mats["grass_soil"], col=col)

    # 4. Raised Sidewalk Island (X in [-2.3, +5.94], Y in [-2.3, +5.94], top at Z = 0.16)
    # Build with rounded front corner at (-2.3, -2.3) radius 0.9m
    bm = bmesh.new()
    r_corner = 0.90
    x_min, x_max = -2.30, 5.95
    y_min, y_max = -2.30, 5.95
    pts_2d = []
    # Rounded corner arc from (-2.3 + r, -2.3) to (-2.3, -2.3 + r)
    cx, cy = x_min + r_corner, y_min + r_corner
    for i in range(10):
        ang = math.radians(270 - i * 10)
        pts_2d.append((cx + r_corner * math.cos(ang), cy + r_corner * math.sin(ang)))
    pts_2d.extend([(x_min, y_max), (x_max, y_max), (x_max, y_min)])

    z0, z1 = -0.02, 0.16
    bot_verts = [bm.verts.new((px, py, z0)) for px, py in pts_2d]
    top_verts = [bm.verts.new((px, py, z1)) for px, py in pts_2d]
    bm.faces.new(list(reversed(bot_verts)))
    bm.faces.new(top_verts)
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.02, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new("Sidewalk_Main")
    bm.to_mesh(mesh)
    bm.free()
    sw = bpy.data.objects.new("Sidewalk_Main", mesh)
    sw.data.materials.append(mats["sidewalk"])
    col.objects.link(sw)

    # Subtle sidewalk tile joint lines strictly clipped inside the raised sidewalk footprint!
    rng = random.Random(12)
    tile_sz = 0.82
    half_t = tile_sz * 0.5
    for gx in range(0, 10):
        for gy in range(0, 10):
            tx = -1.78 + gx * tile_sz
            ty = -1.78 + gy * tile_sz
            if tx + half_t > 5.78 or ty + half_t > 5.78:
                continue
            if tx - half_t < -2.20 or ty - half_t < -2.20:
                continue
            # Keep clear of the rounded corner curb arc
            if tx < -1.30 and ty < -1.30:
                continue
            # Skip deep under the building footprint to save faces
            if -0.35 < tx < 4.25 and -0.15 < ty < 4.25:
                continue
            dz = rng.uniform(-0.003, 0.003)
            add_box(
                f"Tile_{gx}_{gy}",
                (tile_sz - 0.04, tile_sz - 0.04, 0.016),
                (tx, ty, 0.164 + dz),
                mat=mats["sidewalk"] if (gx + gy) % 2 == 0 else mats["curb_stone"],
                col=col,
                bevel=0.005,
            )

    # Individual granite curb stones lining both street faces
    for idx in range(11):
        yc = -1.15 + idx * 0.68
        if yc < 5.7:
            add_box(f"Curb_X_{idx}", (0.18, 0.64, 0.18), (-2.30, yc, 0.095), mat=mats["curb_stone"], col=col, bevel=0.015)
        xc = -1.15 + idx * 0.68
        if xc < 5.7:
            add_box(f"Curb_Y_{idx}", (0.64, 0.18, 0.18), (xc, -2.30, 0.095), mat=mats["curb_stone"], col=col, bevel=0.015)

    # 5. Crosswalk (Zebra Stripes) across Road B (bottom-right road)
    for i in range(6):
        yp = -5.18 + i * 0.48
        add_box(f"Crosswalk_Stripe_{i}", (1.55, 0.24, 0.008), (1.35, yp, 0.004), mat=mats["road_paint"], col=col)
    # Stop line before crosswalk on Road B
    add_box("Stop_Line_B", (0.16, 2.85, 0.008), (0.08, -4.02, 0.004), mat=mats["road_paint"], col=col)
    # Dashed center line on Road A (bottom-left)
    for i in range(5):
        add_box(f"Dash_A_{i}", (0.10, 0.95, 0.007), (-4.05, -2.2 + i * 1.85, 0.0035), mat=mats["road_paint"], col=col)
    # Subtle yellow curb edge line along no-parking corner
    add_box("Yellow_Line_B", (2.6, 0.08, 0.007), (3.95, -2.52, 0.0035), mat=mats["road_yellow"], col=col)

    # 6. Reflective Rain Puddle with subtle darker damp asphalt ring around perimeter
    for p_name, scale_r, z_p, p_mat in [
        ("Corner_Puddle_WetRim", 1.13, 0.0055, mats["asphalt_wet"]),
        ("Corner_Puddle", 1.00, 0.009, mats["puddle"]),
    ]:
        bm = bmesh.new()
        puddle_pts = []
        segs = 28
        for i in range(segs):
            a = (i / segs) * math.tau
            rad_x = (1.05 + 0.18 * math.sin(a * 2.0 + 0.4) + 0.10 * math.cos(a * 3.0)) * scale_r
            rad_y = (0.78 + 0.14 * math.cos(a * 2.0 - 0.6) + 0.08 * math.sin(a * 4.0)) * scale_r
            puddle_pts.append(bm.verts.new((-3.25 + rad_x * math.cos(a), -3.55 + rad_y * math.sin(a), z_p)))
        bm.faces.new(puddle_pts)
        mesh = bpy.data.meshes.new(p_name)
        bm.to_mesh(mesh)
        bm.free()
        p_obj = bpy.data.objects.new(p_name, mesh)
        p_obj.data.materials.append(p_mat)
        col.objects.link(p_obj)

    # 7. Manhole cover (cleanly on dry asphalt) & storm drain grates
    add_cylinder("Manhole_Cover", 0.34, 0.016, (-4.48, -2.55, 0.008), segments=24, mat=mats["metal_frame"], col=col)
    add_cylinder("Manhole_Ring", 0.37, 0.012, (-4.48, -2.55, 0.006), segments=24, mat=mats["metal_silver"], col=col)
    # Storm drain grates near curb
    for gx, gy, rotz in [(-2.54, -0.35, 0.0), (0.15, -2.54, math.pi / 2)]:
        add_box(f"Drain_Frame_{gx:.1f}", (0.28, 0.52, 0.014), (gx, gy, 0.007), (0, 0, rotz), mat=mats["metal_frame"], col=col)
        for s in range(-3, 4):
            off = s * 0.065
            dx = 0.0 if rotz == 0.0 else off
            dy = off if rotz == 0.0 else 0.0
            add_box(f"Drain_Bar_{gx:.1f}_{s}", (0.22, 0.025, 0.018), (gx + dx, gy + dy, 0.009), (0, 0, rotz), mat=mats["metal_silver"], col=col)

    # 8. Street-side Concrete Planter Beds (cleanly spaced between bus stop, traffic pole, and stairs!)
    planter_specs = [
        ("Planter_FrontRight", (1.45, 0.56, 0.34), (-0.75, -2.02, 0.33)),
        ("Planter_FarLeft", (0.56, 1.45, 0.34), (-2.00, 4.95, 0.33)),
        ("Planter_BackRight", (0.76, 0.52, 0.34), (4.22, -2.02, 0.33)),
        ("Planter_OuterCorner", (0.44, 1.85, 0.26), (-5.78, -3.55, 0.22)),
    ]
    for pname, psize, ploc in planter_specs:
        add_box(pname, psize, ploc, mat=mats["concrete_trim"], col=col, bevel=0.025)
        add_box(pname + "_Soil", (psize[0] - 0.12, psize[1] - 0.12, 0.06), (ploc[0], ploc[1], ploc[2] + psize[2] * 0.5 - 0.02), mat=mats["grass_soil"], col=col)

    # 9. Low back-corner garden stone walls to anchor the diorama cleanly
    add_box("Back_Wall_X", (0.22, 5.2, 1.15), (5.72, 3.25, 0.72), mat=mats["concrete_trim"], col=col, bevel=0.02)
    add_box("Back_Wall_Y", (5.2, 0.22, 1.15), (3.25, 5.72, 0.72), mat=mats["concrete_trim"], col=col, bevel=0.02)
    add_box("Back_Wall_Cap_X", (0.28, 5.28, 0.07), (5.72, 3.25, 1.32), mat=mats["wood_warm"], col=col, bevel=0.012)
    add_box("Back_Wall_Cap_Y", (5.28, 0.28, 0.07), (3.25, 5.72, 1.32), mat=mats["wood_warm"], col=col, bevel=0.012)

    return col
