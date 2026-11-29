"""Procedural & image-based Cycles materials for Diorama #10: 深海玻璃穹顶观测站.

Refined Round 2:
- Optical Fresnel cutaway water walls (ZERO corner split-seam distortion!) + sparkling undulating top wave canopy
  (ZERO giant inverted dome mirror artifact!) + soft luminous sapphire VolumeAbsorption.
- Saturated electric-cyan, violet & coral-pink bioluminescent jellyfish & corals (zero AgX white clipping!).
- Vibrant warm canary-yellow submarine paint & rich molten orange-amber hydrothermal fissure.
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


def _add_noise_pbr(
    nt,
    bsdf,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    scale: float = 8.0,
    detail: float = 6.0,
    rough_base: float = 0.45,
    rough_amp: float = 0.10,
    bump_strength: float = 0.08,
    bump_scale: float = 24.0,
    ao_dark: float = 0.28,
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
        ao.inputs["Distance"].default_value = 0.55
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
        bump.inputs["Distance"].default_value = 0.04
        nt.links.new(bnoise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _add_underwater_caustics(nt, bsdf, strength: float = 0.13) -> None:
    """Delicate organic shimmering aqua caustic web projected onto deep seabed and basalt."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, -380)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-860, -560)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    z_mask = nt.nodes.new("ShaderNodeMapRange")
    z_mask.clamp = True
    z_mask.location = (-620, -560)
    z_mask.inputs["From Min"].default_value = 7.4
    z_mask.inputs["From Max"].default_value = 5.8
    z_mask.inputs["To Min"].default_value = 0.0
    z_mask.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], z_mask.inputs["Value"])

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-860, -720)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    up_mask = nt.nodes.new("ShaderNodeMapRange")
    up_mask.clamp = True
    up_mask.location = (-620, -720)
    up_mask.inputs["From Min"].default_value = 0.25
    up_mask.inputs["From Max"].default_value = 0.90
    up_mask.inputs["To Min"].default_value = 0.0
    up_mask.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_n.outputs["Z"], up_mask.inputs["Value"])

    distort = nt.nodes.new("ShaderNodeTexNoise")
    distort.location = (-860, -320)
    distort.inputs["Scale"].default_value = 1.35
    distort.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], distort.inputs["Vector"])

    vec_mix = nt.nodes.new("ShaderNodeMix")
    vec_mix.data_type = "VECTOR"
    vec_mix.location = (-640, -320)
    vec_mix.inputs[0].default_value = 0.42
    nt.links.new(geom.outputs["Position"], vec_mix.inputs[4])
    nt.links.new(distort.outputs["Color"], vec_mix.inputs[5])

    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.feature = "DISTANCE_TO_EDGE"
    vor1.location = (-400, -280)
    vor1.inputs["Scale"].default_value = 2.15
    nt.links.new(vec_mix.outputs[1], vor1.inputs["Vector"])

    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.feature = "DISTANCE_TO_EDGE"
    vor2.location = (-400, -440)
    vor2.inputs["Scale"].default_value = 3.85
    nt.links.new(vec_mix.outputs[1], vor2.inputs["Vector"])

    cr1 = nt.nodes.new("ShaderNodeValToRGB")
    cr1.location = (-180, -280)
    cr1.color_ramp.elements[0].position = 0.0
    cr1.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr1.color_ramp.elements[1].position = 0.048
    cr1.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor1.outputs["Distance"], cr1.inputs["Fac"])

    cr2 = nt.nodes.new("ShaderNodeValToRGB")
    cr2.location = (-180, -440)
    cr2.color_ramp.elements[0].position = 0.0
    cr2.color_ramp.elements[0].color = (0.48, 0.48, 0.48, 1.0)
    cr2.color_ramp.elements[1].position = 0.040
    cr2.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor2.outputs["Distance"], cr2.inputs["Fac"])

    add_c = nt.nodes.new("ShaderNodeMath")
    add_c.operation = "ADD"
    add_c.use_clamp = True
    add_c.location = (30, -340)
    nt.links.new(cr1.outputs["Color"], add_c.inputs[0])
    nt.links.new(cr2.outputs["Color"], add_c.inputs[1])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    m1.location = (170, -400)
    nt.links.new(add_c.outputs["Value"], m1.inputs[0])
    nt.links.new(up_mask.outputs["Result"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    m2.location = (280, -440)
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(z_mask.outputs["Result"], m2.inputs[1])

    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    m3.location = (380, -440)
    m3.inputs[1].default_value = strength
    nt.links.new(m2.outputs["Value"], m3.inputs[0])

    bsdf.inputs["Emission Color"].default_value = (0.16, 0.78, 0.96, 1.0)
    nt.links.new(m3.outputs["Value"], bsdf.inputs["Emission Strength"])


def _make_ocean_water_mat(name: str, is_cutwall: bool = False) -> bpy.types.Material:
    """Crystal-clear optical deep-sea aquarium shader:
    - Cutwalls: Architectural Fresnel Transparent+Glossy (ZERO corner split-seam refraction distortion!)
    - Top Wave Surface: Undulating aqua Fresnel sheen + ripple bump (ZERO giant inverted double-dome mirror!)
    - Both share soft luminous sapphire-teal VolumeAbsorption so the floating ocean block glows like a deep-sea jewel!
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-420, 340)

    bypass = nt.nodes.new("ShaderNodeMath")
    bypass.operation = "MAXIMUM"
    bypass.location = (-160, 340)
    nt.links.new(lp.outputs["Is Shadow Ray"], bypass.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], bypass.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (-160, 120)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (-160, -80)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-460, -40)

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-200, -240)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0

    if is_cutwall:
        # Museum-case vertical water pane: crisp glass-like sapphire edge gleam, ZERO refraction double-image seam!
        transp.inputs["Color"].default_value = (0.90, 0.98, 1.0, 1.0)
        glossy.inputs["Color"].default_value = (0.34, 0.84, 0.98, 1.0)
        glossy.inputs["Roughness"].default_value = 0.018
        lw.inputs["Blend"].default_value = 0.14
        mr.inputs["To Min"].default_value = 0.025
        mr.inputs["To Max"].default_value = 0.16
        nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])

        mix_surf = nt.nodes.new("ShaderNodeMixShader")
        mix_surf.location = (180, 40)
        nt.links.new(mr.outputs["Result"], mix_surf.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix_surf.inputs[1])
        nt.links.new(glossy.outputs["BSDF"], mix_surf.inputs[2])
    else:
        # Top undulating ocean wave canopy: luminous sunlit turquoise swell ripples with zero harsh mirror duplication!
        transp.inputs["Color"].default_value = (0.76, 0.95, 1.0, 1.0)
        glossy.inputs["Color"].default_value = (0.36, 0.90, 1.0, 1.0)
        glossy.inputs["Roughness"].default_value = 0.055
        lw.inputs["Blend"].default_value = 0.24
        mr.inputs["To Min"].default_value = 0.07
        mr.inputs["To Max"].default_value = 0.34
        nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-740, -180)
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.location = (-520, -220)
        n1.inputs["Scale"].default_value = 5.5
        n1.inputs["Detail"].default_value = 5.0
        n1.inputs["Roughness"].default_value = 0.48
        nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-320, -180)
        bump.inputs["Strength"].default_value = 0.14
        bump.inputs["Distance"].default_value = 0.04
        nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], glossy.inputs["Normal"])

        # Delicate cool sunlit cyan shimmer on wave crests (soft emission tint so surface reads clearly from Hero!)
        emis_wave = nt.nodes.new("ShaderNodeEmission")
        emis_wave.location = (-160, -380)
        emis_wave.inputs["Color"].default_value = (0.16, 0.78, 0.96, 1.0)
        emis_wave.inputs["Strength"].default_value = 0.42

        mix_g = nt.nodes.new("ShaderNodeMixShader")
        mix_g.location = (60, -120)
        mix_g.inputs["Fac"].default_value = 0.22
        nt.links.new(glossy.outputs["BSDF"], mix_g.inputs[1])
        nt.links.new(emis_wave.outputs["Emission"], mix_g.inputs[2])

        mix_surf = nt.nodes.new("ShaderNodeMixShader")
        mix_surf.location = (240, 40)
        nt.links.new(mr.outputs["Result"], mix_surf.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix_surf.inputs[1])
        nt.links.new(mix_g.outputs["Shader"], mix_surf.inputs[2])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    mix_final.location = (520, 120)
    nt.links.new(bypass.outputs["Value"], mix_final.inputs["Fac"])
    nt.links.new(mix_surf.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])

    # Soft sapphire-teal VolumeAbsorption (higher red transmission so canary yellow sub & golden dome stay vivid!)
    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.location = (340, -240)
    vol_abs.inputs["Color"].default_value = (0.46, 0.86, 0.98, 1.0)
    vol_abs.inputs["Density"].default_value = 0.048
    nt.links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])

    return mat


def _make_acrylic_glass_mat(
    name: str,
    tint: tuple[float, float, float] = (0.78, 0.96, 1.0),
    min_refl: float = 0.03,
    max_refl: float = 0.24,
    roughness: float = 0.018,
) -> bpy.types.Material:
    """Crystal-clear Fresnel architectural/pressure acrylic dome glass."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-480, 260)

    bypass = nt.nodes.new("ShaderNodeMath")
    bypass.operation = "MAXIMUM"
    bypass.location = (-240, 260)
    nt.links.new(lp.outputs["Is Shadow Ray"], bypass.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], bypass.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (-180, 40)
    transp.inputs["Color"].default_value = (0.985, 0.996, 1.0, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (-180, -140)
    glossy.inputs["Color"].default_value = (*tint, 1.0)
    glossy.inputs["Roughness"].default_value = roughness

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-460, -80)
    lw.inputs["Blend"].default_value = 0.16

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-220, -280)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = min_refl
    mr.inputs["To Max"].default_value = max_refl
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])

    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    mix_glass.location = (100, -40)
    nt.links.new(mr.outputs["Result"], mix_glass.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_glass.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_glass.inputs[2])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    mix_final.location = (380, 80)
    nt.links.new(bypass.outputs["Value"], mix_final.inputs["Fac"])
    nt.links.new(mix_glass.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_bubble_mat() -> bpy.types.Material:
    """Translucent shimmering silver-blue gas bubble with crisp Fresnel rim gleam."""
    mat = bpy.data.materials.new(name="Mat_GasBubble")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-460, 120)
    lw.inputs["Blend"].default_value = 0.36

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (-160, 160)
    transp.inputs["Color"].default_value = (0.94, 0.99, 1.0, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (-160, -20)
    glossy.inputs["Color"].default_value = (0.76, 0.96, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.03

    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (-160, -180)
    emis.inputs["Color"].default_value = (0.58, 0.92, 1.0, 1.0)
    emis.inputs["Strength"].default_value = 2.4

    mix_rim = nt.nodes.new("ShaderNodeMixShader")
    mix_rim.location = (100, -80)
    mix_rim.inputs["Fac"].default_value = 0.34
    nt.links.new(glossy.outputs["BSDF"], mix_rim.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix_rim.inputs[2])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-220, 260)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.10
    mr.inputs["To Max"].default_value = 0.90
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])

    mix_bub = nt.nodes.new("ShaderNodeMixShader")
    mix_bub.location = (320, 60)
    nt.links.new(mr.outputs["Result"], mix_bub.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_bub.inputs[1])
    nt.links.new(mix_rim.outputs["Shader"], mix_bub.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (320, 280)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (540, 100)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_bub.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_jellyfish_mat(
    name: str,
    core_col: tuple[float, float, float],
    rim_col: tuple[float, float, float],
    strength: float = 5.2,
    min_op: float = 0.22,
    max_op: float = 0.92,
) -> bpy.types.Material:
    """Ethereal translucent glowing bioluminescent jellyfish membrane (vivid saturated AgX color, ZERO white washout!)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-520, 140)
    lw.inputs["Blend"].default_value = 0.44

    mix_col = _mix_rgba(nt, lw.outputs["Facing"], (*core_col, 1.0), (*rim_col, 1.0), loc=(-240, -80))

    mr_glow = nt.nodes.new("ShaderNodeMapRange")
    mr_glow.location = (-240, 140)
    mr_glow.inputs["From Min"].default_value = 0.0
    mr_glow.inputs["From Max"].default_value = 1.0
    mr_glow.inputs["To Min"].default_value = strength * 0.28
    mr_glow.inputs["To Max"].default_value = strength * 1.15
    nt.links.new(lw.outputs["Facing"], mr_glow.inputs["Value"])

    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (40, -60)
    nt.links.new(mix_col.outputs[2], emis.inputs["Color"])
    nt.links.new(mr_glow.outputs["Result"], emis.inputs["Strength"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (40, 140)
    transp.inputs["Color"].default_value = (
        0.40 + 0.60 * core_col[0],
        0.40 + 0.60 * core_col[1],
        0.40 + 0.60 * core_col[2],
        1.0,
    )

    mr_op = nt.nodes.new("ShaderNodeMapRange")
    mr_op.location = (-240, 320)
    mr_op.inputs["From Min"].default_value = 0.0
    mr_op.inputs["From Max"].default_value = 1.0
    mr_op.inputs["To Min"].default_value = min_op
    mr_op.inputs["To Max"].default_value = max_op
    nt.links.new(lw.outputs["Facing"], mr_op.inputs["Value"])

    mix_body = nt.nodes.new("ShaderNodeMixShader")
    mix_body.location = (320, 60)
    nt.links.new(mr_op.outputs["Result"], mix_body.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_body.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix_body.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (320, 300)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (560, 100)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_body.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_beam_mat(
    name: str,
    color: tuple[float, float, float],
    strength: float,
    alpha: float,
    edge_power: float = 2.8,
) -> bpy.types.Material:
    """Silky Fresnel-and-axial-faded volumetric-look light beam (zero hard cone edges!)."""
    mat = bpy.data.materials.new(name=name)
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

    pow_e = nt.nodes.new("ShaderNodeMath")
    pow_e.operation = "POWER"
    pow_e.location = (-140, 220)
    pow_e.inputs[1].default_value = edge_power
    nt.links.new(inv.outputs["Value"], pow_e.inputs[0])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-540, -60)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-340, -60)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-140, -60)
    elems = ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.0, 0.0, 0.0, 1.0)
    elems[1].position = 0.06
    elems[1].color = (1.0, 1.0, 1.0, 1.0)
    e2 = ramp.color_ramp.elements.new(0.45)
    e2.color = (0.42, 0.42, 0.42, 1.0)
    e3 = ramp.color_ramp.elements.new(0.96)
    e3.color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    m1.location = (120, 100)
    nt.links.new(pow_e.outputs["Value"], m1.inputs[0])
    nt.links.new(ramp.outputs["Color"], m1.inputs[1])

    m_a = nt.nodes.new("ShaderNodeMath")
    m_a.operation = "MULTIPLY"
    m_a.location = (280, 100)
    m_a.inputs[1].default_value = alpha
    nt.links.new(m1.outputs["Value"], m_a.inputs[0])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (280, -80)
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (280, -220)
    emis.inputs["Color"].default_value = (*color, 1.0)
    emis.inputs["Strength"].default_value = strength

    mix_b = nt.nodes.new("ShaderNodeMixShader")
    mix_b.location = (490, 0)
    nt.links.new(m_a.outputs["Value"], mix_b.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_b.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix_b.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (460, 260)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (660, 80)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_b.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_biocoral_mat(
    name: str,
    base_a: tuple[float, float, float],
    base_b: tuple[float, float, float],
    glow_col: tuple[float, float, float],
    glow_strength: float = 3.2,
) -> bpy.types.Material:
    """Rich velvety saturated deep-sea coral with glowing bioluminescent ridges & tips."""
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Subsurface Weight"].default_value = 0.24
    bsdf.inputs["Subsurface Scale"].default_value = 0.06
    _add_noise_pbr(
        nt,
        bsdf,
        (*base_a, 1.0),
        (*base_b, 1.0),
        scale=10.0,
        detail=6.0,
        rough_base=0.48,
        rough_amp=0.14,
        bump_strength=0.16,
        bump_scale=34.0,
        ao_dark=0.38,
    )

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, -480)
    n_glow = nt.nodes.new("ShaderNodeTexNoise")
    n_glow.location = (-520, -480)
    n_glow.inputs["Scale"].default_value = 7.0
    n_glow.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_glow.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-280, -480)
    ramp.color_ramp.elements[0].position = 0.34
    ramp.color_ramp.elements[0].color = (0.24, 0.24, 0.24, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_glow.outputs["Fac"], ramp.inputs["Fac"])

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    mult.location = (60, -480)
    mult.inputs[1].default_value = glow_strength
    nt.links.new(ramp.outputs["Color"], mult.inputs[0])

    bsdf.inputs["Emission Color"].default_value = (*glow_col, 1.0)
    nt.links.new(mult.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def _make_image_mat(
    name: str,
    filename: str,
    roughness: float = 0.30,
    metallic: float = 0.0,
    coat: float = 0.0,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    img_path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (-240, 140)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def build_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}

    # 1. Ocean Water Cube (Undulating Top Wave Canopy & Optical Fresnel Cutwalls + Meniscus Rim)
    mats["water_top"] = _make_ocean_water_mat("Mat_OceanWaterTop", is_cutwall=False)
    mats["water_cutwall"] = _make_ocean_water_mat("Mat_OceanWaterCutwall", is_cutwall=True)
    mats["water_edge_rim"] = _make_jellyfish_mat("Mat_WaterEdgeRim", (0.24, 0.86, 1.0), (0.58, 0.98, 1.0), strength=2.6, min_op=0.18, max_op=0.72)

    # 2. Acrylic Domes & Glass
    mats["dome_glass"] = _make_acrylic_glass_mat("Mat_DomeAcrylic", tint=(0.76, 0.95, 1.0), min_refl=0.03, max_refl=0.22, roughness=0.018)
    mats["sub_bubble_glass"] = _make_acrylic_glass_mat("Mat_SubCockpitBubble", tint=(0.82, 0.96, 1.0), min_refl=0.04, max_refl=0.25, roughness=0.020)
    mats["specimen_glass"] = _make_acrylic_glass_mat("Mat_SpecimenGlass", tint=(0.66, 0.96, 1.0), min_refl=0.05, max_refl=0.30, roughness=0.03)
    mats["bubble_glass"] = _make_bubble_mat()

    # 3. Volcanic Basalt Seabed & Rippled Deep-Ocean Sand (subtle refined aqua caustics!)
    m, nt, bsdf, _ = _new_mat("Mat_VolcanicBasalt")
    _add_noise_pbr(
        nt, bsdf,
        (0.028, 0.040, 0.058, 1.0),
        (0.082, 0.110, 0.145, 1.0),
        scale=4.2, detail=8.0, rough_base=0.74, rough_amp=0.14, bump_strength=0.34, bump_scale=22.0, ao_dark=0.48,
    )
    _add_underwater_caustics(nt, bsdf, strength=0.11)
    mats["volcanic_basalt"] = m

    m, nt, bsdf, _ = _new_mat("Mat_SeabedSand")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-820, 0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.location = (-560, -240)
    wave.inputs["Scale"].default_value = 3.6
    wave.inputs["Distortion"].default_value = 4.2
    wave.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    noise_s = nt.nodes.new("ShaderNodeTexNoise")
    noise_s.location = (-560, 160)
    noise_s.inputs["Scale"].default_value = 8.0
    noise_s.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise_s.inputs["Vector"])

    mix_s = _mix_rgba(nt, noise_s.outputs["Fac"], (0.048, 0.088, 0.130, 1.0), (0.105, 0.168, 0.228, 1.0), loc=(-160, 160))
    nt.links.new(mix_s.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.84

    bump_s = nt.nodes.new("ShaderNodeBump")
    bump_s.location = (100, -200)
    bump_s.inputs["Strength"].default_value = 0.20
    bump_s.inputs["Distance"].default_value = 0.04
    nt.links.new(wave.outputs["Fac"], bump_s.inputs["Height"])
    nt.links.new(bump_s.outputs["Normal"], bsdf.inputs["Normal"])
    _add_underwater_caustics(nt, bsdf, strength=0.15)
    mats["seabed_sand"] = m

    # 4. Geological Basalt Cutaway Strata (4 outer diorama base walls)
    m, nt, bsdf, _ = _new_mat("Mat_CutawayStrata")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-820, 0)
    w_st = nt.nodes.new("ShaderNodeTexWave")
    w_st.wave_type = "BANDS"
    w_st.bands_direction = "Z"
    w_st.location = (-560, 140)
    w_st.inputs["Scale"].default_value = 3.6
    w_st.inputs["Distortion"].default_value = 2.8
    w_st.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], w_st.inputs["Vector"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.location = (-280, 160)
    e0, e1 = cr.color_ramp.elements[0], cr.color_ramp.elements[1]
    e0.position, e0.color = 0.15, (0.022, 0.032, 0.048, 1.0)
    e1.position, e1.color = 0.85, (0.085, 0.120, 0.158, 1.0)
    em = cr.color_ramp.elements.new(0.52)
    em.color = (0.048, 0.068, 0.092, 1.0)
    nt.links.new(w_st.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78

    bump_st = nt.nodes.new("ShaderNodeBump")
    bump_st.location = (100, -140)
    bump_st.inputs["Strength"].default_value = 0.14
    bump_st.inputs["Distance"].default_value = 0.025
    nt.links.new(w_st.outputs["Fac"], bump_st.inputs["Height"])
    nt.links.new(bump_st.outputs["Normal"], bsdf.inputs["Normal"])
    mats["cutaway_strata"] = m

    # 5. Architectural Dark Gunmetal Plinth Base
    m, nt, bsdf, _ = _new_mat("Mat_BaseTrim")
    bsdf.inputs["Base Color"].default_value = (0.022, 0.032, 0.044, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.42
    bsdf.inputs["Roughness"].default_value = 0.34
    mats["base_trim"] = m

    # 6. Hydrothermal Vent Glowing Magma Fissure (rich molten volcanic orange-amber, NOT blown-out white!)
    m, nt, bsdf, _ = _new_mat("Mat_HydrothermalLava")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-820, 0)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.location = (-560, 120)
    vor.inputs["Scale"].default_value = 5.6
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    cr_l = nt.nodes.new("ShaderNodeValToRGB")
    cr_l.location = (-280, 140)
    cr_l.color_ramp.elements[0].position = 0.0
    cr_l.color_ramp.elements[0].color = (1.0, 0.54, 0.06, 1.0)
    cr_l.color_ramp.elements[1].position = 0.26
    cr_l.color_ramp.elements[1].color = (0.03, 0.02, 0.02, 1.0)
    e_mid = cr_l.color_ramp.elements.new(0.10)
    e_mid.color = (1.0, 0.18, 0.015, 1.0)
    nt.links.new(vor.outputs["Distance"], cr_l.inputs["Fac"])

    bsdf.inputs["Base Color"].default_value = (0.045, 0.03, 0.03, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78
    nt.links.new(cr_l.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 14.5
    mats["vent_lava"] = m

    # 7. Brushed Titanium, Dark Gunmetal, Chrome, Brass
    m, nt, bsdf, _ = _new_mat("Mat_BrushedTitanium")
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Coat Weight"].default_value = 0.20
    _add_noise_pbr(
        nt, bsdf,
        (0.44, 0.52, 0.60, 1.0),
        (0.66, 0.74, 0.82, 1.0),
        scale=14.0, rough_base=0.25, rough_amp=0.07, bump_strength=0.035, bump_scale=46.0, ao_dark=0.25,
    )
    mats["titanium"] = m

    m, nt, bsdf, _ = _new_mat("Mat_DarkTitanium")
    bsdf.inputs["Metallic"].default_value = 0.86
    _add_noise_pbr(
        nt, bsdf,
        (0.11, 0.15, 0.20, 1.0),
        (0.22, 0.27, 0.34, 1.0),
        scale=12.0, rough_base=0.33, rough_amp=0.08, bump_strength=0.04, bump_scale=36.0, ao_dark=0.30,
    )
    mats["titanium_dark"] = m

    m, nt, bsdf, _ = _new_mat("Mat_ChromePiston")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.92, 0.96, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.08
    mats["chrome"] = m

    m, nt, bsdf, _ = _new_mat("Mat_WarmBrass")
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Coat Weight"].default_value = 0.24
    _add_noise_pbr(
        nt, bsdf,
        (0.84, 0.56, 0.16, 1.0),
        (0.98, 0.74, 0.28, 1.0),
        scale=12.0, rough_base=0.19, rough_amp=0.06, bump_strength=0.025, bump_scale=42.0, ao_dark=0.20,
    )
    mats["brass"] = m

    # 8. High-Visibility Golden-Canary Yellow Submarine Paint (warm-compensated against blue water absorption!)
    m, nt, bsdf, _ = _new_mat("Mat_CanaryYellow")
    bsdf.inputs["Metallic"].default_value = 0.06
    bsdf.inputs["Coat Weight"].default_value = 0.72
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    _add_noise_pbr(
        nt, bsdf,
        (1.0, 0.54, 0.015, 1.0),
        (1.0, 0.70, 0.045, 1.0),
        scale=10.0, rough_base=0.20, rough_amp=0.05, bump_strength=0.012, bump_scale=32.0, ao_dark=0.16,
    )
    mats["sub_yellow"] = m

    m, nt, bsdf, _ = _new_mat("Mat_CeramicWhite")
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Coat Weight"].default_value = 0.55
    bsdf.inputs["Coat Roughness"].default_value = 0.09
    _add_noise_pbr(
        nt, bsdf,
        (0.86, 0.88, 0.91, 1.0),
        (0.97, 0.97, 0.98, 1.0),
        scale=12.0, rough_base=0.22, rough_amp=0.05, bump_strength=0.010, bump_scale=30.0, ao_dark=0.16,
    )
    mats["sub_white"] = m

    m, nt, bsdf, _ = _new_mat("Mat_HazardStripe")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-720, 0)
    w_hz = nt.nodes.new("ShaderNodeTexWave")
    w_hz.wave_type = "BANDS"
    w_hz.bands_direction = "DIAGONAL"
    w_hz.location = (-460, 120)
    w_hz.inputs["Scale"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], w_hz.inputs["Vector"])
    cr_hz = nt.nodes.new("ShaderNodeValToRGB")
    cr_hz.color_ramp.interpolation = "CONSTANT"
    cr_hz.location = (-200, 120)
    cr_hz.color_ramp.elements[0].position = 0.0
    cr_hz.color_ramp.elements[0].color = (0.04, 0.05, 0.06, 1.0)
    cr_hz.color_ramp.elements[1].position = 0.5
    cr_hz.color_ramp.elements[1].color = (1.0, 0.62, 0.02, 1.0)
    nt.links.new(w_hz.outputs["Fac"], cr_hz.inputs["Fac"])
    nt.links.new(cr_hz.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Coat Weight"].default_value = 0.45
    mats["hazard_stripe"] = m

    # 9. Cozy Observatory Interior Materials (Warm Honey-Oak, Rich Walnut, Rug, Mustard Chair, Books)
    m, nt, bsdf, _ = _new_mat("Mat_WarmOak")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-660, 120)
    mp.inputs["Scale"].default_value = (1.5, 9.5, 2.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n_w = nt.nodes.new("ShaderNodeTexNoise")
    n_w.location = (-440, 140)
    n_w.inputs["Scale"].default_value = 4.5
    n_w.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], n_w.inputs["Vector"])
    mix_o = _mix_rgba(nt, n_w.outputs["Fac"], (0.50, 0.24, 0.075, 1.0), (0.76, 0.42, 0.14, 1.0), loc=(-120, 160))
    nt.links.new(mix_o.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Coat Weight"].default_value = 0.22
    bump_o = nt.nodes.new("ShaderNodeBump")
    bump_o.location = (120, -160)
    bump_o.inputs["Strength"].default_value = 0.05
    bump_o.inputs["Distance"].default_value = 0.015
    nt.links.new(n_w.outputs["Fac"], bump_o.inputs["Height"])
    nt.links.new(bump_o.outputs["Normal"], bsdf.inputs["Normal"])
    mats["oak_floor"] = m

    m, nt, bsdf, _ = _new_mat("Mat_DarkWalnut")
    _add_noise_pbr(
        nt, bsdf,
        (0.18, 0.08, 0.032, 1.0),
        (0.32, 0.15, 0.064, 1.0),
        scale=10.0, rough_base=0.36, rough_amp=0.08, bump_strength=0.04, bump_scale=28.0, ao_dark=0.25,
    )
    mats["walnut"] = m

    m, nt, bsdf, _ = _new_mat("Mat_TealRug")
    bsdf.inputs["Sheen Weight"].default_value = 0.55
    _add_noise_pbr(
        nt, bsdf,
        (0.10, 0.30, 0.34, 1.0),
        (0.20, 0.46, 0.48, 1.0),
        scale=18.0, rough_base=0.88, rough_amp=0.06, bump_strength=0.09, bump_scale=65.0, ao_dark=0.22,
    )
    mats["rug_teal"] = m

    m, nt, bsdf, _ = _new_mat("Mat_MustardFabric")
    bsdf.inputs["Sheen Weight"].default_value = 0.65
    _add_noise_pbr(
        nt, bsdf,
        (0.84, 0.44, 0.05, 1.0),
        (0.98, 0.58, 0.10, 1.0),
        scale=20.0, rough_base=0.80, rough_amp=0.06, bump_strength=0.07, bump_scale=60.0, ao_dark=0.24,
    )
    mats["mustard_fabric"] = m

    m, nt, bsdf, _ = _new_mat("Mat_LeatherStool")
    _add_noise_pbr(
        nt, bsdf,
        (0.36, 0.14, 0.05, 1.0),
        (0.52, 0.22, 0.09, 1.0),
        scale=14.0, rough_base=0.38, rough_amp=0.08, bump_strength=0.04, bump_scale=42.0, ao_dark=0.22,
    )
    mats["leather"] = m

    m, nt, bsdf, _ = _new_mat("Mat_CreamPaper")
    bsdf.inputs["Base Color"].default_value = (0.92, 0.84, 0.70, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78
    mats["cream_paper"] = m

    m, nt, bsdf, _ = _new_mat("Mat_PottedLeaf")
    bsdf.inputs["Subsurface Weight"].default_value = 0.35
    _add_noise_pbr(
        nt, bsdf,
        (0.10, 0.38, 0.12, 1.0),
        (0.22, 0.56, 0.20, 1.0),
        scale=14.0, rough_base=0.46, rough_amp=0.10, bump_strength=0.04, bump_scale=35.0, ao_dark=0.2,
    )
    mats["plant_leaf"] = m

    book_colors = {
        "book_red": (0.72, 0.12, 0.09),
        "book_navy": (0.10, 0.20, 0.46),
        "book_ochre": (0.86, 0.54, 0.10),
        "book_teal": (0.10, 0.46, 0.46),
        "book_cream": (0.86, 0.76, 0.58),
    }
    for bkey, bcol in book_colors.items():
        m, nt, bsdf, _ = _new_mat(f"Mat_{bkey}")
        bsdf.inputs["Base Color"].default_value = (*bcol, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.66
        mats[bkey] = m

    # 10. Emissive Fixtures (Rich golden-amber lamps so globes glow warm honey-gold instead of clipped flat white!)
    def _make_emissive(name: str, col: tuple[float, float, float], strength: float) -> bpy.types.Material:
        m_e, _, b_e, _ = _new_mat(name)
        b_e.inputs["Base Color"].default_value = (*col, 1.0)
        b_e.inputs["Roughness"].default_value = 0.18
        b_e.inputs["Emission Color"].default_value = (*col, 1.0)
        b_e.inputs["Emission Strength"].default_value = strength
        return m_e

    mats["lamp_warm"] = _make_emissive("Mat_LampWarm", (1.0, 0.68, 0.22), 11.5)
    mats["strip_warm"] = _make_emissive("Mat_StripWarm", (1.0, 0.64, 0.20), 6.5)
    mats["floodlight_lens"] = _make_emissive("Mat_FloodlightLens", (0.90, 0.97, 1.0), 16.0)
    mats["cyan_led"] = _make_emissive("Mat_CyanLED", (0.14, 0.90, 1.0), 7.5)
    mats["amber_led"] = _make_emissive("Mat_AmberLED", (1.0, 0.54, 0.08), 8.5)
    mats["nav_red"] = _make_emissive("Mat_NavRed", (1.0, 0.08, 0.06), 14.0)
    mats["nav_green"] = _make_emissive("Mat_NavGreen", (0.08, 1.0, 0.34), 14.0)
    mats["specimen_fluid"] = _make_jellyfish_mat("Mat_SpecimenFluid", (0.06, 0.68, 0.88), (0.24, 0.96, 1.0), strength=3.4)

    # 11. Silky Searchlight Beam & Subtle Top-Down Aqua Caustic Godrays
    mats["searchlight_beam"] = _make_beam_mat("Mat_SearchlightBeam", (0.76, 0.96, 1.0), strength=3.8, alpha=0.25, edge_power=2.6)
    mats["caustic_godray"] = _make_beam_mat("Mat_CausticGodray", (0.28, 0.88, 1.0), strength=1.25, alpha=0.055, edge_power=2.3)

    # 12. Bioluminescent Jellyfish (vivid saturated electric cyan, violet & coral-pink, ZERO white clipping!)
    mats["jelly_cyan"] = _make_jellyfish_mat("Mat_JellyCyan", (0.04, 0.62, 0.98), (0.18, 0.96, 1.0), strength=5.4, min_op=0.20, max_op=0.92)
    mats["jelly_violet"] = _make_jellyfish_mat("Mat_JellyViolet", (0.40, 0.08, 0.96), (0.78, 0.26, 1.0), strength=5.6, min_op=0.22, max_op=0.92)
    mats["jelly_coral"] = _make_jellyfish_mat("Mat_JellyCoral", (0.98, 0.16, 0.42), (1.0, 0.42, 0.66), strength=5.6, min_op=0.22, max_op=0.92)

    mats["jelly_tent_cyan"] = _make_jellyfish_mat("Mat_JellyTentCyan", (0.08, 0.80, 1.0), (0.40, 1.0, 1.0), strength=4.2, min_op=0.35, max_op=0.92)
    mats["jelly_tent_violet"] = _make_jellyfish_mat("Mat_JellyTentViolet", (0.56, 0.16, 1.0), (0.88, 0.42, 1.0), strength=4.2, min_op=0.35, max_op=0.92)
    mats["jelly_tent_coral"] = _make_jellyfish_mat("Mat_JellyTentCoral", (1.0, 0.24, 0.48), (1.0, 0.56, 0.74), strength=4.2, min_op=0.35, max_op=0.92)

    # 13. Bioluminescent Corals, Anemones, Kelp & Neon Fish (deep velvety saturation + electric bioluminescent glow!)
    mats["coral_cyan"] = _make_biocoral_mat("Mat_CoralCyan", (0.02, 0.24, 0.36), (0.08, 0.58, 0.74), (0.06, 0.92, 1.0), glow_strength=3.6)
    mats["coral_magenta"] = _make_biocoral_mat("Mat_CoralMagenta", (0.38, 0.04, 0.28), (0.74, 0.12, 0.52), (1.0, 0.18, 0.66), glow_strength=3.6)
    mats["coral_coral"] = _make_biocoral_mat("Mat_CoralPink", (0.48, 0.09, 0.14), (0.88, 0.22, 0.28), (1.0, 0.32, 0.38), glow_strength=3.2)
    mats["coral_violet"] = _make_biocoral_mat("Mat_CoralViolet", (0.18, 0.05, 0.44), (0.44, 0.14, 0.80), (0.62, 0.22, 1.0), glow_strength=3.8)
    mats["coral_amber"] = _make_biocoral_mat("Mat_CoralAmber", (0.46, 0.18, 0.03), (0.88, 0.42, 0.06), (1.0, 0.58, 0.10), glow_strength=3.6)

    mats["kelp_bio"] = _make_biocoral_mat("Mat_KelpBio", (0.012, 0.14, 0.16), (0.03, 0.30, 0.28), (0.05, 0.82, 0.72), glow_strength=0.68)
    mats["fish_neon"] = _make_biocoral_mat("Mat_FishNeon", (0.02, 0.18, 0.48), (0.08, 0.52, 0.92), (0.06, 0.82, 1.0), glow_strength=2.4)

    # 14. Crisp Image-Backed PIL Textures
    mats["tex_station_badge"] = _make_image_mat("Mat_StationBadge", "station_badge.png", roughness=0.28, metallic=0.22, coat=0.35, emission_strength=2.0)
    mats["tex_sonar_main"] = _make_image_mat("Mat_SonarMain", "sonar_console_main.png", roughness=0.14, emission_strength=3.2)
    mats["tex_sonar_bio"] = _make_image_mat("Mat_SonarBio", "sonar_console_bio.png", roughness=0.14, emission_strength=2.8)
    mats["tex_specimen_poster"] = _make_image_mat("Mat_SpecimenPoster", "specimen_poster.png", roughness=0.58, emission_strength=0.12)
    mats["tex_sub_stencil"] = _make_image_mat("Mat_SubStencil", "sub_stencil.png", roughness=0.22, coat=0.55, emission_strength=0.06)
    mats["tex_sub_dash"] = _make_image_mat("Mat_SubDash", "sub_cockpit_dash.png", roughness=0.16, emission_strength=3.6)

    return mats
