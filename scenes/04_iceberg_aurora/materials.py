"""Procedural & image-based Cycles 5.2 materials for Diorama #15 (Round 2 Refined):
Upside-Down 1:2 Inverted Glacial Iceberg & Aurora Station ("极光浮冰科考站与冰下蓝鲸冰川").

Round 2 Material Refinements:
- Deepened jewel translucent sapphire-turquoise underwater glacier shading (eliminates chalky white washout!)
  with crisp faceted specular highlights, subsurface depth, subtle internal caustics & glowing Ice Arch vault.
- Rich glossy dark-sapphire meltwater cove pool & delicate thin turquoise shoreline meniscus collar.
- Deeper burnt international-orange dome fabric & rich honey-amber tungsten glow (zero AgX white clipping!).
- Deeper mottled Arctic slate-blue whale skin with crisp silver-pale ventral throat pleats & gentle caustics.
- Softer translucent pearlescent bubbles & slightly more luminous emerald-aqua-amethyst aurora ribbons!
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
    scale: float = 8.0,
    detail: float = 6.0,
    rough_base: float = 0.45,
    rough_amp: float = 0.10,
    bump_strength: float = 0.08,
    bump_scale: float = 22.0,
    ao_dark: float = 0.24,
) -> None:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-820, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, 180)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-300, 200)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[1].position = 0.78
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    mix_col = _mix_rgba(nt, ramp.outputs["Color"], col_a, col_b, loc=(-20, 200))

    if ao_dark > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.45
        ao.location = (-280, 420)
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
        bnoise.location = (-560, -240)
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
    tex.location = loc
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (loc[0] - 240, loc[1])
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    return tex


def _build_caustic_factor(nt, loc_x: int = -760, loc_y: int = -480, scale1: float = 1.65, scale2: float = 3.1):
    """Build shimmering underwater Voronoi caustic pattern."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (loc_x - 360, loc_y)

    distort = nt.nodes.new("ShaderNodeTexNoise")
    distort.location = (loc_x - 160, loc_y + 80)
    distort.inputs["Scale"].default_value = 1.15
    distort.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Position"], distort.inputs["Vector"])

    vmix = nt.nodes.new("ShaderNodeMix")
    vmix.data_type = "VECTOR"
    vmix.location = (loc_x + 40, loc_y + 80)
    vmix.inputs[0].default_value = 0.36
    nt.links.new(geom.outputs["Position"], vmix.inputs[4])
    nt.links.new(distort.outputs["Color"], vmix.inputs[5])

    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.feature = "DISTANCE_TO_EDGE"
    vor1.location = (loc_x + 240, loc_y + 120)
    vor1.inputs["Scale"].default_value = scale1
    nt.links.new(vmix.outputs[1], vor1.inputs["Vector"])

    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.feature = "DISTANCE_TO_EDGE"
    vor2.location = (loc_x + 240, loc_y - 60)
    vor2.inputs["Scale"].default_value = scale2
    nt.links.new(vmix.outputs[1], vor2.inputs["Vector"])

    cr1 = nt.nodes.new("ShaderNodeValToRGB")
    cr1.location = (loc_x + 460, loc_y + 120)
    cr1.color_ramp.elements[0].position = 0.0
    cr1.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr1.color_ramp.elements[1].position = 0.048
    cr1.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor1.outputs["Distance"], cr1.inputs["Fac"])

    cr2 = nt.nodes.new("ShaderNodeValToRGB")
    cr2.location = (loc_x + 460, loc_y - 60)
    cr2.color_ramp.elements[0].position = 0.0
    cr2.color_ramp.elements[0].color = (0.50, 0.50, 0.50, 1.0)
    cr2.color_ramp.elements[1].position = 0.042
    cr2.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor2.outputs["Distance"], cr2.inputs["Fac"])

    add_c = nt.nodes.new("ShaderNodeMath")
    add_c.operation = "ADD"
    add_c.use_clamp = True
    add_c.location = (loc_x + 700, loc_y + 40)
    nt.links.new(cr1.outputs["Color"], add_c.inputs[0])
    nt.links.new(cr2.outputs["Color"], add_c.inputs[1])
    return add_c.outputs["Value"]


def _make_snow_arctic() -> bpy.types.Material:
    """Sparkling wind-carved Arctic snow that catches both warm golden camp pools & cool polar moonlight."""
    mat, nt, bsdf, _ = _new_mat("Snow_Arctic")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    drift = nt.nodes.new("ShaderNodeTexNoise")
    drift.location = (-600, 240)
    drift.inputs["Scale"].default_value = 2.6
    drift.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], drift.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.72
    ao.location = (-560, 440)

    col_base = _mix_rgba(
        nt,
        drift.outputs["Fac"],
        (0.68, 0.82, 0.94, 1.0),
        (0.92, 0.96, 1.00, 1.0),
        loc=(-260, 240),
    )
    col_ao = _mix_rgba(
        nt,
        ao.outputs["AO"],
        (0.32, 0.54, 0.78, 1.0),
        col_base.outputs[2],
        loc=(40, 260),
    )
    nt.links.new(col_ao.outputs[2], bsdf.inputs["Base Color"])

    sparkle = nt.nodes.new("ShaderNodeTexVoronoi")
    sparkle.location = (-600, -40)
    sparkle.inputs["Scale"].default_value = 210.0
    nt.links.new(tc.outputs["Object"], sparkle.inputs["Vector"])

    sp_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sp_ramp.location = (-300, -40)
    sp_ramp.color_ramp.elements[0].position = 0.0
    sp_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    sp_ramp.color_ramp.elements[1].position = 0.14
    sp_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sparkle.outputs["Distance"], sp_ramp.inputs["Fac"])

    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["Subsurface Weight"].default_value = 0.36
    bsdf.inputs["Subsurface Scale"].default_value = 0.22
    bsdf.inputs["Subsurface Radius"].default_value = (0.30, 0.68, 1.0)
    nt.links.new(sp_ramp.outputs["Color"], bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.05

    b1 = nt.nodes.new("ShaderNodeTexNoise")
    b1.location = (-600, -280)
    b1.inputs["Scale"].default_value = 5.8
    b1.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], b1.inputs["Vector"])

    b2 = nt.nodes.new("ShaderNodeTexNoise")
    b2.location = (-600, -460)
    b2.inputs["Scale"].default_value = 52.0
    b2.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], b2.inputs["Vector"])

    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.location = (-80, -340)
    bump1.inputs["Strength"].default_value = 0.11
    bump1.inputs["Distance"].default_value = 0.04
    nt.links.new(b2.outputs["Fac"], bump1.inputs["Height"])

    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.location = (160, -280)
    bump2.inputs["Strength"].default_value = 0.18
    bump2.inputs["Distance"].default_value = 0.08
    nt.links.new(b1.outputs["Fac"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    nt.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _make_ice_shelf_cliff() -> bpy.types.Material:
    """Exposed fractured above-water glacial blue ice cliffs & drifting brash ice."""
    mat, nt, bsdf, _ = _new_mat("Ice_Shelf_Cliff")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 260)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.location = (-600, 120)
    vor.inputs["Scale"].default_value = 3.6
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.location = (-320, 220)
    col_ramp.color_ramp.elements[0].position = 0.03
    col_ramp.color_ramp.elements[0].color = (0.48, 0.88, 0.98, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.42
    col_ramp.color_ramp.elements[1].color = (0.075, 0.44, 0.76, 1.0)
    nt.links.new(vor.outputs["Distance"], col_ramp.inputs["Fac"])

    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["IOR"].default_value = 1.309
    bsdf.inputs["Transmission Weight"].default_value = 0.45
    bsdf.inputs["Subsurface Weight"].default_value = 0.44
    bsdf.inputs["Subsurface Scale"].default_value = 0.40
    bsdf.inputs["Subsurface Radius"].default_value = (0.14, 0.68, 1.0)
    bsdf.inputs["Coat Weight"].default_value = 0.80
    bsdf.inputs["Coat Roughness"].default_value = 0.04

    bsdf.inputs["Emission Color"].default_value = (0.12, 0.68, 0.92, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.07

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (120, -180)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _make_glacier_underwater_ice(cavern_boost: bool = False) -> bpy.types.Material:
    """Refined jewel-like translucent turquoise-to-sapphire inverted underwater glacier ice!

    Deep rich color saturation + high facet contrast + subsurface glow + crisp ridge glints +
    dancing turquoise caustics (ZERO washed-out milky white!).
    """
    name = "Glacier_Cavern_Ice" if cavern_boost else "Glacier_Underwater_Ice"
    mat, nt, bsdf, _ = _new_mat(name)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 260)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-920, 380)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Normalize Z from [-7.8, 0.0] -> [0.0, 1.0]
    z_norm = nt.nodes.new("ShaderNodeMapRange")
    z_norm.clamp = True
    z_norm.location = (-700, 380)
    z_norm.inputs["From Min"].default_value = -7.8
    z_norm.inputs["From Max"].default_value = 0.0
    z_norm.inputs["To Min"].default_value = 0.0
    z_norm.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], z_norm.inputs["Value"])

    # Rich jewel depth color ramp: deep abyssal sapphire -> cobalt-cerulean -> turquoise -> glacial aqua
    depth_ramp = nt.nodes.new("ShaderNodeValToRGB")
    depth_ramp.location = (-440, 380)
    depth_ramp.color_ramp.elements[0].position = 0.0
    depth_ramp.color_ramp.elements[0].color = (0.008, 0.068, 0.26, 1.0)   # deep midnight sapphire keel
    depth_ramp.color_ramp.elements[1].position = 0.98
    depth_ramp.color_ramp.elements[1].color = (0.16, 0.78, 0.94, 1.0)     # luminous aqua near waterline
    e1 = depth_ramp.color_ramp.elements.new(0.36)
    e1.color = (0.018, 0.19, 0.54, 1.0)                                   # jewel cobalt mid-lower
    e2 = depth_ramp.color_ramp.elements.new(0.70)
    e2.color = (0.042, 0.48, 0.78, 1.0)                                   # rich translucent glacier turquoise
    nt.links.new(z_norm.outputs["Result"], depth_ramp.inputs["Fac"])

    # Crisp AO crevice deepening between intersecting glacial spires so facets pop in 3D!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 1.65
    ao.location = (-440, 580)

    col_ao = _mix_rgba(
        nt,
        ao.outputs["AO"],
        (0.004, 0.042, 0.16, 1.0),
        depth_ramp.outputs["Color"],
        loc=(-180, 440),
    )

    # Crisp chiseled facet ridge highlight via Pointiness + Grazing Fresnel
    pt_ramp = nt.nodes.new("ShaderNodeValToRGB")
    pt_ramp.location = (-700, 140)
    pt_ramp.color_ramp.elements[0].position = 0.505
    pt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pt_ramp.color_ramp.elements[1].position = 0.575
    pt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(geom.outputs["Pointiness"], pt_ramp.inputs["Fac"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-700, -40)
    lw.inputs["Blend"].default_value = 0.26

    edge_max = nt.nodes.new("ShaderNodeMath")
    edge_max.operation = "MAXIMUM"
    edge_max.use_clamp = True
    edge_max.location = (-440, 80)
    nt.links.new(pt_ramp.outputs["Color"], edge_max.inputs[0])
    nt.links.new(lw.outputs["Facing"], edge_max.inputs[1])

    # Blend sharp crystal ridges toward vibrant frosted cyan-aqua
    base_col = _mix_rgba(
        nt,
        edge_max.outputs["Value"],
        col_ao.outputs[2],
        (0.32, 0.90, 1.00, 1.0),
        loc=(40, 320),
    )
    nt.links.new(base_col.outputs[2], bsdf.inputs["Base Color"])

    # Glassy crystalline roughness variation & micro-fracture cleavage bump
    frac = nt.nodes.new("ShaderNodeTexVoronoi")
    frac.feature = "DISTANCE_TO_EDGE"
    frac.location = (-720, -240)
    frac.inputs["Scale"].default_value = 2.1
    nt.links.new(geom.outputs["Position"], frac.inputs["Vector"])

    fnoise = nt.nodes.new("ShaderNodeTexNoise")
    fnoise.location = (-720, -420)
    fnoise.inputs["Scale"].default_value = 6.5
    fnoise.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], fnoise.inputs["Vector"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (-160, -140)
    r_map.inputs["From Min"].default_value = 0.0
    r_map.inputs["From Max"].default_value = 1.0
    r_map.inputs["To Min"].default_value = 0.05
    r_map.inputs["To Max"].default_value = 0.16
    nt.links.new(fnoise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["IOR"].default_value = 1.309
    bsdf.inputs["Transmission Weight"].default_value = 0.56
    bsdf.inputs["Subsurface Weight"].default_value = 0.46
    bsdf.inputs["Subsurface Scale"].default_value = 0.65
    bsdf.inputs["Subsurface Radius"].default_value = (0.08, 0.64, 1.0)
    bsdf.inputs["Coat Weight"].default_value = 0.90
    bsdf.inputs["Coat Roughness"].default_value = 0.03

    # Controlled jewel-like internal refraction glow + dancing turquoise caustics (NEVER blows out to white!)
    caustics = _build_caustic_factor(nt, loc_x=-700, loc_y=-760, scale1=1.45, scale2=2.85)

    glow_depth = nt.nodes.new("ShaderNodeMapRange")
    glow_depth.clamp = True
    glow_depth.location = (-160, 40)
    glow_depth.inputs["From Min"].default_value = 0.0
    glow_depth.inputs["From Max"].default_value = 1.0
    glow_depth.inputs["To Min"].default_value = 0.035 if not cavern_boost else 0.16
    glow_depth.inputs["To Max"].default_value = 0.14 if not cavern_boost else 0.42
    nt.links.new(z_norm.outputs["Result"], glow_depth.inputs["Value"])

    edge_glow = nt.nodes.new("ShaderNodeMath")
    edge_glow.operation = "MULTIPLY"
    edge_glow.location = (-160, -280)
    edge_glow.inputs[1].default_value = 0.16 if not cavern_boost else 0.26
    nt.links.new(edge_max.outputs["Value"], edge_glow.inputs[0])

    caust_mul = nt.nodes.new("ShaderNodeMath")
    caust_mul.operation = "MULTIPLY"
    caust_mul.location = (60, -560)
    caust_mul.inputs[1].default_value = 0.24
    nt.links.new(caustics, caust_mul.inputs[0])

    sum1 = nt.nodes.new("ShaderNodeMath")
    sum1.operation = "ADD"
    sum1.location = (120, -120)
    nt.links.new(glow_depth.outputs["Result"], sum1.inputs[0])
    nt.links.new(edge_glow.outputs["Value"], sum1.inputs[1])

    sum2 = nt.nodes.new("ShaderNodeMath")
    sum2.operation = "ADD"
    sum2.location = (260, -220)
    nt.links.new(sum1.outputs["Value"], sum2.inputs[0])
    nt.links.new(caust_mul.outputs["Value"], sum2.inputs[1])

    emit_col = _mix_rgba(
        nt,
        z_norm.outputs["Result"],
        (0.02, 0.24, 0.78, 1.0),
        (0.08, 0.78, 0.96, 1.0),
        loc=(140, 100),
    )
    nt.links.new(emit_col.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(sum2.outputs["Value"], bsdf.inputs["Emission Strength"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (180, -380)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(frac.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _make_glacier_vein_glow() -> bpy.types.Material:
    """Delicate trapped luminous turquoise-aqua ice-bubble veins inside the glacier."""
    mat = bpy.data.materials.new("Glacier_Vein_Glow")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (60, 260)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (60, 80)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (60, -100)
    emit.inputs["Color"].default_value = (0.18, 0.94, 1.00, 1.0)
    emit.inputs["Strength"].default_value = 2.0

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (280, -20)
    mix_s.inputs["Fac"].default_value = 0.56
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix_s.inputs[2])

    shad_mix = nt.nodes.new("ShaderNodeMixShader")
    shad_mix.location = (420, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], shad_mix.inputs["Fac"])
    nt.links.new(mix_s.outputs["Shader"], shad_mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], shad_mix.inputs[2])
    nt.links.new(shad_mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_water_meniscus_rim() -> bpy.types.Material:
    """Delicate glossy dark-sapphire waterline collar with thin crisp turquoise shoreline meniscus
    and softly feathered outer rim (ZERO chalky cyan halo!).
    """
    mat = bpy.data.materials.new("Water_Meniscus_Rim")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-980, 120)
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_uv.location = (-740, 260)
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    w_noise1 = nt.nodes.new("ShaderNodeTexNoise")
    w_noise1.location = (-740, -140)
    w_noise1.inputs["Scale"].default_value = 7.2
    w_noise1.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], w_noise1.inputs["Vector"])

    w_wave = nt.nodes.new("ShaderNodeTexWave")
    w_wave.wave_type = "RINGS"
    w_wave.rings_direction = "Z"
    w_wave.location = (-740, -340)
    w_wave.inputs["Scale"].default_value = 6.2
    w_wave.inputs["Distortion"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], w_wave.inputs["Vector"])

    w_mix = nt.nodes.new("ShaderNodeMath")
    w_mix.operation = "ADD"
    w_mix.location = (-460, -220)
    nt.links.new(w_noise1.outputs["Fac"], w_mix.inputs[0])
    nt.links.new(w_wave.outputs["Fac"], w_mix.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -220)
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.022
    nt.links.new(w_mix.outputs["Value"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, -80)

    # Thin luminous shoreline meniscus (V < 0.08) -> mirror-glossy deep dark-sapphire cove & sea -> feathered cyan lip
    c_ramp = nt.nodes.new("ShaderNodeValToRGB")
    c_ramp.location = (-260, 180)
    c_ramp.color_ramp.elements[0].position = 0.0
    c_ramp.color_ramp.elements[0].color = (0.34, 0.92, 1.00, 1.0)
    c_ramp.color_ramp.elements[1].position = 1.0
    c_ramp.color_ramp.elements[1].color = (0.015, 0.24, 0.52, 1.0)
    cm1 = c_ramp.color_ramp.elements.new(0.08)
    cm1.color = (0.004, 0.028, 0.095, 1.0)
    cm2 = c_ramp.color_ramp.elements.new(0.76)
    cm2.color = (0.006, 0.048, 0.145, 1.0)
    nt.links.new(sep_uv.outputs["Y"], c_ramp.inputs["Fac"])
    nt.links.new(c_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.95
    bsdf.inputs["Coat Weight"].default_value = 0.95
    bsdf.inputs["Coat Roughness"].default_value = 0.018
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Delicate crisp turquoise waterline gleam ONLY right at contact edge (V < 0.075)
    m_ramp = nt.nodes.new("ShaderNodeValToRGB")
    m_ramp.location = (-260, -20)
    m_ramp.color_ramp.elements[0].position = 0.0
    m_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    m_ramp.color_ramp.elements[1].position = 1.0
    m_ramp.color_ramp.elements[1].color = (0.24, 0.24, 0.24, 1.0)
    mm1 = m_ramp.color_ramp.elements.new(0.075)
    mm1.color = (0.02, 0.02, 0.02, 1.0)
    mm2 = m_ramp.color_ramp.elements.new(0.86)
    mm2.color = (0.06, 0.06, 0.06, 1.0)
    nt.links.new(sep_uv.outputs["Y"], m_ramp.inputs["Fac"])

    bsdf.inputs["Emission Color"].default_value = (0.14, 0.86, 1.00, 1.0)
    emit_mul = nt.nodes.new("ShaderNodeMath")
    emit_mul.operation = "MULTIPLY"
    emit_mul.location = (-20, -20)
    emit_mul.inputs[1].default_value = 0.48
    nt.links.new(m_ramp.outputs["Color"], emit_mul.inputs[0])
    nt.links.new(emit_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    a_ramp = nt.nodes.new("ShaderNodeValToRGB")
    a_ramp.location = (-260, 400)
    a_ramp.color_ramp.elements[0].position = 0.0
    a_ramp.color_ramp.elements[0].color = (0.94, 0.94, 0.94, 1.0)
    a_ramp.color_ramp.elements[1].position = 0.98
    a_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    am1 = a_ramp.color_ramp.elements.new(0.76)
    am1.color = (0.91, 0.91, 0.91, 1.0)
    nt.links.new(sep_uv.outputs["Y"], a_ramp.inputs["Fac"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (220, 220)

    mix_alpha = nt.nodes.new("ShaderNodeMixShader")
    mix_alpha.location = (540, 80)
    nt.links.new(a_ramp.outputs["Color"], mix_alpha.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_alpha.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_alpha.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (440, 340)
    shad_mix = nt.nodes.new("ShaderNodeMixShader")
    shad_mix.location = (760, 80)
    nt.links.new(lp.outputs["Is Shadow Ray"], shad_mix.inputs["Fac"])
    nt.links.new(mix_alpha.outputs["Shader"], shad_mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], shad_mix.inputs[2])
    nt.links.new(shad_mix.outputs["Shader"], out.inputs["Surface"])

    return mat


def _make_cove_water_pool() -> bpy.types.Material:
    """Mirror-glossy deep dark-sapphire glacial meltwater cove reflecting warm camp & aurora!"""
    mat = bpy.data.materials.new("Meltwater_Cove_Pool")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (780, 0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-720, -100)

    wn = nt.nodes.new("ShaderNodeTexNoise")
    wn.location = (-460, -140)
    wn.inputs["Scale"].default_value = 9.5
    wn.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], wn.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -160)
    bump.inputs["Strength"].default_value = 0.065
    bump.inputs["Distance"].default_value = 0.018
    nt.links.new(wn.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, -40)
    bsdf.inputs["Base Color"].default_value = (0.004, 0.026, 0.088, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.95
    bsdf.inputs["Coat Weight"].default_value = 0.95
    bsdf.inputs["Coat Roughness"].default_value = 0.018
    bsdf.inputs["Emission Color"].default_value = (0.02, 0.22, 0.44, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.03
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (120, 200)

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (380, 40)
    mix_s.inputs["Fac"].default_value = 0.92
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (360, 260)
    shad = nt.nodes.new("ShaderNodeMixShader")
    shad.location = (580, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], shad.inputs["Fac"])
    nt.links.new(mix_s.outputs["Shader"], shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], shad.inputs[2])
    nt.links.new(shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_aurora_curtain_silk() -> bpy.types.Material:
    """Silky, ethereal Aurora Borealis shader (emerald lower edge -> aqua-cyan -> luminous amethyst-violet)."""
    mat = bpy.data.materials.new("Aurora_Curtain_Silk")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1260, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1040, 120)
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    v_env = nt.nodes.new("ShaderNodeValToRGB")
    v_env.color_ramp.interpolation = "B_SPLINE"
    v_env.location = (-740, 320)
    v_env.color_ramp.elements[0].position = 0.0
    v_env.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    v_env.color_ramp.elements[1].position = 0.98
    v_env.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    ve1 = v_env.color_ramp.elements.new(0.13)
    ve1.color = (1.0, 1.0, 1.0, 1.0)
    ve2 = v_env.color_ramp.elements.new(0.34)
    ve2.color = (0.78, 0.78, 0.78, 1.0)
    ve3 = v_env.color_ramp.elements.new(0.68)
    ve3.color = (0.34, 0.34, 0.34, 1.0)
    nt.links.new(sep.outputs["Y"], v_env.inputs["Fac"])

    u_env = nt.nodes.new("ShaderNodeValToRGB")
    u_env.color_ramp.interpolation = "B_SPLINE"
    u_env.location = (-740, 80)
    u_env.color_ramp.elements[0].position = 0.0
    u_env.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    u_env.color_ramp.elements[1].position = 1.0
    u_env.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    ue1 = u_env.color_ramp.elements.new(0.16)
    ue1.color = (1.0, 1.0, 1.0, 1.0)
    ue2 = u_env.color_ramp.elements.new(0.84)
    ue2.color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(sep.outputs["X"], u_env.inputs["Fac"])

    mp_rays = nt.nodes.new("ShaderNodeMapping")
    mp_rays.location = (-1040, -180)
    mp_rays.inputs["Scale"].default_value = (19.0, 0.80, 1.0)
    nt.links.new(tc.outputs["UV"], mp_rays.inputs["Vector"])

    rays_n1 = nt.nodes.new("ShaderNodeTexNoise")
    rays_n1.location = (-800, -180)
    rays_n1.inputs["Scale"].default_value = 1.45
    rays_n1.inputs["Detail"].default_value = 5.0
    rays_n1.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp_rays.outputs["Vector"], rays_n1.inputs["Vector"])

    rays_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rays_ramp.location = (-520, -180)
    rays_ramp.color_ramp.elements[0].position = 0.24
    rays_ramp.color_ramp.elements[0].color = (0.14, 0.14, 0.14, 1.0)
    rays_ramp.color_ramp.elements[1].position = 0.78
    rays_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(rays_n1.outputs["Fac"], rays_ramp.inputs["Fac"])

    mp_fine = nt.nodes.new("ShaderNodeMapping")
    mp_fine.location = (-1040, -440)
    mp_fine.inputs["Scale"].default_value = (46.0, 1.05, 1.0)
    nt.links.new(tc.outputs["UV"], mp_fine.inputs["Vector"])

    rays_n2 = nt.nodes.new("ShaderNodeTexNoise")
    rays_n2.location = (-800, -440)
    rays_n2.inputs["Scale"].default_value = 1.6
    rays_n2.inputs["Detail"].default_value = 3.0
    nt.links.new(mp_fine.outputs["Vector"], rays_n2.inputs["Vector"])

    mr_fine = nt.nodes.new("ShaderNodeMapRange")
    mr_fine.location = (-520, -440)
    mr_fine.inputs["From Min"].default_value = 0.25
    mr_fine.inputs["From Max"].default_value = 0.75
    mr_fine.inputs["To Min"].default_value = 0.42
    mr_fine.inputs["To Max"].default_value = 1.15
    nt.links.new(rays_n2.outputs["Fac"], mr_fine.inputs["Value"])

    rays_comb = nt.nodes.new("ShaderNodeMath")
    rays_comb.operation = "MULTIPLY"
    rays_comb.location = (-260, -240)
    nt.links.new(rays_ramp.outputs["Color"], rays_comb.inputs[0])
    nt.links.new(mr_fine.outputs["Result"], rays_comb.inputs[1])

    m_uv = nt.nodes.new("ShaderNodeMath")
    m_uv.operation = "MULTIPLY"
    m_uv.location = (-360, 180)
    nt.links.new(v_env.outputs["Color"], m_uv.inputs[0])
    nt.links.new(u_env.outputs["Color"], m_uv.inputs[1])

    m_alpha = nt.nodes.new("ShaderNodeMath")
    m_alpha.operation = "MULTIPLY"
    m_alpha.use_clamp = True
    m_alpha.location = (-80, 140)
    nt.links.new(m_uv.outputs["Value"], m_alpha.inputs[0])
    nt.links.new(rays_comb.outputs["Value"], m_alpha.inputs[1])

    alpha_scale = nt.nodes.new("ShaderNodeMath")
    alpha_scale.operation = "MULTIPLY"
    alpha_scale.use_clamp = True
    alpha_scale.location = (140, 140)
    alpha_scale.inputs[1].default_value = 0.56
    nt.links.new(m_alpha.outputs["Value"], alpha_scale.inputs[0])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.location = (-280, 440)
    col_ramp.color_ramp.elements[0].position = 0.05
    col_ramp.color_ramp.elements[0].color = (0.04, 1.00, 0.38, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.86
    col_ramp.color_ramp.elements[1].color = (0.64, 0.14, 0.98, 1.0)
    c1 = col_ramp.color_ramp.elements.new(0.26)
    c1.color = (0.02, 0.98, 0.62, 1.0)
    c2 = col_ramp.color_ramp.elements.new(0.48)
    c2.color = (0.06, 0.80, 0.98, 1.0)
    c3 = col_ramp.color_ramp.elements.new(0.68)
    c3.color = (0.42, 0.24, 0.96, 1.0)
    nt.links.new(sep.outputs["Y"], col_ramp.inputs["Fac"])

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (220, -60)
    nt.links.new(col_ramp.outputs["Color"], emit.inputs["Color"])
    emit_str = nt.nodes.new("ShaderNodeMath")
    emit_str.operation = "MULTIPLY"
    emit_str.location = (40, -140)
    emit_str.inputs[1].default_value = 6.2
    nt.links.new(m_alpha.outputs["Value"], emit_str.inputs[0])
    nt.links.new(emit_str.outputs["Value"], emit.inputs["Strength"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (220, 300)

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (540, 60)
    nt.links.new(alpha_scale.outputs["Value"], mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix_s.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (540, 320)
    shad = nt.nodes.new("ShaderNodeMixShader")
    shad.location = (820, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], shad.inputs["Fac"])
    nt.links.new(mix_s.outputs["Shader"], shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], shad.inputs[2])
    nt.links.new(shad.outputs["Shader"], out.inputs["Surface"])

    return mat


def _make_whale_blue_skin() -> bpy.types.Material:
    """Deep luminous mottled Arctic slate-blue whale back + soft pale ice-silver ventral throat pleats."""
    mat, nt, bsdf, _ = _new_mat("Whale_Blue_Skin")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, 180)
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_uv.location = (-800, 260)
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    mottle = nt.nodes.new("ShaderNodeTexNoise")
    mottle.location = (-800, 20)
    mottle.inputs["Scale"].default_value = 6.2
    mottle.inputs["Detail"].default_value = 6.0
    mottle.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], mottle.inputs["Vector"])

    m_ramp = nt.nodes.new("ShaderNodeValToRGB")
    m_ramp.location = (-540, 40)
    m_ramp.color_ramp.elements[0].position = 0.38
    m_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    m_ramp.color_ramp.elements[1].position = 0.74
    m_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(mottle.outputs["Fac"], m_ramp.inputs["Fac"])

    dorsal_col = _mix_rgba(
        nt,
        m_ramp.outputs["Color"],
        (0.032, 0.118, 0.245, 1.0),  # deep velvety Arctic slate-blue
        (0.115, 0.285, 0.460, 1.0),  # organic silvery-blue mottling
        loc=(-260, 80),
    )

    belly_ramp = nt.nodes.new("ShaderNodeValToRGB")
    belly_ramp.location = (-540, 280)
    belly_ramp.color_ramp.elements[0].position = 0.48
    belly_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    belly_ramp.color_ramp.elements[1].position = 0.72
    belly_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(sep_uv.outputs["X"], belly_ramp.inputs["Fac"])

    skin_col = _mix_rgba(
        nt,
        belly_ramp.outputs["Color"],
        dorsal_col.outputs[2],
        (0.58, 0.74, 0.85, 1.0),     # soft luminous pale pleated underbelly
        loc=(40, 220),
    )
    nt.links.new(skin_col.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.09
    bsdf.inputs["Subsurface Weight"].default_value = 0.12
    bsdf.inputs["Subsurface Scale"].default_value = 0.12

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, -340)
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-800, -340)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    up_mask = nt.nodes.new("ShaderNodeMapRange")
    up_mask.clamp = True
    up_mask.location = (-540, -340)
    up_mask.inputs["From Min"].default_value = 0.08
    up_mask.inputs["From Max"].default_value = 0.85
    up_mask.inputs["To Min"].default_value = 0.0
    up_mask.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_n.outputs["Z"], up_mask.inputs["Value"])

    caust = _build_caustic_factor(nt, loc_x=-780, loc_y=-620, scale1=1.8, scale2=3.3)

    c_up = nt.nodes.new("ShaderNodeMath")
    c_up.operation = "MULTIPLY"
    c_up.location = (60, -440)
    nt.links.new(caust, c_up.inputs[0])
    nt.links.new(up_mask.outputs["Result"], c_up.inputs[1])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-220, -240)
    lw.inputs["Blend"].default_value = 0.26
    rim_mul = nt.nodes.new("ShaderNodeMath")
    rim_mul.operation = "MULTIPLY"
    rim_mul.location = (40, -240)
    rim_mul.inputs[1].default_value = 0.12
    nt.links.new(lw.outputs["Facing"], rim_mul.inputs[0])

    c_str = nt.nodes.new("ShaderNodeMath")
    c_str.operation = "MULTIPLY"
    c_str.location = (180, -440)
    c_str.inputs[1].default_value = 0.24
    nt.links.new(c_up.outputs["Value"], c_str.inputs[0])

    tot_emit = nt.nodes.new("ShaderNodeMath")
    tot_emit.operation = "ADD"
    tot_emit.location = (280, -300)
    nt.links.new(rim_mul.outputs["Value"], tot_emit.inputs[0])
    nt.links.new(c_str.outputs["Value"], tot_emit.inputs[1])

    bsdf.inputs["Emission Color"].default_value = (0.14, 0.78, 0.98, 1.0)
    nt.links.new(tot_emit.outputs["Value"], bsdf.inputs["Emission Strength"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (200, -100)
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(mottle.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _make_bubble_glass() -> bpy.types.Material:
    """Delicate glassy translucent underwater bubbles (soft pearlescent Fresnel rim, NOT harsh white circles!)."""
    mat = bpy.data.materials.new("Bubble_Glass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-280, 140)
    lw.inputs["Blend"].default_value = 0.28

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (-20, 200)
    transp.inputs["Color"].default_value = (0.86, 0.97, 1.0, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (-20, 40)
    glossy.inputs["Color"].default_value = (0.64, 0.94, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.05

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (-20, -120)
    emit.inputs["Color"].default_value = (0.36, 0.88, 1.0, 1.0)
    emit.inputs["Strength"].default_value = 0.62

    add_g = nt.nodes.new("ShaderNodeAddShader")
    add_g.location = (200, -20)
    nt.links.new(glossy.outputs["BSDF"], add_g.inputs[0])
    nt.links.new(emit.outputs["Emission"], add_g.inputs[1])

    mix_f = nt.nodes.new("ShaderNodeMixShader")
    mix_f.location = (400, 80)
    nt.links.new(lw.outputs["Facing"], mix_f.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_f.inputs[1])
    nt.links.new(add_g.outputs["Shader"], mix_f.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (340, 280)
    shad = nt.nodes.new("ShaderNodeMixShader")
    shad.location = (560, 80)
    nt.links.new(lp.outputs["Is Shadow Ray"], shad.inputs["Fac"])
    nt.links.new(mix_f.outputs["Shader"], shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], shad.inputs[2])
    nt.links.new(shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_dome_orange_fabric() -> bpy.types.Material:
    """Vibrant burnt international-orange expedition nylon glowing warmly like a lantern in polar night!"""
    mat, nt, bsdf, _ = _new_mat("Dome_Orange_Fabric")
    _add_noise_pbr(
        nt,
        bsdf,
        (0.84, 0.16, 0.015, 1.0),
        (0.96, 0.28, 0.032, 1.0),
        scale=18.0,
        detail=5.0,
        rough_base=0.50,
        rough_amp=0.08,
        bump_strength=0.05,
        bump_scale=48.0,
        ao_dark=0.26,
    )
    bsdf.inputs["Subsurface Weight"].default_value = 0.38
    bsdf.inputs["Subsurface Scale"].default_value = 0.08
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.08)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.28, 0.028, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.72
    return mat


def _make_simple_pbr(
    name: str,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    metallic: float = 0.0,
    rough_base: float = 0.42,
    rough_amp: float = 0.08,
    bump_strength: float = 0.05,
    scale: float = 10.0,
    coat: float = 0.0,
    emit_color: tuple[float, float, float, float] | None = None,
    emit_strength: float = 0.0,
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
    )
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if emit_color is not None and emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit_color
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def _make_emissive_mat(name: str, color: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Emission Color"].default_value = color
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def _make_window_glass_clear(tint: tuple[float, float, float, float] = (0.94, 0.98, 1.0, 1.0)) -> bpy.types.Material:
    mat = bpy.data.materials.new("Window_Glass_Clear")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-220, 120)
    lw.inputs["Blend"].default_value = 0.16

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (0, 180)
    transp.inputs["Color"].default_value = tint

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (0, -40)
    glossy.inputs["Color"].default_value = (0.86, 0.94, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.04

    mix_g = nt.nodes.new("ShaderNodeMixShader")
    mix_g.location = (260, 60)
    nt.links.new(lw.outputs["Fresnel"], mix_g.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_g.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_g.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (220, 260)
    shad = nt.nodes.new("ShaderNodeMixShader")
    shad.location = (460, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], shad.inputs["Fac"])
    nt.links.new(mix_g.outputs["Shader"], shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], shad.inputs[2])
    nt.links.new(shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_image_mat(name: str, filename: str, rough: float = 0.30, emit_strength: float = 0.35, metallic: float = 0.15) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    tex = _load_image_tex(nt, filename, loc=(-240, 180))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if emit_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def _make_solar_panel() -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat("Solar_Panel_Glass")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 140)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-440, 160)
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 9.0
    brick.inputs["Mortar Size"].default_value = 0.045
    brick.inputs["Mortar Smooth"].default_value = 0.02
    brick.inputs["Color1"].default_value = (0.015, 0.06, 0.22, 1.0)
    brick.inputs["Color2"].default_value = (0.022, 0.085, 0.28, 1.0)
    brick.inputs["Mortar"].default_value = (0.58, 0.68, 0.78, 1.0)
    nt.links.new(tc.outputs["UV"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.38
    bsdf.inputs["Roughness"].default_value = 0.10
    bsdf.inputs["Coat Weight"].default_value = 0.90
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    return mat


def build_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}

    # Iceberg, snow, water & aurora hero materials
    mats["snow"] = _make_snow_arctic()
    mats["ice_cliff"] = _make_ice_shelf_cliff()
    mats["glacier_ice"] = _make_glacier_underwater_ice(cavern_boost=False)
    mats["glacier_cavern"] = _make_glacier_underwater_ice(cavern_boost=True)
    mats["glacier_vein"] = _make_glacier_vein_glow()
    mats["water_rim"] = _make_water_meniscus_rim()
    mats["cove_water"] = _make_cove_water_pool()
    mats["aurora"] = _make_aurora_curtain_silk()

    # Marine wildlife & bubbles
    mats["whale_skin"] = _make_whale_blue_skin()
    mats["whale_eye"] = _make_simple_pbr("Whale_Eye", (0.01, 0.015, 0.02, 1.0), (0.02, 0.03, 0.04, 1.0), rough_base=0.04, bump_strength=0.0, coat=1.0)
    mats["bubble"] = _make_bubble_glass()

    # Emperor Penguins
    mats["penguin_black"] = _make_simple_pbr("Penguin_Black", (0.020, 0.025, 0.040, 1.0), (0.042, 0.055, 0.080, 1.0), rough_base=0.36, bump_strength=0.04, coat=0.28)
    mats["penguin_white"] = _make_simple_pbr("Penguin_White", (0.86, 0.89, 0.93, 1.0), (0.95, 0.96, 0.98, 1.0), rough_base=0.45, bump_strength=0.03)
    mats["penguin_gold"] = _make_simple_pbr("Penguin_GoldNeck", (0.92, 0.56, 0.05, 1.0), (0.98, 0.74, 0.14, 1.0), rough_base=0.42, bump_strength=0.03)
    mats["penguin_beak"] = _make_simple_pbr("Penguin_Beak", (0.86, 0.26, 0.03, 1.0), (0.96, 0.40, 0.06, 1.0), rough_base=0.25, bump_strength=0.02)

    # Polar Station & Expedition Props
    mats["dome_orange"] = _make_dome_orange_fabric()
    mats["dome_strut"] = _make_simple_pbr("Dome_Strut_Dark", (0.07, 0.09, 0.12, 1.0), (0.13, 0.15, 0.19, 1.0), metallic=0.82, rough_base=0.30, bump_strength=0.02)
    mats["cabin_yellow"] = _make_simple_pbr("Cabin_Yellow", (0.86, 0.55, 0.03, 1.0), (0.96, 0.66, 0.06, 1.0), metallic=0.12, rough_base=0.28, bump_strength=0.03, coat=0.38)
    mats["cabin_white"] = _make_simple_pbr("Cabin_White", (0.76, 0.82, 0.88, 1.0), (0.88, 0.92, 0.96, 1.0), metallic=0.08, rough_base=0.32, bump_strength=0.03, coat=0.28)
    mats["steel_dark"] = _make_simple_pbr("Cabin_Steel_Dark", (0.09, 0.11, 0.15, 1.0), (0.16, 0.19, 0.24, 1.0), metallic=0.85, rough_base=0.34, bump_strength=0.04)
    mats["steel_galv"] = _make_simple_pbr("Steel_Galvanized", (0.48, 0.54, 0.60, 1.0), (0.64, 0.70, 0.76, 1.0), metallic=0.88, rough_base=0.30, bump_strength=0.03)
    mats["copper_pipe"] = _make_simple_pbr("Copper_Pipe", (0.62, 0.30, 0.14, 1.0), (0.78, 0.42, 0.22, 1.0), metallic=0.92, rough_base=0.26, bump_strength=0.02)
    mats["timber"] = _make_simple_pbr("Cabin_Timber", (0.34, 0.18, 0.075, 1.0), (0.48, 0.28, 0.12, 1.0), rough_base=0.62, bump_strength=0.10, scale=14.0)
    mats["interior_warm"] = _make_simple_pbr(
        "Cabin_Interior_Warm",
        (0.64, 0.34, 0.12, 1.0),
        (0.78, 0.46, 0.18, 1.0),
        rough_base=0.55,
        emit_color=(1.0, 0.52, 0.14, 1.0),
        emit_strength=0.55,
    )
    mats["window_glass"] = _make_window_glass_clear((0.94, 0.97, 1.0, 1.0))
    mats["cab_glass"] = _make_window_glass_clear((0.46, 0.60, 0.72, 1.0))
    mats["warm_lamp"] = _make_emissive_mat("Warm_Lamp_Emit", (1.0, 0.62, 0.18, 1.0), strength=12.0)
    # Rich honey-amber window glow (zero white AgX clipping!)
    mats["warm_window_glow"] = _make_emissive_mat("Warm_Window_Glow", (1.0, 0.48, 0.10, 1.0), strength=2.6)
    mats["headlight_emit"] = _make_emissive_mat("Headlight_Warm_Emit", (1.0, 0.74, 0.30, 1.0), strength=16.0)
    mats["red_beacon"] = _make_emissive_mat("Red_Beacon_Emit", (1.0, 0.08, 0.03, 1.0), strength=11.0)
    mats["solar_panel"] = _make_solar_panel()
    mats["dish_white"] = _make_simple_pbr("Dish_White", (0.82, 0.86, 0.90, 1.0), (0.92, 0.95, 0.98, 1.0), rough_base=0.26, coat=0.35)

    # Snowcat & Zodiac
    mats["snowcat_red"] = _make_simple_pbr("Snowcat_Red", (0.72, 0.05, 0.03, 1.0), (0.88, 0.09, 0.05, 1.0), metallic=0.18, rough_base=0.24, coat=0.58)
    mats["rubber_black"] = _make_simple_pbr("Rubber_Track_Black", (0.032, 0.036, 0.044, 1.0), (0.072, 0.078, 0.088, 1.0), rough_base=0.72, bump_strength=0.09)
    mats["zodiac_red"] = _make_simple_pbr("Zodiac_Red", (0.80, 0.07, 0.04, 1.0), (0.92, 0.11, 0.06, 1.0), rough_base=0.32, coat=0.30)
    mats["zodiac_white"] = _make_simple_pbr("Zodiac_White", (0.82, 0.86, 0.90, 1.0), (0.92, 0.95, 0.98, 1.0), rough_base=0.36)
    mats["rope"] = _make_simple_pbr("Mooring_Rope", (0.64, 0.50, 0.28, 1.0), (0.76, 0.62, 0.38, 1.0), rough_base=0.82, bump_strength=0.14)
    mats["fuel_drum_blue"] = _make_simple_pbr("Fuel_Drum_Blue", (0.05, 0.28, 0.64, 1.0), (0.09, 0.40, 0.78, 1.0), metallic=0.32, rough_base=0.34)
    mats["flag_orange"] = _make_simple_pbr("Flag_Orange", (0.96, 0.26, 0.03, 1.0), (1.0, 0.36, 0.06, 1.0), rough_base=0.55, emit_color=(1.0, 0.30, 0.04, 1.0), emit_strength=0.28)

    # PIL Image Textures
    mats["station_sign"] = _make_image_mat("Sign_Station_Plaque", "station_sign.png", rough=0.24, emit_strength=0.62, metallic=0.18)
    mats["crate_decal"] = _make_image_mat("Crate_Orange_Decal", "crate_stencil.png", rough=0.40, emit_strength=0.06, metallic=0.10)
    mats["monitor_emit"] = _make_image_mat("Monitor_Telemetry_Emit", "monitor_screen.png", rough=0.12, emit_strength=3.8, metallic=0.0)

    return mats
