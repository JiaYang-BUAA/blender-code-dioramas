"""Pure bmesh geometry helpers for Diorama #17 (Oak Tree Bakery).
All geometry is built directly with bmesh + bpy.data.meshes.new + bpy.data.objects.new.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


def link_mesh_object(name, bm, mat_list=None, collection=None, location=(0.0, 0.0, 0.0)):
    """Finalize a bmesh into a Blender mesh object and link it to the scene."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if mat_list:
        for m in mat_list:
            mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    if collection is None:
        bpy.context.scene.collection.objects.link(obj)
    else:
        collection.objects.link(obj)
    return obj


def _set_faces_props(faces, mat_idx=0, smooth=True):
    for f in faces:
        if f.is_valid:
            f.material_index = mat_idx
            f.smooth = smooth


def add_box(bm, center=(0, 0, 0), size=(1, 1, 1), rot=(0, 0, 0), mat_idx=0, smooth=False, bevel=0.0):
    """Add an oriented box (optionally beveled) into bm with guaranteed material assignment on all faces."""
    prev_faces = set(bm.faces)
    mat = (
        Matrix.Translation(Vector(center))
        @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = res["verts"]
    vset = set(verts)
    if bevel > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        bres = bmesh.ops.bevel(
            bm, geom=edges, offset=bevel, offset_type='OFFSET',
            segments=2, profile=0.5, affect='EDGES', clamp_overlap=True
        )
        verts = list((vset | set(bres["verts"])))
    new_faces = [f for f in bm.faces if f not in prev_faces and f.is_valid]
    _set_faces_props(new_faces, mat_idx=mat_idx, smooth=smooth)
    return [v for v in verts if v.is_valid], new_faces


def add_cylinder(bm, p0, p1, r0, r1=None, segments=16, mat_idx=0, smooth=True, cap_ends=True):
    """Add a tapered cylinder/cone spanning from p0 to p1."""
    if r1 is None:
        r1 = r0
    v0 = Vector(p0)
    v1 = Vector(p1)
    axis = v1 - v0
    length = axis.length
    if length < 1e-6:
        return [], []
    mid = (v0 + v1) * 0.5
    z_axis = Vector((0, 0, 1))
    q = z_axis.rotation_difference(axis.normalized())
    mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segments,
        radius1=r0, radius2=r1, depth=length, matrix=mat
    )
    verts = res["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    _set_faces_props(faces, mat_idx=mat_idx, smooth=smooth)
    return verts, faces


def add_uv_sphere(bm, center=(0, 0, 0), radius=(1, 1, 1), u_seg=16, v_seg=12, rot=(0, 0, 0), mat_idx=0, smooth=True):
    """Add an ellipsoid/sphere with independent XYZ radii."""
    if isinstance(radius, (int, float)):
        rx = ry = rz = float(radius)
    else:
        rx, ry, rz = radius
    mat = (
        Matrix.Translation(Vector(center))
        @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        @ Matrix.Diagonal((rx, ry, rz, 1.0))
    )
    res = bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0, matrix=mat)
    verts = res["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    _set_faces_props(faces, mat_idx=mat_idx, smooth=smooth)
    return verts, faces


def add_icosphere(bm, center=(0, 0, 0), radius=(1, 1, 1), subdivisions=2, rot=(0, 0, 0), mat_idx=0, smooth=False):
    """Add a faceted or smooth icosphere."""
    if isinstance(radius, (int, float)):
        rx = ry = rz = float(radius)
    else:
        rx, ry, rz = radius
    mat = (
        Matrix.Translation(Vector(center))
        @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        @ Matrix.Diagonal((rx, ry, rz, 1.0))
    )
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0, matrix=mat)
    verts = res["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    _set_faces_props(faces, mat_idx=mat_idx, smooth=smooth)
    return verts, faces


def add_swept_tube(
    bm, points, radii, segments=12, mat_idx=0, smooth=True,
    cap_start=True, cap_end=True, furrow_amp=0.0, furrow_freq=5, twist=0.0,
    squash_z=1.0, seed_phase=0.0
):
    """Sweep an organic circular/furrowed cross-section along a 3D polyline.
    Uses parallel-transport frames to prevent twist kinks.
    """
    pts = [Vector(p) for p in points]
    n = len(pts)
    if n < 2:
        return [], []
    if isinstance(radii, (int, float)):
        rads = [float(radii)] * n
    else:
        rads = list(radii)

    # Parallel-transport Frenet-free frames
    tangents = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-6:
            t = Vector((0, 0, 1))
        else:
            t.normalize()
        tangents.append(t)

    # Initial normal
    up_ref = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.92 else Vector((1, 0, 0))
    normal = tangents[0].cross(up_ref).normalized()
    binormal = tangents[0].cross(normal).normalized()

    rings = []
    all_verts = []
    for i in range(n):
        if i > 0:
            rot_q = tangents[i - 1].rotation_difference(tangents[i])
            normal = (rot_q @ normal).normalized()
            binormal = tangents[i].cross(normal).normalized()

        t_frac = i / max(1, n - 1)
        twist_ang = twist * t_frac + seed_phase
        r_base = max(0.002, rads[i])
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            r = r_base
            if furrow_amp > 0.0:
                f1 = math.sin(ang * furrow_freq + twist_ang * 1.4 + t_frac * 4.5)
                f2 = 0.45 * math.cos(ang * (furrow_freq * 2 - 1) - twist_ang * 0.9 + t_frac * 7.0)
                r *= (1.0 + furrow_amp * (f1 + f2))
            ca = math.cos(ang + twist_ang)
            sa = math.sin(ang + twist_ang) * squash_z
            pos = pts[i] + (normal * ca + binormal * sa) * r
            v = bm.verts.new(pos)
            ring.append(v)
            all_verts.append(v)
        rings.append(ring)

    created_faces = []
    for i in range(n - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for s in range(segments):
            s_next = (s + 1) % segments
            try:
                f = bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
                f.material_index = mat_idx
                f.smooth = smooth
                created_faces.append(f)
            except ValueError:
                pass

    if cap_start and len(rings[0]) >= 3:
        try:
            f = bm.faces.new(list(reversed(rings[0])))
            f.material_index = mat_idx
            f.smooth = smooth
            created_faces.append(f)
        except ValueError:
            pass

    if cap_end and len(rings[-1]) >= 3:
        try:
            f = bm.faces.new(rings[-1])
            f.material_index = mat_idx
            f.smooth = smooth
            created_faces.append(f)
        except ValueError:
            pass

    return all_verts, created_faces


def add_textured_sign_board(
    bm, center, width, height, thickness, yaw=0.0, pitch=0.0, roll=0.0,
    face_mat_idx=1, edge_mat_idx=0, double_sided=True
):
    """Add a cleanly UV-mapped wooden sign panel with zero mirror flip or upside-down text.
    Front face faces local -Y (outward normal -Y when yaw=pitch=roll=0).
    """
    uv_layer = bm.loops.layers.uv.verify()
    rot_m = Euler((pitch, roll, yaw), 'XYZ').to_matrix().to_4x4()
    xform = Matrix.Translation(Vector(center)) @ rot_m

    hw = width * 0.5
    hh = height * 0.5
    ht = thickness * 0.5

    # Local corners
    # Front (-Y): BL, BR, TR, TL
    f_bl = bm.verts.new(xform @ Vector((-hw, -ht, -hh)))
    f_br = bm.verts.new(xform @ Vector((+hw, -ht, -hh)))
    f_tr = bm.verts.new(xform @ Vector((+hw, -ht, +hh)))
    f_tl = bm.verts.new(xform @ Vector((-hw, -ht, +hh)))

    # Back (+Y): viewed from +Y, viewer-left is +X, viewer-right is -X
    b_bl = bm.verts.new(xform @ Vector((+hw, +ht, -hh)))
    b_br = bm.verts.new(xform @ Vector((-hw, +ht, -hh)))
    b_tr = bm.verts.new(xform @ Vector((-hw, +ht, +hh)))
    b_tl = bm.verts.new(xform @ Vector((+hw, +ht, +hh)))

    # Front face (normal -Y)
    f_front = bm.faces.new((f_bl, f_br, f_tr, f_tl))
    f_front.material_index = face_mat_idx
    f_front.smooth = False
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f_front.loops, uvs):
        loop[uv_layer].uv = uv

    # Back face (normal +Y)
    f_back = bm.faces.new((b_bl, b_br, b_tr, b_tl))
    f_back.material_index = face_mat_idx if double_sided else edge_mat_idx
    f_back.smooth = False
    for loop, uv in zip(f_back.loops, uvs):
        loop[uv_layer].uv = uv

    # Four rim sides
    side_quads = [
        (b_br, f_bl, f_tl, b_tr),  # Left (-X)
        (f_br, b_bl, b_tl, f_tr),  # Right (+X)
        (f_tl, f_tr, b_tl, b_tr),  # Top (+Z)
        (b_br, b_bl, f_br, f_bl),  # Bottom (-Z)
    ]
    for q in side_quads:
        try:
            sf = bm.faces.new(q)
            sf.material_index = edge_mat_idx
            sf.smooth = False
        except ValueError:
            pass


def add_torus_ring(bm, center, major_r, minor_r, maj_seg=24, min_seg=10, rot=(0, 0, 0), mat_idx=0, smooth=True):
    """Add a closed torus ring in bmesh."""
    xform = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    rings = []
    for i in range(maj_seg):
        a = 2.0 * math.pi * i / maj_seg
        ca, sa = math.cos(a), math.sin(a)
        c_pt = Vector((major_r * ca, major_r * sa, 0.0))
        rad_dir = Vector((ca, sa, 0.0))
        z_dir = Vector((0.0, 0.0, 1.0))
        ring = []
        for j in range(min_seg):
            b = 2.0 * math.pi * j / min_seg
            p = c_pt + rad_dir * (minor_r * math.cos(b)) + z_dir * (minor_r * math.sin(b))
            ring.append(bm.verts.new(xform @ p))
        rings.append(ring)
    for i in range(maj_seg):
        r0 = rings[i]
        r1 = rings[(i + 1) % maj_seg]
        for j in range(min_seg):
            j1 = (j + 1) % min_seg
            f = bm.faces.new((r0[j], r1[j], r1[j1], r0[j1]))
            f.material_index = mat_idx
            f.smooth = smooth
