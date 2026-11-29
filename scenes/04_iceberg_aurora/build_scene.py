"""Master scene assembly & quiet low-noise Cycles GPU rendering for Diorama #15 (Round 2 Refined):
Structural Innovation D — Upside-Down 1:2 Inverted Glacial Iceberg Diorama
("极光浮冰科考站与冰下蓝鲸冰川").

Round 2 Lighting & Camera Refinements:
- Deeper, dramatic polar-night contrast: dialed back cool ambient fill so 2500K cozy warm camp lights
  and glowing emerald-violet aurora ribbons POP dramatically!
- Sculpted underwater glacier lighting balanced for jewel cobalt-to-turquoise translucency (zero chalky washout!),
  with dedicated hidden internal aqua light illuminating the open diagonal Underwater Ice Arch & Blue Whale!
- Refined all 4 camera angles (`hero`, `close1`, `close2`, `alt`) so every single showcase composition is
  unobstructed, balanced, and deeply storytelling!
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
from iceberg_mass import (
    build_above_water_floe,
    build_inverted_underwater_glacier,
    build_water_surface_rim,
)
from polar_station import (
    build_geodesic_dome_tent,
    build_polar_research_cabin,
    build_weather_mast_and_anemometer,
    build_polar_snowcat,
    build_expedition_props,
    build_research_zodiac_boat,
    build_standing_penguins,
)
from aurora_and_wildlife import (
    build_aurora_curtains,
    build_underwater_blue_whale,
    build_swimming_penguins,
    build_underwater_bubbles,
)

RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")
BLEND_PATH = os.path.join(SCRIPT_DIR, "iceberg_aurora.blend")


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

    scene.cycles.max_bounces = 14
    scene.cycles.diffuse_bounces = 5
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 14
    scene.cycles.transparent_max_bounces = 18
    scene.cycles.volume_bounces = 2
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # AgX Medium High Contrast
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.14


def setup_world_and_lighting(col: bpy.types.Collection) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("ArcticPolarNightWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (700, 0)

    # Velvety Arctic polar-night backdrop: abyssal midnight navy at bottom -> serene polar indigo at top
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 220)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-520, 220)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    bg_ramp = nt.nodes.new("ShaderNodeValToRGB")
    bg_ramp.location = (-260, 220)
    bg_ramp.color_ramp.elements[0].position = 0.25
    bg_ramp.color_ramp.elements[0].color = (0.008, 0.020, 0.048, 1.0)
    bg_ramp.color_ramp.elements[1].position = 0.78
    bg_ramp.color_ramp.elements[1].color = (0.016, 0.036, 0.072, 1.0)
    nt.links.new(sep.outputs["Z"], bg_ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (120, 220)
    bg_cam.inputs["Strength"].default_value = 0.95
    nt.links.new(bg_ramp.outputs["Color"], bg_cam.inputs["Color"])

    # Deep serene polar ambient fill (low enough for rich warm-vs-cold contrast!)
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.location = (120, -40)
    bg_lit.inputs["Color"].default_value = (0.040, 0.135, 0.265, 1.0)
    bg_lit.inputs["Strength"].default_value = 0.18

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (60, 440)

    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    mix_bg.location = (460, 80)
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

    def _add_hidden_point(
        name: str,
        loc: Vector,
        energy: float,
        color: tuple[float, float, float],
        radius: float = 0.85,
    ) -> None:
        pd = bpy.data.lights.new(name, type="POINT")
        pd.energy = energy
        pd.color = color
        pd.shadow_soft_size = radius
        po = bpy.data.objects.new(name, pd)
        po.location = loc
        po.visible_camera = False
        po.visible_transmission = False
        po.visible_glossy = False
        col.objects.link(po)

    # 1. Crisp Cool Silver Polar Moonlight grazing snow ridges & chiseled glacial facets!
    moon_d = bpy.data.lights.new("Polar_Moonlight_Sun", type="SUN")
    moon_d.energy = 1.15
    moon_d.color = (0.72, 0.88, 1.0)
    moon_d.angle = math.radians(3.8)
    moon_o = bpy.data.objects.new("Polar_Moonlight_Sun", moon_d)
    moon_dir = (Vector((0.0, 0.0, 0.0)) - Vector((-10.5, -5.0, 11.5))).normalized()
    moon_o.rotation_mode = "QUATERNION"
    moon_o.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(moon_dir)
    col.objects.link(moon_o)

    # 2. Emerald-Cyan Overhead Aurora Canopy Wash (soft green-aqua tint across snow crests!)
    _add_hidden_area(
        "Aurora_Overhead_CanopyLight",
        Vector((0.2, 1.8, 7.6)),
        Vector((0.0, 0.0, 0.6)),
        energy=360.0,
        color=(0.12, 0.98, 0.60),
        size=9.5,
    )

    # 3. Gentle Cool Front Fill on Polar Station (subtle so 2500K warm camp glow dominates!)
    _add_hidden_area(
        "Station_Front_CoolFill",
        Vector((-8.5, -8.8, 4.6)),
        Vector((0.2, 0.2, 1.1)),
        energy=115.0,
        color=(0.76, 0.90, 1.0),
        size=6.0,
    )

    # 4. Underwater Translucent Glacial Back-Rim (carves dramatic cyan-sapphire contrast on facets!)
    _add_hidden_area(
        "Glacier_Underwater_BackRim",
        Vector((5.8, 7.8, -2.6)),
        Vector((-0.3, -0.2, -3.5)),
        energy=540.0,
        color=(0.08, 0.80, 1.0),
        size=8.0,
        size_y=6.5,
    )

    # 5. Internal Aqua Glow tucked inside the Open Diagonal Underwater Ice Arch vault!
    _add_hidden_point(
        "Ice_Arch_Cavern_Glow",
        Vector((-0.45, 0.22, -2.55)),
        energy=255.0,
        color=(0.10, 0.92, 1.0),
        radius=0.85,
    )

    # 6. Underwater Sculpting Key for Blue Whale & Chiseled Front Glacier Facets!
    _add_hidden_area(
        "Underwater_Whale_Key",
        Vector((-6.8, -8.8, -1.9)),
        Vector((-0.3, -2.4, -4.1)),
        energy=340.0,
        color=(0.38, 0.84, 1.0),
        size=6.0,
        size_y=4.5,
    )

    # 7. Deep Sapphire Under-Keel Uplight grazing the sharp inverted spear tip at Z = -7.8m!
    _add_hidden_area(
        "Glacier_Keel_Uplight",
        Vector((-3.2, -4.8, -10.0)),
        Vector((0.4, 0.1, -5.5)),
        energy=240.0,
        color=(0.08, 0.52, 1.0),
        size=5.8,
    )

    # 8. Opposite Right-Side Sculpting Rim (reveals right glacier facets, rear crags & whale in `alt`!)
    _add_hidden_area(
        "Glacier_Right_Rim",
        Vector((11.5, -6.5, -0.8)),
        Vector((0.8, 0.0, -2.5)),
        energy=310.0,
        color=(0.24, 0.78, 1.0),
        size=7.0,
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
    cam_d.clip_end = 180.0
    cam_o = bpy.data.objects.new(name, cam_d)
    cam_o.location = Vector(location)
    direction = (Vector(target) - cam_o.location).normalized()
    cam_o.rotation_mode = "QUATERNION"
    cam_o.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    col.objects.link(cam_o)
    return cam_o


def setup_cameras(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    cams: dict[str, bpy.types.Object] = {}

    # 1. `hero` (PERSP, 45mm): Iconic full-height 1:2 Inverted Iceberg composition!
    cams["hero"] = _make_camera(
        "Cam_Hero",
        location=(-13.0, -13.4, 1.65),
        target=(0.0, 0.0, -1.45),
        col=col,
        lens=45.0,
    )

    # 2. `close1`: Cozy elevated front-3/4 showcase of Above-Water Polar Station, dark-sapphire
    #    meltwater cove + Zodiac boat, orange dome, "ARCTIC-09 · 极光观测站" cabin, Snowcat & aurora!
    cams["close1"] = _make_camera(
        "Cam_Close1",
        location=(-6.35, -7.15, 2.75),
        target=(0.15, 0.08, 1.25),
        col=col,
        lens=40.0,
    )

    # 3. `close2`: Breathtaking Underwater Sanctuary close-up — translucent sapphire-turquoise
    #    chiseled glacier, open glowing Ice Arch, full sculpted Blue Whale (rostrum to forked fluke!),
    #    4 diving penguins & delicate rising bubbles!
    cams["close2"] = _make_camera(
        "Cam_Close2",
        location=(-7.65, -8.85, -3.15),
        target=(-0.25, -1.25, -3.65),
        col=col,
        lens=39.0,
    )

    # 4. `alt`: Dynamic opposite right-3/4 view (swung cleanly so cabin right engineering wall,
    #    roof solar panels, weather mast, rear fractured crags, open glowing Ice Arch, Blue Whale
    #    & soaring aurora ribbons all read dramatically!)
    cams["alt"] = _make_camera(
        "Cam_Alt",
        location=(14.4, -7.2, 1.95),
        target=(0.10, 0.25, -1.45),
        col=col,
        lens=45.0,
    )

    return cams


def build_full_scene() -> dict[str, bpy.types.Object]:
    clear_scene()

    col_ice = get_collection("01_Inverted_Iceberg")
    col_station = get_collection("02_Polar_Station")
    col_dynamic = get_collection("03_Aurora_And_Wildlife")
    col_lights = get_collection("04_Lights_And_Cameras")

    mats = build_materials()

    build_above_water_floe(col_ice, mats)
    build_inverted_underwater_glacier(col_ice, mats)
    build_water_surface_rim(col_dynamic, mats)

    build_geodesic_dome_tent(col_station, mats)
    build_polar_research_cabin(col_station, mats)
    build_weather_mast_and_anemometer(col_station, mats)
    build_polar_snowcat(col_station, mats)
    build_expedition_props(col_station, mats)
    build_research_zodiac_boat(col_station, mats)
    build_standing_penguins(col_station, mats)

    build_aurora_curtains(col_dynamic, mats)
    _, whale_anchors = build_underwater_blue_whale(col_dynamic, mats)
    _, penguin_trails = build_swimming_penguins(col_dynamic, mats)
    build_underwater_bubbles(col_dynamic, mats, penguin_trails, whale_anchors)

    setup_world_and_lighting(col_lights)
    cams = setup_cameras(col_lights)
    bpy.context.scene.camera = cams["hero"]

    try:
        bpy.ops.file.pack_all()
        print("[Pack] Packed all external textures into .blend")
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

    parser = argparse.ArgumentParser(description="Build & render Diorama #15: Inverted Glacial Iceberg & Aurora Station")
    parser.add_argument("--draft", action="store_true", help="Render drafts (1024x1024, 48 samples)")
    parser.add_argument("--final", action="store_true", help="Render finals (1920x1920, 128 samples)")
    parser.add_argument("--views", nargs="+", default=["hero", "close1", "close2", "alt"], help="Views to render")
    parser.add_argument("--no-save", action="store_true", help="Skip saving iceberg_aurora.blend")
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
