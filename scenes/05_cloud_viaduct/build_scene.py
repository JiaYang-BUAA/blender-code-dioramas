"""Master scene assembly, Alpine Golden-Hour Sunrise/Sunset lighting, 4 cinematic cameras
& strict quiet 2-core GPU Cycles rendering for Diorama #16 (Round 2 Refined):
Structural Innovation E — Wide Horizontal Hollow Twin-Cliff Arch Viaduct Diorama
("云海峡谷蒸汽火车石拱桥与桥墩驿站").

Round 2 Lighting & Camera Refinements:
- FIXED Alpine Golden-Hour Sky Gradient! World TexCoord Generated.Z (ray dir.z in [-1, +1])
  now remaps cleanly across camera vertical elevation [-0.26, +0.26] -> [0.0, 1.0]:
  glowing warm peach-apricot golden valley mist shining straight through the 3 hollow arches,
  transitioning smoothly through rose-lavender alpenglow into serene cerulean-indigo zenith sky!
- Deeper dramatic golden-hour contrast: blazing low-angle golden raking SUN + cool azure-violet
  shadow fill inside arch vaults + warm golden valley rimlight backlighting the curling steam plume!
- Refined all 4 camera framings (`hero`, `close1`, `close2`, `alt`) so BOTH plaques
  ('云海拱桥 · VIADUCT 03', '云崖隧道 · NO.3'), the open dark tunnel mouth, waterfall,
  unobstructed locomotive spoked wheels, and anchored diagonal knee-braces all shine heroically!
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
from cliffs_and_viaduct import (
    build_twin_floating_cliffs,
    build_three_span_viaduct,
    build_left_tunnel_portal,
    build_tracks_and_telegraph,
    build_alpine_pines,
    build_cliff_waterfall,
)
from steam_train import (
    build_steam_train_consist,
    build_train_steam_plume,
)
from signal_cabin_and_clouds import (
    build_cantilevered_signal_cabin,
    build_semaphore_signal_post,
    build_cloud_sea_layers,
    build_soaring_birds,
)

RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")
BLEND_PATH = os.path.join(SCRIPT_DIR, "cloud_viaduct_train.blend")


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
    scene.cycles.adaptive_threshold = 0.012

    # MANDATORY GPU OIDN DENOISING
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    try:
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass

    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 5
    scene.cycles.glossy_bounces = 5
    scene.cycles.transmission_bounces = 10
    scene.cycles.transparent_max_bounces = 18
    scene.cycles.volume_bounces = 2
    scene.cycles.sample_clamp_indirect = 8.0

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


def setup_world_and_lighting(col: bpy.types.Collection) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("AlpineGoldenHourWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (920, 0)

    # Dreamy Alpine Golden-Hour Sunrise / Sunset camera backdrop!
    # World TexCoord Generated gives ray direction unit vector (dir.z in [-1, +1])!
    # Remap camera vertical elevation dir.z in [-0.25, +0.26] -> [0.0, 1.0] so EVERY view gets
    # a luminous peach-gold sunrise valley horizon shining through the 3 hollow arches,
    # transitioning cleanly into serene cerulean-indigo mountain twilight sky at the top!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, 220)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-800, 220)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    sky_map = nt.nodes.new("ShaderNodeMapRange")
    sky_map.clamp = True
    sky_map.location = (-560, 240)
    sky_map.inputs["From Min"].default_value = -0.24
    sky_map.inputs["From Max"].default_value = 0.25
    sky_map.inputs["To Min"].default_value = 0.0
    sky_map.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], sky_map.inputs["Value"])

    bg_ramp = nt.nodes.new("ShaderNodeValToRGB")
    bg_ramp.color_ramp.interpolation = "B_SPLINE"
    bg_ramp.location = (-280, 260)
    bg_ramp.color_ramp.elements[0].position = 0.0
    bg_ramp.color_ramp.elements[0].color = (1.0, 0.44, 0.16, 1.0)    # warm radiant apricot-gold lower valley haze!
    bg_ramp.color_ramp.elements[1].position = 1.0
    bg_ramp.color_ramp.elements[1].color = (0.032, 0.095, 0.28, 1.0)  # serene alpine deep cerulean-indigo sky!
    e1 = bg_ramp.color_ramp.elements.new(0.32)
    e1.color = (1.0, 0.68, 0.34, 1.0)                                 # glowing golden mist shining through arches!
    e2 = bg_ramp.color_ramp.elements.new(0.54)
    e2.color = (0.72, 0.42, 0.46, 1.0)                                # romantic rose-mauve alpine horizon transition
    e3 = bg_ramp.color_ramp.elements.new(0.75)
    e3.color = (0.11, 0.24, 0.50, 1.0)                                # crisp cerulean mountain twilight
    nt.links.new(sky_map.outputs["Result"], bg_ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (180, 240)
    bg_cam.inputs["Strength"].default_value = 0.98
    nt.links.new(bg_ramp.outputs["Color"], bg_cam.inputs["Color"])

    # Cool cerulean-violet upper ambient fill + warm golden lower valley bounce for rich shadow depth!
    lit_map = nt.nodes.new("ShaderNodeMapRange")
    lit_map.clamp = True
    lit_map.location = (-560, -80)
    lit_map.inputs["From Min"].default_value = -0.35
    lit_map.inputs["From Max"].default_value = 0.45
    nt.links.new(sep.outputs["Z"], lit_map.inputs["Value"])

    lit_ramp = nt.nodes.new("ShaderNodeValToRGB")
    lit_ramp.location = (-280, -80)
    lit_ramp.color_ramp.elements[0].position = 0.0
    lit_ramp.color_ramp.elements[0].color = (0.90, 0.48, 0.22, 1.0)
    lit_ramp.color_ramp.elements[1].position = 1.0
    lit_ramp.color_ramp.elements[1].color = (0.12, 0.26, 0.64, 1.0)
    nt.links.new(lit_map.outputs["Result"], lit_ramp.inputs["Fac"])

    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.location = (180, -60)
    bg_lit.inputs["Strength"].default_value = 0.36
    nt.links.new(lit_ramp.outputs["Color"], bg_lit.inputs["Color"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (140, 440)
    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    mix_bg.location = (560, 100)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_bg.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix_bg.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

    def _add_hidden_area(
        name: str,
        loc: Vector,
        target: Vector,
        energy: float,
        color: tuple[float, float, float],
        size: float,
        size_y: float | None = None,
    ) -> None:
        ad = bpy.data.lights.new(name, type="AREA")
        ad.energy = energy
        ad.color = color
        if size_y is not None:
            ad.shape = "RECTANGLE"
            ad.size = size
            ad.size_y = size_y
        else:
            ad.shape = "DISK"
            ad.size = size
        ao = bpy.data.objects.new(name, ad)
        ao.location = loc
        direction = (target - loc).normalized()
        ao.rotation_mode = "QUATERNION"
        ao.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(direction)
        ao.visible_camera = False
        ao.visible_transmission = False
        ao.visible_glossy = False
        col.objects.link(ao)

    # 1. Low-Angle Golden-Hour Raking Alpine SUN (dramatic warm stone highlights & crisp shadows!)
    sun_d = bpy.data.lights.new("Alpine_Golden_Sun", type="SUN")
    sun_d.energy = 5.0
    sun_d.color = (1.0, 0.70, 0.38)
    sun_d.angle = math.radians(1.9)
    sun_o = bpy.data.objects.new("Alpine_Golden_Sun", sun_d)
    sun_dir = (Vector((0.0, 0.0, 1.8)) - Vector((-15.5, -8.5, 6.8))).normalized()
    sun_o.rotation_mode = "QUATERNION"
    sun_o.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(sun_dir)
    col.objects.link(sun_o)

    # 2. Warm Golden Valley Back-Rim shining straight through all 3 hollow arches & backlighting steam/waterfall!
    _add_hidden_area(
        "Valley_Golden_BackRim",
        Vector((-2.2, 13.5, 2.2)),
        Vector((0.0, 0.0, 2.2)),
        energy=1450.0,
        color=(1.0, 0.62, 0.28),
        size=15.5,
        size_y=6.5,
    )

    # 3. Cool Cerulean-Violet Right-Front Shadow Fill (gives cool azure shadows inside masonry arches!)
    _add_hidden_area(
        "Alpine_Cool_ShadowFill",
        Vector((11.5, -13.5, 5.4)),
        Vector((0.5, 0.0, 2.0)),
        energy=250.0,
        color=(0.44, 0.68, 1.0),
        size=10.5,
        size_y=7.0,
    )

    # 4. Warm Peach-Gold Cloud-Sea Bounce Uplight gently illuminating undersides of arches & timber knee-braces!
    _add_hidden_area(
        "Cloud_Sea_Warm_Uplight",
        Vector((0.0, -4.8, -5.0)),
        Vector((0.0, 0.0, 2.0)),
        energy=360.0,
        color=(1.0, 0.64, 0.34),
        size=13.5,
        size_y=4.5,
    )

    # 5. Subtle Warm Rim spotlighting the Left Tunnel Portal ('云崖隧道 · NO.3') & Shimmering Waterfall!
    _add_hidden_area(
        "Left_Waterfall_Rim",
        Vector((-9.8, -9.2, 5.2)),
        Vector((-4.9, -1.2, 3.6)),
        energy=195.0,
        color=(1.0, 0.80, 0.56),
        size=5.5,
    )


def _make_camera(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    col: bpy.types.Collection,
    lens: float = 44.0,
) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new(name)
    cam_d.type = "PERSP"
    cam_d.lens = lens
    cam_d.clip_start = 0.1
    cam_d.clip_end = 220.0
    cam_o = bpy.data.objects.new(name, cam_d)
    cam_o.location = Vector(location)
    direction = (Vector(target) - cam_o.location).normalized()
    cam_o.rotation_mode = "QUATERNION"
    cam_o.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    col.objects.link(cam_o)
    return cam_o


def setup_cameras(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    cams: dict[str, bpy.types.Object] = {}

    # 1. `hero` (PERSP, 44mm): Sweeping slightly-angled front-3/4 (~17.5° off front-center, medium-low horizon!)
    cams["hero"] = _make_camera(
        "Cam_Hero",
        location=(6.25, -19.8, 2.25),
        target=(0.0, 0.0, 1.88),
        col=col,
        lens=44.0,
    )

    # 2. `close1`: Dramatic close-up of the Vintage Steam Locomotive & Coaches crossing the central masonry arch
    cams["close1"] = _make_camera(
        "Cam_Close1",
        location=(4.20, -5.30, 4.30),
        target=(0.48, 0.0, 4.18),
        col=col,
        lens=45.0,
    )

    # 3. `close2`: Intimate close-up of the Cantilevered Cliffside Signalman's Cabin, mechanical semaphore arm,
    #    '云海拱桥 · VIADUCT 03' signboard, glowing signal-lever windows, heavy diagonal timber knee-braces
    #    visibly anchored into solid cliff granite & sunlit clouds drifting beneath the Right Arch!
    cams["close2"] = _make_camera(
        "Cam_Close2",
        location=(3.28, -8.85, 2.98),
        target=(4.65, -1.20, 3.18),
        col=col,
        lens=40.0,
    )

    # 4. `alt`: Dramatic front-left 3/4 sweeping perspective spotlighting the carved '云崖隧道 · NO.3' tunnel portal
    #    AND recessed dark tunnel mouth, plunging mountain waterfall, alpine pines, AND sweeping perspective down
    #    the full length of the 3-arch viaduct, both passenger coaches & steam locomotive!
    cams["alt"] = _make_camera(
        "Cam_Alt",
        location=(-2.35, -13.6, 3.90),
        target=(-1.75, -0.15, 2.80),
        col=col,
        lens=38.0,
    )

    return cams


def build_full_scene() -> dict[str, bpy.types.Object]:
    clear_scene()

    col_cliffs = get_collection("01_Twin_Cliffs_And_Viaduct")
    col_train = get_collection("02_Steam_Train_And_Steam")
    col_cabin = get_collection("03_Signal_Cabin_And_Atmosphere")
    col_lights = get_collection("04_Lights_And_Cameras")

    mats = build_materials()

    build_twin_floating_cliffs(col_cliffs, mats)
    build_three_span_viaduct(col_cliffs, mats)
    build_left_tunnel_portal(col_cliffs, mats)
    build_tracks_and_telegraph(col_cliffs, mats)
    build_alpine_pines(col_cliffs, mats)
    build_cliff_waterfall(col_cliffs, mats)

    build_steam_train_consist(col_train, mats)
    build_train_steam_plume(col_train, mats)

    build_cantilevered_signal_cabin(col_cabin, mats)
    build_semaphore_signal_post(col_cabin, mats)
    build_cloud_sea_layers(col_cabin, mats)
    build_soaring_birds(col_cabin, mats)

    setup_world_and_lighting(col_lights)
    cams = setup_cameras(col_lights)
    bpy.context.scene.camera = cams["hero"]

    try:
        bpy.ops.file.pack_all()
        print("[Pack] Packed all external PIL textures into .blend")
    except Exception as exc:
        print(f"[Pack] Warning: {exc}")

    return cams


def render_views(cams: dict[str, bpy.types.Object], prefix: str, views: list[str], samples: int, res: int) -> None:
    os.makedirs(RENDERS_DIR, exist_ok=True)
    configure_cycles_quiet_gpu(samples=samples, res=res)
    scene = bpy.context.scene
    for vname in views:
        if vname not in cams:
            print(f"[Render] Unknown view '{vname}', skipping.")
            continue
        scene.camera = cams[vname]
        out_path = os.path.join(RENDERS_DIR, f"{prefix}_{vname}.png")
        scene.render.filepath = out_path
        print(f"[Render] Rendering {vname} -> {out_path} ({res}x{res}, {samples} spp)...")
        bpy.ops.render.render(write_still=True)
        print(f"[Render] Done: {out_path}")


def main() -> None:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="Build & render Diorama #16: Twin-Cliff Hollow Arch Viaduct")
    parser.add_argument("--draft", action="store_true", help="Render drafts (1024x1024, 48 samples)")
    parser.add_argument("--final", action="store_true", help="Render finals (1920x1920, 128 samples)")
    parser.add_argument("--views", nargs="+", default=["hero", "close1", "close2", "alt"], help="Views to render")
    parser.add_argument("--no-save", action="store_true", help="Skip saving cloud_viaduct_train.blend")
    args = parser.parse_args(argv)

    cams = build_full_scene()

    if not args.no_save:
        configure_cycles_quiet_gpu(samples=128 if args.final else 48, res=1920 if args.final else 1024)
        bpy.context.scene.camera = cams["hero"]
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        print(f"[Save] Saved packed scene to {BLEND_PATH}")

    if args.draft:
        render_views(cams, prefix="draft", views=args.views, samples=48, res=1024)
    if args.final:
        render_views(cams, prefix="final", views=args.views, samples=128, res=1920)


if __name__ == "__main__":
    main()
