"""Cycles PBR & image-backed materials for Diorama #13: Vintage Suitcase Amalfi Coast.

All image textures are loaded cleanly from ./textures/ and packed before saving .blend.
"""

from __future__ import annotations

import os
import bpy

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


def _new_mat(name: str):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _mix_rgba(nt, fac, col_a, col_b, loc=(0, 0)):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = "MIX"
    node.clamp_factor = True
    node.location = loc
    if isinstance(fac, (int, float)):
        node.inputs[0].default_value = fac
    else:
        nt.links.new(fac, node.inputs[0])
    if isinstance(col_a, tuple):
        node.inputs[6].default_value = col_a
    else:
        nt.links.new(col_a, node.inputs[6])
    if isinstance(col_b, tuple):
        node.inputs[7].default_value = col_b
    else:
        nt.links.new(col_b, node.inputs[7])
    return node


def _load_image(filename: str) -> bpy.types.Image:
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    return img


def _add_noise_pbr(
    nt,
    bsdf,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    scale: float = 8.0,
    detail: float = 6.0,
    rough_base: float = 0.50,
    rough_amp: float = 0.10,
    bump_strength: float = 0.08,
    bump_scale: float = 24.0,
    ao_dark: float = 0.22,
    ao_dist: float = 0.45,
) -> None:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-520, 180)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-280, 200)
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[1].position = 0.78
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    mix_col = _mix_rgba(nt, ramp.outputs["Color"], col_a, col_b, loc=(-20, 200))

    if ao_dark > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ao.location = (-260, 420)
        dark = (col_a[0] * (1.0 - ao_dark), col_a[1] * (1.0 - ao_dark), col_a[2] * (1.0 - ao_dark), 1.0)
        mix_ao = _mix_rgba(nt, ao.outputs["AO"], dark, mix_col.outputs[2], loc=(180, 240))
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-20, -20)
    mr.inputs["From Min"].default_value = 0.22
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = max(0.03, rough_base - rough_amp)
    mr.inputs["To Max"].default_value = min(0.98, rough_base + rough_amp)
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0.0:
        bnoise = nt.nodes.new("ShaderNodeTexNoise")
        bnoise.location = (-520, -240)
        bnoise.inputs["Scale"].default_value = bump_scale
        bnoise.inputs["Detail"].default_value = 8.0
        nt.links.new(tc.outputs["Object"], bnoise.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (160, -220)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.03
        nt.links.new(bnoise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _make_leather_mat(
    name: str,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    rough_base: float = 0.36,
    pebble_scale: float = 36.0,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)

    # Large soft patina variation
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-600, 220)
    n_macro.inputs["Scale"].default_value = 2.6
    n_macro.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    mix_col = _mix_rgba(nt, n_macro.outputs["Fac"], col_a, col_b, loc=(-240, 220))

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.40
    ao.location = (-240, 420)
    dark = (col_a[0] * 0.58, col_a[1] * 0.55, col_a[2] * 0.52, 1.0)
    mix_ao = _mix_rgba(nt, ao.outputs["AO"], dark, mix_col.outputs[2], loc=(120, 240))
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    # Classic fine pebbled Voronoi leather grain
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.location = (-600, -180)
    vor.inputs["Scale"].default_value = pebble_scale
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    # Roughness variation between pebble peaks & valleys
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-160, -40)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.85
    mr.inputs["To Min"].default_value = max(0.18, rough_base - 0.10)
    mr.inputs["To Max"].default_value = min(0.75, rough_base + 0.14)
    nt.links.new(vor.outputs["Distance"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Coat Weight"].default_value = 0.16
    bsdf.inputs["Coat Roughness"].default_value = 0.34

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (120, -200)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_image_mat(
    name: str,
    filename: str,
    roughness: float = 0.58,
    bump_strength: float = 0.03,
    emission_strength: float = 0.0,
    coat: float = 0.0,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 0)

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image(filename)
    tex.extension = "CLIP" if "sticker" in filename or "sign" in filename else "REPEAT"
    tex.location = (-340, 120)
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if bump_strength > 0.0:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-360, -220)
        noise.inputs["Scale"].default_value = 45.0
        noise.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (100, -220)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.012
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_metal_mat(
    name: str,
    color: tuple[float, float, float, float],
    roughness: float = 0.22,
    bump_strength: float = 0.03,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Metallic"].default_value = 1.0
    _add_noise_pbr(
        nt,
        bsdf,
        col_a=(color[0] * 0.88, color[1] * 0.86, color[2] * 0.82, 1.0),
        col_b=color,
        scale=12.0,
        detail=6.0,
        rough_base=roughness,
        rough_amp=0.06,
        bump_strength=bump_strength,
        bump_scale=36.0,
        ao_dark=0.20,
        ao_dist=0.25,
    )
    return mat


def _make_mediterranean_water_mat() -> bpy.types.Material:
    """Luminous, crystal-clear turquoise-to-cobalt Mediterranean sea water.

    Uses Fresnel-mixed Transparent + glossy surface with gentle dual-scale wind ripples
    and rich turquoise Volume Absorption so the sunlit sandy seabed, rocks, and caustics
    shine clearly through shallow water while deeper water shifts naturally to rich cobalt!
    """
    mat = bpy.data.materials.new(name="Mat_Mediterranean_Water")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, -120)

    # Dual-scale Mediterranean breeze ripple normal map
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.location = (-600, -40)
    n1.inputs["Scale"].default_value = 3.2
    n1.inputs["Detail"].default_value = 5.0
    n1.inputs["Roughness"].default_value = 0.48
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.location = (-600, -260)
    n2.inputs["Scale"].default_value = 11.5
    n2.inputs["Detail"].default_value = 4.0
    n2.inputs["Roughness"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    add_n = nt.nodes.new("ShaderNodeMath")
    add_n.operation = "MULTIPLY_ADD"
    add_n.location = (-360, -140)
    add_n.inputs[1].default_value = 0.65
    nt.links.new(n1.outputs["Fac"], add_n.inputs[0])

    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.location = (-360, -280)
    mul2.inputs[1].default_value = 0.35
    nt.links.new(n2.outputs["Fac"], mul2.inputs[0])

    sum_h = nt.nodes.new("ShaderNodeMath")
    sum_h.operation = "ADD"
    sum_h.location = (-160, -180)
    nt.links.new(add_n.outputs["Value"], sum_h.inputs[0])
    nt.links.new(mul2.outputs["Value"], sum_h.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (60, -180)
    bump.inputs["Strength"].default_value = 0.085
    bump.inputs["Distance"].default_value = 0.025
    nt.links.new(sum_h.outputs["Value"], bump.inputs["Height"])

    # Clean Fresnel reflectivity (zero harsh glare, crisp sparkling sun glints!)
    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.location = (120, 240)
    fres.inputs["IOR"].default_value = 1.333
    nt.links.new(bump.outputs["Normal"], fres.inputs["Normal"])

    # Keep reflection controlled (max ~0.48) so underwater beach/rocks stay vividly readable
    fres_map = nt.nodes.new("ShaderNodeMapRange")
    fres_map.clamp = True
    fres_map.location = (320, 240)
    fres_map.inputs["From Min"].default_value = 0.02
    fres_map.inputs["From Max"].default_value = 0.85
    fres_map.inputs["To Min"].default_value = 0.04
    fres_map.inputs["To Max"].default_value = 0.44
    nt.links.new(fres.outputs["Fac"], fres_map.inputs["Value"])

    # Slightly tinted turquoise transparency (fast & noise-free in Cycles!)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (320, 40)
    transp.inputs["Color"].default_value = (0.74, 0.96, 0.96, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (320, -120)
    glossy.inputs["Color"].default_value = (0.86, 0.98, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.055
    nt.links.new(bump.outputs["Normal"], glossy.inputs["Normal"])

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (600, 40)
    nt.links.new(fres_map.outputs["Result"], mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])

    # Volumetric depth absorption: shallow = crystal aqua, deep left cove = lush Mediterranean cobalt-turquoise!
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.location = (560, -220)
    vol.inputs["Color"].default_value = (0.14, 0.72, 0.86, 1.0)
    vol.inputs["Density"].default_value = 1.55
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _make_beach_and_seabed_mat(water_z: float = 1.46) -> bpy.types.Material:
    """Warm golden sandy beach transitioning naturally into wet shoreline & sunlit underwater caustics!"""
    mat, nt, bsdf, _ = _new_mat("Mat_Beach_Sand_Caustics")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1200, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-980, 120)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Fine golden sand speckle
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-960, 340)
    noise.inputs["Scale"].default_value = 32.0
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    dry_sand = _mix_rgba(
        nt,
        noise.outputs["Fac"],
        (0.72, 0.49, 0.24, 1.0),
        (0.86, 0.66, 0.36, 1.0),
        loc=(-660, 340),
    )
    wet_sand = (0.44, 0.31, 0.16, 1.0)
    deep_seabed = (0.02, 0.18, 0.30, 1.0)

    # Wet band around waterline (Z in [1.38 .. 1.56])
    wet_fac = nt.nodes.new("ShaderNodeMapRange")
    wet_fac.clamp = True
    wet_fac.location = (-680, 140)
    wet_fac.inputs["From Min"].default_value = water_z + 0.01
    wet_fac.inputs["From Max"].default_value = water_z + 0.14
    wet_fac.inputs["To Min"].default_value = 0.0
    wet_fac.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], wet_fac.inputs["Value"])

    sand_above = _mix_rgba(nt, wet_fac.outputs["Result"], wet_sand, dry_sand.outputs[2], loc=(-400, 260))

    # Underwater depth tint: shallow warm sandy turquoise -> deeper rich cobalt-teal
    depth_fac = nt.nodes.new("ShaderNodeMapRange")
    depth_fac.clamp = True
    depth_fac.location = (-680, -40)
    depth_fac.inputs["From Min"].default_value = 0.44
    depth_fac.inputs["From Max"].default_value = water_z - 0.04
    depth_fac.inputs["To Min"].default_value = 0.0
    depth_fac.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], depth_fac.inputs["Value"])

    shallow_bed = (0.36, 0.64, 0.56, 1.0)
    under_col = _mix_rgba(nt, depth_fac.outputs["Result"], deep_seabed, shallow_bed, loc=(-400, 20))

    # Blend underwater vs above water smoothly around Z = water_z
    is_above = nt.nodes.new("ShaderNodeMapRange")
    is_above.clamp = True
    is_above.location = (-400, -160)
    is_above.inputs["From Min"].default_value = water_z - 0.04
    is_above.inputs["From Max"].default_value = water_z + 0.03
    nt.links.new(sep.outputs["Z"], is_above.inputs["Value"])

    base_sand = _mix_rgba(nt, is_above.outputs["Result"], under_col.outputs[2], sand_above.outputs[2], loc=(-140, 180))

    # Shimmering underwater Voronoi sunlight caustics ONLY below water_z!
    distort = nt.nodes.new("ShaderNodeTexNoise")
    distort.location = (-960, -340)
    distort.inputs["Scale"].default_value = 2.0
    distort.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], distort.inputs["Vector"])

    vmix = nt.nodes.new("ShaderNodeMix")
    vmix.data_type = "VECTOR"
    vmix.location = (-740, -340)
    vmix.inputs[0].default_value = 0.34
    nt.links.new(geom.outputs["Position"], vmix.inputs[4])
    nt.links.new(distort.outputs["Color"], vmix.inputs[5])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.location = (-520, -340)
    vor.inputs["Scale"].default_value = 3.2
    nt.links.new(vmix.outputs[1], vor.inputs["Vector"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.location = (-300, -340)
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr.color_ramp.elements[1].position = 0.075
    cr.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor.outputs["Distance"], cr.inputs["Fac"])

    under_mask = nt.nodes.new("ShaderNodeMapRange")
    under_mask.clamp = True
    under_mask.location = (-300, -520)
    under_mask.inputs["From Min"].default_value = water_z - 0.02
    under_mask.inputs["From Max"].default_value = water_z - 0.16
    under_mask.inputs["To Min"].default_value = 0.0
    under_mask.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], under_mask.inputs["Value"])

    caustic_fac = nt.nodes.new("ShaderNodeMath")
    caustic_fac.operation = "MULTIPLY"
    caustic_fac.location = (-60, -380)
    nt.links.new(cr.outputs["Color"], caustic_fac.inputs[0])
    nt.links.new(under_mask.outputs["Result"], caustic_fac.inputs[1])

    # Add luminous turquoise-gold sun caustics into base color & subtle emission
    caustic_col = _mix_rgba(nt, caustic_fac.outputs["Value"], base_sand.outputs[2], (0.58, 0.98, 0.94, 1.0), loc=(150, 180))
    nt.links.new(caustic_col.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Emission Color"].default_value = (0.36, 0.95, 0.92, 1.0)
    em_mul = nt.nodes.new("ShaderNodeMath")
    em_mul.operation = "MULTIPLY"
    em_mul.location = (150, -320)
    em_mul.inputs[1].default_value = 0.45
    nt.links.new(caustic_fac.outputs["Value"], em_mul.inputs[0])
    nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    # Wet sand is glossier than dry sand
    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.clamp = True
    rough_map.location = (140, -60)
    rough_map.inputs["From Min"].default_value = 0.0
    rough_map.inputs["From Max"].default_value = 1.0
    rough_map.inputs["To Min"].default_value = 0.28
    rough_map.inputs["To Max"].default_value = 0.84
    nt.links.new(wet_fac.outputs["Result"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (160, -200)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_emissive_mat(name: str, color: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Emission Color"].default_value = color
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.25
    return mat


def build_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}

    # === 1. VINTAGE LEATHER SUITCASE SHELL & HARDWARE ===
    mats["leather_caramel"] = _make_leather_mat(
        "Mat_Leather_Caramel",
        col_a=(0.25, 0.088, 0.028, 1.0),
        col_b=(0.39, 0.160, 0.058, 1.0),
        rough_base=0.33,
        pebble_scale=42.0,
    )
    mats["leather_strap"] = _make_leather_mat(
        "Mat_Leather_Strap_Dark",
        col_a=(0.12, 0.042, 0.014, 1.0),
        col_b=(0.21, 0.080, 0.028, 1.0),
        rough_base=0.30,
        pebble_scale=48.0,
    )
    mats["stitch_cream"] = _new_mat("Mat_Stitch_Cream")[0]
    mats["stitch_cream"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.86, 0.74, 0.48, 1.0)
    mats["stitch_cream"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.65

    mats["brass_polished"] = _make_metal_mat("Mat_Brass_Polished", (0.86, 0.64, 0.24, 1.0), roughness=0.20, bump_strength=0.02)
    mats["brass_aged"] = _make_metal_mat("Mat_Brass_Aged", (0.64, 0.46, 0.18, 1.0), roughness=0.34, bump_strength=0.04)
    mats["chrome"] = _make_metal_mat("Mat_Chrome", (0.92, 0.94, 0.96, 1.0), roughness=0.09, bump_strength=0.01)
    mats["wrought_iron"] = _make_metal_mat("Mat_Wrought_Iron", (0.12, 0.13, 0.14, 1.0), roughness=0.45, bump_strength=0.05)

    # Interior vintage cream-and-sage striped fabric lining & recessed painted sunset sky
    mats["lid_fabric"] = _make_image_mat("Mat_Lid_Fabric_Striped", "lid_fabric_striped.png", roughness=0.78, bump_strength=0.06)
    mats["painted_sky"] = _make_image_mat("Mat_Painted_Sky_Arch", "painted_sky_arch.png", roughness=0.88, bump_strength=0.01, emission_strength=0.32)

    # 5 Retro PIL Travel Luggage Stickers
    mats["sticker_amalfi"] = _make_image_mat("Mat_Sticker_Amalfi", "sticker_amalfi.png", roughness=0.46, bump_strength=0.02, coat=0.12)
    mats["sticker_capri"] = _make_image_mat("Mat_Sticker_Capri", "sticker_capri.png", roughness=0.46, bump_strength=0.02, coat=0.12)
    mats["sticker_posta"] = _make_image_mat("Mat_Sticker_PostaAerea", "sticker_posta_aerea.png", roughness=0.46, bump_strength=0.02, coat=0.12)
    mats["sticker_cn"] = _make_image_mat("Mat_Sticker_MediterraneanCN", "sticker_mediterranean_cn.png", roughness=0.46, bump_strength=0.02, coat=0.12)
    mats["sticker_sole"] = _make_image_mat("Mat_Sticker_HotelSole", "sticker_hotel_sole.png", roughness=0.46, bump_strength=0.02, coat=0.12)

    # Kiosk signboard, awning & majolica dome
    mats["sign_gelato"] = _make_image_mat("Mat_Sign_Gelato", "sign_gelato.png", roughness=0.34, bump_strength=0.015, coat=0.25)
    mats["awning_stripes"] = _make_image_mat("Mat_Awning_Stripes", "awning_stripes.png", roughness=0.76, bump_strength=0.05)
    mats["majolica_dome"] = _make_image_mat("Mat_Majolica_Dome", "majolica_dome.png", roughness=0.16, bump_strength=0.04, coat=0.85)

    # === 2. MEDITERRANEAN COVE WATER, FOAM, BEACH & STONE ===
    mats["water"] = _make_mediterranean_water_mat()
    mats["beach_sand"] = _make_beach_and_seabed_mat(water_z=1.46)

    mat_foam, nt_f, bsdf_f, _ = _new_mat("Mat_Seafoam_Lace")
    bsdf_f.inputs["Base Color"].default_value = (0.94, 0.98, 0.99, 1.0)
    bsdf_f.inputs["Roughness"].default_value = 0.42
    bsdf_f.inputs["Alpha"].default_value = 0.72
    mats["seafoam"] = mat_foam

    # Pale Mediterranean coastal limestone (cliff + promenade + balustrade)
    mat_cliff, nt_c, bsdf_c, _ = _new_mat("Mat_Limestone_Cliff")
    _add_noise_pbr(
        nt_c, bsdf_c,
        col_a=(0.36, 0.28, 0.20, 1.0),
        col_b=(0.66, 0.54, 0.40, 1.0),
        scale=2.4, detail=10.0, rough_base=0.86, rough_amp=0.09, bump_strength=0.42, bump_scale=11.0, ao_dark=0.42, ao_dist=0.72,
    )
    mats["cliff_rock"] = mat_cliff

    mat_prom, nt_p, bsdf_p, _ = _new_mat("Mat_Limestone_Promenade")
    _add_noise_pbr(
        nt_p, bsdf_p,
        col_a=(0.64, 0.55, 0.42, 1.0),
        col_b=(0.82, 0.73, 0.59, 1.0),
        scale=7.5, detail=8.0, rough_base=0.68, rough_amp=0.14, bump_strength=0.14, bump_scale=26.0, ao_dark=0.28,
    )
    mats["limestone_pale"] = mat_prom

    mat_whitewash, nt_w, bsdf_w, _ = _new_mat("Mat_Whitewash_Stone")
    _add_noise_pbr(
        nt_w, bsdf_w,
        col_a=(0.78, 0.72, 0.62, 1.0),
        col_b=(0.93, 0.88, 0.79, 1.0),
        scale=6.0, detail=6.0, rough_base=0.74, rough_amp=0.08, bump_strength=0.10, bump_scale=26.0, ao_dark=0.24,
    )
    mats["whitewash"] = mat_whitewash

    # === 3. PASTEL AMALFI VILLA STUCCO & ROOF TILES (Rich Sun-Drenched Mediterranean Palette!) ===
    stucco_palette = {
        "stucco_terracotta": ((0.64, 0.20, 0.09, 1.0), (0.79, 0.30, 0.14, 1.0)),
        "stucco_ochre":      ((0.76, 0.46, 0.11, 1.0), (0.89, 0.61, 0.20, 1.0)),
        "stucco_lemon":      ((0.84, 0.68, 0.24, 1.0), (0.94, 0.80, 0.40, 1.0)),
        "stucco_coral":      ((0.76, 0.32, 0.26, 1.0), (0.88, 0.44, 0.37, 1.0)),
        "stucco_skyblue":    ((0.30, 0.54, 0.72, 1.0), (0.45, 0.68, 0.84, 1.0)),
        "stucco_cream":      ((0.82, 0.72, 0.55, 1.0), (0.93, 0.85, 0.70, 1.0)),
    }
    for key, (ca, cb) in stucco_palette.items():
        m, nt, bsdf, _ = _new_mat(f"Mat_{key}")
        _add_noise_pbr(nt, bsdf, ca, cb, scale=4.8, detail=7.0, rough_base=0.76, rough_amp=0.09, bump_strength=0.13, bump_scale=30.0, ao_dark=0.26)
        mats[key] = m

    mat_roof, nt_r, bsdf_r, _ = _new_mat("Mat_Terracotta_Roof")
    _add_noise_pbr(
        nt_r, bsdf_r,
        col_a=(0.44, 0.12, 0.045, 1.0),
        col_b=(0.65, 0.22, 0.085, 1.0),
        scale=8.5, detail=7.0, rough_base=0.64, rough_amp=0.12, bump_strength=0.14, bump_scale=32.0, ao_dark=0.32,
    )
    mats["terracotta_roof"] = mat_roof

    mat_pot, nt_pot, bsdf_pot, _ = _new_mat("Mat_Terracotta_Pot")
    _add_noise_pbr(
        nt_pot, bsdf_pot,
        col_a=(0.54, 0.18, 0.075, 1.0),
        col_b=(0.72, 0.28, 0.125, 1.0),
        scale=10.0, detail=6.0, rough_base=0.62, rough_amp=0.10, bump_strength=0.09, bump_scale=28.0, ao_dark=0.26,
    )
    mats["terracotta_pot"] = mat_pot

    mat_shut, nt_s, bsdf_s, _ = _new_mat("Mat_Shutter_Green")
    _add_noise_pbr(
        nt_s, bsdf_s,
        col_a=(0.032, 0.15, 0.082, 1.0),
        col_b=(0.068, 0.24, 0.135, 1.0),
        scale=12.0, detail=5.0, rough_base=0.48, rough_amp=0.08, bump_strength=0.06, bump_scale=30.0, ao_dark=0.25,
    )
    mats["shutter_green"] = mat_shut

    # === 4. WOOD, BOAT, VEHICLES & BEACH PROPS ===
    mat_pier, nt_wp, bsdf_wp, _ = _new_mat("Mat_Weathered_Timber")
    _add_noise_pbr(
        nt_wp, bsdf_wp,
        col_a=(0.30, 0.22, 0.15, 1.0),
        col_b=(0.48, 0.38, 0.27, 1.0),
        scale=9.0, detail=8.0, rough_base=0.78, rough_amp=0.10, bump_strength=0.14, bump_scale=32.0, ao_dark=0.28,
    )
    mats["wood_weathered"] = mat_pier

    mat_mahog, nt_wm, bsdf_wm, _ = _new_mat("Mat_Wood_Teak")
    _add_noise_pbr(
        nt_wm, bsdf_wm,
        col_a=(0.36, 0.16, 0.06, 1.0),
        col_b=(0.54, 0.27, 0.11, 1.0),
        scale=10.0, detail=6.0, rough_base=0.38, rough_amp=0.08, bump_strength=0.06, bump_scale=28.0, ao_dark=0.20,
    )
    mats["wood_teak"] = mat_mahog

    mat_bw, _, bsdf_bw, _ = _new_mat("Mat_Boat_White")
    bsdf_bw.inputs["Base Color"].default_value = (0.94, 0.93, 0.89, 1.0)
    bsdf_bw.inputs["Roughness"].default_value = 0.26
    bsdf_bw.inputs["Coat Weight"].default_value = 0.45
    mats["boat_white"] = mat_bw

    mat_bb, _, bsdf_bb, _ = _new_mat("Mat_Boat_Cobalt")
    bsdf_bb.inputs["Base Color"].default_value = (0.04, 0.20, 0.56, 1.0)
    bsdf_bb.inputs["Roughness"].default_value = 0.24
    bsdf_bb.inputs["Coat Weight"].default_value = 0.50
    mats["boat_cobalt"] = mat_bb

    mat_mint, _, bsdf_mint, _ = _new_mat("Mat_Camper_Mint")
    bsdf_mint.inputs["Base Color"].default_value = (0.28, 0.72, 0.62, 1.0)
    bsdf_mint.inputs["Roughness"].default_value = 0.18
    bsdf_mint.inputs["Coat Weight"].default_value = 0.75
    bsdf_mint.inputs["Coat Roughness"].default_value = 0.08
    mats["camper_mint"] = mat_mint

    mat_cream_car, _, bsdf_cc, _ = _new_mat("Mat_Camper_Cream")
    bsdf_cc.inputs["Base Color"].default_value = (0.95, 0.91, 0.81, 1.0)
    bsdf_cc.inputs["Roughness"].default_value = 0.18
    bsdf_cc.inputs["Coat Weight"].default_value = 0.75
    bsdf_cc.inputs["Coat Roughness"].default_value = 0.08
    mats["camper_cream"] = mat_cream_car

    mat_scooter, _, bsdf_sc, _ = _new_mat("Mat_Scooter_Yellow")
    bsdf_sc.inputs["Base Color"].default_value = (0.96, 0.72, 0.08, 1.0)
    bsdf_sc.inputs["Roughness"].default_value = 0.16
    bsdf_sc.inputs["Coat Weight"].default_value = 0.80
    mats["scooter_yellow"] = mat_scooter

    mat_rubber, _, bsdf_rb, _ = _new_mat("Mat_Rubber_Dark")
    bsdf_rb.inputs["Base Color"].default_value = (0.04, 0.045, 0.05, 1.0)
    bsdf_rb.inputs["Roughness"].default_value = 0.78
    mats["rubber"] = mat_rubber

    mat_glass, _, bsdf_gl, _ = _new_mat("Mat_Vehicle_Glass")
    bsdf_gl.inputs["Base Color"].default_value = (0.68, 0.86, 0.92, 1.0)
    bsdf_gl.inputs["Roughness"].default_value = 0.05
    bsdf_gl.inputs["Transmission Weight"].default_value = 0.82
    bsdf_gl.inputs["IOR"].default_value = 1.48
    mats["glass_clear"] = mat_glass

    # Pastel beach umbrella fabrics (saturated sunny coastal tones!)
    umbrella_cols = {
        "umb_coral": (0.82, 0.19, 0.14, 1.0),
        "umb_aqua":  (0.08, 0.56, 0.66, 1.0),
        "umb_ochre": (0.88, 0.56, 0.08, 1.0),
        "umb_cream": (0.94, 0.89, 0.78, 1.0),
        "umb_cobalt": (0.08, 0.26, 0.60, 1.0),
    }
    for k, col in umbrella_cols.items():
        m, _, bsdf, _ = _new_mat(f"Mat_{k}")
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.72
        mats[k] = m

    # === 5. MEDITERRANEAN BOTANICALS & BIRDS ===
    mat_fol, nt_lf, bsdf_lf, _ = _new_mat("Mat_Lemon_Foliage")
    _add_noise_pbr(
        nt_lf, bsdf_lf,
        col_a=(0.025, 0.16, 0.035, 1.0),
        col_b=(0.085, 0.30, 0.075, 1.0),
        scale=16.0, detail=7.0, rough_base=0.34, rough_amp=0.08, bump_strength=0.14, bump_scale=42.0, ao_dark=0.34,
    )
    bsdf_lf.inputs["Coat Weight"].default_value = 0.28
    mats["lemon_foliage"] = mat_fol

    mat_cyp, nt_cy, bsdf_cy, _ = _new_mat("Mat_Cypress_Foliage")
    _add_noise_pbr(
        nt_cy, bsdf_cy,
        col_a=(0.022, 0.11, 0.040, 1.0),
        col_b=(0.062, 0.21, 0.082, 1.0),
        scale=18.0, detail=8.0, rough_base=0.60, rough_amp=0.10, bump_strength=0.22, bump_scale=44.0, ao_dark=0.38,
    )
    mats["cypress_foliage"] = mat_cyp

    mat_lem, _, bsdf_lm, _ = _new_mat("Mat_Amalfi_Lemon")
    bsdf_lm.inputs["Base Color"].default_value = (0.98, 0.78, 0.03, 1.0)
    bsdf_lm.inputs["Roughness"].default_value = 0.28
    bsdf_lm.inputs["Coat Weight"].default_value = 0.34
    mats["lemon_yellow"] = mat_lem

    mat_boug, nt_bg, bsdf_bg, _ = _new_mat("Mat_Bougainvillea_Magenta")
    _add_noise_pbr(
        nt_bg, bsdf_bg,
        col_a=(0.56, 0.02, 0.26, 1.0),
        col_b=(0.88, 0.07, 0.44, 1.0),
        scale=20.0, detail=7.0, rough_base=0.54, rough_amp=0.10, bump_strength=0.16, bump_scale=42.0, ao_dark=0.28,
    )
    mats["bougainvillea"] = mat_boug

    mat_gull_w, _, bsdf_gw, _ = _new_mat("Mat_Seagull_White")
    bsdf_gw.inputs["Base Color"].default_value = (0.96, 0.96, 0.95, 1.0)
    bsdf_gw.inputs["Roughness"].default_value = 0.52
    mats["seagull_white"] = mat_gull_w

    mat_gull_t, _, bsdf_gt, _ = _new_mat("Mat_Seagull_Slate")
    bsdf_gt.inputs["Base Color"].default_value = (0.18, 0.21, 0.26, 1.0)
    bsdf_gt.inputs["Roughness"].default_value = 0.56
    mats["seagull_slate"] = mat_gull_t

    mat_rope, _, bsdf_rp, _ = _new_mat("Mat_Hemp_Rope")
    bsdf_rp.inputs["Base Color"].default_value = (0.68, 0.56, 0.36, 1.0)
    bsdf_rp.inputs["Roughness"].default_value = 0.88
    mats["rope"] = mat_rope

    # === 6. WARM GOLDEN GLOWS (WINDOWS, FAIRY BULBS, HEADLIGHTS, LAMPS) ===
    mats["window_glow"] = _make_emissive_mat("Mat_Window_WarmGlow", (1.0, 0.60, 0.16, 1.0), strength=4.8)
    mats["bulb_glow"] = _make_emissive_mat("Mat_Festival_Bulb", (1.0, 0.68, 0.22, 1.0), strength=15.0)
    mats["headlight_glow"] = _make_emissive_mat("Mat_Headlight_Glow", (1.0, 0.86, 0.55, 1.0), strength=9.5)
    mats["wire_dark"] = _new_mat("Mat_Wire_Dark")[0]
    mats["wire_dark"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.04, 0.04, 0.04, 1.0)
    mats["wire_dark"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6

    # Gelato counter pastel flavor scoops
    for gname, gcol in [
        ("gelato_pistachio", (0.58, 0.78, 0.42, 1.0)),
        ("gelato_berry",     (0.84, 0.24, 0.40, 1.0)),
        ("gelato_lemon",     (0.96, 0.88, 0.38, 1.0)),
        ("gelato_choc",      (0.28, 0.14, 0.07, 1.0)),
    ]:
        gm, _, gbsdf, _ = _new_mat(f"Mat_{gname}")
        gbsdf.inputs["Base Color"].default_value = gcol
        gbsdf.inputs["Roughness"].default_value = 0.42
        mats[gname] = gm

    return mats
