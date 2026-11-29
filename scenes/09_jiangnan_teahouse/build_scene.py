"""
Master Scene Builder & Quiet-CPU Multi-View Renderer for Diorama #8:
"江南烟雨石拱桥与临水茶肆"
Enforces strict 2-core quiet CPU rules + RTX 5070 Ti OPTIX GPU + GPU OpenImageDenoise + AgX.
Usage:
  blender -b -t 2 --factory-startup --python build_scene.py -- --mode draft
  blender -b -t 2 --factory-startup --python build_scene.py -- --mode final
"""

import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import materials
import canal_bridge
import jiangnan_teahouse
import boat_willow_props


def parse_args():
    mode = "draft"
    views = ["hero", "close1", "close2", "alt"]
    argv = sys.argv
    if "--" in argv:
        extra = argv[argv.index("--") + 1:]
        i = 0
        while i < len(extra):
            if extra[i] == "--mode" and i + 1 < len(extra):
                mode = extra[i + 1]
                i += 2
            elif extra[i] == "--views" and i + 1 < len(extra):
                views = extra[i + 1].split(",")
                i += 2
            else:
                i += 1
    return mode, views


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render_and_gpu(mode):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    # STRICT QUIET CPU LIMITS
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2

    # Enable RTX 5070 Ti OPTIX GPU (fallback CUDA)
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
                scene.cycles.device = "GPU"
                gpu_enabled = True
                print(f"[GPU] Enabled Cycles {backend} on {[d.name for d in devs]}")
                break
        except Exception as e:
            print(f"[GPU] {backend} init warning: {e}")
    if not gpu_enabled:
        print("[GPU] Falling back to CPU (2 threads)")
        scene.cycles.device = "CPU"

    # Sampling & Denoising (GPU OIDN with Albedo + Normal passes)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015 if mode == "final" else 0.03
    scene.cycles.samples = 128 if mode == "final" else 48
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_use_gpu = True

    # Rich water refraction/reflection & transparency bounces
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 12
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.volume_bounces = 2
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = 8.0

    # Resolution
    res = 1920 if mode == "final" else 1024
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"

    # AgX Color Management
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15


def setup_world_and_lighting(col):
    """
    Poetic Jiangnan Ink-Wash Overcast Rain Lighting:
    - Camera backdrop: Soft Song-dynasty celadon-mist blue-grey (0.36, 0.43, 0.46) linear -> #A7B7BC editorial tone!
    - Scene ambient lighting: Cool diffused overcast misty skylight (0.28, 0.36, 0.42) so warm crimson lanterns
      & golden-amber teahouse glow pop with dramatic poetic contrast across the dark wet flagstones and jade canal!
    """
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Jiangnan_Mist_World")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (500, 0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (260, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (0, 220)

    # Background for scene illumination (cool overcast rainy Jiangnan sky — restrained so lanterns sing!)
    bg_light = nt.nodes.new("ShaderNodeBackground")
    bg_light.location = (0, 20)
    bg_light.inputs["Color"].default_value = (0.38, 0.48, 0.56, 1.0)
    bg_light.inputs["Strength"].default_value = 0.52

    # Background strictly for camera rays (subtle vertical ink-wash mist gradient around (0.36, 0.43, 0.46) linear!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-520, -220)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-340, -220)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-160, -220)
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0.30, 0.37, 0.41, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.40, 0.47, 0.50, 1.0)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (40, -200)
    bg_cam.inputs["Strength"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_light.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Soft Overcast-Rain Directional Key Sun (cool celadon-silver daylight grazing wet tiles & flagstones!)
    sun_d = bpy.data.lights.new("Misty_Skylight_Key", type="SUN")
    sun_d.color = (0.78, 0.88, 0.96)
    sun_d.energy = 1.35
    sun_d.angle = math.radians(16.0)  # very soft misty overcast shadows!
    sun_o = bpy.data.objects.new("Misty_Skylight_Key", sun_d)
    sun_o.rotation_euler = (math.radians(46.0), math.radians(-18.0), math.radians(-38.0))
    col.objects.link(sun_o)

    # Gentle Cool Silver Rim Area Light from back-left to highlight willow fronds, upturned dark eaves & rain threads!
    rim_d = bpy.data.lights.new("Misty_Silver_Rim", type="AREA")
    rim_d.shape = "RECTANGLE"
    rim_d.size = 9.0
    rim_d.size_y = 6.0
    rim_d.color = (0.74, 0.88, 0.95)
    rim_d.energy = 380.0
    rim_o = bpy.data.objects.new("Misty_Silver_Rim", rim_d)
    rim_o.location = (-8.5, 9.5, 8.2)
    direction = Vector((0.5, -1.0, 1.8)) - rim_o.location
    rim_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(rim_o)

    # Soft Front-Left Sky Fill to keep wet stonework readable without flattening shadows
    fill_d = bpy.data.lights.new("Cool_Mist_Fill", type="AREA")
    fill_d.shape = "RECTANGLE"
    fill_d.size = 10.0
    fill_d.size_y = 8.0
    fill_d.color = (0.76, 0.86, 0.92)
    fill_d.energy = 160.0
    fill_o = bpy.data.objects.new("Cool_Mist_Fill", fill_d)
    fill_o.location = (-9.0, -10.0, 6.5)
    direction = Vector((0.5, 0.0, 1.5)) - fill_o.location
    fill_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(fill_o)


def add_camera(name, loc, target, lens, col):
    cam_d = bpy.data.cameras.new(name)
    cam_d.lens = lens
    cam_d.clip_start = 0.1
    cam_d.clip_end = 200.0
    cam_o = bpy.data.objects.new(name, cam_d)
    cam_o.location = Vector(loc)
    direction = Vector(target) - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam_o)
    return cam_o


def build_all():
    clear_scene()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Diorama_Jiangnan_Teahouse")
    scene.collection.children.link(col)

    mats = materials.create_all_materials()

    canal_bridge.build_canal_and_plinth(mats, col)
    canal_bridge.build_stone_arch_bridge(mats, col)
    jiangnan_teahouse.build_jiangnan_teahouse(mats, col)
    boat_willow_props.build_wupeng_boat(mats, col)
    boat_willow_props.build_weeping_willow(mats, col)
    boat_willow_props.build_storytelling_props(mats, col)

    setup_world_and_lighting(col)

    # 4 Showcase Cameras
    cams = {
        # Hero Isometric: Front-Left 3/4 view showing entire 12x12 cutaway canal plinth, bridge arch, willow, boat, umbrella & teahouse!
        "hero": add_camera("Cam_Hero", (-14.2, -15.2, 10.8), (0.25, -0.35, 1.95), 50.0, col),
        # Close 1: Intimate Canal View — Wupeng Boat foreground + Stone Arch Bridge full reflection + red lanterns & tea banner!
        "close1": add_camera("Cam_Close1_Bridge_Boat", (5.85, -5.90, 2.35), (-0.30, -2.05, 1.22), 40.0, col),
        # Close 2: Waterside Teahouse Balcony — Entire 2-story teahouse from red canal reflections up to flying eaves & horse-head gables!
        "close2": add_camera("Cam_Close2_Teahouse", (-0.35, -8.85, 3.85), (2.85, 0.45, 3.15), 44.0, col),
        # Alt Right 3/4 Elevated Isometric: East horse-head gable + moon window + bamboo lane + receding canal & arch bridge!
        "alt": add_camera("Cam_Alt_Right", (14.2, -15.2, 10.8), (-0.15, -0.35, 1.95), 50.0, col),
    }
    scene.camera = cams["hero"]
    return cams


def main():
    mode, views = parse_args()
    cams = build_all()
    setup_render_and_gpu(mode)

    # Pack all external PIL PNG textures cleanly into .blend
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print(f"[Pack] Warning: {e}")

    blend_path = os.path.join(SCRIPT_DIR, "jiangnan_teahouse.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[Save] Saved packed scene to {blend_path}")

    out_dir = os.path.join(SCRIPT_DIR, "renders")
    os.makedirs(out_dir, exist_ok=True)
    prefix = "final" if mode == "final" else "draft"

    scene = bpy.context.scene
    for v in views:
        if v not in cams:
            continue
        scene.camera = cams[v]
        out_path = os.path.join(out_dir, f"{prefix}_{v}.png")
        scene.render.filepath = out_path
        print(f"[Render] Starting {prefix}_{v}.png ({scene.render.resolution_x}x{scene.render.resolution_y}, {scene.cycles.samples} spp)...")
        bpy.ops.render.render(write_still=True)
        print(f"[Render] Finished {out_path}")


if __name__ == "__main__":
    main()
