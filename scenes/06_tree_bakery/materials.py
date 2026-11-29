"""Rich procedural & PIL-textured Cycles PBR materials for Diorama #17 (Oak Tree Bakery).
Blender 5.2 compatible Principled BSDF sockets.
"""
import os
import bpy

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


def _new_mat(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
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


def _mix_rgba(nt, fac_sock, col_a, col_b, loc=(-120, 120)):
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.location = loc
    if fac_sock is not None:
        nt.links.new(fac_sock, mix.inputs[0])
    if isinstance(col_a, (tuple, list)):
        mix.inputs[6].default_value = col_a
    else:
        nt.links.new(col_a, mix.inputs[6])
    if isinstance(col_b, (tuple, list)):
        mix.inputs[7].default_value = col_b
    else:
        nt.links.new(col_b, mix.inputs[7])
    return mix


def _make_simple_pbr(name, color, roughness=0.55, metallic=0.0, coat=0.0, sss=0.0, bump_scale=18.0, bump_strength=0.08):
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.22
    if sss > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Scale"].default_value = 0.03
    if bump_strength > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.03
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_bark_moss_mat(name="Oak_Bark_Mossy"):
    """Warm furrowed chestnut oak bark with emerald moss patches on upward-facing crevices."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Stretched vertical bark furrow noise
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (2.6, 2.6, 0.55)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    bark_noise = nt.nodes.new("ShaderNodeTexNoise")
    bark_noise.inputs["Scale"].default_value = 4.5
    bark_noise.inputs["Detail"].default_value = 10.0
    bark_noise.inputs["Roughness"].default_value = 0.72
    bark_noise.inputs["Distortion"].default_value = 0.65
    nt.links.new(mapping.outputs["Vector"], bark_noise.inputs["Vector"])

    # Secondary fine ridge noise
    fine_noise = nt.nodes.new("ShaderNodeTexNoise")
    fine_noise.inputs["Scale"].default_value = 18.0
    fine_noise.inputs["Detail"].default_value = 6.0
    nt.links.new(mapping.outputs["Vector"], fine_noise.inputs["Vector"])

    # Bark color variation: rich deep umber to warm chestnut
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.085, 0.045, 0.025, 1.0)
    ramp.color_ramp.elements[1].position = 0.74
    ramp.color_ramp.elements[1].color = (0.285, 0.155, 0.082, 1.0)
    nt.links.new(bark_noise.outputs["Fac"], ramp.inputs["Fac"])

    # Upward moss mask (Normal.Z + mottled noise)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    moss_noise = nt.nodes.new("ShaderNodeTexNoise")
    moss_noise.inputs["Scale"].default_value = 1.8
    moss_noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], moss_noise.inputs["Vector"])

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = 'MULTIPLY'
    nt.links.new(sep.outputs["Z"], mult.inputs[0])
    nt.links.new(moss_noise.outputs["Fac"], mult.inputs[1])

    moss_ramp = nt.nodes.new("ShaderNodeValToRGB")
    moss_ramp.color_ramp.elements[0].position = 0.16
    moss_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    moss_ramp.color_ramp.elements[1].position = 0.42
    moss_ramp.color_ramp.elements[1].color = (0.85, 0.85, 0.85, 1.0)
    nt.links.new(mult.outputs["Value"], moss_ramp.inputs["Fac"])

    # Blend bark and emerald woodland moss
    mix_col = _mix_rgba(nt, moss_ramp.outputs["Color"], ramp.outputs["Color"], (0.075, 0.245, 0.068, 1.0))
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Specular IOR Level"].default_value = 0.28

    # Deep bark bump
    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.55
    bump1.inputs["Distance"].default_value = 0.08
    nt.links.new(bark_noise.outputs["Fac"], bump1.inputs["Height"])

    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.22
    bump2.inputs["Distance"].default_value = 0.025
    nt.links.new(fine_noise.outputs["Fac"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    nt.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_wood_mat(name, col_dark, col_light, scale=(1.5, 8.0, 1.5), roughness=0.48, coat=0.08, bump_str=0.14):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Distortion"].default_value = 1.1
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*col_dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*col_light, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.28

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_sapwood_cut_mat(name="CutWood_Sapwood"):
    """Warm cream-honey cross-section wood along the spiral cutaway lip with subtle organic growth rings."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'RINGS'
    wave.rings_direction = 'Z'
    wave.inputs["Scale"].default_value = 2.2
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.52, 0.32, 0.16, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (0.74, 0.51, 0.28, 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.56

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_moss_earth_mat(name="Forest_Moss_Floor"):
    """Rich mossy woodland soil: velvet emerald moss on upper slopes blending into dark woodland humus."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.4
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 16.0
    fine.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], fine.inputs["Vector"])

    # Moss color variation (emerald to warm yellow-moss)
    moss_ramp = nt.nodes.new("ShaderNodeValToRGB")
    moss_ramp.color_ramp.elements[0].position = 0.25
    moss_ramp.color_ramp.elements[0].color = (0.045, 0.165, 0.042, 1.0)
    moss_ramp.color_ramp.elements[1].position = 0.78
    moss_ramp.color_ramp.elements[1].color = (0.145, 0.345, 0.078, 1.0)
    nt.links.new(noise.outputs["Fac"], moss_ramp.inputs["Fac"])

    # Blend with dark forest earth on steep/underside faces
    mask_ramp = nt.nodes.new("ShaderNodeValToRGB")
    mask_ramp.color_ramp.elements[0].position = 0.15
    mask_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    mask_ramp.color_ramp.elements[1].position = 0.52
    mask_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(sep.outputs["Z"], mask_ramp.inputs["Fac"])

    mix = _mix_rgba(nt, mask_ramp.outputs["Color"], (0.095, 0.055, 0.032, 1.0), moss_ramp.outputs["Color"])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Subsurface Weight"].default_value = 0.08
    bsdf.inputs["Subsurface Scale"].default_value = 0.02

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.38
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_brick_oven_mat(name="Oven_Red_Brick"):
    """Rich artisan terracotta-red firebrick with warm earthy mortar joints."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 7.2
    brick.inputs["Mortar Size"].default_value = 0.022
    brick.inputs["Mortar Smooth"].default_value = 0.20
    brick.inputs["Color1"].default_value = (0.46, 0.10, 0.042, 1.0)
    brick.inputs["Color2"].default_value = (0.28, 0.062, 0.028, 1.0)
    brick.inputs["Mortar"].default_value = (0.36, 0.29, 0.22, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.84

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_woodland_stone_mat(name="Woodland_Stone"):
    """Natural granite-moss woodland boulder material."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    stone_ramp = nt.nodes.new("ShaderNodeValToRGB")
    stone_ramp.color_ramp.elements[0].position = 0.25
    stone_ramp.color_ramp.elements[0].color = (0.16, 0.17, 0.16, 1.0)
    stone_ramp.color_ramp.elements[1].position = 0.78
    stone_ramp.color_ramp.elements[1].color = (0.38, 0.36, 0.32, 1.0)
    nt.links.new(noise.outputs["Fac"], stone_ramp.inputs["Fac"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    moss_r = nt.nodes.new("ShaderNodeValToRGB")
    moss_r.color_ramp.elements[0].position = 0.58
    moss_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    moss_r.color_ramp.elements[1].position = 0.88
    moss_r.color_ramp.elements[1].color = (0.62, 0.62, 0.62, 1.0)
    nt.links.new(sep.outputs["Z"], moss_r.inputs["Fac"])

    mix = _mix_rgba(nt, moss_r.outputs["Color"], stone_ramp.outputs["Color"], (0.07, 0.21, 0.055, 1.0))
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_firefly_halo_mat(name="Forest_Firefly_Halo"):
    """Soft golden glowing translucent halo around each woodland firefly."""
    mat, nt, bsdf, out = _new_mat(name)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (250, -320)
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (250, -100)
    emis.inputs["Color"].default_value = (1.0, 0.68, 0.14, 1.0)
    emis.inputs["Strength"].default_value = 4.2

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.52
    lw.location = (-200, -180)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (0, -180)
    # Strong golden glow near center, smoothly fading to 0 at grazing edge!
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.42, 0.42, 0.42, 1.0)
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (480, -120)
    nt.links.new(ramp.outputs["Color"], mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_leaf_mat(name, base_col, bright_col, sss_weight=0.22):
    """Lush backlit botanical oak foliage shader with subtle warm translucency."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (*base_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*bright_col, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.48
    bsdf.inputs["Specular IOR Level"].default_value = 0.38
    bsdf.inputs["Subsurface Weight"].default_value = sss_weight
    bsdf.inputs["Subsurface Scale"].default_value = 0.04
    bsdf.inputs["Subsurface Radius"].default_value = (0.35, 0.75, 0.18)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_emission_mat(name, color, strength=6.0, base_color=None):
    mat, nt, bsdf, _ = _new_mat(name)
    bc = base_color if base_color is not None else color
    bsdf.inputs["Base Color"].default_value = (*bc, 1.0)
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.35
    return mat


def _make_smoke_mat(name="Smoke_Puff_Soft"):
    """Soft translucent cream-white hearth smoke shader (clean backlit puff feel)."""
    mat, nt, bsdf, out = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.96, 0.94, 0.90, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Subsurface Weight"].default_value = 0.72
    bsdf.inputs["Subsurface Scale"].default_value = 0.18
    bsdf.inputs["Emission Color"].default_value = (0.98, 0.94, 0.88, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.24

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (250, -340)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    lw.location = (-200, -250)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (0, -250)
    # Airy wispy translucent smoke puffs (soft backlit cloud center, feathery edges)
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (0.42, 0.42, 0.42, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.94, 0.94, 0.94, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (460, -80)
    nt.links.new(ramp.outputs["Color"], mix_s.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_image_mat(name, filename, roughness=0.45, emission_strength=0.05, bump_strength=0.04):
    mat, nt, bsdf, _ = _new_mat(name)
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (-220, 120)

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.01
        nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_bread_mat(name="Bread_Crust_Golden", col1=(0.55, 0.25, 0.07), col2=(0.82, 0.52, 0.18)):
    """Mouthwatering crusty baked artisan bread with subtle flour dusting on upper facets."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*col1, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*col2, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    # Light flour dusting on upward surfaces
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    flour_mask = nt.nodes.new("ShaderNodeValToRGB")
    flour_mask.color_ramp.elements[0].position = 0.68
    flour_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    flour_mask.color_ramp.elements[1].position = 0.98
    flour_mask.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(sep.outputs["Z"], flour_mask.inputs["Fac"])

    mix = _mix_rgba(nt, flour_mask.outputs["Color"], ramp.outputs["Color"], (0.95, 0.90, 0.78, 1.0))
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["Subsurface Weight"].default_value = 0.10
    bsdf.inputs["Subsurface Scale"].default_value = 0.015

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_glass_mat(name="Clear_Display_Glass"):
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.96, 0.99, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Transmission Weight"].default_value = 0.92
    return mat


def build_all_materials():
    """Create and return a dictionary of all named PBR materials."""
    M = {}

    # Core tree & earth materials
    M["bark"] = _make_bark_moss_mat("Oak_Bark_Mossy")
    M["bark_dark"] = _make_wood_mat("Oak_Bark_Dark", (0.075, 0.040, 0.022), (0.19, 0.10, 0.052), scale=(2.5, 2.5, 0.7), roughness=0.86, coat=0.0, bump_str=0.32)
    M["sapwood"] = _make_sapwood_cut_mat("CutWood_Sapwood")
    M["inner_wood"] = _make_wood_mat("Hollow_Inner_Wood", (0.28, 0.145, 0.068), (0.48, 0.275, 0.135), scale=(1.8, 1.8, 0.9), roughness=0.62, coat=0.04, bump_str=0.16)
    M["floor_oak"] = _make_wood_mat("Plank_Oak_Warm", (0.24, 0.125, 0.058), (0.44, 0.245, 0.112), scale=(1.2, 6.5, 1.2), roughness=0.44, coat=0.12, bump_str=0.12)
    M["walnut"] = _make_wood_mat("Dark_Walnut_Wood", (0.09, 0.048, 0.024), (0.18, 0.095, 0.045), scale=(2.0, 7.0, 2.0), roughness=0.42, coat=0.16, bump_str=0.10)
    M["honey_wood"] = _make_wood_mat("Honey_Timber_Furniture", (0.36, 0.19, 0.082), (0.58, 0.34, 0.155), scale=(1.8, 5.5, 1.8), roughness=0.40, coat=0.14, bump_str=0.10)
    M["moss_earth"] = _make_moss_earth_mat("Forest_Moss_Floor")
    M["moss_pad"] = _make_leaf_mat("Velvet_Moss_Pad", (0.055, 0.22, 0.048), (0.17, 0.42, 0.085), sss_weight=0.18)
    M["stone"] = _make_woodland_stone_mat("Woodland_Stone")
    M["stone_warm"] = _make_simple_pbr("Hearth_Fieldstone", (0.42, 0.36, 0.30), roughness=0.86, bump_scale=10.0, bump_strength=0.32)

    # Multi-tier faceted botanical foliage
    M["leaf_deep"] = _make_leaf_mat("Canopy_Leaf_DeepEmerald", (0.035, 0.175, 0.052), (0.085, 0.285, 0.085), sss_weight=0.18)
    M["leaf_mid"] = _make_leaf_mat("Canopy_Leaf_ForestOak", (0.068, 0.265, 0.065), (0.165, 0.415, 0.098), sss_weight=0.25)
    M["leaf_olive"] = _make_leaf_mat("Canopy_Leaf_SunlitOlive", (0.155, 0.365, 0.075), (0.325, 0.535, 0.115), sss_weight=0.32)
    M["leaf_gold"] = _make_leaf_mat("Canopy_Leaf_GoldenTips", (0.345, 0.475, 0.095), (0.645, 0.615, 0.145), sss_weight=0.36)
    M["fern"] = _make_leaf_mat("Forest_Fern_Green", (0.055, 0.275, 0.068), (0.185, 0.445, 0.105), sss_weight=0.28)

    # Mushrooms
    M["mush_red"] = _make_simple_pbr("Mushroom_Cap_Red", (0.68, 0.065, 0.045), roughness=0.34, coat=0.28, sss=0.16, bump_strength=0.04)
    M["mush_cream"] = _make_simple_pbr("Mushroom_Stem_Cream", (0.86, 0.80, 0.68), roughness=0.68, sss=0.14, bump_strength=0.06)

    # Bakery oven, fire, copper & metals
    M["brick"] = _make_brick_oven_mat("Oven_Red_Brick")
    M["soot"] = _make_simple_pbr("Oven_Soot_Interior", (0.04, 0.032, 0.028), roughness=0.95, bump_strength=0.25)
    M["ember"] = _make_emission_mat("Oven_Glowing_Embers", (1.0, 0.24, 0.03), strength=14.0, base_color=(0.35, 0.06, 0.01))
    M["flame"] = _make_emission_mat("Oven_Blazing_Flame", (1.0, 0.56, 0.12), strength=22.0, base_color=(1.0, 0.65, 0.15))
    M["copper"] = _make_simple_pbr("Aged_Copper_Flue", (0.62, 0.28, 0.15), roughness=0.34, metallic=0.88, bump_scale=24.0, bump_strength=0.08)
    M["brass"] = _make_simple_pbr("Warm_Antique_Brass", (0.76, 0.56, 0.22), roughness=0.26, metallic=0.92, bump_scale=28.0, bump_strength=0.04)
    M["iron"] = _make_simple_pbr("Wrought_Iron_Dark", (0.075, 0.072, 0.070), roughness=0.46, metallic=0.86, bump_scale=22.0, bump_strength=0.12)

    # Baked goods & cafe props (rich mouthwatering golden-amber crust tones)
    M["bread"] = _make_bread_mat("Bread_Crust_Golden", (0.44, 0.17, 0.04), (0.82, 0.46, 0.11))
    M["croissant"] = _make_bread_mat("Croissant_Flaky_Gold", (0.58, 0.24, 0.045), (0.92, 0.56, 0.13))
    M["brioche"] = _make_simple_pbr("Brioche_Glazed_Amber", (0.64, 0.29, 0.068), roughness=0.26, coat=0.40, sss=0.08, bump_strength=0.07)
    M["wicker"] = _make_wood_mat("Woven_Wicker_Basket", (0.38, 0.24, 0.11), (0.62, 0.44, 0.22), scale=(12.0, 12.0, 12.0), roughness=0.76, coat=0.0, bump_str=0.26)
    M["burlap"] = _make_simple_pbr("Flour_Sack_Burlap", (0.68, 0.58, 0.42), roughness=0.92, bump_scale=38.0, bump_strength=0.22)
    M["rope"] = _make_simple_pbr("Hemp_Rope_Natural", (0.52, 0.39, 0.23), roughness=0.88, bump_scale=32.0, bump_strength=0.24)
    M["porcelain"] = _make_simple_pbr("Cream_Porcelain", (0.94, 0.90, 0.82), roughness=0.14, coat=0.45, bump_strength=0.01)
    M["ceramic_teal"] = _make_simple_pbr("Glazed_Ceramic_Teal", (0.16, 0.42, 0.40), roughness=0.18, coat=0.40, bump_strength=0.02)
    M["ceramic_terra"] = _make_simple_pbr("Terracotta_Jar", (0.58, 0.24, 0.13), roughness=0.58, bump_strength=0.08)
    M["cake_sponge"] = _make_simple_pbr("Cake_Sponge_Vanilla", (0.90, 0.76, 0.48), roughness=0.72, sss=0.12, bump_strength=0.08)
    M["cake_icing"] = _make_simple_pbr("Cake_Cream_Frosting", (0.96, 0.84, 0.86), roughness=0.38, sss=0.16, bump_strength=0.03)
    M["berry"] = _make_simple_pbr("Berry_Ruby_Glaze", (0.56, 0.04, 0.08), roughness=0.18, coat=0.55, bump_strength=0.02)
    M["glass"] = _make_glass_mat("Clear_Display_Glass")

    # Mailbox, Owl, Fabrics, Books, Bunting
    M["mailbox_red"] = _make_simple_pbr("Owl_Mailbox_Crimson", (0.56, 0.075, 0.055), roughness=0.38, coat=0.22, bump_strength=0.06)
    M["shingle_dark"] = _make_simple_pbr("Roof_Shingle_Slate", (0.12, 0.14, 0.16), roughness=0.74, bump_strength=0.18)
    M["owl_brown"] = _make_simple_pbr("Owl_Feathers_Warm", (0.34, 0.22, 0.13), roughness=0.80, bump_strength=0.14)
    M["owl_cream"] = _make_simple_pbr("Owl_Chest_Cream", (0.84, 0.76, 0.62), roughness=0.78, bump_strength=0.10)
    M["owl_eye"] = _make_emission_mat("Owl_Golden_Eye", (0.95, 0.72, 0.15), strength=1.2)
    M["linen"] = _make_simple_pbr("Warm_Linen_Cloth", (0.90, 0.85, 0.74), roughness=0.86, bump_scale=35.0, bump_strength=0.08)
    M["rug_warm"] = _make_simple_pbr("Braided_Rug_Rust", (0.54, 0.19, 0.11), roughness=0.90, bump_scale=28.0, bump_strength=0.18)

    # Bunting & book colors
    M["bunt_terra"] = _make_simple_pbr("Bunting_Terracotta", (0.68, 0.22, 0.13), roughness=0.82, bump_strength=0.06)
    M["bunt_gold"] = _make_simple_pbr("Bunting_MustardGold", (0.82, 0.56, 0.14), roughness=0.82, bump_strength=0.06)
    M["bunt_sage"] = _make_simple_pbr("Bunting_WoodlandSage", (0.20, 0.42, 0.26), roughness=0.82, bump_strength=0.06)
    M["bunt_cream"] = _make_simple_pbr("Bunting_WarmCream", (0.88, 0.80, 0.64), roughness=0.82, bump_strength=0.06)
    M["book_navy"] = _make_simple_pbr("Book_Cover_Navy", (0.11, 0.19, 0.34), roughness=0.65, bump_strength=0.05)

    # Lights, Windows, Smoke, Fireflies
    M["lamp_glow"] = _make_emission_mat("Warm_Lamp_Bulb", (1.0, 0.72, 0.34), strength=12.0)
    M["lantern_glow"] = _make_emission_mat("Fairy_Lantern_Glow", (1.0, 0.68, 0.26), strength=16.0)
    M["window_warm"] = _make_emission_mat("Leaded_Window_Amber", (1.0, 0.74, 0.36), strength=4.2)
    M["skylight_glow"] = _make_emission_mat("Skylight_Twilight_BlueGold", (0.68, 0.82, 0.96), strength=3.6)
    M["firefly"] = _make_emission_mat("Forest_Firefly_Gold", (1.0, 0.62, 0.08), strength=10.0)
    M["firefly_halo"] = _make_firefly_halo_mat("Forest_Firefly_Halo")
    M["smoke"] = _make_smoke_mat("Smoke_Puff_Soft")

    # PIL Textured Materials
    M["sign_bakery"] = _make_image_mat("Sign_Oak_Bakery_Tex", "oak_bakery_sign.png", roughness=0.42, emission_strength=0.08, bump_strength=0.03)
    M["sign_mailbox"] = _make_image_mat("Sign_Owl_Mailbox_Tex", "owl_mailbox_sign.png", roughness=0.42, emission_strength=0.10, bump_strength=0.03)
    M["chalk_menu"] = _make_image_mat("Bakery_Chalkboard_Menu_Tex", "bakery_menu.png", roughness=0.72, emission_strength=0.06, bump_strength=0.02)
    M["quilt"] = _make_image_mat("Patchwork_Quilt_Tex", "patchwork_quilt.png", roughness=0.84, emission_strength=0.02, bump_strength=0.10)

    return M
