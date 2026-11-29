"""Rainy-night stylized Cycles PBR & neon materials for Diorama #2 (24H Rainy Konbini)."""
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
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _mix_rgb(nt, fac, col_a, col_b, blend_type="MIX", loc=(0, 0)):
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    mix.clamp_factor = True
    mix.location = loc
    if isinstance(fac, (int, float)):
        mix.inputs["Factor"].default_value = fac
    else:
        nt.links.new(fac, mix.inputs["Factor"])
    if isinstance(col_a, tuple):
        mix.inputs["A"].default_value = (*col_a, 1.0) if len(col_a) == 3 else col_a
    else:
        nt.links.new(col_a, mix.inputs["A"])
    if isinstance(col_b, tuple):
        mix.inputs["B"].default_value = (*col_b, 1.0) if len(col_b) == 3 else col_b
    else:
        nt.links.new(col_b, mix.inputs["B"])
    return mix


def make_painterly_mat(
    name,
    color_a,
    color_b=None,
    roughness=0.55,
    rough_spread=0.10,
    metallic=0.0,
    noise_scale=6.0,
    bump_strength=0.06,
    ao_darken=0.24,
    ao_dist=0.50,
    coat_weight=0.0,
    coat_roughness=0.08,
    spec_ior=0.5,
):
    """Stylized painterly surface with rain-damp variation, AO crevice darkening & clearcoat sheen."""
    mat, nt, bsdf, _ = _new_mat(name)
    if color_b is None:
        color_b = tuple(max(0.0, min(1.0, c * 0.84)) for c in color_a[:3])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-860, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, 120)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.5
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    mix_col = _mix_rgb(nt, noise.outputs["Fac"], color_a, color_b, "MIX", loc=(-320, 150))

    if ao_darken > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ao.location = (-320, -100)
        ao_col = tuple(max(0.0, c * (1.0 - ao_darken * 1.45)) for c in color_b[:3])
        nt.links.new(mix_col.outputs["Result"], ao.inputs["Color"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.location = (-100, -100)
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.95
        mr.inputs["To Min"].default_value = ao_darken
        mr.inputs["To Max"].default_value = 0.0
        nt.links.new(ao.outputs["AO"], mr.inputs["Value"])
        mix_ao = _mix_rgb(nt, mr.outputs["Result"], mix_col.outputs["Result"], ao_col, "MIX", loc=(40, 120))
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.location = (-100, -280)
    mr_r.inputs["From Min"].default_value = 0.22
    mr_r.inputs["From Max"].default_value = 0.78
    mr_r.inputs["To Min"].default_value = max(0.03, roughness - rough_spread)
    mr_r.inputs["To Max"].default_value = min(0.98, roughness + rough_spread)
    nt.links.new(noise.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = coat_roughness

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (40, -220)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_wet_asphalt_mat(name="Asphalt_Wet_Road"):
    """Glossy rain-soaked urban asphalt with patchy wet/damp roughness variation for neon streaks."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-950, 0)

    # Large damp puddle variation across road
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.75
    n_macro.inputs["Detail"].default_value = 4.0
    n_macro.inputs["Roughness"].default_value = 0.55
    n_macro.location = (-680, 180)
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    # Fine asphalt pebble grain
    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.inputs["Scale"].default_value = 26.0
    n_grain.inputs["Detail"].default_value = 8.0
    n_grain.inputs["Roughness"].default_value = 0.72
    n_grain.location = (-680, -140)
    nt.links.new(tc.outputs["Object"], n_grain.inputs["Vector"])

    mix_col = _mix_rgb(nt, n_macro.outputs["Fac"], (0.032, 0.038, 0.048), (0.068, 0.075, 0.088), "MIX", loc=(-300, 180))
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    # Wet patches get super low roughness (0.06) while drier patches stay ~0.32
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.location = (-260, -20)
    mr_r.inputs["From Min"].default_value = 0.34
    mr_r.inputs["From Max"].default_value = 0.68
    mr_r.inputs["To Min"].default_value = 0.06
    mr_r.inputs["To Max"].default_value = 0.34
    nt.links.new(n_macro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.62
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    # Dampen asphalt bump slightly where water pools
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -200)
    bump.inputs["Strength"].default_value = 0.075
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(n_grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_water_puddle_mat(name="Water_Puddle_Mirror"):
    """Mirror-like rain puddle catching vivid neon, streetlight & storefront reflections with soft ripples."""
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.028, 0.038, 0.052, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.018
    bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.96
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.012

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, -180)

    # Subtle raindrop concentric waves + fine capillary micro-ripple
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.rings_direction = "Z"
    wave.inputs["Scale"].default_value = 4.2
    wave.inputs["Distortion"].default_value = 1.8
    wave.inputs["Detail"].default_value = 2.0
    wave.location = (-560, -120)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 3.0
    noise.location = (-560, -340)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    math_mix = nt.nodes.new("ShaderNodeMath")
    math_mix.operation = "MULTIPLY_ADD"
    math_mix.inputs[1].default_value = 0.45
    math_mix.location = (-280, -200)
    nt.links.new(wave.outputs["Fac"], math_mix.inputs[0])
    nt.links.new(noise.outputs["Fac"], math_mix.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.014
    bump.inputs["Distance"].default_value = 0.008
    bump.location = (-40, -200)
    nt.links.new(math_mix.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_viaduct_concrete_mat(name="Viaduct_Concrete", mossy_base=False):
    """Brutalist weathered wet highway concrete with rain streaks, AO grime & optional mossy base."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, 0)

    # Stretched vertical rain-streak noise
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.6, 1.6, 0.35)
    mapping.location = (-840, 180)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 2.4
    n_streak.inputs["Detail"].default_value = 6.0
    n_streak.inputs["Roughness"].default_value = 0.65
    n_streak.location = (-600, 180)
    nt.links.new(mapping.outputs["Vector"], n_streak.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 11.0
    n_fine.inputs["Detail"].default_value = 5.0
    n_fine.location = (-600, -140)
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    mix_base = _mix_rgb(nt, n_streak.outputs["Fac"], (0.31, 0.33, 0.36), (0.19, 0.21, 0.24), "MIX", loc=(-340, 200))

    if mossy_base:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-840, -260)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

        mr_z = nt.nodes.new("ShaderNodeMapRange")
        mr_z.location = (-580, -340)
        mr_z.inputs["From Min"].default_value = 0.0
        mr_z.inputs["From Max"].default_value = 0.28
        mr_z.inputs["To Min"].default_value = 0.68
        mr_z.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])

        mix_moss = _mix_rgb(nt, mr_z.outputs["Result"], mix_base.outputs["Result"], (0.10, 0.15, 0.10), "MIX", loc=(-120, 200))
        col_out = mix_moss.outputs["Result"]
    else:
        col_out = mix_base.outputs["Result"]

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.90
    ao.location = (-120, -40)
    mr_ao = nt.nodes.new("ShaderNodeMapRange")
    mr_ao.location = (60, -40)
    mr_ao.inputs["From Min"].default_value = 0.20
    mr_ao.inputs["From Max"].default_value = 0.95
    mr_ao.inputs["To Min"].default_value = 0.42
    mr_ao.inputs["To Max"].default_value = 0.0
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

    mix_ao = _mix_rgb(nt, mr_ao.outputs["Result"], col_out, (0.08, 0.09, 0.11), "MIX", loc=(60, 180))
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.location = (-60, -240)
    mr_r.inputs["From Min"].default_value = 0.25
    mr_r.inputs["From Max"].default_value = 0.75
    mr_r.inputs["To Min"].default_value = 0.36
    mr_r.inputs["To Max"].default_value = 0.72
    nt.links.new(n_streak.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.28
        bsdf.inputs["Coat Roughness"].default_value = 0.22

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.025
    bump.location = (80, -240)
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_image_mat(name, filename, roughness=0.28, emission_strength=0.0, coat_weight=0.45):
    mat, nt, bsdf, _ = _new_mat(name)
    path = os.path.join(TEX_DIR, filename)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-360, 100)
    if os.path.exists(path):
        img = bpy.data.images.load(path, check_existing=True)
        tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_glass_mat(name="Glass_Clear", tint=(0.88, 0.96, 0.98), roughness=0.025, alpha=0.12):
    """Crystal-clear storefront / booth glass: Transparent + Fresnel Glossy + Is Shadow Ray -> Transparent."""
    mat, nt, _, _ = _new_mat(name)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (
        0.94 + 0.06 * tint[0],
        0.94 + 0.06 * tint[1],
        0.94 + 0.06 * tint[2],
        1.0,
    )
    transp.location = (-120, 120)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (*tint, 1.0)
    glossy.inputs["Roughness"].default_value = roughness
    glossy.location = (-120, -100)

    fresnel = nt.nodes.new("ShaderNodeLayerWeight")
    fresnel.inputs["Blend"].default_value = alpha
    fresnel.location = (-120, 280)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-120, 440)

    mix1 = nt.nodes.new("ShaderNodeMixShader")
    mix1.location = (180, 60)
    nt.links.new(fresnel.outputs["Facing"], mix1.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix1.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix1.inputs[2])

    mix_shadow = nt.nodes.new("ShaderNodeMixShader")
    mix_shadow.location = (380, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shadow.inputs["Fac"])
    nt.links.new(mix1.outputs["Shader"], mix_shadow.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shadow.inputs[2])

    nt.links.new(mix_shadow.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_rain_streak_mat(name="Rain_Streak"):
    """Delicate sparse falling rain streak catching backlight without casting shadows or clutter."""
    mat, nt, _, _ = _new_mat(name)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    transp.location = (-120, 140)

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.78, 0.88, 1.0, 1.0)
    emit.inputs["Strength"].default_value = 1.65
    emit.location = (-120, -40)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.90, 0.96, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.04
    glossy.location = (-120, -200)

    mix_eg = nt.nodes.new("ShaderNodeMixShader")
    mix_eg.inputs["Fac"].default_value = 0.45
    mix_eg.location = (80, -100)
    nt.links.new(emit.outputs["Emission"], mix_eg.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_eg.inputs[2])

    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    mix_vis.inputs["Fac"].default_value = 0.095
    mix_vis.location = (240, 40)
    nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(mix_eg.outputs["Shader"], mix_vis.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (40, 260)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (380, 40)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])

    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_steam_mat(name="Oden_Steam"):
    """Subtle warm translucent steam wisp above oden pot."""
    mat, nt, _, _ = _new_mat(name)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (460, 0)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    transp.location = (-100, 120)

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (1.0, 0.94, 0.84, 1.0)
    emit.inputs["Strength"].default_value = 1.2
    emit.location = (-100, -80)

    mix1 = nt.nodes.new("ShaderNodeMixShader")
    mix1.inputs["Fac"].default_value = 0.18
    mix1.location = (140, 20)
    nt.links.new(transp.outputs["BSDF"], mix1.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix1.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (20, 240)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (300, 20)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix1.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_emissive_mat(name, color, strength=6.0, roughness=0.20):
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def make_foliage_mat(name, col_dark, col_bright):
    """Wet midnight foliage with textured leaf-mottle & soft damp sheen (never plastic spheres!)."""
    mat, nt, bsdf, _ = _new_mat(name)
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-740, 180)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, -80)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    noise.location = (-500, -80)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix = _mix_rgb(nt, obj_info.outputs["Random"], col_dark, col_bright, "MIX", loc=(-240, 140))
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.52
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.28
        bsdf.inputs["Coat Roughness"].default_value = 0.24
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.02
    bump.location = (20, -160)
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_material_library():
    """Build and return dictionary of all diorama materials."""
    m = {}

    # 1. Cutaway Base & Wet Roads / Sidewalks
    m["base_earth"] = make_painterly_mat("Base_Earth", (0.14, 0.12, 0.11), (0.09, 0.08, 0.075), roughness=0.92, noise_scale=3.5, bump_strength=0.14)
    m["base_stone_lip"] = make_painterly_mat("Base_Stone_Lip", (0.28, 0.30, 0.33), (0.20, 0.22, 0.25), roughness=0.68, noise_scale=5.0, bump_strength=0.09, coat_weight=0.25)
    m["plinth_dark"] = make_painterly_mat("Plinth_Dark", (0.06, 0.07, 0.09), (0.04, 0.05, 0.06), roughness=0.40, metallic=0.55)
    m["asphalt_road"] = make_wet_asphalt_mat("Asphalt_Wet_Road")
    m["asphalt_wet_rim"] = make_painterly_mat("Asphalt_Wet_Rim", (0.022, 0.026, 0.034), (0.016, 0.020, 0.026), roughness=0.11, rough_spread=0.04, noise_scale=12.0, bump_strength=0.03, ao_darken=0.10, coat_weight=0.90, coat_roughness=0.04)
    m["puddle"] = make_water_puddle_mat("Water_Puddle_Mirror")
    m["road_paint"] = make_painterly_mat("Road_Paint_Wet", (0.78, 0.80, 0.82), (0.64, 0.66, 0.68), roughness=0.28, noise_scale=14.0, bump_strength=0.04, ao_darken=0.14, coat_weight=0.68, coat_roughness=0.06)
    m["road_yellow"] = make_painterly_mat("Road_Yellow_Wet", (0.88, 0.62, 0.12), (0.72, 0.48, 0.08), roughness=0.28, noise_scale=12.0, bump_strength=0.04, coat_weight=0.65, coat_roughness=0.06)
    m["sidewalk_tile"] = make_painterly_mat("Sidewalk_Wet_Tile", (0.29, 0.31, 0.34), (0.22, 0.24, 0.27), roughness=0.24, rough_spread=0.08, noise_scale=6.5, bump_strength=0.05, ao_darken=0.26, coat_weight=0.72, coat_roughness=0.06)
    m["sidewalk_tile_alt"] = make_painterly_mat("Sidewalk_Wet_Alt", (0.35, 0.36, 0.38), (0.27, 0.28, 0.31), roughness=0.26, rough_spread=0.08, noise_scale=7.0, bump_strength=0.05, ao_darken=0.24, coat_weight=0.66, coat_roughness=0.07)
    m["curb_stone"] = make_painterly_mat("Curb_Wet_Stone", (0.32, 0.33, 0.35), (0.24, 0.25, 0.27), roughness=0.34, noise_scale=8.0, bump_strength=0.07, ao_darken=0.28, coat_weight=0.55)
    m["curb_black"] = make_painterly_mat("Curb_Hazard_Black", (0.05, 0.055, 0.065), (0.035, 0.04, 0.048), roughness=0.30, noise_scale=10.0, bump_strength=0.05, coat_weight=0.55)
    m["curb_yellow"] = make_painterly_mat("Curb_Hazard_Yellow", (0.90, 0.68, 0.10), (0.76, 0.56, 0.08), roughness=0.28, noise_scale=10.0, bump_strength=0.05, coat_weight=0.58)
    m["tactile_yellow"] = make_painterly_mat("Tactile_Yellow", (0.86, 0.68, 0.14), (0.74, 0.56, 0.10), roughness=0.32, noise_scale=16.0, bump_strength=0.08, coat_weight=0.52)
    m["wet_soil"] = make_painterly_mat("Wet_Soil", (0.08, 0.09, 0.06), (0.05, 0.06, 0.04), roughness=0.78, noise_scale=9.0, bump_strength=0.16)

    # 2. Brutalist Highway Viaduct
    m["viaduct_concrete"] = make_viaduct_concrete_mat("Viaduct_Concrete", mossy_base=False)
    m["viaduct_pier"] = make_viaduct_concrete_mat("Viaduct_Pier_Mossy", mossy_base=True)
    m["viaduct_asphalt"] = make_wet_asphalt_mat("Viaduct_Highway_Asphalt")
    m["steel_bearing"] = make_painterly_mat("Steel_Bearing", (0.11, 0.12, 0.14), (0.07, 0.08, 0.10), roughness=0.36, metallic=0.82, noise_scale=10.0, bump_strength=0.05, coat_weight=0.30)
    m["galv_steel"] = make_painterly_mat("Galv_Steel", (0.56, 0.60, 0.64), (0.44, 0.48, 0.52), roughness=0.30, metallic=0.86, noise_scale=12.0, bump_strength=0.03, coat_weight=0.35)
    m["metal_dark"] = make_painterly_mat("Metal_Dark", (0.11, 0.13, 0.15), (0.07, 0.08, 0.10), roughness=0.32, metallic=0.72, noise_scale=10.0, bump_strength=0.03, coat_weight=0.45)
    m["metal_pole"] = make_painterly_mat("Metal_Pole_Slate", (0.20, 0.24, 0.28), (0.14, 0.17, 0.21), roughness=0.34, metallic=0.68, noise_scale=9.0, bump_strength=0.03, coat_weight=0.42)
    m["concrete_pole"] = make_painterly_mat("Concrete_Pole", (0.38, 0.40, 0.42), (0.28, 0.30, 0.33), roughness=0.62, noise_scale=6.0, bump_strength=0.08, coat_weight=0.28)
    m["wire_black"] = make_painterly_mat("Wire_Black", (0.04, 0.045, 0.055), (0.025, 0.03, 0.038), roughness=0.35, coat_weight=0.50)

    # 3. 24H Convenience Store Architecture & Interior
    m["store_tile"] = make_painterly_mat("Store_Exterior_Tile", (0.76, 0.78, 0.80), (0.66, 0.68, 0.71), roughness=0.26, noise_scale=8.0, bump_strength=0.04, ao_darken=0.22, coat_weight=0.62, coat_roughness=0.06)
    m["store_plinth"] = make_painterly_mat("Store_Plinth", (0.14, 0.16, 0.18), (0.09, 0.11, 0.13), roughness=0.28, noise_scale=9.0, bump_strength=0.05, coat_weight=0.65)
    m["store_floor"] = make_painterly_mat("Store_Interior_Floor", (0.86, 0.82, 0.74), (0.78, 0.74, 0.66), roughness=0.20, noise_scale=7.0, bump_strength=0.02, ao_darken=0.14, coat_weight=0.55)
    m["store_wall_in"] = make_painterly_mat("Store_Interior_Wall", (0.94, 0.92, 0.86), (0.88, 0.85, 0.79), roughness=0.65, noise_scale=4.0, bump_strength=0.02, ao_darken=0.14)
    m["counter_wood"] = make_painterly_mat("Counter_Wood", (0.64, 0.44, 0.26), (0.50, 0.33, 0.18), roughness=0.40, noise_scale=9.0, bump_strength=0.04, coat_weight=0.35)
    m["counter_top"] = make_painterly_mat("Counter_Top", (0.92, 0.90, 0.84), (0.86, 0.84, 0.78), roughness=0.26, coat_weight=0.45)
    m["shelf_white"] = make_painterly_mat("Shelf_White", (0.92, 0.92, 0.90), (0.85, 0.86, 0.84), roughness=0.32, coat_weight=0.25)
    m["broth_amber"] = make_painterly_mat("Oden_Broth", (0.68, 0.42, 0.14), (0.54, 0.32, 0.10), roughness=0.08, coat_weight=0.95)
    m["glass_clear"] = make_glass_mat("Glass_Store_Clear", tint=(0.88, 0.96, 0.98), roughness=0.022, alpha=0.10)
    m["glass_booth"] = make_glass_mat("Glass_Payphone", tint=(0.76, 0.96, 0.90), roughness=0.035, alpha=0.18)
    m["glass_umbrella"] = make_glass_mat("Glass_Umbrella_Vinyl", tint=(0.84, 0.93, 1.0), roughness=0.06, alpha=0.32)
    m["rain_streak"] = make_rain_streak_mat("Rain_Streak")
    m["steam"] = make_steam_mat("Oden_Steam")

    # 4. Colorful Store Snacks / Groceries
    snack_colors = {
        "snack_red": (0.86, 0.18, 0.16),
        "snack_orange": (0.94, 0.46, 0.12),
        "snack_yellow": (0.96, 0.78, 0.14),
        "snack_green": (0.14, 0.64, 0.34),
        "snack_blue": (0.16, 0.48, 0.86),
        "snack_pink": (0.90, 0.36, 0.56),
        "snack_purple": (0.52, 0.26, 0.72),
        "snack_cream": (0.94, 0.88, 0.74),
        "snack_brown": (0.42, 0.24, 0.12),
    }
    for sname, scol in snack_colors.items():
        m[sname] = make_painterly_mat(sname, scol, roughness=0.36, noise_scale=12.0, bump_strength=0.02, ao_darken=0.12, coat_weight=0.35)

    # 5. Vehicles & Street Storytelling Props
    m["car_white"] = make_painterly_mat("Car_Kei_White", (0.88, 0.89, 0.87), (0.78, 0.80, 0.79), roughness=0.16, metallic=0.08, noise_scale=6.0, bump_strength=0.008, ao_darken=0.18, coat_weight=0.92, coat_roughness=0.04)
    m["car_taxi"] = make_painterly_mat("Car_Viaduct_Taxi", (0.10, 0.14, 0.22), (0.06, 0.09, 0.15), roughness=0.14, metallic=0.42, noise_scale=6.0, bump_strength=0.006, ao_darken=0.08, coat_weight=0.95, coat_roughness=0.03)
    m["car_taxi_top"] = make_painterly_mat("Car_Viaduct_TaxiTop", (0.78, 0.80, 0.82), (0.66, 0.69, 0.72), roughness=0.18, metallic=0.18, noise_scale=6.0, bump_strength=0.006, ao_darken=0.10, coat_weight=0.90, coat_roughness=0.04)
    m["car_glass"] = make_painterly_mat("Car_Glass_Dark", (0.025, 0.042, 0.068), (0.018, 0.030, 0.052), roughness=0.03, metallic=0.16, noise_scale=4.0, bump_strength=0.0, ao_darken=0.0, coat_weight=1.0, coat_roughness=0.02, spec_ior=0.95)
    m["rubber"] = make_painterly_mat("Rubber_Wet", (0.06, 0.065, 0.072), (0.04, 0.045, 0.05), roughness=0.52, noise_scale=16.0, bump_strength=0.06, coat_weight=0.35)
    m["postbox_red"] = make_painterly_mat("Postbox_Red", (0.82, 0.11, 0.09), (0.66, 0.08, 0.07), roughness=0.22, metallic=0.22, noise_scale=8.0, bump_strength=0.02, coat_weight=0.80, coat_roughness=0.05)
    m["booth_teal"] = make_painterly_mat("Booth_Emerald", (0.07, 0.42, 0.34), (0.05, 0.32, 0.26), roughness=0.26, metallic=0.48, noise_scale=8.0, bump_strength=0.02, coat_weight=0.72)
    m["vending_white"] = make_painterly_mat("Vending_White", (0.86, 0.89, 0.92), (0.76, 0.80, 0.84), roughness=0.24, coat_weight=0.65)
    m["vending_red"] = make_painterly_mat("Vending_Coral", (0.82, 0.22, 0.16), (0.68, 0.16, 0.12), roughness=0.24, coat_weight=0.65)
    m["bin_green"] = make_painterly_mat("Bin_Green", (0.10, 0.46, 0.28), (0.07, 0.34, 0.20), roughness=0.34, coat_weight=0.50)
    m["bin_grey"] = make_painterly_mat("Bin_Grey", (0.28, 0.31, 0.35), (0.21, 0.24, 0.27), roughness=0.38, coat_weight=0.45)
    m["tarp_blue"] = make_painterly_mat("Tarp_Blue", (0.14, 0.30, 0.56), (0.10, 0.22, 0.44), roughness=0.35, coat_weight=0.55)
    m["ceramic_white"] = make_painterly_mat("Ceramic_White", (0.90, 0.90, 0.88), (0.82, 0.82, 0.80), roughness=0.22, coat_weight=0.55)
    m["umb_navy"] = make_painterly_mat("Umbrella_Navy", (0.12, 0.22, 0.48), (0.08, 0.15, 0.36), roughness=0.24, coat_weight=0.70)
    m["umb_yellow"] = make_painterly_mat("Umbrella_Yellow", (0.94, 0.72, 0.12), (0.82, 0.58, 0.08), roughness=0.24, coat_weight=0.70)
    m["umb_coral"] = make_painterly_mat("Umbrella_Coral", (0.90, 0.30, 0.24), (0.76, 0.22, 0.18), roughness=0.24, coat_weight=0.70)

    # Foliage & wet moss
    m["shrub_wet"] = make_foliage_mat("Shrub_Wet_Dark", (0.05, 0.14, 0.07), (0.11, 0.26, 0.12))
    m["moss_wet"] = make_foliage_mat("Moss_Wet", (0.08, 0.18, 0.06), (0.16, 0.30, 0.09))

    # 6. Neon & Emissive Practical Shaders (calibrated for rich vivid AgX colors!)
    m["fascia_green"] = make_emissive_mat("Fascia_Green_Glow", (0.02, 0.68, 0.32), strength=2.2)
    m["fascia_orange"] = make_emissive_mat("Fascia_Orange_Glow", (0.98, 0.28, 0.08), strength=2.4)
    m["fascia_white"] = make_emissive_mat("Fascia_White_Glow", (0.98, 0.95, 0.88), strength=1.15)
    m["neon_cyan"] = make_emissive_mat("Neon_Cyan", (0.06, 0.96, 0.80), strength=8.5)
    m["neon_coral"] = make_emissive_mat("Neon_Coral", (1.0, 0.24, 0.10), strength=8.5)
    m["neon_amber"] = make_emissive_mat("Neon_Amber", (1.0, 0.62, 0.12), strength=8.5)
    m["ceiling_led"] = make_emissive_mat("Ceiling_LED_Warm", (1.0, 0.92, 0.78), strength=5.8)
    m["oden_warm"] = make_emissive_mat("Oden_Warm_Glow", (1.0, 0.66, 0.20), strength=7.5)
    m["highway_lamp"] = make_emissive_mat("Highway_Sodium_Amber", (1.0, 0.56, 0.14), strength=16.0)
    m["headlight"] = make_emissive_mat("Headlight_Warm", (1.0, 0.88, 0.62), strength=16.0)
    m["taillight"] = make_emissive_mat("Taillight_Ruby", (1.0, 0.06, 0.04), strength=15.0)
    m["traffic_red"] = make_emissive_mat("Traffic_Red", (1.0, 0.06, 0.04), strength=16.0)
    m["traffic_green"] = make_emissive_mat("Traffic_Green", (0.06, 1.0, 0.42), strength=11.0)
    m["taxi_sign"] = make_emissive_mat("Taxi_Roof_Glow", (1.0, 0.70, 0.12), strength=7.5)

    # 7. PIL Image Backlit / Neon Textures (balanced emission + clean satin sheen so text never washes out!)
    m["signboard_main"] = make_image_mat("Signboard_Main", "signboard_main.png", roughness=0.35, emission_strength=1.22, coat_weight=0.22)
    m["signboard_side"] = make_image_mat("Signboard_Side", "signboard_side.png", roughness=0.35, emission_strength=1.22, coat_weight=0.22)
    m["neon_vertical"] = make_image_mat("Neon_Vertical", "neon_vertical.png", roughness=0.38, emission_strength=2.15, coat_weight=0.16)
    m["vending_cold"] = make_image_mat("Vending_Cold", "vending_cold.png", roughness=0.32, emission_strength=1.28, coat_weight=0.28)
    m["vending_hot"] = make_image_mat("Vending_Hot", "vending_hot.png", roughness=0.32, emission_strength=1.28, coat_weight=0.28)
    m["cooler_drinks"] = make_image_mat("Cooler_Drinks", "cooler_drinks.png", roughness=0.28, emission_strength=1.10, coat_weight=0.35)
    m["highway_sign"] = make_image_mat("Highway_Sign", "highway_sign.png", roughness=0.28, emission_strength=1.10, coat_weight=0.35)
    m["clearance_sign"] = make_image_mat("Clearance_Sign", "clearance_sign.png", roughness=0.32, emission_strength=0.45, coat_weight=0.28)
    m["store_poster"] = make_image_mat("Store_Poster", "store_poster.png", roughness=0.38, emission_strength=0.42, coat_weight=0.18)
    m["phone_sign"] = make_image_mat("Phone_Sign", "phone_sign.png", roughness=0.28, emission_strength=1.65, coat_weight=0.28)

    return m
