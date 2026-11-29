"""PBR Materials library for Diorama #12: Open Pop-Up Antique Book (Round 2 Refined for AgX Twilight)."""
import os
import bpy

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")


def _new_mat(name):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
        mat.node_tree.nodes.clear()
    else:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.node_tree.nodes.clear()
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nodes, links, bsdf, out


def _load_image(filename):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    return img


def _add_noise_bump(nodes, links, bsdf, scale=18.0, detail=6.0, strength=0.12, distance=0.02, rough_var=0.0, base_rough=0.5):
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-680, -200)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-440, -200)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.64
    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (-40, -240)
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if rough_var > 0.0:
        mr = nodes.new("ShaderNodeMapRange")
        mr.location = (-160, -40)
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = max(0.05, base_rough - rough_var)
        mr.inputs["To Max"].default_value = min(0.98, base_rough + rough_var)
        links.new(noise.outputs["Fac"], mr.inputs["Value"])
        links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = base_rough
    return tex_coord, noise


def _mix_color(nodes, links, fac_out, col_a, col_b, loc=(-120, 140)):
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = loc
    mix.inputs[6].default_value = col_a
    mix.inputs[7].default_value = col_b
    links.new(fac_out, mix.inputs[0])
    return mix


def build_materials():
    """Create and return dictionary of refined Round 2 PBR materials."""
    mats = {}

    # 1. Deep Burgundy-Oxblood Antique Leather Cover
    mat, nodes, links, bsdf, _ = _new_mat("Leather_Cover")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=40.0, detail=10.0, strength=0.20, distance=0.016, rough_var=0.14, base_rough=0.40)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.16, 0.018, 0.028, 1.0), (0.042, 0.058, 0.044, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Coat Weight"].default_value = 0.30
    bsdf.inputs["Coat Roughness"].default_value = 0.24
    mats["leather"] = mat

    # Deep Emerald Leather Accent Panel
    mat, nodes, links, bsdf, _ = _new_mat("Leather_Emerald")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=36.0, detail=8.0, strength=0.16, distance=0.014, rough_var=0.10, base_rough=0.38)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.014, 0.095, 0.072, 1.0), (0.036, 0.16, 0.11, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Coat Weight"].default_value = 0.28
    bsdf.inputs["Coat Roughness"].default_value = 0.24
    mats["leather_emerald"] = mat

    # 2. Gold Filigree / Gilded Leaf Trim
    mat, nodes, links, bsdf, _ = _new_mat("Gold_Filigree")
    _add_noise_bump(nodes, links, bsdf, scale=45.0, detail=6.0, strength=0.05, distance=0.006, rough_var=0.08, base_rough=0.20)
    bsdf.inputs["Base Color"].default_value = (0.90, 0.66, 0.22, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.97
    mats["gold"] = mat

    # 3. Antique Riveted Brass
    mat, nodes, links, bsdf, _ = _new_mat("Antique_Brass")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=28.0, detail=7.0, strength=0.08, distance=0.008, rough_var=0.12, base_rough=0.24)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.72, 0.48, 0.15, 1.0), (0.92, 0.70, 0.28, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.96
    mats["brass"] = mat

    # 4. Rich Deep Crimson Silk Bookmark Ribbon
    mat, nodes, links, bsdf, _ = _new_mat("Crimson_Silk")
    _add_noise_bump(nodes, links, bsdf, scale=95.0, detail=5.0, strength=0.06, distance=0.004, rough_var=0.08, base_rough=0.30)
    bsdf.inputs["Base Color"].default_value = (0.42, 0.016, 0.030, 1.0)
    bsdf.inputs["Sheen Weight"].default_value = 0.75
    bsdf.inputs["Sheen Roughness"].default_value = 0.30
    bsdf.inputs["Coat Weight"].default_value = 0.20
    mats["crimson_silk"] = mat

    # 5. Marbled Endpaper
    mat, nodes, links, bsdf, _ = _new_mat("Marbled_Endpaper")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = _load_image("marbled_endpaper.png")
    tex.location = (-280, 180)
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    _add_noise_bump(nodes, links, bsdf, scale=42.0, detail=4.0, strength=0.04, distance=0.005, base_rough=0.52)
    mats["endpaper"] = mat

    # 6. Illuminated Manuscript Pages (Left, Right, Floating)
    for key, fname, mat_name, sss in [
        ("page_left", "left_page_manuscript.png", "Parchment_Left", 0.08),
        ("page_right", "right_page_manuscript.png", "Parchment_Right", 0.08),
        ("page_floating", "floating_page_tex.png", "Parchment_Floating", 0.20),
    ]:
        mat, nodes, links, bsdf, _ = _new_mat(mat_name)
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = _load_image(fname)
        tex.location = (-280, 180)
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        _add_noise_bump(nodes, links, bsdf, scale=58.0, detail=6.0, strength=0.05, distance=0.005, base_rough=0.68)
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Scale"].default_value = 0.04
        if key == "page_floating":
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.84, 0.52, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.22
        mats[key] = mat

    # 7. Stacked Deckled Page Edges
    for idx, (mname, tint) in enumerate([
        ("Parchment_Edge_A", (1.0, 0.95, 0.85, 1.0)),
        ("Parchment_Edge_B", (0.82, 0.72, 0.56, 1.0)),
    ]):
        mat, nodes, links, bsdf, _ = _new_mat(mname)
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = _load_image("page_edges_tex.png")
        tex.location = (-440, 180)
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.location = (-120, 180)
        mix.inputs[0].default_value = 0.88
        mix.inputs[7].default_value = tint
        links.new(tex.outputs["Color"], mix.inputs[6])
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        _add_noise_bump(nodes, links, bsdf, scale=52.0, detail=6.0, strength=0.11, distance=0.008, base_rough=0.74)
        mats[f"page_edge_{idx}"] = mat

    # 8. Jewel-Like Translucent Turquoise-Emerald Woodland Brook Water (richer, deeper, less chalky cyan!)
    mat, nodes, links, bsdf, _ = _new_mat("Spine_Brook_Water_Mat")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=11.0, detail=8.0, strength=0.22, distance=0.022, base_rough=0.04)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.015, 0.28, 0.34, 1.0), (0.06, 0.58, 0.54, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Transmission Weight"].default_value = 0.78
    bsdf.inputs["Coat Weight"].default_value = 0.92
    bsdf.inputs["Coat Roughness"].default_value = 0.025
    bsdf.inputs["Emission Color"].default_value = (0.04, 0.48, 0.46, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.42
    mats["water"] = mat

    # Delicate Translucent Waterfall Ribbon & Sparkling Seafoam
    mat, nodes, links, bsdf, _ = _new_mat("Water_Foam")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.96, 0.96, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Transmission Weight"].default_value = 0.32
    bsdf.inputs["Emission Color"].default_value = (0.48, 0.88, 0.90, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.65
    mats["foam"] = mat

    # 9. Deep Furrowed Golden-Bark Ancient Oak
    mat, nodes, links, bsdf, _ = _new_mat("Oak_Bark")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=10.5, detail=12.0, strength=0.48, distance=0.045, rough_var=0.14, base_rough=0.76)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.11, 0.062, 0.030, 1.0), (0.30, 0.18, 0.085, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mats["oak_bark"] = mat

    # 10. Refined Studio-Ghibli Storybook Oak Foliage Palette (Deep Emerald, Lush Forest, Sunlit Olive-Gold, Warm Amber Tips)
    leaf_colors = [
        ("Leaf_DeepEmerald", (0.022, 0.145, 0.062, 1.0), (0.055, 0.24, 0.095, 1.0)),
        ("Leaf_ForestSage", (0.052, 0.22, 0.072, 1.0), (0.135, 0.34, 0.105, 1.0)),
        ("Leaf_OliveGold", (0.24, 0.32, 0.055, 1.0), (0.48, 0.42, 0.085, 1.0)),
        ("Leaf_AmberAutumn", (0.50, 0.24, 0.042, 1.0), (0.68, 0.38, 0.065, 1.0)),
    ]
    mats["leaves"] = []
    for lname, c1, c2 in leaf_colors:
        mat, nodes, links, bsdf, _ = _new_mat(lname)
        _, noise = _add_noise_bump(nodes, links, bsdf, scale=22.0, detail=8.0, strength=0.26, distance=0.025, rough_var=0.14, base_rough=0.56)
        mix = _mix_color(nodes, links, noise.outputs["Fac"], c1, c2)
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Subsurface Weight"].default_value = 0.24
        bsdf.inputs["Subsurface Scale"].default_value = 0.06
        mats["leaves"].append(mat)

    # 11. Lush Deep Velvety Brook Moss & Ferns
    mat, nodes, links, bsdf, _ = _new_mat("Brook_Moss")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=26.0, detail=9.0, strength=0.30, distance=0.022, base_rough=0.84)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.028, 0.14, 0.045, 1.0), (0.095, 0.28, 0.068, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mats["moss"] = mat

    # 12. Warm Storybook Timber & Dark Walnut Timber & Cedar Shingles
    mat, nodes, links, bsdf, _ = _new_mat("Warm_Timber")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=18.0, detail=9.0, strength=0.22, distance=0.018, rough_var=0.12, base_rough=0.60)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.20, 0.105, 0.045, 1.0), (0.38, 0.21, 0.095, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mats["warm_timber"] = mat

    mat, nodes, links, bsdf, _ = _new_mat("Dark_Timber")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=20.0, detail=8.0, strength=0.18, distance=0.016, rough_var=0.10, base_rough=0.52)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.075, 0.038, 0.018, 1.0), (0.155, 0.082, 0.038, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mats["dark_timber"] = mat

    mat, nodes, links, bsdf, _ = _new_mat("Cedar_Shingle")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=16.0, detail=8.0, strength=0.24, distance=0.02, rough_var=0.14, base_rough=0.64)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.24, 0.092, 0.036, 1.0), (0.44, 0.185, 0.075, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mats["shingle"] = mat

    # 13. Rich Weathered Storybook Stone Masonry (warmer-cooler multi-scale Voronoi + Noise!)
    mat, nodes, links, bsdf, _ = _new_mat("Tower_Stone")
    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-600, 120)
    vor.inputs["Scale"].default_value = 5.5
    vor.feature = "DISTANCE_TO_EDGE"
    links.new(tc.outputs["Object"], vor.inputs["Vector"])

    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, -140)
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.68
    links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Mix stone color variation with subtle darker mortar crevices
    mix_col = _mix_color(nodes, links, noise.outputs["Fac"], (0.20, 0.185, 0.175, 1.0), (0.40, 0.365, 0.315, 1.0), loc=(-320, 180))
    mr_mortar = nodes.new("ShaderNodeMapRange")
    mr_mortar.location = (-360, -40)
    mr_mortar.inputs["From Min"].default_value = 0.0
    mr_mortar.inputs["From Max"].default_value = 0.11
    mr_mortar.inputs["To Min"].default_value = 0.55
    mr_mortar.inputs["To Max"].default_value = 1.0
    links.new(vor.outputs["Distance"], mr_mortar.inputs["Value"])

    mix_final = nodes.new("ShaderNodeMix")
    mix_final.data_type = "RGBA"
    mix_final.blend_type = "MULTIPLY"
    mix_final.location = (-80, 160)
    mix_final.inputs[0].default_value = 0.85
    links.new(mix_col.outputs[2], mix_final.inputs[6])
    links.new(mr_mortar.outputs["Result"], mix_final.inputs[7])
    links.new(mix_final.outputs[2], bsdf.inputs["Base Color"])

    bump1 = nodes.new("ShaderNodeBump")
    bump1.location = (-220, -220)
    bump1.inputs["Strength"].default_value = 0.36
    bump1.inputs["Distance"].default_value = 0.03
    links.new(noise.outputs["Fac"], bump1.inputs["Height"])

    bump2 = nodes.new("ShaderNodeBump")
    bump2.location = (-20, -220)
    bump2.inputs["Strength"].default_value = 0.34
    bump2.inputs["Distance"].default_value = 0.025
    links.new(mr_mortar.outputs["Result"], bump2.inputs["Height"])
    links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.78
    mats["stone"] = mat

    # Wet Dark Mossy Brook River Rock
    mat, nodes, links, bsdf, _ = _new_mat("River_Rock")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=16.0, detail=9.0, strength=0.34, distance=0.03, rough_var=0.18, base_rough=0.40)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.075, 0.095, 0.092, 1.0), (0.175, 0.20, 0.175, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Coat Weight"].default_value = 0.38
    bsdf.inputs["Coat Roughness"].default_value = 0.18
    mats["river_rock"] = mat

    # Warm Cream Aged Lime Plaster
    mat, nodes, links, bsdf, _ = _new_mat("Warm_Plaster")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=16.0, detail=8.0, strength=0.18, distance=0.016, base_rough=0.80)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.64, 0.56, 0.44, 1.0), (0.82, 0.74, 0.60, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mats["plaster"] = mat

    # 14. Midnight-Blue Slate Conical Spire Shingles
    for idx, (sname, c1, c2) in enumerate([
        ("Midnight_Slate_A", (0.038, 0.074, 0.19, 1.0), (0.082, 0.155, 0.35, 1.0)),
        ("Midnight_Slate_B", (0.025, 0.050, 0.135, 1.0), (0.062, 0.118, 0.26, 1.0)),
    ]):
        mat, nodes, links, bsdf, _ = _new_mat(sname)
        _, noise = _add_noise_bump(nodes, links, bsdf, scale=18.0, detail=7.0, strength=0.18, distance=0.016, rough_var=0.12, base_rough=0.34)
        mix = _mix_color(nodes, links, noise.outputs["Fac"], c1, c2)
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Coat Weight"].default_value = 0.38
        bsdf.inputs["Coat Roughness"].default_value = 0.18
        mats[f"slate_{idx}"] = mat

    # 15. Wrought Iron & Hemp Rope
    mat, nodes, links, bsdf, _ = _new_mat("Wrought_Iron")
    _add_noise_bump(nodes, links, bsdf, scale=32.0, detail=6.0, strength=0.10, distance=0.008, base_rough=0.40)
    bsdf.inputs["Base Color"].default_value = (0.045, 0.048, 0.058, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.90
    mats["iron"] = mat

    mat, nodes, links, bsdf, _ = _new_mat("Hemp_Rope")
    _add_noise_bump(nodes, links, bsdf, scale=48.0, detail=8.0, strength=0.28, distance=0.015, base_rough=0.88)
    bsdf.inputs["Base Color"].default_value = (0.50, 0.38, 0.21, 1.0)
    mats["rope"] = mat

    # 17. Warm Honey-Amber Lantern & Window Glow (Tuned for AgX so it stays RICH AMBER-GOLD instead of clipping pure white!)
    mat, nodes, links, bsdf, _ = _new_mat("Warm_Lantern_Glow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.66, 0.20, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.54, 0.12, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 6.2
    mats["lantern_glow"] = mat

    mat, nodes, links, bsdf, _ = _new_mat("Warm_Window_Glow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.68, 0.24, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.58, 0.16, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 3.4
    mats["window_glow"] = mat

    mat, nodes, links, bsdf, _ = _new_mat("Clear_Window_Glass")
    bsdf.inputs["Base Color"].default_value = (0.96, 0.96, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Transmission Weight"].default_value = 0.94
    bsdf.inputs["Alpha"].default_value = 0.18
    mats["clear_glass"] = mat

    mat, nodes, links, bsdf, _ = _new_mat("Warm_Interior_Wall")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.36, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.75
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.58, 0.18, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.35
    mats["interior_wall"] = mat

    # 18. Miniature Colored Book Spines Palette
    spine_specs = [
        ("Book_Crimson", (0.50, 0.05, 0.06, 1.0)),
        ("Book_Navy", (0.05, 0.13, 0.34, 1.0)),
        ("Book_Emerald", (0.04, 0.26, 0.14, 1.0)),
        ("Book_Ochre", (0.62, 0.40, 0.07, 1.0)),
        ("Book_Plum", (0.28, 0.08, 0.26, 1.0)),
        ("Book_Cream", (0.74, 0.64, 0.48, 1.0)),
    ]
    mats["mini_books"] = []
    for bname, col in spine_specs:
        mat, nodes, links, bsdf, _ = _new_mat(bname)
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.46
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = 0.24
        mats["mini_books"].append(mat)

    # 19. Origami Paper Cranes
    mat, nodes, links, bsdf, _ = _new_mat("Origami_Paper")
    _add_noise_bump(nodes, links, bsdf, scale=60.0, detail=4.0, strength=0.04, distance=0.004, base_rough=0.50)
    bsdf.inputs["Base Color"].default_value = (0.96, 0.90, 0.76, 1.0)
    bsdf.inputs["Subsurface Weight"].default_value = 0.26
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.88, 0.64, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.28
    mats["origami"] = mat

    # 20. Warm Golden Magic Firefly Motes (Rich Honey-Gold — ZERO harsh white clipping under AgX!)
    mat, nodes, links, bsdf, _ = _new_mat("Magic_Firefly_Mat")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.68, 0.18, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.56, 0.10, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 5.4
    mats["firefly"] = mat

    # 21. Signboard Plaque
    mat, nodes, links, bsdf, _ = _new_mat("Signboard_Plaque_Mat")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = _load_image("signboard_plaque.png")
    tex.location = (-280, 180)
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.36
    bsdf.inputs["Roughness"].default_value = 0.36
    mats["signboard"] = mat

    # 22. Deep Sapphire Telescope Lens
    mat, nodes, links, bsdf, _ = _new_mat("Telescope_Lens")
    bsdf.inputs["Base Color"].default_value = (0.06, 0.22, 0.68, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["Metallic"].default_value = 0.35
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    bsdf.inputs["Emission Color"].default_value = (0.14, 0.44, 0.96, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.65
    mats["lens"] = mat

    # 23. Velvet Armchair, Brick Chimney & Rich Red Mushroom Caps
    mat, nodes, links, bsdf, _ = _new_mat("Velvet_Armchair")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.09, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Sheen Weight"].default_value = 0.85
    mats["velvet"] = mat

    mat, nodes, links, bsdf, _ = _new_mat("Brick_Chimney")
    _, noise = _add_noise_bump(nodes, links, bsdf, scale=24.0, detail=8.0, strength=0.26, distance=0.016, base_rough=0.82)
    mix = _mix_color(nodes, links, noise.outputs["Fac"], (0.34, 0.11, 0.065, 1.0), (0.50, 0.18, 0.10, 1.0))
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mats["brick"] = mat

    mat, nodes, links, bsdf, _ = _new_mat("Mushroom_Cap")
    bsdf.inputs["Base Color"].default_value = (0.68, 0.10, 0.055, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Emission Color"].default_value = (0.85, 0.24, 0.07, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.26
    mats["mushroom"] = mat

    return mats
