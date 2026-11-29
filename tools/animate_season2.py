"""Animate and render 30fps dynamic showcase sequences for the 6 Season-2 Blender 5.2 dioramas.

Strict Quiet Mode:
- Cycles OPTIX GPU + GPU OpenImageDenoise (denoising_use_gpu = True)
- Fixed Blender CPU threads = 3 (paired with PowerShell BelowNormal + 4-core affinity 0x0F)
- Brief 0.12s per-frame breather in full mode so fan acoustics remain calm.
"""
import os
import sys
import math
import time
import random
import argparse
from collections import deque
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND_MAP = {
    "06_sakura":     os.path.join(_REPO_ROOT, "scenes", "07_sakura_crossing", "sakura_crossing.blend"),
    "07_onsen":      os.path.join(_REPO_ROOT, "scenes", "14_snow_onsen", "snow_onsen.blend"),
    "08_jiangnan":   os.path.join(_REPO_ROOT, "scenes", "09_jiangnan_teahouse", "jiangnan_teahouse.blend"),
    "09_steampunk":  os.path.join(_REPO_ROOT, "scenes", "15_steampunk_dome", "steampunk_greenhouse.blend"),
    "10_deepsea":    os.path.join(_REPO_ROOT, "scenes", "16_deepsea_dome", "deepsea_dome.blend"),
    "11_clocktower": os.path.join(_REPO_ROOT, "scenes", "11_clocktower_tram", "european_clocktower.blend"),
}


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def configure_optix_anim(res=1080, samples=36, persistent=True):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.022
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        pass
    try:
        # Keep OIDN denoising on RTX GPU Tensor Cores instead of spiking CPU fans!
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass

    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.use_persistent_data = persistent

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            found = False
            for d in prefs.devices:
                if d.type == backend:
                    d.use = True
                    found = True
                else:
                    d.use = False
            if found:
                print(f"[Cycles] Active GPU backend: {backend} + GPU OIDN (threads=3)")
                break
        except Exception:
            continue

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"


def aim_camera(cam, loc, target):
    cam.location = Vector(loc)
    direction = (Vector(target) - Vector(loc)).normalized()
    if cam.rotation_mode == "QUATERNION":
        cam.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    else:
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def make_orbit_updater(cam, target, deg_span=7.0, dz_span=-0.38, zoom_ratio=0.955, r_start_mult=1.0):
    """Smooth ease-in-out parallax camera orbit supporting BOTH ORTHO and PERSP cameras."""
    tgt = Vector(target)
    base_off = cam.location.copy() - tgt
    base_r = math.hypot(base_off.x, base_off.y) * r_start_mult
    base_ang = math.atan2(base_off.y, base_off.x)
    base_z = base_off.z * r_start_mult
    is_ortho = (cam.data.type == "ORTHO")
    base_scale = (cam.data.ortho_scale * r_start_mult) if is_ortho else cam.data.lens

    def update(u):
        s = smoothstep(u)
        ang = base_ang + math.radians(-deg_span + 2.0 * deg_span * s)
        z = base_z + dz_span * math.sin(s * math.pi)
        if is_ortho:
            r = base_r
            cam.data.ortho_scale = base_scale * (1.0 - (1.0 - zoom_ratio) * s)
        else:
            # Gentle radial pull-in for PERSP cameras
            r = base_r * (1.0 - (1.0 - zoom_ratio) * s)
        loc = Vector((tgt.x + r * math.cos(ang), tgt.y + r * math.sin(ang), tgt.z + z))
        aim_camera(cam, loc, tgt)

    return update


def parent_group_to_pivot(objs, pivot_loc, name, col):
    """Attach a group of objects (meshes & lights) cleanly to a rigid-body Empty pivot."""
    pivot = bpy.data.objects.new(name, None)
    pivot.location = Vector(pivot_loc)
    col.objects.link(pivot)
    bpy.context.view_layer.update()
    inv = pivot.matrix_world.inverted()
    for ob in objs:
        if ob is None or ob == pivot:
            continue
        ob.parent = pivot
        ob.matrix_parent_inverse = inv.copy()
    return pivot


def get_mesh_islands_bmesh(mesh):
    """Return list of vertex-index lists for connected mesh islands."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    visited = [False] * len(bm.verts)
    islands = []
    for v in bm.verts:
        if visited[v.index]:
            continue
        q = deque([v])
        visited[v.index] = True
        comp = []
        while q:
            cur = q.popleft()
            comp.append(cur.index)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if not visited[nb.index]:
                    visited[nb.index] = True
                    q.append(nb)
        islands.append(comp)
    bm.free()
    return islands


def make_emissive_mat(name, col_rgb, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col_rgb, 1.0)
    b.inputs["Roughness"].default_value = 0.20
    b.inputs["Emission Color"].default_value = (*col_rgb, 1.0)
    b.inputs["Emission Strength"].default_value = strength
    return m


def set_emissive(mat, val):
    mat.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = val


# ==============================================================================
# SCENE 06: 樱花铁道平交道与复古电车
# (Gliding Retro Tram + Alternating Flashing Crossing Lamps + 120 Falling Sakura Petals + Canopy Breeze)
# ==============================================================================
def setup_06_sakura(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero_Iso"]
    scene.camera = cam
    cam.data.ortho_scale = 19.2  # Slight extra headroom for lush sakura crown + tram sweep
    cam_update = make_orbit_updater(cam, (0.05, 0.15, 2.75), deg_span=7.2, dz_span=-0.35, zoom_ratio=0.955)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Retro Tram + Pantograph + Tram Lights gliding smoothly along -X across the level crossing!
    tram_objs = [
        ob for ob in bpy.data.objects
        if ob.name.startswith("Tram_") or ob.name.startswith("Panto_")
        or ob.name in ("Light_Tram_IntL", "Light_Tram_IntR", "Light_Tram_Head")
    ]
    # Measure exact tram world X bounds so it NEVER clips off the diorama track edges [-5.75, +5.75]!
    min_x, max_x = 1e9, -1e9
    for ob in tram_objs:
        if ob.type == "MESH":
            for c in ob.bound_box:
                wx = (ob.matrix_world @ Vector(c)).x
                min_x = min(min_x, wx)
                max_x = max(max_x, wx)
    # Safe travel range along -X: start slightly right of original pose -> glide across crossing!
    dx_start = min(0.55, 5.68 - max_x)
    dx_end = max(-3.85, -5.58 - min_x)
    print(f"[06_sakura] Tram X bounds=({min_x:.2f}, {max_x:.2f}) -> dx: {dx_start:+.2f} -> {dx_end:+.2f}")
    tram_base = [(ob, ob.location.copy()) for ob in tram_objs]

    # 2. Dedicated cloned materials for alternating twin crimson crossing warning lamps (NEVER mutate shared mat!)
    mat_lamp_a = make_emissive_mat("Anim_CrossLamp_A", (1.0, 0.08, 0.05), 14.0)
    mat_lamp_b = make_emissive_mat("Anim_CrossLamp_B", (1.0, 0.08, 0.05), 0.15)
    for lname, m_use in [
        ("Crossing_FL_LampLens_0", mat_lamp_a),
        ("Crossing_FL_LampLens_1", mat_lamp_b),
        ("Crossing_BR_LampLens_0", mat_lamp_b),
        ("Crossing_BR_LampLens_1", mat_lamp_a),
    ]:
        ob = bpy.data.objects.get(lname)
        if ob and ob.type == "MESH":
            ob.data = ob.data.copy()
            ob.data.materials.clear()
            ob.data.materials.append(m_use)

    mat_arrow = make_emissive_mat("Anim_CrossArrow", (1.0, 0.42, 0.06), 10.0)
    for aname in ("Crossing_FL_ArrowGlow", "Crossing_BR_ArrowGlow"):
        ob = bpy.data.objects.get(aname)
        if ob and ob.type == "MESH":
            ob.data = ob.data.copy()
            ob.data.materials.clear()
            ob.data.materials.append(mat_arrow)

    l_red_fl = bpy.data.objects.get("Light_Cross_RedFL")
    l_red_br = bpy.data.objects.get("Light_Cross_RedBR")
    fl_loc0 = l_red_fl.location.copy() if l_red_fl else None
    br_loc0 = l_red_br.location.copy() if l_red_br else None

    # 3. 120 Sculpted Notched 3D Sakura Petals swirling down on the spring breeze!
    bm_p = bmesh.new()
    # Delicate heart-notched sakura petal silhouette (~0.11m stylized miniature scale)
    pts_p = [
        (0.00, 0.00, 0.00), (-0.42, 0.34, 0.04), (-0.46, 0.78, 0.08),
        (-0.18, 1.00, 0.09), (0.00, 0.78, 0.04), (0.18, 1.00, 0.09),
        (0.46, 0.78, 0.08), (0.42, 0.34, 0.04),
    ]
    vs = [bm_p.verts.new(Vector(p) * 0.145) for p in pts_p]
    bm_p.faces.new((vs[0], vs[1], vs[2], vs[3]))
    bm_p.faces.new((vs[0], vs[3], vs[4], vs[5]))
    bm_p.faces.new((vs[0], vs[5], vs[6], vs[7]))
    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)

    petal_mat_light = bpy.data.materials.new("Anim_SakuraPetal_Light")
    petal_mat_light.use_nodes = True
    bs = petal_mat_light.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (1.0, 0.74, 0.84, 1.0)
    bs.inputs["Roughness"].default_value = 0.42
    bs.inputs["Emission Color"].default_value = (1.0, 0.76, 0.86, 1.0)
    bs.inputs["Emission Strength"].default_value = 0.22

    petal_mat_pink = bpy.data.materials.new("Anim_SakuraPetal_Pink")
    petal_mat_pink.use_nodes = True
    bs2 = petal_mat_pink.node_tree.nodes.get("Principled BSDF")
    bs2.inputs["Base Color"].default_value = (0.98, 0.52, 0.68, 1.0)
    bs2.inputs["Roughness"].default_value = 0.45
    bs2.inputs["Emission Color"].default_value = (0.98, 0.56, 0.70, 1.0)
    bs2.inputs["Emission Strength"].default_value = 0.18

    me_p1 = bpy.data.meshes.new("AnimSakuraPetal_Light")
    bm_p.to_mesh(me_p1)
    me_p2 = me_p1.copy()
    me_p2.name = "AnimSakuraPetal_Pink"
    bm_p.free()
    me_p1.materials.append(petal_mat_light)
    me_p2.materials.append(petal_mat_pink)

    rng = random.Random(202606)
    petals = []
    for i in range(120):
        ob = bpy.data.objects.new(f"FallingSakura_{i}", me_p1 if rng.random() < 0.65 else me_p2)
        ob.visible_shadow = False
        col_anim.objects.link(ob)
        x0 = rng.uniform(-4.4, 5.2)
        y0 = rng.uniform(-3.8, 4.8)
        z_top = rng.uniform(5.2, 8.2)
        z_bot = rng.uniform(0.18, 0.65)
        phase = rng.uniform(0.0, 1.0)
        cycles = rng.choice([1.0, 1.0, 2.0])
        sax = rng.uniform(0.42, 1.05)
        say = rng.uniform(0.35, 0.90)
        sf = rng.uniform(1.8, 3.2)
        wx = rng.uniform(-1.90, -0.85)
        wy = rng.uniform(-1.45, -0.55)
        sc = rng.uniform(0.78, 1.30)
        r0 = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
        rspd = (rng.uniform(2.0, 5.0), rng.uniform(1.8, 4.5), rng.uniform(2.5, 5.5))
        petals.append((ob, x0, y0, z_top, z_bot, phase, cycles, sax, say, sf, wx, wy, sc, r0, rspd))

    # 4. Sakura canopy spray breeze sway
    sprays = []
    for ob in bpy.data.objects:
        if ob.name.startswith("SakuraCloud_"):
            sprays.append((ob, ob.location.copy(), ob.rotation_euler.copy(), ob.location.x * 0.45 + ob.location.y * 0.38))

    sun = bpy.data.objects.get("Sun_SpringKey")
    sun_rot0 = sun.rotation_euler.copy() if sun else None

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Smooth tram glide across level crossing with subtle rail suspension micro-bounce!
        dx_t = dx_start + (dx_end - dx_start) * u
        rail_dz = 0.005 * math.sin(t * 16.0)
        for ob, loc0 in tram_base:
            ob.location = (loc0.x + dx_t, loc0.y, loc0.z + rail_dz)

        # Authentic Fumikiri alternating twin crimson flashing lights (1.1 Hz alternating)
        phase_a = (int(t * 2.2) % 2) == 0
        set_emissive(mat_lamp_a, 15.0 if phase_a else 0.12)
        set_emissive(mat_lamp_b, 0.12 if phase_a else 15.0)
        set_emissive(mat_arrow, 9.5 + 3.0 * math.sin(t * 12.0))
        if l_red_fl and fl_loc0:
            l_red_fl.location = (fl_loc0.x + (-0.24 if phase_a else 0.24), fl_loc0.y, fl_loc0.z)
            l_red_fl.data.energy = 48.0 if phase_a else 44.0
        if l_red_br and br_loc0:
            l_red_br.location = (br_loc0.x + (0.24 if phase_a else -0.24), br_loc0.y, br_loc0.z)
            l_red_br.data.energy = 40.0 if not phase_a else 36.0

        # Falling sakura blizzard petals
        for (ob, x0, y0, z_top, z_bot, ph, cyc, sax, say, sf, wx, wy, sc, r0, rspd) in petals:
            p = (ph + u * cyc) % 1.0
            z = z_top - p * (z_top - z_bot)
            ang = p * sf * math.tau + ph * 6.28
            ob.location = (
                x0 + wx * p + sax * math.sin(ang),
                y0 + wy * p + say * math.cos(ang * 0.85),
                z,
            )
            ob.rotation_euler = (
                r0[0] + rspd[0] * t + 0.6 * math.sin(ang),
                r0[1] + rspd[1] * t + 0.6 * math.cos(ang),
                r0[2] + rspd[2] * t,
            )
            fade = min(1.0, p / 0.08) * min(1.0, (1.0 - p) / 0.10)
            s = sc * fade
            ob.scale = (s, s, s)

        # Gentle spring breeze through sakura sprays
        for ob, loc0, rot0, ph in sprays:
            w = math.sin(t * 2.4 + ph) + 0.4 * math.sin(t * 4.2 - ph * 1.2)
            ob.location = (loc0.x + 0.036 * w, loc0.y + 0.028 * w, loc0.z + 0.014 * math.cos(t * 2.1 + ph))
            ob.rotation_euler = (rot0.x + 0.038 * w, rot0.y - 0.035 * w, rot0.z + 0.022 * w)

        if sun and sun_rot0:
            sun.rotation_euler = (sun_rot0.x + math.radians(1.2 * math.sin(u * math.pi)), sun_rot0.y, sun_rot0.z + math.radians(3.0 * (u - 0.5)))

    return update


# ==============================================================================
# SCENE 07: 雪夜温泉旅馆与竹林风吕
# (Drifting Midnight Snowflakes + Rising Hot-Spring Steam + Thermal Ripples & Bobbing Sake Tray + Snowy Bamboo Breeze)
# ==============================================================================
def setup_07_onsen(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero"]
    scene.camera = cam
    cam_update = make_orbit_updater(cam, (0.18, 0.35, 1.95), deg_span=6.6, dz_span=-0.30, zoom_ratio=0.962, r_start_mult=1.04)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Replace static Winter_Falling_Snowflakes with 255 organically drifting falling snowflakes!
    old_snow = bpy.data.objects.get("Winter_Falling_Snowflakes")
    snow_mat = None
    if old_snow:
        if old_snow.data.materials:
            snow_mat = old_snow.data.materials[0]
        old_snow.hide_render = True
        old_snow.hide_viewport = True

    if snow_mat is None:
        snow_mat = make_emissive_mat("Anim_Snowflake", (0.90, 0.95, 1.0), 1.4)

    bm_sf = bmesh.new()
    bmesh.ops.create_icosphere(bm_sf, subdivisions=1, radius=0.024)
    for v in bm_sf.verts:
        v.co.z *= 0.45
    sf_mesh = bpy.data.meshes.new("AnimSnowflake_Unit")
    bm_sf.to_mesh(sf_mesh)
    bm_sf.free()
    sf_mesh.materials.append(snow_mat)

    rng = random.Random(202607)
    flakes = []
    attempts = 0
    while len(flakes) < 255 and attempts < 2400:
        attempts += 1
        x0 = rng.uniform(-5.8, 5.6)
        y0 = rng.uniform(-5.8, 5.6)
        # Keep snow outdoors (clear of Ryokan interior)
        if 0.55 < x0 < 5.05 and 0.80 < y0 < 4.90:
            continue
        z_top = rng.uniform(5.6, 8.6)
        z_bot = rng.uniform(0.35, 1.05)
        ob = bpy.data.objects.new(f"FallSnow_{len(flakes)}", sf_mesh)
        ob.visible_shadow = False
        col_anim.objects.link(ob)
        flakes.append((
            ob, x0, y0, z_top, z_bot,
            rng.uniform(0.0, 1.0), rng.choice([1.0, 1.0, 1.5]),
            rng.uniform(0.28, 0.65), rng.uniform(1.2, 2.2),
            rng.uniform(-0.85, -0.25), rng.uniform(-0.75, -0.20),
            rng.uniform(0.68, 1.32),
        ))

    # 2. Rising & curling translucent volumetric steam plumes above hot spring!
    steam_objs = []
    for ob in bpy.data.objects:
        if ob.name.startswith("Steam_Plume_"):
            steam_objs.append((ob, ob.location.copy(), ob.scale.copy(), ob.rotation_euler.copy(), rng.uniform(0.0, math.tau)))

    # 3. Thermal ripples on Onsen_HotSpring_Water top surface (z > -0.15)
    water = bpy.data.objects.get("Onsen_HotSpring_Water")
    water_base = None
    water_top_idx = []
    if water and water.type == "MESH":
        water_base = [0.0] * (len(water.data.vertices) * 3)
        water.data.vertices.foreach_get("co", water_base)
        for i in range(len(water_base) // 3):
            if water_base[3 * i + 2] > -0.15:
                water_top_idx.append(i)

    # 4. Gently bobbing & rocking Floating Sake Tray assembly around (-1.62, -2.28, 0.0)!
    sake_names = [
        "Floating_Sake_Tray", "Floating_Sake_Tokkuri", "Floating_Sake_Ribbon",
        "Floating_Sake_Cups", "Floating_Sake_Liquid",
    ]
    sake_objs = [bpy.data.objects.get(n) for n in sake_names if n in bpy.data.objects]
    sake_pivot = parent_group_to_pivot(sake_objs, (-1.62, -2.28, 0.0), "Anim_SakeTray_Pivot", col_anim)

    # 5. Shishi-odoshi splash foam shimmer
    splash_foam = bpy.data.objects.get("ShishiOdoshi_Splash_Foam")
    splash_loc0 = splash_foam.location.copy() if splash_foam else None

    # 6. Synced snow-laden bamboo grove & crimson maple winter breeze sway (identical displacement field keeps snow locked!)
    breeze_objs = []
    for bname in (
        "Bamboo_Grove_Stalks", "Bamboo_Grove_Nodes", "Bamboo_Grove_Leaves", "Bamboo_Grove_SnowTufts",
        "Winter_Maple_CrimsonLeaves", "Winter_Trees_SnowCaps",
    ):
        ob = bpy.data.objects.get(bname)
        if ob and ob.type == "MESH":
            co = [0.0] * (len(ob.data.vertices) * 3)
            ob.data.vertices.foreach_get("co", co)
            breeze_objs.append((ob, co))

    # 7. Warm candle, lantern & underwater aqua breathing
    warm_lights = [
        (bpy.data.objects[n], bpy.data.objects[n].data.energy)
        for n in (
            "Light_WashiLantern_0", "Light_WashiLantern_1", "Light_WashiLantern_2",
            "Light_StoneLantern_0", "Light_StoneLantern_1",
            "Light_1F_Veranda_Spill", "Light_1F_PoolSide_Spill",
        )
        if n in bpy.data.objects
    ]
    aqua_lights = [
        (bpy.data.objects[n], bpy.data.objects[n].data.energy)
        for n in ("Light_Pool_Underwater_Main", "Light_Pool_Underwater_Cove", "Light_Steam_AquaLift_C")
        if n in bpy.data.objects
    ]

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Falling snowflakes
        for (ob, x0, y0, z_top, z_bot, ph, cyc, sway_a, sf, wx, wy, sc) in flakes:
            p = (ph + u * cyc) % 1.0
            z = z_top - p * (z_top - z_bot)
            ang = p * sf * math.tau + ph * 6.28
            ob.location = (x0 + wx * p + sway_a * math.sin(ang), y0 + wy * p + sway_a * 0.8 * math.cos(ang), z)
            fade = min(1.0, p / 0.10) * min(1.0, (1.0 - p) / 0.12)
            s = sc * fade
            ob.scale = (s, s, s)

        # Rising & billowing thermal steam plumes
        for idx, (ob, loc0, sc0, rot0, ph) in enumerate(steam_objs):
            # Continuous slow upward drift + rhythmic billow stretch
            drift_z = 0.28 * math.sin(t * 1.15 + ph) + 0.14 * math.sin(t * 2.1 + idx)
            drift_x = 0.16 * math.sin(t * 0.95 + ph * 1.3)
            drift_y = 0.12 * math.cos(t * 0.85 + ph)
            ob.location = (loc0.x + drift_x, loc0.y + drift_y, loc0.z + drift_z)
            sx = sc0.x * (1.0 + 0.09 * math.sin(t * 1.4 + ph))
            sy = sc0.y * (1.0 + 0.09 * math.cos(t * 1.3 + ph))
            sz = sc0.z * (1.0 + 0.12 * math.sin(t * 1.15 + ph + 0.8))
            ob.scale = (sx, sy, sz)
            ob.rotation_euler = (rot0.x, rot0.y, rot0.z + 0.18 * math.sin(t * 0.7 + ph))

        # Concentric thermal ripples on hot-spring surface
        if water and water_base is not None:
            new_co = water_base.copy()
            for i in water_top_idx:
                bx, by, bz = water_base[3 * i], water_base[3 * i + 1], water_base[3 * i + 2]
                dist_sp = math.hypot(bx + 2.85, by + 1.25)
                rip = 0.011 * math.sin(dist_sp * 6.5 - t * 5.2) * math.exp(-dist_sp * 0.35)
                swell = 0.009 * math.sin(bx * 1.4 + by * 1.1 + t * 2.4)
                new_co[3 * i + 2] = bz + rip + swell
            water.data.vertices.foreach_set("co", new_co)
            water.data.update()

        # Bobbing floating sake tray
        sake_pivot.location = (-1.62 + 0.03 * math.sin(t * 1.1), -2.28 + 0.025 * math.cos(t * 0.9), 0.016 * math.sin(t * 2.4))
        sake_pivot.rotation_euler = (0.042 * math.sin(t * 2.1 + 0.5), 0.036 * math.cos(t * 1.9), 0.045 * math.sin(t * 0.85))

        if splash_foam and splash_loc0:
            splash_foam.location = (splash_loc0.x, splash_loc0.y, splash_loc0.z + 0.008 * math.sin(t * 9.0))

        # Synced winter breeze across bamboo grove & crimson maple (snow locked to foliage!)
        for ob, base_co in breeze_objs:
            new_co = base_co.copy()
            n_v = len(base_co) // 3
            for i in range(n_v):
                bx, by, bz = base_co[3 * i], base_co[3 * i + 1], base_co[3 * i + 2]
                if bz > 0.75:
                    h_fac = min(1.0, ((bz - 0.75) / 4.2) ** 1.45)
                    sw = 0.095 * h_fac * (math.sin(t * 1.9 + bx * 0.45 + by * 0.35) + 0.35 * math.sin(t * 3.5 + bx))
                    new_co[3 * i] = bx + sw
                    new_co[3 * i + 1] = by + sw * 0.65
            ob.data.vertices.foreach_set("co", new_co)
            ob.data.update()

        # Cozy lantern flicker & thermal turquoise shimmer
        for idx, (lo, e0) in enumerate(warm_lights):
            lo.data.energy = e0 * (1.0 + 0.10 * math.sin(t * 4.5 + idx * 1.6) + 0.04 * math.sin(t * 9.2 + idx))
        for idx, (lo, e0) in enumerate(aqua_lights):
            lo.data.energy = e0 * (1.0 + 0.11 * math.sin(t * 2.6 + idx * 1.1))

    return update


# ==============================================================================
# SCENE 08: 江南烟雨石拱桥与临水茶肆
# (Misty Spring Rain Sheets + Canal Rain Ripples + Rocking Wupeng Boat + Swaying Weeping Willow + Breathing Lanterns)
# ==============================================================================
def setup_08_jiangnan(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero"]
    scene.camera = cam
    cam_update = make_orbit_updater(cam, (0.25, -0.35, 1.95), deg_span=6.6, dz_span=-0.28, zoom_ratio=0.958, r_start_mult=1.055)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Replace static Atmosphere_Spring_Rain_Threads with 3 continuous fine misty spring-rain sheets!
    old_rain = bpy.data.objects.get("Atmosphere_Spring_Rain_Threads")
    rain_mat = None
    if old_rain:
        if old_rain.data.materials:
            rain_mat = old_rain.data.materials[0]
        old_rain.hide_render = True
        old_rain.hide_viewport = True

    if rain_mat is None:
        rain_mat = bpy.data.materials.new("Anim_JiangnanRain")
        rain_mat.use_nodes = True
        nt = rain_mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.82, 0.90, 0.94, 1.0)
        em.inputs["Strength"].default_value = 0.95
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = 0.16
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(em.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    rng = random.Random(202608)
    rain_sheets = []
    loop_h = 8.2
    for s_idx in range(3):
        bm = bmesh.new()
        for _ in range(110):
            rx = rng.uniform(-5.5, 5.5)
            ry = rng.uniform(-5.5, 5.5)
            rz = rng.uniform(0.35, loop_h)
            ln = rng.uniform(0.38, 0.78)
            rad = 0.0040
            dx, dy = -0.075 * ln, -0.045 * ln
            p0 = Vector((rx, ry, rz))
            p1 = Vector((rx + dx, ry + dy, rz - ln))
            for perp in (Vector((rad, -rad, 0)), Vector((rad, rad, 0))):
                v0 = bm.verts.new(p0 - perp)
                v1 = bm.verts.new(p0 + perp)
                v2 = bm.verts.new(p1 + perp)
                v3 = bm.verts.new(p1 - perp)
                bm.faces.new((v0, v1, v2, v3))
        me = bpy.data.meshes.new(f"MistRainSheet_{s_idx}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(rain_mat)
        ob = bpy.data.objects.new(f"MistRainSheet_{s_idx}", me)
        ob.visible_shadow = False
        col_anim.objects.link(ob)
        rain_sheets.append((ob, s_idx / 3.0))

    # 2. Delicate expanding concentric raindrop rings on the jade canal water surface!
    canal = bpy.data.objects.get("Canal_Jade_Water")
    canal_top_z = 0.0
    canal_base = None
    canal_top_idx = []
    if canal and canal.type == "MESH":
        canal_base = [0.0] * (len(canal.data.vertices) * 3)
        canal.data.vertices.foreach_get("co", canal_base)
        zs = [canal_base[3 * i + 2] for i in range(len(canal_base) // 3)]
        canal_top_z = max(zs) if zs else 0.0
        for i in range(len(canal_base) // 3):
            if canal_base[3 * i + 2] > canal_top_z - 0.12:
                canal_top_idx.append(i)

    rip_mat = bpy.data.materials.new("Anim_CanalRipple")
    rip_mat.use_nodes = True
    nt = rip_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.72, 0.86, 0.84, 1.0)
    em.inputs["Strength"].default_value = 0.32
    mix_r = nt.nodes.new("ShaderNodeMixShader")
    mix_r.inputs["Fac"].default_value = 0.16
    nt.links.new(tr.outputs["BSDF"], mix_r.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_r.inputs[2])
    nt.links.new(mix_r.outputs["Shader"], out.inputs["Surface"])

    bm_r = bmesh.new()
    segs = 28
    in_v, out_v = [], []
    for k in range(segs):
        a = k * math.tau / segs
        in_v.append(bm_r.verts.new((0.935 * math.cos(a), 0.935 * math.sin(a), 0.0)))
        out_v.append(bm_r.verts.new((1.000 * math.cos(a), 1.000 * math.sin(a), 0.0)))
    for k in range(segs):
        kn = (k + 1) % segs
        bm_r.faces.new((in_v[k], out_v[k], out_v[kn], in_v[kn]))
    rip_mesh = bpy.data.meshes.new("CanalRipple_Unit")
    bm_r.to_mesh(rip_mesh)
    bm_r.free()
    rip_mesh.materials.append(rip_mat)

    # Place ripples cleanly on open canal water (front & middle canal around bridge and boat)
    rip_spots = [
        (-3.6, -2.5), (-2.4, -3.1), (-1.4, -2.2), (-0.4, -2.8), (0.6, -2.1),
        (1.2, -3.3), (3.8, -2.4), (4.4, -3.5), (-4.2, -1.6), (-1.8, -3.8),
        (0.2, -3.7), (2.2, -1.8), (4.2, -1.5), (-3.1, -3.6),
    ]
    ripples = []
    for idx, (rx, ry) in enumerate(rip_spots):
        ob = bpy.data.objects.new(f"CanalRip_{idx}", rip_mesh)
        ob.location = (rx, ry, canal_top_z + 0.012)
        ob.visible_shadow = False
        col_anim.objects.link(ob)
        ripples.append((ob, rng.uniform(0.0, 1.0), rng.uniform(3.2, 5.2), rng.uniform(0.24, 0.42)))

    # 3. Gently bobbing & rocking Wupeng black-canopy boat assembly!
    boat_names = [
        "Wupeng_Boat_Hull", "Wupeng_Boat_Black_Canopy", "Wupeng_Boat_Woodwork",
        "Wupeng_Boat_Hardware", "Wupeng_Boat_TeaBasket", "Wupeng_Boat_Lantern",
        "Boat_Bow_Lantern_Light",
    ]
    boat_objs = [bpy.data.objects.get(n) for n in boat_names if n in bpy.data.objects]
    # Compute exact boat centroid for natural water-line rocking!
    hull = bpy.data.objects.get("Wupeng_Boat_Hull")
    if hull and hull.type == "MESH":
        bb = [hull.matrix_world @ Vector(c) for c in hull.bound_box]
        boat_center = sum(bb, Vector()) / 8.0
        boat_center.z = canal_top_z
    else:
        boat_center = Vector((2.7, -3.0, canal_top_z))
    boat_pivot = parent_group_to_pivot(boat_objs, boat_center, "Anim_WupengBoat_Pivot", col_anim)

    # 4. Graceful weeping willow fronds & bamboo leaves breeze sway!
    willow = bpy.data.objects.get("Hero_Weeping_Willow_Fronds")
    willow_base = None
    willow_z_max = 5.2
    if willow and willow.type == "MESH":
        willow_base = [0.0] * (len(willow.data.vertices) * 3)
        willow.data.vertices.foreach_get("co", willow_base)
        willow_z_max = max(willow_base[3 * i + 2] for i in range(len(willow_base) // 3))

    bamboo_objs = []
    for bname in ("Props_Bamboo_Leaves", "Props_Bamboo_Stalks"):
        ob = bpy.data.objects.get(bname)
        if ob and ob.type == "MESH":
            co = [0.0] * (len(ob.data.vertices) * 3)
            ob.data.vertices.foreach_get("co", co)
            bamboo_objs.append((ob, co))

    lotus_objs = [
        (bpy.data.objects[n], bpy.data.objects[n].location.copy())
        for n in ("Props_Canal_Lotus_Pads", "Props_Canal_Lotus_Buds")
        if n in bpy.data.objects
    ]

    # 5. Warm red palace lantern & boat bow lantern breathing
    lantern_lights = [
        (ob, ob.data.energy)
        for ob in bpy.data.objects
        if ob.type == "LIGHT" and ("Lantern" in ob.name or "Teahouse" in ob.name)
    ]

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Fine misty spring rain downward scroll
        for ob, ph in rain_sheets:
            p = (t * 0.95 + ph) % 1.0
            z_off = (0.5 - p) * loop_h * 0.72
            ob.location = (-0.065 * z_off, -0.040 * z_off, z_off)

        # Expanding canal raindrop ripples
        for ob, ph, cyc, rmax in ripples:
            p = (ph + u * cyc) % 1.0
            rad = 0.03 + p * rmax
            ob.scale = (rad, rad, 1.0)
            ob.hide_render = (p > 0.90)

        # Subtle canal surface ripples
        if canal and canal_base is not None:
            new_co = canal_base.copy()
            for i in canal_top_idx:
                bx, by, bz = canal_base[3 * i], canal_base[3 * i + 1], canal_base[3 * i + 2]
                dz = 0.014 * math.sin(bx * 1.4 - t * 2.6 + by * 0.8) + 0.008 * math.cos(bx * 2.3 + by * 1.9 + t * 3.1)
                new_co[3 * i + 2] = bz + dz
            canal.data.vertices.foreach_set("co", new_co)
            canal.data.update()

        # Gentle moored Wupeng boat rocking on rain-rippled canal
        boat_pivot.location = (
            boat_center.x + 0.045 * math.sin(t * 1.15),
            boat_center.y + 0.028 * math.cos(t * 0.95),
            boat_center.z + 0.032 * math.sin(t * 2.2),
        )
        boat_pivot.rotation_euler = (
            0.038 * math.sin(t * 2.0 + 0.6),
            0.025 * math.cos(t * 1.65),
            0.032 * math.sin(t * 0.9),
        )

        # Lyrical weeping willow curtain sway (anchored high at branches, flowing gracefully at lower tips!)
        if willow and willow_base is not None:
            w_co = willow_base.copy()
            for i in range(len(willow_base) // 3):
                bx, by, bz = willow_base[3 * i], willow_base[3 * i + 1], willow_base[3 * i + 2]
                hang = max(0.0, min(1.0, (willow_z_max - bz) / 3.4))
                w_fac = hang ** 1.35
                sw = 0.145 * w_fac * (math.sin(t * 2.0 + bx * 0.75 + by * 0.55) + 0.35 * math.sin(t * 3.6 - bz * 1.1))
                w_co[3 * i] = bx + sw
                w_co[3 * i + 1] = by + sw * 0.55
            willow.data.vertices.foreach_set("co", w_co)
            willow.data.update()

        # Bamboo breeze sway
        for ob, base_co in bamboo_objs:
            b_co = base_co.copy()
            for i in range(len(base_co) // 3):
                bx, by, bz = base_co[3 * i], base_co[3 * i + 1], base_co[3 * i + 2]
                if bz > 0.6:
                    hf = min(1.0, ((bz - 0.6) / 3.6) ** 1.4)
                    sw = 0.075 * hf * math.sin(t * 2.2 + bx * 0.6 + by * 0.5)
                    b_co[3 * i] = bx + sw
                    b_co[3 * i + 1] = by + sw * 0.5
            ob.data.vertices.foreach_set("co", b_co)
            ob.data.update()

        for fo, loc0 in lotus_objs:
            fo.location = (loc0.x, loc0.y, loc0.z + 0.015 * math.sin(t * 2.5))

        for idx, (lo, e0) in enumerate(lantern_lights):
            lo.data.energy = e0 * (1.0 + 0.10 * math.sin(t * 3.4 + idx * 1.4))

    return update


# ==============================================================================
# SCENE 09: 蒸汽朋克浮空温室与黄铜飞艇
# (6 Mathematically Meshing Gears + Bobbing Airship & Spinning Twin Propellers + Rising Steam + Clouds + Fireflies)
# ==============================================================================
def setup_09_steampunk(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero"]
    scene.camera = cam
    cam_update = make_orbit_updater(cam, (-0.78, -0.25, 1.50), deg_span=5.4, dz_span=-0.30, zoom_ratio=0.962, r_start_mult=1.065)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Exact 6 Mathematically Interlocking Clockwork Gears (from conservatory_gears.py!)
    plane_yaw = math.radians(-24.0)
    g1_world = Vector((-1.58, -0.78, 1.66))
    plane_rot = Matrix.Rotation(plane_yaw, 4, "Z")
    u_vec = plane_rot @ Vector((1, 0, 0))
    v_vec = Vector((0, 0, 1))
    axis_vec = (plane_rot @ Vector((0, 1, 0))).normalized()  # gear shaft axis (+Y in gear plane)

    m_mod = 0.048
    z1, z2, z3, z4, z5, z6 = 22, 16, 14, 12, 12, 10
    rp1, rp2, rp3, rp4, rp5, rp6 = [0.5 * m_mod * z for z in (z1, z2, z3, z4, z5, z6)]
    u1, v1 = 0.0, 0.0
    th12, th13, th24, th15, th26 = [math.radians(a) for a in (142.0, 60.0, -115.0, -38.0, 44.0)]
    u2, v2 = u1 + (rp1 + rp2) * math.cos(th12), v1 + (rp1 + rp2) * math.sin(th12)
    u3, v3 = u1 + (rp1 + rp3) * math.cos(th13), v1 + (rp1 + rp3) * math.sin(th13)
    u4, v4 = u2 + (rp2 + rp4) * math.cos(th24), v2 + (rp2 + rp4) * math.sin(th24)
    u5, v5 = u1 + (rp1 + rp5) * math.cos(th15), v1 + (rp1 + rp5) * math.sin(th15)
    u6, v6 = u2 + (rp2 + rp6) * math.cos(th26), v2 + (rp2 + rp6) * math.sin(th26)

    # Angular speed ratios relative to Gear 1 (+1.0): exact meshing opposite signs!
    # G1 (+1.0), G2 (-22/16), G3 (-22/14), G4 (+22/12), G5 (-22/12), G6 (+22/10)
    gear_centers = [
        (g1_world + u_vec * u1 + v_vec * v1, +1.0),
        (g1_world + u_vec * u2 + v_vec * v2, -z1 / z2),
        (g1_world + u_vec * u3 + v_vec * v3, -z1 / z3),
        (g1_world + u_vec * u4 + v_vec * v4, +z1 / z4),
        (g1_world + u_vec * u5 + v_vec * v5, -z1 / z5),
        (g1_world + u_vec * u6 + v_vec * v6, +z1 / z6),
    ]
    gear_mesh_map = {
        "Clockwork_GearsBrass":     [0, 5],  # G1 & G6
        "Clockwork_GearsIron":      [1, 4],  # G2 & G5
        "Clockwork_GearsCopper":    [2],     # G3
        "Clockwork_GearsBrassAged": [3],     # G4
    }
    gear_anim_data = []
    for gname, g_indices in gear_mesh_map.items():
        ob = bpy.data.objects.get(gname)
        if not (ob and ob.type == "MESH"):
            continue
        co = [0.0] * (len(ob.data.vertices) * 3)
        ob.data.vertices.foreach_get("co", co)
        assign = []
        n_v = len(co) // 3
        for i in range(n_v):
            pt = Vector((co[3 * i], co[3 * i + 1], co[3 * i + 2]))
            best_g = min(g_indices, key=lambda gi: (pt - gear_centers[gi][0]).length_squared)
            assign.append(best_g)
        gear_anim_data.append((ob, co, assign))

    # 2. Moored Striped Mini-Airship (Bobbing + Gentle Pitch/Roll + Spinning Twin Brass Propellers!)
    # Exact airship frame from airship_dock.py
    ship_c = Vector((-4.72, -3.12, 4.68))
    ship_yaw = math.radians(-14.0)
    ship_pitch = math.radians(4.5)
    ship_rot_mat = (Matrix.Rotation(ship_yaw, 3, "Z") @ Matrix.Rotation(-ship_pitch, 3, "Y"))
    ship_m = Matrix.Translation(ship_c) @ ship_rot_mat.to_4x4()
    gond_m = ship_m @ Matrix.Translation((0.05, 0.0, -1.48))
    ship_fwd = (ship_rot_mat @ Vector((1, 0, 0))).normalized()  # Propeller shaft axis!

    pod_centers = [
        gond_m @ Vector((-0.54, -0.72, 0.08)) - ship_fwd * 0.20,  # Starboard prop hub
        gond_m @ Vector((-0.54, +0.72, 0.08)) - ship_fwd * 0.20,  # Port prop hub
    ]

    # Pure airship objects (100% airship, zero dock geometry)
    pure_airship_names = [
        "Airship_StripedEnvelope", "Airship_LeatherHarness",
        "Airship_TailFinsCream", "Airship_TailFinsBurgundy",
    ]
    # Mixed dock + airship objects -> filter strictly by connected islands with min_z > 2.48!
    mixed_airship_names = [
        "Airship_MahoganyGondola", "Airship_BrassHardware",
        "Airship_IronHardware", "Airship_WarmPortholeGlow",
    ]

    airship_vert_groups = []  # (ob, base_co, airship_v_indices, prop_blade_info)
    for aname in pure_airship_names:
        ob = bpy.data.objects.get(aname)
        if ob and ob.type == "MESH":
            co = [0.0] * (len(ob.data.vertices) * 3)
            ob.data.vertices.foreach_get("co", co)
            airship_vert_groups.append((ob, co, list(range(len(co) // 3)), []))

    for aname in mixed_airship_names:
        ob = bpy.data.objects.get(aname)
        if not (ob and ob.type == "MESH"):
            continue
        co = [0.0] * (len(ob.data.vertices) * 3)
        ob.data.vertices.foreach_get("co", co)
        islands = get_mesh_islands_bmesh(ob.data)
        air_v = []
        prop_blades = []  # (pod_idx, vert_indices)
        for comp in islands:
            min_z = min(co[3 * vi + 2] for vi in comp)
            if min_z > 2.48:
                # Check if this island is one of the 8 propeller blades (8 verts per cube near pod_centers!)
                is_blade = False
                if aname == "Airship_BrassHardware" and len(comp) == 8:
                    cent = sum((Vector((co[3 * vi], co[3 * vi + 1], co[3 * vi + 2])) for vi in comp), Vector()) / len(comp)
                    for pidx, pc in enumerate(pod_centers):
                        d_vec = cent - pc
                        axial = abs(d_vec.dot(ship_fwd))
                        radial = (d_vec - ship_fwd * d_vec.dot(ship_fwd)).length
                        if axial < 0.08 and 0.14 < radial < 0.36:
                            prop_blades.append((pidx, comp))
                            is_blade = True
                            break
                if not is_blade:
                    air_v.extend(comp)
        print(f"[09_steampunk] {aname}: airship_verts={len(air_v)}, prop_blades={len(prop_blades)}")
        airship_vert_groups.append((ob, co, air_v, prop_blades))

    # Elastic Mooring Ropes & Rigging Cables (bottom pinned to dock bollards, top riding airship!)
    rope_obj = bpy.data.objects.get("Airship_MooringAndRiggingRopes")
    rope_base = None
    if rope_obj and rope_obj.type == "MESH":
        rope_base = [0.0] * (len(rope_obj.data.vertices) * 3)
        rope_obj.data.vertices.foreach_get("co", rope_base)

    l_gondola = bpy.data.objects.get("Light_Airship_Gondola")
    l_gond0 = l_gondola.location.copy() if l_gondola else None

    # 3. Animated Billowing Smokestack Steam Puffs (replace static Smokestack_SteamPuffs!)
    old_steam = bpy.data.objects.get("Smokestack_SteamPuffs")
    steam_mat = None
    if old_steam:
        if old_steam.data.materials:
            steam_mat = old_steam.data.materials[0]
        old_steam.hide_render = True
        old_steam.hide_viewport = True

    # Stack top coordinate from conservatory_gears.py:
    boiler_c = Vector((-3.14, 0.56, 1.38))
    b_fwd = Matrix.Rotation(math.radians(-26.0), 3, "Z") @ Vector((0, -1, 0))
    stack_xy = boiler_c - b_fwd * 0.48
    stack_origin = Vector((stack_xy.x, stack_xy.y, 5.72))

    bm_sp = bmesh.new()
    # Multi-lobed organic cloudlet puff (NOT a plain sphere!)
    for ox, oy, oz, rr in [(0, 0, 0, 1.0), (0.55, 0.2, 0.18, 0.72), (-0.42, -0.18, -0.12, 0.68), (0.15, -0.45, 0.22, 0.60)]:
        ret = bmesh.ops.create_icosphere(bm_sp, subdivisions=2, radius=rr)
        for v in ret["verts"]:
            v.co = Vector((v.co.x + ox, v.co.y + oy, v.co.z * 0.78 + oz))
    puff_me = bpy.data.meshes.new("AnimSteampunkSteamPuff")
    bm_sp.to_mesh(puff_me)
    bm_sp.free()
    puff_me.polygons.foreach_set("use_smooth", [True] * len(puff_me.polygons))
    if steam_mat:
        puff_me.materials.append(steam_mat)

    steam_puffs = []
    for k in range(6):
        ob = bpy.data.objects.new(f"AnimStackSteam_{k}", puff_me)
        ob.visible_shadow = False
        col_anim.objects.link(ob)
        steam_puffs.append((ob, k / 6.0, k * 1.15))

    # 4. Slowly drifting SkyIsland_CumulusClouds
    clouds = bpy.data.objects.get("SkyIsland_CumulusClouds")
    clouds_loc0 = clouds.location.copy() if clouds else None

    # 5. Twinkling & drifting Botanical_Fireflies (individual connected firefly islands!)
    fireflies = bpy.data.objects.get("Botanical_Fireflies")
    ff_base = None
    ff_islands = []
    rng = random.Random(202609)
    if fireflies and fireflies.type == "MESH":
        ff_base = [0.0] * (len(fireflies.data.vertices) * 3)
        fireflies.data.vertices.foreach_get("co", ff_base)
        for comp in get_mesh_islands_bmesh(fireflies.data):
            ff_islands.append((comp, rng.uniform(0, 6.28), rng.uniform(1.1, 2.3), rng.uniform(0.08, 0.18)))

    # 6. Boiler firebox & Aether crystal core breathing lights
    l_fire = bpy.data.objects.get("Light_Boiler_Firebox")
    fire_e0 = l_fire.data.energy if l_fire else 175.0
    l_aether = bpy.data.objects.get("Light_Aether_Core")
    aeth_e0 = l_aether.data.energy if l_aether else 210.0

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # 1. Exact meshing rotation for all 6 clockwork gears!
        w1 = 0.92 * t  # Main flywheel rotates ~264 deg over 5s, pinions spin faster in exact ratios!
        rot_mats = [Matrix.Rotation(w1 * spd_ratio, 3, axis_vec) for _, spd_ratio in gear_centers]
        for ob, base_co, assign in gear_anim_data:
            new_co = base_co.copy()
            for i, gi in enumerate(assign):
                c = gear_centers[gi][0]
                p = Vector((base_co[3 * i], base_co[3 * i + 1], base_co[3 * i + 2]))
                q = c + rot_mats[gi] @ (p - c)
                new_co[3 * i], new_co[3 * i + 1], new_co[3 * i + 2] = q.x, q.y, q.z
            ob.data.vertices.foreach_set("co", new_co)
            ob.data.update()

        # 2. Moored Airship buoyant bob/pitch + Rapidly Spinning Twin Brass Propellers!
        bob_z = 0.11 * math.sin(t * 1.65)
        bob_x = 0.035 * math.sin(t * 0.95)
        bob_y = 0.025 * math.cos(t * 1.15)
        air_disp = Vector((bob_x, bob_y, bob_z))
        # Subtle pitch/roll around ship_c
        air_rot = (
            Matrix.Rotation(math.radians(1.5 * math.sin(t * 1.35 + 0.6)), 3, ship_rot_mat @ Vector((0, 1, 0)))
            @ Matrix.Rotation(math.radians(1.1 * math.cos(t * 1.1)), 3, ship_fwd)
        )
        prop_rot_r = Matrix.Rotation(t * 15.0, 3, ship_fwd)
        prop_rot_l = Matrix.Rotation(-t * 15.0, 3, ship_fwd)  # Counter-rotating twin props!

        for ob, base_co, air_v, prop_blades in airship_vert_groups:
            new_co = base_co.copy()
            for vi in air_v:
                p = Vector((base_co[3 * vi], base_co[3 * vi + 1], base_co[3 * vi + 2]))
                q = ship_c + air_disp + air_rot @ (p - ship_c)
                new_co[3 * vi], new_co[3 * vi + 1], new_co[3 * vi + 2] = q.x, q.y, q.z
            for pidx, comp in prop_blades:
                pc = pod_centers[pidx]
                pr = prop_rot_r if pidx == 0 else prop_rot_l
                for vi in comp:
                    p = Vector((base_co[3 * vi], base_co[3 * vi + 1], base_co[3 * vi + 2]))
                    # First spin blade around pod hub, then ride the airship bob/pitch!
                    p_spun = pc + pr @ (p - pc)
                    q = ship_c + air_disp + air_rot @ (p_spun - ship_c)
                    new_co[3 * vi], new_co[3 * vi + 1], new_co[3 * vi + 2] = q.x, q.y, q.z
            ob.data.vertices.foreach_set("co", new_co)
            ob.data.update()

        if rope_obj and rope_base is not None:
            r_co = rope_base.copy()
            for i in range(len(rope_base) // 3):
                p = Vector((rope_base[3 * i], rope_base[3 * i + 1], rope_base[3 * i + 2]))
                w_r = max(0.0, min(1.0, (p.z - 0.85) / 1.95))
                if w_r > 0.0:
                    q_full = ship_c + air_disp + air_rot @ (p - ship_c)
                    q = p.lerp(q_full, w_r)
                    r_co[3 * i], r_co[3 * i + 1], r_co[3 * i + 2] = q.x, q.y, q.z
            rope_obj.data.vertices.foreach_set("co", r_co)
            rope_obj.data.update()

        if l_gondola and l_gond0:
            l_gondola.location = ship_c + air_disp + air_rot @ (l_gond0 - ship_c)

        # 3. Billowing rising smokestack steam puffs
        for ob, ph, rot_ph in steam_puffs:
            p = (ph + u * 1.35) % 1.0
            ob.location = (
                stack_origin.x + 1.95 * p + 0.16 * math.sin(p * 5.0 + rot_ph),
                stack_origin.y + 0.48 * p + 0.12 * math.cos(p * 4.5 + rot_ph),
                stack_origin.z + 1.70 * (p ** 0.85),
            )
            ob.rotation_euler = (0.2 * p, 0.3 * math.sin(t + rot_ph), rot_ph + p * 1.4)
            fade = min(1.0, p / 0.14) * min(1.0, (1.0 - p) / 0.25)
            rad = (0.10 + 0.19 * p) * fade
            ob.scale = (rad, rad, rad)

        # 4. Floating cumulus clouds drift
        if clouds and clouds_loc0:
            clouds.location = (
                clouds_loc0.x + 0.42 * math.sin(u * math.pi),
                clouds_loc0.y + 0.14 * math.sin(t * 0.7),
                clouds_loc0.z + 0.10 * math.sin(t * 1.05),
            )

        # 5. Magical conservatory fireflies drifting in glowing Lissajous paths
        if fireflies and ff_base is not None:
            f_co = ff_base.copy()
            for comp, ph, spd, amp in ff_islands:
                dx = amp * math.sin(t * spd + ph)
                dy = amp * math.cos(t * spd * 0.85 + ph * 1.3)
                dz = amp * 0.75 * math.sin(t * spd * 1.2 + ph * 0.7)
                for vi in comp:
                    f_co[3 * vi] = ff_base[3 * vi] + dx
                    f_co[3 * vi + 1] = ff_base[3 * vi + 1] + dy
                    f_co[3 * vi + 2] = ff_base[3 * vi + 2] + dz
            fireflies.data.vertices.foreach_set("co", f_co)
            fireflies.data.update()

        # 6. Lively boiler firebox flicker & serene Aether crystal pulse
        if l_fire:
            l_fire.data.energy = fire_e0 * (1.0 + 0.22 * math.sin(t * 8.5) + 0.12 * math.cos(t * 14.2))
        if l_aether:
            l_aether.data.energy = aeth_e0 * (1.0 + 0.18 * math.sin(t * 2.2))

    return update


# ==============================================================================
# SCENE 10: 深海玻璃穹顶观测站
# (6 Pulsing Bioluminescent Jellyfish + Hovering NEMO-02 Sub & Sweeping Searchlight + Rising Bubbles + Fish School + Ocean Surface Waves)
# ==============================================================================
def setup_10_deepsea(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero"]
    scene.camera = cam
    cam.data.ortho_scale = 20.8
    cam_update = make_orbit_updater(cam, (0.0, 0.0, 3.60), deg_span=7.0, dz_span=-0.38, zoom_ratio=0.955)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Six Pulsing Bioluminescent Jellyfish (+ synced point lights!)
    jelly_names = [
        "Jellyfish_Hero_Cyan", "Jellyfish_Hero_Coral", "Jellyfish_Hero_Violet",
        "Jellyfish_Upper_Cyan", "Jellyfish_Left_Violet", "Jellyfish_Back_Coral",
    ]
    jellies = []
    rng = random.Random(202610)
    for idx, jname in enumerate(jelly_names):
        ob = bpy.data.objects.get(jname)
        gl = bpy.data.objects.get(f"{jname}_Glow")
        if not (ob and ob.type == "MESH"):
            continue
        co = [0.0] * (len(ob.data.vertices) * 3)
        ob.data.vertices.foreach_get("co", co)
        center = gl.location.copy() if gl else sum((ob.matrix_world @ Vector(c) for c in ob.bound_box), Vector()) / 8.0
        jellies.append((
            ob, co, center, gl,
            gl.data.energy if gl else 65.0,
            idx * 1.05 + rng.uniform(0.0, 0.6),
            rng.uniform(2.1, 2.9),
        ))

    # 2. Hovering Canary-Yellow Mini-Submersible (NEMO-02) + Sweeping Searchlight Beam!
    sub_names = [
        "Mini_Submersible_NEMO2", "Sub_Acrylic_Bubble", "Sub_Cockpit_Dashboard",
        "Sub_Stencil_Port", "Sub_Stencil_Starboard", "Sub_Cockpit_WarmLight",
        "Sub_Searchlight_Beam", "Sub_Searchlight_Spot",
    ]
    sub_objs = [bpy.data.objects.get(n) for n in sub_names if n in bpy.data.objects]
    sub_main = bpy.data.objects.get("Mini_Submersible_NEMO2")
    if sub_main:
        bb = [sub_main.matrix_world @ Vector(c) for c in sub_main.bound_box]
        sub_pivot_pos = sum(bb, Vector()) / 8.0
    else:
        sub_pivot_pos = Vector((-3.2, -0.8, 3.0))
    sub_pivot = parent_group_to_pivot(sub_objs, sub_pivot_pos, "Anim_SubNemo_Pivot", col_anim)

    # 3. Continuously Rising Glossy Gas Bubble Columns (replace static Rising_Gas_Bubbles!)
    old_bub = bpy.data.objects.get("Rising_Gas_Bubbles")
    bub_mat = None
    if old_bub:
        if old_bub.data.materials:
            bub_mat = old_bub.data.materials[0]
        old_bub.hide_render = True
        old_bub.hide_viewport = True

    bm_b = bmesh.new()
    bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=1.0)
    bub_me = bpy.data.meshes.new("AnimDeepBubble_Unit")
    bm_b.to_mesh(bub_me)
    bm_b.free()
    bub_me.polygons.foreach_set("use_smooth", [True] * len(bub_me.polygons))
    if bub_mat:
        bub_me.materials.append(bub_mat)

    # Vent plume origin + ambient seabed bubble plumes
    vent_l = bpy.data.objects.get("Hydrothermal_Vent_Light")
    vx = vent_l.location.x if vent_l else 3.85
    vy = vent_l.location.y if vent_l else -2.85
    bubbles = []
    # 90 dense hydrothermal vent bubbles + 45 scattered reef & sub thruster bubbles!
    for i in range(135):
        ob = bpy.data.objects.new(f"RiseBubble_{i}", bub_me)
        ob.visible_shadow = False
        col_anim.objects.link(ob)
        if i < 88:
            bx = vx + rng.uniform(-0.32, 0.32)
            by = vy + rng.uniform(-0.32, 0.32)
            z0 = rng.uniform(1.05, 1.55)
            z1 = rng.uniform(7.15, 7.65)
            rad = rng.uniform(0.032, 0.088)
            cyc = rng.uniform(1.3, 2.2)
        else:
            bx = rng.uniform(-4.4, 4.4)
            by = rng.uniform(-4.4, 3.8)
            z0 = rng.uniform(0.65, 2.2)
            z1 = rng.uniform(7.0, 7.65)
            rad = rng.uniform(0.024, 0.062)
            cyc = rng.uniform(1.0, 1.8)
        bubbles.append((ob, bx, by, z0, z1, rng.uniform(0.0, 1.0), cyc, rad, rng.uniform(0.10, 0.26), rng.uniform(0, 6.28)))

    # 4. Swimming Neon Fish School (smooth curved swim glide!)
    fish_obj = bpy.data.objects.get("Neon_Fish_School")
    fish_base = None
    fish_islands = []
    if fish_obj and fish_obj.type == "MESH":
        fish_base = [0.0] * (len(fish_obj.data.vertices) * 3)
        fish_obj.data.vertices.foreach_get("co", fish_base)
        for comp in get_mesh_islands_bmesh(fish_obj.data):
            fish_islands.append((comp, rng.uniform(0, 6.28), rng.uniform(0.05, 0.14)))

    # 5. Undulating Ocean Water Cube Ceiling & Meniscus Rim + Swaying Deep Kelp!
    water_objs = []
    for wname in ("Deep_Ocean_Water_Cube", "Ocean_Meniscus_Rim"):
        ob = bpy.data.objects.get(wname)
        if ob and ob.type == "MESH":
            co = [0.0] * (len(ob.data.vertices) * 3)
            ob.data.vertices.foreach_get("co", co)
            top_idx = [i for i in range(len(co) // 3) if co[3 * i + 2] > 6.85]
            water_objs.append((ob, co, top_idx))

    reef_obj = bpy.data.objects.get("Bioluminescent_Reef_And_Kelp")
    reef_base = None
    kelp_idx = []
    if reef_obj and reef_obj.type == "MESH":
        reef_base = [0.0] * (len(reef_obj.data.vertices) * 3)
        reef_obj.data.vertices.foreach_get("co", reef_base)
        # Tall kelp blades sit along back/side ridges at Z > 1.35!
        for i in range(len(reef_base) // 3):
            bx, by, bz = reef_base[3 * i], reef_base[3 * i + 1], reef_base[3 * i + 2]
            if bz > 1.25 and (by > 1.1 or abs(bx) > 3.9):
                kelp_idx.append(i)

    vent_e0 = vent_l.data.energy if vent_l else 180.0

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # 1. Organic pulsing bioluminescent jellyfish propulsion!
        for (ob, base_co, c0, gl, e0, ph, freq) in jellies:
            pulse = math.sin(t * freq + ph)
            lift_z = 0.24 * math.sin(t * (freq * 0.5) + ph) + 0.08 * math.sin(t * freq + ph - 0.6)
            drift_x = 0.14 * math.sin(t * 0.65 + ph)
            drift_y = 0.12 * math.cos(t * 0.58 + ph)
            new_co = base_co.copy()
            for i in range(len(base_co) // 3):
                dx = base_co[3 * i] - c0.x
                dy = base_co[3 * i + 1] - c0.y
                dz = base_co[3 * i + 2] - c0.z
                if dz > -0.15:
                    # Rhythmic umbrella bell radial expansion/contraction!
                    r_sc = 1.0 + 0.11 * pulse
                    z_sc = 1.0 - 0.09 * pulse
                    nx = c0.x + drift_x + dx * r_sc
                    ny = c0.y + drift_y + dy * r_sc
                    nz = c0.z + lift_z + dz * z_sc
                else:
                    # Trailing oral ribbons & tentacles lag smoothly behind bell pulse!
                    drop = -dz
                    lag_wave = math.sin(t * freq + ph - drop * 2.2)
                    sway = 0.09 * min(1.8, drop) * lag_wave
                    nx = c0.x + drift_x + dx * (1.0 + 0.05 * lag_wave) + sway
                    ny = c0.y + drift_y + dy * (1.0 + 0.05 * lag_wave) + sway * 0.65
                    nz = c0.z + lift_z + dz
                new_co[3 * i], new_co[3 * i + 1], new_co[3 * i + 2] = nx, ny, nz
            ob.data.vertices.foreach_set("co", new_co)
            ob.data.update()
            if gl:
                gl.location = (c0.x + drift_x, c0.y + drift_y, c0.z + lift_z)
                gl.data.energy = e0 * (1.0 + 0.24 * pulse)

        # 2. Hovering Yellow Mini-Sub NEMO-02 scanning the neon reef with its searchlight!
        sub_pivot.location = (
            sub_pivot_pos.x + 0.10 * math.sin(t * 0.95),
            sub_pivot_pos.y + 0.08 * math.cos(t * 0.80),
            sub_pivot_pos.z + 0.13 * math.sin(t * 1.45),
        )
        sub_pivot.rotation_euler = (
            math.radians(2.0 * math.sin(t * 1.3)),
            math.radians(2.4 * math.sin(t * 1.05 + 0.8)),
            math.radians(4.5 * math.sin(u * math.tau * 0.5 - 0.25)),  # Smooth scenic searchlight sweep!
        )

        # 3. Continuously ascending hydrothermal & reef gas bubbles
        for (ob, bx, by, z0, z1, ph, cyc, rad, wob, wph) in bubbles:
            p = (ph + u * cyc) % 1.0
            z = z0 + p * (z1 - z0)
            ob.location = (
                bx + wob * math.sin(p * 8.0 + wph) + 0.20 * p * math.cos(wph),
                by + wob * math.cos(p * 7.2 + wph),
                z,
            )
            fade = min(1.0, p / 0.08) * min(1.0, (1.0 - p) / 0.08)
            s = rad * (0.85 + 0.30 * p) * fade
            ob.scale = (s, s, s)

        # 4. Neon fish school gliding in fluid reef formation
        if fish_obj and fish_base is not None:
            f_co = fish_base.copy()
            grp_dx = 0.45 * math.sin(t * 1.15)
            grp_dy = 0.32 * math.cos(t * 0.95)
            grp_dz = 0.16 * math.sin(t * 1.65)
            for comp, ph, amp in fish_islands:
                dx = grp_dx + amp * math.sin(t * 2.8 + ph)
                dy = grp_dy + amp * math.cos(t * 2.4 + ph)
                dz = grp_dz + amp * 0.55 * math.sin(t * 3.1 + ph)
                for vi in comp:
                    f_co[3 * vi] = fish_base[3 * vi] + dx
                    f_co[3 * vi + 1] = fish_base[3 * vi + 1] + dy
                    f_co[3 * vi + 2] = fish_base[3 * vi + 2] + dz
            fish_obj.data.vertices.foreach_set("co", f_co)
            fish_obj.data.update()

        # 5. Silky undulating ocean water ceiling
        for ob, base_co, top_idx in water_objs:
            w_co = base_co.copy()
            for i in top_idx:
                bx, by, bz = base_co[3 * i], base_co[3 * i + 1], base_co[3 * i + 2]
                dz = 0.085 * math.sin(bx * 0.72 + by * 0.55 - t * 2.4) + 0.045 * math.cos(bx * 1.15 - by * 0.90 + t * 1.9)
                w_co[3 * i + 2] = bz + dz
            ob.data.vertices.foreach_set("co", w_co)
            ob.data.update()

        # 6. Swaying bioluminescent deep-sea kelp fronds
        if reef_obj and reef_base is not None and kelp_idx:
            r_co = reef_base.copy()
            for i in kelp_idx:
                bx, by, bz = reef_base[3 * i], reef_base[3 * i + 1], reef_base[3 * i + 2]
                hf = min(1.0, ((bz - 1.25) / 3.4) ** 1.3)
                r_co[3 * i] = bx + 0.14 * hf * math.sin(t * 1.7 + bx * 0.5 + bz * 0.7)
                r_co[3 * i + 1] = by + 0.11 * hf * math.cos(t * 1.5 + by * 0.5 + bz * 0.6)
            reef_obj.data.vertices.foreach_set("co", r_co)
            reef_obj.data.update()

        if vent_l:
            vent_l.data.energy = vent_e0 * (1.0 + 0.16 * math.sin(t * 3.8) + 0.08 * math.cos(t * 7.2))

    return update


# ==============================================================================
# SCENE 11: 黄昏欧式钟楼与复古有轨电车
# (Heritage Tram Arriving Smoothly Along Straight Rails + Swinging Bronze Bell + Golden Dusk Leaves + Gas Lamp Flicker)
# ==============================================================================
def setup_11_clocktower(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_hero"]
    scene.camera = cam
    cam_update = make_orbit_updater(cam, (0.35, 0.45, 4.45), deg_span=6.5, dz_span=-0.32, zoom_ratio=0.962, r_start_mult=1.042)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Heritage Forest-Green Streetcar gliding smoothly along the straight -Y track leg (`X = -3.40`)!
    # Exclude static rails & tram stop signs!
    tram_static = {"Tram_Steel_Rails", "Tram_Rail_Groove_Slots"}
    tram_objs = [
        ob for ob in bpy.data.objects
        if (ob.name.startswith("Tram_") and ob.name not in tram_static)
        or ob.name in ("Tram_Int_Front", "Tram_Int_Rear", "Tram_Headlamp_Spot")
    ]
    print(f"[11_clocktower] Moving tram objects: {len(tram_objs)}")
    tram_base = [(ob, ob.location.copy()) for ob in tram_objs]

    # 2. Swinging Cast-Bronze Church Bell inside the open octagonal belfry (pivot at oak beam (3.00, 3.00, 9.66))
    bell_obj = bpy.data.objects.get("Clocktower_BronzeBell")
    bell_pivot = None
    if bell_obj:
        bell_pivot = parent_group_to_pivot([bell_obj], (3.00, 3.00, 9.66), "Anim_ChurchBell_Pivot", col_anim)

    # 3. 72 Golden-Russet Dusk Autumn Leaves drifting softly across the cobblestone square!
    bm_l = bmesh.new()
    pts_l = [
        (0.0, 0.0, 0.0), (-0.42, 0.40, 0.04), (-0.32, 0.85, 0.07),
        (0.0, 1.05, 0.06), (0.32, 0.85, 0.07), (0.42, 0.40, 0.04),
    ]
    vs = [bm_l.verts.new(Vector(p) * 0.14) for p in pts_l]
    bm_l.faces.new((vs[0], vs[1], vs[2], vs[3]))
    bm_l.faces.new((vs[0], vs[3], vs[4], vs[5]))
    bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)

    leaf_mat_gold = make_emissive_mat("Anim_DuskLeaf_Gold", (0.95, 0.62, 0.16), 0.16)
    leaf_mat_russet = make_emissive_mat("Anim_DuskLeaf_Russet", (0.76, 0.24, 0.12), 0.12)
    me_l1 = bpy.data.meshes.new("AnimDuskLeaf_Gold")
    bm_l.to_mesh(me_l1)
    me_l2 = me_l1.copy()
    me_l2.name = "AnimDuskLeaf_Russet"
    bm_l.free()
    me_l1.materials.append(leaf_mat_gold)
    me_l2.materials.append(leaf_mat_russet)

    rng = random.Random(202611)
    leaves = []
    for i in range(72):
        ob = bpy.data.objects.new(f"DuskLeaf_{i}", me_l1 if rng.random() < 0.6 else me_l2)
        ob.visible_shadow = False
        col_anim.objects.link(ob)
        x0 = rng.uniform(-5.2, 5.0)
        y0 = rng.uniform(-5.0, 4.4)
        z_top = rng.uniform(5.0, 9.2)
        z_bot = rng.uniform(0.22, 0.65)
        leaves.append((
            ob, x0, y0, z_top, z_bot,
            rng.uniform(0.0, 1.0), rng.choice([1.0, 1.0, 1.5]),
            rng.uniform(0.35, 0.85), rng.uniform(1.5, 2.8),
            rng.uniform(0.65, 1.65), rng.uniform(-1.35, -0.45),
            rng.uniform(0.80, 1.28),
            (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)),
            (rng.uniform(1.6, 4.0), rng.uniform(1.6, 3.8), rng.uniform(2.0, 4.5)),
        ))

    # 4. Gentle breeze flutter on climbing ivy leaves (if present)
    ivy_objs = []
    for ob in bpy.data.objects:
        if ob.type == "MESH" and "Ivy" in ob.name:
            co = [0.0] * (len(ob.data.vertices) * 3)
            ob.data.vertices.foreach_get("co", co)
            ivy_objs.append((ob, co))

    # 5. Warm Victorian gas streetlamp & bakery/belfry dusk glow + golden sunset raking sun
    gas_lights = [
        (bpy.data.objects[n], bpy.data.objects[n].data.energy)
        for n in ("GasLamp_Point_1", "GasLamp_Point_2", "Bakery_Int_Main", "Tower_Belfry_BellLight", "Tower_Portal_Warm")
        if n in bpy.data.objects
    ]
    sun = bpy.data.objects.get("Key_Sunset_Sun")
    sun_rot0 = sun.rotation_euler.copy() if sun else None

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Smooth tram gliding forward along straight -Y rails (+1.75m -> +0.00m) with graceful ease-out stop at cafe!
        # Keeps brass trolley harp strictly in front of rear overhead bracket (y=4.75)!
        s_move = 1.0 - (1.0 - u) ** 1.45
        dy_tram = 1.75 * (1.0 - s_move)
        spd_fac = max(0.0, 1.0 - s_move)
        dz_vib = 0.005 * spd_fac * math.sin(t * 17.0)
        for ob, loc0 in tram_base:
            ob.location = (loc0.x, loc0.y + dy_tram, loc0.z + dz_vib)

        # Swinging bronze dusk church bell (2.5 full chimes in 5s!)
        if bell_pivot:
            bell_pivot.rotation_euler = (math.radians(16.0 * math.sin(t * 3.1)), math.radians(5.0 * math.sin(t * 3.1)), 0.0)

        # Swirling dusk autumn leaves
        for (ob, x0, y0, z_top, z_bot, ph, cyc, sway_a, sf, wx, wy, sc, r0, rspd) in leaves:
            p = (ph + u * cyc) % 1.0
            z = z_top - p * (z_top - z_bot)
            ang = p * sf * math.tau + ph * 6.28
            ob.location = (x0 + wx * p + sway_a * math.sin(ang), y0 + wy * p + sway_a * 0.8 * math.cos(ang), z)
            ob.rotation_euler = (r0[0] + rspd[0] * t, r0[1] + rspd[1] * t, r0[2] + rspd[2] * t)
            fade = min(1.0, p / 0.08) * min(1.0, (1.0 - p) / 0.10)
            s = sc * fade
            ob.scale = (s, s, s)

        # Subtle ivy breeze rustle
        for ob, base_co in ivy_objs:
            new_co = base_co.copy()
            for i in range(len(base_co) // 3):
                bx, by, bz = base_co[3 * i], base_co[3 * i + 1], base_co[3 * i + 2]
                sw = 0.022 * math.sin(t * 2.5 + bx * 1.1 + bz * 1.4)
                new_co[3 * i] = bx + sw
                new_co[3 * i + 1] = by + sw * 0.6
            ob.data.vertices.foreach_set("co", new_co)
            ob.data.update()

        # Organic gas-lamp flame shimmer + golden hour sun angle warm drift
        for idx, (lo, e0) in enumerate(gas_lights):
            lo.data.energy = e0 * (1.0 + 0.11 * math.sin(t * 5.2 + idx * 1.9) + 0.04 * math.cos(t * 11.5 + idx))
        if sun and sun_rot0:
            sun.rotation_euler = (sun_rot0.x + math.radians(1.5 * u), sun_rot0.y, sun_rot0.z + math.radians(2.8 * (u - 0.5)))

    return update


SETUP_MAP = {
    "06_sakura":     setup_06_sakura,
    "07_onsen":      setup_07_onsen,
    "08_jiangnan":   setup_08_jiangnan,
    "09_steampunk":  setup_09_steampunk,
    "10_deepsea":    setup_10_deepsea,
    "11_clocktower": setup_11_clocktower,
}


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--scene", required=True, choices=list(BLEND_MAP.keys()))
    p.add_argument("--mode", default="preview", choices=["preview", "full"])
    p.add_argument("--frames", type=int, default=150)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--res", type=int, default=1080)
    p.add_argument("--samples", type=int, default=36)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=0)
    return p.parse_args(argv)


def main():
    args = parse_args()
    blend_path = BLEND_MAP[args.scene]
    print(f"[Open] {blend_path}")
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    res = 720 if args.mode == "preview" else args.res
    samples = 24 if args.mode == "preview" else args.samples
    configure_optix_anim(res=res, samples=samples, persistent=True)

    updater = SETUP_MAP[args.scene](args.frames, args.fps)

    if args.mode == "preview":
        out_dir = os.path.join(BASE_DIR, "preview", args.scene)
        frame_list = [1, args.frames // 2, args.frames]
    else:
        out_dir = os.path.join(BASE_DIR, "frames", args.scene)
        end_f = args.end if args.end > 0 else args.frames
        frame_list = list(range(args.start, end_f + 1))

    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    t0 = time.time()
    for idx, f in enumerate(frame_list, 1):
        scene.frame_set(f)
        updater(f)
        bpy.context.view_layer.update()
        out_path = os.path.join(out_dir, f"frame_{f:04d}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        if args.mode == "full":
            time.sleep(0.12)
        if idx == 1 or idx % 15 == 0 or idx == len(frame_list):
            dt = time.time() - t0
            rate = dt / idx
            eta = rate * (len(frame_list) - idx)
            print(f"[{args.scene}] {idx}/{len(frame_list)} (frame {f:04d}) | elapsed={dt:.1f}s | avg={rate:.2f}s/f | ETA={eta:.1f}s", flush=True)


if __name__ == "__main__":
    main()
