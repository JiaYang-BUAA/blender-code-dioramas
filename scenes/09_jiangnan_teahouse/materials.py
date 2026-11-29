"""
Procedural & Image-based PBR materials for Diorama #8:
"江南烟雨石拱桥与临水茶肆"
Blender 5.2 LTS API compliant (ShaderNodeMix RGBA, Principled BSDF 5.2 sockets).
"""

import os
import bpy

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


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
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _mix_rgba(nt, loc, blend_type="MIX"):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = blend_type
    node.location = loc
    return node


def _load_image_node(nt, filename, loc, colorspace="sRGB"):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = loc
    return tex


def create_all_materials():
    mats = {}

    # 1. Museum Dark Charcoal Plinth Skirt
    mat, nt, bsdf, _ = _new_mat("mat_plinth_slate")
    bsdf.inputs["Base Color"].default_value = (0.042, 0.048, 0.055, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["plinth_slate"] = mat

    # 2. Cutaway Moist Dark Slate-Stone & Earth Strata (clean museum cross-section, zero zebra stripes!)
    mat, nt, bsdf, _ = _new_mat("mat_cutaway_earth")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Soft organic geological stone/earth noise stretched gently horizontally
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.55, 0.55, 2.2)
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.4
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    # Height-based strata gradient (darker deep bedrock -> moist earth -> upper stone foundation)
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = -1.35
    map_z.inputs["From Max"].default_value = 0.38
    map_z.inputs["To Min"].default_value = 0.0
    map_z.inputs["To Max"].default_value = 1.0
    map_z.clamp = True
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    math_mix = nt.nodes.new("ShaderNodeMath")
    math_mix.operation = "MULTIPLY_ADD"
    math_mix.inputs[1].default_value = 0.65
    nt.links.new(map_z.outputs["Result"], math_mix.inputs[0])
    math_n = nt.nodes.new("ShaderNodeMath")
    math_n.operation = "MULTIPLY"
    math_n.inputs[1].default_value = 0.35
    nt.links.new(noise.outputs["Fac"], math_n.inputs[0])
    nt.links.new(math_n.outputs["Value"], math_mix.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0.045, 0.050, 0.055, 1.0)
    e1 = ramp.color_ramp.elements.new(0.55)
    e1.color = (0.082, 0.088, 0.086, 1.0)
    ramp.color_ramp.elements[2].position = 0.88
    ramp.color_ramp.elements[2].color = (0.125, 0.132, 0.130, 1.0)
    nt.links.new(math_mix.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.74
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["cutaway_earth"] = mat

    # 3. Wet Jiangnan Bluestone Flagstones (青石板) — rain-slicked clearcoat + subtle slab color variation
    mat, nt, bsdf, _ = _new_mat("mat_bluestone_wet")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise_big = nt.nodes.new("ShaderNodeTexNoise")
    noise_big.inputs["Scale"].default_value = 1.6
    noise_big.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], noise_big.inputs["Vector"])

    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 14.0
    noise_fine.inputs["Detail"].default_value = 9.0
    noise_fine.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise_fine.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 3.2
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])

    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.22
    ramp_col.color_ramp.elements[0].color = (0.068, 0.078, 0.086, 1.0)
    e_mid = ramp_col.color_ramp.elements.new(0.55)
    e_mid.color = (0.115, 0.128, 0.136, 1.0)
    ramp_col.color_ramp.elements[2].position = 0.85
    ramp_col.color_ramp.elements[2].color = (0.165, 0.175, 0.178, 1.0)
    nt.links.new(noise_big.outputs["Fac"], ramp_col.inputs["Fac"])

    # AO darkening in crevices
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.35
    nt.links.new(ramp_col.outputs["Color"], ao.inputs["Color"])
    mix_ao = _mix_rgba(nt, (0, 120), "MULTIPLY")
    mix_ao.inputs["Factor"].default_value = 0.45
    nt.links.new(ramp_col.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Wet puddle roughness map (slick puddles 0.10..0.34 damp stone)
    ramp_r = nt.nodes.new("ShaderNodeValToRGB")
    ramp_r.color_ramp.elements[0].position = 0.35
    ramp_r.color_ramp.elements[0].color = (0.10, 0.10, 0.10, 1.0)
    ramp_r.color_ramp.elements[1].position = 0.68
    ramp_r.color_ramp.elements[1].color = (0.34, 0.34, 0.34, 1.0)
    nt.links.new(noise_big.outputs["Fac"], ramp_r.inputs["Fac"])
    nt.links.new(ramp_r.outputs["Color"], bsdf.inputs["Roughness"])

    bsdf.inputs["Coat Weight"].default_value = 0.78
    bsdf.inputs["Coat Roughness"].default_value = 0.07
    bsdf.inputs["Specular IOR Level"].default_value = 0.55

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["bluestone_wet"] = mat

    # 4. Mossy Weathered Bridge & Canal Stone (青石拱券 — height-driven waterline damp & green moss!)
    mat, nt, bsdf, _ = _new_mat("mat_bridge_stone")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    noise_s = nt.nodes.new("ShaderNodeTexNoise")
    noise_s.inputs["Scale"].default_value = 2.6
    noise_s.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], noise_s.inputs["Vector"])

    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 18.0
    noise_fine.inputs["Detail"].default_value = 10.0
    nt.links.new(geom.outputs["Position"], noise_fine.inputs["Vector"])

    # Stone base color (cool weathered Jiangnan blue-grey granite-bluestone)
    ramp_stone = nt.nodes.new("ShaderNodeValToRGB")
    ramp_stone.color_ramp.elements[0].position = 0.25
    ramp_stone.color_ramp.elements[0].color = (0.125, 0.148, 0.162, 1.0)
    ramp_stone.color_ramp.elements[1].position = 0.80
    ramp_stone.color_ramp.elements[1].color = (0.245, 0.268, 0.278, 1.0)
    nt.links.new(noise_s.outputs["Fac"], ramp_stone.inputs["Fac"])

    # Z-height mask for waterline dark wet staining + green moss (Z < 0.92m)
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = -0.15
    map_z.inputs["From Max"].default_value = 0.96
    map_z.inputs["To Min"].default_value = 1.0
    map_z.inputs["To Max"].default_value = 0.0
    map_z.clamp = True
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    # Multiply height mask with noise for organic patchy moss
    math_moss = nt.nodes.new("ShaderNodeMath")
    math_moss.operation = "MULTIPLY"
    nt.links.new(map_z.outputs["Result"], math_moss.inputs[0])
    nt.links.new(noise_s.outputs["Fac"], math_moss.inputs[1])

    ramp_moss_mask = nt.nodes.new("ShaderNodeValToRGB")
    ramp_moss_mask.color_ramp.elements[0].position = 0.20
    ramp_moss_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_moss_mask.color_ramp.elements[1].position = 0.48
    ramp_moss_mask.color_ramp.elements[1].color = (0.90, 0.90, 0.90, 1.0)
    nt.links.new(math_moss.outputs["Value"], ramp_moss_mask.inputs["Fac"])

    # Mix moss green into stone
    mix_moss = _mix_rgba(nt, (-100, 180), "MIX")
    mix_moss.inputs["B"].default_value = (0.058, 0.165, 0.048, 1.0)
    nt.links.new(ramp_moss_mask.outputs["Color"], mix_moss.inputs["Factor"])
    nt.links.new(ramp_stone.outputs["Color"], mix_moss.inputs["A"])

    # Darken waterline band directly adjacent to water (Z < 0.30)
    map_wet = nt.nodes.new("ShaderNodeMapRange")
    map_wet.inputs["From Min"].default_value = -0.10
    map_wet.inputs["From Max"].default_value = 0.36
    map_wet.inputs["To Min"].default_value = 0.55
    map_wet.inputs["To Max"].default_value = 1.0
    map_wet.clamp = True
    nt.links.new(sep.outputs["Z"], map_wet.inputs["Value"])

    mix_wet = _mix_rgba(nt, (50, 180), "MULTIPLY")
    mix_wet.inputs["Factor"].default_value = 0.75
    nt.links.new(mix_moss.outputs["Result"], mix_wet.inputs["A"])
    nt.links.new(map_wet.outputs["Result"], mix_wet.inputs["B"])
    nt.links.new(mix_wet.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Coat Weight"].default_value = 0.52
    bsdf.inputs["Coat Roughness"].default_value = 0.14

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.018
    nt.links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["bridge_stone"] = mat

    # 5. Velvet Damp Moss Tufts (青苔)
    mat, nt, bsdf, _ = _new_mat("mat_moss_velvet")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 24.0
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.032, 0.088, 0.025, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.115, 0.225, 0.055, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.86
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["moss_velvet"] = mat

    # 6. Translucent Jade-Green Jiangnan Canal Water (翡翠江南运河水)
    # Crisp glossy reflection + luminous jade Volume Absorption showing shallow mossy riverbed cobbles!
    mat, nt, bsdf, out = _new_mat("mat_canal_water")
    bsdf.inputs["Base Color"].default_value = (0.82, 0.96, 0.91, 1.0)
    bsdf.inputs["Transmission Weight"].default_value = 0.96
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Roughness"].default_value = 0.016
    bsdf.inputs["Specular IOR Level"].default_value = 0.68

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Gentle painterly surface ripples (crisp enough for vivid lantern/arch/wall reflections!)
    noise_w1 = nt.nodes.new("ShaderNodeTexNoise")
    noise_w1.inputs["Scale"].default_value = 2.8
    noise_w1.inputs["Detail"].default_value = 4.0
    noise_w1.inputs["Roughness"].default_value = 0.40
    nt.links.new(geom.outputs["Position"], noise_w1.inputs["Vector"])

    noise_w2 = nt.nodes.new("ShaderNodeTexNoise")
    noise_w2.inputs["Scale"].default_value = 10.5
    noise_w2.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Position"], noise_w2.inputs["Vector"])

    math_w = nt.nodes.new("ShaderNodeMath")
    math_w.operation = "MULTIPLY_ADD"
    math_w.inputs[1].default_value = 0.72
    nt.links.new(noise_w1.outputs["Fac"], math_w.inputs[0])

    math_w2 = nt.nodes.new("ShaderNodeMath")
    math_w2.operation = "MULTIPLY"
    math_w2.inputs[1].default_value = 0.28
    nt.links.new(noise_w2.outputs["Fac"], math_w2.inputs[0])
    nt.links.new(math_w2.outputs["Value"], math_w.inputs[2])

    # Apply subtle ripple ONLY on horizontal top surface (Normal.Z > 0.7) so cutaway side glass stays crisp!
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    map_top = nt.nodes.new("ShaderNodeMapRange")
    map_top.inputs["From Min"].default_value = 0.5
    map_top.inputs["From Max"].default_value = 0.9
    map_top.inputs["To Min"].default_value = 0.0
    map_top.inputs["To Max"].default_value = 0.028
    map_top.clamp = True
    nt.links.new(sep_n.outputs["Z"], map_top.inputs["Value"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(map_top.outputs["Result"], bump.inputs["Strength"])
    nt.links.new(math_w.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Translucent emerald-jade Volume Absorption (luminous jade tint revealing mossy riverbed cobbles!)
    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.location = (220, -260)
    vol_abs.inputs["Color"].default_value = (0.24, 0.86, 0.68, 1.0)
    vol_abs.inputs["Density"].default_value = 0.52
    nt.links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])
    mats["canal_water"] = mat

    # 7. Luminous Jade-Mossy Riverbed Silt & River Cobbles (clearly visible through translucent jade water!)
    mat, nt, bsdf, _ = _new_mat("mat_riverbed_silt")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.14, 0.36, 0.27, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.28, 0.52, 0.39, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78
    mats["riverbed_silt"] = mat

    mat, nt, bsdf, _ = _new_mat("mat_river_cobble")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (0.16, 0.30, 0.24, 1.0)
    e_c = ramp.color_ramp.elements.new(0.55)
    e_c.color = (0.34, 0.42, 0.38, 1.0)
    ramp.color_ramp.elements[2].position = 0.85
    ramp.color_ramp.elements[2].color = (0.54, 0.56, 0.50, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.32
    mats["river_cobble"] = mat

    # 8. Hui/Jiangnan Whitewashed Lime Wall (粉墙 — with poetic subtle rainwater patina & damp base!)
    mat, nt, bsdf, _ = _new_mat("mat_lime_wall")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Vertical rain streak noise (stretched along Z!)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (2.8, 2.8, 0.45)
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])
    noise_streak = nt.nodes.new("ShaderNodeTexNoise")
    noise_streak.inputs["Scale"].default_value = 1.8
    noise_streak.inputs["Detail"].default_value = 7.0
    nt.links.new(mapping.outputs["Vector"], noise_streak.inputs["Vector"])

    noise_plaster = nt.nodes.new("ShaderNodeTexNoise")
    noise_plaster.inputs["Scale"].default_value = 22.0
    noise_plaster.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], noise_plaster.inputs["Vector"])

    # Subtle cream-white to cool ink-grey weathering streaks
    ramp_wall = nt.nodes.new("ShaderNodeValToRGB")
    ramp_wall.color_ramp.elements[0].position = 0.22
    ramp_wall.color_ramp.elements[0].color = (0.58, 0.59, 0.57, 1.0)
    e_w = ramp_wall.color_ramp.elements.new(0.48)
    e_w.color = (0.78, 0.77, 0.73, 1.0)
    ramp_wall.color_ramp.elements[2].position = 0.82
    ramp_wall.color_ramp.elements[2].color = (0.86, 0.85, 0.81, 1.0)
    nt.links.new(noise_streak.outputs["Fac"], ramp_wall.inputs["Fac"])

    # Damp base darkening near Z < 1.35m
    map_base = nt.nodes.new("ShaderNodeMapRange")
    map_base.inputs["From Min"].default_value = 0.55
    map_base.inputs["From Max"].default_value = 1.65
    map_base.inputs["To Min"].default_value = 0.68
    map_base.inputs["To Max"].default_value = 1.0
    map_base.clamp = True
    nt.links.new(sep.outputs["Z"], map_base.inputs["Value"])

    mix_damp = _mix_rgba(nt, (30, 140), "MULTIPLY")
    mix_damp.inputs["Factor"].default_value = 0.55
    nt.links.new(ramp_wall.outputs["Color"], mix_damp.inputs["A"])
    nt.links.new(map_base.outputs["Result"], mix_damp.inputs["B"])
    nt.links.new(mix_damp.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.78
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(noise_plaster.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lime_wall"] = mat

    # 9. Dark Charcoal Jiangnan Clay Roof Tiles (黛瓦 — wet satin rain sheen)
    mat, nt, bsdf, _ = _new_mat("mat_roof_tile")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 7.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.032, 0.038, 0.046, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.082, 0.092, 0.104, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Coat Weight"].default_value = 0.72
    bsdf.inputs["Coat Roughness"].default_value = 0.09
    bsdf.inputs["Specular IOR Level"].default_value = 0.55

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["roof_tile"] = mat

    # 10. Dark Chestnut Jiangnan Architectural Timber (栗壳漆木 — subtle authentic fine wood grain, zero zebra stripes!)
    mat, nt, bsdf, _ = _new_mat("mat_dark_timber")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (12.0, 12.0, 2.2)
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.048, 0.024, 0.013, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.088, 0.044, 0.022, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Coat Weight"].default_value = 0.36
    bsdf.inputs["Coat Roughness"].default_value = 0.16
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["dark_timber"] = mat

    # 11. Warm Lacquered Cedar/Elm Wood (花格窗 / 家具 / 地板 / 船舱 — fine satin cedar grain!)
    mat, nt, bsdf, _ = _new_mat("mat_warm_wood")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (10.0, 10.0, 2.5)
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.14, 0.068, 0.028, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.24, 0.125, 0.055, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Coat Weight"].default_value = 0.32
    bsdf.inputs["Coat Roughness"].default_value = 0.14
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["warm_wood"] = mat

    # 12. Warm Glowing Interior Ceiling / Plaster Back Wall
    mat, nt, bsdf, _ = _new_mat("mat_interior_wall")
    bsdf.inputs["Base Color"].default_value = (0.68, 0.58, 0.44, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    mats["interior_wall"] = mat

    # 13. Backlit Mulberry Window Paper (窗纸 — warm golden interior amber glow!)
    mat, nt, bsdf, _ = _new_mat("mat_window_paper")
    tex = _load_image_node(nt, "window_paper.png", (-240, 120))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 4.2
    bsdf.inputs["Roughness"].default_value = 0.65
    mats["window_paper"] = mat

    # 14. Carved Wooden Plaque (听雨茶肆)
    mat, nt, bsdf, _ = _new_mat("mat_plaque_tingyu")
    tex = _load_image_node(nt, "plaque_tingyu.png", (-240, 120))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    # Very gentle subtle gold sheen + tiny self-lit readability under dark eave shadow
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Coat Weight"].default_value = 0.45
    mats["plaque_tingyu"] = mat

    # 15. Cloth Vertical Tea Banner (江南茗茶 · 龙井)
    mat, nt, bsdf, _ = _new_mat("mat_banner_tea")
    tex = _load_image_node(nt, "banner_tea.png", (-240, 120))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.14
    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Subsurface Weight"].default_value = 0.12
    mats["banner_tea"] = mat

    # 16. Interior Song-Dynasty Ink-Wash Scroll (山水画轴)
    mat, nt, bsdf, _ = _new_mat("mat_scroll_painting")
    tex = _load_image_node(nt, "scroll_painting.png", (-240, 120))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.48
    bsdf.inputs["Roughness"].default_value = 0.78
    mats["scroll_painting"] = mat

    # 17. Glowing Vermilion-Red Silk Palace Lantern (红灯笼 — deep saturated crimson glow under AgX, zero pink blowout!)
    mat, nt, bsdf, _ = _new_mat("mat_lantern_red")
    tex = _load_image_node(nt, "lantern_silk.png", (-420, 120))
    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.location = (-140, 120)
    gamma.inputs["Gamma"].default_value = 1.65  # Deepens crimson-vermilion richness under AgX!
    nt.links.new(tex.outputs["Color"], gamma.inputs["Color"])
    nt.links.new(gamma.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(gamma.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.6
    bsdf.inputs["Roughness"].default_value = 0.42
    mats["lantern_red"] = mat

    # 18. Crimson Silk Tassels (灯笼流苏)
    mat, nt, bsdf, _ = _new_mat("mat_tassel_red")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.045, 0.032, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.62
    mats["tassel_red"] = mat

    # 19. Warm Honey-Amber Oiled-Paper Boat Lantern (乌篷船头灯笼 — rich honey-gold candle glow!)
    mat, nt, bsdf, _ = _new_mat("mat_lantern_boat")
    bsdf.inputs["Base Color"].default_value = (0.98, 0.48, 0.10, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.40, 0.07, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 4.2
    bsdf.inputs["Roughness"].default_value = 0.45
    mats["lantern_boat"] = mat

    # 20. Wupeng Boat Black-Oiled Woven Bamboo Canopy (乌篷黑竹篷)
    mat, nt, bsdf, _ = _new_mat("mat_wupeng_canopy")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "X"
    w1.inputs["Scale"].default_value = 32.0
    nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])
    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "Y"
    w2.inputs["Scale"].default_value = 32.0
    nt.links.new(tc.outputs["Object"], w2.inputs["Vector"])
    m_add = nt.nodes.new("ShaderNodeMath")
    m_add.operation = "ADD"
    nt.links.new(w1.outputs["Fac"], m_add.inputs[0])
    nt.links.new(w2.outputs["Fac"], m_add.inputs[1])

    bsdf.inputs["Base Color"].default_value = (0.028, 0.026, 0.025, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.12
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(m_add.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["wupeng_canopy"] = mat

    # 21. Wupeng Boat Wet Tung-Oil Dark Timber Hull
    mat, nt, bsdf, _ = _new_mat("mat_wupeng_hull")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 9.0
    wave.inputs["Distortion"].default_value = 3.5
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (0.032, 0.020, 0.012, 1.0)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (0.088, 0.052, 0.026, 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Coat Weight"].default_value = 0.70
    bsdf.inputs["Coat Roughness"].default_value = 0.09
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["wupeng_hull"] = mat

    # 22. Oiled-Paper Umbrella Canopy (油纸伞)
    mat, nt, bsdf, _ = _new_mat("mat_umbrella_paper")
    tex = _load_image_node(nt, "umbrella_oilpaper.png", (-240, 120))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.72
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    bsdf.inputs["Subsurface Weight"].default_value = 0.25
    mats["umbrella_paper"] = mat

    # 23. Weeping Willow Bark (gnarled mossy grey-brown)
    mat, nt, bsdf, _ = _new_mat("mat_willow_bark")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.5
    noise.inputs["Detail"].default_value = 10.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.068, 0.058, 0.044, 1.0)
    e_m = ramp.color_ramp.elements.new(0.60)
    e_m.color = (0.115, 0.105, 0.075, 1.0)
    ramp.color_ramp.elements[2].position = 0.85
    ramp.color_ramp.elements[2].color = (0.085, 0.135, 0.055, 1.0)  # subtle bark moss
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.022
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["willow_bark"] = mat

    # 24. Weeping Willow Leaves & Slender Twigs (烟雨嫩绿柳丝)
    mat, nt, bsdf, _ = _new_mat("mat_willow_leaf")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.4
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.065, 0.175, 0.048, 1.0)
    e_l = ramp.color_ramp.elements.new(0.55)
    e_l.color = (0.145, 0.305, 0.082, 1.0)
    ramp.color_ramp.elements[2].position = 0.85
    ramp.color_ramp.elements[2].color = (0.245, 0.395, 0.110, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.32
    bsdf.inputs["Coat Weight"].default_value = 0.42
    bsdf.inputs["Coat Roughness"].default_value = 0.14
    bsdf.inputs["Subsurface Weight"].default_value = 0.30
    mats["willow_leaf"] = mat

    # 25. Bamboo Stalk & Leaves (翠竹)
    mat, nt, bsdf, _ = _new_mat("mat_bamboo_stalk")
    bsdf.inputs["Base Color"].default_value = (0.11, 0.25, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Coat Weight"].default_value = 0.55
    mats["bamboo_stalk"] = mat

    mat, nt, bsdf, _ = _new_mat("mat_bamboo_leaf")
    bsdf.inputs["Base Color"].default_value = (0.075, 0.21, 0.065, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Coat Weight"].default_value = 0.38
    bsdf.inputs["Subsurface Weight"].default_value = 0.22
    mats["bamboo_leaf"] = mat

    # 26. Floating Lotus Pad & Pale Pink Lotus Bud
    mat, nt, bsdf, _ = _new_mat("mat_lotus_pad")
    bsdf.inputs["Base Color"].default_value = (0.068, 0.195, 0.088, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.38
    bsdf.inputs["Coat Weight"].default_value = 0.45
    bsdf.inputs["Coat Roughness"].default_value = 0.15
    mats["lotus_pad"] = mat

    mat, nt, bsdf, _ = _new_mat("mat_lotus_bud")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.46, 0.52, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Subsurface Weight"].default_value = 0.35
    mats["lotus_bud"] = mat

    # 27. Longquan Celadon Porcelain (龙泉青瓷茶具)
    mat, nt, bsdf, _ = _new_mat("mat_celadon")
    bsdf.inputs["Base Color"].default_value = (0.44, 0.62, 0.54, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Coat Weight"].default_value = 0.90
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    mats["celadon"] = mat

    # 28. Shaoxing Glazed Clay Wine/Tea Jars (绍兴陶茶坛)
    mat, nt, bsdf, _ = _new_mat("mat_clay_jar")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 10.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.14, 0.072, 0.036, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.28, 0.145, 0.072, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.32
    bsdf.inputs["Coat Weight"].default_value = 0.48
    mats["clay_jar"] = mat

    # 29. Woven Natural Bamboo Basket & Hemp Rope
    mat, nt, bsdf, _ = _new_mat("mat_bamboo_woven")
    bsdf.inputs["Base Color"].default_value = (0.44, 0.32, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.68
    mats["bamboo_woven"] = mat

    mat, nt, bsdf, _ = _new_mat("mat_hemp_rope")
    bsdf.inputs["Base Color"].default_value = (0.36, 0.28, 0.17, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["hemp_rope"] = mat

    # 30. Aged Bronze / Brass Hardware (系船环 / 牌匾挂件 / 灯笼饰件)
    mat, nt, bsdf, _ = _new_mat("mat_brass")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.42, 0.18, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.32
    mats["brass"] = mat

    # 31. Misty Spring Rain Threads (江南细雨丝 — ultra-gossamer silver-mist drizzle!)
    mat, nt, bsdf, _ = _new_mat("mat_rain_thread")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.85, 0.88, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.70, 0.80, 0.84, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.35
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Alpha"].default_value = 0.15
    mats["rain_thread"] = mat

    return mats
