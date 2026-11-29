"""Procedural Cycles PBR materials, PIL signboard shaders, and clean bmesh primitives."""

import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


def _clear_and_get_bsdf(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return nt, bsdf, out


def _add_noise_pbr(
    name,
    col_a,
    col_b,
    scale=12.0,
    detail=8.0,
    rough_a=0.55,
    rough_b=0.85,
    metallic=0.0,
    bump_strength=0.18,
    bump_dist=0.02,
    coat=0.0,
    coat_rough=0.15,
    stretch=(1.0, 1.0, 1.0),
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    nt, bsdf, _ = _clear_and_get_bsdf(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*col_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*col_b, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = rough_a
    mr.inputs["To Max"].default_value = rough_b
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _add_brick_tile_pbr(
    name,
    col1,
    col2,
    mortar_col,
    scale=16.0,
    brick_w=0.45,
    row_h=0.28,
    mortar_sz=0.025,
    rough=0.48,
    bump_strength=0.22,
    coat=0.12,
    grime_strength=0.28,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    nt, bsdf, _ = _clear_and_get_bsdf(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = (*col1, 1.0)
    brick.inputs["Color2"].default_value = (*col2, 1.0)
    brick.inputs["Mortar"].default_value = (*mortar_col, 1.0)
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = mortar_sz
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = brick_w
    brick.inputs["Row Height"].default_value = row_h
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    # Weathering grime streaks
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 1.6, 0.35)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    grime = nt.nodes.new("ShaderNodeTexNoise")
    grime.inputs["Scale"].default_value = 3.2
    grime.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], grime.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = grime_strength
    nt.links.new(brick.outputs["Color"], mix.inputs[6])
    grime_ramp = nt.nodes.new("ShaderNodeValToRGB")
    grime_ramp.color_ramp.elements[0].position = 0.25
    grime_ramp.color_ramp.elements[0].color = (0.45, 0.43, 0.40, 1.0)
    grime_ramp.color_ramp.elements[1].position = 0.72
    grime_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(grime.outputs["Fac"], grime_ramp.inputs["Fac"])
    nt.links.new(grime_ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.25

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_emissive(name, color, strength=8.0, roughness=0.25):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    nt, bsdf, _ = _clear_and_get_bsdf(mat)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def make_arch_glass(name, tint=(0.90, 0.96, 1.0), refl_blend=0.20, rough=0.04):
    """Crystal-clear Cycles architectural glass with crisp reflections & zero dark shadows."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*tint, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.94, 0.98, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = rough

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = refl_blend

    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], mix_glass.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_glass.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_glass.inputs[2])

    # Shadow rays pass straight through transparently so interiors stay brightly lit!
    lp = nt.nodes.new("ShaderNodeLightPath")
    shadow_transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    shadow_transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    mix_shadow = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shadow.inputs["Fac"])
    nt.links.new(mix_glass.outputs["Shader"], mix_shadow.inputs[1])
    nt.links.new(shadow_transp.outputs["BSDF"], mix_shadow.inputs[2])
    nt.links.new(mix_shadow.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_steam_material(name="Mat_Steam"):
    """Soft layered translucent warm steam shader for noodle shop wisps."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Color"].default_value = (1.0, 0.93, 0.82, 1.0)
    emis.inputs["Strength"].default_value = 1.65

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.6
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50

    # Fade edges with (1 - facing) so wisps have silky soft outlines
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(inv.outputs["Value"], mul.inputs[0])
    nt.links.new(noise.outputs["Fac"], mul.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.46, 0.46, 0.46, 1.0)
    nt.links.new(mul.outputs["Value"], ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_sign_material(name, tex_filename, emission_strength=3.2, rough=0.18):
    """Image-textured emissive lightbox / neon signboard material."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    nt, bsdf, _ = _clear_and_get_bsdf(mat)

    img_path = os.path.join(TEX_DIR, tex_filename)
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emission_strength
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = 0.25
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    return mat


def build_material_library():
    """Create and return the full dictionary of named scene materials."""
    m = {}

    # Geological bedrock & cutaway strata (deep rich dark slate & weathered sandstone!)
    m["bedrock_dark"] = _add_noise_pbr(
        "Mat_Bedrock_Dark",
        (0.025, 0.030, 0.040),
        (0.068, 0.074, 0.088),
        scale=4.2,
        detail=11.0,
        rough_a=0.72,
        rough_b=0.95,
        bump_strength=0.62,
        bump_dist=0.06,
        stretch=(0.9, 0.9, 3.4),
    )
    m["bedrock_slate"] = _add_noise_pbr(
        "Mat_Bedrock_Slate",
        (0.048, 0.056, 0.068),
        (0.110, 0.112, 0.120),
        scale=5.8,
        detail=10.0,
        rough_a=0.68,
        rough_b=0.90,
        bump_strength=0.52,
        bump_dist=0.05,
        stretch=(0.8, 0.8, 3.6),
    )
    m["bedrock_sandstone"] = _add_noise_pbr(
        "Mat_Bedrock_Sandstone",
        (0.105, 0.088, 0.072),
        (0.175, 0.148, 0.122),
        scale=6.4,
        detail=9.0,
        rough_a=0.74,
        rough_b=0.94,
        bump_strength=0.45,
        bump_dist=0.04,
        stretch=(0.9, 0.9, 2.8),
    )
    m["cutaway_concrete"] = _add_noise_pbr(
        "Mat_Cutaway_Concrete",
        (0.11, 0.12, 0.135),
        (0.20, 0.21, 0.225),
        scale=4.8,
        detail=8.0,
        rough_a=0.62,
        rough_b=0.86,
        bump_strength=0.28,
        bump_dist=0.025,
    )
    m["concrete_pier"] = _add_noise_pbr(
        "Mat_Concrete_Pier",
        (0.24, 0.25, 0.265),
        (0.36, 0.37, 0.375),
        scale=4.0,
        detail=7.0,
        rough_a=0.56,
        rough_b=0.80,
        bump_strength=0.22,
        bump_dist=0.018,
    )
    m["concrete_cream"] = _add_noise_pbr(
        "Mat_Concrete_Cream",
        (0.42, 0.39, 0.34),
        (0.54, 0.50, 0.44),
        scale=3.8,
        detail=6.0,
        rough_a=0.62,
        rough_b=0.82,
        bump_strength=0.18,
        bump_dist=0.014,
    )
    m["terracotta_tile"] = _add_brick_tile_pbr(
        "Mat_Terracotta_Tile",
        (0.32, 0.095, 0.045),
        (0.45, 0.148, 0.068),
        (0.14, 0.12, 0.11),
        scale=16.0,
        brick_w=0.42,
        row_h=0.24,
        mortar_sz=0.030,
        rough=0.40,
        bump_strength=0.30,
        coat=0.22,
        grime_strength=0.35,
    )
    m["terracotta_accent"] = _add_brick_tile_pbr(
        "Mat_Terracotta_Accent",
        (0.26, 0.08, 0.038),
        (0.36, 0.115, 0.052),
        (0.12, 0.10, 0.09),
        scale=18.0,
        brick_w=0.35,
        row_h=0.22,
        mortar_sz=0.028,
        rough=0.44,
        bump_strength=0.26,
        coat=0.18,
        grime_strength=0.30,
    )

    # Subterranean metals, pipes & water
    m["steel_ibeam"] = _add_noise_pbr(
        "Mat_Steel_IBeam",
        (0.11, 0.125, 0.145),
        (0.19, 0.165, 0.145),
        scale=9.0,
        detail=7.0,
        rough_a=0.38,
        rough_b=0.62,
        metallic=0.86,
        bump_strength=0.10,
    )
    m["brushed_steel"] = _add_noise_pbr(
        "Mat_Brushed_Steel",
        (0.58, 0.61, 0.64),
        (0.72, 0.75, 0.78),
        scale=18.0,
        detail=5.0,
        rough_a=0.20,
        rough_b=0.34,
        metallic=0.92,
        bump_strength=0.04,
        stretch=(1.0, 8.0, 1.0),
    )
    m["dark_metal"] = _add_noise_pbr(
        "Mat_Dark_Metal",
        (0.06, 0.07, 0.085),
        (0.11, 0.12, 0.14),
        scale=12.0,
        detail=5.0,
        rough_a=0.30,
        rough_b=0.48,
        metallic=0.82,
        bump_strength=0.06,
    )
    m["pipe_crimson"] = _add_noise_pbr(
        "Mat_Pipe_Crimson",
        (0.56, 0.06, 0.05),
        (0.74, 0.09, 0.07),
        scale=10.0,
        detail=5.0,
        rough_a=0.24,
        rough_b=0.38,
        metallic=0.32,
        coat=0.45,
        bump_strength=0.05,
    )
    m["pipe_teal"] = _add_noise_pbr(
        "Mat_Pipe_Teal",
        (0.04, 0.34, 0.38),
        (0.08, 0.48, 0.52),
        scale=10.0,
        detail=5.0,
        rough_a=0.26,
        rough_b=0.40,
        metallic=0.32,
        coat=0.40,
        bump_strength=0.05,
    )
    m["pipe_amber"] = _add_noise_pbr(
        "Mat_Pipe_Amber",
        (0.72, 0.40, 0.04),
        (0.88, 0.54, 0.08),
        scale=10.0,
        detail=5.0,
        rough_a=0.28,
        rough_b=0.42,
        metallic=0.25,
        coat=0.35,
        bump_strength=0.05,
    )
    m["copper_rail"] = _add_noise_pbr(
        "Mat_Copper_Rail",
        (0.54, 0.27, 0.12),
        (0.72, 0.38, 0.18),
        scale=14.0,
        detail=5.0,
        rough_a=0.24,
        rough_b=0.38,
        metallic=0.92,
        bump_strength=0.05,
    )
    m["culvert_water"] = _add_noise_pbr(
        "Mat_Culvert_Water",
        (0.012, 0.025, 0.032),
        (0.020, 0.040, 0.048),
        scale=14.0,
        detail=5.0,
        rough_a=0.03,
        rough_b=0.07,
        coat=0.8,
        coat_rough=0.02,
        bump_strength=0.08,
        bump_dist=0.008,
    )

    # Metro station finishes
    m["terrazzo"] = _add_noise_pbr(
        "Mat_Terrazzo",
        (0.32, 0.36, 0.39),
        (0.50, 0.54, 0.57),
        scale=38.0,
        detail=10.0,
        rough_a=0.10,
        rough_b=0.22,
        coat=0.65,
        coat_rough=0.07,
        bump_strength=0.03,
    )
    m["metro_wall_tile"] = _add_brick_tile_pbr(
        "Mat_Metro_Wall_Tile",
        (0.72, 0.78, 0.82),
        (0.78, 0.83, 0.86),
        (0.38, 0.44, 0.48),
        scale=10.0,
        brick_w=0.60,
        row_h=0.30,
        mortar_sz=0.015,
        rough=0.24,
        bump_strength=0.08,
        coat=0.35,
        grime_strength=0.08,
    )
    m["metro_ceiling"] = _add_noise_pbr(
        "Mat_Metro_Ceiling",
        (0.22, 0.27, 0.33),
        (0.30, 0.35, 0.42),
        scale=8.0,
        detail=4.0,
        rough_a=0.45,
        rough_b=0.60,
        metallic=0.25,
        bump_strength=0.04,
    )
    m["safety_yellow"] = _add_noise_pbr(
        "Mat_Safety_Yellow",
        (0.86, 0.66, 0.04),
        (0.95, 0.76, 0.08),
        scale=24.0,
        detail=4.0,
        rough_a=0.32,
        rough_b=0.45,
        bump_strength=0.12,
    )
    m["metro_emerald"] = _add_noise_pbr(
        "Mat_Metro_Emerald",
        (0.05, 0.56, 0.38),
        (0.08, 0.68, 0.46),
        scale=12.0,
        detail=4.0,
        rough_a=0.22,
        rough_b=0.32,
        coat=0.5,
        bump_strength=0.02,
    )
    m["tunnel_wall"] = _add_noise_pbr(
        "Mat_Tunnel_Wall",
        (0.075, 0.085, 0.098),
        (0.135, 0.145, 0.160),
        scale=6.0,
        detail=7.0,
        rough_a=0.72,
        rough_b=0.90,
        bump_strength=0.24,
    )
    m["ballast"] = _add_noise_pbr(
        "Mat_Ballast",
        (0.06, 0.06, 0.065),
        (0.14, 0.135, 0.13),
        scale=42.0,
        detail=12.0,
        rough_a=0.82,
        rough_b=0.96,
        bump_strength=0.45,
        bump_dist=0.03,
    )
    m["escalator_step"] = _add_noise_pbr(
        "Mat_Escalator_Step",
        (0.32, 0.36, 0.40),
        (0.48, 0.52, 0.56),
        scale=36.0,
        detail=6.0,
        rough_a=0.24,
        rough_b=0.38,
        metallic=0.88,
        bump_strength=0.14,
        stretch=(1.0, 12.0, 1.0),
    )
    m["black_rubber"] = _add_noise_pbr(
        "Mat_Black_Rubber",
        (0.03, 0.032, 0.036),
        (0.06, 0.062, 0.068),
        scale=18.0,
        detail=4.0,
        rough_a=0.42,
        rough_b=0.58,
        bump_strength=0.05,
    )

    # Trains (Subway silver-and-amber + Monorail mint-green-and-ivory)
    m["subway_silver"] = _add_noise_pbr(
        "Mat_Subway_Silver",
        (0.68, 0.72, 0.76),
        (0.80, 0.84, 0.87),
        scale=16.0,
        detail=4.0,
        rough_a=0.14,
        rough_b=0.24,
        metallic=0.88,
        coat=0.65,
        coat_rough=0.06,
        bump_strength=0.015,
    )
    m["subway_amber"] = _add_noise_pbr(
        "Mat_Subway_Amber",
        (0.84, 0.44, 0.04),
        (0.95, 0.56, 0.08),
        scale=12.0,
        detail=3.0,
        rough_a=0.18,
        rough_b=0.26,
        metallic=0.25,
        coat=0.75,
        coat_rough=0.06,
        bump_strength=0.01,
    )
    m["monorail_mint"] = _add_noise_pbr(
        "Mat_Monorail_Mint",
        (0.08, 0.66, 0.52),
        (0.14, 0.76, 0.60),
        scale=10.0,
        detail=3.0,
        rough_a=0.14,
        rough_b=0.22,
        metallic=0.22,
        coat=0.85,
        coat_rough=0.05,
        bump_strength=0.01,
    )
    m["monorail_ivory"] = _add_noise_pbr(
        "Mat_Monorail_Ivory",
        (0.82, 0.84, 0.80),
        (0.92, 0.93, 0.89),
        scale=10.0,
        detail=3.0,
        rough_a=0.15,
        rough_b=0.22,
        metallic=0.10,
        coat=0.80,
        coat_rough=0.06,
        bump_strength=0.01,
    )
    m["train_seat_teal"] = _add_noise_pbr(
        "Mat_Train_Seat",
        (0.08, 0.36, 0.42),
        (0.14, 0.46, 0.50),
        scale=20.0,
        detail=4.0,
        rough_a=0.55,
        rough_b=0.72,
        bump_strength=0.05,
    )

    # Hillside wet stone stairs, teal iron, noodle shop, greenery & props
    m["wet_stone"] = _add_noise_pbr(
        "Mat_Wet_Stone",
        (0.052, 0.062, 0.074),
        (0.118, 0.130, 0.145),
        scale=9.5,
        detail=10.0,
        rough_a=0.08,
        rough_b=0.24,
        coat=0.92,
        coat_rough=0.05,
        bump_strength=0.26,
        bump_dist=0.020,
    )
    m["wet_puddle"] = _add_noise_pbr(
        "Mat_Wet_Puddle",
        (0.02, 0.028, 0.038),
        (0.035, 0.045, 0.060),
        scale=6.0,
        detail=4.0,
        rough_a=0.015,
        rough_b=0.04,
        coat=1.0,
        coat_rough=0.015,
        bump_strength=0.015,
    )
    m["teal_iron"] = _add_noise_pbr(
        "Mat_Teal_Iron",
        (0.07, 0.26, 0.28),
        (0.14, 0.38, 0.38),
        scale=14.0,
        detail=6.0,
        rough_a=0.36,
        rough_b=0.58,
        metallic=0.72,
        bump_strength=0.09,
    )
    m["noodle_tile"] = _add_brick_tile_pbr(
        "Mat_Noodle_Tile",
        (0.84, 0.78, 0.68),
        (0.90, 0.84, 0.74),
        (0.45, 0.38, 0.32),
        scale=22.0,
        brick_w=0.35,
        row_h=0.35,
        mortar_sz=0.025,
        rough=0.22,
        bump_strength=0.10,
        coat=0.45,
        grime_strength=0.15,
    )
    m["wood_warm"] = _add_noise_pbr(
        "Mat_Wood_Warm",
        (0.24, 0.13, 0.06),
        (0.38, 0.21, 0.10),
        scale=16.0,
        detail=6.0,
        rough_a=0.45,
        rough_b=0.68,
        bump_strength=0.12,
        stretch=(1.0, 6.0, 1.0),
    )
    m["stool_red"] = _add_noise_pbr(
        "Mat_Stool_Red",
        (0.62, 0.10, 0.08),
        (0.76, 0.14, 0.10),
        scale=12.0,
        detail=4.0,
        rough_a=0.30,
        rough_b=0.45,
        coat=0.35,
        bump_strength=0.03,
    )
    m["ceramic_bowl"] = _add_noise_pbr(
        "Mat_Ceramic_Bowl",
        (0.88, 0.86, 0.80),
        (0.94, 0.92, 0.88),
        scale=12.0,
        detail=3.0,
        rough_a=0.14,
        rough_b=0.20,
        coat=0.7,
        bump_strength=0.01,
    )
    m["noodle_broth"] = _add_noise_pbr(
        "Mat_Noodle_Broth",
        (0.58, 0.14, 0.03),
        (0.78, 0.28, 0.05),
        scale=18.0,
        detail=5.0,
        rough_a=0.08,
        rough_b=0.16,
        coat=0.85,
        bump_strength=0.04,
    )
    m["moss_green"] = _add_noise_pbr(
        "Mat_Moss_Green",
        (0.032, 0.105, 0.036),
        (0.085, 0.215, 0.062),
        scale=28.0,
        detail=9.0,
        rough_a=0.68,
        rough_b=0.90,
        bump_strength=0.32,
    )
    m["train_cabin_wall"] = _add_noise_pbr(
        "Mat_Train_Cabin_Wall",
        (0.66, 0.62, 0.54),
        (0.76, 0.72, 0.62),
        scale=12.0,
        detail=4.0,
        rough_a=0.45,
        rough_b=0.60,
        bump_strength=0.02,
    )
    m["ac_white"] = _add_noise_pbr(
        "Mat_AC_White",
        (0.66, 0.67, 0.65),
        (0.78, 0.79, 0.76),
        scale=10.0,
        detail=5.0,
        rough_a=0.42,
        rough_b=0.60,
        bump_strength=0.06,
    )
    m["laundry_coral"] = _add_noise_pbr("Mat_Laundry_Coral", (0.76, 0.24, 0.20), (0.86, 0.34, 0.26), scale=18.0, rough_a=0.75, rough_b=0.90, bump_strength=0.08)
    m["laundry_sky"] = _add_noise_pbr("Mat_Laundry_Sky", (0.24, 0.54, 0.76), (0.36, 0.66, 0.86), scale=18.0, rough_a=0.75, rough_b=0.90, bump_strength=0.08)
    m["laundry_cream"] = _add_noise_pbr("Mat_Laundry_Cream", (0.82, 0.78, 0.66), (0.90, 0.86, 0.76), scale=18.0, rough_a=0.75, rough_b=0.90, bump_strength=0.08)
    m["roof_tar"] = _add_noise_pbr(
        "Mat_Roof_Tar",
        (0.08, 0.09, 0.10),
        (0.15, 0.16, 0.17),
        scale=8.0,
        detail=8.0,
        rough_a=0.35,
        rough_b=0.75,
        coat=0.35,
        bump_strength=0.18,
    )

    # Glass shaders (crystal-clear architectural glass)
    m["glass_psd"] = make_arch_glass("Mat_Glass_PSD", tint=(0.90, 0.97, 1.0), refl_blend=0.18, rough=0.03)
    m["glass_canopy"] = make_arch_glass("Mat_Glass_Canopy", tint=(0.86, 0.96, 0.98), refl_blend=0.22, rough=0.04)
    m["glass_train"] = make_arch_glass("Mat_Glass_Train", tint=(0.76, 0.86, 0.90), refl_blend=0.24, rough=0.03)
    m["glass_dark"] = _add_noise_pbr(
        "Mat_Glass_Dark",
        (0.03, 0.05, 0.08),
        (0.05, 0.08, 0.12),
        scale=6.0,
        rough_a=0.04,
        rough_b=0.08,
        metallic=0.15,
        coat=0.9,
        coat_rough=0.03,
        bump_strength=0.0,
    )

    # Emissive accents & interior glows (tuned for rich AgX color saturation, ZERO white blowout!)
    m["emit_fluor"] = make_emissive("Mat_Emit_Fluorescent", (0.76, 0.93, 1.0), strength=11.0)
    m["emit_escalator_led"] = make_emissive("Mat_Emit_Escalator_LED", (0.50, 0.90, 1.0), strength=8.5)
    m["emit_train_cabin"] = make_emissive("Mat_Emit_Train_Cabin", (1.0, 0.74, 0.38), strength=4.2)
    m["emit_headlight"] = make_emissive("Mat_Emit_Headlight", (1.0, 0.92, 0.72), strength=24.0)
    m["emit_taillight"] = make_emissive("Mat_Emit_Taillight", (1.0, 0.08, 0.04), strength=14.0)
    m["emit_green_led"] = make_emissive("Mat_Emit_Green_LED", (0.10, 0.96, 0.52), strength=10.0)
    m["emit_lantern"] = make_emissive("Mat_Emit_Lantern", (1.0, 0.12, 0.02), strength=4.8, roughness=0.45)
    m["emit_win_warm1"] = make_emissive("Mat_Emit_Win_Warm1", (1.0, 0.66, 0.24), strength=3.6)
    m["emit_win_warm2"] = make_emissive("Mat_Emit_Win_Warm2", (1.0, 0.78, 0.44), strength=2.8)
    m["emit_win_cool"] = make_emissive("Mat_Emit_Win_Cool", (0.58, 0.82, 1.0), strength=2.2)
    m["emit_streetlamp"] = make_emissive("Mat_Emit_Streetlamp", (1.0, 0.72, 0.32), strength=14.0)
    m["emit_neon_coral"] = make_emissive("Mat_Emit_Neon_Coral", (1.0, 0.16, 0.10), strength=12.0)
    m["emit_neon_cyan"] = make_emissive("Mat_Emit_Neon_Cyan", (0.06, 0.94, 0.78), strength=11.0)
    m["emit_neon_amber"] = make_emissive("Mat_Emit_Neon_Amber", (1.0, 0.60, 0.08), strength=11.0)
    m["emit_beacon_red"] = make_emissive("Mat_Emit_Beacon_Red", (1.0, 0.06, 0.04), strength=16.0)
    m["steam"] = make_steam_material("Mat_Steam")

    # PIL textured signs (crisp legible glow under AgX without washing out artwork!)
    m["sign_metro_header"] = make_sign_material("Mat_Sign_Metro_Header", "sign_metro_header.png", emission_strength=2.6)
    m["sign_metro_wayfinding"] = make_sign_material("Mat_Sign_Metro_Wayfinding", "sign_metro_wayfinding.png", emission_strength=2.5)
    m["sign_metro_map"] = make_sign_material("Mat_Sign_Metro_Map", "sign_metro_map.png", emission_strength=1.5)
    m["sign_metro_exit"] = make_sign_material("Mat_Sign_Metro_Exit", "sign_metro_exit.png", emission_strength=3.0)
    m["sign_noodle_main"] = make_sign_material("Mat_Sign_Noodle_Main", "sign_noodle_main.png", emission_strength=2.1)
    m["sign_noodle_menu"] = make_sign_material("Mat_Sign_Noodle_Menu", "sign_noodle_menu.png", emission_strength=1.35)
    m["sign_neon_monorail"] = make_sign_material("Mat_Sign_Neon_Monorail", "sign_neon_monorail.png", emission_strength=3.8)
    m["sign_neon_teahouse"] = make_sign_material("Mat_Sign_Neon_Teahouse", "sign_neon_teahouse.png", emission_strength=3.6)
    m["sign_neon_nightmarket"] = make_sign_material("Mat_Sign_Neon_Nightmarket", "sign_neon_nightmarket.png", emission_strength=3.6)
    m["sign_train_dest"] = make_sign_material("Mat_Sign_Train_Dest", "sign_train_dest.png", emission_strength=4.5)

    return m


# ---------------------------------------------------------------------------
# Clean bmesh geometry builder utilities
# ---------------------------------------------------------------------------

def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def add_box(bm, center, size, mat_idx=0, rot_euler=(0.0, 0.0, 0.0), bevel=0.0, bevel_segs=2):
    """Add an axis-aligned or rotated box with optional chamfer/bevel into bmesh."""
    cx, cy, cz = center
    sx, sy, sz = size
    mat = Matrix.Translation((cx, cy, cz)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        res = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            offset_type="OFFSET",
            segments=bevel_segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        for f in res.get("faces", []):
            f.material_index = mat_idx
    return verts


def add_box_bounds(bm, x0, x1, y0, y1, z0, z1, mat_idx=0, bevel=0.0, bevel_segs=2):
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    cz = 0.5 * (z0 + z1)
    sx = abs(x1 - x0)
    sy = abs(y1 - y0)
    sz = abs(z1 - z0)
    if sx < 1e-5 or sy < 1e-5 or sz < 1e-5:
        return []
    return add_box(bm, (cx, cy, cz), (sx, sy, sz), mat_idx=mat_idx, bevel=bevel, bevel_segs=bevel_segs)


def add_cylinder(bm, p0, p1, radius, segments=16, mat_idx=0, cap_ends=True):
    """Add a cylinder between 3D endpoints p0 and p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-5:
        return []
    mid = 0.5 * (v0 + v1)
    quat = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=length,
        matrix=mat,
    )
    verts = ret["verts"]
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True
    return verts


def add_uv_quad(bm, uv_layer, corners, mat_idx):
    """Add a single UV-mapped quad (BL, BR, TR, TL) into bmesh."""
    vs = [bm.verts.new(c) for c in corners]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    return f


def add_sign_panel(bm, uv_layer, center, width, height, thickness, facing, mat_frame, mat_face, double_sided=False):
    """Build a crisp framed signboard housing with properly oriented front (and optional back) UV quad.

    facing: '-Y', '+Y', '-X', or '+X'
    """
    cx, cy, cz = center
    hw, hh, ht = width * 0.5, height * 0.5, thickness * 0.5
    eps = 0.004

    if facing in ("-Y", "+Y"):
        add_box(bm, (cx, cy, cz), (width + 0.04, thickness, height + 0.04), mat_idx=mat_frame, bevel=0.008)
        # Front -Y face
        if facing == "-Y" or double_sided:
            y = cy - ht - eps
            corners = [
                (cx - hw, y, cz - hh),
                (cx + hw, y, cz - hh),
                (cx + hw, y, cz + hh),
                (cx - hw, y, cz + hh),
            ]
            add_uv_quad(bm, uv_layer, corners, mat_face)
        # Back +Y face
        if facing == "+Y" or double_sided:
            y = cy + ht + eps
            corners = [
                (cx + hw, y, cz - hh),
                (cx - hw, y, cz - hh),
                (cx - hw, y, cz + hh),
                (cx + hw, y, cz + hh),
            ]
            add_uv_quad(bm, uv_layer, corners, mat_face)
    elif facing in ("-X", "+X"):
        add_box(bm, (cx, cy, cz), (thickness, width + 0.04, height + 0.04), mat_idx=mat_frame, bevel=0.008)
        # -X face (viewer looks toward +X: left=+Y, right=-Y)
        if facing == "-X" or double_sided:
            x = cx - ht - eps
            corners = [
                (x, cy + hw, cz - hh),
                (x, cy - hw, cz - hh),
                (x, cy - hw, cz + hh),
                (x, cy + hw, cz + hh),
            ]
            add_uv_quad(bm, uv_layer, corners, mat_face)
        # +X face (viewer looks toward -X: left=-Y, right=+Y)
        if facing == "+X" or double_sided:
            x = cx + ht + eps
            corners = [
                (x, cy - hw, cz - hh),
                (x, cy + hw, cz - hh),
                (x, cy + hw, cz + hh),
                (x, cy - hw, cz + hh),
            ]
            add_uv_quad(bm, uv_layer, corners, mat_face)


def finalize_mesh(bm, name, materials_list, collection_name="Diorama", origin=None):
    """Convert bmesh to Blender Object, attach materials, link to collection."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    if origin is not None:
        ox, oy, oz = origin
        bmesh.ops.translate(bm, verts=bm.verts, vec=(-ox, -oy, -oz))
    bm.to_mesh(mesh)
    bm.free()

    for mat in materials_list:
        mesh.materials.append(mat)

    obj = bpy.data.objects.new(name, mesh)
    if origin is not None:
        obj.location = origin
    col = get_or_create_collection(collection_name)
    col.objects.link(obj)
    return obj
