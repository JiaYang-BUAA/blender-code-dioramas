"""Master scene builder for Diorama #2: 24-Hour Convenience Store Under a Rainy-Night Elevated Highway Viaduct (Blender 5.2 LTS + RTX OPTIX Cycles)."""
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
from env_base import ensure_collection, build_environment
from viaduct_store import build_viaduct_and_store, Z_GROUND, VIADUCT_Z_TOP
from street_props import build_street_props


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_render(samples=48, res=1024):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 12
    # Prevent stray caustic fireflies on ultra-glossy mirror puddles
    scene.cycles.sample_clamp_indirect = 10.0

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpu_found = False
            for d in prefs.devices:
                if d.type == backend:
                    d.use = True
                    gpu_found = True
                else:
                    d.use = False
            if gpu_found:
                print(f"[Cycles] Using {backend} GPU acceleration")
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
    scene.view_settings.exposure = 0.06


def _add_point_light(name, loc, energy, color, radius=0.25, col=None, glossy=True):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    if not glossy and hasattr(lo, "visible_glossy"):
        lo.visible_glossy = False
    col.objects.link(lo)
    return lo


def _add_area_light(name, loc, target, energy, color, size_x=1.5, size_y=1.5, col=None, glossy=True):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if not glossy and hasattr(lo, "visible_glossy"):
        lo.visible_glossy = False
    col.objects.link(lo)
    return lo


def _add_spot_light(name, loc, target, energy, color, spot_deg=52.0, blend=0.55, radius=0.14, col=None, glossy=True):
    ld = bpy.data.lights.new(name, type="SPOT")
    ld.energy = energy
    ld.color = color
    ld.spot_size = math.radians(spot_deg)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if not glossy and hasattr(lo, "visible_glossy"):
        lo.visible_glossy = False
    col.objects.link(lo)
    return lo


def setup_lighting_and_world():
    col = ensure_collection("05_Lights_And_Cameras")
    scene = bpy.context.scene

    # 1. Moody Rainy-Night World: Camera sees deep indigo-slate backdrop,
    #    while lighting & glossy reflections receive cool midnight-blue moonlight!
    world = bpy.data.worlds.new("Rainy_Konbini_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (560, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-200, 260)

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.04, 0.055, 0.085, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_cam.location = (80, 140)

    bg_light = nt.nodes.new("ShaderNodeBackground")
    bg_light.inputs["Color"].default_value = (0.10, 0.18, 0.34, 1.0)
    bg_light.inputs["Strength"].default_value = 0.55
    bg_light.location = (80, -100)

    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    mix_bg.location = (340, 40)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_bg.inputs["Fac"])
    nt.links.new(bg_light.outputs["Background"], mix_bg.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

    # 2. Cool Blue-Silver Directional Moonlight Rim (sculpts brutalist viaduct, wet roofs & car!)
    sun_data = bpy.data.lights.new("Moon_Rim_Sun", type="SUN")
    sun_data.energy = 0.85
    sun_data.color = (0.58, 0.76, 1.0)
    sun_data.angle = math.radians(3.5)
    sun_obj = bpy.data.objects.new("Moon_Rim_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-130))
    col.objects.link(sun_obj)

    # Subtle cool-indigo front fill (visible_glossy=False so wet asphalt stays velvety dark & mirror reflections stay vivid!)
    _add_area_light(
        "Fill_CoolNight",
        loc=(-14.0, -12.0, 9.5),
        target=(0.5, 1.5, 2.5),
        energy=72.0,
        color=(0.42, 0.64, 1.0),
        size_x=14.0,
        size_y=10.0,
        col=col,
        glossy=False,
    )

    # 3. STRONG Warm-White & Amber 24H Convenience Store Interior Lighting!
    # Pours radiant welcoming sanctuary warmth out through the wide glass onto wet tiles & puddles!
    _add_area_light("Store_Ceil_Front", (1.35, 0.55, Z_GROUND + 2.74), (1.35, 0.55, Z_GROUND), 230.0, (1.0, 0.84, 0.62), 3.2, 0.75, col, glossy=False)
    _add_area_light("Store_Ceil_Mid",   (1.85, 1.85, Z_GROUND + 2.74), (1.85, 1.85, Z_GROUND), 250.0, (1.0, 0.88, 0.68), 3.4, 0.85, col, glossy=False)
    _add_area_light("Store_Ceil_Back",  (1.85, 3.10, Z_GROUND + 2.74), (1.85, 3.10, Z_GROUND), 175.0, (0.94, 0.96, 1.0), 3.4, 0.75, col, glossy=False)
    # Warm golden practical glow over Oden case & entrance soffit spill
    _add_point_light("Light_Oden_Amber",    (1.08, 0.36, Z_GROUND + 1.48), 52.0,  (1.0, 0.64, 0.20), 0.16, col, glossy=False)
    _add_area_light("Light_Entrance_Spill", (-0.82, 1.80, Z_GROUND + 2.42), (-1.45, 1.80, Z_GROUND), 155.0, (1.0, 0.84, 0.60), 0.40, 3.80, col, glossy=False)
    _add_area_light("Light_FrontY_Spill",   (1.15, -0.62, Z_GROUND + 2.42), (1.15, -1.40, Z_GROUND), 130.0, (1.0, 0.84, 0.60), 3.60, 0.40, col, glossy=False)

    # 4. Vivid Neon Blade Sign & Vending Machine Practical Lights (glossy=False so NO fake orb glares in puddles/glass!)
    _add_point_light("Light_Neon_Cyan",    (-1.12, -0.82, 1.45), 62.0,  (0.14, 0.96, 0.82), 0.28, col, glossy=False)
    _add_point_light("Light_Neon_Coral",   (-1.12, -0.82, 2.25), 68.0,  (1.0, 0.30, 0.12),  0.28, col, glossy=False)
    _add_point_light("Light_Vending_Cold", (2.86, -1.24, Z_GROUND + 1.15), 58.0, (0.52, 0.84, 1.0),  0.26, col, glossy=False)
    _add_point_light("Light_Vending_Hot",  (3.92, -1.24, Z_GROUND + 1.15), 58.0, (1.0, 0.62, 0.28),  0.26, col, glossy=False)
    _add_point_light("Light_Payphone",     (5.02, -1.52, Z_GROUND + 1.82), 48.0, (0.86, 1.0, 0.90),  0.18, col, glossy=False)
    _add_point_light("Light_Traffic_Red",  (3.25, -2.84, Z_GROUND + 3.45), 72.0, (1.0, 0.10, 0.06),  0.20, col, glossy=False)

    # 5. Kei-Van Headlight Spot Beams + Red Taillight Glow + Left Cobra-Head Streetlamp!
    _add_spot_light("Kei_Headlight_L", (-4.06, -1.46, 0.64), (-4.06, -4.65, 0.0), 260.0, (1.0, 0.86, 0.58), spot_deg=54.0, blend=0.58, radius=0.08, col=col, glossy=False)
    _add_spot_light("Kei_Headlight_R", (-3.10, -1.46, 0.64), (-3.10, -4.65, 0.0), 260.0, (1.0, 0.86, 0.58), spot_deg=54.0, blend=0.58, radius=0.08, col=col, glossy=False)
    _add_point_light("Kei_Taillight_Glow", (-3.58, 1.86, 0.66), 55.0, (1.0, 0.08, 0.05), 0.22, col, glossy=False)
    _add_spot_light("Left_StreetLamp_Spot", (-4.32, 1.25, 4.72), (-3.55, 0.95, 0.0), 420.0, (1.0, 0.62, 0.20), spot_deg=92.0, blend=0.58, radius=0.22, col=col, glossy=False)

    # 6. Massive Elevated Highway Viaduct Amber Cobra-Head Streetlights + Upper Taxi Beams!
    _add_spot_light("Viaduct_Lamp_L", (-3.05, 4.10, VIADUCT_Z_TOP + 2.72), (-3.05, 3.65, VIADUCT_Z_TOP), 680.0, (1.0, 0.56, 0.14), spot_deg=98.0, blend=0.55, radius=0.25, col=col, glossy=False)
    _add_spot_light("Viaduct_Lamp_R", (2.75, 4.10, VIADUCT_Z_TOP + 2.72),  (2.75, 3.65, VIADUCT_Z_TOP),  680.0, (1.0, 0.56, 0.14), spot_deg=98.0, blend=0.55, radius=0.25, col=col, glossy=False)
    _add_spot_light("Taxi_Headlight_Beam", (-2.22, 3.06, VIADUCT_Z_TOP + 0.62), (-5.65, 3.06, VIADUCT_Z_TOP + 0.05), 340.0, (1.0, 0.88, 0.62), spot_deg=52.0, blend=0.55, radius=0.14, col=col, glossy=False)
    _add_point_light("Taxi_Taillight_Glow", (1.45, 3.06, VIADUCT_Z_TOP + 0.64), 72.0, (1.0, 0.08, 0.05), 0.22, col, glossy=False)

    return col


def _add_aimed_camera(name, loc, target, ortho_scale=None, lens=50.0, col=None):
    cam_data = bpy.data.cameras.new(name)
    if ortho_scale is not None:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens
    cam_data.clip_start = 0.1
    cam_data.clip_end = 250.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam_obj)
    return cam_obj


def setup_cameras(col):
    cams = {}
    # 1. Hero Isometric Diorama Shot (shows entire cutaway slab, mirror puddles, glowing 24H store & towering viaduct!)
    cams["hero"] = _add_aimed_camera(
        "Cam_Hero_Iso",
        loc=(-22.5, -22.5, 16.6),
        target=(0.15, 0.25, 3.45),
        ortho_scale=18.2,
        col=col,
    )
    # 2. Close1: Storefront, White Kei-Van, Umbrella Stand, Vertical Neon Sign & Mirror Puddle Reflections!
    cams["close1"] = _add_aimed_camera(
        "Cam_Close1_Storefront",
        loc=(-12.6, -11.2, 4.2),
        target=(-0.80, -0.30, 1.38),
        ortho_scale=None,
        lens=52.0,
        col=col,
    )
    # 3. Close2: Massive Viaduct, Brutalist Piers, Highway Signs, Midnight Taxi & Glowing Konbini Neon Signage!
    cams["close2"] = _add_aimed_camera(
        "Cam_Close2_Viaduct",
        loc=(-11.2, -12.6, 5.8),
        target=(0.35, 1.45, 4.45),
        ortho_scale=None,
        lens=50.0,
        col=col,
    )
    # 4. Alt: Right 3/4 View (checks -Y storefront, 2 glowing vending machines, payphone, crosswalk puddle & viaduct span)
    cams["alt"] = _add_aimed_camera(
        "Cam_Alt_Right",
        loc=(16.2, -23.8, 16.4),
        target=(1.00, 0.65, 3.45),
        ortho_scale=18.2,
        col=col,
    )
    bpy.context.scene.camera = cams["hero"]
    return cams


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--res", type=int, default=1024)
    p.add_argument("--views", type=str, default="hero,close1,close2,alt")
    p.add_argument("--tag", type=str, default="draft")
    return p.parse_args(argv)


def main():
    args = parse_args()
    reset_scene()
    mats = build_material_library()
    build_environment(mats)
    build_viaduct_and_store(mats)
    build_street_props(mats)
    lc_col = setup_lighting_and_world()
    cams = setup_cameras(lc_col)

    configure_render(samples=args.samples, res=args.res)

    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print("Pack warning:", e)

    blend_path = os.path.join(SCRIPT_DIR, "rainy_konbini.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[Saved] {blend_path}")

    out_dir = os.path.join(SCRIPT_DIR, "renders")
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    for v in [s.strip() for s in args.views.split(",") if s.strip()]:
        if v not in cams:
            continue
        scene.camera = cams[v]
        out_path = os.path.join(out_dir, f"{args.tag}_{v}.png")
        scene.render.filepath = out_path
        print(f"[Rendering] {v} -> {out_path} ({args.res}x{args.res}, {args.samples} samples)")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
