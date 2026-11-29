"""Orchestrator for Diorama #14: Vertical Above-Ground + Subterranean Cutaway Monolith
("山城穿楼轻轨与地下发光地铁站").

Builds all 3 vertically stacked tiers, configures Cycles GPU (OptiX/CUDA, CPU disabled,
FIXED 2 threads, OpenImageDenoise GPU, AgX Medium High Contrast), sets up multi-tier
color-temperature lighting & misty mountain-dusk backdrop, packs textures, saves
vertical_metro_city.blend, and renders hero / close1 / close2 / alt views.

Usage:
  blender.exe -b -t 2 --factory-startup --python build_scene.py -- --mode draft
  blender.exe -b -t 2 --factory-startup --python build_scene.py -- --mode final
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

from materials import build_material_library, get_or_create_collection
from subterranean_metro import build_subterranean_tier
from hillside_and_tower import build_hillside_and_tower
from monorail_and_props import build_monorail_and_props

BLEND_PATH = os.path.join(SCRIPT_DIR, "vertical_metro_city.blend")
RENDER_DIR = os.path.join(SCRIPT_DIR, "renders")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles_gpu(samples=48, res=1024):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 0
    scene.cycles.sample_clamp_indirect = 8.0

    # STRICT quiet hardware limits: fixed 2 threads + GPU denoiser + CPU disabled for Cycles compute
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_use_gpu = True

    # Configure Cycles GPU backend: prefer OPTIX, fallback to CUDA, disable CPU compute
    prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen_backend = None
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpu_devs = [d for d in prefs.devices if d.type == backend]
            if gpu_devs:
                chosen_backend = backend
                break
        except Exception:
            continue

    if chosen_backend:
        prefs.compute_device_type = chosen_backend
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = (dev.type != "CPU")
        print(f"[Cycles] Enabled GPU backend: {chosen_backend}; devices: {[(d.name, d.type, d.use) for d in prefs.devices]}")
    else:
        print("[Cycles] WARNING: No OPTIX/CUDA GPU found; falling back gracefully.")

    # Resolution & Color Management (AgX - Medium High Contrast)
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.05


def setup_twilight_world():
    """Serene misty mountain-dusk studio backdrop (Is Camera Ray via LightPath) + subtle cool GI."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Mountain_Dusk_World")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (620, 0)

    # Camera-ray smooth vertical twilight gradient using Window Y
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Window"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.010, 0.017, 0.036, 1.0)  # Deep subterranean slate-navy bottom
    e1 = ramp.color_ramp.elements.new(0.46)
    e1.color = (0.032, 0.052, 0.098, 1.0)                           # Misty mountain-dusk mid glow
    ramp.color_ramp.elements[2].position = 1.0
    ramp.color_ramp.elements[2].color = (0.008, 0.015, 0.034, 1.0)  # Nocturnal twilight top
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    # Subtle twilight GI for non-camera rays so directional moonlight & interior emissives sing with rich contrast!
    bg_gi = nt.nodes.new("ShaderNodeBackground")
    bg_gi.inputs["Color"].default_value = (0.050, 0.078, 0.135, 1.0)
    bg_gi.inputs["Strength"].default_value = 0.22

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_gi.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _point_object_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _add_area_light(name, loc, target, color, energy, size_x, size_y=None, spread_deg=110.0, col_name="Lighting"):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.color = color
    ld.energy = energy
    ld.shape = "RECTANGLE" if size_y is not None else "SQUARE"
    ld.size = size_x
    if size_y is not None:
        ld.size_y = size_y
    ld.spread = math.radians(spread_deg)

    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    _point_object_at(obj, target)
    # CRITICAL: zero floating white/bright boxes behind glass screen doors or glossy reflections!
    obj.visible_camera = False
    obj.visible_transmission = False
    obj.visible_glossy = False
    get_or_create_collection(col_name).objects.link(obj)
    return obj


def _add_point_light(name, loc, color, energy, radius=0.18, col_name="Lighting"):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color = color
    ld.energy = energy
    ld.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.visible_camera = False
    obj.visible_transmission = False
    obj.visible_glossy = False
    get_or_create_collection(col_name).objects.link(obj)
    return obj


def setup_lighting():
    """Dramatic vertical color-temperature contrast lighting across all 3 tiers."""
    # --- Studio Twilight Key / Rim / Fill (cinematic cool moonlight sculpting the vertical monolith!) ---
    _add_area_light(
        "Key_Twilight_Moon",
        loc=(-11.5, -10.0, 11.5),
        target=(0.3, 0.0, 2.2),
        color=(0.62, 0.78, 1.0),
        energy=780.0,
        size_x=6.0,
        size_y=7.5,
        spread_deg=90.0,
    )
    _add_area_light(
        "Rim_Twilight_Right",
        loc=(11.5, -4.5, 8.8),
        target=(0.5, 0.5, 1.2),
        color=(0.50, 0.70, 1.0),
        energy=680.0,
        size_x=5.0,
        size_y=8.5,
        spread_deg=82.0,
    )
    _add_area_light(
        "Fill_Cutaway_Front",
        loc=(1.5, -12.0, -2.5),
        target=(0.2, -1.5, -2.2),
        color=(0.50, 0.68, 0.96),
        energy=145.0,
        size_x=8.0,
        size_y=5.5,
        spread_deg=110.0,
    )
    _add_area_light(
        "Rim_Rooftop_Back",
        loc=(-4.5, 10.5, 11.0),
        target=(0.4, 1.0, 5.5),
        color=(0.56, 0.76, 1.0),
        energy=480.0,
        size_x=5.5,
        size_y=4.0,
        spread_deg=85.0,
    )

    # --- TIER 1: Subterranean Metro Station Cool Architectural Fluorescent + Warm Subway Cabin ---
    _add_area_light(
        "Metro_Platform_Fluor_Main",
        loc=(-1.25, -2.25, -1.72),
        target=(-1.25, -2.25, -3.90),
        color=(0.74, 0.93, 1.0),
        energy=185.0,
        size_x=3.8,
        size_y=1.6,
        spread_deg=105.0,
    )
    _add_area_light(
        "Metro_Escalator_Wash",
        loc=(2.10, -2.35, -1.65),
        target=(2.10, -2.35, -3.20),
        color=(0.60, 0.90, 1.0),
        energy=105.0,
        size_x=2.2,
        size_y=0.9,
        spread_deg=95.0,
    )
    # Controlled warm cabin glow inside Subway Train so teal seats & grab poles read with tactile clarity!
    _add_area_light(
        "Subway_Cabin_Warm",
        loc=(-1.20, 0.02, -2.26),
        target=(-1.20, 0.02, -3.65),
        color=(1.0, 0.74, 0.36),
        energy=42.0,
        size_x=4.0,
        size_y=0.8,
        spread_deg=110.0,
    )
    _add_point_light("Subway_Headlight_Glow", (-4.18, 0.02, -3.45), (1.0, 0.90, 0.66), energy=45.0, radius=0.18)
    _add_area_light(
        "Subterranean_Pipes_Fill",
        loc=(0.5, -5.8, -4.6),
        target=(0.5, -3.3, -4.6),
        color=(0.64, 0.80, 1.0),
        energy=68.0,
        size_x=6.0,
        size_y=1.2,
        spread_deg=100.0,
    )

    # --- TIER 2: Hillside Street, Metro Exit Canopy & Sizzling Warm Noodle Stall (2600K) ---
    # Balanced rich amber glow so lanterns glow crimson-red, menu board stays sharp & steam pops!
    _add_area_light(
        "Noodle_Shop_Warm_Core",
        loc=(-0.90, -1.28, 1.50),
        target=(-0.90, -1.55, -0.20),
        color=(1.0, 0.48, 0.14),
        energy=52.0,
        size_x=1.6,
        size_y=0.9,
        spread_deg=110.0,
    )
    _add_point_light("Noodle_Lantern_Spill", (-0.90, -2.18, 1.12), (1.0, 0.28, 0.06), energy=42.0, radius=0.25)
    _add_area_light(
        "Metro_Canopy_Glow",
        loc=(2.75, -2.28, 0.30),
        target=(2.75, -2.28, -1.44),
        color=(0.56, 0.96, 0.88),
        energy=105.0,
        size_x=1.25,
        size_y=2.0,
        spread_deg=105.0,
    )
    _add_point_light("Plaza_Streetlamp_Light", (-2.78, -2.96, 1.38), (1.0, 0.68, 0.28), energy=52.0, radius=0.20)
    _add_point_light("Hillside_Stairlamp_Light", (-2.88, 0.85, 2.80), (1.0, 0.68, 0.28), energy=58.0, radius=0.20)
    _add_point_light("Right_Alley_Sconce", (3.32, 0.45, 2.22), (1.0, 0.66, 0.28), energy=50.0, radius=0.18)

    # --- TIER 3: Elevated Monorail, Tunnel Portal Interior & Vivid Vertical Neon Accents ---
    _add_area_light(
        "Monorail_Tunnel_Interior",
        loc=(0.45, 0.45, 4.88),
        target=(0.45, 0.45, 3.60),
        color=(0.82, 0.93, 1.0),
        energy=120.0,
        size_x=1.8,
        size_y=3.2,
        spread_deg=105.0,
    )
    # Soft warm interior light inside Monorail lead car so teal seats & grab poles glow warmly!
    _add_area_light(
        "Monorail_Cabin_Warm",
        loc=(0.45, -2.15, 4.76),
        target=(0.45, -2.15, 4.18),
        color=(1.0, 0.76, 0.40),
        energy=28.0,
        size_x=0.65,
        size_y=2.1,
        spread_deg=110.0,
    )
    _add_point_light("Monorail_Headlight_Spill", (0.45, -3.96, 4.20), (1.0, 0.92, 0.72), energy=54.0, radius=0.18)
    _add_point_light("Neon_Coral_Spill", (3.72, -1.25, 5.56), (1.0, 0.18, 0.10), energy=125.0, radius=0.35)
    _add_point_light("Neon_Cyan_Spill", (-2.55, -1.25, 4.55), (0.08, 0.95, 0.82), energy=100.0, radius=0.35)
    _add_point_light("Neon_Nightmarket_Spill", (-2.55, -1.35, 2.28), (1.0, 0.36, 0.22), energy=68.0, radius=0.30)


def _create_camera(name, loc, target, lens=44.0):
    cam_data = bpy.data.cameras.new(name)
    cam_data.type = "PERSP"
    cam_data.lens = lens
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 200.0

    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = loc
    _point_object_at(cam_obj, target)
    get_or_create_collection("Cameras").objects.link(cam_obj)
    return cam_obj


def setup_cameras():
    """Set up all 4 showcase cameras: hero, close1 (Metro Station), close2 (Monorail-Through-Building), alt."""
    cams = {}
    # 1. hero: Charismatic front-left 3/4 showcasing the FULL tall narrow vertical stack with crisp margins!
    cams["hero"] = _create_camera(
        "Cam_Hero",
        loc=(-11.6, -15.6, 3.3),
        target=(0.25, -0.25, 1.25),
        lens=44.0,
    )
    # 2. close1: Intimate close-up framing Subway Train portal nose, ALL signs, open PSD, diagonal escalator, culvert & pipes!
    cams["close1"] = _create_camera(
        "Cam_Close1_Metro",
        loc=(-4.5, -11.4, -2.05),
        target=(-0.25, -1.65, -2.92),
        lens=45.0,
    )
    # 3. close2: Dramatic close-up framing Monorail piercing the Tower + ALL 3 vertical neons + Noodle Stall!
    cams["close2"] = _create_camera(
        "Cam_Close2_Monorail",
        loc=(-5.6, -11.8, 3.55),
        target=(0.55, -0.75, 3.55),
        lens=44.0,
    )
    # 4. alt: Opposite right-3/4 vertical showcase displaying +X geological strata, steel X-bracing, pipes,
    # unobstructed "+X 地铁口 · METRO", "轻轨穿楼", and full 8D Chongqing vertical stacking!
    cams["alt"] = _create_camera(
        "Cam_Alt_Right",
        loc=(12.8, -15.4, 3.9),
        target=(0.30, -0.15, 1.25),
        lens=44.0,
    )
    bpy.context.scene.camera = cams["hero"]
    return cams


def verify_named_objects():
    required = [
        "Monorail_Train_Body",
        "Subway_Train_Body",
        "Escalator_Steps",
        "Noodle_Shop_Steam",
        "Neon_Sign_Panels",
        "Lantern_Emissives",
    ]
    missing = [n for n in required if n not in bpy.data.objects]
    if missing:
        raise RuntimeError(f"Missing required animation-ready named objects: {missing}")
    print(f"[Verify] All {len(required)} required named objects present: {required}")


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("draft", "final", "build_only"), default="draft")
    parser.add_argument("--views", nargs="*", default=["hero", "close1", "close2", "alt"])
    args = parser.parse_args(argv)

    os.makedirs(RENDER_DIR, exist_ok=True)
    clear_scene()

    mats = build_material_library()
    build_subterranean_tier(mats)
    build_hillside_and_tower(mats)
    build_monorail_and_props(mats)
    verify_named_objects()

    setup_twilight_world()
    setup_lighting()
    cams = setup_cameras()

    if args.mode == "final":
        samples, res, prefix = 128, 1920, "final"
    else:
        samples, res, prefix = 48, 1024, "draft"

    configure_cycles_gpu(samples=samples, res=res)

    # Pack all generated PIL textures cleanly inside vertical_metro_city.blend
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[Save] Packed blend saved to {BLEND_PATH}")

    if args.mode == "build_only":
        return

    scene = bpy.context.scene
    for key in args.views:
        if key not in cams:
            continue
        scene.camera = cams[key]
        out_path = os.path.join(RENDER_DIR, f"{prefix}_{key}.png")
        scene.render.filepath = out_path
        print(f"[Render] Rendering {prefix}_{key} ({res}x{res}, {samples} samples) -> {out_path}")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
