"""Procedural & PIL image-backed Cycles 5.2 materials for Diorama #16 (Round 2 Refined):
Wide Horizontal Hollow Twin-Cliff Arch Viaduct ("云海峡谷蒸汽火车石拱桥与桥墩驿站").

Round 2 Shader Refinements:
- Richer weathered alpine ashlar masonry with varied warm-ochre & cool-slate granite blocks,
  deeper carved mortar grooves, vertical rain weathering & mossy damp lower piers.
- Deeper 2500K honey-amber glowing train & signal cabin windows (zero AgX white clipping!).
- Shimmering liquid-silk translucent waterfall with bright golden Fresnel streaks.
- Airier golden-rimmed translucent steam plume & multi-tone sunlit cumulus sea of clouds.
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
    out.location = (820, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)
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
    scale: float = 7.0,
    detail: float = 6.0,
    rough_base: float = 0.50,
    rough_amp: float = 0.12,
    bump_strength: float = 0.10,
    bump_scale: float = 18.0,
    ao_dark: float = 0.28,
    metallic: float = 0.0,
) -> None:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, 180)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-340, 200)
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[1].position = 0.78
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    mix_col = _mix_rgba(nt, ramp.outputs["Color"], col_a, col_b, loc=(-60, 200))

    if ao_dark > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.55
        ao.location = (-320, 420)
        dark = (
            col_a[0] * (1.0 - ao_dark),
            col_a[1] * (1.0 - ao_dark),
            col_a[2] * (1.0 - ao_dark),
            1.0,
        )
        mix_ao = _mix_rgba(nt, ao.outputs["AO"], dark, mix_col.outputs[2], loc=(180, 240))
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = metallic

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-40, -20)
    mr.inputs["From Min"].default_value = 0.20
    mr.inputs["From Max"].default_value = 0.80
    mr.inputs["To Min"].default_value = max(0.04, rough_base - rough_amp)
    mr.inputs["To Max"].default_value = min(0.98, rough_base + rough_amp)
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0.0:
        bnoise = nt.nodes.new("ShaderNodeTexNoise")
        bnoise.location = (-600, -240)
        bnoise.inputs["Scale"].default_value = bump_scale
        bnoise.inputs["Detail"].default_value = 7.0
        nt.links.new(tc.outputs["Object"], bnoise.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (180, -220)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.03
        nt.links.new(bnoise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _load_image_tex(nt, filename: str, loc=(-460, 180)):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    tex.location = loc
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (loc[0] - 240, loc[1])
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    return tex


def _make_granite_cliff(wet: bool = False) -> bpy.types.Material:
    """Chiseled stratified alpine granite with horizontal rock bedding, sharp Voronoi fracture,
    crevice AO, and lush alpine moss tint on upward-facing ledges."""
    mat, nt, bsdf, _ = _new_mat("Granite_Wet_Cliff" if wet else "Granite_Cliff_Rock")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1180, 260)

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-940, 260)
    mp.inputs["Scale"].default_value = (0.65, 0.65, 2.75)
    nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])

    strata = nt.nodes.new("ShaderNodeTexNoise")
    strata.location = (-700, 260)
    strata.inputs["Scale"].default_value = 1.95
    strata.inputs["Detail"].default_value = 9.0
    strata.inputs["Roughness"].default_value = 0.68
    strata.inputs["Distortion"].default_value = 0.72
    nt.links.new(mp.outputs["Vector"], strata.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.location = (-700, -40)
    vor.inputs["Scale"].default_value = 3.4
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])

    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.location = (-700, -260)
    fine.inputs["Scale"].default_value = 14.0
    fine.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], fine.inputs["Vector"])

    if wet:
        c_dark = (0.032, 0.038, 0.048, 1.0)
        c_mid = (0.075, 0.085, 0.095, 1.0)
        c_hi = (0.14, 0.15, 0.16, 1.0)
    else:
        c_dark = (0.075, 0.080, 0.098, 1.0)
        c_mid = (0.19, 0.185, 0.18, 1.0)
        c_hi = (0.35, 0.31, 0.27, 1.0)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-440, 260)
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = c_dark
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = c_hi
    e_mid = ramp.color_ramp.elements.new(0.50)
    e_mid.color = c_mid
    nt.links.new(strata.outputs["Fac"], ramp.inputs["Fac"])

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-700, 520)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-700, 680)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    z_mask = nt.nodes.new("ShaderNodeMapRange")
    z_mask.clamp = True
    z_mask.location = (-460, 680)
    z_mask.inputs["From Min"].default_value = 0.0
    z_mask.inputs["From Max"].default_value = 2.2
    nt.links.new(sep_p.outputs["Z"], z_mask.inputs["Value"])

    slope_mask = nt.nodes.new("ShaderNodeMapRange")
    slope_mask.clamp = True
    slope_mask.location = (-460, 500)
    slope_mask.inputs["From Min"].default_value = 0.56
    slope_mask.inputs["From Max"].default_value = 0.84
    nt.links.new(sep_n.outputs["Z"], slope_mask.inputs["Value"])

    moss_fac = nt.nodes.new("ShaderNodeMath")
    moss_fac.operation = "MULTIPLY"
    moss_fac.use_clamp = True
    moss_fac.location = (-220, 560)
    nt.links.new(slope_mask.outputs["Result"], moss_fac.inputs[0])
    nt.links.new(z_mask.outputs["Result"], moss_fac.inputs[1])

    moss_scale = nt.nodes.new("ShaderNodeMath")
    moss_scale.operation = "MULTIPLY"
    moss_scale.location = (-40, 520)
    moss_scale.inputs[1].default_value = 0.22 if wet else 0.78
    nt.links.new(moss_fac.outputs["Value"], moss_scale.inputs[0])

    col_moss = _mix_rgba(
        nt,
        moss_scale.outputs["Value"],
        ramp.outputs["Color"],
        (0.088, 0.185, 0.068, 1.0),
        loc=(100, 320),
    )

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 1.05
    ao.location = (-40, 660)

    col_ao = _mix_rgba(
        nt,
        ao.outputs["AO"],
        (0.024, 0.028, 0.042, 1.0),
        col_moss.outputs[2],
        loc=(260, 320),
    )
    nt.links.new(col_ao.outputs[2], bsdf.inputs["Base Color"])

    if wet:
        bsdf.inputs["Roughness"].default_value = 0.12
        bsdf.inputs["Coat Weight"].default_value = 0.90
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    else:
        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.location = (80, 40)
        r_map.inputs["From Min"].default_value = 0.2
        r_map.inputs["From Max"].default_value = 0.8
        r_map.inputs["To Min"].default_value = 0.74
        r_map.inputs["To Max"].default_value = 0.95
        nt.links.new(strata.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    b0 = nt.nodes.new("ShaderNodeBump")
    b0.location = (-220, -240)
    b0.inputs["Strength"].default_value = 0.18
    b0.inputs["Distance"].default_value = 0.03
    nt.links.new(fine.outputs["Fac"], b0.inputs["Height"])

    b1 = nt.nodes.new("ShaderNodeBump")
    b1.location = (0, -200)
    b1.inputs["Strength"].default_value = 0.42
    b1.inputs["Distance"].default_value = 0.08
    nt.links.new(vor.outputs["Distance"], b1.inputs["Height"])
    nt.links.new(b0.outputs["Normal"], b1.inputs["Normal"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.location = (220, -180)
    b2.inputs["Strength"].default_value = 0.30
    b2.inputs["Distance"].default_value = 0.06
    nt.links.new(strata.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _make_viaduct_ashlar() -> bpy.types.Material:
    """Centuries-old weathered alpine dressed granite ashlar masonry:
    warm-ochre vs cool-slate block variation, deep carved mortar joints, vertical rain streaks,
    damp mossy lower piers & crisp crevice AO."""
    mat, nt, bsdf, _ = _new_mat("Viaduct_Ashlar_Stone")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1240, 120)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1000, 180)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    xy_sum = nt.nodes.new("ShaderNodeMath")
    xy_sum.operation = "ADD"
    xy_sum.location = (-800, 260)
    nt.links.new(sep.outputs["X"], xy_sum.inputs[0])
    nt.links.new(sep.outputs["Y"], xy_sum.inputs[1])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-600, 200)
    nt.links.new(xy_sum.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.squash = 1.0
    brick.location = (-380, 220)
    brick.inputs["Color1"].default_value = (0.44, 0.38, 0.31, 1.0)
    brick.inputs["Color2"].default_value = (0.24, 0.24, 0.25, 1.0)
    brick.inputs["Mortar"].default_value = (0.085, 0.082, 0.078, 1.0)
    brick.inputs["Scale"].default_value = 2.85
    brick.inputs["Mortar Size"].default_value = 0.025
    brick.inputs["Mortar Smooth"].default_value = 0.22
    brick.inputs["Bias"].default_value = 0.05
    brick.inputs["Brick Width"].default_value = 0.60
    brick.inputs["Row Height"].default_value = 0.27
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

    # Vertical alpine rain streak weathering + subtle surface stone grit
    mp_rain = nt.nodes.new("ShaderNodeMapping")
    mp_rain.location = (-840, -100)
    mp_rain.inputs["Scale"].default_value = (3.6, 3.6, 0.45)
    nt.links.new(geom.outputs["Position"], mp_rain.inputs["Vector"])

    wn = nt.nodes.new("ShaderNodeTexNoise")
    wn.location = (-600, -100)
    wn.inputs["Scale"].default_value = 2.2
    wn.inputs["Detail"].default_value = 7.0
    wn.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp_rain.outputs["Vector"], wn.inputs["Vector"])

    z_damp = nt.nodes.new("ShaderNodeMapRange")
    z_damp.clamp = True
    z_damp.location = (-580, 480)
    z_damp.inputs["From Min"].default_value = -2.2
    z_damp.inputs["From Max"].default_value = 0.6
    z_damp.inputs["To Min"].default_value = 0.52
    z_damp.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], z_damp.inputs["Value"])

    col_weather = _mix_rgba(
        nt,
        wn.outputs["Fac"],
        brick.outputs["Color"],
        (0.18, 0.17, 0.15, 1.0),
        loc=(-100, 220),
    )
    col_damp = _mix_rgba(
        nt,
        z_damp.outputs["Result"],
        col_weather.outputs[2],
        (0.085, 0.115, 0.095, 1.0),
        loc=(100, 260),
    )

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.78
    ao.location = (-80, 500)

    col_ao = _mix_rgba(
        nt,
        ao.outputs["AO"],
        (0.055, 0.060, 0.075, 1.0),
        col_damp.outputs[2],
        loc=(270, 260),
    )
    nt.links.new(col_ao.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.80

    b_grain = nt.nodes.new("ShaderNodeBump")
    b_grain.location = (0, -220)
    b_grain.inputs["Strength"].default_value = 0.22
    b_grain.inputs["Distance"].default_value = 0.03
    nt.links.new(wn.outputs["Fac"], b_grain.inputs["Height"])

    b_mortar = nt.nodes.new("ShaderNodeBump")
    b_mortar.location = (220, -200)
    b_mortar.inputs["Strength"].default_value = 0.42
    b_mortar.inputs["Distance"].default_value = 0.045
    b_mortar.invert = True
    nt.links.new(brick.outputs["Fac"], b_mortar.inputs["Height"])
    nt.links.new(b_grain.outputs["Normal"], b_mortar.inputs["Normal"])
    nt.links.new(b_mortar.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _make_simple_pbr(
    name: str,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    scale: float = 8.0,
    rough_base: float = 0.50,
    rough_amp: float = 0.10,
    bump_strength: float = 0.08,
    bump_scale: float = 20.0,
    ao_dark: float = 0.25,
    metallic: float = 0.0,
    coat: float = 0.0,
    coat_rough: float = 0.1,
    sss: float = 0.0,
    sss_rad: tuple[float, float, float] = (0.4, 0.6, 0.2),
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    _add_noise_pbr(
        nt,
        bsdf,
        col_a,
        col_b,
        scale=scale,
        rough_base=rough_base,
        rough_amp=rough_amp,
        bump_strength=bump_strength,
        bump_scale=bump_scale,
        ao_dark=ao_dark,
        metallic=metallic,
    )
    if coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if sss > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Scale"].default_value = 0.08
        bsdf.inputs["Subsurface Radius"].default_value = sss_rad
    return mat


def _make_emissive_glass(
    name: str,
    base_col: tuple[float, float, float, float],
    emit_col: tuple[float, float, float, float],
    strength: float,
    noise_mod: bool = True,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = base_col
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    bsdf.inputs["Emission Color"].default_value = emit_col
    if noise_mod:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-600, -120)
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.location = (-360, -120)
        n.inputs["Scale"].default_value = 5.2
        n.inputs["Detail"].default_value = 4.0
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.location = (-100, -120)
        mr.inputs["From Min"].default_value = 0.24
        mr.inputs["From Max"].default_value = 0.78
        mr.inputs["To Min"].default_value = strength * 0.58
        mr.inputs["To Max"].default_value = strength * 1.24
        nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Emission Strength"])
    else:
        bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def _make_waterfall_silk() -> bpy.types.Material:
    """Sparkling translucent mountain cascade with vertical silver-aqua water ribbons
    and sunlit peach-ivory foam streaks."""
    mat = bpy.data.materials.new("Waterfall_Silk_Water")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1020, 0)

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-780, 120)
    mp.inputs["Scale"].default_value = (18.0, 18.0, 1.35)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    flow = nt.nodes.new("ShaderNodeTexNoise")
    flow.location = (-540, 120)
    flow.inputs["Scale"].default_value = 2.8
    flow.inputs["Detail"].default_value = 7.0
    flow.inputs["Distortion"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], flow.inputs["Vector"])

    foam_ramp = nt.nodes.new("ShaderNodeValToRGB")
    foam_ramp.location = (-280, 180)
    foam_ramp.color_ramp.elements[0].position = 0.42
    foam_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    foam_ramp.color_ramp.elements[1].position = 0.72
    foam_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(flow.outputs["Fac"], foam_ramp.inputs["Fac"])

    col_mix = _mix_rgba(
        nt,
        foam_ramp.outputs["Color"],
        (0.32, 0.68, 0.86, 1.0),
        (1.0, 0.94, 0.86, 1.0),
        loc=(0, 200),
    )

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, -40)
    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Transmission Weight"].default_value = 0.62
    bsdf.inputs["Coat Weight"].default_value = 0.95
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.88, 0.74, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.24

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -180)
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(flow.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (240, 240)

    op_map = nt.nodes.new("ShaderNodeMapRange")
    op_map.location = (0, 380)
    op_map.inputs["From Min"].default_value = 0.0
    op_map.inputs["From Max"].default_value = 1.0
    op_map.inputs["To Min"].default_value = 0.42
    op_map.inputs["To Max"].default_value = 0.86
    nt.links.new(foam_ramp.outputs["Color"], op_map.inputs["Value"])

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (520, 60)
    nt.links.new(op_map.outputs["Result"], mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (460, 320)
    shad = nt.nodes.new("ShaderNodeMixShader")
    shad.location = (740, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], shad.inputs["Fac"])
    nt.links.new(mix_s.outputs["Shader"], shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], shad.inputs[2])
    nt.links.new(shad.outputs["Shader"], out.inputs["Surface"])

    return mat


def _make_cloud_or_steam(
    name: str,
    top_col: tuple[float, float, float, float],
    bot_col: tuple[float, float, float, float],
    opacity_center: float,
    opacity_edge: float,
    emit_strength: float,
    emit_col: tuple[float, float, float, float],
    shadow_opacity: float,
) -> bpy.types.Material:
    """Luminous sunlit cumulus cloud / locomotive steam shader:
    golden-peach sunlit crowns, soft periwinkle-indigo shadow undersides,
    silky SSS, noise-feathered translucent Fresnel edges & gentle soft shadows."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 260)

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-780, 340)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    z_fac = nt.nodes.new("ShaderNodeMapRange")
    z_fac.clamp = True
    z_fac.location = (-520, 340)
    z_fac.inputs["From Min"].default_value = -0.45
    z_fac.inputs["From Max"].default_value = 0.68
    nt.links.new(sep_n.outputs["Z"], z_fac.inputs["Value"])

    wn = nt.nodes.new("ShaderNodeTexNoise")
    wn.location = (-780, 20)
    wn.inputs["Scale"].default_value = 3.2
    wn.inputs["Detail"].default_value = 8.0
    wn.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], wn.inputs["Vector"])

    col_grad = _mix_rgba(nt, z_fac.outputs["Result"], bot_col, top_col, loc=(-180, 300))

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 120)
    nt.links.new(col_grad.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.94
    bsdf.inputs["Subsurface Weight"].default_value = 0.85
    bsdf.inputs["Subsurface Scale"].default_value = 0.62
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.78, 0.56)
    bsdf.inputs["Emission Color"].default_value = emit_col

    emit_mul = nt.nodes.new("ShaderNodeMath")
    emit_mul.operation = "MULTIPLY"
    emit_mul.location = (-80, 80)
    emit_mul.inputs[1].default_value = emit_strength
    nt.links.new(z_fac.outputs["Result"], emit_mul.inputs[0])
    nt.links.new(emit_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -140)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.08
    nt.links.new(wn.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Noise-modulated Fresnel feathered opacity so steam & clouds look genuinely wispy and airy!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-560, -280)
    lw.inputs["Blend"].default_value = 0.48

    edge_op = nt.nodes.new("ShaderNodeMapRange")
    edge_op.clamp = True
    edge_op.location = (-300, -280)
    edge_op.inputs["From Min"].default_value = 0.0
    edge_op.inputs["From Max"].default_value = 0.88
    edge_op.inputs["To Min"].default_value = opacity_center
    edge_op.inputs["To Max"].default_value = opacity_edge
    nt.links.new(lw.outputs["Facing"], edge_op.inputs["Value"])

    # Slight wispy noise modulation on outer rim
    n_mod = nt.nodes.new("ShaderNodeMapRange")
    n_mod.clamp = True
    n_mod.location = (-300, -480)
    n_mod.inputs["From Min"].default_value = 0.25
    n_mod.inputs["From Max"].default_value = 0.80
    n_mod.inputs["To Min"].default_value = 0.72
    n_mod.inputs["To Max"].default_value = 1.05
    nt.links.new(wn.outputs["Fac"], n_mod.inputs["Value"])

    op_final = nt.nodes.new("ShaderNodeMath")
    op_final.operation = "MULTIPLY"
    op_final.use_clamp = True
    op_final.location = (-20, -320)
    nt.links.new(edge_op.outputs["Result"], op_final.inputs[0])
    nt.links.new(n_mod.outputs["Result"], op_final.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (220, -220)

    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    mix_vis.location = (520, 60)
    nt.links.new(op_final.outputs["Value"], mix_vis.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_vis.inputs[2])

    shad_transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    shad_transp.location = (500, -220)
    shad_val = max(0.05, min(0.95, 1.0 - shadow_opacity))
    shad_transp.inputs["Color"].default_value = (shad_val, shad_val, shad_val, 1.0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (480, 320)
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    mix_shad.location = (780, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(shad_transp.outputs["BSDF"], mix_shad.inputs[2])
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])

    return mat


def _make_plaque_mat(
    name: str,
    filename: str,
    roughness: float = 0.34,
    metallic: float = 0.08,
    emit_boost: float = 0.12,
    coat: float = 0.25,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    tex = _load_image_tex(nt, filename, loc=(-360, 160))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.14
    if emit_boost > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_boost
    return mat


def build_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}

    mats["cliff_rock"] = _make_granite_cliff(wet=False)
    mats["cliff_wet_rock"] = _make_granite_cliff(wet=True)
    mats["moss_turf"] = _make_simple_pbr(
        "Alpine_Moss_Turf",
        (0.068, 0.165, 0.052, 1.0),
        (0.155, 0.285, 0.085, 1.0),
        scale=10.0,
        rough_base=0.86,
        bump_strength=0.26,
        bump_scale=38.0,
        sss=0.22,
        sss_rad=(0.45, 0.85, 0.18),
    )
    mats["viaduct_stone"] = _make_viaduct_ashlar()
    mats["voussoir_stone"] = _make_simple_pbr(
        "Viaduct_Voussoir_Stone",
        (0.45, 0.39, 0.32, 1.0),
        (0.60, 0.53, 0.44, 1.0),
        scale=6.0,
        rough_base=0.74,
        bump_strength=0.22,
        bump_scale=24.0,
        ao_dark=0.38,
    )
    mats["dark_coping"] = _make_simple_pbr(
        "Viaduct_Dark_Coping",
        (0.14, 0.145, 0.16, 1.0),
        (0.24, 0.23, 0.22, 1.0),
        scale=7.0,
        rough_base=0.70,
        bump_strength=0.18,
        ao_dark=0.34,
    )
    mats["tunnel_interior"] = _make_simple_pbr(
        "Tunnel_Dark_Interior",
        (0.008, 0.009, 0.012, 1.0),
        (0.024, 0.022, 0.022, 1.0),
        scale=6.0,
        rough_base=0.96,
        bump_strength=0.20,
        ao_dark=0.50,
    )

    mats["ballast"] = _make_simple_pbr(
        "Track_Ballast_Gravel",
        (0.16, 0.145, 0.135, 1.0),
        (0.30, 0.28, 0.25, 1.0),
        scale=34.0,
        rough_base=0.92,
        bump_strength=0.40,
        bump_scale=68.0,
    )
    mats["sleeper_wood"] = _make_simple_pbr(
        "Track_Timber_Sleeper",
        (0.08, 0.052, 0.032, 1.0),
        (0.15, 0.10, 0.065, 1.0),
        scale=14.0,
        rough_base=0.82,
        bump_strength=0.24,
        bump_scale=38.0,
    )
    mats["steel_rail"] = _make_simple_pbr(
        "Steel_Rail_Gleam",
        (0.58, 0.60, 0.64, 1.0),
        (0.78, 0.80, 0.84, 1.0),
        scale=18.0,
        rough_base=0.20,
        rough_amp=0.05,
        bump_strength=0.03,
        metallic=0.96,
    )
    mats["wrought_iron"] = _make_simple_pbr(
        "Wrought_Iron_Dark",
        (0.042, 0.045, 0.052, 1.0),
        (0.092, 0.098, 0.108, 1.0),
        scale=14.0,
        rough_base=0.42,
        bump_strength=0.06,
        metallic=0.86,
    )
    mats["porcelain_white"] = _make_simple_pbr(
        "Porcelain_Insulator",
        (0.86, 0.88, 0.90, 1.0),
        (0.95, 0.96, 0.97, 1.0),
        scale=12.0,
        rough_base=0.12,
        bump_strength=0.0,
        coat=0.8,
    )
    mats["copper_wire"] = _make_simple_pbr(
        "Copper_Wire_Patina",
        (0.68, 0.34, 0.18, 1.0),
        (0.88, 0.50, 0.28, 1.0),
        scale=16.0,
        rough_base=0.24,
        bump_strength=0.02,
        metallic=0.95,
    )

    mats["loco_black"] = _make_simple_pbr(
        "Loco_Boiler_Black",
        (0.022, 0.024, 0.030, 1.0),
        (0.060, 0.064, 0.074, 1.0),
        scale=12.0,
        rough_base=0.26,
        rough_amp=0.07,
        bump_strength=0.03,
        metallic=0.76,
        coat=0.45,
        coat_rough=0.15,
    )
    mats["loco_crimson"] = _make_simple_pbr(
        "Loco_Crimson_Lacquer",
        (0.46, 0.042, 0.036, 1.0),
        (0.66, 0.075, 0.058, 1.0),
        scale=10.0,
        rough_base=0.26,
        rough_amp=0.06,
        bump_strength=0.02,
        metallic=0.12,
        coat=0.60,
        coat_rough=0.10,
    )
    mats["loco_brass"] = _make_simple_pbr(
        "Loco_Brass_Polish",
        (0.78, 0.56, 0.18, 1.0),
        (0.96, 0.76, 0.32, 1.0),
        scale=14.0,
        rough_base=0.16,
        rough_amp=0.04,
        bump_strength=0.02,
        metallic=0.97,
    )
    mats["loco_steel"] = _make_simple_pbr(
        "Loco_Polished_Steel",
        (0.64, 0.66, 0.70, 1.0),
        (0.86, 0.88, 0.90, 1.0),
        scale=16.0,
        rough_base=0.16,
        rough_amp=0.04,
        bump_strength=0.02,
        metallic=0.97,
    )
    mats["loco_coal"] = _make_simple_pbr(
        "Loco_Coal_Anthracite",
        (0.012, 0.012, 0.015, 1.0),
        (0.042, 0.042, 0.048, 1.0),
        scale=26.0,
        rough_base=0.34,
        bump_strength=0.32,
        bump_scale=46.0,
        coat=0.45,
    )
    mats["coach_green"] = _make_simple_pbr(
        "Coach_Forest_Green",
        (0.038, 0.158, 0.090, 1.0),
        (0.072, 0.240, 0.138, 1.0),
        scale=11.0,
        rough_base=0.28,
        rough_amp=0.07,
        bump_strength=0.05,
        coat=0.55,
        coat_rough=0.11,
    )
    mats["coach_cream"] = _make_simple_pbr(
        "Coach_Cream_Timber",
        (0.76, 0.67, 0.50, 1.0),
        (0.88, 0.80, 0.64, 1.0),
        scale=12.0,
        rough_base=0.42,
        bump_strength=0.06,
        coat=0.22,
    )
    mats["coach_roof"] = _make_simple_pbr(
        "Coach_Roof_Charcoal",
        (0.068, 0.072, 0.082, 1.0),
        (0.125, 0.132, 0.145, 1.0),
        scale=10.0,
        rough_base=0.72,
        bump_strength=0.10,
    )

    # Rich 2500K honey-amber tungsten windows (rich warm orange-gold glow, NEVER blown out to white!)
    mats["window_warm"] = _make_emissive_glass(
        "Warm_Window_Glow",
        (0.95, 0.52, 0.14, 1.0),
        (1.0, 0.44, 0.09, 1.0),
        strength=4.6,
        noise_mod=True,
    )
    mats["firebox_glow"] = _make_emissive_glass(
        "Firebox_Ember_Glow",
        (1.0, 0.30, 0.04, 1.0),
        (1.0, 0.24, 0.03, 1.0),
        strength=12.0,
        noise_mod=True,
    )
    mats["headlamp_glow"] = _make_emissive_glass(
        "Headlamp_Warm_Glow",
        (1.0, 0.80, 0.36, 1.0),
        (1.0, 0.68, 0.22, 1.0),
        strength=14.0,
        noise_mod=False,
    )
    mats["lamp_warm"] = _make_emissive_glass(
        "Lantern_Warm_Glow",
        (1.0, 0.64, 0.20, 1.0),
        (1.0, 0.50, 0.12, 1.0),
        strength=8.5,
        noise_mod=False,
    )
    mats["sem_white"] = _make_simple_pbr(
        "Semaphore_White_Paint",
        (0.84, 0.82, 0.78, 1.0),
        (0.94, 0.93, 0.90, 1.0),
        scale=10.0,
        rough_base=0.38,
        bump_strength=0.04,
    )
    mats["sem_green"] = _make_emissive_glass(
        "Semaphore_Green_Glow",
        (0.08, 0.95, 0.42, 1.0),
        (0.06, 1.0, 0.44, 1.0),
        strength=12.0,
        noise_mod=False,
    )
    mats["sem_amber"] = _make_emissive_glass(
        "Semaphore_Amber_Glow",
        (1.0, 0.62, 0.10, 1.0),
        (1.0, 0.54, 0.06, 1.0),
        strength=9.0,
        noise_mod=False,
    )

    mats["cabin_stone"] = _make_simple_pbr(
        "Cabin_Stone_Wall",
        (0.30, 0.27, 0.23, 1.0),
        (0.46, 0.41, 0.35, 1.0),
        scale=7.0,
        rough_base=0.82,
        bump_strength=0.26,
        ao_dark=0.38,
    )
    mats["cabin_timber"] = _make_simple_pbr(
        "Cabin_Timber_Beam",
        (0.13, 0.075, 0.038, 1.0),
        (0.24, 0.145, 0.075, 1.0),
        scale=12.0,
        rough_base=0.64,
        bump_strength=0.20,
        bump_scale=30.0,
        ao_dark=0.34,
    )
    mats["cabin_plaster"] = _make_simple_pbr(
        "Cabin_Plaster_Cream",
        (0.74, 0.65, 0.52, 1.0),
        (0.86, 0.78, 0.65, 1.0),
        scale=7.5,
        rough_base=0.78,
        bump_strength=0.12,
        ao_dark=0.28,
    )
    mats["cabin_slate"] = _make_simple_pbr(
        "Cabin_Slate_Roof",
        (0.078, 0.100, 0.135, 1.0),
        (0.15, 0.18, 0.22, 1.0),
        scale=13.0,
        rough_base=0.48,
        bump_strength=0.24,
        bump_scale=32.0,
        ao_dark=0.36,
    )

    mats["pine_bark"] = _make_simple_pbr(
        "Pine_Bark_Gnarled",
        (0.10, 0.065, 0.040, 1.0),
        (0.20, 0.135, 0.088, 1.0),
        scale=16.0,
        rough_base=0.88,
        bump_strength=0.32,
        bump_scale=34.0,
    )
    mats["pine_needles"] = _make_simple_pbr(
        "Pine_Needles_Alpine",
        (0.028, 0.112, 0.055, 1.0),
        (0.088, 0.225, 0.095, 1.0),
        scale=20.0,
        rough_base=0.70,
        bump_strength=0.28,
        bump_scale=48.0,
        sss=0.38,
        sss_rad=(0.55, 0.85, 0.22),
    )
    mats["eagle_plumage"] = _make_simple_pbr(
        "Eagle_Plumage",
        (0.048, 0.032, 0.022, 1.0),
        (0.15, 0.098, 0.058, 1.0),
        scale=14.0,
        rough_base=0.66,
        bump_strength=0.10,
    )

    mats["waterfall_water"] = _make_waterfall_silk()
    mats["waterfall_foam"] = _make_cloud_or_steam(
        "Waterfall_Foam_Mist",
        top_col=(1.0, 0.94, 0.86, 1.0),
        bot_col=(0.66, 0.78, 0.92, 1.0),
        opacity_center=0.82,
        opacity_edge=0.18,
        emit_strength=0.30,
        emit_col=(1.0, 0.88, 0.72, 1.0),
        shadow_opacity=0.12,
    )
    mats["steam_plume"] = _make_cloud_or_steam(
        "Steam_Plume_Billow",
        top_col=(1.0, 0.94, 0.86, 1.0),
        bot_col=(0.58, 0.64, 0.80, 1.0),
        opacity_center=0.86,
        opacity_edge=0.16,
        emit_strength=0.36,
        emit_col=(1.0, 0.80, 0.56, 1.0),
        shadow_opacity=0.16,
    )
    mats["cloud_sea"] = _make_cloud_or_steam(
        "Cloud_Sea_Cumulus",
        top_col=(1.0, 0.87, 0.72, 1.0),
        bot_col=(0.38, 0.44, 0.68, 1.0),
        opacity_center=0.90,
        opacity_edge=0.20,
        emit_strength=0.38,
        emit_col=(1.0, 0.72, 0.46, 1.0),
        shadow_opacity=0.18,
    )

    mats["plaque_viaduct"] = _make_plaque_mat(
        "Plaque_Viaduct_03",
        "plaque_viaduct_03.png",
        roughness=0.26,
        metallic=0.12,
        emit_boost=0.22,
        coat=0.38,
    )
    mats["plaque_tunnel"] = _make_plaque_mat(
        "Plaque_Tunnel_No3",
        "plaque_tunnel_no3.png",
        roughness=0.68,
        metallic=0.0,
        emit_boost=0.14,
        coat=0.05,
    )
    mats["plaque_loco"] = _make_plaque_mat(
        "Plaque_Loco_No03",
        "plaque_loco_no03.png",
        roughness=0.22,
        metallic=0.35,
        emit_boost=0.15,
        coat=0.65,
    )

    return mats
