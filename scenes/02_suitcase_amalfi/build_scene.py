"""Master scene builder & quiet GPU Cycles renderer for Diorama #13: Open Vintage Leather Suitcase Amalfi Coast.

Usage:
  Draft (1024px, 48 spp):
      blender -b -t 2 --factory-startup -P build_scene.py -- --draft
  Final (1920px, 128 spp):
      blender -b -t 2 --factory-startup -P build_scene.py -- --final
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
from suitcase_shell import build_suitcase_shell
from cove_and_promenade import build_cove_and_promenade
from cliff_village import build_cliff_village

RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")
BLEND_PATH = os.path.join(SCRIPT_DIR, "suitcase_amalfi.blend")
os.makedirs(RENDERS_DIR, exist_ok=True)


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
    scene.cycles.adaptive_threshold = 0.015

    # MANDATORY GPU OIDN DENOISING
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    try:
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass

    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 10
    scene.cycles.transparent_max_bounces = 12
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
    scene.view_settings.exposure = 0.04


def _build_studio_shadow_catcher(col: bpy.types.Collection) -> None:
    """Subtle warm matte tabletop shadow-catcher floor plane so the vintage suitcase rests solidly with soft contact shadows!"""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=42.0)
    mesh = bpy.data.meshes.new("Studio_Floor_ShadowCatcher")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Studio_Floor_ShadowCatcher", mesh)
    obj.location = Vector((0.0, 0.0, 0.0))
    obj.is_shadow_catcher = True
    col.objects.link(obj)


def setup_world_and_lighting(col: bpy.types.Collection) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("MediterraneanSuitcaseWorld")
    scene.world = world
    if not world.node_tree:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (680, 0)

    # Clean warm Mediterranean sunlit apricot-cream studio backdrop (Is Camera Ray!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-700, 220)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-500, 220)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    bg_ramp = nt.nodes.new("ShaderNodeValToRGB")
    bg_ramp.location = (-260, 220)
    bg_ramp.color_ramp.elements[0].position = 0.20
    bg_ramp.color_ramp.elements[0].color = (0.91, 0.78, 0.62, 1.0)  # warm sunlit coastal sand-cream table glow
    el_mid = bg_ramp.color_ramp.elements.new(0.52)
    el_mid.color = (0.98, 0.87, 0.72, 1.0)                          # luminous Mediterranean warm apricot-cream
    bg_ramp.color_ramp.elements[2].position = 0.85
    bg_ramp.color_ramp.elements[2].color = (0.82, 0.87, 0.95, 1.0)  # soft airy coastal pale-sky zenith
    nt.links.new(sep.outputs["Z"], bg_ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (120, 220)
    bg_cam.inputs["Strength"].default_value = 0.90
    nt.links.new(bg_ramp.outputs["Color"], bg_cam.inputs["Color"])

    # Controlled azure Mediterranean skylight ambient fill (keeps shadows crisp, luminous & never chalky!)
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.location = (120, -40)
    bg_lit.inputs["Color"].default_value = (0.48, 0.72, 0.98, 1.0)
    bg_lit.inputs["Strength"].default_value = 0.30

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (60, 420)
    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    mix_bg.location = (450, 80)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_bg.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix_bg.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

    # 1. Radiant Golden Late-Afternoon Mediterranean Sun raking at sculptural low golden-hour angle!
    sun_d = bpy.data.lights.new("Mediterranean_Golden_Sun", type="SUN")
    sun_d.energy = 5.4
    sun_d.color = (1.0, 0.79, 0.54)
    sun_d.angle = math.radians(2.2)
    sun_o = bpy.data.objects.new("Mediterranean_Golden_Sun", sun_d)
    sun_dir = (Vector((0.2, 0.6, 2.2)) - Vector((-13.5, -8.6, 9.6))).normalized()
    sun_o.rotation_mode = "QUATERNION"
    sun_o.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(sun_dir)
    col.objects.link(sun_o)

    # Helper for studio area fills — ALWAYS visible_camera=False, visible_transmission=False, visible_glossy=False!
    def _add_clean_area(
        name: str,
        loc: Vector,
        target: Vector,
        energy: float,
        color: tuple[float, float, float],
        size: float,
        allow_glossy: bool = False,
    ) -> None:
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

    # 2. Controlled Front-Left Warm Leather & Sticker Fill (preserves rich cognac shadow relief!)
    _add_clean_area(
        "Front_Leather_Fill",
        Vector((-8.5, -13.0, 4.4)),
        Vector((-0.4, -2.6, 1.2)),
        260.0,
        (1.0, 0.88, 0.72),
        6.5,
        allow_glossy=False,
    )

    # 3. Soft Azure Coastal Fill from right-front (zero glossy reflection on sea water!)
    _add_clean_area(
        "Right_Skylight_Fill",
        Vector((11.5, -8.5, 7.2)),
        Vector((1.2, 0.4, 2.5)),
        240.0,
        (0.76, 0.90, 1.0),
        8.5,
        allow_glossy=False,
    )

    # 4. Warm Apricot Back-Right Rim Light sculpting brass corner guards, roof ridges & majolica dome!
    _add_clean_area(
        "Warm_Lid_RimLight",
        Vector((10.0, 9.6, 10.2)),
        Vector((0.0, 2.5, 4.5)),
        440.0,
        (1.0, 0.78, 0.52),
        7.5,
        allow_glossy=False,
    )

    # 5. Warm Amber Festival Bounce Lights inside cliff alleys & under Gelato kiosk awning
    for idx, (pt, en) in enumerate([
        (Vector((-1.5, 1.95, 3.65)), 32.0),
        (Vector((+1.3, 2.25, 4.35)), 36.0),
        (Vector((+3.35, 0.55, 3.25)), 24.0),
    ]):
        pd = bpy.data.lights.new(f"Warm_Alley_Bounce_{idx}", type="POINT")
        pd.energy = en
        pd.color = (1.0, 0.66, 0.24)
        pd.shadow_soft_size = 0.35
        po = bpy.data.objects.new(f"Warm_Alley_Bounce_{idx}", pd)
        po.location = pt
        po.visible_glossy = False
        col.objects.link(po)


def _make_camera(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    col: bpy.types.Collection,
    lens: float = 42.0,
) -> bpy.types.Object:
    cam_d = bpy.data.cameras.new(name)
    cam_d.type = "PERSP"
    cam_d.lens = lens
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 160.0
    cam_o = bpy.data.objects.new(name, cam_d)
    cam_o.location = Vector(location)
    direction = (Vector(target) - cam_o.location).normalized()
    cam_o.rotation_mode = "QUATERNION"
    cam_o.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    col.objects.link(cam_o)
    return cam_o


def setup_cameras(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """4 curated cameras showcasing the L-shaped open vintage suitcase architecture & micro-worlds!"""
    cams: dict[str, bpy.types.Object] = {}

    # 1. HERO (PERSP, 42mm): Charismatic front-left 3/4 (~24 deg off front axis, generous clean margins on all 4 sides)
    cams["hero"] = _make_camera(
        "Cam_Hero",
        location=(-7.6, -16.8, 8.9),
        target=(0.12, 0.55, 3.60),
        col=col,
        lens=42.0,
    )

    # 2. CLOSE1: Unobstructed close-up on luminous turquoise cove, moored fishing boat, timber jetty,
    # striped beach umbrellas, unobstructed mint camper van, yellow scooter & crisp 'GELATO · 柠檬海岸' kiosk!
    cams["close1"] = _make_camera(
        "Cam_Close1",
        location=(-4.6, -10.2, 5.2),
        target=(0.50, -0.55, 2.02),
        col=col,
        lens=43.0,
    )

    # 3. CLOSE2: Close-up on the tiered pastel cliffside houses sculpting out of the open vertical lid,
    # yellow-and-cobalt Majolica church dome, magenta bougainvillea cascades, smooth whitewashed staircases,
    # glowing festival string lights & gleaming brass lid stay-hinge!
    cams["close2"] = _make_camera(
        "Cam_Close2",
        location=(-3.4, -10.0, 6.1),
        target=(0.72, 2.75, 4.42),
        col=col,
        lens=44.0,
    )

    # 4. ALT: Opposite front-right 3/4 showcase displaying suitcase right side stickers, riveted brass corners,
    # sweeping coastal promenade, mint camper van, gelato kiosk, and dramatic 3D side depth of the tilted open cliff lid!
    cams["alt"] = _make_camera(
        "Cam_Alt",
        location=(8.8, -16.2, 8.6),
        target=(-0.15, 0.55, 3.58),
        col=col,
        lens=42.0,
    )
    return cams


def render_views(cams: dict[str, bpy.types.Object], prefix: str, view_list: list[str] | None = None) -> None:
    scene = bpy.context.scene
    keys = view_list if view_list else ["hero", "close1", "close2", "alt"]
    for key in keys:
        if key not in cams:
            continue
        scene.camera = cams[key]
        out_path = os.path.join(RENDERS_DIR, f"{prefix}_{key}.png")
        scene.render.filepath = out_path
        print(f"[Render] Rendering {prefix}_{key} -> {out_path} ({scene.render.resolution_x}x{scene.render.resolution_y} @ {scene.cycles.samples} spp)")
        bpy.ops.render.render(write_still=True)


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--draft", action="store_true", help="Render 1024x1024 @ 48 samples draft views")
    parser.add_argument("--final", action="store_true", help="Render 1920x1920 @ 128 samples final views")
    parser.add_argument("--no-render", action="store_true", help="Build and save .blend only")
    parser.add_argument("--views", type=str, default="", help="Comma-separated subset of views (hero,close1,close2,alt)")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    clear_scene()

    col_suitcase = get_collection("01_Vintage_Suitcase")
    col_cove = get_collection("02_Mediterranean_Cove_Promenade")
    col_cliff = get_collection("03_Amalfi_Cliff_Village")
    col_lights = get_collection("04_Lights_Cameras")

    mats = build_materials()
    build_suitcase_shell(col_suitcase, mats)
    build_cove_and_promenade(col_cove, mats)
    build_cliff_village(col_cliff, mats)
    _build_studio_shadow_catcher(col_lights)
    setup_world_and_lighting(col_lights)
    cams = setup_cameras(col_lights)

    bpy.context.scene.camera = cams["hero"]

    if args.final:
        samples, res, prefix = 128, 1920, "final"
    else:
        samples, res, prefix = 48, 1024, "draft"

    configure_cycles_quiet_gpu(samples=samples, res=res)

    # Pack ALL PIL image textures cleanly into suitcase_amalfi.blend!
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[Saved] Packed scene -> {BLEND_PATH}")

    if not args.no_render:
        vlist = [v.strip() for v in args.views.split(",") if v.strip()] if args.views else None
        render_views(cams, prefix=prefix, view_list=vlist)


if __name__ == "__main__":
    main()
