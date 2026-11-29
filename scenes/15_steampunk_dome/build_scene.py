"""Master Scene Builder & Quiet GPU/2-Core Renderer for Diorama #9:
'蒸汽朋克浮空温室与黄铜飞艇' (Steampunk Floating Island Botanical Glasshouse Conservatory,
Interlocking Brass Clockwork Gears & Moored Canvas Airship Dock).

Usage (ALWAYS run with BelowNormal priority, 2-core affinity 0x0C, and -t 2):
  Draft (1024x1024, 48 samples):
    blender.exe -b -t 2 --factory-startup --python build_scene.py -- --mode draft
  Final (1920x1920, 128 samples):
    blender.exe -b -t 2 --factory-startup --python build_scene.py -- --mode final
"""

import argparse
import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import materials
import sky_island
import conservatory_gears
import airship_dock


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["draft", "final"], default="draft")
    parser.add_argument("--views", nargs="*", default=["hero", "close1", "close2", "alt"])
    return parser.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render_engine(mode: str):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    # STRICT QUIET 2-CORE CPU LIMIT (user requested quiet fans!)
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2

    # Enable RTX 5070 Ti OPTIX GPU (fallback CUDA), disable CPU compute device
    prefs = bpy.context.preferences.addons["cycles"].preferences
    gpu_enabled = False
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            devs = [d for d in prefs.devices if d.type == backend]
            if devs:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                print(f"[GPU] Enabled Cycles backend: {backend} ({[d.name for d in devs]})")
                gpu_enabled = True
                break
        except Exception as exc:
            print(f"[GPU] Backend {backend} unavailable: {exc}")

    scene.cycles.device = "GPU" if gpu_enabled else "CPU"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015 if mode == "final" else 0.03
    scene.cycles.samples = 128 if mode == "final" else 48
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 10

    # GPU-accelerated OpenImageDenoise (zero CPU fan spike!)
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_use_gpu = True

    # Resolution
    res = 1920 if mode == "final" else 1024
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"

    # Color management: AgX + Medium High Contrast
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.12
    scene.view_settings.gamma = 1.0


def setup_world_and_lighting(col):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("SkyWorld_GoldenHour")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (700, 0)

    # Dreamy high-altitude golden-hour azure-apricot sky gradient for Camera Ray
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (180, 320)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 120)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-520, 120)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Smooth vertical sky gradient tuned for camera ray Z in [-0.52..+0.24]:
    # Dreamy Ghibli Laputa high-altitude pastel azure-to-apricot sky backdrop!
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-320, 120)
    mr.inputs["From Min"].default_value = -0.52
    mr.inputs["From Max"].default_value = 0.24
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.location = (-80, 140)
    # Lower horizon mist: warm golden-apricot glow; upper sky: luminous Laputa azure!
    mix_sky.inputs[6].default_value = (0.80, 0.65, 0.52, 1.0)
    mix_sky.inputs[7].default_value = (0.22, 0.46, 0.82, 1.0)
    nt.links.new(mr.outputs["Result"], mix_sky.inputs[0])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (180, 140)
    bg_cam.inputs["Strength"].default_value = 1.08
    nt.links.new(mix_sky.outputs[2], bg_cam.inputs["Color"])

    # Crisp cool-azure sky ambient illumination for GI & rich metallic reflections
    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.location = (180, -80)
    bg_env.inputs["Color"].default_value = (0.42, 0.58, 0.82, 1.0)
    bg_env.inputs["Strength"].default_value = 0.76

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (440, 60)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # 1. Hero Golden-Hour Directional Sun (elevation ~26 deg, raking warmly from front-right!)
    sun_data = bpy.data.lights.new("Sun_GoldenHour", type="SUN")
    sun_data.energy = 5.4
    sun_data.color = (1.0, 0.83, 0.58)
    sun_data.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("Sun_GoldenHour", sun_data)
    sun_obj.rotation_euler = (math.radians(64.0), math.radians(6.0), math.radians(36.0))
    col.objects.link(sun_obj)

    # 2. Cool Sky Rim / Back-Left Kicker Area Light
    rim_data = bpy.data.lights.new("Area_SkyRim", type="AREA")
    rim_data.energy = 280.0
    rim_data.color = (0.60, 0.80, 1.0)
    rim_data.size = 6.5
    rim_obj = bpy.data.objects.new("Area_SkyRim", rim_data)
    rim_obj.location = (-8.5, 6.5, 6.2)
    direction = (Vector((0.0, 0.0, 2.2)) - rim_obj.location).normalized()
    rim_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(rim_obj)

    # 3. Warm Practical Lights: Conservatory Jewel-Box Interior, Blazing Boiler Firebox, Dock & Aether Core!
    point_lights = [
        ("Light_Conservatory_Low", (0.95, 0.85, 2.25), (1.0, 0.74, 0.34), 195.0, 0.45),
        ("Light_Conservatory_High", (0.95, 0.95, 4.15), (1.0, 0.78, 0.40), 155.0, 0.55),
        ("Light_Conservatory_Door", (0.65, -1.65, 1.95), (1.0, 0.68, 0.28), 70.0, 0.30),
        ("Light_Boiler_Firebox", (-3.72, -0.24, 1.32), (1.0, 0.36, 0.06), 175.0, 0.20),
        ("Light_Clockwork_Accent", (-1.92, -1.65, 1.95), (1.0, 0.78, 0.46), 55.0, 0.35),
        ("Light_Airship_Gondola", (-4.55, -3.35, 3.15), (1.0, 0.68, 0.28), 85.0, 0.35),
        ("Light_Dock_Lantern", (-3.85, -3.20, 2.20), (1.0, 0.70, 0.30), 65.0, 0.25),
        ("Light_Aether_Core", (0.0, 0.0, -4.55), (0.30, 0.90, 1.0), 210.0, 0.60),
    ]
    for name, loc, col_rgb, energy, rad in point_lights:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color = col_rgb
        ld.energy = energy
        ld.shadow_soft_size = rad
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)


def make_camera(name: str, loc, target, lens: float, col):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.1
    cam_data.clip_end = 200.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = Vector(loc)
    direction = (Vector(target) - cam_obj.location).normalized()
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam_obj)
    return cam_obj


def setup_cameras(col) -> dict:
    cams = {
        # 1. Hero Ghibli Establishing View: full floating island, clouds, anchor chains, gears, boiler, moored airship & glowing dome!
        "hero": make_camera("Cam_Hero", (3.2, -17.4, 6.15), (-0.58, -0.25, 1.65), lens=40.0, col=col),
        # 2. Close-up #1: 100% unobstructed 6 interlocking gears, blazing copper boiler, 3 crisp gauges, full brass plaque & glasshouse!
        "close1": make_camera("Cam_Close1_Machinery", (-2.18, -5.45, 2.50), (-1.90, -0.18, 1.74), lens=37.5, col=col),
        # 3. Close-up #2: Moored striped canvas airship ('NO. 07'), clear leather straps, 4 glowing portholes, stern props, pennant & pier!
        "close2": make_camera("Cam_Close2_Airship", (-1.85, -9.20, 4.25), (-4.62, -3.05, 3.22), lens=42.5, col=col),
        # 4. Alt Right 3/4 View: Conservatory portico, lush interior botanicals & chart, horizontal brick, compass plaza & airship beyond!
        "alt": make_camera("Cam_Alt_Right34", (12.4, -10.2, 5.25), (0.15, 0.05, 1.80), lens=42.0, col=col),
    }
    return cams


def main():
    args = parse_args()
    clear_scene()
    setup_render_engine(args.mode)

    scene = bpy.context.scene
    root_col = scene.collection
    col_env = bpy.data.collections.new("01_SkyIsland")
    col_cons = bpy.data.collections.new("02_Conservatory_Clockwork")
    col_air = bpy.data.collections.new("03_Airship_Dock")
    col_light = bpy.data.collections.new("04_Lights_Cameras")
    for c in (col_env, col_cons, col_air, col_light):
        root_col.children.link(c)

    print("[Build] Creating PBR materials...")
    mats = materials.create_all_materials()

    print("[Build] Building floating sky-island, rings, chains, clouds & promenade deck...")
    sky_island.build_sky_island(mats, col_env)

    print("[Build] Building Victorian botanical conservatory dome, interior & interlocking clockwork/boiler...")
    conservatory_gears.build_conservatory(mats, col_cons)
    conservatory_gears.build_botanical_interior(mats, col_cons)
    conservatory_gears.build_clockwork_and_boiler(mats, col_cons)

    print("[Build] Building cantilevered timber pier & moored striped mini-airship...")
    airship_dock.build_airship_and_dock(mats, col_air)

    print("[Build] Setting up golden-hour lighting & showcase cameras...")
    setup_world_and_lighting(col_light)
    cams = setup_cameras(col_light)
    scene.camera = cams["hero"]

    # Pack all external PIL textures into the .blend file & save!
    bpy.ops.file.pack_all()
    blend_path = os.path.join(SCRIPT_DIR, "steampunk_greenhouse.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[Save] Saved packed blend file: {blend_path}")

    # Render requested views
    renders_dir = os.path.join(SCRIPT_DIR, "renders")
    os.makedirs(renders_dir, exist_ok=True)
    prefix = "final" if args.mode == "final" else "draft"

    for vname in args.views:
        if vname not in cams:
            continue
        scene.camera = cams[vname]
        out_path = os.path.join(renders_dir, f"{prefix}_{vname}.png")
        scene.render.filepath = out_path
        print(f"[Render] Rendering {prefix}_{vname}.png ({scene.render.resolution_x}x{scene.render.resolution_y}, {scene.cycles.samples} spp)...")
        bpy.ops.render.render(write_still=True)
        print(f"[Render] Finished {out_path}")


if __name__ == "__main__":
    main()
