"""Animate and render 30fps dynamic showcase sequences for the 4 selected Blender 5.2 dioramas."""
import os
import sys
import math
import time
import random
import argparse
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND_MAP = {
    "01_ginkgo":     os.path.join(_REPO_ROOT, "scenes", "08_ginkgo_bookstore", "ginkgo_bookstore.blend"),
    "02_konbini":    os.path.join(_REPO_ROOT, "scenes", "12_rainy_konbini", "rainy_konbini.blend"),
    "04_lighthouse": os.path.join(_REPO_ROOT, "scenes", "10_cliff_lighthouse", "cliff_lighthouse.blend"),
    "05_darkroom":   os.path.join(_REPO_ROOT, "scenes", "13_darkroom_loft", "darkroom_loft.blend"),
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
        # Keep OIDN denoising on RTX GPU instead of spiking all CPU cores!
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass
    # Strictly limit Blender CPU thread pool so CPU stays quiet and cool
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
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def make_orbit_updater(cam, target, deg_span=7.5, dz_span=-0.45, scale_end_ratio=0.945):
    """Smooth ease-in-out isometric parallax camera arc."""
    tgt = Vector(target)
    base_off = cam.location.copy() - tgt
    base_r = math.hypot(base_off.x, base_off.y)
    base_ang = math.atan2(base_off.y, base_off.x)
    base_z = base_off.z
    base_scale = cam.data.ortho_scale

    def update(u):
        s = smoothstep(u)
        ang = base_ang + math.radians(-deg_span + 2.0 * deg_span * s)
        z = base_z + dz_span * math.sin(s * math.pi)
        loc = Vector((tgt.x + base_r * math.cos(ang), tgt.y + base_r * math.sin(ang), tgt.z + z))
        aim_camera(cam, loc, tgt)
        cam.data.ortho_scale = base_scale * (1.0 - (1.0 - scale_end_ratio) * s)

    return update


# ==============================================================================
# SCENE 1: 穿楼银杏的秋日街角书屋 (Falling Leaves + Breeze Canopy/Vines + Warm Lights)
# ==============================================================================
def setup_01_ginkgo(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero_Iso"]
    scene.camera = cam
    cam_update = make_orbit_updater(cam, (0.35, 0.42, 3.90), deg_span=8.0, dz_span=-0.50, scale_end_ratio=0.945)

    # 1. Spawn 95 animated 3D bilobed golden ginkgo leaves drifting down in autumn breeze
    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    bm = bmesh.new()
    pts_local = [
        (0.00, 0.00, 0.00), (-0.56, 0.38, 0.05), (-0.46, 0.86, 0.09),
        (-0.16, 0.96, 0.08), (0.00, 0.72, 0.03), (0.16, 0.96, 0.08),
        (0.46, 0.86, 0.09), (0.56, 0.38, 0.05),
    ]
    vs = [bm.verts.new(Vector(p) * 0.21) for p in pts_local]
    bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
    bm.faces.new((vs[0], vs[3], vs[4], vs[5]))
    bm.faces.new((vs[0], vs[5], vs[6], vs[7]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    leaf_mesh_top = bpy.data.meshes.new("AnimGinkgoLeaf_Top")
    bm.to_mesh(leaf_mesh_top)
    leaf_mesh_mid = leaf_mesh_top.copy()
    leaf_mesh_mid.name = "AnimGinkgoLeaf_Mid"
    bm.free()
    leaf_mesh_top.materials.append(bpy.data.materials["Ginkgo_Canopy_Top"])
    leaf_mesh_mid.materials.append(bpy.data.materials["Ginkgo_Canopy_Mid"])

    rng = random.Random(202601)
    falling_leaves = []
    for i in range(96):
        me = leaf_mesh_top if rng.random() < 0.62 else leaf_mesh_mid
        ob = bpy.data.objects.new(f"FallingLeaf_{i}", me)
        col_anim.objects.link(ob)
        # Distribute spawn footprint under canopy & drifting out over storefront, awning, car, puddle
        x0 = rng.uniform(-2.6, 4.4)
        y0 = rng.uniform(-2.6, 4.2)
        z_top = rng.uniform(6.4, 8.8)
        z_bot = rng.uniform(0.25, 0.85)
        phase = rng.uniform(0.0, 1.0)
        cycles = rng.choice([1.0, 1.0, 2.0])
        sway_ax = rng.uniform(0.35, 0.95)
        sway_ay = rng.uniform(0.35, 0.95)
        sway_f = rng.uniform(1.6, 3.0)
        wind_x = rng.uniform(-1.35, -0.45)
        wind_y = rng.uniform(-1.25, -0.35)
        sc = rng.uniform(0.80, 1.25)
        r0 = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
        rspd = (rng.uniform(1.5, 4.2), rng.uniform(1.5, 4.0), rng.uniform(2.0, 5.2))
        falling_leaves.append((ob, x0, y0, z_top, z_bot, phase, cycles, sway_ax, sway_ay, sway_f, wind_x, wind_y, sc, r0, rspd))

    # 2. Record CanopySpray base transforms for organic breeze wave
    sprays = []
    for ob in bpy.data.objects:
        if ob.name.startswith("CanopySpray_"):
            sprays.append((ob, ob.location.copy(), ob.rotation_euler.copy(), ob.location.x * 0.48 + ob.location.y * 0.36))

    # 3. Record hanging vines vertices for height-weighted gentle breeze flutter
    vine_objs = []
    for vname in ("Hanging_Vine_Stems", "Ivy_Leaves_All"):
        ob = bpy.data.objects.get(vname)
        if ob and ob.type == "MESH":
            coords = [0.0] * (len(ob.data.vertices) * 3)
            ob.data.vertices.foreach_get("co", coords)
            vine_objs.append((ob, coords))

    # 4. Warm lamp & sun gentle breathing
    sun = bpy.data.objects.get("Sun_AutumnKey")
    sun_base_rot = sun.rotation_euler.copy() if sun else None
    warm_lights = [(bpy.data.objects[n], bpy.data.objects[n].data.energy) for n in ("Light_1F_CoffeeBar", "Light_1F_Entrance", "Light_2F_Piano", "Light_2F_Lounge", "Light_StreetLamp") if n in bpy.data.objects]

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Falling leaves
        for (ob, x0, y0, z_top, z_bot, phase, cycles, sax, say, sf, wx, wy, sc, r0, rspd) in falling_leaves:
            p = (phase + u * cycles) % 1.0
            z = z_top - p * (z_top - z_bot)
            ang = p * sf * math.tau + phase * 6.28
            ob.location = (
                x0 + wx * p + sax * math.sin(ang),
                y0 + wy * p + say * math.cos(ang * 0.85),
                z,
            )
            ob.rotation_euler = (
                r0[0] + rspd[0] * t + 0.5 * math.sin(ang),
                r0[1] + rspd[1] * t + 0.5 * math.cos(ang),
                r0[2] + rspd[2] * t,
            )
            # Soft pop-in at canopy & soft dissolve near ground
            fade = min(1.0, p / 0.08) * min(1.0, (1.0 - p) / 0.10)
            s = sc * fade
            ob.scale = (s, s, s)

        # Canopy breeze wave
        for ob, loc0, rot0, ph in sprays:
            w = math.sin(t * 2.3 + ph) + 0.45 * math.sin(t * 4.1 - ph * 1.4)
            ob.location = (loc0.x + 0.042 * w, loc0.y + 0.032 * w, loc0.z + 0.015 * math.cos(t * 2.0 + ph))
            ob.rotation_euler = (rot0.x + 0.045 * w, rot0.y - 0.040 * w, rot0.z + 0.025 * w)

        # Vine soft breeze flutter (anchored high, swaying low)
        for ob, base_co in vine_objs:
            new_co = base_co.copy()
            n_v = len(base_co) // 3
            for i in range(n_v):
                bx, by, bz = base_co[3 * i], base_co[3 * i + 1], base_co[3 * i + 2]
                if 2.2 < bz < 7.8:
                    # Stronger sway on hanging tendrils (hanging freely away from walls)
                    w_h = max(0.0, min(1.0, (7.4 - bz) / 3.8))
                    sw = 0.055 * w_h * math.sin(t * 2.6 + bx * 0.7 + bz * 0.9)
                    new_co[3 * i] = bx + sw
                    new_co[3 * i + 1] = by + sw * 0.75
            ob.data.vertices.foreach_set("co", new_co)
            ob.data.update()

        # Subtle sun angle drift + cozy lamp warmth shimmer
        if sun:
            sun.rotation_euler = (sun_base_rot.x + math.radians(1.6 * math.sin(u * math.pi)), sun_base_rot.y, sun_base_rot.z + math.radians(3.5 * (u - 0.5)))
        for idx, (lo, e0) in enumerate(warm_lights):
            lo.data.energy = e0 * (1.0 + 0.07 * math.sin(t * 3.1 + idx * 1.3))

    return update


# ==============================================================================
# SCENE 2: 雨夜高架桥下的 24 小时便利店 (Pouring Rain + Puddle Ripples + Moving Taxi + Neon & Traffic Cycle)
# ==============================================================================
def setup_02_konbini(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero_Iso"]
    scene.camera = cam
    cam_update = make_orbit_updater(cam, (0.35, 0.35, 3.20), deg_span=7.5, dz_span=-0.45, scale_end_ratio=0.945)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Replace static Rain_Streaks with 3 continuous downward-pouring rain sheets
    old_rain = bpy.data.objects.get("Rain_Streaks")
    rain_mat = None
    if old_rain:
        if old_rain.data.materials:
            rain_mat = old_rain.data.materials[0]
        old_rain.hide_render = True
        old_rain.hide_viewport = True

    if rain_mat is None:
        rain_mat = bpy.data.materials.new("Anim_RainStreak")
        rain_mat.use_nodes = True
        nt = rain_mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.72, 0.86, 1.0, 1.0)
        em.inputs["Strength"].default_value = 1.6
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = 0.24
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(em.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    rng = random.Random(202602)
    rain_sheets = []
    loop_h = 8.4
    for s_idx in range(3):
        bm = bmesh.new()
        for _ in range(110):
            rx = rng.uniform(-5.4, 5.2)
            ry = rng.uniform(-5.4, 5.2)
            rz = rng.uniform(0.3, loop_h)
            ln = rng.uniform(0.45, 0.92)
            rad = 0.0085
            # Slight wind slant toward (-X, -Y)
            dx, dy = -0.055 * ln, -0.045 * ln
            p0 = Vector((rx, ry, rz))
            p1 = Vector((rx + dx, ry + dy, rz - ln))
            # Thin crossed ribbon quad (visible from any angle!)
            for perp in (Vector((rad, -rad, 0)), Vector((rad, rad, 0))):
                v0 = bm.verts.new(p0 - perp)
                v1 = bm.verts.new(p0 + perp)
                v2 = bm.verts.new(p1 + perp)
                v3 = bm.verts.new(p1 - perp)
                bm.faces.new((v0, v1, v2, v3))
        me = bpy.data.meshes.new(f"RainSheet_{s_idx}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(rain_mat)
        ob = bpy.data.objects.new(f"RainSheet_{s_idx}", me)
        col_anim.objects.link(ob)
        rain_sheets.append((ob, s_idx / 3.0))

    # 2. Expanding concentric glossy rain ripples on all 4 wet puddles!
    rip_mat = bpy.data.materials.new("Anim_RippleRing")
    rip_mat.use_nodes = True
    nt = rip_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.78, 0.90, 1.0, 1.0)
    gl.inputs["Roughness"].default_value = 0.05
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.75, 0.88, 1.0, 1.0)
    em.inputs["Strength"].default_value = 0.65
    mix_ge = nt.nodes.new("ShaderNodeMixShader")
    mix_ge.inputs["Fac"].default_value = 0.35
    nt.links.new(gl.outputs["BSDF"], mix_ge.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_ge.inputs[2])
    mix_tr = nt.nodes.new("ShaderNodeMixShader")
    mix_tr.inputs["Fac"].default_value = 0.42
    nt.links.new(tr.outputs["BSDF"], mix_tr.inputs[1])
    nt.links.new(mix_ge.outputs["Shader"], mix_tr.inputs[2])
    nt.links.new(mix_tr.outputs["Shader"], out.inputs["Surface"])

    # Unit thin annulus mesh (r_in=0.88, r_out=1.00)
    bm_r = bmesh.new()
    segs = 28
    in_v, out_v = [], []
    for k in range(segs):
        a = k * math.tau / segs
        in_v.append(bm_r.verts.new((0.86 * math.cos(a), 0.86 * math.sin(a), 0.0)))
        out_v.append(bm_r.verts.new((1.00 * math.cos(a), 1.00 * math.sin(a), 0.0)))
    for k in range(segs):
        kn = (k + 1) % segs
        bm_r.faces.new((in_v[k], out_v[k], out_v[kn], in_v[kn]))
    rip_mesh = bpy.data.meshes.new("RippleRing_Unit")
    bm_r.to_mesh(rip_mesh)
    bm_r.free()
    rip_mesh.materials.append(rip_mat)

    ripple_spots = [
        # Corner hero puddle (-2.59, -3.32)
        (-2.85, -3.15, 0.015), (-2.15, -3.75, 0.015), (-3.25, -3.65, 0.015),
        (-2.45, -2.75, 0.015), (-1.75, -3.25, 0.015), (-2.95, -4.05, 0.015),
        # Front-right puddle (3.25, -3.60)
        (2.75, -3.45, 0.015), (3.55, -3.85, 0.015), (3.95, -3.25, 0.015), (2.25, -3.95, 0.015),
        # Left street puddle (-3.07, 2.65)
        (-3.05, 2.15, 0.015), (-3.25, 3.10, 0.015), (-2.75, 2.65, 0.015),
        # Sidewalk corner puddle (-1.40, -1.47, z=0.175)
        (-1.42, -1.45, 0.176), (-1.20, -1.62, 0.176),
    ]
    ripples = []
    for idx, (rx, ry, rz) in enumerate(ripple_spots):
        ob = bpy.data.objects.new(f"RainRipple_{idx}", rip_mesh)
        ob.location = (rx, ry, rz)
        col_anim.objects.link(ob)
        ripples.append((ob, rng.uniform(0.0, 1.0), rng.uniform(4.0, 6.5), rng.uniform(0.26, 0.44)))

    # 3. Moving Midnight Taxi gliding smoothly along the elevated highway viaduct (-X direction!)
    taxi_objs = [(ob, ob.location.copy()) for ob in bpy.data.objects if ob.name.startswith("Taxi_")]

    # 4. Neon subtle rain-night hum + Traffic signal Red -> Green transition at mid-clip
    neon_cyan = bpy.data.objects.get("Light_Neon_Cyan")
    neon_coral = bpy.data.objects.get("Light_Neon_Coral")
    nc_e0 = neon_cyan.data.energy if neon_cyan else 62.0
    nr_e0 = neon_coral.data.energy if neon_coral else 68.0

    tl_light = bpy.data.objects.get("Light_Traffic_Red")
    tl_r_obj = bpy.data.objects.get("Traffic_Lens_R")
    tl_g_obj = bpy.data.objects.get("Traffic_Lens_G")
    # Dedicated lens materials (never touch shared scene materials!)
    def make_lens_mat(name, col):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*col, 1.0)
        b.inputs["Emission Color"].default_value = (*col, 1.0)
        b.inputs["Emission Strength"].default_value = 0.0
        return m

    tl_r_mat = make_lens_mat("Anim_Lens_Red", (1.0, 0.12, 0.08))
    tl_g_mat = make_lens_mat("Anim_Lens_Green", (0.12, 0.95, 0.45))
    for o_, m_ in ((tl_r_obj, tl_r_mat), (tl_g_obj, tl_g_mat)):
        if o_ is not None:
            o_.data = o_.data.copy()
            o_.data.materials.clear()
            o_.data.materials.append(m_)

    def set_mat_emission(mat, val):
        mat.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = val

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Pouring rain downward wrap (speed 8.4m/sec -> 5 clean cycles in 5s)
        for ob, ph in rain_sheets:
            p = (t * 1.15 + ph) % 1.0
            dz = -p * loop_h
            # Keep vertical loop continuous by shifting Z within [0, -loop_h] and wrapping via twin sheet?
            # Actually wrapping offset around [-loop_h*0.35, +loop_h*0.35] keeps streaks always filling the view!
            z_off = (0.5 - p) * loop_h * 0.72
            ob.location = (-0.055 * (z_off), -0.045 * (z_off), z_off)

        # Expanding rain puddle ripples
        for ob, ph, cycles, rmax in ripples:
            p = (ph + u * cycles) % 1.0
            rad = 0.03 + p * rmax
            # Flatten out smoothly at end of life so it vanishes softly
            z_sc = 1.0 if p < 0.88 else max(0.001, (1.0 - p) / 0.12)
            ob.scale = (rad, rad, z_sc)
            ob.hide_render = (p > 0.92)

        # Smooth Midnight Taxi gliding cleanly across the viaduct deck (+2.5m -> -2.7m along X!)
        # Wait: verify Taxi direction! In final_hero.png, Taxi_Headlight_Beam is at X=-2.22, Taxi_BumperF is at X=+1.23?
        # Look closely at d02_hero.png: Taxi headlights are on the LEFT-FRONT end (-X, facing down-left on bridge)
        # Wait — let's check both Taxi_HL (+1.22) and Taxi_TL (-2.12)!
        # In d02_hero.png, the taxi is on the left side of the green S24 sign, headlights pointing DOWN-LEFT (-X)!
        # Wait: on screen, camera is at (-22.5, -22.5, 16.6).
        # Going toward (-X, +Y) is UP-LEFT on screen; going toward (+X, -Y) is DOWN-RIGHT on screen.
        # In d02_hero.png, the bridge runs from LEFT-TOP (-X) to RIGHT-TOP (+X), and the taxi's bright white headlights face DOWN-LEFT (-X)!
        # So moving along -X means going FORWARD! Let's start at dx = +2.35 and glide smoothly to dx = -2.65!
        dx_taxi = 2.35 - 5.0 * u
        for ob, loc0 in taxi_objs:
            ob.location = (loc0.x + dx_taxi, loc0.y, loc0.z + 0.006 * math.sin(t * 14.0))

        # Authentic rainy-night neon hum + two quick micro-flickers
        flick = 1.0
        if 38 <= frame <= 41 or 108 <= frame <= 110:
            flick = 0.45 if frame % 2 == 0 else 1.15
        if neon_cyan:
            neon_cyan.data.energy = nc_e0 * flick * (1.0 + 0.06 * math.sin(t * 9.0))
        if neon_coral:
            neon_coral.data.energy = nr_e0 * (1.0 + 0.08 * math.cos(t * 7.5))

        # Traffic signal switches from Red to Green cleanly at frame 82!
        is_green = frame >= 82
        if tl_light:
            tl_light.data.color = (0.14, 0.95, 0.48) if is_green else (1.0, 0.14, 0.10)
            tl_light.data.energy = 68.0 if is_green else 72.0
        if True:
            set_mat_emission(tl_r_mat, 0.2 if is_green else 11.0)
            set_mat_emission(tl_g_mat, 10.0 if is_green else 0.2)

    return update


# ==============================================================================
# SCENE 4: 礁石切面上的海崖灯塔与天文屋 (360° Lighthouse Beam + Living Ocean Waves + Bobbing Boat/Buoy + Smoke + Seagulls)
# ==============================================================================
def setup_04_lighthouse(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero"]
    scene.camera = cam
    # Comfortable margins so both the top weather vane and all 4 ocean corners stay cleanly framed
    cam.data.ortho_scale = 18.8
    cam_update = make_orbit_updater(cam, (0.05, 0.05, 3.45), deg_span=6.8, dz_span=-0.32, scale_end_ratio=0.96)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Parent Lighthouse Light Beams + Spot Light to exact Fresnel lantern pivot (2.00, 2.30, 9.34)!
    pivot = bpy.data.objects.new("Lighthouse_Beam_Pivot", None)
    pivot.location = Vector((2.00, 2.30, 9.34))
    col_anim.objects.link(pivot)

    beam_children = []
    for bname in ("Lighthouse_Light_Beam_0", "Lighthouse_Light_Beam_1", "Lighthouse_Spot_Beam"):
        ob = bpy.data.objects.get(bname)
        if ob:
            # Store exact initial world matrix so left-multiplying by World-Z rotation sweeps cleanly!
            ob.rotation_mode = "XYZ"
            beam_children.append((ob, ob.location.copy() - pivot.location, ob.matrix_world.to_3x3().copy()))

    # 2. Living ocean waves on Cutaway_Ocean_Water top vertices (z > -0.35)!
    ocean_obj = bpy.data.objects.get("Cutaway_Ocean_Water")
    ocean_base_co = None
    ocean_top_indices = []
    if ocean_obj and ocean_obj.type == "MESH":
        ocean_base_co = [0.0] * (len(ocean_obj.data.vertices) * 3)
        ocean_obj.data.vertices.foreach_get("co", ocean_base_co)
        for i in range(len(ocean_base_co) // 3):
            if ocean_base_co[3 * i + 2] > -0.35:
                ocean_top_indices.append(i)

    # 3. Bobbing sailboat + lantern + floating buoy + seafoam
    boat = bpy.data.objects.get("Coastal_Sailboat")
    boat_loc0 = boat.location.copy() if boat else None
    boat_rot0 = boat.rotation_euler.copy() if boat else None
    boat_lamp = bpy.data.objects.get("Sailboat_Lantern_Glow")
    boat_lamp0 = boat_lamp.location.copy() if boat_lamp else None

    buoy = bpy.data.objects.get("Floating_Channel_Buoy")
    buoy_loc0 = buoy.location.copy() if buoy else None
    buoy_rot0 = buoy.rotation_euler.copy() if buoy else None

    foam_objs = [(bpy.data.objects[n], bpy.data.objects[n].location.copy()) for n in ("Stylized_Seafoam", "Prop_Seafoam_Rings") if n in bpy.data.objects]

    # 4. Swaying underwater kelp & swimming fish
    kelp = bpy.data.objects.get("Underwater_Kelp")
    kelp_base = None
    if kelp and kelp.type == "MESH":
        kelp_base = [0.0] * (len(kelp.data.vertices) * 3)
        kelp.data.vertices.foreach_get("co", kelp_base)

    fish = bpy.data.objects.get("Underwater_Fish")
    fish_loc0 = fish.location.copy() if fish else None

    # 5. Soaring seagulls orbiting smoothly around lighthouse tower (2.0, 2.3)
    gulls = bpy.data.objects.get("Soaring_Seagulls")
    gulls_base_co = None
    if gulls and gulls.type == "MESH":
        gulls_base_co = [0.0] * (len(gulls.data.vertices) * 3)
        gulls.data.vertices.foreach_get("co", gulls_base_co)

    # 6. Rising drifting chimney smoke puffs (replace static smoke with animated drifting puffs!)
    old_smoke = bpy.data.objects.get("Cottage_Chimney_Smoke")
    smoke_mat = None
    if old_smoke:
        if old_smoke.data.materials:
            smoke_mat = old_smoke.data.materials[0]
        old_smoke.hide_render = True
        old_smoke.hide_viewport = True

    bm_s = bmesh.new()
    bmesh.ops.create_icosphere(bm_s, subdivisions=3, radius=1.0)
    puff_mesh = bpy.data.meshes.new("AnimSmokePuff")
    bm_s.to_mesh(puff_mesh)
    bm_s.free()
    puff_mesh.polygons.foreach_set("use_smooth", [True] * len(puff_mesh.polygons))
    if smoke_mat:
        puff_mesh.materials.append(smoke_mat)

    smoke_puffs = []
    for k in range(7):
        ob = bpy.data.objects.new(f"AnimSmoke_{k}", puff_mesh)
        col_anim.objects.link(ob)
        smoke_puffs.append((ob, k / 7.0))

    # Chimney top origin (from Cottage_Chimney_Smoke lower bound (4.17, -1.14, 6.86))
    chimney_origin = Vector((4.26, -1.06, 6.82))

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # 1. Full 360° majestic lighthouse beam sweep around WORLD Z axis!
        ang_beam = u * math.tau
        rz_mat = Matrix.Rotation(ang_beam, 3, "Z")
        for ob, off0, mat0 in beam_children:
            ob.location = pivot.location + rz_mat @ off0
            ob.rotation_euler = (rz_mat @ mat0).to_euler("XYZ")

        # 2. Living ocean waves
        if ocean_obj and ocean_base_co is not None:
            new_co = ocean_base_co.copy()
            for i in ocean_top_indices:
                bx, by, bz = ocean_base_co[3 * i], ocean_base_co[3 * i + 1], ocean_base_co[3 * i + 2]
                dz = 0.052 * math.sin(bx * 0.95 + by * 0.72 - t * 3.4) + 0.028 * math.cos(bx * 1.65 - by * 1.15 + t * 2.6)
                new_co[3 * i + 2] = bz + dz
            ocean_obj.data.vertices.foreach_set("co", new_co)
            ocean_obj.data.update()

        # 3. Boat & buoy rocking in sync with wave swell
        if boat:
            bob = 0.045 * math.sin(t * 2.8)
            boat.location = (boat_loc0.x, boat_loc0.y, boat_loc0.z + bob)
            boat.rotation_euler = (boat_rot0.x + 0.045 * math.sin(t * 2.8 + 0.6), boat_rot0.y + 0.032 * math.cos(t * 2.2), boat_rot0.z + 0.018 * math.sin(t * 1.4))
            if boat_lamp:
                boat_lamp.location = (boat_lamp0.x, boat_lamp0.y, boat_lamp0.z + bob)
        if buoy:
            buoy.location = (buoy_loc0.x, buoy_loc0.y, buoy_loc0.z + 0.062 * math.sin(t * 3.3 + 1.1))
            buoy.rotation_euler = (buoy_rot0.x + 0.11 * math.sin(t * 3.3), buoy_rot0.y + 0.09 * math.cos(t * 2.7), buoy_rot0.z)
        for fo, floc0 in foam_objs:
            fo.location = (floc0.x, floc0.y, floc0.z + 0.024 * math.sin(t * 3.1))

        # 4. Underwater kelp current sway & fish gentle glide
        if kelp and kelp_base is not None:
            k_co = kelp_base.copy()
            for i in range(len(kelp_base) // 3):
                bx, by, bz = kelp_base[3 * i], kelp_base[3 * i + 1], kelp_base[3 * i + 2]
                h_fac = max(0.0, (bz + 1.48) / 1.25)
                k_co[3 * i] = bx + 0.08 * h_fac * math.sin(t * 2.5 + bx + by)
                k_co[3 * i + 1] = by + 0.06 * h_fac * math.cos(t * 2.2 + bx * 0.8)
            kelp.data.vertices.foreach_set("co", k_co)
            kelp.data.update()
        if fish:
            fish.location = (fish_loc0.x + 0.28 * math.sin(t * 1.3), fish_loc0.y + 0.16 * math.cos(t * 1.3), fish_loc0.z + 0.04 * math.sin(t * 2.6))

        # 5. Soaring gulls gently circling & banking around lighthouse tower!
        if gulls and gulls_base_co is not None:
            g_ang = 0.42 * math.sin(u * math.tau)  # smooth scenic soar back & forth across hero sky
            g_dz = 0.24 * math.sin(t * 2.1)
            ca, sa = math.cos(g_ang), math.sin(g_ang)
            cx, cy = 2.00, 2.30
            g_co = gulls_base_co.copy()
            for i in range(len(gulls_base_co) // 3):
                dx = gulls_base_co[3 * i] - cx
                dy = gulls_base_co[3 * i + 1] - cy
                g_co[3 * i] = cx + dx * ca - dy * sa
                g_co[3 * i + 1] = cy + dx * sa + dy * ca
                g_co[3 * i + 2] = gulls_base_co[3 * i + 2] + g_dz
            gulls.data.vertices.foreach_set("co", g_co)
            gulls.data.update()

        # 6. Rising drifting chimney smoke puffs
        for ob, ph in smoke_puffs:
            p = (ph + u * 1.5) % 1.0
            ob.location = (
                chimney_origin.x + 1.85 * p + 0.14 * math.sin(p * 6.0 + ph * 6.28),
                chimney_origin.y + 1.15 * p + 0.10 * math.cos(p * 5.0),
                chimney_origin.z + 1.95 * (p ** 0.88),
            )
            # Grow organically then gently shrink away at top
            fade_in = min(1.0, p / 0.12)
            fade_out = min(1.0, (1.0 - p) / 0.22)
            rad = (0.14 + 0.34 * p) * fade_in * fade_out
            ob.scale = (rad * 1.15, rad * 0.95, rad * 0.85)

    return update


# ==============================================================================
# SCENE 5: 斜顶阁楼里的摄影暗房与桌搭工作室 (Spinning Vinyl + Swaying Film/Prints + Skylight Dust Motes + Tri-Color Breathing)
# ==============================================================================
def setup_05_darkroom(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["hero"]
    scene.camera = cam
    cam_update = make_orbit_updater(cam, (0.0, 0.0, 2.00), deg_span=8.5, dz_span=-0.38, scale_end_ratio=0.94)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Spinning vinyl record & platter
    vinyl_objs = [(bpy.data.objects[n], bpy.data.objects[n].rotation_euler.copy()) for n in ("Turntable_VinylLP", "Turntable_CenterLabel", "Turntable_Platter") if n in bpy.data.objects]

    # 2. Hanging B&W prints & perforated 35mm Kodak film strips gentle pendulum air-draft sway
    hanging = []
    rng = random.Random(202605)
    for ob in bpy.data.objects:
        if ob.name.startswith("HangingPrint_") or ob.name.startswith("HangingFilmStrip_") or ob.name.startswith("FilmWeightClip_"):
            hanging.append((ob, ob.rotation_euler.copy(), rng.uniform(0.0, math.tau), rng.uniform(1.6, 2.5), rng.uniform(0.045, 0.085)))

    # 3. Floating sunlit/moonlit dust motes drifting lazily inside the cool sapphire skylight beam!
    mote_mat = bpy.data.materials.new("Anim_MoonDustMote")
    mote_mat.use_nodes = True
    nt = mote_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.76, 0.88, 1.0, 1.0)
    em.inputs["Strength"].default_value = 3.2
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.55
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    bm_m = bmesh.new()
    bmesh.ops.create_icosphere(bm_m, subdivisions=1, radius=0.018)
    mote_mesh = bpy.data.meshes.new("DustMote_Unit")
    bm_m.to_mesh(mote_mesh)
    bm_m.free()
    mote_mesh.materials.append(mote_mat)

    motes = []
    for i in range(62):
        ob = bpy.data.objects.new(f"MoonDust_{i}", mote_mesh)
        col_anim.objects.link(ob)
        # Distributed along diagonal skylight moonbeam path from (1.8, 2.8, 3.8) down to (0.6, -0.8, 0.4)
        s_along = rng.uniform(0.05, 0.95)
        x0 = 1.75 - 1.05 * s_along + rng.uniform(-0.95, 0.95)
        y0 = 2.65 - 3.10 * s_along + rng.uniform(-0.85, 0.85)
        z0 = 3.65 - 3.05 * s_along + rng.uniform(-0.35, 0.35)
        motes.append((ob, Vector((x0, y0, z0)), rng.uniform(0, 6.28), rng.uniform(0.6, 1.3), rng.uniform(0.65, 1.35)))

    # 4. Soft indoor draft on trailing skylight vines & Monstera leaves
    vine_objs = []
    for vname in ("TrailingVines_LeavesDark", "TrailingVines_LeavesLight", "TrailingVines_Stems"):
        ob = bpy.data.objects.get(vname)
        if ob and ob.type == "MESH":
            co = [0.0] * (len(ob.data.vertices) * 3)
            ob.data.vertices.foreach_get("co", co)
            vine_objs.append((ob, co))

    # 5. Tri-color light life (Edison warm shimmer, Ruby safelight pulse, Enlarger exposure pulse, Moonbeam slow drift)
    edisons = [(bpy.data.objects[f"Light_EdisonBulb_{i}"], bpy.data.objects[f"Light_EdisonBulb_{i}"].data.energy) for i in range(4) if f"Light_EdisonBulb_{i}" in bpy.data.objects]
    safe_pt = bpy.data.objects.get("Light_Darkroom_SafelightPoint")
    safe_e0 = safe_pt.data.energy if safe_pt else 165.0
    enlarger = bpy.data.objects.get("Light_Darkroom_EnlargerBeam")
    enl_e0 = enlarger.data.energy if enlarger else 18.0
    moon = bpy.data.objects.get("Light_Skylight_Moonbeam")
    moon_rot0 = moon.rotation_euler.copy() if moon else None

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Spinning vinyl LP (33.3 RPM = 3.49 rad/s)
        for ob, rot0 in vinyl_objs:
            ob.rotation_euler = (rot0.x, rot0.y, rot0.z - t * 3.49)

        # Swaying prints & film strips
        for ob, rot0, ph, freq, amp in hanging:
            ob.rotation_euler = (rot0.x + amp * math.sin(t * freq + ph), rot0.y + amp * 0.45 * math.cos(t * freq * 0.8 + ph), rot0.z)

        # Floating moonbeam dust motes
        for ob, p0, ph, spd, sc in motes:
            ob.location = (
                p0.x + 0.14 * math.sin(t * spd + ph),
                p0.y + 0.12 * math.cos(t * spd * 0.85 + ph),
                p0.z + 0.18 * math.sin(t * spd * 0.7 + ph * 1.3),
            )
            twinkle = sc * (0.65 + 0.35 * math.sin(t * 2.4 + ph * 2.0))
            ob.scale = (twinkle, twinkle, twinkle)

        # Trailing skylight pothos vines soft drift
        for ob, base_co in vine_objs:
            new_co = base_co.copy()
            for i in range(len(base_co) // 3):
                bx, by, bz = base_co[3 * i], base_co[3 * i + 1], base_co[3 * i + 2]
                w_h = max(0.0, min(1.0, (4.2 - bz) / 2.2))
                new_co[3 * i] = bx + 0.042 * w_h * math.sin(t * 2.1 + bx * 0.9 + bz)
                new_co[3 * i + 1] = by + 0.032 * w_h * math.cos(t * 1.9 + by)
            ob.data.vertices.foreach_set("co", new_co)
            ob.data.update()

        # Tri-color light life
        for idx, (lo, e0) in enumerate(edisons):
            lo.data.energy = e0 * (1.0 + 0.12 * math.sin(t * 4.2 + idx * 1.7))
        if safe_pt:
            safe_pt.data.energy = safe_e0 * (1.0 + 0.10 * math.sin(t * 1.9))
        if enlarger:
            # Subtle realistic darkroom enlarger print exposure brighten between 1.5s and 3.5s
            pulse = smoothstep((t - 1.2) / 0.5) * (1.0 - smoothstep((t - 3.4) / 0.5))
            enlarger.data.energy = enl_e0 * (1.0 + 2.2 * pulse)
        if moon:
            moon.rotation_euler = (moon_rot0.x + math.radians(2.8 * (u - 0.5)), moon_rot0.y + math.radians(3.5 * math.sin(u * math.pi)), moon_rot0.z)

    return update


SETUP_MAP = {
    "01_ginkgo":     setup_01_ginkgo,
    "02_konbini":    setup_02_konbini,
    "04_lighthouse": setup_04_lighthouse,
    "05_darkroom":   setup_05_darkroom,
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

    # Note: disable persistent_data on scenes with per-frame mesh vertex deformation (01, 04, 05) or verify!
    # Actually Blender Cycles refreshes updated mesh vertices cleanly with persistent_data=True in 5.2,
    # and we verify frames 1, 75, 150 in preview mode!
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
        # Brief breather to keep fan acoustics calm
        if args.mode == "full":
            time.sleep(0.15)
        if idx == 1 or idx % 25 == 0 or idx == len(frame_list):
            elapsed = time.time() - t0
            print(f"[{args.scene}] {idx}/{len(frame_list)} (frame {f:04d}) elapsed={elapsed:.1f}s ({elapsed/idx:.2f}s/f)", flush=True)


if __name__ == "__main__":
    main()
