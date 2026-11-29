"""Procedural PBR & Image Materials for Diorama #11 (Blender 5.2 LTS)."""

import os
import bpy

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


def _new_mat(name: str):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _mix_rgba(nt, fac, col_a, col_b, blend_type="MIX", loc=(0, 0)):
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    mix.location = loc
    if isinstance(fac, (int, float)):
        mix.inputs[0].default_value = fac
    else:
        nt.links.new(fac, mix.inputs[0])
    if isinstance(col_a, tuple):
        mix.inputs[6].default_value = col_a
    else:
        nt.links.new(col_a, mix.inputs[6])
    if isinstance(col_b, tuple):
        mix.inputs[7].default_value = col_b
    else:
        nt.links.new(col_b, mix.inputs[7])
    return mix


def _tex_coord(nt, loc=(-900, 0)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = loc
    return tc


def _make_simple(name, color, roughness=0.5, metallic=0.0, coat=0.0, coat_rough=0.15,
                 noise_scale=0.0, noise_var=0.08, bump_str=0.0, bump_scale=25.0):
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough

    if noise_scale > 0.0 or bump_str > 0.0:
        tc = _tex_coord(nt)
        if noise_scale > 0.0:
            n = nt.nodes.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = noise_scale
            n.inputs["Detail"].default_value = 6.0
            n.inputs["Roughness"].default_value = 0.6
            n.location = (-550, 120)
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

            c_dark = (max(0.0, color[0] * (1 - noise_var)),
                      max(0.0, color[1] * (1 - noise_var)),
                      max(0.0, color[2] * (1 - noise_var)), 1.0)
            c_light = (min(1.0, color[0] * (1 + noise_var)),
                       min(1.0, color[1] * (1 + noise_var)),
                       min(1.0, color[2] * (1 + noise_var)), 1.0)
            mix = _mix_rgba(nt, n.outputs["Fac"], c_dark, c_light, loc=(-120, 140))
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)

        if bump_str > 0.0:
            bn = nt.nodes.new("ShaderNodeTexNoise")
            bn.inputs["Scale"].default_value = bump_scale
            bn.inputs["Detail"].default_value = 7.0
            bn.location = (-550, -180)
            nt.links.new(tc.outputs["Object"], bn.inputs["Vector"])
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = bump_str
            bmp.inputs["Distance"].default_value = 0.015
            bmp.location = (-80, -180)
            nt.links.new(bn.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    return mat


def _make_emissive(name, color, strength=5.0, base_color=None, roughness=0.2):
    mat, nt, bsdf, _ = _new_mat(name)
    bc = base_color if base_color is not None else color
    bsdf.inputs["Base Color"].default_value = (*bc[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Emission Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def _make_image_mat(name, filename, roughness=0.35, metallic=0.0, coat=0.0,
                    emission_strength=0.0):
    mat, nt, bsdf, _ = _new_mat(name)
    img_path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(img_path, check_existing=True)

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    tex.location = (-360, 80)

    tc = _tex_coord(nt, loc=(-640, 80))
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def create_all_materials():
    M = {}

    # 1. Dark European Wet-Dusk Cobblestones (rich stone relief + wet-dusk specular variation)
    mat, nt, bsdf, _ = _new_mat("Mat_Cobblestone")
    tc = _tex_coord(nt, loc=(-1100, 0))
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.8, 4.8, 4.8)
    mp.location = (-900, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Slightly jittered stone cells
    vor_f1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_f1.feature = "F1"
    vor_f1.inputs["Scale"].default_value = 2.6
    vor_f1.inputs["Randomness"].default_value = 0.55
    vor_f1.location = (-620, 200)
    nt.links.new(mp.outputs["Vector"], vor_f1.inputs["Vector"])

    vor_edge = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_edge.feature = "DISTANCE_TO_EDGE"
    vor_edge.inputs["Scale"].default_value = 2.6
    vor_edge.inputs["Randomness"].default_value = 0.55
    vor_edge.location = (-620, -40)
    nt.links.new(mp.outputs["Vector"], vor_edge.inputs["Vector"])

    ramp_edge = nt.nodes.new("ShaderNodeValToRGB")
    ramp_edge.location = (-360, -40)
    ramp_edge.color_ramp.elements[0].position = 0.03
    ramp_edge.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_edge.color_ramp.elements[1].position = 0.14
    ramp_edge.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(vor_edge.outputs["Distance"], ramp_edge.inputs["Fac"])

    # Stone color palette: warm charcoal, slate blue-grey, brown-grey granite
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.location = (-360, 220)
    ramp_col.color_ramp.elements[0].position = 0.0
    ramp_col.color_ramp.elements[0].color = (0.075, 0.072, 0.078, 1.0)
    e1 = ramp_col.color_ramp.elements.new(0.45)
    e1.color = (0.125, 0.115, 0.110, 1.0)
    ramp_col.color_ramp.elements[2].position = 1.0
    ramp_col.color_ramp.elements[2].color = (0.185, 0.165, 0.145, 1.0)
    nt.links.new(vor_f1.outputs["Color"], ramp_col.inputs["Fac"])

    # Grout darkening between cobbles
    mix_grout = _mix_rgba(nt, ramp_edge.outputs["Color"],
                          (0.035, 0.033, 0.032, 1.0), ramp_col.outputs["Color"], loc=(-60, 180))
    nt.links.new(mix_grout.outputs[2], bsdf.inputs["Base Color"])

    # Wet-dusk specular sheen puddles
    wet_noise = nt.nodes.new("ShaderNodeTexNoise")
    wet_noise.inputs["Scale"].default_value = 0.85
    wet_noise.inputs["Detail"].default_value = 5.0
    wet_noise.location = (-620, -280)
    nt.links.new(tc.outputs["Object"], wet_noise.inputs["Vector"])

    ramp_rough = nt.nodes.new("ShaderNodeValToRGB")
    ramp_rough.location = (-280, -280)
    ramp_rough.color_ramp.elements[0].position = 0.30
    ramp_rough.color_ramp.elements[0].color = (0.24, 0.24, 0.24, 1.0)
    ramp_rough.color_ramp.elements[1].position = 0.72
    ramp_rough.color_ramp.elements[1].color = (0.58, 0.58, 0.58, 1.0)
    nt.links.new(wet_noise.outputs["Fac"], ramp_rough.inputs["Fac"])
    nt.links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])

    # Bump from cobble edges + fine stone grain
    fine_n = nt.nodes.new("ShaderNodeTexNoise")
    fine_n.inputs["Scale"].default_value = 35.0
    fine_n.inputs["Detail"].default_value = 6.0
    fine_n.location = (-620, -480)
    nt.links.new(tc.outputs["Object"], fine_n.inputs["Vector"])

    bmp1 = nt.nodes.new("ShaderNodeBump")
    bmp1.inputs["Strength"].default_value = 0.16
    bmp1.inputs["Distance"].default_value = 0.01
    bmp1.location = (-180, -450)
    nt.links.new(fine_n.outputs["Fac"], bmp1.inputs["Height"])

    bmp2 = nt.nodes.new("ShaderNodeBump")
    bmp2.inputs["Strength"].default_value = 0.65
    bmp2.inputs["Distance"].default_value = 0.035
    bmp2.location = (30, -240)
    nt.links.new(ramp_edge.outputs["Color"], bmp2.inputs["Height"])
    nt.links.new(bmp1.outputs["Normal"], bmp2.inputs["Normal"])
    nt.links.new(bmp2.outputs["Normal"], bsdf.inputs["Normal"])
    M["cobblestone"] = mat

    # 2. Raised European Sidewalk Plaza Paving (warm stone herringbone/ashlar tiles)
    mat, nt, bsdf, _ = _new_mat("Mat_Plaza_Stone")
    tc = _tex_coord(nt, loc=(-950, 0))
    brk = nt.nodes.new("ShaderNodeTexBrick")
    brk.offset = 0.5
    brk.inputs["Scale"].default_value = 2.6
    brk.inputs["Mortar Size"].default_value = 0.024
    brk.inputs["Mortar Smooth"].default_value = 0.2
    brk.inputs["Brick Width"].default_value = 0.55
    brk.inputs["Row Height"].default_value = 0.36
    brk.inputs["Color1"].default_value = (0.44, 0.39, 0.33, 1.0)
    brk.inputs["Color2"].default_value = (0.35, 0.31, 0.27, 1.0)
    brk.inputs["Mortar"].default_value = (0.15, 0.13, 0.11, 1.0)
    brk.location = (-560, 120)
    nt.links.new(tc.outputs["Object"], brk.inputs["Vector"])

    wn = nt.nodes.new("ShaderNodeTexNoise")
    wn.inputs["Scale"].default_value = 1.6
    wn.inputs["Detail"].default_value = 6.0
    wn.location = (-560, -180)
    nt.links.new(tc.outputs["Object"], wn.inputs["Vector"])

    mix_w = _mix_rgba(nt, wn.outputs["Fac"], brk.outputs["Color"], (0.28, 0.25, 0.21, 1.0),
                      blend_type="MIX", loc=(-160, 100))
    mix_w.inputs[0].default_value = 0.22
    nt.links.new(mix_w.outputs[2], bsdf.inputs["Base Color"])

    ramp_r = nt.nodes.new("ShaderNodeValToRGB")
    ramp_r.location = (-260, -160)
    ramp_r.color_ramp.elements[0].position = 0.25
    ramp_r.color_ramp.elements[0].color = (0.38, 0.38, 0.38, 1.0)
    ramp_r.color_ramp.elements[1].position = 0.78
    ramp_r.color_ramp.elements[1].color = (0.64, 0.64, 0.64, 1.0)
    nt.links.new(wn.outputs["Fac"], ramp_r.inputs["Fac"])
    nt.links.new(ramp_r.outputs["Color"], bsdf.inputs["Roughness"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.32
    bmp.inputs["Distance"].default_value = 0.02
    bmp.location = (0, -220)
    nt.links.new(brk.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    M["plaza_stone"] = mat

    # 3. Red-Brick Clocktower Masonry (warm weathered Prague red brick)
    mat, nt, bsdf, _ = _new_mat("Mat_Red_Brick")
    tc = _tex_coord(nt, loc=(-1000, 0))
    # Map X+Y+Z cleanly across all 4 vertical tower walls using box-like planar scaling
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-820, 40)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    add_xy.location = (-640, 120)
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-460, 80)
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brk = nt.nodes.new("ShaderNodeTexBrick")
    brk.offset = 0.5
    brk.inputs["Scale"].default_value = 2.4
    brk.inputs["Mortar Size"].default_value = 0.022
    brk.inputs["Mortar Smooth"].default_value = 0.15
    brk.inputs["Bias"].default_value = -0.1
    brk.inputs["Brick Width"].default_value = 0.46
    brk.inputs["Row Height"].default_value = 0.165
    brk.inputs["Color1"].default_value = (0.36, 0.105, 0.062, 1.0)
    brk.inputs["Color2"].default_value = (0.22, 0.068, 0.044, 1.0)
    brk.inputs["Mortar"].default_value = (0.48, 0.43, 0.35, 1.0)
    brk.location = (-250, 160)
    nt.links.new(comb.outputs["Vector"], brk.inputs["Vector"])

    # Subtle grime weathering
    grime = nt.nodes.new("ShaderNodeTexNoise")
    grime.inputs["Scale"].default_value = 0.9
    grime.inputs["Detail"].default_value = 7.0
    grime.location = (-460, -180)
    nt.links.new(tc.outputs["Object"], grime.inputs["Vector"])

    ramp_g = nt.nodes.new("ShaderNodeValToRGB")
    ramp_g.location = (-220, -160)
    ramp_g.color_ramp.elements[0].position = 0.35
    ramp_g.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_g.color_ramp.elements[1].position = 0.85
    ramp_g.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(grime.outputs["Fac"], ramp_g.inputs["Fac"])

    mix_b = _mix_rgba(nt, ramp_g.outputs["Color"], brk.outputs["Color"],
                      (0.14, 0.06, 0.04, 1.0), loc=(20, 150))
    nt.links.new(mix_b.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.72

    bmp_g = nt.nodes.new("ShaderNodeBump")
    bmp_g.inputs["Strength"].default_value = 0.20
    bmp_g.inputs["Distance"].default_value = 0.015
    bmp_g.location = (-60, -340)
    nt.links.new(grime.outputs["Fac"], bmp_g.inputs["Height"])

    bmp_b = nt.nodes.new("ShaderNodeBump")
    bmp_b.inputs["Strength"].default_value = 0.55
    bmp_b.inputs["Distance"].default_value = 0.025
    bmp_b.location = (80, -200)
    nt.links.new(brk.outputs["Fac"], bmp_b.inputs["Height"])
    nt.links.new(bmp_g.outputs["Normal"], bmp_b.inputs["Normal"])
    nt.links.new(bmp_b.outputs["Normal"], bsdf.inputs["Normal"])
    M["red_brick"] = mat

    # 4. Patinated Verdigris-Copper Spire Roof
    mat, nt, bsdf, _ = _new_mat("Mat_Verdigris_Copper")
    tc = _tex_coord(nt, loc=(-900, 0))
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 1.8
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.65
    n1.location = (-600, 160)
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.location = (-320, 180)
    ramp_c.color_ramp.elements[0].position = 0.22
    ramp_c.color_ramp.elements[0].color = (0.095, 0.26, 0.22, 1.0)
    e1 = ramp_c.color_ramp.elements.new(0.55)
    e1.color = (0.17, 0.44, 0.37, 1.0)
    ramp_c.color_ramp.elements[2].position = 0.85
    ramp_c.color_ramp.elements[2].color = (0.26, 0.20, 0.14, 1.0)
    nt.links.new(n1.outputs["Fac"], ramp_c.inputs["Fac"])
    nt.links.new(ramp_c.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.58
    bsdf.inputs["Roughness"].default_value = 0.40
    bsdf.inputs["Coat Weight"].default_value = 0.15

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.16
    bmp.inputs["Distance"].default_value = 0.012
    bmp.location = (-40, -140)
    nt.links.new(n1.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    M["verdigris_copper"] = mat

    # 5. Cutaway Stratified Sandstone/Limestone Plinth
    mat, nt, bsdf, _ = _new_mat("Mat_Plinth_Sandstone")
    tc = _tex_coord(nt, loc=(-950, 0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-780, 60)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    add_xy.location = (-600, 120)
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-420, 80)
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brk = nt.nodes.new("ShaderNodeTexBrick")
    brk.inputs["Scale"].default_value = 1.6
    brk.inputs["Mortar Size"].default_value = 0.025
    brk.inputs["Brick Width"].default_value = 0.85
    brk.inputs["Row Height"].default_value = 0.28
    brk.inputs["Color1"].default_value = (0.48, 0.42, 0.33, 1.0)
    brk.inputs["Color2"].default_value = (0.38, 0.33, 0.26, 1.0)
    brk.inputs["Mortar"].default_value = (0.18, 0.15, 0.12, 1.0)
    brk.location = (-200, 140)
    nt.links.new(comb.outputs["Vector"], brk.inputs["Vector"])
    nt.links.new(brk.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.72
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.42
    bmp.inputs["Distance"].default_value = 0.025
    bmp.location = (20, -140)
    nt.links.new(brk.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    M["plinth_sandstone"] = mat

    # 6. Crystal-Clear Architectural Fresnel Glass (shadow rays 100% transparent -> zero dark interiors!)
    mat, nt, _, out = _new_mat("Mat_Clear_Glass")
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-260, 260)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.14
    lw.location = (-260, 40)
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.95, 0.97, 0.99, 1.0)
    trans.location = (-20, -40)
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.98, 0.92, 0.84, 1.0)
    gloss.inputs["Roughness"].default_value = 0.04
    gloss.location = (-20, -200)
    mix_fres = nt.nodes.new("ShaderNodeMixShader")
    mix_fres.location = (220, -60)
    nt.links.new(lw.outputs["Fresnel"], mix_fres.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_fres.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_fres.inputs[2])
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    mix_shad.location = (440, 40)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_fres.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_shad.inputs[2])
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    M["clear_glass"] = mat

    # 7. Marble Bistro Table Top
    mat, nt, bsdf, _ = _new_mat("Mat_Marble")
    tc = _tex_coord(nt, loc=(-900, 0))
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.inputs["Scale"].default_value = 3.2
    wave.inputs["Distortion"].default_value = 8.5
    wave.inputs["Detail"].default_value = 6.0
    wave.location = (-560, 120)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-260, 120)
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0.62, 0.59, 0.54, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.88, 0.85, 0.79, 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Coat Weight"].default_value = 0.45
    M["marble"] = mat

    # 8. Core Architectural & Prop PBR Materials
    M["plinth_basalt"] = _make_simple("Mat_Plinth_Basalt", (0.07, 0.075, 0.088), roughness=0.52, noise_scale=4.0, bump_str=0.18)
    M["granite_curb"] = _make_simple("Mat_Granite_Curb", (0.34, 0.32, 0.30), roughness=0.52, noise_scale=18.0, noise_var=0.14, bump_str=0.22, bump_scale=30.0)
    M["limestone"] = _make_simple("Mat_Limestone", (0.72, 0.65, 0.52), roughness=0.60, noise_scale=3.2, noise_var=0.10, bump_str=0.24, bump_scale=18.0)
    M["limestone_dark"] = _make_simple("Mat_Limestone_Dark", (0.52, 0.46, 0.37), roughness=0.66, noise_scale=3.8, noise_var=0.12, bump_str=0.26)
    M["dark_slate"] = _make_simple("Mat_Dark_Slate", (0.085, 0.095, 0.125), roughness=0.42, noise_scale=8.0, noise_var=0.14, bump_str=0.22)
    M["terracotta_roof"] = _make_simple("Mat_Terracotta_Roof", (0.44, 0.165, 0.092), roughness=0.58, noise_scale=5.0, noise_var=0.18, bump_str=0.30)
    M["bakery_stucco"] = _make_simple("Mat_Bakery_Stucco", (0.78, 0.67, 0.50), roughness=0.72, noise_scale=2.5, noise_var=0.07, bump_str=0.20, bump_scale=22.0)
    M["bakery_interior_wall"] = _make_simple("Mat_Bakery_Int_Wall", (0.84, 0.73, 0.56), roughness=0.75, noise_scale=2.0, noise_var=0.05)
    M["terracotta_trim"] = _make_simple("Mat_Terracotta_Trim", (0.40, 0.17, 0.10), roughness=0.56, noise_scale=6.0, noise_var=0.10, bump_str=0.15)
    M["storefront_emerald"] = _make_simple("Mat_Storefront_Emerald", (0.032, 0.125, 0.085), roughness=0.32, coat=0.28, noise_scale=4.0, noise_var=0.06)
    M["awning_burgundy"] = _make_simple("Mat_Awning_Burgundy", (0.28, 0.025, 0.038), roughness=0.84, noise_scale=16.0, noise_var=0.08, bump_str=0.12, bump_scale=45.0)
    M["awning_cream"] = _make_simple("Mat_Awning_Cream", (0.85, 0.78, 0.63), roughness=0.84, noise_scale=16.0, noise_var=0.05, bump_str=0.10, bump_scale=45.0)

    # Heritage Tram Enamels & Woods
    M["tram_green"] = _make_simple("Mat_Tram_Green", (0.022, 0.155, 0.088), roughness=0.20, metallic=0.16, coat=0.70, coat_rough=0.09)
    M["tram_cream"] = _make_simple("Mat_Tram_Cream", (0.86, 0.79, 0.62), roughness=0.24, coat=0.50, coat_rough=0.10)
    M["tram_roof_dark"] = _make_simple("Mat_Tram_Roof", (0.11, 0.11, 0.115), roughness=0.46, noise_scale=7.0, noise_var=0.10, bump_str=0.14)
    M["mahogany"] = _make_simple("Mat_Mahogany", (0.165, 0.058, 0.024), roughness=0.26, coat=0.42, noise_scale=10.0, noise_var=0.12, bump_str=0.08)
    M["warm_oak"] = _make_simple("Mat_Warm_Oak", (0.36, 0.20, 0.088), roughness=0.44, noise_scale=8.0, noise_var=0.12, bump_str=0.12)
    M["dark_wood"] = _make_simple("Mat_Dark_Wood", (0.11, 0.062, 0.032), roughness=0.48, noise_scale=8.0, noise_var=0.10, bump_str=0.12)

    # Metals
    M["brass"] = _make_simple("Mat_Brass", (0.84, 0.62, 0.20), roughness=0.20, metallic=0.96)
    M["clock_hand_dark"] = _make_simple("Mat_Clock_Hand", (0.045, 0.032, 0.020), roughness=0.26, metallic=0.88)
    M["bronze_bell"] = _make_simple("Mat_Bronze_Bell", (0.62, 0.44, 0.18), roughness=0.28, metallic=0.92, noise_scale=6.0, noise_var=0.12)
    M["cast_iron"] = _make_simple("Mat_Cast_Iron", (0.036, 0.040, 0.046), roughness=0.38, metallic=0.86, noise_scale=12.0, noise_var=0.10, bump_str=0.10)
    M["steel_rail"] = _make_simple("Mat_Steel_Rail", (0.58, 0.60, 0.64), roughness=0.20, metallic=0.96)
    M["kiosk_green"] = _make_simple("Mat_Kiosk_Green", (0.045, 0.16, 0.11), roughness=0.32, metallic=0.35, coat=0.35)

    # Bakery Food & Cafe Props
    M["bread_crust"] = _make_simple("Mat_Bread_Crust", (0.58, 0.30, 0.095), roughness=0.68, noise_scale=16.0, noise_var=0.18, bump_str=0.24)
    M["croissant"] = _make_simple("Mat_Croissant", (0.68, 0.38, 0.11), roughness=0.38, coat=0.25, noise_scale=18.0, noise_var=0.14)
    M["porcelain"] = _make_simple("Mat_Porcelain", (0.92, 0.90, 0.85), roughness=0.12, coat=0.5)
    M["coffee"] = _make_simple("Mat_Coffee", (0.08, 0.035, 0.015), roughness=0.10, coat=0.6)
    M["terracotta_pot"] = _make_simple("Mat_Terracotta_Pot", (0.52, 0.21, 0.11), roughness=0.68, noise_scale=10.0, noise_var=0.10)
    M["zinc_bucket"] = _make_simple("Mat_Zinc_Bucket", (0.46, 0.48, 0.50), roughness=0.38, metallic=0.82)
    M["paper_news"] = _make_simple("Mat_Paper", (0.80, 0.76, 0.66), roughness=0.82)

    # Autumn Climbing Ivy & Florist Stand Flora
    M["ivy_emerald"] = _make_simple("Mat_Ivy_Emerald", (0.048, 0.19, 0.055), roughness=0.46, noise_scale=12.0, noise_var=0.16)
    M["ivy_forest"] = _make_simple("Mat_Ivy_Forest", (0.032, 0.13, 0.040), roughness=0.50, noise_scale=12.0, noise_var=0.14)
    M["ivy_crimson"] = _make_simple("Mat_Ivy_Crimson", (0.44, 0.055, 0.038), roughness=0.48, noise_scale=12.0, noise_var=0.16)
    M["ivy_amber"] = _make_simple("Mat_Ivy_Amber", (0.64, 0.22, 0.045), roughness=0.48, noise_scale=12.0, noise_var=0.16)
    M["ivy_gold"] = _make_simple("Mat_Ivy_Gold", (0.72, 0.46, 0.065), roughness=0.48, noise_scale=12.0, noise_var=0.15)
    M["sunflower_petal"] = _make_simple("Mat_Sunflower_Petal", (0.86, 0.60, 0.04), roughness=0.55)
    M["sunflower_center"] = _make_simple("Mat_Sunflower_Center", (0.12, 0.06, 0.025), roughness=0.80)
    M["lavender"] = _make_simple("Mat_Lavender", (0.34, 0.18, 0.54), roughness=0.65)
    M["geranium_red"] = _make_simple("Mat_Geranium_Red", (0.66, 0.06, 0.07), roughness=0.52)

    # Emissive Lighting Elements (calibrated for AgX - rich warm honey-amber glow, never blown-out flat white!)
    # Rich textured warm interior window glow (subtle cozy amber curtain/room depth variation!)
    mat_wg, nt_wg, bsdf_wg, _ = _new_mat("Mat_Warm_Glass_Glow")
    tc_wg = _tex_coord(nt_wg, loc=(-900, 0))
    nw_wg = nt_wg.nodes.new("ShaderNodeTexNoise")
    nw_wg.inputs["Scale"].default_value = 2.4
    nw_wg.inputs["Detail"].default_value = 4.0
    nw_wg.location = (-600, 120)
    nt_wg.links.new(tc_wg.outputs["Object"], nw_wg.inputs["Vector"])
    ramp_wg = nt_wg.nodes.new("ShaderNodeValToRGB")
    ramp_wg.location = (-300, 120)
    ramp_wg.color_ramp.elements[0].position = 0.25
    ramp_wg.color_ramp.elements[0].color = (0.72, 0.34, 0.08, 1.0)
    ramp_wg.color_ramp.elements[1].position = 0.78
    ramp_wg.color_ramp.elements[1].color = (1.00, 0.66, 0.24, 1.0)
    nt_wg.links.new(nw_wg.outputs["Fac"], ramp_wg.inputs["Fac"])
    nt_wg.links.new(ramp_wg.outputs["Color"], bsdf_wg.inputs["Base Color"])
    nt_wg.links.new(ramp_wg.outputs["Color"], bsdf_wg.inputs["Emission Color"])
    bsdf_wg.inputs["Emission Strength"].default_value = 1.65
    bsdf_wg.inputs["Roughness"].default_value = 0.14
    bsdf_wg.inputs["Coat Weight"].default_value = 0.45
    M["warm_glass_glow"] = mat_wg

    M["tram_clerestory_glow"] = _make_emissive("Mat_Tram_Clerestory_Glow", (1.0, 0.56, 0.16), strength=1.55, base_color=(0.90, 0.62, 0.26), roughness=0.20)
    M["lantern_glow"] = _make_emissive("Mat_Lantern_Glow", (1.0, 0.68, 0.24), strength=20.0, base_color=(1.0, 0.85, 0.54), roughness=0.12)
    M["fairy_bulb"] = _make_emissive("Mat_Fairy_Bulb", (1.0, 0.68, 0.24), strength=18.0, base_color=(1.0, 0.88, 0.58), roughness=0.10)
    M["headlamp_glow"] = _make_emissive("Mat_Headlamp_Glow", (1.0, 0.74, 0.32), strength=24.0, base_color=(1.0, 0.90, 0.65), roughness=0.08)

    # Image-Textured Signs & Illuminated Clock Dial (warm honey-gold backlit glow under AgX!)
    mat_cd = _make_image_mat("Mat_Clock_Dial", "clock_dial.png", roughness=0.24, emission_strength=0.0)
    nt_cd = mat_cd.node_tree
    bsdf_cd = [n for n in nt_cd.nodes if n.type == "BSDF_PRINCIPLED"][0]
    tex_cd = [n for n in nt_cd.nodes if n.type == "TEX_IMAGE"][0]
    tint_cd = _mix_rgba(nt_cd, 1.0, tex_cd.outputs["Color"], (1.0, 0.82, 0.46, 1.0), blend_type="MULTIPLY", loc=(-60, -80))
    nt_cd.links.new(tint_cd.outputs[2], bsdf_cd.inputs["Emission Color"])
    bsdf_cd.inputs["Emission Strength"].default_value = 1.75
    M["clock_dial"] = mat_cd
    M["bakery_sign"] = _make_image_mat("Mat_Bakery_Sign", "bakery_sign.png", roughness=0.26, coat=0.35, emission_strength=0.45)
    M["tram_route_front"] = _make_image_mat("Mat_Tram_Route_Front", "tram_route_front.png", roughness=0.20, emission_strength=2.2)
    M["tram_side_plate"] = _make_image_mat("Mat_Tram_Side_Plate", "tram_side_plate.png", roughness=0.28, coat=0.25, emission_strength=0.12)
    M["cafe_chalkboard"] = _make_image_mat("Mat_Cafe_Chalkboard", "cafe_chalkboard.png", roughness=0.82)
    M["kiosk_poster"] = _make_image_mat("Mat_Kiosk_Poster", "kiosk_poster.png", roughness=0.62)
    M["tram_stop_sign"] = _make_image_mat("Mat_Tram_Stop_Sign", "tram_stop_sign.png", roughness=0.22, coat=0.40)

    return M
