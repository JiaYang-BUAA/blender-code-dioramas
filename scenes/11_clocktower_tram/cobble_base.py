"""Cutaway European Cobblestone Square Base, Granite Curb & Embedded Tram Rails."""

import math
import bmesh
import bpy
from mathutils import Vector, Matrix


# Shared geometric constants for the curved cobblestone corner & tram track
BASE_HALF = 6.10           # 12.2m x 12.2m total cutaway base
ARC_CX, ARC_CY = -0.80, -0.80
TRACK_R = 2.60             # Centerline radius from (-3.4, -0.8) to (-0.8, -3.4)
CURB_R = 1.00              # Inner sidewalk granite curb radius from (-1.8, -0.8) to (-0.8, -1.8)
GAUGE_HALF = 0.55          # 1.10m European narrow heritage tram gauge
ROAD_Z = 0.00
RAIL_TOP_Z = 0.016
SIDEWALK_Z = 0.16


def link_obj(obj, col):
    col.objects.link(obj)
    return obj


def make_mesh_obj(name, bm, mat, col, smooth=False):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_box(bm, center, size, rot_z=0.0):
    cx, cy, cz = center
    sx, sy, sz = size
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_beveled_box(bm, center, size, bevel=0.015, rot_z=0.0):
    tmp = bmesh.new()
    sx, sy, sz = size
    bmesh.ops.create_cube(tmp, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    xform = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z")
    bmesh.ops.transform(tmp, matrix=xform, verts=tmp.verts[:])
    # Merge into target bm
    vmap = {}
    for v in tmp.verts:
        vmap[v] = bm.verts.new(v.co)
    for f in tmp.faces:
        try:
            bm.faces.new([vmap[v] for v in f.verts])
        except ValueError:
            pass
    tmp.free()


def sample_track_curve(radius, z=0.0, n_arc=32, start_ext=6.02, end_ext=6.02):
    """Return ordered 3D points along straight (-Y) -> 90 deg arc -> straight (+X)."""
    pts = []
    # Straight leg along X = ARC_CX - radius, from Y = +start_ext down to Y = ARC_CY
    x_left = ARC_CX - radius
    n_s = 12
    for i in range(n_s):
        t = i / n_s
        y = start_ext * (1 - t) + ARC_CY * t
        pts.append(Vector((x_left, y, z)))
    # Circular quarter-arc centered at (ARC_CX, ARC_CY), angle pi -> 1.5*pi
    for i in range(n_arc + 1):
        ang = math.pi + (0.5 * math.pi) * (i / n_arc)
        px = ARC_CX + radius * math.cos(ang)
        py = ARC_CY + radius * math.sin(ang)
        pts.append(Vector((px, py, z)))
    # Straight leg along Y = ARC_CY - radius, from X = ARC_CX to X = +end_ext
    y_front = ARC_CY - radius
    for i in range(1, n_s + 1):
        t = i / n_s
        x = ARC_CX * (1 - t) + end_ext * t
        pts.append(Vector((x, y_front, z)))
    return pts


def extrude_profile_along_path(bm, path_pts, profile_2d):
    """Sweep a closed 2D profile [(right_offset, z_offset), ...] along path_pts."""
    rings = []
    n = len(path_pts)
    for i, p in enumerate(path_pts):
        if i == 0:
            tang = (path_pts[1] - path_pts[0]).normalized()
        elif i == n - 1:
            tang = (path_pts[-1] - path_pts[-2]).normalized()
        else:
            tang = (path_pts[i + 1] - path_pts[i - 1]).normalized()
        # Right normal in XY plane (pointing away from center / right of travel)
        right = Vector((tang.y, -tang.x, 0.0)).normalized()
        ring = []
        for rx, rz in profile_2d:
            pos = p + right * rx + Vector((0.0, 0.0, rz))
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    m = len(profile_2d)
    for i in range(n - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for j in range(m):
            jn = (j + 1) % m
            try:
                bm.faces.new([r0[j], r1[j], r1[jn], r0[jn]])
            except ValueError:
                pass
    # Cap both ends
    try:
        bm.faces.new(list(reversed(rings[0])))
    except ValueError:
        pass
    try:
        bm.faces.new(rings[-1])
    except ValueError:
        pass


def _build_sidewalk_polygon_2d(inset=0.0):
    """Build exact 2D CCW boundary of the raised sidewalk plaza."""
    # Straight at X = -1.80 + inset (from Y = 6.02 down to -0.80),
    # Quarter arc of radius CURB_R - inset around (-0.80, -0.80),
    # Straight at Y = -1.80 + inset (from X = -0.80 to +6.02),
    # Up right edge X = 6.02 to Y = 6.02, then back to X = -1.80 + inset.
    r = max(0.05, CURB_R - inset)
    edge = 6.00
    pts = []
    # Top-left to start of arc
    pts.append((ARC_CX - r, edge))
    # Arc from pi to 1.5*pi
    n_arc = 28
    for i in range(n_arc + 1):
        ang = math.pi + (0.5 * math.pi) * (i / n_arc)
        pts.append((ARC_CX + r * math.cos(ang), ARC_CY + r * math.sin(ang)))
    # Front-right corner & back-right corner
    pts.append((edge, ARC_CY - r))
    pts.append((edge, edge))
    return pts


def _make_extruded_poly(bm, pts_2d, z_bot, z_top):
    bot_verts = [bm.verts.new((x, y, z_bot)) for (x, y) in pts_2d]
    top_verts = [bm.verts.new((x, y, z_top)) for (x, y) in pts_2d]
    bm.faces.new(list(reversed(bot_verts)))
    bm.faces.new(top_verts)
    n = len(pts_2d)
    for i in range(n):
        jn = (i + 1) % n
        bm.faces.new([bot_verts[i], bot_verts[jn], top_verts[jn], top_verts[i]])


def build_cobble_base(mats, parent_col):
    col = bpy.data.collections.new("01_Cobble_Base")
    parent_col.children.link(col)

    # 1. Layered Cutaway Diorama Plinth Base (12.2m x 12.2m)
    bm_basalt = bmesh.new()
    # Bottom dark basalt chamfered footing skirt (Z = -0.88 .. -0.66)
    add_beveled_box(bm_basalt, (0.0, 0.0, -0.77), (12.20, 12.20, 0.22), bevel=0.03)
    # Recessed decorative horizontal molding band
    add_box(bm_basalt, (0.0, 0.0, -0.63), (12.06, 12.06, 0.06))
    make_mesh_obj("Plinth_Basalt_Skirt", bm_basalt, mats["plinth_basalt"], col)

    bm_sand = bmesh.new()
    # Main stratified sandstone/limestone masonry body (Z = -0.62 .. -0.06)
    add_beveled_box(bm_sand, (0.0, 0.0, -0.34), (12.02, 12.02, 0.56), bevel=0.02)
    # Upper stone coping lip framing the diorama edge (Z = -0.07 .. +0.015)
    for side in (-1, 1):
        add_beveled_box(bm_sand, (side * 6.04, 0.0, -0.025), (0.14, 12.16, 0.09), bevel=0.012)
        add_beveled_box(bm_sand, (0.0, side * 6.04, -0.025), (12.16, 0.14, 0.09), bevel=0.012)
    # Corner stone pilasters on the 4 cutaway plinth corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_beveled_box(bm_sand, (sx * 5.98, sy * 5.98, -0.36), (0.34, 0.34, 0.68), bevel=0.018)
    make_mesh_obj("Plinth_Sandstone_Core", bm_sand, mats["plinth_sandstone"], col)

    # Cutaway recessed Victorian cast-iron drainage culvert arch on front edge under the road
    bm_culv = bmesh.new()
    add_box(bm_culv, (-3.40, -6.02, -0.38), (0.64, 0.08, 0.36))
    for i in range(-3, 4):
        add_box(bm_culv, (-3.40 + i * 0.085, -6.05, -0.38), (0.022, 0.04, 0.32))
    make_mesh_obj("Plinth_Drain_Culvert", bm_culv, mats["cast_iron"], col)

    # 2. Full Cobblestone Street Surface (Z = -0.05 .. 0.00 across entire interior)
    # Subdivide finely so procedural bump and lighting interpolate smoothly
    bm_road = bmesh.new()
    add_box(bm_road, (0.0, 0.0, -0.025), (12.00, 12.00, 0.05))
    # Subtle individual accent curb gutter stones along road side of curb
    gutter_pts = sample_track_curve(CURB_R + 0.12, z=0.004, n_arc=26, start_ext=5.95, end_ext=5.95)
    for i in range(len(gutter_pts) - 1):
        p0, p1 = gutter_pts[i], gutter_pts[i + 1]
        mid = (p0 + p1) * 0.5
        d = p1 - p0
        seg_len = d.length
        ang = math.atan2(d.y, d.x)
        if seg_len > 0.05:
            add_beveled_box(bm_road, (mid.x, mid.y, 0.003), (seg_len * 0.94, 0.19, 0.016), bevel=0.004, rot_z=ang)
    make_mesh_obj("Cobblestone_Street", bm_road, mats["cobblestone"], col)

    # 3. Raised European Sidewalk Plaza (Z = 0.00 .. 0.16)
    bm_plaza = bmesh.new()
    poly_in = _build_sidewalk_polygon_2d(inset=0.14)
    _make_extruded_poly(bm_plaza, poly_in, 0.00, SIDEWALK_Z)
    make_mesh_obj("Sidewalk_Plaza_Paving", bm_plaza, mats["plaza_stone"], col)

    # 4. Crisp Beveled Granite Curb Blocks following the curved sidewalk border
    bm_curb = bmesh.new()
    curb_pts = sample_track_curve(CURB_R - 0.08, z=0.0, n_arc=24, start_ext=5.98, end_ext=5.98)
    for i in range(len(curb_pts) - 1):
        p0, p1 = curb_pts[i], curb_pts[i + 1]
        mid = (p0 + p1) * 0.5
        d = p1 - p0
        seg_len = d.length
        ang = math.atan2(d.y, d.x)
        if seg_len > 0.02:
            # Slightly overlap curb joints visually while keeping distinct stone blocks
            add_beveled_box(bm_curb, (mid.x, mid.y, SIDEWALK_Z * 0.5 + 0.004),
                            (seg_len * 0.985, 0.175, SIDEWALK_Z + 0.008), bevel=0.014, rot_z=ang)
    make_mesh_obj("Granite_Sidewalk_Curb", bm_curb, mats["granite_curb"], col)

    # 5. Embedded Recessed Twin Steel Streetcar Tram Rails (flush grooved rail + dark flange slot!)
    bm_slot = bmesh.new()
    bm_rail = bmesh.new()
    for offset in (-GAUGE_HALF, +GAUGE_HALF):
        r_rail = TRACK_R + offset
        pts = sample_track_curve(r_rail, z=0.0, n_arc=40, start_ext=6.00, end_ext=6.00)
        # Dark recessed groove channel & granite paving sleeper edges hugging each rail
        slot_prof = [
            (-0.068, 0.001), (0.068, 0.001),
            (0.068, 0.011), (-0.068, 0.011)
        ]
        extrude_profile_along_path(bm_slot, pts, slot_prof)

        # Twin lipped grooved girder tram rail: main running head + slim inner guard check-rail
        head_prof = [
            (-0.032, 0.002), (0.010, 0.002),
            (0.010, RAIL_TOP_Z), (-0.032, RAIL_TOP_Z)
        ]
        guard_prof = [
            (0.032, 0.002), (0.052, 0.002),
            (0.052, RAIL_TOP_Z - 0.002), (0.032, RAIL_TOP_Z - 0.002)
        ]
        # Flip guard lip to inner side of each rail for authentic wheel flange slot!
        if offset < 0:
            # Inner rail (closer to arc center, i.e., left of travel -> flange slot on outer/+right side)
            extrude_profile_along_path(bm_rail, pts, head_prof)
            extrude_profile_along_path(bm_rail, pts, guard_prof)
        else:
            # Outer rail -> mirror profile
            head_m = [(-x, z) for (x, z) in reversed(head_prof)]
            guard_m = [(-x, z) for (x, z) in reversed(guard_prof)]
            extrude_profile_along_path(bm_rail, pts, head_m)
            extrude_profile_along_path(bm_rail, pts, guard_m)

    make_mesh_obj("Tram_Rail_Groove_Slots", bm_slot, mats["cast_iron"], col)
    make_mesh_obj("Tram_Steel_Rails", bm_rail, mats["steel_rail"], col)

    # 6. Cast-Iron Storm Drain Grates recessed along the sidewalk gutter
    bm_grate = bmesh.new()
    for gx, gy, rot in [(-1.94, 2.2, 0.0), (-1.94, -0.5, 0.0), (1.4, -1.94, math.pi / 2)]:
        add_box(bm_grate, (gx, gy, 0.006), (0.22, 0.42, 0.014), rot_z=rot)
        for k in range(-4, 5):
            dx = k * 0.042 * math.sin(rot)
            dy = k * 0.042 * math.cos(rot)
            add_box(bm_grate, (gx + dx, gy + dy, 0.013), (0.18, 0.016, 0.006), rot_z=rot)
    make_mesh_obj("Street_Drain_Grates", bm_grate, mats["cast_iron"], col)

    return col
