import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
FLOOR_Z = 0.03


def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col=None):
    target = col if col is not None else bpy.context.scene.collection
    if obj.name not in target.objects:
        target.objects.link(obj)
    return obj


def set_smooth(mesh, smooth=True):
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def make_obj_from_bm(name, bm, mat=None, col=None, smooth=False, loc=(0, 0, 0), rot=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        set_smooth(mesh, True)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        if isinstance(mat, list):
            for m in mat:
                obj.data.materials.append(m)
        else:
            obj.data.materials.append(mat)
    link_obj(obj, col)
    return obj


def add_beveled_box_to_bm(bm, size, center=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, segments=2, mat_idx=0):
    sx, sy, sz = size
    mat_t = Matrix.Translation(center) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_t)
    verts = res["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        b_res = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            offset_type='OFFSET',
            segments=segments,
            profile=0.5,
            affect='EDGES',
            clamp_overlap=True,
        )
        verts = [v for v in b_res["verts"] if v.is_valid]
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = mat_idx
    return verts


def make_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.0, segments=2, col=None, smooth=False):
    bm = bmesh.new()
    add_beveled_box_to_bm(bm, size, center=(0, 0, 0), rot=(0, 0, 0), bevel=bevel, segments=segments)
    return make_obj_from_bm(name, bm, mat=mat, col=col, smooth=smooth, loc=loc, rot=rot)


def make_cyl(name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), r2=None, verts=24, mat=None, bevel=0.0, col=None, smooth=True):
    bm = bmesh.new()
    radius2 = radius if r2 is None else r2
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=verts,
        radius1=radius,
        radius2=radius2,
        depth=depth,
    )
    if bevel > 0.0:
        # bevel top & bottom cap rings
        edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, offset_type='OFFSET', segments=2, affect='EDGES', clamp_overlap=True)
    return make_obj_from_bm(name, bm, mat=mat, col=col, smooth=smooth, loc=loc, rot=rot)


def make_sphere(name, radius, loc=(0, 0, 0), scale=(1, 1, 1), u_segs=24, v_segs=16, mat=None, col=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=radius)
    if scale != (1, 1, 1):
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    return make_obj_from_bm(name, bm, mat=mat, col=col, smooth=smooth, loc=loc)


def add_tube_to_bm(bm, points, radius, verts=12, closed=False, cap_ends=True, mat_idx=0):
    """Sweep a circular tube of given radius along a sequence of 3D Vector/tuple points."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    if n < 2:
        return []
    rings = []
    prev_nrm = None
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized() if not closed else (pts[1] - pts[-1]).normalized()
        elif i == n - 1:
            tang = (pts[-1] - pts[-2]).normalized() if not closed else (pts[0] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 0, 1))
        if prev_nrm is None:
            ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
            nrm = tang.cross(ref).normalized()
        else:
            # Parallel transport to avoid twisting
            nrm = (prev_nrm - tang * prev_nrm.dot(tang))
            if nrm.length < 1e-6:
                ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
                nrm = tang.cross(ref).normalized()
            else:
                nrm.normalize()
        binrm = tang.cross(nrm).normalized()
        prev_nrm = nrm
        r = radius[i] if isinstance(radius, (list, tuple)) else radius
        ring = []
        for k in range(verts):
            ang = 2.0 * math.pi * k / verts
            v_pos = p + (nrm * math.cos(ang) + binrm * math.sin(ang)) * r
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)

    ring_count = len(rings)
    segs = ring_count if closed else ring_count - 1
    for i in range(segs):
        r0 = rings[i]
        r1 = rings[(i + 1) % ring_count]
        for k in range(verts):
            k2 = (k + 1) % verts
            try:
                f = bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
                f.material_index = mat_idx
            except ValueError:
                pass
    if cap_ends and not closed:
        try:
            f0 = bm.faces.new(list(reversed(rings[0])))
            f0.material_index = mat_idx
        except ValueError:
            pass
        try:
            f1 = bm.faces.new(rings[-1])
            f1.material_index = mat_idx
        except ValueError:
            pass
    return rings


def make_tube(name, points, radius, verts=12, mat=None, closed=False, cap_ends=True, col=None, smooth=True):
    bm = bmesh.new()
    add_tube_to_bm(bm, points, radius, verts=verts, closed=closed, cap_ends=cap_ends)
    return make_obj_from_bm(name, bm, mat=mat, col=col, smooth=smooth)


def make_textured_plane(name, width, height, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col=None, double_sided_thickness=0.0, back_mat=None):
    """
    Create a UV-mapped quad in local XZ facing -Y (normal=(0,-1,0)):
    (-w/2, 0, -h/2) -> (0,0), (+w/2, 0, -h/2) -> (1,0),
    (+w/2, 0, +h/2) -> (1,1), (-w/2, 0, +h/2) -> (0,1).
    Rotate rot_z=-pi/2 to face -X (monitor facing user at desk).
    Rotate rot_x=-pi/2 to face +Z (rug/print lying flat).
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    f.material_index = 0
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv

    mats = [mat]
    if double_sided_thickness > 0.0:
        d = double_sided_thickness
        b0 = bm.verts.new((-hw, d, -hh))
        b1 = bm.verts.new((hw, d, -hh))
        b2 = bm.verts.new((hw, d, hh))
        b3 = bm.verts.new((-hw, d, hh))
        b_idx = 1 if back_mat is not None else 0
        if back_mat is not None:
            mats.append(back_mat)
        for quad in [
            (b3, b2, b1, b0),
            (v0, b0, b1, v1),
            (v1, b1, b2, v2),
            (v2, b2, b3, v3),
            (v3, b3, b0, v0),
        ]:
            fb = bm.faces.new(quad)
            fb.material_index = b_idx
            for loop in fb.loops:
                loop[uv_layer].uv = (0.05, 0.05)

    return make_obj_from_bm(name, bm, mat=mats if len(mats) > 1 else mat, col=col, smooth=False, loc=loc, rot=rot)


# ============================================================
# MATERIAL LIBRARY (Blender 5.2 Cycles Compatible)
# ============================================================

def _new_mat(name):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (250, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _add_wood_shader(name, col_a, col_b, roughness=0.42, scale=4.0, stretch=(1.0, 8.0, 1.0), bump_str=0.08, coat=0.08):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    noise.inputs["Distortion"].default_value = 0.85
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (*col_a, 1.0)
    mix.inputs[7].default_value = (*col_b, 1.0)
    nt.links.new(noise.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.25

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _add_simple_mat(name, color, roughness=0.5, metallic=0.0, coat=0.0, noise_bump=0.0, noise_scale=30.0, emission=None, emission_strength=0.0):
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if noise_bump > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = noise_scale
        n.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = noise_bump
        bump.inputs["Distance"].default_value = 0.006
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def load_image_cached(filename):
    path = filename if os.path.isabs(filename) else os.path.join(TEX_DIR, filename)
    img_name = os.path.basename(path)
    if img_name in bpy.data.images:
        img = bpy.data.images[img_name]
        img.reload()
        return img
    img = bpy.data.images.load(path)
    return img


def make_image_mat(name, filename, roughness=0.45, emission_strength=0.0, use_alpha=False, translucent=0.0, bump_strength=0.0):
    mat, nt, bsdf, out = _new_mat(name)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image_cached(filename)
    tex.extension = 'CLIP'
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness

    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.004
        nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if use_alpha:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])

    if translucent > 0.0:
        trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
        nt.links.new(tex.outputs["Color"], trans.inputs["Color"])
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        mix_sh.inputs["Fac"].default_value = translucent
        nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
        if use_alpha:
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            mix_a = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(tex.outputs["Alpha"], mix_a.inputs["Fac"])
            nt.links.new(tr.outputs["BSDF"], mix_a.inputs[1])
            nt.links.new(mix_sh.outputs["Shader"], mix_a.inputs[2])
            nt.links.new(mix_a.outputs["Shader"], out.inputs["Surface"])
        else:
            nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_material_library():
    M = {}

    # Architecture & Woods
    M["plinth_espresso"] = _add_wood_shader("PlinthEspresso", (0.045, 0.032, 0.025), (0.075, 0.052, 0.038), roughness=0.35, scale=5.0, coat=0.15)
    M["plinth_brass"] = _add_simple_mat("PlinthBrass", (0.78, 0.56, 0.24), roughness=0.28, metallic=0.92)
    M["exterior_slate"] = _add_simple_mat("ExteriorSlate", (0.065, 0.070, 0.082), roughness=0.68, noise_bump=0.06, noise_scale=18.0)
    M["roof_metal"] = _add_simple_mat("RoofStandingSeam", (0.07, 0.078, 0.092), roughness=0.40, metallic=0.65)

    # Oak floor plank tone variations
    M["oak_floor_1"] = _add_wood_shader("OakFloor1", (0.29, 0.175, 0.095), (0.20, 0.115, 0.060), roughness=0.36, scale=4.2, stretch=(6.0, 1.0, 1.0), bump_str=0.07, coat=0.12)
    M["oak_floor_2"] = _add_wood_shader("OakFloor2", (0.24, 0.145, 0.078), (0.17, 0.098, 0.052), roughness=0.38, scale=4.8, stretch=(6.0, 1.0, 1.0), bump_str=0.07, coat=0.10)
    M["oak_floor_3"] = _add_wood_shader("OakFloor3", (0.34, 0.215, 0.120), (0.24, 0.142, 0.076), roughness=0.34, scale=3.9, stretch=(6.0, 1.0, 1.0), bump_str=0.06, coat=0.14)

    # Warm cream plaster wall (+Y)
    M["cream_plaster"] = _add_simple_mat("CreamPlaster", (0.74, 0.67, 0.56), roughness=0.78, noise_bump=0.11, noise_scale=14.0)
    M["dark_baseboard"] = _add_wood_shader("DarkBaseboard", (0.085, 0.058, 0.042), (0.055, 0.036, 0.025), roughness=0.42, scale=6.0)

    # Exposed warm red-brown aged brick (+X wall) with per-brick vertex color variation
    mat, nt, bsdf, _ = _new_mat("ExposedBrick")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "BrickTint"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 28.0
    n.inputs["Detail"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs[0].default_value = 0.22
    nt.links.new(attr.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (0.14, 0.065, 0.048, 1.0)
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.82
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    M["exposed_brick"] = mat
    M["brick_mortar"] = _add_simple_mat("BrickMortar", (0.36, 0.31, 0.26), roughness=0.92, noise_bump=0.15, noise_scale=35.0)

    # Heavy Cedar Rafters & Ceiling Planks
    M["cedar_rafter"] = _add_wood_shader("CedarRafter", (0.20, 0.112, 0.062), (0.125, 0.068, 0.036), roughness=0.52, scale=3.5, stretch=(1.0, 7.0, 1.0), bump_str=0.14, coat=0.04)
    M["cedar_plank"] = _add_wood_shader("CedarPlank", (0.27, 0.160, 0.088), (0.18, 0.102, 0.056), roughness=0.48, scale=4.0, stretch=(7.0, 1.0, 1.0), bump_str=0.10, coat=0.05)

    # Walnut furniture & oak shelves (rich deep American walnut for luxury desk contrast)
    M["walnut_hero"] = _add_wood_shader("WalnutHero", (0.105, 0.048, 0.022), (0.052, 0.024, 0.011), roughness=0.28, scale=4.5, stretch=(1.0, 6.0, 1.0), bump_str=0.06, coat=0.24)
    M["oak_shelf"] = _add_wood_shader("OakShelf", (0.31, 0.195, 0.102), (0.21, 0.130, 0.068), roughness=0.35, scale=4.5, stretch=(1.0, 6.0, 1.0), bump_str=0.05, coat=0.12)
    M["butcher_dark"] = _add_wood_shader("ButcherDark", (0.11, 0.058, 0.032), (0.065, 0.034, 0.018), roughness=0.36, scale=5.5, stretch=(5.0, 1.0, 1.0), bump_str=0.07, coat=0.16)
    M["crate_wood"] = _add_wood_shader("CrateWood", (0.28, 0.175, 0.095), (0.18, 0.11, 0.058), roughness=0.66, scale=5.0, bump_str=0.15, coat=0.0)

    # Metals
    M["matte_black_metal"] = _add_simple_mat("MatteBlackMetal", (0.032, 0.034, 0.038), roughness=0.38, metallic=0.85, noise_bump=0.02, noise_scale=60.0)
    M["anodized_slate"] = _add_simple_mat("AnodizedSlate", (0.075, 0.082, 0.096), roughness=0.28, metallic=0.88)
    M["brushed_steel"] = _add_simple_mat("BrushedSteel", (0.64, 0.66, 0.68), roughness=0.26, metallic=0.96, noise_bump=0.02, noise_scale=80.0)
    M["chrome"] = _add_simple_mat("Chrome", (0.88, 0.89, 0.91), roughness=0.08, metallic=1.0)
    M["warm_brass"] = _add_simple_mat("WarmBrass", (0.82, 0.58, 0.22), roughness=0.22, metallic=0.95)
    M["dark_bronze"] = _add_simple_mat("DarkBronze", (0.10, 0.080, 0.064), roughness=0.34, metallic=0.88)
    M["camera_silver"] = _add_simple_mat("CameraSilver", (0.76, 0.77, 0.79), roughness=0.20, metallic=0.95)
    M["camera_body_black"] = _add_simple_mat("CameraBodyBlack", (0.018, 0.019, 0.022), roughness=0.44, metallic=0.22, noise_bump=0.08, noise_scale=180.0)
    M["camera_red_ring"] = _add_simple_mat("CameraRedRing", (0.78, 0.045, 0.038), roughness=0.24, metallic=0.45)
    M["camera_gold_ring"] = _add_simple_mat("CameraGoldRing", (0.88, 0.66, 0.18), roughness=0.20, metallic=0.92)
    M["telephoto_white"] = _add_simple_mat("TelephotoWhite", (0.66, 0.64, 0.60), roughness=0.30, metallic=0.14, coat=0.22)

    # Glass & Transmissive Materials
    # 1. Skylight architectural glass (shadow-transparent so moonlight streams cleanly!)
    mat, nt, bsdf, out = _new_mat("SkylightGlass")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.88, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.48
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.94, 0.96, 1.0, 1.0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    M["skylight_glass"] = mat

    # 2. Ribbed frosted divider glass
    mat, nt, bsdf, out = _new_mat("RibbedFrostedGlass")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["IOR"].default_value = 1.50
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.82
    M["ribbed_glass"] = mat

    # 3. Clear cabinet/turntable acrylic glass (shadow-transparent so interior LEDs & items pop)
    mat, nt, bsdf, out = _new_mat("ClearCabinetGlass")
    bsdf.inputs["Base Color"].default_value = (0.90, 0.95, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.94
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    # Let shadow and diffuse rays pass cleanly so lenses inside dry cabinet are super clear
    math_or = nt.nodes.new("ShaderNodeMath")
    math_or.operation = 'MAXIMUM'
    nt.links.new(lp.outputs["Is Shadow Ray"], math_or.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], math_or.inputs[1])
    nt.links.new(math_or.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    M["cabinet_glass"] = mat

    # 4. Coated camera lens optical glass (deep sapphire-emerald reflective coating)
    mat, nt, bsdf, _ = _new_mat("LensOpticalGlass")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.14, 0.24, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["Metallic"].default_value = 0.15
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.02
        bsdf.inputs["Coat Tint"].default_value = (0.32, 0.82, 0.96, 1.0)
    M["lens_glass"] = mat

    # 5. Amber chemical glass bottle
    mat, nt, bsdf, _ = _new_mat("AmberGlass")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.14, 0.025, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["IOR"].default_value = 1.52
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.85
    M["amber_glass"] = mat

    # 6. Darkroom tray chemical liquid (glossy gently rippled translucent fluid)
    mat, nt, bsdf, _ = _new_mat("TrayLiquid")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.85, 0.88, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 14.0
    n.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    M["tray_liquid"] = mat

    # Fabrics, Leather, Ceramics, Plastics
    M["blackout_curtain"] = _add_simple_mat("BlackoutCurtain", (0.022, 0.022, 0.026), roughness=0.92, noise_bump=0.06, noise_scale=75.0)
    M["tan_leather"] = _add_simple_mat("TanLeather", (0.34, 0.145, 0.058), roughness=0.38, coat=0.16, noise_bump=0.07, noise_scale=95.0)
    M["felt_deskmat"] = _add_simple_mat("FeltDeskMat", (0.034, 0.038, 0.046), roughness=0.94, noise_bump=0.09, noise_scale=140.0)
    M["darkroom_cabinet"] = _add_simple_mat("DarkroomCabinet", (0.065, 0.068, 0.074), roughness=0.50, noise_bump=0.03, noise_scale=40.0)
    M["rubber_mat"] = _add_simple_mat("RubberMat", (0.040, 0.040, 0.044), roughness=0.80, noise_bump=0.12, noise_scale=95.0)
    M["tray_charcoal"] = _add_simple_mat("TrayCharcoal", (0.055, 0.058, 0.064), roughness=0.28, coat=0.22)
    M["tray_burgundy"] = _add_simple_mat("TrayBurgundy", (0.32, 0.045, 0.045), roughness=0.26, coat=0.24)
    M["tray_cream"] = _add_simple_mat("TrayCream", (0.72, 0.68, 0.60), roughness=0.28, coat=0.20)
    M["ceramic_cream"] = _add_simple_mat("CeramicCream", (0.72, 0.68, 0.60), roughness=0.34, coat=0.24, noise_bump=0.03, noise_scale=50.0)
    M["terracotta"] = _add_simple_mat("Terracotta", (0.48, 0.18, 0.095), roughness=0.72, noise_bump=0.08, noise_scale=45.0)
    M["soil_dark"] = _add_simple_mat("SoilDark", (0.06, 0.042, 0.028), roughness=0.95, noise_bump=0.28, noise_scale=60.0)

    # Foliage greens (rich deep tropical botanical green!)
    M["leaf_monstera"] = _add_simple_mat("LeafMonstera", (0.028, 0.135, 0.038), roughness=0.28, coat=0.30, noise_bump=0.04, noise_scale=35.0)
    M["leaf_ivy_dark"] = _add_simple_mat("LeafIvyDark", (0.032, 0.130, 0.044), roughness=0.34, coat=0.18)
    M["leaf_ivy_light"] = _add_simple_mat("LeafIvyLight", (0.085, 0.225, 0.068), roughness=0.34, coat=0.16)
    M["plant_stem"] = _add_simple_mat("PlantStem", (0.045, 0.115, 0.035), roughness=0.55)

    # Mechanical Keyboard Keycaps & Accents
    M["keycap_cream"] = _add_simple_mat("KeycapCream", (0.76, 0.70, 0.58), roughness=0.40)
    M["keycap_charcoal"] = _add_simple_mat("KeycapCharcoal", (0.08, 0.088, 0.105), roughness=0.40)
    M["keycap_coral"] = _add_simple_mat("KeycapCoral", (0.76, 0.18, 0.085), roughness=0.36)
    M["cable_coil"] = _add_simple_mat("CableCoil", (0.72, 0.20, 0.10), roughness=0.52, noise_bump=0.08, noise_scale=120.0)
    M["speaker_kevlar"] = _add_simple_mat("SpeakerKevlar", (0.76, 0.48, 0.08), roughness=0.42, noise_bump=0.12, noise_scale=120.0)
    M["vinyl_disc"] = _add_simple_mat("VinylDisc", (0.015, 0.015, 0.018), roughness=0.14, coat=0.60, noise_bump=0.04, noise_scale=220.0)
    M["bike_teal"] = _add_simple_mat("BikeTealCarbon", (0.035, 0.24, 0.28), roughness=0.18, metallic=0.72, coat=0.72)
    M["bike_tire"] = _add_simple_mat("BikeTire", (0.028, 0.028, 0.032), roughness=0.72)
    M["bike_tanwall"] = _add_simple_mat("BikeTanwall", (0.46, 0.29, 0.14), roughness=0.65)
    M["coffee_crema"] = _add_simple_mat("CoffeeCrema", (0.26, 0.13, 0.05), roughness=0.16, coat=0.45)

    # Book spine & packaging accent colors
    M["book_navy"] = _add_simple_mat("BookNavy", (0.07, 0.115, 0.22), roughness=0.65)
    M["book_rust"] = _add_simple_mat("BookRust", (0.50, 0.14, 0.085), roughness=0.65)
    M["book_ochre"] = _add_simple_mat("BookOchre", (0.64, 0.41, 0.10), roughness=0.65)
    M["book_cream"] = _add_simple_mat("BookCream", (0.76, 0.72, 0.64), roughness=0.72)
    M["book_olive"] = _add_simple_mat("BookOlive", (0.16, 0.22, 0.12), roughness=0.68)
    M["kodak_yellow"] = _add_simple_mat("KodakYellow", (0.86, 0.56, 0.04), roughness=0.35)
    M["fuji_green"] = _add_simple_mat("FujiGreen", (0.04, 0.34, 0.14), roughness=0.35)
    M["photo_paper_white"] = _add_simple_mat("PhotoPaperWhite", (0.84, 0.80, 0.74), roughness=0.42)

    # Emissive Materials (calibrated under AgX so ruby stays saturated ruby instead of clipping white!)
    M["ruby_safelight_glow"] = _add_simple_mat("RubySafelightGlow", (0.90, 0.012, 0.008), roughness=0.22, emission=(1.0, 0.015, 0.008), emission_strength=6.8)
    M["enlarger_paper_glow"] = _add_simple_mat("EnlargerPaperGlow", (0.92, 0.78, 0.68), roughness=0.30, emission=(1.0, 0.24, 0.10), emission_strength=1.4)
    M["edison_filament"] = _add_simple_mat("EdisonFilament", (1.0, 0.68, 0.26), roughness=0.10, emission=(1.0, 0.58, 0.18), emission_strength=24.0)
    M["edison_glass"] = _add_simple_mat("EdisonGlass", (1.0, 0.80, 0.52), roughness=0.06, emission=(1.0, 0.60, 0.20), emission_strength=1.8)
    M["warm_led_strip"] = _add_simple_mat("WarmLedStrip", (1.0, 0.72, 0.34), roughness=0.20, emission=(1.0, 0.62, 0.24), emission_strength=6.0)
    M["cool_led_strip"] = _add_simple_mat("CoolLedStrip", (0.82, 0.92, 1.0), roughness=0.20, emission=(0.76, 0.90, 1.0), emission_strength=2.2)
    M["twilight_sky_glow"] = _add_simple_mat("TwilightSkyGlow", (0.10, 0.22, 0.54), roughness=0.90, emission=(0.18, 0.42, 0.95), emission_strength=3.8)
    M["dac_tube_glow"] = _add_simple_mat("DacTubeGlow", (1.0, 0.46, 0.10), roughness=0.12, emission=(1.0, 0.42, 0.08), emission_strength=12.0)

    # Image-Textured Materials (PIL generated!)
    M["screen_lightroom"] = make_image_mat("ScreenLightroom", "screen_lightroom.png", roughness=0.14, emission_strength=2.2)
    M["screen_code_3d"] = make_image_mat("ScreenCode3D", "screen_code_3d.png", roughness=0.14, emission_strength=2.1)
    M["dry_cabinet_lcd"] = make_image_mat("DryCabinetLCD", "dry_cabinet_lcd.png", roughness=0.12, emission_strength=3.6)
    M["darkroom_timer"] = make_image_mat("DarkroomTimerFace", "darkroom_timer.png", roughness=0.22, emission_strength=1.6)
    # Rich deepened woven rug (subtle gamma darkening so cream doesn't wash out under moonlight)
    rug_mat = make_image_mat("WovenRug", "woven_rug.png", roughness=0.92, bump_strength=0.18)
    rnt = rug_mat.node_tree
    r_tex = next(n for n in rnt.nodes if n.type == 'TEX_IMAGE')
    r_bsdf = next(n for n in rnt.nodes if n.type == 'BSDF_PRINCIPLED')
    r_gam = rnt.nodes.new("ShaderNodeGamma")
    r_gam.inputs["Gamma"].default_value = 1.38
    rnt.links.new(r_tex.outputs["Color"], r_gam.inputs["Color"])
    rnt.links.new(r_gam.outputs["Color"], r_bsdf.inputs["Base Color"])
    M["woven_rug"] = rug_mat
    M["film_strip"] = make_image_mat("FilmNegativeStrip", "film_negative_strip.png", roughness=0.16, use_alpha=True, translucent=0.45)

    for i in range(1, 7):
        M[f"print_bw_{i:02d}"] = make_image_mat(f"PrintBW_{i:02d}", f"print_bw_{i:02d}.png", roughness=0.24, translucent=0.06)
    for i in range(1, 5):
        M[f"gallery_{i:02d}"] = make_image_mat(f"GalleryPrint_{i:02d}", f"gallery_{i:02d}.png", roughness=0.26)
    for i in range(1, 4):
        M[f"vinyl_{i:02d}"] = make_image_mat(f"VinylCover_{i:02d}", f"vinyl_{i:02d}.png", roughness=0.35)
    M["label_dev"] = make_image_mat("LabelDev", "label_dev.png", roughness=0.55)
    M["label_stop"] = make_image_mat("LabelStop", "label_stop.png", roughness=0.55)
    M["label_fix"] = make_image_mat("LabelFix", "label_fix.png", roughness=0.55)

    return M
