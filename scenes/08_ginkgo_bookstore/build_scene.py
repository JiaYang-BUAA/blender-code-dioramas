"""Master builder for the Autumn Ginkgo Bookstore Isometric Diorama (Blender 5.2 LTS + RTX OPTIX Cycles)."""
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
from building import build_bookstore, TREE_CX, TREE_CY, Z_FLOOR1, Z_FLOOR2, Z_ROOF
from street_props import build_street_infrastructure_and_props
from tree_foliage import build_hero_tree_and_foliage


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_render(samples=64, res=1200):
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
    scene.cycles.transparent_max_bounces = 10

    # Enable RTX OPTIX GPU (fallback CUDA)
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

    # Filmic / AgX clean gallery color management
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.02


def setup_lighting_and_world():
    col = ensure_collection("05_Lights_And_Cameras")
    scene = bpy.context.scene

    # World: Crisp soft editorial gallery grey backdrop for Camera rays,
    # while lighting rays receive cool-blue/warm-autumn sky hemisphere fill!
    world = bpy.data.worlds.new("Ginkgo_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (600, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-200, 260)

    # Soft studio mist-grey visible to camera (matches editorial diorama presentation)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.54, 0.57, 0.56, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_cam.location = (80, 140)

    # Physical sky or sky-blue ambient lighting for shadows & reflections
    bg_light = nt.nodes.new("ShaderNodeBackground")
    bg_light.location = (80, -100)
    bg_light.inputs["Strength"].default_value = 0.72

    try:
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.location = (-240, -120)
        sky_types = [e.identifier for e in sky.bl_rna.properties["sky_type"].enum_items]
        if "NISHITA" in sky_types:
            sky.sky_type = "NISHITA"
            sky.sun_disc = False
            sky.sun_elevation = math.radians(26)
            sky.sun_rotation = math.radians(122)
            sky.air_density = 1.25
            sky.dust_density = 1.25
            nt.links.new(sky.outputs["Color"], bg_light.inputs["Color"])
            bg_light.inputs["Strength"].default_value = 0.28
        else:
            bg_light.inputs["Color"].default_value = (0.58, 0.74, 0.94, 1.0)
    except Exception:
        bg_light.inputs["Color"].default_value = (0.58, 0.74, 0.94, 1.0)

    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    mix_bg.location = (360, 40)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_bg.inputs["Fac"])
    nt.links.new(bg_light.outputs["Background"], mix_bg.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

    # 1. Key Golden-Hour Autumn Sun — warm angled raking light painting leafy shadows across facade & road!
    sun_data = bpy.data.lights.new("Sun_AutumnKey", type="SUN")
    sun_data.energy = 4.6
    sun_data.color = (1.0, 0.85, 0.64)
    sun_data.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new("Sun_AutumnKey", sun_data)
    sun_obj.rotation_euler = (math.radians(56), math.radians(12), math.radians(-115))
    col.objects.link(sun_obj)

    # 2. Cool Sky Fill from right-front (subtle so concrete shadows stay sculpted & rich!)
    fill_data = bpy.data.lights.new("Area_CoolFill", type="AREA")
    fill_data.energy = 115.0
    fill_data.color = (0.68, 0.84, 1.0)
    fill_data.size = 12.0
    fill_obj = bpy.data.objects.new("Area_CoolFill", fill_data)
    fill_obj.location = (10.0, -14.0, 8.0)
    direction = Vector((1.0, 1.0, 2.8)) - fill_obj.location
    fill_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(fill_obj)

    # 3. Warm Cozy Interior Practical Lights (Makes 1F cafe & 2F piano gallery glow warmly against cool shadows!)
    interior_lights = [
        ("Light_1F_CoffeeBar", (2.55, 0.75, Z_FLOOR2 - 0.82), 185.0, (1.0, 0.68, 0.30), 0.35),
        ("Light_1F_Entrance",  (0.45, 1.35, Z_FLOOR2 - 0.82), 165.0, (1.0, 0.70, 0.34), 0.35),
        ("Light_1F_Shelves",   (1.50, 3.25, Z_FLOOR2 - 0.90), 115.0, (1.0, 0.66, 0.28), 0.35),
        ("Light_2F_Piano",     (0.65, 2.75, Z_ROOF - 0.72),   210.0, (1.0, 0.70, 0.34), 0.42),
        ("Light_2F_Lounge",    (2.65, 0.75, Z_ROOF - 0.80),   180.0, (1.0, 0.68, 0.32), 0.42),
        ("Light_Vending_Glow", (-1.52, -0.78, Z_FLOOR1 + 0.95), 32.0, (1.0, 0.92, 0.76), 0.22),
        ("Light_StreetLamp",   (-2.44, 2.72, 3.00),            48.0, (1.0, 0.76, 0.42), 0.18),
    ]
    for lname, lloc, energy, lcol, rad in interior_lights:
        ld = bpy.data.lights.new(lname, type="POINT")
        ld.energy = energy
        ld.color = lcol
        ld.shadow_soft_size = rad
        lo = bpy.data.objects.new(lname, ld)
        lo.location = lloc
        col.objects.link(lo)

    return col


def _add_aimed_camera(name, loc, target, ortho_scale=None, lens=55.0, col=None):
    cam_data = bpy.data.cameras.new(name)
    if ortho_scale is not None:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens
    cam_data.clip_start = 0.1
    cam_data.clip_end = 200.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam_obj)
    return cam_obj


def setup_cameras(col):
    cams = {}
    # 1. Hero Isometric Diorama Shot (classic 27.5 deg iso showing BOTH sculpted boughs beneath canopy & full cutaway base!)
    cams["hero"] = _add_aimed_camera(
        "Cam_Hero_Iso",
        loc=(-22.5, -22.5, 16.4),
        target=(0.35, 0.42, 3.90),
        ortho_scale=17.9,
        col=col,
    )
    # 2. Close-up Storefront, Signboard, Car, Bike & Vending Machine
    cams["storefront"] = _add_aimed_camera(
        "Cam_Close_Storefront",
        loc=(-14.5, -10.5, 6.2),
        target=(-0.85, 1.35, 1.85),
        ortho_scale=None,
        lens=62.0,
        col=col,
    )
    # 3. Close-up Giant Ginkgo Trunk & 2F Piano Gallery + Canopy
    cams["tree2f"] = _add_aimed_camera(
        "Cam_Close_Tree_2F",
        loc=(-12.5, -13.5, 9.2),
        target=(1.45, 1.75, 5.15),
        ortho_scale=None,
        lens=55.0,
        col=col,
    )
    # 4. Alternate Right-Front 3/4 View (checks balcony, stairs, bus stop, crosswalk)
    cams["alt"] = _add_aimed_camera(
        "Cam_Alt_Right",
        loc=(15.5, -24.5, 16.5),
        target=(1.05, 0.65, 3.35),
        ortho_scale=17.5,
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
    p.add_argument("--views", type=str, default="hero,storefront,alt")
    p.add_argument("--tag", type=str, default="draft")
    return p.parse_args(argv)


def main():
    args = parse_args()
    reset_scene()
    mats = build_material_library()
    build_environment(mats)
    build_bookstore(mats)
    _, wire_curves = build_street_infrastructure_and_props(mats)
    build_hero_tree_and_foliage(mats, wire_curves=wire_curves)
    lc_col = setup_lighting_and_world()
    cams = setup_cameras(lc_col)

    configure_render(samples=args.samples, res=args.res)

    # Pack all PIL textures into .blend so file is completely self-contained
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print("Pack warning:", e)

    blend_path = os.path.join(SCRIPT_DIR, "ginkgo_bookstore.blend")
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
