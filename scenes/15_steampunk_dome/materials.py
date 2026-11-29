"""Procedural & image-backed PBR Cycles materials for Diorama #9:
Steampunk Floating Island Botanical Glasshouse Conservatory & Moored Airship.
Compatible with Blender 5.2 LTS (ShaderNodeMix data_type='RGBA', Principled BSDF).
"""

import os
import bpy

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


def _new_mat(name: str):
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


def _mix_rgba(nt, loc=(0, 0)):
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = loc
    # In Blender 5.2 ShaderNodeMix (RGBA): inputs[0]=Factor, inputs[6]=A, inputs[7]=B, outputs[2]=Result
    return mix, mix.inputs[0], mix.inputs[6], mix.inputs[7], mix.outputs[2]


def _add_noise_variation(nt, bsdf, col_a, col_b, scale=12.0, detail=6.0, rough_base=0.35, rough_amp=0.12, bump_strength=0.06, bump_scale=28.0):
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-750, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-480, 140)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    mix, f_in, a_in, b_in, res_out = _mix_rgba(nt, loc=(-140, 180))
    a_in.default_value = (*col_a, 1.0)
    b_in.default_value = (*col_b, 1.0)
    nt.links.new(noise.outputs["Fac"], f_in)
    nt.links.new(res_out, bsdf.inputs["Base Color"])

    # Roughness variation
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-140, -60)
    mr.inputs["From Min"].default_value = 0.2
    mr.inputs["From Max"].default_value = 0.8
    mr.inputs["To Min"].default_value = max(0.03, rough_base - rough_amp)
    mr.inputs["To Max"].default_value = min(0.98, rough_base + rough_amp)
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0.0:
        bnoise = nt.nodes.new("ShaderNodeTexNoise")
        bnoise.location = (-480, -240)
        bnoise.inputs["Scale"].default_value = bump_scale
        bnoise.inputs["Detail"].default_value = 8.0
        nt.links.new(tex_coord.outputs["Object"], bnoise.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-100, -240)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(bnoise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _load_image_mat(name: str, filename: str, metallic=0.0, roughness=0.35, coat=0.0, emission_strength=0.0, bump_strength=0.02):
    mat, nt, bsdf, out = _new_mat(name)
    img_path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(img_path, check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (-280, 120)

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-20, -180)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_all_materials() -> dict:
    mats = {}

    # 1. Polished Antique Brass (bright steampunk gold)
    m, nt, bsdf, _ = _new_mat("Brass_Polished")
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Coat Weight"].default_value = 0.25
    bsdf.inputs["Coat Roughness"].default_value = 0.12
    _add_noise_variation(nt, bsdf, (0.82, 0.58, 0.20), (0.95, 0.74, 0.30), scale=14.0, rough_base=0.20, rough_amp=0.08, bump_strength=0.025, bump_scale=45.0)
    mats["brass"] = m

    # 2. Aged Dark Bronze / Brass (secondary gear & trim contrast)
    m, nt, bsdf, _ = _new_mat("Brass_Aged")
    bsdf.inputs["Metallic"].default_value = 0.92
    _add_noise_variation(nt, bsdf, (0.48, 0.32, 0.12), (0.68, 0.48, 0.20), scale=10.0, rough_base=0.32, rough_amp=0.10, bump_strength=0.04, bump_scale=32.0)
    mats["brass_aged"] = m

    # 3. Burnished Copper (boiler, smokestack, steam pipes)
    m, nt, bsdf, _ = _new_mat("Copper_Burnished")
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Coat Weight"].default_value = 0.20
    _add_noise_variation(nt, bsdf, (0.76, 0.32, 0.16), (0.92, 0.48, 0.26), scale=9.0, rough_base=0.22, rough_amp=0.09, bump_strength=0.03, bump_scale=36.0)
    mats["copper"] = m

    # 4. Patinated Verdigris Copper (iconic conservatory ribs & dome roof)
    m, nt, bsdf, _ = _new_mat("Copper_Verdigris")
    bsdf.inputs["Metallic"].default_value = 0.52
    _add_noise_variation(nt, bsdf, (0.16, 0.44, 0.38), (0.28, 0.60, 0.50), scale=6.5, detail=8.0, rough_base=0.42, rough_amp=0.14, bump_strength=0.06, bump_scale=24.0)
    mats["verdigris"] = m

    # 5. Dark Oiled Cast Iron / Wrought Iron
    m, nt, bsdf, _ = _new_mat("Cast_Iron")
    bsdf.inputs["Metallic"].default_value = 0.88
    _add_noise_variation(nt, bsdf, (0.09, 0.10, 0.12), (0.19, 0.20, 0.22), scale=16.0, rough_base=0.38, rough_amp=0.12, bump_strength=0.06, bump_scale=42.0)
    mats["iron"] = m

    # 6. Steampunk Crimson Valve Red Enamel
    m, nt, bsdf, _ = _new_mat("Valve_Red")
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.10
    _add_noise_variation(nt, bsdf, (0.55, 0.05, 0.04), (0.74, 0.10, 0.07), scale=12.0, rough_base=0.26, rough_amp=0.08, bump_strength=0.02, bump_scale=30.0)
    mats["valve_red"] = m

    # 7. Crystal-Clear Architectural Fresnel Conservatory Glass (Shadow & Diffuse Transparent!)
    m, nt, _, out = _new_mat("Conservatory_Glass")
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-520, 260)

    math_or = nt.nodes.new("ShaderNodeMath")
    math_or.operation = "MAXIMUM"
    math_or.location = (-280, 260)
    nt.links.new(lp.outputs["Is Shadow Ray"], math_or.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], math_or.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (-220, 40)
    transp.inputs["Color"].default_value = (0.97, 0.995, 0.99, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (-220, -140)
    glossy.inputs["Color"].default_value = (0.86, 0.95, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.035

    fresnel = nt.nodes.new("ShaderNodeLayerWeight")
    fresnel.location = (-460, -60)
    fresnel.inputs["Blend"].default_value = 0.14

    # Clamp reflection intensity so interior botanicals remain 100% vivid and clear!
    mr_fres = nt.nodes.new("ShaderNodeMapRange")
    mr_fres.location = (-240, -280)
    mr_fres.inputs["From Min"].default_value = 0.0
    mr_fres.inputs["From Max"].default_value = 1.0
    mr_fres.inputs["To Min"].default_value = 0.04
    mr_fres.inputs["To Max"].default_value = 0.28
    nt.links.new(fresnel.outputs["Facing"], mr_fres.inputs["Value"])

    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    mix_glass.location = (60, -40)
    nt.links.new(mr_fres.outputs["Result"], mix_glass.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_glass.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_glass.inputs[2])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    mix_final.location = (320, 80)
    nt.links.new(math_or.outputs["Value"], mix_final.inputs["Fac"])
    nt.links.new(mix_glass.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])
    mats["glass"] = m

    # 8. Weathered Warm Cedar Deck Planks
    m, nt, bsdf, _ = _new_mat("Cedar_Wood")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-660, 0)
    mp.inputs["Scale"].default_value = (1.5, 9.5, 2.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-440, 120)
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Distortion"].default_value = 1.4
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    mix, f_in, a_in, b_in, res_out = _mix_rgba(nt, loc=(-140, 140))
    a_in.default_value = (0.28, 0.14, 0.065, 1.0)
    b_in.default_value = (0.48, 0.26, 0.12, 1.0)
    nt.links.new(noise.outputs["Fac"], f_in)
    nt.links.new(res_out, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.56

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-100, -180)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["cedar"] = m

    # 9. Polished Mahogany Wood (airship gondola, potting bench, trim)
    m, nt, bsdf, _ = _new_mat("Mahogany_Wood")
    bsdf.inputs["Coat Weight"].default_value = 0.55
    bsdf.inputs["Coat Roughness"].default_value = 0.12
    _add_noise_variation(nt, bsdf, (0.20, 0.055, 0.025), (0.34, 0.10, 0.042), scale=7.0, rough_base=0.28, rough_amp=0.07, bump_strength=0.03, bump_scale=24.0)
    mats["mahogany"] = m

    # 10. Dark Saddle Leather (airship harness straps)
    m, nt, bsdf, _ = _new_mat("Leather_Dark")
    _add_noise_variation(nt, bsdf, (0.14, 0.065, 0.03), (0.24, 0.115, 0.055), scale=18.0, rough_base=0.45, rough_amp=0.10, bump_strength=0.06, bump_scale=55.0)
    mats["leather"] = m

    # 11. Braided Hemp Rope (mooring lines & dock coils)
    m, nt, bsdf, _ = _new_mat("Hemp_Rope")
    _add_noise_variation(nt, bsdf, (0.46, 0.34, 0.18), (0.62, 0.48, 0.28), scale=26.0, rough_base=0.82, rough_amp=0.08, bump_strength=0.14, bump_scale=85.0)
    mats["rope"] = m

    # 12. Warm Carved Limestone (conservatory plinth base & trim)
    m, nt, bsdf, _ = _new_mat("Limestone_Warm")
    _add_noise_variation(nt, bsdf, (0.56, 0.50, 0.40), (0.72, 0.65, 0.53), scale=5.5, detail=8.0, rough_base=0.72, rough_amp=0.10, bump_strength=0.09, bump_scale=22.0)
    mats["limestone"] = m

    # 13. Victorian Terracotta Brick (UV-mapped horizontal running bond brickwork!)
    m, nt, bsdf, _ = _new_mat("Brick_Victorian")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-440, 100)
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 3.8
    brick.inputs["Brick Width"].default_value = 0.55
    brick.inputs["Row Height"].default_value = 0.24
    brick.inputs["Color1"].default_value = (0.38, 0.11, 0.065, 1.0)
    brick.inputs["Color2"].default_value = (0.27, 0.075, 0.048, 1.0)
    brick.inputs["Mortar"].default_value = (0.56, 0.49, 0.40, 1.0)
    brick.inputs["Mortar Size"].default_value = 0.028
    brick.inputs["Mortar Smooth"].default_value = 0.15
    nt.links.new(tc.outputs["UV"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.80
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-80, -160)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brick"] = m

    # 14. Layered Floating Sky-Island Rock (warm sandstone/slate strata!)
    m, nt, bsdf, _ = _new_mat("Island_Rock")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-700, 0)
    mp.inputs["Scale"].default_value = (0.85, 0.85, 3.2)  # Horizontal cliff strata!
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-460, 140)
    noise.inputs["Scale"].default_value = 2.1
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.68
    noise.inputs["Distortion"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    mix, f_in, a_in, b_in, res_out = _mix_rgba(nt, loc=(-140, 140))
    a_in.default_value = (0.14, 0.11, 0.095, 1.0)
    b_in.default_value = (0.34, 0.25, 0.19, 1.0)
    nt.links.new(noise.outputs["Fac"], f_in)
    nt.links.new(res_out, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-80, -200)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.09
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["rock"] = m

    # 15. Lush Moss Turf (deep rich forest moss!)
    m, nt, bsdf, _ = _new_mat("Moss_Turf")
    _add_noise_variation(nt, bsdf, (0.055, 0.17, 0.045), (0.14, 0.30, 0.08), scale=9.5, detail=10.0, rough_base=0.86, rough_amp=0.08, bump_strength=0.28, bump_scale=36.0)
    mats["moss"] = m

    # 16. Rich Dark Soil (conservatory bed & pots)
    m, nt, bsdf, _ = _new_mat("Potting_Soil")
    _add_noise_variation(nt, bsdf, (0.05, 0.032, 0.020), (0.11, 0.072, 0.045), scale=16.0, rough_base=0.92, rough_amp=0.05, bump_strength=0.22, bump_scale=48.0)
    mats["soil"] = m

    # 17. Botanical Foliage — Deep Jewel Tropical Emerald Palm
    m, nt, bsdf, _ = _new_mat("Foliage_Emerald")
    bsdf.inputs["Subsurface Weight"].default_value = 0.28
    bsdf.inputs["Subsurface Scale"].default_value = 0.04
    bsdf.inputs["Coat Weight"].default_value = 0.28
    bsdf.inputs["Coat Roughness"].default_value = 0.22
    _add_noise_variation(nt, bsdf, (0.022, 0.15, 0.038), (0.068, 0.30, 0.072), scale=5.5, rough_base=0.32, rough_amp=0.08, bump_strength=0.04, bump_scale=24.0)
    mats["leaf_emerald"] = m

    # 18. Botanical Foliage — Vibrant Sunlit Fern / Chartreuse-Jade
    m, nt, bsdf, _ = _new_mat("Foliage_Fern")
    bsdf.inputs["Subsurface Weight"].default_value = 0.36
    bsdf.inputs["Subsurface Scale"].default_value = 0.05
    _add_noise_variation(nt, bsdf, (0.065, 0.25, 0.045), (0.17, 0.42, 0.085), scale=6.5, rough_base=0.36, rough_amp=0.08, bump_strength=0.04, bump_scale=28.0)
    mats["leaf_fern"] = m

    # 19. Palm Trunk Fibrous Bark
    m, nt, bsdf, _ = _new_mat("Palm_Bark")
    _add_noise_variation(nt, bsdf, (0.14, 0.085, 0.045), (0.25, 0.16, 0.085), scale=12.0, rough_base=0.84, rough_amp=0.08, bump_strength=0.24, bump_scale=36.0)
    mats["bark"] = m

    # 20. Terracotta Clay Pots
    m, nt, bsdf, _ = _new_mat("Terracotta_Pot")
    _add_noise_variation(nt, bsdf, (0.46, 0.17, 0.08), (0.60, 0.24, 0.11), scale=10.0, rough_base=0.68, rough_amp=0.08, bump_strength=0.06, bump_scale=35.0)
    mats["terracotta"] = m

    # 21. Exotic Blossoms — Coral Amber & Rose Gold (interior jewel pops!)
    m, nt, bsdf, _ = _new_mat("Blossom_Coral")
    bsdf.inputs["Base Color"].default_value = (0.92, 0.28, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Subsurface Weight"].default_value = 0.45
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.36, 0.12, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.45
    mats["blossom_coral"] = m

    m, nt, bsdf, _ = _new_mat("Blossom_Gold")
    bsdf.inputs["Base Color"].default_value = (0.98, 0.68, 0.10, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Subsurface Weight"].default_value = 0.45
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.14, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.55
    mats["blossom_gold"] = m

    # 22. Stylized Painterly Ghibli Cumulus Clouds (warm golden-cream sunlit tops, soft sky-lavender shaded undersides!)
    m, nt, bsdf, _ = _new_mat("Cumulus_Cloud")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-680, 180)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-460, 180)
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    mr_c = nt.nodes.new("ShaderNodeMapRange")
    mr_c.location = (-260, 180)
    mr_c.inputs["From Min"].default_value = -0.65
    mr_c.inputs["From Max"].default_value = 0.75
    mr_c.clamp = True
    nt.links.new(sep.outputs["Z"], mr_c.inputs["Value"])

    mix_c, f_c, a_c, b_c, res_c = _mix_rgba(nt, loc=(-20, 180))
    a_c.default_value = (0.64, 0.70, 0.84, 1.0)  # Soft atmospheric azure-lavender underside
    b_c.default_value = (1.00, 0.94, 0.85, 1.0)  # Sunlit warm cream-peach cumulus crown!
    nt.links.new(mr_c.outputs["Result"], f_c)
    nt.links.new(res_c, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.94
    bsdf.inputs["Subsurface Weight"].default_value = 0.75
    bsdf.inputs["Subsurface Scale"].default_value = 0.50
    nt.links.new(res_c, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.22
    mats["cloud"] = m

    # 23. Soft Translucent Wispy Steam Puffs (smokestack plume!)
    m, nt, bsdf, out = _new_mat("Steam_Puff")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-420, -180)
    lw.inputs["Blend"].default_value = 0.42
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.location = (-200, -180)
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    mul_a = nt.nodes.new("ShaderNodeMath")
    mul_a.operation = "MULTIPLY"
    mul_a.location = (0, -180)
    mul_a.inputs[1].default_value = 0.62
    nt.links.new(inv.outputs["Value"], mul_a.inputs[0])

    bsdf.inputs["Base Color"].default_value = (0.98, 0.95, 0.90, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Subsurface Weight"].default_value = 0.65
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.94, 0.84, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.20
    nt.links.new(mul_a.outputs["Value"], bsdf.inputs["Alpha"])
    mats["steam"] = m

    # 24. Warm Honey-Amber Edison Filament Glow (rich warm orange-gold, never clipped chalky white!)
    m, nt, bsdf, _ = _new_mat("Edison_Glow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.62, 0.14, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.52, 0.08, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 6.2
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["edison_glow"] = m

    # 25. Warm Golden Amber Lantern & Porthole Glass
    m, nt, bsdf, _ = _new_mat("Porthole_Glow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.64, 0.16, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.50, 0.09, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 5.2
    bsdf.inputs["Roughness"].default_value = 0.14
    mats["porthole_glow"] = m

    # 26. Intense Boiler Firebox Coals Glow (rich saturated fiery magma-orange under AgX!)
    m, nt, bsdf, _ = _new_mat("Boiler_Fire")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-600, 0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-360, 0)
    noise.inputs["Scale"].default_value = 16.0
    noise.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix, f_in, a_in, b_in, res_out = _mix_rgba(nt, loc=(-80, 40))
    a_in.default_value = (0.90, 0.05, 0.005, 1.0)
    b_in.default_value = (1.00, 0.30, 0.02, 1.0)
    nt.links.new(noise.outputs["Fac"], f_in)
    bsdf.inputs["Base Color"].default_value = (0.18, 0.02, 0.005, 1.0)
    nt.links.new(res_out, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.6
    mats["firebox"] = m

    # 27. Floating Golden Firefly Luminescence Orbs
    m, nt, bsdf, _ = _new_mat("Firefly_Gold")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.90, 0.40, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.84, 0.30, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 22.0
    mats["firefly"] = m

    # 28. Underside Laputa Aether Core Glow (warm turquoise-amber crystal)
    m, nt, bsdf, _ = _new_mat("Aether_Core")
    bsdf.inputs["Base Color"].default_value = (0.35, 0.88, 0.92, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.32, 0.88, 0.96, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 9.5
    bsdf.inputs["Roughness"].default_value = 0.10
    mats["aether_core"] = m

    # 29. Cream & Burgundy Canvas (tail fins & awning)
    m, nt, bsdf, _ = _new_mat("Canvas_Cream")
    _add_noise_variation(nt, bsdf, (0.82, 0.74, 0.58), (0.90, 0.84, 0.70), scale=24.0, rough_base=0.76, rough_amp=0.06, bump_strength=0.05, bump_scale=90.0)
    mats["canvas_cream"] = m

    m, nt, bsdf, _ = _new_mat("Canvas_Burgundy")
    _add_noise_variation(nt, bsdf, (0.36, 0.045, 0.06), (0.48, 0.075, 0.09), scale=22.0, rough_base=0.72, rough_amp=0.06, bump_strength=0.05, bump_scale=90.0)
    mats["canvas_burgundy"] = m

    # 30. Image-Backed Steampunk Signage, Dials & Hull Textures
    mats["plaque_conservatory"] = _load_image_mat(
        "Mat_Plaque_Conservatory", "plaque_conservatory.png", metallic=0.68, roughness=0.28, coat=0.25, emission_strength=0.08, bump_strength=0.025
    )
    mats["gauge_pressure"] = _load_image_mat(
        "Mat_Gauge_Pressure", "gauge_pressure_main.png", metallic=0.05, roughness=0.18, coat=0.75, emission_strength=0.18, bump_strength=0.0
    )
    mats["gauge_altitude"] = _load_image_mat(
        "Mat_Gauge_Altitude", "gauge_altitude.png", metallic=0.05, roughness=0.18, coat=0.75, emission_strength=0.18, bump_strength=0.0
    )
    mats["botanical_chart"] = _load_image_mat(
        "Mat_Botanical_Chart", "botanical_chart.png", metallic=0.0, roughness=0.62, coat=0.0, emission_strength=0.12, bump_strength=0.015
    )
    mats["compass_inlay"] = _load_image_mat(
        "Mat_Compass_Inlay", "compass_inlay.png", metallic=0.52, roughness=0.30, coat=0.20, emission_strength=0.04, bump_strength=0.02
    )
    mats["airship_stripes"] = _load_image_mat(
        "Mat_Airship_Stripes", "airship_stripes.png", metallic=0.02, roughness=0.64, coat=0.05, emission_strength=0.0, bump_strength=0.03
    )
    mats["airship_pennant"] = _load_image_mat(
        "Mat_Airship_Pennant", "airship_pennant.png", metallic=0.0, roughness=0.68, coat=0.0, emission_strength=0.04, bump_strength=0.02
    )

    return mats
