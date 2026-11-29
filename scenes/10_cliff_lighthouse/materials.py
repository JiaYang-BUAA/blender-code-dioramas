"""Refined procedural & image-based Cycles materials for Diorama #4 (Blender 5.2 LTS)."""

from __future__ import annotations

import os
import bpy

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


def _new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node, bpy.types.Node]:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _mix_rgba(nt: bpy.types.NodeTree, fac, col_a, col_b, loc=(0, 0)):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = "MIX"
    node.clamp_factor = True
    node.location = loc
    if isinstance(fac, (int, float)):
        node.inputs["Factor"].default_value = fac
    else:
        nt.links.new(fac, node.inputs["Factor"])
    if isinstance(col_a, tuple):
        node.inputs["A"].default_value = col_a
    else:
        nt.links.new(col_a, node.inputs["A"])
    if isinstance(col_b, tuple):
        node.inputs["B"].default_value = col_b
    else:
        nt.links.new(col_b, node.inputs["B"])
    return node


def _add_noise_variation(
    nt: bpy.types.NodeTree,
    bsdf: bpy.types.Node,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    scale: float = 6.0,
    detail: float = 5.0,
    bump_strength: float = 0.08,
    ao_dark: float = 0.25,
) -> None:
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-700, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-460, 140)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-240, 180)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[1].position = 0.78
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    mix_col = _mix_rgba(nt, ramp.outputs["Color"], col_a, col_b, loc=(0, 180))

    if ao_dark > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.50
        ao.location = (-240, 380)
        ao_col = (col_a[0] * (1.0 - ao_dark), col_a[1] * (1.0 - ao_dark), col_a[2] * (1.0 - ao_dark), 1.0)
        mix_ao = _mix_rgba(nt, ao.outputs["AO"], ao_col, mix_col.outputs["Result"], loc=(180, 220))
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (160, -140)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.04
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _add_underwater_caustics(nt: bpy.types.NodeTree, bsdf: bpy.types.Node, strength: float = 0.28) -> None:
    """Delicate organic shimmering sunlight caustic filaments below Z = 0.0 (NOT blocky Voronoi cells)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1050, -340)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-840, -520)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    depth_mask = nt.nodes.new("ShaderNodeMapRange")
    depth_mask.clamp = True
    depth_mask.location = (-600, -520)
    depth_mask.inputs["From Min"].default_value = -0.10
    depth_mask.inputs["From Max"].default_value = 0.0
    depth_mask.inputs["To Min"].default_value = 1.0
    depth_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], depth_mask.inputs["Value"])

    # Strong wave-ripple distortion breaks up Voronoi regularity into natural water caustics
    distort = nt.nodes.new("ShaderNodeTexNoise")
    distort.location = (-840, -280)
    distort.inputs["Scale"].default_value = 1.8
    distort.inputs["Detail"].default_value = 4.0
    distort.inputs["Roughness"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], distort.inputs["Vector"])

    vec_mix = nt.nodes.new("ShaderNodeMix")
    vec_mix.data_type = "VECTOR"
    vec_mix.location = (-620, -280)
    vec_mix.inputs["Factor"].default_value = 0.42
    nt.links.new(geom.outputs["Position"], vec_mix.inputs["A"])
    nt.links.new(distort.outputs["Color"], vec_mix.inputs["B"])

    # Two overlapping scales of crisp fine caustic web filaments
    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.feature = "DISTANCE_TO_EDGE"
    vor1.location = (-400, -240)
    vor1.inputs["Scale"].default_value = 3.1
    nt.links.new(vec_mix.outputs["Result"], vor1.inputs["Vector"])

    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.feature = "DISTANCE_TO_EDGE"
    vor2.location = (-400, -400)
    vor2.inputs["Scale"].default_value = 5.4
    nt.links.new(vec_mix.outputs["Result"], vor2.inputs["Vector"])

    cr1 = nt.nodes.new("ShaderNodeValToRGB")
    cr1.location = (-180, -240)
    cr1.color_ramp.elements[0].position = 0.0
    cr1.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr1.color_ramp.elements[1].position = 0.055
    cr1.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor1.outputs["Distance"], cr1.inputs["Fac"])

    cr2 = nt.nodes.new("ShaderNodeValToRGB")
    cr2.location = (-180, -400)
    cr2.color_ramp.elements[0].position = 0.0
    cr2.color_ramp.elements[0].color = (0.55, 0.55, 0.55, 1.0)
    cr2.color_ramp.elements[1].position = 0.045
    cr2.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor2.outputs["Distance"], cr2.inputs["Fac"])

    add_c = nt.nodes.new("ShaderNodeMath")
    add_c.operation = "ADD"
    add_c.use_clamp = True
    add_c.location = (40, -310)
    nt.links.new(cr1.outputs["Color"], add_c.inputs[0])
    nt.links.new(cr2.outputs["Color"], add_c.inputs[1])

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    mult.location = (180, -340)
    nt.links.new(add_c.outputs["Value"], mult.inputs[0])
    nt.links.new(depth_mask.outputs["Result"], mult.inputs[1])

    mult_str = nt.nodes.new("ShaderNodeMath")
    mult_str.operation = "MULTIPLY"
    mult_str.location = (300, -340)
    mult_str.inputs[1].default_value = strength
    nt.links.new(mult.outputs["Value"], mult_str.inputs[0])

    bsdf.inputs["Emission Color"].default_value = (0.48, 0.96, 0.98, 1.0)
    nt.links.new(mult_str.outputs["Value"], bsdf.inputs["Emission Strength"])


def _make_water_material(name: str, is_cutwall: bool = False) -> bpy.types.Material:
    """Crystal-clear, jewel-like turquoise ocean glass shader (clean low-closure Cycles graph)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)

    # Use clean Glass BSDF for crystal-clear refraction & zero closure overflow warning!
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.location = (120, 160)
    if is_cutwall:
        # Optical museum-case glass side face: IOR 1.06 preserves subtle edge gleam with 100% seabed clarity
        glass.inputs["Color"].default_value = (0.64, 0.96, 0.98, 1.0)
        glass.inputs["Roughness"].default_value = 0.008
        glass.inputs["IOR"].default_value = 1.06
    else:
        glass.inputs["Color"].default_value = (0.44, 0.92, 0.96, 1.0)
        glass.inputs["Roughness"].default_value = 0.024
        glass.inputs["IOR"].default_value = 1.333

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-520, 60)
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.location = (-300, 120)
        n1.inputs["Scale"].default_value = 9.0
        n1.inputs["Detail"].default_value = 5.0
        n1.inputs["Roughness"].default_value = 0.52
        nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-80, 40)
        bump.inputs["Strength"].default_value = 0.065
        bump.inputs["Distance"].default_value = 0.025
        nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], glass.inputs["Normal"])

    # Shadow ray bypass -> golden sunset sunlight streams straight down onto sandy seabed & corals!
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (120, 380)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (120, -40)
    transp.inputs["Color"].default_value = (0.72, 0.97, 0.99, 1.0)

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (480, 140)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Luminous jewel turquoise volume absorption (shallow aqua -> deep ocean teal)
    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.location = (220, -240)
    vol_abs.inputs["Color"].default_value = (0.16, 0.78, 0.86, 1.0)
    vol_abs.inputs["Density"].default_value = 0.34
    nt.links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])

    return mat


def _make_light_beam_material() -> bpy.types.Material:
    """Soft, magical Fresnel-and-axial-faded golden lighthouse light beam (zero hard cone edges)."""
    mat = bpy.data.materials.new(name="Mat_LighthouseBeam")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-540, 220)
    lw.inputs["Blend"].default_value = 0.36

    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.location = (-340, 220)
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    pow_edge = nt.nodes.new("ShaderNodeMath")
    pow_edge.operation = "POWER"
    pow_edge.location = (-150, 220)
    pow_edge.inputs[1].default_value = 3.0
    nt.links.new(inv.outputs["Value"], pow_edge.inputs[0])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-540, -60)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-340, -60)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    axial_ramp = nt.nodes.new("ShaderNodeValToRGB")
    axial_ramp.location = (-140, -60)
    elems = axial_ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.0, 0.0, 0.0, 1.0)
    elems[1].position = 0.07
    elems[1].color = (1.0, 1.0, 1.0, 1.0)
    e2 = axial_ramp.color_ramp.elements.new(0.45)
    e2.color = (0.42, 0.42, 0.42, 1.0)
    e3 = axial_ramp.color_ramp.elements.new(0.96)
    e3.color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Z"], axial_ramp.inputs["Fac"])

    mult1 = nt.nodes.new("ShaderNodeMath")
    mult1.operation = "MULTIPLY"
    mult1.location = (120, 100)
    nt.links.new(pow_edge.outputs["Value"], mult1.inputs[0])
    nt.links.new(axial_ramp.outputs["Color"], mult1.inputs[1])

    mult_alpha = nt.nodes.new("ShaderNodeMath")
    mult_alpha.operation = "MULTIPLY"
    mult_alpha.location = (280, 100)
    mult_alpha.inputs[1].default_value = 0.21
    nt.links.new(mult1.outputs["Value"], mult_alpha.inputs[0])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (280, 320)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (280, -80)
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (280, -220)
    emis.inputs["Color"].default_value = (1.0, 0.80, 0.38, 1.0)
    emis.inputs["Strength"].default_value = 3.2

    mix_beam = nt.nodes.new("ShaderNodeMixShader")
    mix_beam.location = (500, 0)
    nt.links.new(mult_alpha.outputs["Value"], mix_beam.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_beam.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix_beam.inputs[2])

    mix_shadow = nt.nodes.new("ShaderNodeMixShader")
    mix_shadow.location = (660, 80)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shadow.inputs["Fac"])
    nt.links.new(mix_beam.outputs["Shader"], mix_shadow.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shadow.inputs[2])

    nt.links.new(mix_shadow.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_image_material(
    name: str,
    filename: str,
    roughness: float = 0.45,
    metallic: float = 0.0,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    img_path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (-200, 120)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def build_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}

    # 1. Translucent Turquoise Cutaway Water
    mats["water_top"] = _make_water_material("Mat_OceanWaterTop", is_cutwall=False)
    mats["water_cutwall"] = _make_water_material("Mat_OceanWaterCutwall", is_cutwall=True)

    # 2. Underwater Warm Golden Sandy Seabed + Fine Shimmering Caustics
    mat, nt, bsdf, _ = _new_mat("Mat_SeabedSand")
    _add_noise_variation(
        nt, bsdf,
        (0.68, 0.56, 0.34, 1.0),
        (0.84, 0.72, 0.48, 1.0),
        scale=3.8, detail=5.0, bump_strength=0.14, ao_dark=0.25,
    )
    bsdf.inputs["Roughness"].default_value = 0.85
    _add_underwater_caustics(nt, bsdf, strength=0.30)
    mats["seabed_sand"] = mat

    # 3. Sculpted Coastal Cliff Rock (richer warm granite/ochre/slate strata + AO crevices + wet tide line)
    mat, nt, bsdf, _ = _new_mat("Mat_CliffRock")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-980, 220)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-760, 260)
    mapping.inputs["Scale"].default_value = (0.38, 0.38, 2.3)  # Crisp horizontal geological cliff strata!
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])

    noise_strata = nt.nodes.new("ShaderNodeTexNoise")
    noise_strata.location = (-540, 280)
    noise_strata.inputs["Scale"].default_value = 2.4
    noise_strata.inputs["Detail"].default_value = 8.0
    noise_strata.inputs["Roughness"].default_value = 0.68
    nt.links.new(mapping.outputs["Vector"], noise_strata.inputs["Vector"])

    vor_cracks = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_cracks.feature = "DISTANCE_TO_EDGE"
    vor_cracks.location = (-540, -140)
    vor_cracks.inputs["Scale"].default_value = 2.6
    nt.links.new(mapping.outputs["Vector"], vor_cracks.inputs["Vector"])

    ramp_rock = nt.nodes.new("ShaderNodeValToRGB")
    ramp_rock.location = (-280, 280)
    e0 = ramp_rock.color_ramp.elements[0]
    e0.position = 0.24
    e0.color = (0.19, 0.17, 0.16, 1.0)  # Deep coastal granite shadow seam
    e1 = ramp_rock.color_ramp.elements[1]
    e1.position = 0.78
    e1.color = (0.48, 0.37, 0.27, 1.0)  # Sun-baked warm ochre granite
    em = ramp_rock.color_ramp.elements.new(0.50)
    em.color = (0.33, 0.28, 0.24, 1.0)  # Mid weathered grey-brown rock
    nt.links.new(noise_strata.outputs["Fac"], ramp_rock.inputs["Fac"])

    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_z.location = (-760, 20)
    nt.links.new(geom.outputs["Position"], sep_z.inputs["Vector"])

    wet_range = nt.nodes.new("ShaderNodeMapRange")
    wet_range.clamp = True
    wet_range.location = (-280, 40)
    wet_range.inputs["From Min"].default_value = -0.05
    wet_range.inputs["From Max"].default_value = 0.58
    wet_range.inputs["To Min"].default_value = 0.0
    wet_range.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_z.outputs["Z"], wet_range.inputs["Value"])

    wet_tint = _mix_rgba(
        nt, wet_range.outputs["Result"],
        (0.14, 0.16, 0.15, 1.0),  # Dark mossy wet tide rock
        ramp_rock.outputs["Color"],
        loc=(-40, 220),
    )

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.85
    ao.location = (-40, 420)
    ao_mix = _mix_rgba(nt, ao.outputs["AO"], (0.08, 0.075, 0.08, 1.0), wet_tint.outputs["Result"], loc=(160, 240))
    nt.links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])

    rough_range = nt.nodes.new("ShaderNodeMapRange")
    rough_range.clamp = True
    rough_range.location = (100, 40)
    rough_range.inputs["From Min"].default_value = 0.0
    rough_range.inputs["From Max"].default_value = 1.0
    rough_range.inputs["To Min"].default_value = 0.32
    rough_range.inputs["To Max"].default_value = 0.86
    nt.links.new(wet_range.outputs["Result"], rough_range.inputs["Value"])
    nt.links.new(rough_range.outputs["Result"], bsdf.inputs["Roughness"])

    # Combine strata bump + sharp rock fracture crevices
    b_mix = nt.nodes.new("ShaderNodeMath")
    b_mix.operation = "MULTIPLY_ADD"
    b_mix.location = (-40, -140)
    b_mix.inputs[1].default_value = 0.45
    nt.links.new(vor_cracks.outputs["Distance"], b_mix.inputs[0])
    nt.links.new(noise_strata.outputs["Fac"], b_mix.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (160, -140)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.10
    nt.links.new(b_mix.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _add_underwater_caustics(nt, bsdf, strength=0.22)
    mats["cliff_rock"] = mat

    # 4. Crisp Museum-Grade Geological Cutaway Strata Cross-Section!
    mat, nt, bsdf, _ = _new_mat("Mat_CutawayStrata")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-900, 100)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-700, 160)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.location = (-700, -40)
    n_warp.inputs["Scale"].default_value = 0.42
    n_warp.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Position"], n_warp.inputs["Vector"])

    add_w = nt.nodes.new("ShaderNodeMath")
    add_w.operation = "MULTIPLY_ADD"
    add_w.location = (-480, 100)
    add_w.inputs[1].default_value = 0.35
    nt.links.new(n_warp.outputs["Fac"], add_w.inputs[0])
    nt.links.new(sep.outputs["Z"], add_w.inputs[2])

    z_map = nt.nodes.new("ShaderNodeMapRange")
    z_map.clamp = True
    z_map.location = (-300, 120)
    z_map.inputs["From Min"].default_value = -2.35
    z_map.inputs["From Max"].default_value = 4.15
    nt.links.new(add_w.outputs["Value"], z_map.inputs["Value"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.location = (-80, 140)
    els = cr.color_ramp.elements
    els[0].position = 0.0
    els[0].color = (0.12, 0.12, 0.14, 1.0)  # Deep charcoal basalt bedrock
    els[1].position = 1.0
    els[1].color = (0.34, 0.25, 0.18, 1.0)  # Rich coastal topsoil band
    for pos, col in [
        (0.09, (0.26, 0.20, 0.16, 1.0)),    # Dark slate/shale band
        (0.16, (0.58, 0.46, 0.30, 1.0)),    # Warm golden compacted seabed sand!
        (0.26, (0.44, 0.34, 0.24, 1.0)),    # Sandstone stratum
        (0.42, (0.25, 0.23, 0.22, 1.0)),    # Dark coastal granite seam
        (0.58, (0.48, 0.37, 0.27, 1.0)),    # Warm ochre granite layer
        (0.76, (0.31, 0.27, 0.24, 1.0)),    # Upper grey granite shelf
        (0.92, (0.46, 0.35, 0.24, 1.0)),    # Subsoil ochre
    ]:
        el = els.new(pos)
        el.color = col
    nt.links.new(z_map.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.80
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (160, -140)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(n_warp.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["cutaway_strata"] = mat

    # 5. Dark Slate Plinth Rim / Base Trim
    mat, nt, bsdf, _ = _new_mat("Mat_BaseTrim")
    _add_noise_variation(nt, bsdf, (0.07, 0.08, 0.10, 1.0), (0.12, 0.13, 0.15, 1.0), scale=8.0, bump_strength=0.05, ao_dark=0.1)
    bsdf.inputs["Roughness"].default_value = 0.58
    mats["base_trim"] = mat

    # 6. Lush Ghibli Coastal Meadow Turf & Grass Blades
    mat, nt, bsdf, _ = _new_mat("Mat_CliffGrass")
    _add_noise_variation(
        nt, bsdf,
        (0.10, 0.27, 0.09, 1.0),
        (0.28, 0.43, 0.13, 1.0),
        scale=2.8, detail=6.0, bump_strength=0.15, ao_dark=0.35,
    )
    bsdf.inputs["Roughness"].default_value = 0.86
    mats["cliff_grass"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_GrassBlade")
    _add_noise_variation(
        nt, bsdf,
        (0.13, 0.32, 0.10, 1.0),
        (0.35, 0.50, 0.15, 1.0),
        scale=5.0, detail=3.0, bump_strength=0.02, ao_dark=0.25,
    )
    bsdf.inputs["Roughness"].default_value = 0.72
    mats["grass_blade"] = mat

    # 7. Crisp Stylized Creamy-White Seafoam
    mat, nt, bsdf, _ = _new_mat("Mat_Seafoam")
    _add_noise_variation(
        nt, bsdf,
        (0.86, 0.95, 0.97, 1.0),
        (0.99, 1.00, 1.00, 1.0),
        scale=9.0, detail=5.0, bump_strength=0.06, ao_dark=0.0,
    )
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Emission Color"].default_value = (0.86, 0.96, 0.98, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.16
    mats["seafoam"] = mat

    # 8. Lighthouse Materials (Deeper, richer Ghibli crimson-coral so AgX renders vivid red, not salmon!)
    mat, nt, bsdf, _ = _new_mat("Mat_LighthouseWhite")
    _add_noise_variation(
        nt, bsdf,
        (0.82, 0.78, 0.71, 1.0),
        (0.94, 0.91, 0.85, 1.0),
        scale=4.5, detail=6.0, bump_strength=0.06, ao_dark=0.25,
    )
    bsdf.inputs["Roughness"].default_value = 0.68
    mats["lighthouse_white"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_LighthouseRed")
    _add_noise_variation(
        nt, bsdf,
        (0.42, 0.045, 0.035, 1.0),
        (0.62, 0.085, 0.055, 1.0),
        scale=4.8, detail=6.0, bump_strength=0.06, ao_dark=0.28,
    )
    bsdf.inputs["Roughness"].default_value = 0.48
    mats["lighthouse_red"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_LighthouseDomeRed")
    _add_noise_variation(
        nt, bsdf,
        (0.36, 0.045, 0.040, 1.0),
        (0.55, 0.085, 0.065, 1.0),
        scale=5.5, detail=5.0, bump_strength=0.05, ao_dark=0.25,
    )
    bsdf.inputs["Metallic"].default_value = 0.56
    bsdf.inputs["Roughness"].default_value = 0.34
    mats["lighthouse_dome_red"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_DarkIron")
    _add_noise_variation(
        nt, bsdf,
        (0.05, 0.06, 0.075, 1.0),
        (0.11, 0.12, 0.14, 1.0),
        scale=9.0, detail=4.0, bump_strength=0.05, ao_dark=0.20,
    )
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.38
    mats["dark_iron"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_Brass")
    _add_noise_variation(
        nt, bsdf,
        (0.70, 0.48, 0.16, 1.0),
        (0.92, 0.72, 0.30, 1.0),
        scale=8.0, detail=4.0, bump_strength=0.03, ao_dark=0.22,
    )
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.22
    mats["brass"] = mat

    mat = bpy.data.materials.new(name="Mat_LanternGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (0.98, 0.96, 0.90, 1.0)
    glass.inputs["Roughness"].default_value = 0.03
    glass.inputs["IOR"].default_value = 1.45
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 0.98, 0.92, 1.0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["lantern_glass"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_FresnelGlow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.86, 0.48, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.76, 0.30, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 28.0
    bsdf.inputs["Roughness"].default_value = 0.10
    mats["fresnel_glow"] = mat

    mats["light_beam"] = _make_light_beam_material()

    # 9. Cottage, Stone Masonry & Copper Observatory Materials
    mat, nt, bsdf, _ = _new_mat("Mat_CottagePlaster")
    _add_noise_variation(
        nt, bsdf,
        (0.80, 0.74, 0.64, 1.0),
        (0.92, 0.87, 0.78, 1.0),
        scale=5.0, detail=6.0, bump_strength=0.07, ao_dark=0.26,
    )
    bsdf.inputs["Roughness"].default_value = 0.76
    mats["cottage_plaster"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_StoneMasonry")
    _add_noise_variation(
        nt, bsdf,
        (0.36, 0.33, 0.29, 1.0),
        (0.54, 0.49, 0.43, 1.0),
        scale=6.5, detail=6.0, bump_strength=0.18, ao_dark=0.32,
    )
    bsdf.inputs["Roughness"].default_value = 0.82
    mats["stone_masonry"] = mat

    # Rich warm Mediterranean terracotta roof shingles
    mat, nt, bsdf, _ = _new_mat("Mat_RoofTerracotta")
    _add_noise_variation(
        nt, bsdf,
        (0.36, 0.11, 0.055, 1.0),
        (0.56, 0.19, 0.10, 1.0),
        scale=7.5, detail=5.0, bump_strength=0.11, ao_dark=0.32,
    )
    bsdf.inputs["Roughness"].default_value = 0.62
    mats["roof_terracotta"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_CottageWood")
    _add_noise_variation(
        nt, bsdf,
        (0.24, 0.12, 0.06, 1.0),
        (0.40, 0.22, 0.11, 1.0),
        scale=7.0, detail=5.0, bump_strength=0.09, ao_dark=0.28,
    )
    bsdf.inputs["Roughness"].default_value = 0.68
    mats["cottage_wood"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_WeatheredTimber")
    _add_noise_variation(
        nt, bsdf,
        (0.22, 0.17, 0.12, 1.0),
        (0.39, 0.31, 0.22, 1.0),
        scale=6.5, detail=6.0, bump_strength=0.12, ao_dark=0.32,
    )
    bsdf.inputs["Roughness"].default_value = 0.78
    mats["weathered_timber"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_ShutterBlue")
    _add_noise_variation(
        nt, bsdf,
        (0.14, 0.27, 0.37, 1.0),
        (0.22, 0.39, 0.49, 1.0),
        scale=6.0, detail=4.0, bump_strength=0.04, ao_dark=0.22,
    )
    bsdf.inputs["Roughness"].default_value = 0.54
    mats["shutter_blue"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_WindowGlow")
    _add_noise_variation(
        nt, bsdf,
        (1.0, 0.62, 0.20, 1.0),
        (1.0, 0.82, 0.44, 1.0),
        scale=3.5, detail=3.0, bump_strength=0.0, ao_dark=0.0,
    )
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.68, 0.24, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 9.5
    bsdf.inputs["Roughness"].default_value = 0.15
    mats["window_glow"] = mat

    # Signature Patinated Verdigris-Copper Observatory Dome
    mat, nt, bsdf, _ = _new_mat("Mat_VerdigrisCopper")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, 100)
    n_pat = nt.nodes.new("ShaderNodeTexNoise")
    n_pat.location = (-520, 180)
    n_pat.inputs["Scale"].default_value = 4.2
    n_pat.inputs["Detail"].default_value = 7.0
    n_pat.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_pat.inputs["Vector"])

    ramp_cu = nt.nodes.new("ShaderNodeValToRGB")
    ramp_cu.location = (-260, 200)
    e0 = ramp_cu.color_ramp.elements[0]
    e0.position = 0.22
    e0.color = (0.10, 0.38, 0.35, 1.0)
    e1 = ramp_cu.color_ramp.elements[1]
    e1.position = 0.84
    e1.color = (0.46, 0.33, 0.18, 1.0)
    em = ramp_cu.color_ramp.elements.new(0.55)
    em.color = (0.20, 0.58, 0.50, 1.0)
    nt.links.new(n_pat.outputs["Fac"], ramp_cu.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.40
    ao.location = (-260, 420)
    mix_ao = _mix_rgba(nt, ao.outputs["AO"], (0.06, 0.20, 0.18, 1.0), ramp_cu.outputs["Color"], loc=(80, 240))
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.58
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (40, 0)
    r_map.inputs["From Min"].default_value = 0.25
    r_map.inputs["From Max"].default_value = 0.78
    r_map.inputs["To Min"].default_value = 0.44
    r_map.inputs["To Max"].default_value = 0.22
    nt.links.new(n_pat.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (120, -160)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(n_pat.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["verdigris_copper"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_TelescopeWhite")
    bsdf.inputs["Base Color"].default_value = (0.91, 0.89, 0.84, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.20
    mats["telescope_white"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_TelescopeLens")
    bsdf.inputs["Base Color"].default_value = (0.08, 0.26, 0.48, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["Coat Weight"].default_value = 0.90
    mats["telescope_lens"] = mat

    # Ultra-soft dreamy translucent Ghibli chimney smoke
    mat = bpy.data.materials.new(name="Mat_ChimneySmoke")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.96, 0.88, 0.82, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.55
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.28, 0.28, 0.28, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Color"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["chimney_smoke"] = mat

    # 10. Sailboat & Rope Materials
    mat, nt, bsdf, _ = _new_mat("Mat_BoatNavy")
    _add_noise_variation(nt, bsdf, (0.04, 0.10, 0.22, 1.0), (0.08, 0.17, 0.32, 1.0), scale=6.0, bump_strength=0.02, ao_dark=0.2)
    bsdf.inputs["Roughness"].default_value = 0.32
    mats["boat_navy"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_BoatCream")
    _add_noise_variation(nt, bsdf, (0.86, 0.83, 0.76, 1.0), (0.95, 0.92, 0.86, 1.0), scale=6.0, bump_strength=0.02, ao_dark=0.18)
    bsdf.inputs["Roughness"].default_value = 0.34
    mats["boat_cream"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_BoatRed")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.08, 0.06, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    mats["boat_red"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_SailCanvas")
    _add_noise_variation(nt, bsdf, (0.89, 0.82, 0.68, 1.0), (0.97, 0.92, 0.80, 1.0), scale=12.0, bump_strength=0.04, ao_dark=0.14)
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Subsurface Weight"].default_value = 0.40
    mats["sail_canvas"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_Rope")
    _add_noise_variation(nt, bsdf, (0.48, 0.37, 0.22, 1.0), (0.64, 0.52, 0.34, 1.0), scale=22.0, bump_strength=0.14, ao_dark=0.22)
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["rope"] = mat

    # 11. Flora, Underwater & Wildlife Materials
    mat, nt, bsdf, _ = _new_mat("Mat_PineBark")
    _add_noise_variation(nt, bsdf, (0.16, 0.10, 0.07, 1.0), (0.28, 0.19, 0.13, 1.0), scale=8.5, detail=6.0, bump_strength=0.18, ao_dark=0.3)
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["pine_bark"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_PineFoliage")
    _add_noise_variation(
        nt, bsdf,
        (0.04, 0.17, 0.10, 1.0),
        (0.14, 0.34, 0.15, 1.0),
        scale=6.5, detail=5.0, bump_strength=0.12, ao_dark=0.36,
    )
    bsdf.inputs["Roughness"].default_value = 0.76
    mats["pine_foliage"] = mat

    for cname, rgb in [
        ("flower_yellow", (0.96, 0.76, 0.14, 1.0)),
        ("flower_coral", (0.92, 0.28, 0.20, 1.0)),
        ("flower_white", (0.98, 0.96, 0.90, 1.0)),
    ]:
        mat, nt, bsdf, _ = _new_mat(f"Mat_{cname}")
        bsdf.inputs["Base Color"].default_value = rgb
        bsdf.inputs["Roughness"].default_value = 0.62
        mats[cname] = mat

    # Vibrant underwater flora & fauna so they glow unmistakably inside the turquoise cube!
    mat, nt, bsdf, _ = _new_mat("Mat_Kelp")
    _add_noise_variation(nt, bsdf, (0.03, 0.22, 0.12, 1.0), (0.08, 0.38, 0.20, 1.0), scale=5.0, bump_strength=0.05, ao_dark=0.15)
    bsdf.inputs["Roughness"].default_value = 0.42
    mats["kelp"] = mat

    for cname, c1, c2 in [
        ("coral_pink", (0.86, 0.18, 0.28, 1.0), (0.98, 0.38, 0.44, 1.0)),
        ("coral_amber", (0.88, 0.38, 0.08, 1.0), (1.00, 0.62, 0.18, 1.0)),
        ("coral_lavender", (0.54, 0.28, 0.76, 1.0), (0.76, 0.48, 0.92, 1.0)),
        ("starfish", (0.94, 0.26, 0.08, 1.0), (1.00, 0.48, 0.16, 1.0)),
    ]:
        mat, nt, bsdf, _ = _new_mat(f"Mat_{cname}")
        _add_noise_variation(nt, bsdf, c1, c2, scale=10.0, bump_strength=0.12, ao_dark=0.12)
        bsdf.inputs["Roughness"].default_value = 0.54
        bsdf.inputs["Emission Color"].default_value = c1
        bsdf.inputs["Emission Strength"].default_value = 0.12  # Subtle natural underwater vibrancy
        mats[cname] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_FishSilver")
    bsdf.inputs["Base Color"].default_value = (0.98, 0.80, 0.38, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.70
    bsdf.inputs["Roughness"].default_value = 0.18
    mats["fish_silver"] = mat

    # Seagulls
    mat, nt, bsdf, _ = _new_mat("Mat_SeagullWhite")
    bsdf.inputs["Base Color"].default_value = (0.96, 0.95, 0.92, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.65
    mats["seagull_white"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_SeagullTip")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.16, 0.20, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.65
    mats["seagull_tip"] = mat

    mat, nt, bsdf, _ = _new_mat("Mat_SeagullBeak")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.56, 0.14, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.45
    mats["seagull_beak"] = mat

    # 12. Image-Mapped Signage & Poster Textures
    mats["pier_sign"] = _make_image_material("Mat_PierSign", "pier_signboard.png", roughness=0.52)
    mats["obs_plaque"] = _make_image_material("Mat_ObsPlaque", "observatory_plaque.png", roughness=0.26, metallic=0.78)
    mats["star_chart"] = _make_image_material("Mat_StarChart", "star_chart_poster.png", roughness=0.45, emission_strength=0.22)

    return mats
