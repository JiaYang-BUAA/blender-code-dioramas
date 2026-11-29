"""Master Scene Assembly & Rendering Script for Diorama #12: Open Pop-Up Antique Book.

Usage (from PowerShell with BelowNormal priority & CPU affinity cores 0-1):
    blender -b -t 2 --factory-startup -P build_scene.py -- --mode draft
    blender -b -t 2 --factory-startup -P build_scene.py -- --mode final
"""
import argparse
import math
import os
import sys
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from materials import build_materials
from open_book_base import build_open_book_world
from treehouse_and_tower import build_left_oak_and_treehouse, build_right_observatory_tower
from magic_props import (
    build_floating_pages_spiral,
    build_origami_paper_birds,
    build_magic_firefly_motes,
    build_ground_storybook_props,
)

RENDER_DIR = os.path.join(BASE_DIR, "renders")
BLEND_PATH = os.path.join(BASE_DIR, "popup_book_library.blend")
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def configure_cycles_quiet_gpu(scene, resolution=1024, samples=48):
    """Strict quiet CPU/GPU Cycles configuration for Blender 5.2."""
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2

    # Enable OPTIX with CUDA fallback; STRICTLY disable CPU compute!
    prefs = bpy.context.preferences.addons["cycles"].preferences
    gpu_ready = False
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                print(f"[Cycles] Enabled {backend} GPU ({len(gpus)} device(s)); CPU disabled.")
                gpu_ready = True
                break
        except Exception as exc:
            print(f"[Cycles] Backend {backend} unavailable: {exc}")
    if not gpu_ready:
        print("[Cycles] WARNING: No OptiX/CUDA GPU detected; falling back.")

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8

    # OpenImageDenoise on GPU with RGB + Albedo + Normal!
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_use_gpu = True

    scene.render.resolution_x = resolution
    scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # AgX Color Management
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.15


def setup_editorial_twilight_world(scene):
    """Serene velvety midnight-slate/plum-indigo radial twilight backdrop via LightPath Is Camera Ray."""
    world = bpy.data.worlds.new("Storybook_Twilight_World")
    scene.world = world
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    out.location = (820, 0)

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (580, 0)
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (280, 260)
    links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])

    # 1) Scene Lighting Ambient Background (Non-Camera Rays): cool soft silvery-indigo twilight
    bg_light = nodes.new("ShaderNodeBackground")
    bg_light.location = (280, 60)
    bg_light.inputs["Color"].default_value = (0.12, 0.20, 0.36, 1.0)
    bg_light.inputs["Strength"].default_value = 0.32
    links.new(bg_light.outputs["Background"], mix_sh.inputs[1])

    # 2) Camera Ray Velvety Midnight-Plum-Indigo Editorial Vignette Halo (Window Space!)
    bg_cam = nodes.new("ShaderNodeBackground")
    bg_cam.location = (280, -160)
    bg_cam.inputs["Strength"].default_value = 1.0

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, -180)
    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-640, -180)
    # Center radial halo gently behind diorama center (0.5, 0.48)
    mapping.inputs["Location"].default_value = (-0.50, -0.48, 0.0)
    mapping.inputs["Scale"].default_value = (1.55, 1.45, 1.0)
    links.new(tc.outputs["Window"], mapping.inputs["Vector"])

    vec_len = nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    vec_len.location = (-400, -180)
    links.new(mapping.outputs["Vector"], vec_len.inputs[0])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-120, -180)
    elems = ramp.color_ramp.elements
    elems[0].position = 0.05
    elems[0].color = (0.068, 0.064, 0.165, 1.0)     # Soft luminous velvety plum-indigo studio halo behind subject!
    elems[1].position = 0.62
    elems[1].color = (0.022, 0.026, 0.068, 1.0)     # Mid midnight-slate
    e2 = ramp.color_ramp.elements.new(1.0)
    e2.color = (0.008, 0.010, 0.028, 1.0)           # Deep velvet indigo corners
    links.new(vec_len.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])
    links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])


def add_area_light(col, name, loc, target, energy, color, size, size_y=None, hide_reflections=True):
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.color = color
    ldata.shape = "RECTANGLE" if size_y else "DISK"
    ldata.size = size
    if size_y:
        ldata.size_y = size_y
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    col.objects.link(lobj)
    lobj.location = Vector(loc)
    direction = (Vector(target) - Vector(loc)).normalized()
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    lobj.visible_camera = False
    if hide_reflections:
        lobj.visible_transmission = False
        lobj.visible_glossy = False
    return lobj


def add_point_light(col, name, loc, energy, color, radius=0.14):
    ldata = bpy.data.lights.new(name=name, type="POINT")
    ldata.energy = energy
    ldata.color = color
    ldata.shadow_soft_size = radius
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    col.objects.link(lobj)
    lobj.location = Vector(loc)
    lobj.visible_camera = False
    lobj.visible_transmission = False
    return lobj


def setup_lighting(col, lantern_positions, extra_lights):
    """Storybook twilight moonlight key/rim + warm golden 2600K interior & lantern pools."""
    # 1) Silvery-Cool Moonlight Key (grazing raking light sculpting curved pages, stacked edges, foliage & brass!)
    sun_data = bpy.data.lights.new(name="Moonlight_Key_Sun", type="SUN")
    sun_data.energy = 2.45
    sun_data.color = (0.72, 0.84, 1.0)
    sun_data.angle = math.radians(4.8)
    sun_obj = bpy.data.objects.new("Moonlight_Key_Sun", sun_data)
    col.objects.link(sun_obj)
    sun_dir = (Vector((0.0, 0.0, 2.8)) - Vector((-11.5, -8.8, 15.8))).normalized()
    sun_obj.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

    # 2) Subtle Warm Parchment Front Fill (delicate lift on leather spine, ribbon & Latin script without flattening twilight!)
    add_area_light(
        col, "Warm_Front_Fill",
        loc=(2.8, -13.8, 5.8), target=(0.0, -0.6, 2.2),
        energy=245.0, color=(1.0, 0.86, 0.68), size=7.2, hide_reflections=True,
    )

    # 3) Cool Silvery-Blue Back-Right Rim Light (crisp silhouette separation on blue spire, oak crown & floating pages!)
    add_area_light(
        col, "Moon_Rim_BackRight",
        loc=(10.5, 10.5, 11.8), target=(0.5, 0.0, 4.6),
        energy=1580.0, color=(0.54, 0.76, 1.0), size=8.2, hide_reflections=True,
    )

    # 4) Soft Back-Left Rim Accent (separates lush oak canopy & left brass corner from velvet twilight)
    add_area_light(
        col, "Moon_Rim_BackLeft",
        loc=(-11.5, 9.2, 9.5), target=(-2.5, 0.0, 4.0),
        energy=920.0, color=(0.68, 0.82, 1.0), size=7.0, hide_reflections=True,
    )

    # 5) Subtle Under-Book Warm Rim Uplight (reveals gilded leather cover underside, spine ribs & silk ribbon!)
    add_area_light(
        col, "Under_Spine_Rim",
        loc=(0.0, -8.2, -3.5), target=(0.0, -1.8, -0.1),
        energy=220.0, color=(0.98, 0.78, 0.54), size=6.2, hide_reflections=True,
    )

    # 6) Warm Golden 2600K Bridge Hanging Lantern Point Lights
    for i, lp in enumerate(lantern_positions):
        add_point_light(col, f"Bridge_Lantern_Light_{i}", lp, energy=32.0, color=(1.0, 0.60, 0.18), radius=0.11)

    # 7) Luminous Turquoise Spine Brook Accent Glows
    for i, (bx, by, bz) in enumerate([(0.0, -2.55, 0.72), (0.0, -1.25, 0.78), (0.0, 0.65, 0.88)]):
        add_point_light(col, f"Brook_Glow_{i}", (bx, by, bz), energy=22.0, color=(0.08, 0.84, 0.80), radius=0.26)

    # 8) Treehouse Interior, Tower Bookshelf Interiors, Balcony & Garden Practical Lights
    for name, pos, energy, color in extra_lights:
        add_point_light(col, name, pos, energy=energy, color=color, radius=0.15)


def add_camera(col, name, loc, target, lens=44.0):
    cdata = bpy.data.cameras.new(name=name)
    cdata.type = "PERSP"
    cdata.lens = lens
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.1
    cdata.clip_end = 200.0
    cobj = bpy.data.objects.new(name=name, object_data=cdata)
    col.objects.link(cobj)
    cobj.location = Vector(loc)
    direction = (Vector(target) - Vector(loc)).normalized()
    cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cobj


def setup_cameras(col):
    """4 curated cameras breaking the rigid 45° diamond angle with generous margins."""
    cams = {}
    # 1) HERO: Charismatic slightly lower-elevated front-left ~22° off front-center!
    cams["hero"] = add_camera(
        col, "Camera_Hero",
        loc=(-7.8, -19.6, 9.8),
        target=(0.15, 0.0, 4.02),
        lens=43.0,
    )
    # 2) CLOSE1: Intimate close-up framing ENTIRE treehouse bay window & desk lamp, arched bridge, brook & '星页书馆' plaque!
    cams["close1"] = add_camera(
        col, "Camera_Close1",
        loc=(-1.75, -10.5, 5.15),
        target=(-0.62, -0.70, 2.82),
        lens=46.0,
    )
    # 3) CLOSE2: Full hero portrait of Observatory Library Tower (Gothic door, armillary sphere, bookshelf windows, telescope & blue spire!)
    cams["close2"] = add_camera(
        col, "Camera_Close2",
        loc=(0.70, -11.6, 7.25),
        target=(2.95, 0.25, 5.75),
        lens=45.0,
    )
    # 4) ALT: Dramatic right-3/4 elevated view showcasing gilded leather cover edge, brass corners, fanned paper edges, tower & treehouse!
    cams["alt"] = add_camera(
        col, "Camera_Alt",
        loc=(13.8, -14.5, 11.2),
        target=(0.05, 0.10, 4.02),
        lens=43.0,
    )
    return cams


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["draft", "final", "build_only"], default="draft")
    args = parser.parse_args(argv)

    clear_scene()
    scene = bpy.context.scene

    # Organized Collections
    col_book = make_collection("01_Open_Antique_Book")
    col_left = make_collection("02_Left_Oak_Treehouse")
    col_right = make_collection("03_Right_Observatory_Tower")
    col_magic = make_collection("04_Magical_Floating_Elements")
    col_lights = make_collection("05_Lights_And_Cameras")

    print("[Build] Creating PBR materials...")
    mats = build_materials()

    print("[Build] Building open leather book, curved layered pages, ribbon, spine brook & footbridge...")
    lantern_positions = build_open_book_world(col_book, mats)

    print("[Build] Building gnarled oak tree & two-level shingled treehouse...")
    th_lights = build_left_oak_and_treehouse(col_left, mats)

    print("[Build] Building observatory library tower, bookshelves, armillary sphere & signboard...")
    tw_lights = build_right_observatory_tower(col_right, mats)

    print("[Build] Building floating pages spiral, origami paper birds, firefly motes & micro-props...")
    build_floating_pages_spiral(col_magic, mats)
    build_origami_paper_birds(col_magic, mats)
    build_magic_firefly_motes(col_magic, mats)
    garden_lights = build_ground_storybook_props(col_book, mats)

    print("[Build] Setting up editorial twilight world, lights & cameras...")
    setup_editorial_twilight_world(scene)
    setup_lighting(col_lights, lantern_positions, th_lights + tw_lights + garden_lights)
    cams = setup_cameras(col_lights)
    scene.camera = cams["hero"]

    # Configure render quality according to mode
    if args.mode == "final":
        configure_cycles_quiet_gpu(scene, resolution=1920, samples=128)
        prefix = "final"
    else:
        configure_cycles_quiet_gpu(scene, resolution=1024, samples=48)
        prefix = "draft"

    # Pack all PIL PNG textures cleanly into .blend before saving!
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[Build] Packed & saved {BLEND_PATH}")

    # Verify required distinct named animation-ready objects exist!
    required_objs = [
        "Floating_Pages_Spiral",
        "Origami_Paper_Birds",
        "Magic_Firefly_Motes",
        "Spine_Brook_Water",
        "Oak_Canopy_Leaves",
        "Bridge_Hanging_Lanterns",
        "Armillary_Sphere_Rings",
    ]
    missing = [n for n in required_objs if n not in bpy.data.objects]
    if missing:
        raise RuntimeError(f"Missing required distinct objects: {missing}")
    print("[Verify] All distinct animation-ready objects present:", required_objs)

    if args.mode == "build_only":
        return

    for view_key in ("hero", "close1", "close2", "alt"):
        scene.camera = cams[view_key]
        out_path = os.path.join(RENDER_DIR, f"{prefix}_{view_key}.png")
        scene.render.filepath = out_path
        print(f"[Render] Rendering {prefix}_{view_key} -> {out_path} ...")
        bpy.ops.render.render(write_still=True)
        print(f"[Render] Finished {out_path}")


if __name__ == "__main__":
    main()
