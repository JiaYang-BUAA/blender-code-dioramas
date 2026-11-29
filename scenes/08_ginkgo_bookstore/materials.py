"""Reusable stylized painterly Cycles materials for Ginkgo Bookstore Diorama."""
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
    bsdf.location = (250, 0)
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
    roughness=0.65,
    metallic=0.0,
    noise_scale=6.0,
    bump_strength=0.06,
    ao_darken=0.22,
    ao_dist=0.45,
    coat_weight=0.0,
    subsurface=0.0,
):
    """Stylized painterly surface with subtle noise mottle + AO crevice darkening + light bump."""
    mat, nt, bsdf, _ = _new_mat(name)
    if color_b is None:
        color_b = tuple(max(0.0, min(1.0, c * 0.86)) for c in color_a[:3])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-850, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, 120)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    mix_col = _mix_rgb(nt, noise.outputs["Fac"], color_a, color_b, "MIX", loc=(-320, 150))

    if ao_darken > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ao.location = (-320, -100)
        ao_col = tuple(max(0.0, c * (1.0 - ao_darken * 1.4)) for c in color_b[:3])
        nt.links.new(mix_col.outputs["Result"], ao.inputs["Color"])
        # Blend darkened color where AO is low (inverted factor via MapRange)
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

    # Slight roughness variation
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.location = (-100, -280)
    mr_r.inputs["From Min"].default_value = 0.2
    mr_r.inputs["From Max"].default_value = 0.8
    mr_r.inputs["To Min"].default_value = max(0.05, roughness - 0.1)
    mr_r.inputs["To Max"].default_value = min(0.98, roughness + 0.1)
    nt.links.new(noise.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if subsurface > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        bsdf.inputs["Subsurface Scale"].default_value = 0.05

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (40, -220)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_image_mat(name, filename, roughness=0.45, emission_strength=0.0, coat_weight=0.0):
    mat, nt, bsdf, _ = _new_mat(name)
    path = os.path.join(TEX_DIR, filename)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-350, 100)
    if os.path.exists(path):
        img = bpy.data.images.load(path, check_existing=True)
        tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_glass_mat(name="Glass_Clear", tint=(0.88, 0.96, 0.97), roughness=0.04, alpha=0.22):
    """Architectural diorama glass that stays crystal clear so warm interiors read cleanly."""
    mat, nt, bsdf, out = _new_mat(name)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (550, 0)

    # Mix transparent + glossy with Fresnel so glass catches crisp sky reflections without blocking interior light
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (
        0.92 + 0.08 * tint[0],
        0.92 + 0.08 * tint[1],
        0.92 + 0.08 * tint[2],
        1.0,
    )
    transp.location = (-100, 120)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (*tint, 1.0)
    glossy.inputs["Roughness"].default_value = roughness
    glossy.location = (-100, -100)

    fresnel = nt.nodes.new("ShaderNodeLayerWeight")
    fresnel.inputs["Blend"].default_value = alpha
    fresnel.location = (-120, 280)

    # Avoid dark shadow cast by glass onto interior
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-120, 440)

    mix1 = nt.nodes.new("ShaderNodeMixShader")
    mix1.location = (180, 60)
    nt.links.new(fresnel.outputs["Facing"], mix1.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix1.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix1.inputs[2])

    mix_shadow = nt.nodes.new("ShaderNodeMixShader")
    mix_shadow.location = (370, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shadow.inputs["Fac"])
    nt.links.new(mix1.outputs["Shader"], mix_shadow.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shadow.inputs[2])

    nt.links.new(mix_shadow.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_water_puddle_mat(name="Water_Puddle"):
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.14, 0.22, 0.24, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.333
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.02
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.85

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-600, -180)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 16.0
    noise.inputs["Detail"].default_value = 3.0
    noise.location = (-360, -180)
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.022
    bump.inputs["Distance"].default_value = 0.01
    bump.location = (-100, -180)
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_emissive_mat(name, color, strength=5.0):
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.3
    return mat


def make_ginkgo_leaf_mat(name, palette_stops, translucency=0.34, roughness=0.46):
    """Lush autumn ginkgo foliage with Object-Info random gold/amber/citron variation + sunlit translucency."""
    mat, nt, bsdf, out = _new_mat(name)

    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-780, 180)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-780, -80)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.4
    noise.inputs["Detail"].default_value = 3.0
    noise.location = (-560, -80)
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    # Combine object random + spatial noise for painterly dappled canopy tones
    math_mix = nt.nodes.new("ShaderNodeMath")
    math_mix.operation = "MULTIPLY_ADD"
    math_mix.inputs[1].default_value = 0.65
    math_mix.location = (-360, 120)
    nt.links.new(obj_info.outputs["Random"], math_mix.inputs[0])

    math_n = nt.nodes.new("ShaderNodeMath")
    math_n.operation = "MULTIPLY"
    math_n.inputs[1].default_value = 0.35
    math_n.location = (-360, -60)
    nt.links.new(noise.outputs["Fac"], math_n.inputs[0])
    nt.links.new(math_n.outputs["Value"], math_mix.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-160, 160)
    cr = ramp.color_ramp
    # Remove default elements beyond 2, then populate stops
    while len(cr.elements) > 2:
        cr.elements.remove(cr.elements[-1])
    cr.elements[0].position = palette_stops[0][0]
    cr.elements[0].color = (*palette_stops[0][1], 1.0)
    cr.elements[1].position = palette_stops[-1][0]
    cr.elements[1].color = (*palette_stops[-1][1], 1.0)
    for pos, col in palette_stops[1:-1]:
        el = cr.elements.new(pos)
        el.color = (*col, 1.0)

    nt.links.new(math_mix.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25

    # Warm translucent backlighting for Ghibli-style glowing autumn leaves
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.location = (250, -240)
    nt.links.new(ramp.outputs["Color"], transl.inputs["Color"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.inputs["Fac"].default_value = translucency
    mix_sh.location = (470, 0)
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_sh.inputs[2])
    out.location = (680, 0)
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_material_library():
    """Create and return a dictionary of all scene materials."""
    m = {}

    # Base & Ground
    m["base_earth"] = make_painterly_mat("Base_Earth", (0.24, 0.20, 0.16), (0.17, 0.14, 0.11), roughness=0.92, noise_scale=3.5, bump_strength=0.14)
    m["base_stone_lip"] = make_painterly_mat("Base_Stone_Lip", (0.44, 0.45, 0.42), (0.35, 0.36, 0.33), roughness=0.84, noise_scale=5.0, bump_strength=0.10)
    m["asphalt"] = make_painterly_mat("Asphalt", (0.14, 0.16, 0.17), (0.10, 0.12, 0.13), roughness=0.72, noise_scale=12.0, bump_strength=0.11, ao_darken=0.30)
    m["asphalt_wet"] = make_painterly_mat("Asphalt_Wet", (0.07, 0.08, 0.09), (0.05, 0.06, 0.07), roughness=0.24, noise_scale=14.0, bump_strength=0.06, ao_darken=0.18, coat_weight=0.55)
    m["road_paint"] = make_painterly_mat("Road_Paint", (0.86, 0.84, 0.78), (0.75, 0.73, 0.67), roughness=0.72, noise_scale=14.0, bump_strength=0.05, ao_darken=0.16)
    m["road_yellow"] = make_painterly_mat("Road_Yellow", (0.86, 0.62, 0.16), (0.72, 0.50, 0.12), roughness=0.68, noise_scale=12.0, bump_strength=0.05)
    m["sidewalk"] = make_painterly_mat("Sidewalk_Tile", (0.60, 0.59, 0.55), (0.50, 0.49, 0.45), roughness=0.80, noise_scale=7.5, bump_strength=0.08, ao_darken=0.28)
    m["curb_stone"] = make_painterly_mat("Curb_Stone", (0.50, 0.50, 0.47), (0.40, 0.40, 0.37), roughness=0.82, noise_scale=8.0, bump_strength=0.09, ao_darken=0.28)
    m["grass_soil"] = make_painterly_mat("Grass_Soil", (0.18, 0.25, 0.12), (0.12, 0.17, 0.08), roughness=0.92, noise_scale=9.0, bump_strength=0.16)
    m["puddle"] = make_water_puddle_mat("Water_Puddle")

    # Architecture
    m["concrete_wall"] = make_painterly_mat("Concrete_Wall", (0.81, 0.79, 0.74), (0.71, 0.69, 0.64), roughness=0.78, noise_scale=4.2, bump_strength=0.06, ao_darken=0.28, ao_dist=0.60)
    m["concrete_trim"] = make_painterly_mat("Concrete_Trim", (0.68, 0.67, 0.62), (0.58, 0.57, 0.53), roughness=0.78, noise_scale=5.5, bump_strength=0.07, ao_darken=0.28)
    m["interior_plaster"] = make_painterly_mat("Interior_Plaster", (0.90, 0.84, 0.72), (0.80, 0.73, 0.61), roughness=0.82, noise_scale=4.0, bump_strength=0.03, ao_darken=0.20)
    m["wood_warm"] = make_painterly_mat("Wood_Warm", (0.44, 0.25, 0.12), (0.32, 0.17, 0.08), roughness=0.56, noise_scale=9.0, bump_strength=0.06, ao_darken=0.24)
    m["wood_light"] = make_painterly_mat("Wood_Light", (0.64, 0.44, 0.24), (0.50, 0.33, 0.17), roughness=0.58, noise_scale=8.5, bump_strength=0.05, ao_darken=0.22)
    m["wood_dark"] = make_painterly_mat("Wood_Dark", (0.20, 0.11, 0.06), (0.14, 0.07, 0.04), roughness=0.45, noise_scale=10.0, bump_strength=0.05, coat_weight=0.28)
    m["metal_frame"] = make_painterly_mat("Metal_Frame", (0.14, 0.19, 0.18), (0.09, 0.13, 0.12), roughness=0.38, metallic=0.70, noise_scale=10.0, bump_strength=0.03)
    m["metal_green"] = make_painterly_mat("Metal_Green", (0.11, 0.30, 0.24), (0.07, 0.22, 0.18), roughness=0.40, metallic=0.42, noise_scale=8.0, bump_strength=0.03)
    m["metal_silver"] = make_painterly_mat("Metal_Silver", (0.72, 0.74, 0.75), (0.58, 0.60, 0.62), roughness=0.30, metallic=0.85, noise_scale=12.0, bump_strength=0.02)
    m["brass"] = make_painterly_mat("Brass", (0.82, 0.62, 0.22), (0.66, 0.48, 0.15), roughness=0.28, metallic=0.88, noise_scale=12.0, bump_strength=0.02)
    m["glass"] = make_glass_mat("Glass_Clear", tint=(0.86, 0.96, 0.96), roughness=0.03, alpha=0.11)
    m["glass_bus"] = make_glass_mat("Glass_BusStop", tint=(0.68, 0.88, 0.84), roughness=0.05, alpha=0.24)
    m["car_glass"] = make_painterly_mat("Car_Glass", (0.12, 0.18, 0.22), (0.08, 0.13, 0.17), roughness=0.06, metallic=0.12, noise_scale=4.0, bump_strength=0.0, ao_darken=0.0, coat_weight=1.0)

    # Tree & Foliage (richer luminous autumn gold + warm tangerine shadows!)
    m["bark"] = make_painterly_mat("Ginkgo_Bark", (0.24, 0.17, 0.12), (0.15, 0.10, 0.07), roughness=0.90, noise_scale=7.0, bump_strength=0.24, ao_darken=0.35)
    m["ginkgo_canopy_top"] = make_ginkgo_leaf_mat(
        "Ginkgo_Canopy_Top",
        [
            (0.0, (0.94, 0.56, 0.03)),
            (0.35, (1.00, 0.74, 0.07)),
            (0.72, (1.00, 0.85, 0.16)),
            (1.0, (0.96, 0.78, 0.10)),
        ],
        translucency=0.38,
    )
    m["ginkgo_canopy_mid"] = make_ginkgo_leaf_mat(
        "Ginkgo_Canopy_Mid",
        [
            (0.0, (0.78, 0.34, 0.03)),
            (0.42, (0.95, 0.58, 0.05)),
            (0.80, (1.00, 0.74, 0.09)),
            (1.0, (0.86, 0.56, 0.06)),
        ],
        translucency=0.28,
    )
    m["ginkgo_canopy_low"] = make_ginkgo_leaf_mat(
        "Ginkgo_Canopy_Low",
        [
            (0.0, (0.56, 0.24, 0.03)),
            (0.45, (0.78, 0.42, 0.04)),
            (0.82, (0.88, 0.54, 0.06)),
            (1.0, (0.46, 0.48, 0.10)),
        ],
        translucency=0.18,
    )
    m["ivy_green"] = make_ginkgo_leaf_mat(
        "Ivy_Green",
        [
            (0.0, (0.11, 0.30, 0.15)),
            (0.45, (0.18, 0.44, 0.20)),
            (0.80, (0.28, 0.56, 0.24)),
            (1.0, (0.48, 0.62, 0.22)),
        ],
        translucency=0.25,
    )
    m["bush_green"] = make_ginkgo_leaf_mat(
        "Bush_Green",
        [
            (0.0, (0.13, 0.34, 0.17)),
            (0.5, (0.22, 0.48, 0.22)),
            (0.85, (0.36, 0.58, 0.24)),
            (1.0, (0.64, 0.58, 0.18)),
        ],
        translucency=0.20,
    )
    m["flower_coral"] = make_painterly_mat("Flower_Coral", (0.92, 0.42, 0.36), (0.82, 0.28, 0.26), roughness=0.55, noise_scale=12.0, bump_strength=0.02, ao_darken=0.10)
    m["flower_cream"] = make_painterly_mat("Flower_Cream", (0.96, 0.90, 0.72), (0.88, 0.78, 0.56), roughness=0.55, noise_scale=12.0, bump_strength=0.02, ao_darken=0.10)

    # Props & Vehicles
    m["car_mint"] = make_painterly_mat("Car_Mint", (0.58, 0.76, 0.72), (0.48, 0.66, 0.62), roughness=0.24, metallic=0.15, noise_scale=6.0, bump_strength=0.01, coat_weight=0.75)
    m["car_cream"] = make_painterly_mat("Car_Cream", (0.92, 0.89, 0.80), (0.84, 0.80, 0.70), roughness=0.28, noise_scale=6.0, bump_strength=0.01, coat_weight=0.65)
    m["rubber"] = make_painterly_mat("Rubber_Tire", (0.10, 0.10, 0.11), (0.07, 0.07, 0.08), roughness=0.85, noise_scale=16.0, bump_strength=0.06)
    m["bike_red"] = make_painterly_mat("Bike_Terracotta", (0.76, 0.26, 0.18), (0.62, 0.20, 0.14), roughness=0.30, metallic=0.4, coat_weight=0.5)
    m["ceramic_cream"] = make_painterly_mat("Ceramic_Cream", (0.93, 0.90, 0.83), (0.85, 0.82, 0.74), roughness=0.36, coat_weight=0.3)
    m["terracotta"] = make_painterly_mat("Terracotta", (0.68, 0.34, 0.22), (0.54, 0.25, 0.16), roughness=0.80, noise_scale=10.0, bump_strength=0.07)
    m["fabric_mustard"] = make_painterly_mat("Fabric_Mustard", (0.78, 0.54, 0.18), (0.64, 0.42, 0.12), roughness=0.88, noise_scale=18.0, bump_strength=0.08)
    m["fabric_teal"] = make_painterly_mat("Fabric_Teal", (0.18, 0.42, 0.40), (0.12, 0.32, 0.30), roughness=0.88, noise_scale=18.0, bump_strength=0.08)
    m["piano_white_key"] = make_painterly_mat("Piano_White", (0.95, 0.93, 0.88), (0.90, 0.88, 0.82), roughness=0.25, coat_weight=0.4)
    m["piano_black_key"] = make_painterly_mat("Piano_Black", (0.06, 0.06, 0.07), (0.04, 0.04, 0.05), roughness=0.22, coat_weight=0.5)
    m["paper_pages"] = make_painterly_mat("Paper_Pages", (0.92, 0.88, 0.78), (0.84, 0.79, 0.68), roughness=0.85)
    m["wire_dark"] = make_painterly_mat("Wire_Dark", (0.09, 0.10, 0.11), (0.06, 0.07, 0.08), roughness=0.55)

    # Book cover palette
    book_cols = [
        ("book_red", (0.72, 0.22, 0.18)),
        ("book_teal", (0.16, 0.44, 0.42)),
        ("book_ochre", (0.82, 0.58, 0.16)),
        ("book_navy", (0.16, 0.24, 0.42)),
        ("book_cream", (0.88, 0.84, 0.74)),
        ("book_sage", (0.34, 0.52, 0.36)),
        ("book_plum", (0.48, 0.24, 0.34)),
    ]
    for bname, bcol in book_cols:
        m[bname] = make_painterly_mat(bname, bcol, roughness=0.68, noise_scale=12.0, bump_strength=0.03, ao_darken=0.14)

    # Emissives
    m["warm_lamp"] = make_emissive_mat("Warm_Lamp", (1.0, 0.78, 0.42), strength=7.5)
    m["headlight"] = make_emissive_mat("Headlight", (1.0, 0.92, 0.72), strength=5.0)
    m["taillight"] = make_emissive_mat("Taillight", (0.95, 0.18, 0.12), strength=4.5)
    m["traffic_red"] = make_emissive_mat("Traffic_Red", (1.0, 0.14, 0.10), strength=9.0)
    m["traffic_green"] = make_emissive_mat("Traffic_Green", (0.14, 0.95, 0.48), strength=7.5)

    # PIL Image Textures
    m["signboard_main"] = make_image_mat("Signboard_Main", "signboard_main.png", roughness=0.38, emission_strength=0.12, coat_weight=0.2)
    m["signboard_side"] = make_image_mat("Signboard_Side", "signboard_side.png", roughness=0.38, emission_strength=0.12, coat_weight=0.2)
    m["awning_fabric"] = make_image_mat("Awning_Fabric", "awning_fabric.png", roughness=0.78)
    m["vending_front"] = make_image_mat("Vending_Front", "vending_front.png", roughness=0.26, emission_strength=0.95, coat_weight=0.5)
    m["menu_chalkboard"] = make_image_mat("Menu_Chalkboard", "menu_chalkboard.png", roughness=0.72)
    m["bus_stop_sign"] = make_image_mat("Bus_Stop_Sign", "bus_stop_sign.png", roughness=0.36, coat_weight=0.3)
    m["poster_autumn"] = make_image_mat("Poster_Autumn", "poster_autumn.png", roughness=0.55)
    m["poster_vinyl"] = make_image_mat("Poster_Vinyl", "poster_vinyl.png", roughness=0.55)
    m["stall_sign"] = make_image_mat("Stall_Sign", "stall_sign.png", roughness=0.65)

    return m
