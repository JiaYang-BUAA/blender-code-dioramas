"""Master scene assembly & quiet low-noise Cycles GPU rendering for Diorama #10: 深海玻璃穹顶观测站.

Refined Round 2:
- Hidden visible_camera / visible_transmission on all AREA studio fill lights (eliminates blue square reflection!).
- Four cleanly separated, distinct showcase cameras:
  1. hero: Full isometric floating deep-sea cutaway cube (sub cleanly left, warm golden dome center-right, vent right!)
  2. close1: Unobstructed Observatory Dome 2-story cozy golden interior + illuminated badge + jellyfish!
  3. close2: Unobstructed Yellow Mini-Submersible (NEMO-02) + silky searchlight + glowing neon reef + fish school!
  4. alt: Right 3/4 isometric showcase (hydrothermal vent + bubble columns + airlock tunnel + dome + sub)!
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from materials import build_materials
from seabed_ocean import (
    build_seabed_and_plinth,
    build_basalt_outcrops_and_vent,
    build_ocean_water_cube,
    build_caustic_godrays,
    DOME_CENTER,
)
from observatory_dome import build_observatory_dome
from sub_and_sealife import (
    build_mini_submersible,
    build_bioluminescent_jellyfish,
    build_neon_corals_anemones_and_kelp,
    build_neon_fish_school,
    build_rising_gas_bubbles,
    SUB_POS,
)

RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")
BLEND_PATH = os.path.join(SCRIPT_DIR, "deepsea_dome.blend")


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_collection(name: str) -> bpy.types.Collection:
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def configure_cycles_quiet_gpu(samples: int, res: int) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    # MANDATORY STRICT QUIET 2-CORE CPU LIMIT
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2

    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_set = False
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpu_devices = [d for d in prefs.devices if d.type == backend]
            if gpu_devices:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                scene.cycles.device = "GPU"
                print(f"[Cycles] Enabled GPU backend: {backend} ({[d.name for d in gpu_devices]})")
                device_set = True
                break
        except Exception as exc:
            print(f"[Cycles] Backend {backend} unavailable: {exc}")
    if not device_set:
        scene.cycles.device = "CPU"
        print("[Cycles] Fallback to CPU (2 threads)")

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.014

    # MANDATORY GPU OIDN DENOISING
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    try:
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass

    scene.cycles.max_bounces = 14
    scene.cycles.diffuse_bounces = 5
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 14
    scene.cycles.transparent_max_bounces = 14
    scene.cycles.volume_bounces = 2
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # Editorial AgX color management
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.14


def setup_world_and_lighting(col: bpy.types.Collection) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("DeepSeaAbyssWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (660, 0)

    # Camera ray backdrop: velvety abyssal navy-teal with subtle luminous depth gradient!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 220)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-480, 220)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    bg_ramp = nt.nodes.new("ShaderNodeValToRGB")
    bg_ramp.location = (-240, 220)
    bg_ramp.color_ramp.elements[0].position = 0.22
    bg_ramp.color_ramp.elements[0].color = (0.012, 0.032, 0.062, 1.0)
    bg_ramp.color_ramp.elements[1].position = 0.78
    bg_ramp.color_ramp.elements[1].color = (0.028, 0.068, 0.115, 1.0)
    nt.links.new(sep.outputs["Z"], bg_ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (120, 220)
    bg_cam.inputs["Strength"].default_value = 0.90
    nt.links.new(bg_ramp.outputs["Color"], bg_cam.inputs["Color"])

    # Deep serene abyssal fill so warm golden dome & vibrant bioluminescence POP dramatically!
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.location = (120, -40)
    bg_lit.inputs["Color"].default_value = (0.045, 0.15, 0.27, 1.0)
    bg_lit.inputs["Strength"].default_value = 0.28

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (40, 440)
    cam_or_trans = nt.nodes.new("ShaderNodeMath")
    cam_or_trans.operation = "MAXIMUM"
    cam_or_trans.location = (240, 380)
    nt.links.new(lp.outputs["Is Camera Ray"], cam_or_trans.inputs[0])
    nt.links.new(lp.outputs["Is Transmission Ray"], cam_or_trans.inputs[1])

    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    mix_bg.location = (450, 80)
    nt.links.new(cam_or_trans.outputs["Value"], mix_bg.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix_bg.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

    # 1. Cool Aqua-Blue Top-Down Caustic Sunlight filtering down through the undulating wave surface!
    sun_d = bpy.data.lights.new("DeepSea_Top_Sun", type="SUN")
    sun_d.energy = 2.4
    sun_d.color = (0.48, 0.88, 1.0)
    sun_d.angle = math.radians(6.0)
    sun_o = bpy.data.objects.new("DeepSea_Top_Sun", sun_d)
    sun_dir = (Vector((0.0, 0.0, 1.0)) - Vector((-4.5, -2.5, 16.0))).normalized()
    sun_o.rotation_mode = "QUATERNION"
    sun_o.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(sun_dir)
    col.objects.link(sun_o)

    # Helper to create clean studio area lights with ZERO visible white/blue rectangle reflections!
    def _add_clean_area(name: str, loc: Vector, target: Vector, energy: float, color: tuple[float, float, float], size: float, allow_glossy: bool = False):
        ad = bpy.data.lights.new(name, type="AREA")
        ad.energy = energy
        ad.color = color
        ad.size = size
        ao = bpy.data.objects.new(name, ad)
        ao.location = loc
        direction = (target - loc).normalized()
        ao.rotation_mode = "QUATERNION"
        ao.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(direction)
        ao.visible_camera = False
        ao.visible_transmission = False
        ao.visible_glossy = allow_glossy
        col.objects.link(ao)

    # 2. Overhead Aqua Ocean Skylight (soft diffuse + subtle wave specular via sun, ZERO blue square mirror!)
    _add_clean_area("Ocean_Surface_Skylight", Vector((-1.0, -0.8, 14.0)), Vector((0.0, 0.0, 2.5)), 640.0, (0.36, 0.86, 1.0), 11.0, allow_glossy=False)

    # 3. Cool Sapphire Back-Rim sculpting basalt ridges, titanium ribs & sub silhouette
    _add_clean_area("Abyssal_BackRim_Area", Vector((12.0, 11.5, 9.2)), Vector((0.0, 0.0, 3.0)), 380.0, (0.38, 0.78, 1.0), 9.0, allow_glossy=True)

    # 4. Crisp Neutral-Warm Key Fill on Yellow Submarine & Foreground Strata (keeps canary yellow vibrant & crisp!)
    _add_clean_area("Front_Sub_KeyFill", Vector((-11.8, -9.2, 6.6)), Vector((-2.2, -0.4, 2.6)), 340.0, (0.94, 0.96, 1.0), 6.5, allow_glossy=True)


def _make_camera(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    col: bpy.types.Collection,
    ortho: bool = False,
    ortho_scale: float = 20.4,
    lens: float = 44.0,
) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new(name)
    if ortho:
        cam_d.type = "ORTHO"
        cam_d.ortho_scale = ortho_scale
    else:
        cam_d.type = "PERSP"
        cam_d.lens = lens
    cam_d.clip_start = 0.1
    cam_d.clip_end = 150.0
    cam_o = bpy.data.objects.new(name, cam_d)
    cam_o.location = Vector(location)
    direction = (Vector(target) - cam_o.location).normalized()
    cam_o.rotation_mode = "QUATERNION"
    cam_o.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    col.objects.link(cam_o)
    return cam_o


def setup_cameras(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    cams = {}
    # 1. Hero Isometric Cutaway Deep-Sea Cube Showcase (Dome right-center, Yellow Sub left, Vent right-front!)
    cams["hero"] = _make_camera(
        "Cam_Hero",
        location=(-18.2, -18.2, 14.8),
        target=(0.0, 0.0, 3.60),
        col=col,
        ortho=True,
        ortho_scale=20.6,
    )
    # 2. Close-up 1: Unobstructed 2-Story Observatory Dome Interior, Illuminated Badge & Jellyfish (centered on panoramic bay!)
    cams["close1"] = _make_camera(
        "Cam_Close1",
        location=(-3.55, -6.25, 3.85),
        target=(DOME_CENTER[0] - 0.10, DOME_CENTER[1] - 0.10, 3.05),
        col=col,
        ortho=False,
        lens=43.0,
    )
    # 3. Close-up 2: Full Canary-Yellow Mini-Submersible (propeller to claw!), Silky Searchlight, Neon Reef & Glowing Dome!
    cams["close2"] = _make_camera(
        "Cam_Close2",
        location=(-9.85, -5.45, 3.65),
        target=(SUB_POS.x + 1.10, SUB_POS.y - 0.95, 2.45),
        col=col,
        ortho=False,
        lens=36.0,
    )
    # 4. Alt Right 3/4 Isometric Showcase: Hydrothermal Vent + Rising Bubbles, Airlock Docking Hatch, Dome & Sub!
    cams["alt"] = _make_camera(
        "Cam_Alt",
        location=(17.5, -17.5, 13.8),
        target=(0.05, -0.05, 3.55),
        col=col,
        ortho=True,
        ortho_scale=20.4,
    )
    return cams


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("draft", "final", "build_only"), default="draft")
    parser.add_argument("--views", nargs="*", default=["hero", "close1", "close2", "alt"])
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    os.makedirs(RENDERS_DIR, exist_ok=True)
    clear_scene()

    col_env = get_collection("01_Seabed_And_Ocean")
    col_dome = get_collection("02_Observatory_Dome")
    col_life = get_collection("03_Submersible_And_Sealife")
    col_rig = get_collection("04_Lights_And_Cameras")

    mats = build_materials()

    build_seabed_and_plinth(col_env, mats)
    build_basalt_outcrops_and_vent(col_env, mats)
    build_ocean_water_cube(col_env, mats)
    build_caustic_godrays(col_env, mats)

    build_observatory_dome(col_dome, mats)

    build_mini_submersible(col_life, mats)
    build_bioluminescent_jellyfish(col_life, mats)
    build_neon_corals_anemones_and_kelp(col_life, mats)
    build_neon_fish_school(col_life, mats)
    build_rising_gas_bubbles(col_life, mats)

    setup_world_and_lighting(col_rig)
    cams = setup_cameras(col_rig)

    if args.mode == "final":
        samples, res, prefix = 128, 1920, "final"
    else:
        samples, res, prefix = 48, 1024, "draft"

    configure_cycles_quiet_gpu(samples=samples, res=res)
    bpy.context.scene.camera = cams["hero"]

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[Build] Saved packed scene -> {BLEND_PATH}")

    if args.mode == "build_only":
        return

    for view in args.views:
        if view not in cams:
            continue
        bpy.context.scene.camera = cams[view]
        out_path = os.path.join(RENDERS_DIR, f"{prefix}_{view}.png")
        bpy.context.scene.render.filepath = out_path
        print(f"[Render] Rendering {prefix}_{view} ({res}x{res}, {samples} spp) -> {out_path}")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
