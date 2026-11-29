"""Blender 5.2 PBR & Volumetric Material Library for Diorama #7: Snow Onsen Ryokan.
Uses ShaderNodeMix (data_type='RGBA') and Principled Volume for wispy rising steam.
"""
import os
import bpy

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


def _new_mat(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _set_input(node, name, val):
    sock = node.inputs.get(name)
    if sock is not None:
        sock.default_value = val


def _mix_rgba(nt, loc=(0, 0), blend_type="MIX", fac=0.5, col_a=None, col_b=None):
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    mix.location = loc
    mix.inputs["Factor"].default_value = fac
    if col_a is not None:
        mix.inputs[6].default_value = col_a
    if col_b is not None:
        mix.inputs[7].default_value = col_b
    return mix


def _load_image(filename):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    return img


def build_material_library():
    mats = {}

    # 1. Fresh Winter Snow (cool blue subsurface scattering + delicate moonlight ice sparkle)
    mat, nt, bsdf, _ = _new_mat("Snow_Fresh")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-780, 0)
    n_broad = nt.nodes.new("ShaderNodeTexNoise"); n_broad.location = (-520, 120)
    n_broad.inputs["Scale"].default_value = 2.6
    n_broad.inputs["Detail"].default_value = 5.0
    n_broad.inputs["Roughness"].default_value = 0.52
    nt.links.new(tc.outputs["Object"], n_broad.inputs["Vector"])

    n_sparkle = nt.nodes.new("ShaderNodeTexNoise"); n_sparkle.location = (-520, -140)
    n_sparkle.inputs["Scale"].default_value = 95.0
    n_sparkle.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], n_sparkle.inputs["Vector"])

    mix_col = _mix_rgba(nt, (-220, 180), col_a=(0.86, 0.91, 0.98, 1.0), col_b=(0.98, 0.99, 1.0, 1.0))
    nt.links.new(n_broad.outputs["Fac"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    _set_input(bsdf, "Roughness", 0.44)
    _set_input(bsdf, "Subsurface Weight", 0.28)
    _set_input(bsdf, "Subsurface Radius", (0.42, 0.70, 1.0))
    _set_input(bsdf, "Subsurface Scale", 0.08)
    _set_input(bsdf, "Coat Weight", 0.14)
    _set_input(bsdf, "Coat Roughness", 0.22)

    bump1 = nt.nodes.new("ShaderNodeBump"); bump1.location = (-160, -120)
    bump1.inputs["Strength"].default_value = 0.065
    bump1.inputs["Distance"].default_value = 0.02
    nt.links.new(n_sparkle.outputs["Fac"], bump1.inputs["Height"])

    bump2 = nt.nodes.new("ShaderNodeBump"); bump2.location = (60, -120)
    bump2.inputs["Strength"].default_value = 0.09
    bump2.inputs["Distance"].default_value = 0.06
    nt.links.new(n_broad.outputs["Fac"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    nt.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    mats["snow"] = mat

    # 2. Cutaway Layered Dark Slate Mountain Bedrock
    mat, nt, bsdf, _ = _new_mat("Slate_Bedrock")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-860, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-660, 0)
    mp.inputs["Scale"].default_value = (1.0, 1.0, 5.2)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_strata = nt.nodes.new("ShaderNodeTexNoise"); n_strata.location = (-440, 120)
    n_strata.inputs["Scale"].default_value = 2.8
    n_strata.inputs["Detail"].default_value = 8.0
    n_strata.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], n_strata.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.location = (-440, -140)
    vor.inputs["Scale"].default_value = 4.5
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])

    mix_r = _mix_rgba(nt, (-180, 140), col_a=(0.038, 0.045, 0.056, 1.0), col_b=(0.105, 0.118, 0.138, 1.0))
    nt.links.new(n_strata.outputs["Fac"], mix_r.inputs["Factor"])
    nt.links.new(mix_r.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.80)

    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (60, -120)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.06
    nt.links.new(n_strata.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["bedrock"] = mat

    # 3. Wet Mossy Dark River Boulders (wet sheen near waterline + olive moss patches + slight frost)
    mat, nt, bsdf, _ = _new_mat("Pool_Boulder_Mossy")
    geom = nt.nodes.new("ShaderNodeNewGeometry"); geom.location = (-960, 180)
    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ"); sep_pos.location = (-740, 260)
    nt.links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])
    sep_nrm = nt.nodes.new("ShaderNodeSeparateXYZ"); sep_nrm.location = (-740, 80)
    nt.links.new(geom.outputs["Normal"], sep_nrm.inputs["Vector"])

    n_rock = nt.nodes.new("ShaderNodeTexNoise"); n_rock.location = (-740, -140)
    n_rock.inputs["Scale"].default_value = 4.2
    n_rock.inputs["Detail"].default_value = 8.0
    n_rock.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_rock.inputs["Vector"])

    n_moss = nt.nodes.new("ShaderNodeTexNoise"); n_moss.location = (-740, -340)
    n_moss.inputs["Scale"].default_value = 2.9
    n_moss.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], n_moss.inputs["Vector"])

    # Base dark basalt
    mix_rock = _mix_rgba(nt, (-460, 20), col_a=(0.036, 0.042, 0.050, 1.0), col_b=(0.115, 0.122, 0.132, 1.0))
    nt.links.new(n_rock.outputs["Fac"], mix_rock.inputs["Factor"])

    # Moss mask: upward-ish normal * noisy patches * above water (Z > -0.02)
    mr_up = nt.nodes.new("ShaderNodeMapRange"); mr_up.location = (-500, -180)
    mr_up.inputs["From Min"].default_value = 0.35
    mr_up.inputs["From Max"].default_value = 0.85
    nt.links.new(sep_nrm.outputs["Z"], mr_up.inputs["Value"])

    mr_mn = nt.nodes.new("ShaderNodeMapRange"); mr_mn.location = (-500, -360)
    mr_mn.inputs["From Min"].default_value = 0.52
    mr_mn.inputs["From Max"].default_value = 0.74
    nt.links.new(n_moss.outputs["Fac"], mr_mn.inputs["Value"])

    mult_moss = nt.nodes.new("ShaderNodeMath"); mult_moss.operation = "MULTIPLY"; mult_moss.location = (-280, -240)
    nt.links.new(mr_up.outputs["Result"], mult_moss.inputs[0])
    nt.links.new(mr_mn.outputs["Result"], mult_moss.inputs[1])

    mix_moss = _mix_rgba(nt, (-200, 60), col_b=(0.068, 0.145, 0.048, 1.0))
    nt.links.new(mult_moss.outputs["Value"], mix_moss.inputs["Factor"])
    nt.links.new(mix_rock.outputs[2], mix_moss.inputs[6])

    # Wet dark darkening & low roughness near waterline Z < 0.08
    mr_wet = nt.nodes.new("ShaderNodeMapRange"); mr_wet.location = (-500, 280)
    mr_wet.inputs["From Min"].default_value = -0.02
    mr_wet.inputs["From Max"].default_value = 0.16
    mr_wet.inputs["To Min"].default_value = 0.18
    mr_wet.inputs["To Max"].default_value = 0.78
    nt.links.new(sep_pos.outputs["Z"], mr_wet.inputs["Value"])

    mr_coat = nt.nodes.new("ShaderNodeMapRange"); mr_coat.location = (-240, 280)
    mr_coat.inputs["From Min"].default_value = -0.04
    mr_coat.inputs["From Max"].default_value = 0.14
    mr_coat.inputs["To Min"].default_value = 0.72
    mr_coat.inputs["To Max"].default_value = 0.04
    nt.links.new(sep_pos.outputs["Z"], mr_coat.inputs["Value"])

    nt.links.new(mix_moss.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(mr_wet.outputs["Result"], bsdf.inputs["Roughness"])
    if "Coat Weight" in bsdf.inputs:
        nt.links.new(mr_coat.outputs["Result"], bsdf.inputs["Coat Weight"])
    _set_input(bsdf, "Coat Roughness", 0.08)

    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (40, -160)
    bump.inputs["Strength"].default_value = 0.36
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(n_rock.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["boulder"] = mat

    # 4. Submerged Pool Basin Volcanic Stone (mineral teal-slate floor so water glows richly)
    mat, nt, bsdf, _ = _new_mat("Pool_Basin_Floor")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-660, 0)
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.location = (-440, 80)
    vor.inputs["Scale"].default_value = 7.5
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    mix_p = _mix_rgba(nt, (-180, 80), col_a=(0.045, 0.135, 0.155, 1.0), col_b=(0.095, 0.245, 0.265, 1.0))
    nt.links.new(vor.outputs["Distance"], mix_p.inputs["Factor"])
    nt.links.new(mix_p.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.32)
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (40, -120)
    bump.inputs["Strength"].default_value = 0.25
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pool_floor"] = mat

    # 5. Luminous Crystal-Turquoise Geothermal Hot-Spring Water
    mat, nt, bsdf, _ = _new_mat("Onsen_Water_Turquoise")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-860, 0)
    n_rip1 = nt.nodes.new("ShaderNodeTexNoise"); n_rip1.location = (-580, 160)
    n_rip1.inputs["Scale"].default_value = 6.4
    n_rip1.inputs["Detail"].default_value = 5.0
    n_rip1.inputs["Roughness"].default_value = 0.48
    nt.links.new(tc.outputs["Object"], n_rip1.inputs["Vector"])

    n_rip2 = nt.nodes.new("ShaderNodeTexNoise"); n_rip2.location = (-580, -80)
    n_rip2.inputs["Scale"].default_value = 16.0
    n_rip2.inputs["Detail"].default_value = 3.5
    nt.links.new(tc.outputs["Object"], n_rip2.inputs["Vector"])

    # Rich crystal mineral emerald-turquoise water (clear refraction + dreamy aqua inner luminance)
    mix_w = _mix_rgba(nt, (-220, 220), col_a=(0.06, 0.68, 0.72, 1.0), col_b=(0.18, 0.88, 0.84, 1.0))
    nt.links.new(n_rip1.outputs["Fac"], mix_w.inputs["Factor"])
    nt.links.new(mix_w.outputs[2], bsdf.inputs["Base Color"])

    _set_input(bsdf, "Transmission Weight", 0.88)
    _set_input(bsdf, "IOR", 1.333)
    _set_input(bsdf, "Roughness", 0.028)
    _set_input(bsdf, "Specular IOR Level", 0.65)
    _set_input(bsdf, "Coat Weight", 0.55)
    _set_input(bsdf, "Coat Roughness", 0.02)
    _set_input(bsdf, "Emission Color", (0.03, 0.54, 0.56, 1.0))
    _set_input(bsdf, "Emission Strength", 0.18)

    b1 = nt.nodes.new("ShaderNodeBump"); b1.location = (-160, -100)
    b1.inputs["Strength"].default_value = 0.042
    b1.inputs["Distance"].default_value = 0.015
    nt.links.new(n_rip2.outputs["Fac"], b1.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBump"); b2.location = (60, -100)
    b2.inputs["Strength"].default_value = 0.075
    b2.inputs["Distance"].default_value = 0.025
    nt.links.new(n_rip1.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    mats["onsen_water"] = mat

    # 6. Pouring Water Stream (Shishi-Odoshi crystal stream)
    mat, nt, bsdf, _ = _new_mat("Water_Stream_Clear")
    _set_input(bsdf, "Base Color", (0.82, 0.97, 1.0, 1.0))
    _set_input(bsdf, "Transmission Weight", 0.94)
    _set_input(bsdf, "IOR", 1.333)
    _set_input(bsdf, "Roughness", 0.025)
    _set_input(bsdf, "Coat Weight", 0.8)
    _set_input(bsdf, "Emission Color", (0.45, 0.88, 0.95, 1.0))
    _set_input(bsdf, "Emission Strength", 0.22)
    mats["water_stream"] = mat

    # 7. Splash Foam Ring (delicate aerated white-aqua foam)
    mat, nt, bsdf, out = _new_mat("Water_Foam")
    _set_input(bsdf, "Base Color", (0.88, 0.98, 1.0, 1.0))
    _set_input(bsdf, "Roughness", 0.35)
    _set_input(bsdf, "Emission Color", (0.55, 0.92, 0.95, 1.0))
    _set_input(bsdf, "Emission Strength", 0.38)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent"); transp.location = (300, -240)
    mix_sh = nt.nodes.new("ShaderNodeMixShader"); mix_sh.location = (520, -40)
    mix_sh.inputs["Fac"].default_value = 0.42
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["water_foam"] = mat

    # 8. Soft Layered Volumetric Rising Hot-Spring Steam (ZERO hard polygon edges!)
    mat = bpy.data.materials.new("Steam_Volumetric_Plume")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (820, 0)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled"); vol.location = (520, 0)
    vol.inputs["Color"].default_value = (0.86, 0.95, 1.0, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.38
    if "Emission Color" in vol.inputs:
        vol.inputs["Emission Color"].default_value = (0.28, 0.62, 0.68, 1.0)
    if "Emission Strength" in vol.inputs:
        vol.inputs["Emission Strength"].default_value = 0.022

    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-980, 0)
    # Object coords inside unit sphere [-1, 1] -> radial length falloff strictly to 0 before boundary
    vlen = nt.nodes.new("ShaderNodeVectorMath"); vlen.operation = "LENGTH"; vlen.location = (-720, 220)
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    mr_rad = nt.nodes.new("ShaderNodeMapRange"); mr_rad.location = (-480, 220)
    mr_rad.interpolation_type = "SMOOTHSTEP"
    mr_rad.inputs["From Min"].default_value = 0.92
    mr_rad.inputs["From Max"].default_value = 0.14
    mr_rad.inputs["To Min"].default_value = 0.0
    mr_rad.inputs["To Max"].default_value = 1.0
    nt.links.new(vlen.outputs["Value"], mr_rad.inputs["Value"])

    # Soft vertical wispy fade (thicker lower-mid, fading gracefully into night air near top)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-720, 20)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    mr_z = nt.nodes.new("ShaderNodeMapRange"); mr_z.location = (-480, 20)
    mr_z.interpolation_type = "SMOOTHSTEP"
    mr_z.inputs["From Min"].default_value = 0.90
    mr_z.inputs["From Max"].default_value = -0.35
    mr_z.inputs["To Min"].default_value = 0.15
    mr_z.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])

    # Elongated vertical billowing 3D noise wisps
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-740, -220)
    mp.inputs["Scale"].default_value = (1.6, 1.6, 0.72)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_wisp = nt.nodes.new("ShaderNodeTexNoise"); n_wisp.location = (-500, -220)
    n_wisp.inputs["Scale"].default_value = 2.1
    n_wisp.inputs["Detail"].default_value = 5.0
    n_wisp.inputs["Roughness"].default_value = 0.56
    nt.links.new(mp.outputs["Vector"], n_wisp.inputs["Vector"])

    mr_n = nt.nodes.new("ShaderNodeMapRange"); mr_n.location = (-260, -220)
    mr_n.interpolation_type = "SMOOTHSTEP"
    mr_n.inputs["From Min"].default_value = 0.36
    mr_n.inputs["From Max"].default_value = 0.80
    mr_n.inputs["To Min"].default_value = 0.0
    mr_n.inputs["To Max"].default_value = 1.0
    nt.links.new(n_wisp.outputs["Fac"], mr_n.inputs["Value"])

    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; m1.location = (-160, 120)
    nt.links.new(mr_rad.outputs["Result"], m1.inputs[0])
    nt.links.new(mr_z.outputs["Result"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.location = (60, 40)
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(mr_n.outputs["Result"], m2.inputs[1])

    m_dens = nt.nodes.new("ShaderNodeMath"); m_dens.operation = "MULTIPLY"; m_dens.location = (280, 40)
    m_dens.inputs[1].default_value = 0.68
    nt.links.new(m2.outputs["Value"], m_dens.inputs[0])

    # Scale subtle self-emission by same shaped density so ZERO bounding edge glow!
    m_em = nt.nodes.new("ShaderNodeMath"); m_em.operation = "MULTIPLY"; m_em.location = (280, -140)
    m_em.inputs[1].default_value = 0.056
    nt.links.new(m2.outputs["Value"], m_em.inputs[0])

    nt.links.new(m_dens.outputs["Value"], vol.inputs["Density"])
    if "Emission Strength" in vol.inputs:
        nt.links.new(m_em.outputs["Value"], vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    mats["steam"] = mat

    # 9. Dark Ryokan Cedar Timber (Yakisugi / Dark Stained Structural Wood)
    mat, nt, bsdf, _ = _new_mat("Ryokan_Dark_Timber")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-780, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-580, 0)
    mp.inputs["Scale"].default_value = (1.5, 1.5, 9.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nw = nt.nodes.new("ShaderNodeTexNoise"); nw.location = (-360, 80)
    nw.inputs["Scale"].default_value = 4.2
    nw.inputs["Detail"].default_value = 7.0
    nt.links.new(mp.outputs["Vector"], nw.inputs["Vector"])
    mix_w = _mix_rgba(nt, (-120, 100), col_a=(0.042, 0.025, 0.015, 1.0), col_b=(0.105, 0.064, 0.036, 1.0))
    nt.links.new(nw.outputs["Fac"], mix_w.inputs["Factor"])
    nt.links.new(mix_w.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.54)
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (80, -120)
    bump.inputs["Strength"].default_value = 0.14
    nt.links.new(nw.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["dark_wood"] = mat

    # 10. Warm Hinoki Cypress Wood (Engawa deck, sake tray, bath bucket, furniture)
    mat, nt, bsdf, _ = _new_mat("Hinoki_Cypress_Wood")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-780, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-580, 0)
    mp.inputs["Scale"].default_value = (6.0, 1.4, 1.4)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nw = nt.nodes.new("ShaderNodeTexNoise"); nw.location = (-360, 80)
    nw.inputs["Scale"].default_value = 5.5
    nw.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], nw.inputs["Vector"])
    mix_w = _mix_rgba(nt, (-120, 100), col_a=(0.34, 0.21, 0.10, 1.0), col_b=(0.56, 0.37, 0.19, 1.0))
    nt.links.new(nw.outputs["Fac"], mix_w.inputs["Factor"])
    nt.links.new(mix_w.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.42)
    _set_input(bsdf, "Coat Weight", 0.15)
    _set_input(bsdf, "Coat Roughness", 0.28)
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (80, -120)
    bump.inputs["Strength"].default_value = 0.08
    nt.links.new(nw.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["hinoki_wood"] = mat

    # 11. Warm Shikkui Lime Plaster Walls
    mat, nt, bsdf, _ = _new_mat("Ryokan_Shikkui_Plaster")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-660, 0)
    np = nt.nodes.new("ShaderNodeTexNoise"); np.location = (-420, 0)
    np.inputs["Scale"].default_value = 18.0
    np.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], np.inputs["Vector"])
    mix_p = _mix_rgba(nt, (-160, 100), col_a=(0.68, 0.64, 0.56, 1.0), col_b=(0.80, 0.76, 0.68, 1.0))
    nt.links.new(np.outputs["Fac"], mix_p.inputs["Factor"])
    nt.links.new(mix_p.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.82)
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (80, -120)
    bump.inputs["Strength"].default_value = 0.09
    nt.links.new(np.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["plaster"] = mat

    # 12. Glazed Dark Kawara Roof Tiles
    mat, nt, bsdf, _ = _new_mat("Kawara_Roof_Tile")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-660, 0)
    nt_n = nt.nodes.new("ShaderNodeTexNoise"); nt_n.location = (-420, 0)
    nt_n.inputs["Scale"].default_value = 8.0
    nt_n.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], nt_n.inputs["Vector"])
    mix_t = _mix_rgba(nt, (-160, 100), col_a=(0.042, 0.048, 0.062, 1.0), col_b=(0.095, 0.105, 0.125, 1.0))
    nt.links.new(nt_n.outputs["Fac"], mix_t.inputs["Factor"])
    nt.links.new(mix_t.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.34)
    _set_input(bsdf, "Specular IOR Level", 0.65)
    _set_input(bsdf, "Coat Weight", 0.28)
    _set_input(bsdf, "Coat Roughness", 0.22)
    mats["kawara_tile"] = mat

    # 13. Crystal Hanging Icicles
    mat, nt, bsdf, _ = _new_mat("Icicle_Crystal")
    _set_input(bsdf, "Base Color", (0.86, 0.95, 1.0, 1.0))
    _set_input(bsdf, "Transmission Weight", 0.96)
    _set_input(bsdf, "IOR", 1.31)
    _set_input(bsdf, "Roughness", 0.03)
    _set_input(bsdf, "Coat Weight", 0.6)
    mats["icicle"] = mat

    # 14. Warm Backlit Shoji Rice-Paper (deep saturated golden-amber warmth that stays rich under AgX!)
    for key, col_a, col_b, strength in [
        ("shoji_glow",  (1.0, 0.38, 0.075, 1.0), (1.0, 0.62, 0.20, 1.0), 3.2),
        ("shoji_warm2", (1.0, 0.32, 0.055, 1.0), (1.0, 0.56, 0.16, 1.0), 3.8),
    ]:
        mat, nt, bsdf, _ = _new_mat(f"Mat_{key}")
        tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-740, 0)
        nf = nt.nodes.new("ShaderNodeTexNoise"); nf.location = (-480, 60)
        nf.inputs["Scale"].default_value = 26.0
        nf.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Object"], nf.inputs["Vector"])
        mix_e = _mix_rgba(nt, (-180, 120), col_a=col_a, col_b=col_b)
        nt.links.new(nf.outputs["Fac"], mix_e.inputs["Factor"])
        _set_input(bsdf, "Base Color", (0.98, 0.78, 0.45, 1.0))
        _set_input(bsdf, "Roughness", 0.68)
        nt.links.new(mix_e.outputs[2], bsdf.inputs["Emission Color"])
        _set_input(bsdf, "Emission Strength", strength)
        mats[key] = mat

    # 15. Tatami Mat Interior Floor
    mat, nt, bsdf, _ = _new_mat("Tatami_Mat")
    _set_input(bsdf, "Base Color", (0.46, 0.43, 0.24, 1.0))
    _set_input(bsdf, "Roughness", 0.76)
    mats["tatami"] = mat

    # 16. PIL Image-Backed Textures
    # 16a. Signboard '雪见温泉 · SNOW ONSEN'
    mat, nt, bsdf, _ = _new_mat("Sign_Snow_Onsen")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.location = (-360, 120)
    tex.image = _load_image("sign_snow_onsen.png")
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    # Subtle warm self-legibility boost so carved gold letters gleam gently at night
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 0.26)
    _set_input(bsdf, "Roughness", 0.42)
    mats["sign_onsen"] = mat

    # 16b. Noren Curtain '温 | ゆ | 泉'
    mat, nt, bsdf, _ = _new_mat("Noren_Onsen")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.location = (-360, 120)
    tex.image = _load_image("noren_onsen.png")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 0.16)  # warm backlight seep from bathhouse doorway!
    _set_input(bsdf, "Roughness", 0.84)
    _set_input(bsdf, "Sheen Weight", 0.48)
    _set_input(bsdf, "Subsurface Weight", 0.12)
    mats["noren_onsen"] = mat

    # 16c. Glowing Washi Hanging Lantern
    mat, nt, bsdf, _ = _new_mat("Lantern_Washi_Glow")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.location = (-440, 120)
    tex.image = _load_image("lantern_washi.png")
    mix_warm = _mix_rgba(nt, (-120, 120), blend_type="MULTIPLY", fac=1.0, col_b=(1.0, 0.56, 0.18, 1.0))
    nt.links.new(tex.outputs["Color"], mix_warm.inputs[6])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix_warm.outputs[2], bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 3.4)
    _set_input(bsdf, "Roughness", 0.65)
    mats["lantern_washi"] = mat

    # 16d. Vertical Pillar Plaque '露天风吕 · 营业中'
    mat, nt, bsdf, _ = _new_mat("Ryokan_Pillar_Plaque")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.location = (-360, 120)
    tex.image = _load_image("ryokan_plaque.png")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 0.18)
    _set_input(bsdf, "Roughness", 0.46)
    mats["ryokan_plaque"] = mat

    # 17. Stepping Stones & Cut Foundation Stone
    mat, nt, bsdf, _ = _new_mat("Stepping_Slate")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-660, 0)
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.location = (-420, 0)
    ns.inputs["Scale"].default_value = 6.5
    ns.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    mix_s = _mix_rgba(nt, (-160, 100), col_a=(0.085, 0.095, 0.112, 1.0), col_b=(0.165, 0.178, 0.198, 1.0))
    nt.links.new(ns.outputs["Fac"], mix_s.inputs["Factor"])
    nt.links.new(mix_s.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.48)
    _set_input(bsdf, "Coat Weight", 0.22)
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (80, -120)
    bump.inputs["Strength"].default_value = 0.18
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["stepping_stone"] = mat

    # 18. Weathered Mossy Granite (Stone Lantern & Tsukubai Basin)
    mat, nt, bsdf, _ = _new_mat("Granite_Lantern")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-720, 0)
    ng = nt.nodes.new("ShaderNodeTexNoise"); ng.location = (-480, 100)
    ng.inputs["Scale"].default_value = 14.0
    ng.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], ng.inputs["Vector"])

    nm = nt.nodes.new("ShaderNodeTexNoise"); nm.location = (-480, -140)
    nm.inputs["Scale"].default_value = 3.2
    nt.links.new(tc.outputs["Object"], nm.inputs["Vector"])

    mix_g = _mix_rgba(nt, (-240, 120), col_a=(0.18, 0.19, 0.185, 1.0), col_b=(0.34, 0.35, 0.34, 1.0))
    nt.links.new(ng.outputs["Fac"], mix_g.inputs["Factor"])

    mr_m = nt.nodes.new("ShaderNodeMapRange"); mr_m.location = (-260, -140)
    mr_m.inputs["From Min"].default_value = 0.56
    mr_m.inputs["From Max"].default_value = 0.78
    nt.links.new(nm.outputs["Fac"], mr_m.inputs["Value"])

    mix_gm = _mix_rgba(nt, (-20, 100), col_b=(0.08, 0.15, 0.055, 1.0))
    nt.links.new(mr_m.outputs["Result"], mix_gm.inputs["Factor"])
    nt.links.new(mix_g.outputs[2], mix_gm.inputs[6])
    nt.links.new(mix_gm.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.82)

    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (100, -140)
    bump.inputs["Strength"].default_value = 0.32
    nt.links.new(ng.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["granite"] = mat

    # 19. Candle Flame Core (Stone Lantern Firebox)
    mat, nt, bsdf, _ = _new_mat("Lantern_Candle_Flame")
    _set_input(bsdf, "Base Color", (1.0, 0.85, 0.45, 1.0))
    _set_input(bsdf, "Emission Color", (1.0, 0.58, 0.14, 1.0))
    _set_input(bsdf, "Emission Strength", 22.0)
    mats["candle_flame"] = mat

    # 20. Emerald Green Bamboo Stalk & Dry Split Bamboo Fence
    mat, nt, bsdf, _ = _new_mat("Bamboo_Emerald")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-720, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-520, 0)
    mp.inputs["Scale"].default_value = (12.0, 12.0, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nb = nt.nodes.new("ShaderNodeTexNoise"); nb.location = (-320, 80)
    nb.inputs["Scale"].default_value = 4.0
    nt.links.new(mp.outputs["Vector"], nb.inputs["Vector"])
    mix_b = _mix_rgba(nt, (-100, 100), col_a=(0.062, 0.21, 0.052, 1.0), col_b=(0.145, 0.35, 0.088, 1.0))
    nt.links.new(nb.outputs["Fac"], mix_b.inputs["Factor"])
    nt.links.new(mix_b.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.28)
    _set_input(bsdf, "Coat Weight", 0.38)
    _set_input(bsdf, "Coat Roughness", 0.18)
    mats["bamboo_green"] = mat

    mat, nt, bsdf, _ = _new_mat("Bamboo_Node_Ring")
    _set_input(bsdf, "Base Color", (0.28, 0.34, 0.18, 1.0))
    _set_input(bsdf, "Roughness", 0.52)
    mats["bamboo_node"] = mat

    mat, nt, bsdf, _ = _new_mat("Bamboo_Dry_Fence")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-660, 0)
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.location = (-420, 0)
    nd.inputs["Scale"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
    mix_d = _mix_rgba(nt, (-160, 100), col_a=(0.24, 0.20, 0.11, 1.0), col_b=(0.38, 0.32, 0.18, 1.0))
    nt.links.new(nd.outputs["Fac"], mix_d.inputs["Factor"])
    nt.links.new(mix_d.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.58)
    mats["bamboo_dry"] = mat

    mat, nt, bsdf, _ = _new_mat("Hemp_Twine_Black")
    _set_input(bsdf, "Base Color", (0.035, 0.028, 0.022, 1.0))
    _set_input(bsdf, "Roughness", 0.90)
    mats["hemp_rope"] = mat

    # 21. Foliage: Bamboo Leaves, Crimson Winter Maple, Black Pine, Dark Gnarled Bark
    mat, nt, bsdf, _ = _new_mat("Bamboo_Leaves")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-660, 0)
    nl = nt.nodes.new("ShaderNodeTexNoise"); nl.location = (-420, 0)
    nl.inputs["Scale"].default_value = 3.5
    nt.links.new(tc.outputs["Object"], nl.inputs["Vector"])
    mix_l = _mix_rgba(nt, (-160, 100), col_a=(0.045, 0.175, 0.048, 1.0), col_b=(0.12, 0.30, 0.095, 1.0))
    nt.links.new(nl.outputs["Fac"], mix_l.inputs["Factor"])
    nt.links.new(mix_l.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.38)
    _set_input(bsdf, "Subsurface Weight", 0.16)
    mats["bamboo_leaf"] = mat

    mat, nt, bsdf, _ = _new_mat("Maple_Winter_Crimson")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-660, 0)
    nm = nt.nodes.new("ShaderNodeTexNoise"); nm.location = (-420, 0)
    nm.inputs["Scale"].default_value = 3.8
    nt.links.new(tc.outputs["Object"], nm.inputs["Vector"])
    mix_m = _mix_rgba(nt, (-160, 100), col_a=(0.58, 0.045, 0.025, 1.0), col_b=(0.92, 0.16, 0.045, 1.0))
    nt.links.new(nm.outputs["Fac"], mix_m.inputs["Factor"])
    nt.links.new(mix_m.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.40)
    _set_input(bsdf, "Subsurface Weight", 0.28)
    mats["maple_leaf"] = mat

    mat, nt, bsdf, _ = _new_mat("Pine_Needles_Winter")
    _set_input(bsdf, "Base Color", (0.032, 0.125, 0.052, 1.0))
    _set_input(bsdf, "Roughness", 0.56)
    mats["pine_needle"] = mat

    mat, nt, bsdf, _ = _new_mat("Tree_Bark_Dark")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-660, 0)
    nb = nt.nodes.new("ShaderNodeTexNoise"); nb.location = (-420, 0)
    nb.inputs["Scale"].default_value = 12.0
    nb.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], nb.inputs["Vector"])
    mix_bk = _mix_rgba(nt, (-160, 100), col_a=(0.055, 0.042, 0.034, 1.0), col_b=(0.12, 0.095, 0.075, 1.0))
    nt.links.new(nb.outputs["Fac"], mix_bk.inputs["Factor"])
    nt.links.new(mix_bk.outputs[2], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.86)
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (80, -120)
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(nb.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["bark"] = mat

    # 22. Props: Ceramics, Copper Hoops, Towels, Cushions, Cast Iron, Dark Metal, Snowflakes
    mat, nt, bsdf, _ = _new_mat("Ceramic_Indigo_Glaze")
    _set_input(bsdf, "Base Color", (0.09, 0.18, 0.32, 1.0))
    _set_input(bsdf, "Roughness", 0.12)
    _set_input(bsdf, "Coat Weight", 0.85)
    mats["ceramic_indigo"] = mat

    mat, nt, bsdf, _ = _new_mat("Ceramic_Cream_Glaze")
    _set_input(bsdf, "Base Color", (0.88, 0.84, 0.76, 1.0))
    _set_input(bsdf, "Roughness", 0.15)
    _set_input(bsdf, "Coat Weight", 0.75)
    mats["ceramic_cream"] = mat

    mat, nt, bsdf, _ = _new_mat("Ceramic_Crimson_Accent")
    _set_input(bsdf, "Base Color", (0.62, 0.08, 0.07, 1.0))
    _set_input(bsdf, "Roughness", 0.20)
    _set_input(bsdf, "Coat Weight", 0.65)
    mats["crimson_lacquer"] = mat

    mat, nt, bsdf, _ = _new_mat("Cast_Iron_Dark")
    _set_input(bsdf, "Base Color", (0.045, 0.045, 0.048, 1.0))
    _set_input(bsdf, "Metallic", 0.78)
    _set_input(bsdf, "Roughness", 0.45)
    mats["iron_dark"] = mat

    mat, nt, bsdf, _ = _new_mat("Copper_Hoop")
    _set_input(bsdf, "Base Color", (0.62, 0.40, 0.18, 1.0))
    _set_input(bsdf, "Metallic", 0.88)
    _set_input(bsdf, "Roughness", 0.28)
    mats["copper"] = mat

    mat, nt, bsdf, _ = _new_mat("Onsen_Towel_Cream")
    _set_input(bsdf, "Base Color", (0.92, 0.90, 0.84, 1.0))
    _set_input(bsdf, "Roughness", 0.90)
    _set_input(bsdf, "Sheen Weight", 0.65)
    mats["towel_cream"] = mat

    mat, nt, bsdf, _ = _new_mat("Zabuton_Indigo")
    _set_input(bsdf, "Base Color", (0.055, 0.095, 0.21, 1.0))
    _set_input(bsdf, "Roughness", 0.86)
    _set_input(bsdf, "Sheen Weight", 0.55)
    mats["zabuton_indigo"] = mat

    mat, nt, bsdf, _ = _new_mat("Tea_Matcha_Liquid")
    _set_input(bsdf, "Base Color", (0.18, 0.34, 0.11, 1.0))
    _set_input(bsdf, "Roughness", 0.05)
    _set_input(bsdf, "Coat Weight", 0.85)
    mats["tea_liquid"] = mat

    mat, nt, bsdf, _ = _new_mat("Sake_Golden_Liquid")
    _set_input(bsdf, "Base Color", (0.94, 0.88, 0.68, 1.0))
    _set_input(bsdf, "Transmission Weight", 0.82)
    _set_input(bsdf, "Roughness", 0.03)
    mats["sake_liquid"] = mat

    mat, nt, bsdf, out = _new_mat("Snowflake_Falling")
    _set_input(bsdf, "Base Color", (0.96, 0.98, 1.0, 1.0))
    _set_input(bsdf, "Roughness", 0.25)
    _set_input(bsdf, "Emission Color", (0.82, 0.91, 1.0, 1.0))
    _set_input(bsdf, "Emission Strength", 1.85)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent"); transp.location = (300, -240)
    mix_sh = nt.nodes.new("ShaderNodeMixShader"); mix_sh.location = (520, -40)
    mix_sh.inputs["Fac"].default_value = 0.78
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["snowflake"] = mat

    return mats
