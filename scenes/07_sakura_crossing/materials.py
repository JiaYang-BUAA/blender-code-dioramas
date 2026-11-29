"""Painterly stylized Cycles materials for Diorama #6: Sakura Railway Crossing & Retro Tram."""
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
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _mix_rgb(nt, fac, col_a, col_b, loc=(0, 0)):
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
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
    noise_scale=6.5,
    bump_strength=0.06,
    ao_darken=0.24,
    ao_dist=0.45,
    coat_weight=0.0,
):
    mat, nt, bsdf, _ = _new_mat(name)
    if color_b is None:
        color_b = tuple(max(0.0, min(1.0, c * 0.85)) for c in color_a[:3])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-610, 120)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_col = _mix_rgb(nt, noise.outputs["Fac"], color_a, color_b, loc=(-320, 140))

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
        mix_ao = _mix_rgb(nt, mr.outputs["Result"], mix_col.outputs["Result"], ao_col, loc=(40, 120))
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.location = (-100, -280)
    mr_r.inputs["From Min"].default_value = 0.2
    mr_r.inputs["From Max"].default_value = 0.8
    mr_r.inputs["To Min"].default_value = max(0.04, roughness - 0.09)
    mr_r.inputs["To Max"].default_value = min(0.98, roughness + 0.09)
    nt.links.new(noise.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (40, -220)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_image_mat(name, filename, roughness=0.40, emission_strength=0.0, coat_weight=0.0):
    mat, nt, bsdf, _ = _new_mat(name)
    path = os.path.join(TEX_DIR, filename)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-350, 100)
    if os.path.exists(path):
        tex.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_glass_mat(name="Glass_Clear", tint=(0.86, 0.96, 0.98), roughness=0.04, alpha=0.18):
    mat, nt, _, _ = _new_mat(name)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (550, 0)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.90 + 0.10 * tint[0], 0.90 + 0.10 * tint[1], 0.90 + 0.10 * tint[2], 1.0)
    transp.location = (-100, 120)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (*tint, 1.0)
    glossy.inputs["Roughness"].default_value = roughness
    glossy.location = (-100, -100)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = alpha
    lw.location = (-120, 280)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-120, 440)

    mix1 = nt.nodes.new("ShaderNodeMixShader")
    mix1.location = (180, 60)
    nt.links.new(lw.outputs["Facing"], mix1.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix1.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix1.inputs[2])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (370, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix1.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_emissive_mat(name, color, strength=7.0):
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.25
    return mat


def make_sakura_blossom_mat(name, palette_stops, translucency=0.45, roughness=0.42):
    """Luminous backlit anime sakura blossoms with Object-Info random pastel tonal shifts."""
    mat, nt, bsdf, out = _new_mat(name)

    oi = nt.nodes.new("ShaderNodeObjectInfo")
    oi.location = (-780, 180)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, -80)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 3.0
    noise.location = (-560, -80)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY_ADD"
    m1.inputs[1].default_value = 0.68
    m1.location = (-360, 120)
    nt.links.new(oi.outputs["Random"], m1.inputs[0])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    m2.inputs[1].default_value = 0.32
    m2.location = (-360, -60)
    nt.links.new(noise.outputs["Fac"], m2.inputs[0])
    nt.links.new(m2.outputs["Value"], m1.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-160, 160)
    cr = ramp.color_ramp
    while len(cr.elements) > 2:
        cr.elements.remove(cr.elements[-1])
    cr.elements[0].position = palette_stops[0][0]
    cr.elements[0].color = (*palette_stops[0][1], 1.0)
    cr.elements[1].position = palette_stops[-1][0]
    cr.elements[1].color = (*palette_stops[-1][1], 1.0)
    for pos, col in palette_stops[1:-1]:
        el = cr.elements.new(pos)
        el.color = (*col, 1.0)

    nt.links.new(m1.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.location = (260, -240)
    nt.links.new(ramp.outputs["Color"], transl.inputs["Color"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.inputs["Fac"].default_value = translucency
    mix_sh.location = (480, 0)
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_sh.inputs[2])
    out.location = (680, 0)
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_cherry_bark_mat():
    """Realistic dark cherry tree bark with subtle horizontal lenticel rings."""
    mat, nt, bsdf, _ = _new_mat("Sakura_Bark")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.5, 1.5, 9.0)
    mapping.location = (-700, 0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 6.0
    noise.location = (-480, 80)
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    mix_col = _mix_rgb(nt, noise.outputs["Fac"], (0.17, 0.11, 0.10), (0.28, 0.19, 0.17), loc=(-200, 120))
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.86

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.02
    bump.location = (20, -180)
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_material_library():
    m = {}

    # Base, Road, Ballast, Concrete
    m["base_earth"] = make_painterly_mat("Base_Earth", (0.24, 0.20, 0.17), (0.17, 0.14, 0.12), roughness=0.92, noise_scale=3.8, bump_strength=0.14)
    m["base_stone"] = make_painterly_mat("Base_Stone", (0.50, 0.51, 0.50), (0.40, 0.41, 0.40), roughness=0.84, noise_scale=5.2, bump_strength=0.10)
    m["asphalt"] = make_painterly_mat("Asphalt", (0.18, 0.20, 0.22), (0.13, 0.15, 0.17), roughness=0.76, noise_scale=13.0, bump_strength=0.12, ao_darken=0.28)
    m["road_paint"] = make_painterly_mat("Road_Paint", (0.90, 0.89, 0.85), (0.80, 0.79, 0.75), roughness=0.70, noise_scale=14.0, bump_strength=0.04, ao_darken=0.14)
    m["tactile_yellow"] = make_painterly_mat("Tactile_Yellow", (0.92, 0.72, 0.10), (0.82, 0.62, 0.08), roughness=0.58, noise_scale=16.0, bump_strength=0.10, ao_darken=0.16)
    m["sidewalk"] = make_painterly_mat("Sidewalk", (0.68, 0.68, 0.66), (0.58, 0.58, 0.56), roughness=0.80, noise_scale=7.5, bump_strength=0.07, ao_darken=0.24)
    m["curb_stone"] = make_painterly_mat("Curb_Stone", (0.56, 0.57, 0.55), (0.46, 0.47, 0.45), roughness=0.82, noise_scale=8.0, bump_strength=0.09, ao_darken=0.26)
    m["concrete_wall"] = make_painterly_mat("Concrete_Wall", (0.76, 0.76, 0.73), (0.64, 0.64, 0.61), roughness=0.84, noise_scale=5.5, bump_strength=0.10, ao_darken=0.28, ao_dist=0.55)
    m["ballast"] = make_painterly_mat("Ballast_Gravel", (0.34, 0.33, 0.32), (0.22, 0.21, 0.20), roughness=0.94, noise_scale=28.0, bump_strength=0.35, ao_darken=0.32)
    m["grass_spring"] = make_painterly_mat("Grass_Spring", (0.24, 0.44, 0.18), (0.16, 0.34, 0.13), roughness=0.90, noise_scale=8.5, bump_strength=0.14)

    # Railway & Station Materials
    m["sleeper_wood"] = make_painterly_mat("Sleeper_Wood", (0.22, 0.16, 0.12), (0.14, 0.10, 0.07), roughness=0.90, noise_scale=12.0, bump_strength=0.16, ao_darken=0.30)
    m["rail_steel"] = make_painterly_mat("Rail_Steel", (0.52, 0.50, 0.48), (0.38, 0.34, 0.31), roughness=0.32, metallic=0.88, noise_scale=12.0, bump_strength=0.04)
    m["wood_station"] = make_painterly_mat("Wood_Station", (0.42, 0.25, 0.14), (0.30, 0.17, 0.09), roughness=0.62, noise_scale=8.5, bump_strength=0.07, ao_darken=0.24)
    m["wood_light"] = make_painterly_mat("Wood_Light", (0.68, 0.49, 0.28), (0.55, 0.38, 0.20), roughness=0.58, noise_scale=8.5, bump_strength=0.05)
    m["roof_slate"] = make_painterly_mat("Roof_Slate", (0.18, 0.26, 0.28), (0.13, 0.19, 0.21), roughness=0.56, metallic=0.25, noise_scale=9.0, bump_strength=0.06, ao_darken=0.24)
    m["catenary_green"] = make_painterly_mat("Catenary_Green", (0.18, 0.36, 0.30), (0.12, 0.27, 0.22), roughness=0.48, metallic=0.55, noise_scale=9.0, bump_strength=0.04)
    m["metal_dark"] = make_painterly_mat("Metal_Dark", (0.12, 0.14, 0.15), (0.08, 0.09, 0.10), roughness=0.40, metallic=0.72, noise_scale=10.0, bump_strength=0.03)
    m["metal_silver"] = make_painterly_mat("Metal_Silver", (0.76, 0.78, 0.80), (0.62, 0.64, 0.66), roughness=0.26, metallic=0.88, noise_scale=10.0, bump_strength=0.02)
    m["mirror_chrome"] = make_painterly_mat("Mirror_Chrome", (0.94, 0.96, 0.98), (0.92, 0.94, 0.96), roughness=0.02, metallic=1.0, noise_scale=2.0, bump_strength=0.0, ao_darken=0.0)
    m["wire_dark"] = make_painterly_mat("Wire_Dark", (0.08, 0.09, 0.10), (0.05, 0.06, 0.07), roughness=0.55)

    # Enoden-Style Retro Tram Livery
    m["tram_emerald"] = make_painterly_mat("Tram_Emerald", (0.07, 0.31, 0.20), (0.05, 0.23, 0.15), roughness=0.22, metallic=0.18, noise_scale=6.0, bump_strength=0.01, coat_weight=0.82)
    m["tram_cream"] = make_painterly_mat("Tram_Cream", (0.95, 0.89, 0.70), (0.88, 0.81, 0.60), roughness=0.24, metallic=0.08, noise_scale=6.0, bump_strength=0.01, coat_weight=0.75)
    m["tram_gold_stripe"] = make_painterly_mat("Tram_GoldStripe", (0.86, 0.62, 0.16), (0.74, 0.50, 0.12), roughness=0.26, metallic=0.65, coat_weight=0.6)
    m["tram_roof"] = make_painterly_mat("Tram_Roof", (0.58, 0.60, 0.61), (0.46, 0.48, 0.49), roughness=0.52, metallic=0.35, noise_scale=8.0, bump_strength=0.05)
    m["tram_seat"] = make_painterly_mat("Tram_Seat", (0.12, 0.42, 0.30), (0.09, 0.32, 0.22), roughness=0.85)
    m["glass_tram"] = make_glass_mat("Glass_Tram", tint=(0.82, 0.94, 0.96), roughness=0.03, alpha=0.16)

    # Street Vehicles & Props
    m["car_butter"] = make_painterly_mat("Car_Butter", (0.94, 0.82, 0.38), (0.86, 0.72, 0.28), roughness=0.22, metallic=0.12, noise_scale=5.0, bump_strength=0.01, coat_weight=0.85)
    m["car_cream"] = make_painterly_mat("Car_Cream", (0.94, 0.92, 0.86), (0.86, 0.84, 0.78), roughness=0.24, coat_weight=0.75)
    m["car_glass"] = make_painterly_mat("Car_Glass", (0.11, 0.17, 0.23), (0.07, 0.12, 0.18), roughness=0.05, metallic=0.12, bump_strength=0.0, ao_darken=0.0, coat_weight=1.0)
    m["rubber"] = make_painterly_mat("Rubber", (0.09, 0.09, 0.10), (0.06, 0.06, 0.07), roughness=0.86, noise_scale=16.0, bump_strength=0.05)
    m["bike_sky"] = make_painterly_mat("Bike_SkyBlue", (0.34, 0.66, 0.86), (0.24, 0.54, 0.76), roughness=0.26, metallic=0.35, coat_weight=0.65)
    m["postbox_red"] = make_painterly_mat("Postbox_Red", (0.78, 0.12, 0.10), (0.64, 0.08, 0.07), roughness=0.28, metallic=0.15, coat_weight=0.65)
    m["mirror_orange"] = make_painterly_mat("Mirror_Orange", (0.92, 0.42, 0.08), (0.80, 0.32, 0.05), roughness=0.35, coat_weight=0.45)
    m["crossing_yellow"] = make_painterly_mat("Crossing_Yellow", (0.94, 0.76, 0.10), (0.84, 0.66, 0.08), roughness=0.42)
    m["bag_navy"] = make_painterly_mat("Bag_Navy", (0.14, 0.19, 0.34), (0.10, 0.14, 0.26), roughness=0.78)
    m["ceramic_white"] = make_painterly_mat("Ceramic_White", (0.94, 0.93, 0.90), (0.86, 0.85, 0.82), roughness=0.35, coat_weight=0.3)
    m["vending_sky"] = make_painterly_mat("Vending_Sky", (0.88, 0.93, 0.96), (0.80, 0.86, 0.90), roughness=0.30, coat_weight=0.45)

    # Sakura Trees & Spring Flora (richer Makoto Shinkai rose-pink depth!)
    m["bark"] = make_cherry_bark_mat()
    m["sakura_top"] = make_sakura_blossom_mat(
        "Sakura_Top",
        [
            (0.0,  (0.98, 0.66, 0.77)),
            (0.42, (1.00, 0.79, 0.86)),
            (0.78, (1.00, 0.90, 0.94)),
            (1.0,  (0.99, 0.74, 0.83)),
        ],
        translucency=0.46,
    )
    m["sakura_mid"] = make_sakura_blossom_mat(
        "Sakura_Mid",
        [
            (0.0,  (0.88, 0.44, 0.60)),
            (0.42, (0.96, 0.60, 0.74)),
            (0.80, (1.00, 0.74, 0.83)),
            (1.0,  (0.93, 0.54, 0.68)),
        ],
        translucency=0.36,
    )
    m["sakura_low"] = make_sakura_blossom_mat(
        "Sakura_Low",
        [
            (0.0,  (0.66, 0.26, 0.44)),
            (0.45, (0.82, 0.40, 0.56)),
            (0.82, (0.90, 0.54, 0.68)),
            (1.0,  (0.72, 0.34, 0.50)),
        ],
        translucency=0.24,
    )
    m["bush_spring"] = make_sakura_blossom_mat(
        "Bush_Spring",
        [
            (0.0,  (0.14, 0.38, 0.16)),
            (0.48, (0.24, 0.52, 0.22)),
            (0.85, (0.38, 0.66, 0.28)),
            (1.0,  (0.50, 0.72, 0.32)),
        ],
        translucency=0.24,
    )
    m["hydrangea_blue"] = make_painterly_mat("Hydrangea_Blue", (0.48, 0.64, 0.94), (0.36, 0.50, 0.86), roughness=0.58, bump_strength=0.04, ao_darken=0.14)

    # Emissive Lights & Signals
    m["lamp_warm"] = make_emissive_mat("Lamp_Warm", (1.0, 0.82, 0.46), strength=7.5)
    m["tram_headlight"] = make_emissive_mat("Tram_Headlight", (1.0, 0.92, 0.68), strength=10.0)
    m["signal_red_on"] = make_emissive_mat("Signal_Red_On", (1.0, 0.10, 0.08), strength=14.0)
    m["signal_red_dim"] = make_emissive_mat("Signal_Red_Dim", (0.42, 0.05, 0.05), strength=1.4)
    m["signal_arrow"] = make_emissive_mat("Signal_Arrow", (1.0, 0.48, 0.10), strength=9.5)
    m["car_brake"] = make_emissive_mat("Car_Brake", (1.0, 0.10, 0.08), strength=7.5)
    m["car_headlight"] = make_emissive_mat("Car_Headlight", (1.0, 0.94, 0.78), strength=4.5)

    # PIL Image Textures
    m["station_sign"] = make_image_mat("Station_Sign", "station_sign.png", roughness=0.35, emission_strength=0.22, coat_weight=0.25)
    m["tram_headsign"] = make_image_mat("Tram_Headsign", "tram_headsign.png", roughness=0.28, emission_strength=1.15, coat_weight=0.4)
    m["crossing_sign"] = make_image_mat("Crossing_Sign", "crossing_sign.png", roughness=0.40, coat_weight=0.15)
    m["vending_sakura"] = make_image_mat("Vending_Sakura", "vending_sakura.png", roughness=0.26, emission_strength=0.75, coat_weight=0.45)
    m["timetable_board"] = make_image_mat("Timetable_Board", "timetable_board.png", roughness=0.42, coat_weight=0.15)
    m["station_clock"] = make_image_mat("Station_Clock", "station_clock.png", roughness=0.30, emission_strength=0.20, coat_weight=0.35)
    m["hazard_stripe"] = make_image_mat("Hazard_Stripe", "hazard_stripe.png", roughness=0.45)
    m["ticket_machine"] = make_image_mat("Ticket_Machine", "ticket_machine.png", roughness=0.30, emission_strength=0.35, coat_weight=0.35)

    return m
