"""Master scene assembly & Cycles GPU rendering for Diorama #4: Coastal Cliff Lighthouse & Observatory.

Usage:
    & 'blender' -b --factory-startup --python build_scene.py -- --mode draft
    & 'blender' -b --factory-startup --python build_scene.py -- --mode final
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
from ocean_cliff import (
    build_terrain_and_seabed,
    build_rock_outcrops_and_seastacks,
    build_ocean_water_cube,
    build_seafoam_ribbons,
    build_underwater_ecosystem,
)
from lighthouse_observatory import (
    build_lighthouse,
    build_keepers_cottage,
    build_observatory,
)
from coastal_props import (
    build_pier_and_signpost,
    build_sailboat,
    build_buoy_and_prop_foam,
    build_winding_staircase_and_paths,
    build_coastal_flora_and_seagulls,
)

RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")
BLEND_PATH = os.path.join(SCRIPT_DIR, "cliff_lighthouse.blend")


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_collection(name: str) -> bpy.types.Collection:
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def configure_cycles_gpu(samples: int, res: int) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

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
        print("[Cycles] Fallback to CPU")

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPTIX" if device_set else "OPENIMAGEDENOISE"
    except Exception:
        pass

    # High transmission/transparent/volume bounces so cutaway turquoise water cube is crystal clear!
    scene.cycles.max_bounces = 16
    scene.cycles.diffuse_bounces = 6
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 16
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.volume_bounces = 4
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
    scene.view_settings.exposure = 0.08


def setup_world_and_lighting(col: bpy.types.Collection) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("GhibliCoastalSunsetWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (640, 0)

    # Camera ray backdrop: dreamy editorial sunset-dusk lavender-peach vertical pastel gradient!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 200)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-480, 200)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Soft pastel horizon-to-zenith twilight gradient (warm golden-peach-rose below -> dreamy dusk lavender-slate above)
    bg_ramp = nt.nodes.new("ShaderNodeValToRGB")
    bg_ramp.location = (-240, 220)
    bg_ramp.color_ramp.elements[0].position = 0.34
    bg_ramp.color_ramp.elements[0].color = (0.52, 0.35, 0.39, 1.0)
    bg_ramp.color_ramp.elements[1].position = 0.72
    bg_ramp.color_ramp.elements[1].color = (0.24, 0.25, 0.38, 1.0)
    nt.links.new(sep.outputs["Z"], bg_ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (120, 220)
    bg_cam.inputs["Strength"].default_value = 0.95
    nt.links.new(bg_ramp.outputs["Color"], bg_cam.inputs["Color"])

    # Scene illumination sky: rich cool twilight indigo-blue fill so warm sunset key & glowing amber lights POP!
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.location = (120, -40)
    bg_lit.inputs["Color"].default_value = (0.18, 0.32, 0.58, 1.0)
    bg_lit.inputs["Strength"].default_value = 0.44

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (60, 440)
    # Show soft pastel twilight backdrop on BOTH direct camera rays AND refracted transmission rays through water edges!
    cam_or_trans = nt.nodes.new("ShaderNodeMath")
    cam_or_trans.operation = "MAXIMUM"
    cam_or_trans.location = (240, 380)
    nt.links.new(lp.outputs["Is Camera Ray"], cam_or_trans.inputs[0])
    nt.links.new(lp.outputs["Is Transmission Ray"], cam_or_trans.inputs[1])

    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    mix_bg.location = (440, 80)
    nt.links.new(cam_or_trans.outputs["Value"], mix_bg.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix_bg.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

    # 1. Dramatic Low Golden-Orange Sunset Key Sun (elevation ~15 deg raking warmly across lighthouse, cliff & bay!)
    sun_data = bpy.data.lights.new("Sunset_Key_Sun", type="SUN")
    sun_data.energy = 6.2
    sun_data.color = (1.0, 0.60, 0.30)
    sun_data.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new("Sunset_Key_Sun", sun_data)
    sun_dir = (Vector((0.0, 0.0, 1.2)) - Vector((-16.0, -7.0, 5.2))).normalized()
    sun_obj.rotation_mode = "QUATERNION"
    sun_obj.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(sun_dir)
    col.objects.link(sun_obj)

    # 2. Cool Twilight Sky Fill / Back-Rim Area Light catching pine needles, copper dome & right cutaway rock strata!
    rim_data = bpy.data.lights.new("Twilight_Rim_Fill", type="AREA")
    rim_data.energy = 380.0
    rim_data.color = (0.64, 0.74, 0.96)
    rim_data.size = 10.0
    rim_obj = bpy.data.objects.new("Twilight_Rim_Fill", rim_data)
    rim_obj.location = Vector((13.0, 4.0, 9.5))
    rim_dir = (Vector((1.0, 0.5, 2.5)) - rim_obj.location).normalized()
    rim_obj.rotation_mode = "QUATERNION"
    rim_obj.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(rim_dir)
    col.objects.link(rim_obj)

    # 3. Soft Overhead Aqua-Sky Bounce illuminating the crystal-clear sandy seabed & coral reefs!
    sea_fill = bpy.data.lights.new("Ocean_Skylight_Bounce", type="AREA")
    sea_fill.energy = 240.0
    sea_fill.color = (0.64, 0.94, 1.0)
    sea_fill.size = 8.0
    sf_obj = bpy.data.objects.new("Ocean_Skylight_Bounce", sea_fill)
    sf_obj.location = Vector((-4.2, -4.2, 6.8))
    sf_dir = (Vector((-2.2, -2.2, -1.4)) - sf_obj.location).normalized()
    sf_obj.rotation_mode = "QUATERNION"
    sf_obj.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(sf_dir)
    col.objects.link(sf_obj)


def _make_camera(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    col: bpy.types.Collection,
    ortho: bool = False,
    ortho_scale: float = 18.0,
    lens: float = 45.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    if ortho:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens
    cam_data.clip_start = 0.1
    cam_data.clip_end = 150.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = Vector(location)
    direction = (Vector(target) - cam_obj.location).normalized()
    cam_obj.rotation_mode = "QUATERNION"
    cam_obj.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    col.objects.link(cam_obj)
    return cam_obj


def setup_cameras(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    cams = {}
    # 1. Hero Orthographic Isometric View (classic diorama showcase!)
    cams["hero"] = _make_camera(
        "Cam_Hero",
        location=(-16.5, -16.5, 14.2),
        target=(0.10, 0.15, 3.05),
        col=col,
        ortho=True,
        ortho_scale=17.8,
    )
    # 2. Close-up 1: Sailboat, Timber Pier, Unobstructed Signboard, Seafoam & Crystal-Clear Cutaway Turquoise Ocean
    cams["close1"] = _make_camera(
        "Cam_Close1",
        location=(-8.6, -7.6, 2.75),
        target=(-2.35, -0.85, 0.05),
        col=col,
        ortho=False,
        lens=44.0,
    )
    # 3. Close-up 2: Full Red-White Lighthouse Lantern + Dome + Weather Vane, Golden Beam & Smooth-Slit Copper Observatory
    cams["close2"] = _make_camera(
        "Cam_Close2",
        location=(-5.8, -6.2, 8.95),
        target=(0.95, 2.25, 7.05),
        col=col,
        ortho=False,
        lens=42.0,
    )
    # 4. Alternate 3/4 Vista from front-right bay showcasing Keeper's Cottage Deck, Full Lighthouse, Cutaway Sea & Reef
    cams["alt"] = _make_camera(
        "Cam_Alt",
        location=(9.2, -15.8, 8.2),
        target=(0.30, 0.70, 3.65),
        col=col,
        ortho=False,
        lens=38.0,
    )
    bpy.context.scene.camera = cams["hero"]
    return cams


def build_all() -> dict[str, bpy.types.Object]:
    clear_scene()
    col_env = get_collection("01_Terrain_Ocean")
    col_arch = get_collection("02_Architecture")
    col_props = get_collection("03_Coastal_Props")
    col_cam = get_collection("04_Cameras_Lights")

    mats = build_materials()

    # 1. Cutaway Coastal Cliff, Translucent Turquoise Ocean Cube & Underwater Reef Ecosystem
    build_terrain_and_seabed(col_env, mats)
    build_rock_outcrops_and_seastacks(col_env, mats)
    build_ocean_water_cube(col_env, mats)
    build_seafoam_ribbons(col_env, mats)
    build_underwater_ecosystem(col_env, mats)

    # 2. Summit Architecture: Lighthouse, Keeper's Cottage + Deck, Copper Astronomy Observatory
    build_lighthouse(col_arch, mats)
    build_keepers_cottage(col_arch, mats)
    build_observatory(col_arch, mats)

    # 3. Coastal Props: Timber Pier, Sailboat, Buoy, Winding Cliff Stairs, Pines, Wildflowers & Seagulls
    piling_coords = build_pier_and_signpost(col_props, mats)
    boat_info = build_sailboat(col_props, mats)
    build_buoy_and_prop_foam(col_props, mats, piling_coords, boat_info)
    build_winding_staircase_and_paths(col_props, mats)
    build_coastal_flora_and_seagulls(col_props, mats)

    # 4. World, Dramatic Golden Sunset Lighting & 4 Showcase Cameras
    setup_world_and_lighting(col_cam)
    cams = setup_cameras(col_cam)

    # Pack all PIL textures into the .blend file and save!
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[Build] Saved packed scene to {BLEND_PATH}")
    return cams


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["draft", "final", "build_only"], default="draft")
    parser.add_argument("--views", nargs="*", default=["hero", "close1", "close2", "alt"])
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    os.makedirs(RENDERS_DIR, exist_ok=True)
    cams = build_all()

    if args.mode == "build_only":
        return

    if args.mode == "draft":
        samples, res, prefix = 48, 1024, "draft"
    else:
        samples, res, prefix = 128, 1920, "final"

    configure_cycles_gpu(samples=samples, res=res)
    scene = bpy.context.scene

    for vname in args.views:
        if vname not in cams:
            continue
        scene.camera = cams[vname]
        out_path = os.path.join(RENDERS_DIR, f"{prefix}_{vname}.png")
        scene.render.filepath = out_path
        print(f"[Render] Rendering {vname} ({res}x{res}, {samples} spp) -> {out_path}")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
