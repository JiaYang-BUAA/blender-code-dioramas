"""Master builder for Diorama #7: Snowy Night Hot-Spring Ryokan Inn & Steaming Bamboo Rotenburo Bath
(雪夜温泉旅馆与竹林风吕).

Enforces strict quiet 2-core CPU limit + OPTIX GPU + GPU OIDN + AgX Medium High Contrast.
"""
import os
import sys
import math
import argparse
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from materials import build_material_library
from terrain_pool import ensure_collection, build_terrain_and_pool, WATER_Z
from ryokan_inn import build_ryokan_inn
from winter_props import build_winter_props_and_flora


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_render(samples=48, res=1024):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015

    # Mandatory quiet 2-core CPU cap + GPU OpenImageDenoise!
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass

    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.volume_bounces = 2
    scene.cycles.volume_step_rate = 0.65
    scene.cycles.volume_max_steps = 96

    # Enable RTX 5070 Ti OPTIX (fallback CUDA)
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
                print(f"[Cycles] Active GPU backend: {backend} (threads=2 quiet mode + GPU OIDN)")
                break
        except Exception:
            continue

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.04


def _add_point_light(col, name, loc, energy, color, radius=0.20):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    col.objects.link(lo)
    return lo


def _add_area_light(col, name, loc, target, energy, color, size_x, size_y=None):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    if size_y is not None:
        ld.shape = "RECTANGLE"
        ld.size = size_x
        ld.size_y = size_y
    else:
        ld.shape = "DISK"
        ld.size = size_x
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo)
    return lo


def setup_lighting_and_world(ryokan_info, props_info):
    col = ensure_collection("04_Lights_And_Cameras")
    scene = bpy.context.scene

    # 1. Midnight-Winter Navy-Indigo World (Camera Ray backdrop = (0.035, 0.055, 0.095) linear)
    world = bpy.data.worlds.new("Snow_Onsen_Night_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (560, 0)
    lp = nt.nodes.new("ShaderNodeLightPath"); lp.location = (-200, 220)

    # Serene deep midnight-winter navy-indigo backdrop for camera rays!
    bg_cam = nt.nodes.new("ShaderNodeBackground"); bg_cam.location = (60, 120)
    bg_cam.inputs["Color"].default_value = (0.035, 0.055, 0.095, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0

    # Gentle cool night-sky ambient fill so shadowed snowdrifts glow crisp alpine winter blue!
    bg_fill = nt.nodes.new("ShaderNodeBackground"); bg_fill.location = (60, -100)
    bg_fill.inputs["Color"].default_value = (0.14, 0.24, 0.44, 1.0)
    bg_fill.inputs["Strength"].default_value = 0.58

    mix_bg = nt.nodes.new("ShaderNodeMixShader"); mix_bg.location = (320, 40)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_bg.inputs["Fac"])
    nt.links.new(bg_fill.outputs["Background"], mix_bg.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

    # 2. Cool Silver-Blue Winter Moonlight (SUN, (0.58, 0.76, 1.0), energy = 1.65)
    # Sculpting cool blue shadows across the snowdrifts, bamboo grove, and snowy roofs!
    sun_d = bpy.data.lights.new("Sun_Winter_Moonlight", type="SUN")
    sun_d.energy = 1.65
    sun_d.color = (0.58, 0.76, 1.0)
    sun_d.angle = math.radians(2.8)
    sun_o = bpy.data.objects.new("Sun_Winter_Moonlight", sun_d)
    sun_o.rotation_euler = (math.radians(48), math.radians(-16), math.radians(-132))
    col.objects.link(sun_o)

    # Subtle cool moonlight rim from back-left to catch rising steam plumes, snowy bamboo & roof snow edges!
    _add_area_light(
        col, "Area_Moon_BackRim",
        loc=(-9.5, 9.5, 8.8), target=(-1.0, -0.5, 1.5),
        energy=160.0, color=(0.56, 0.76, 1.0), size_x=8.5
    )

    # 3. RICH GOLDEN-AMBER TUNGSTEN INTERIOR & LANTERN WARMTH (2600K: (1.0, 0.64, 0.28))
    warm_2600k = (1.0, 0.64, 0.28)
    amber_deep = (1.0, 0.54, 0.20)

    # 1F Front Shoji veranda spill (casts golden warmth across veranda tea set, snow & stepping stones!)
    _add_area_light(
        col, "Light_1F_Veranda_Spill",
        loc=(1.85, 0.62, 1.72), target=(1.55, -2.15, 0.20),
        energy=145.0, color=warm_2600k, size_x=2.2, size_y=1.4
    )
    # 1F Bathhouse entrance warm glow illuminating Noren curtain & entrance step!
    _add_area_light(
        col, "Light_1F_Entrance_Warm",
        loc=(3.92, 0.65, 1.78), target=(3.92, -1.55, 0.25),
        energy=115.0, color=amber_deep, size_x=1.5, size_y=1.4
    )
    # Dedicated gentle warm accent washing the raised '雪见温泉' signboard so carved gold text gleams crisply!
    l_sign = _add_area_light(
        col, "Light_Signboard_Accent",
        loc=(3.92, -1.78, 3.38), target=(3.92, -0.80, 3.14),
        energy=28.0, color=(1.0, 0.78, 0.46), size_x=1.35, size_y=0.35
    )
    l_sign.visible_camera = False
    l_sign.visible_glossy = False
    # 1F Pool-Facing Shoji warm spill reflecting golden shimmer onto the turquoise hot spring & steam!
    _add_area_light(
        col, "Light_1F_PoolSide_Spill",
        loc=(0.35, 2.22, 1.78), target=(-2.45, -1.15, 0.10),
        energy=150.0, color=warm_2600k, size_x=2.2, size_y=1.4
    )
    # 2F Balcony Shoji warm glow washing the snow-capped 2F handrail & 1F roof snow pillows!
    _add_area_light(
        col, "Light_2F_Balcony_Spill",
        loc=(2.76, 1.05, 4.15), target=(2.45, -1.85, 2.65),
        energy=115.0, color=warm_2600k, size_x=3.2, size_y=1.1
    )
    # 2F Right Wall window warm accent (so 'alt' view right side glows invitingly!)
    _add_area_light(
        col, "Light_Right_Facade_Warm",
        loc=(5.25, 2.65, 2.55), target=(7.5, 2.1, 0.4),
        energy=76.0, color=warm_2600k, size_x=1.8, size_y=2.2
    )

    # Hanging Washi Lantern practical point lights
    for idx, lloc in enumerate(ryokan_info["lantern_locs"]):
        _add_point_light(col, f"Light_WashiLantern_{idx}", lloc, energy=62.0, color=(1.0, 0.60, 0.22), radius=0.18)

    # Stone Lantern warm candle point lights casting patterned shadows across snow & path!
    for idx, spos in enumerate(props_info["stone_lantern_lights"]):
        _add_point_light(col, f"Light_StoneLantern_{idx}", spos, energy=56.0 if idx == 0 else 38.0,
                         color=(1.0, 0.56, 0.16), radius=0.06)

    # 4. ENCHANTING EMERALD-AQUA UNDERWATER HOT-SPRING GLOW
    # CRITICAL: visible_camera/transmission/glossy = False so ZERO blinding white light boxes appear in water!
    aqua_glow = (0.08, 0.94, 0.88)
    uw_lights = [
        _add_area_light(
            col, "Light_Pool_Underwater_Main",
            loc=(-2.05, -2.12, WATER_Z - 0.16), target=(-2.05, -2.12, -2.0),
            energy=220.0, color=aqua_glow, size_x=2.8, size_y=2.2
        ),
        _add_area_light(
            col, "Light_Pool_Underwater_Cove",
            loc=(-3.18, -0.98, WATER_Z - 0.14), target=(-3.18, -0.98, -2.0),
            energy=115.0, color=(0.12, 0.96, 0.92), size_x=1.4, size_y=1.2
        ),
        # Soft upward aqua bounce illuminating the surrounding mossy rocks & rising wispy volumetric steam!
        _add_point_light(
            col, "Light_Steam_AquaLift_C",
            loc=(-2.15, -2.02, WATER_Z + 0.36), energy=48.0, color=(0.18, 0.94, 0.90), radius=0.95
        ),
        _add_point_light(
            col, "Light_Steam_AquaLift_NW",
            loc=(-3.15, -1.05, WATER_Z + 0.42), energy=32.0, color=(0.20, 0.95, 0.92), radius=0.75
        ),
    ]
    for lo in uw_lights:
        lo.visible_camera = False
        lo.visible_transmission = False
        lo.visible_glossy = False


def _create_camera(col, name, loc, target, lens=44.0, fstop=4.0, use_dof=False):
    cam_d = bpy.data.cameras.new(name)
    cam_d.lens = lens
    cam_d.clip_start = 0.1
    cam_d.clip_end = 200.0
    if use_dof:
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = (Vector(target) - Vector(loc)).length
        cam_d.dof.aperture_fstop = fstop
    cam_o = bpy.data.objects.new(name, cam_d)
    cam_o.location = loc
    cam_o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam_o)
    return cam_o


def setup_cameras():
    col = ensure_collection("04_Lights_And_Cameras")
    cams = {}

    # 1. Hero Front-Left 3/4 Isometric Diorama Showcase (full 12x12 cutaway terrace, steaming pool + ryokan + bamboo!)
    cams["hero"] = _create_camera(
        col, "Cam_Hero",
        loc=(-13.8, -14.4, 11.4),
        target=(0.18, 0.35, 1.95),
        lens=44.0, use_dof=False
    )

    # 2. Close1: Steaming Rotenburo Pool, Floating Sake Tray, Bath Bucket & Towel, Bamboo Shishi-Odoshi & Yukimi Stone Lantern!
    cams["close1"] = _create_camera(
        col, "Cam_Close1_Pool",
        loc=(-0.55, -8.25, 3.38),
        target=(-1.42, -2.02, 0.34),
        lens=42.0, fstop=4.8, use_dof=True
    )

    # 3. Close2: Snow-Capped Ryokan Shoji Veranda, Tea Set, Crimson Noren ('温|ゆ|泉'), '雪见温泉' Signboard & Hanging Washi Lanterns!
    cams["close2"] = _create_camera(
        col, "Cam_Close2_Ryokan",
        loc=(1.25, -7.45, 3.08),
        target=(2.68, 0.68, 2.12),
        lens=44.0, fstop=4.8, use_dof=True
    )

    # 4. Alt: Right 3/4 Showcase View (Ryokan entrance, stepping-stone garden path, snow-capped pine, pool & bamboo backdrop!)
    cams["alt"] = _create_camera(
        col, "Cam_Alt_Right34",
        loc=(13.6, -14.2, 10.8),
        target=(0.05, 0.35, 1.95),
        lens=44.0, use_dof=False
    )

    bpy.context.scene.camera = cams["hero"]
    return cams


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["draft", "final", "build_only"], default="draft")
    parser.add_argument("--views", nargs="*", default=["hero", "close1", "close2", "alt"])
    args = parser.parse_args(argv)

    reset_scene()
    samples = 48 if args.mode == "draft" else 128
    res = 1024 if args.mode == "draft" else 1920
    configure_render(samples=samples, res=res)

    mats = build_material_library()
    terrain_info = build_terrain_and_pool(mats)
    ryokan_info = build_ryokan_inn(mats)
    props_info = build_winter_props_and_flora(mats, terrain_info)
    setup_lighting_and_world(ryokan_info, props_info)
    cams = setup_cameras()

    # Pack all PIL textures into snow_onsen.blend
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print("[Warn] pack_all:", e)

    blend_path = os.path.join(SCRIPT_DIR, "snow_onsen.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[Saved] {blend_path}")

    if args.mode == "build_only":
        return

    render_dir = os.path.join(SCRIPT_DIR, "renders")
    os.makedirs(render_dir, exist_ok=True)
    prefix = "draft" if args.mode == "draft" else "final"

    scene = bpy.context.scene
    for vname in args.views:
        if vname not in cams:
            continue
        scene.camera = cams[vname]
        out_png = os.path.join(render_dir, f"{prefix}_{vname}.png")
        scene.render.filepath = out_png
        print(f"[Render] {vname} -> {out_png} ({res}x{res}, {samples} samples)...")
        bpy.ops.render.render(write_still=True)
        print(f"[Done]   {out_png}")


if __name__ == "__main__":
    main()
