"""Master Scene Builder & Quiet OPTIX GPU Renderer for Diorama #11: European Clocktower & Vintage Tram."""

import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from materials import create_all_materials
from cobble_base import build_cobble_base, SIDEWALK_Z
from clocktower_bakery import build_clocktower, build_bakery_cafe
from vintage_tram_props import (
    build_heritage_tram,
    build_overhead_wires_and_streetlamps,
    build_cafe_terrace_and_plaza_props,
)

RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")
BLEND_PATH = os.path.join(SCRIPT_DIR, "european_clocktower.blend")
os.makedirs(RENDERS_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_quiet_optix(scene, res=1024, samples=48):
    """Enforce strict quiet 2-core CPU + RTX 5070 Ti OPTIX GPU + GPU OIDN + AgX."""
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2

    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_type = "OPTIX"
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == "OPTIX"]
        if not gpus:
            device_type = "CUDA"
            prefs.compute_device_type = "CUDA"
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == "CUDA"]
    except Exception:
        device_type = "CUDA"
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == "CUDA"]

    for d in prefs.devices:
        d.use = (d.type == device_type)
    print(f"[Cycles] Active GPU backend: {device_type}, enabled devices: {[d.name for d in prefs.devices if d.use]}")

    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.sample_clamp_indirect = 10.0

    # Strict GPU OpenImageDenoise (keeps CPU quiet!)
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_use_gpu = True

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # AgX Cinematic Color Management
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.10
    scene.view_settings.gamma = 1.0


def setup_world_dusk(scene):
    """Warm golden-violet European dusk backdrop (Is Camera Ray) + cool twilight indigo ambient."""
    world = bpy.data.worlds.new("European_Dusk_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (650, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-260, 260)

    # Camera backdrop: subtle twilight mauve-slate vertical gradient centered around (0.24, 0.21, 0.30)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-580, 0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-320, 40)
    ramp.color_ramp.elements[0].position = 0.06
    ramp.color_ramp.elements[0].color = (0.34, 0.19, 0.21, 1.0)   # warm golden-rose sunset horizon
    e_mid = ramp.color_ramp.elements.new(0.46)
    e_mid.color = (0.24, 0.21, 0.30, 1.0)                         # exact atmospheric twilight mauve-slate
    ramp.color_ramp.elements[2].position = 0.88
    ramp.color_ramp.elements[2].color = (0.10, 0.11, 0.24, 1.0)   # deep velvet European twilight zenith
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 0.96
    bg_cam.location = (120, 120)
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    # Lighting environment: deeper cool twilight indigo-violet ambient so warm 2700K pools SING!
    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.inputs["Color"].default_value = (0.10, 0.14, 0.30, 1.0)
    bg_env.inputs["Strength"].default_value = 0.40
    bg_env.location = (120, -120)

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (420, 40)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def _add_light(name, ltype, loc, color, energy, col, rot_euler=(0, 0, 0), radius=0.15, size=1.0, spot_deg=55.0):
    ld = bpy.data.lights.new(name=name, type=ltype)
    ld.color = color
    ld.energy = energy
    if ltype == "SUN":
        ld.angle = math.radians(2.8)
    elif ltype == "POINT":
        ld.shadow_soft_size = radius
    elif ltype == "AREA":
        ld.size = size
    elif ltype == "SPOT":
        ld.shadow_soft_size = radius
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = 0.55
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.rotation_euler = rot_euler
    col.objects.link(obj)
    return obj


def _aim_object(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_lighting(parent_col):
    col = bpy.data.collections.new("07_Lighting")
    parent_col.children.link(col)

    # 1. Dramatic Low Amber-Gold Sunset Raking Key Sun (elevation ~13.5 deg, warm golden-orange rake!)
    sun = _add_light("Key_Sunset_Sun", "SUN", (-12.5, -8.2, 3.55), (1.0, 0.56, 0.26), 4.3, col)
    _aim_object(sun, (0.0, 0.0, 0.0))

    # 2. Subtle Cool Twilight Rim Light from Back-Right (+X, +Y) to separate copper spire & brick edges
    rim = _add_light("Rim_Twilight_Cool", "AREA", (10.5, 9.5, 9.8), (0.44, 0.56, 1.0), 150.0, col, size=6.0)
    _aim_object(rim, (1.2, 1.2, 4.5))

    # 3. Practical 2700K Streetlamp Golden Pools (2 Victorian Gas Streetlamps!)
    for idx, (lx, ly) in enumerate([(-1.38, -1.38), (3.78, -1.42)]):
        _add_light(f"GasLamp_Point_{idx+1}", "POINT", (lx, ly, SIDEWALK_Z + 3.22),
                   (1.0, 0.58, 0.20), 210.0, col, radius=0.14)

    # 4. Warm Bakery Interior Practical Lighting (rich amber glow spilling through arched bakery windows!)
    _add_light("Bakery_Int_Main", "POINT", (-0.42, 1.78, SIDEWALK_Z + 2.10), (1.0, 0.60, 0.22), 205.0, col, radius=0.22)
    _add_light("Bakery_Int_Back", "POINT", (0.35, 2.95, SIDEWALK_Z + 2.10), (1.0, 0.60, 0.22), 165.0, col, radius=0.22)
    # Warm glow gently lighting the outdoor bistro terrace under the awning & signboard
    _add_light("Bakery_Terrace_Warm", "AREA", (0.0, -0.35, 2.38), (1.0, 0.64, 0.26), 42.0, col, size=1.8)
    _add_light("Bakery_Sign_Warm", "POINT", (0.0, 0.16, 3.12), (1.0, 0.70, 0.30), 22.0, col, radius=0.18)

    # 5. Heritage Streetcar Interior Warm Lamps & Glowing Forward Headlamp Beam!
    _add_light("Tram_Int_Front", "POINT", (-3.40, -0.35, 2.48), (1.0, 0.62, 0.24), 105.0, col, radius=0.16)
    _add_light("Tram_Int_Rear", "POINT", (-3.40, 1.45, 2.48), (1.0, 0.62, 0.24), 105.0, col, radius=0.16)
    head_spot = _add_light("Tram_Headlamp_Spot", "SPOT", (-3.40, -1.72, 1.16),
                           (1.0, 0.68, 0.28), 290.0, col, radius=0.08, spot_deg=48.0)
    _aim_object(head_spot, (-2.65, -4.15, 0.0))

    # 6. Clocktower Portal Sconces, Open Belfry Bronze Bell Uplight & Clock Surround Warm Kiss
    _add_light("Tower_Portal_Warm", "POINT", (3.00, 0.85, 2.25), (1.0, 0.60, 0.22), 55.0, col, radius=0.16)
    _add_light("Tower_Belfry_BellLight", "POINT", (3.00, 3.00, 9.25), (1.0, 0.62, 0.22), 140.0, col, radius=0.20)
    _add_light("Clock_Front_Kiss", "POINT", (3.00, 0.92, 7.02), (1.0, 0.68, 0.28), 28.0, col, radius=0.35)
    _add_light("Clock_Left_Kiss", "POINT", (0.92, 3.00, 7.02), (1.0, 0.68, 0.28), 28.0, col, radius=0.35)
    _add_light("Clock_Right_Kiss", "POINT", (5.08, 3.00, 7.02), (1.0, 0.68, 0.28), 28.0, col, radius=0.35)
    return col


def create_cameras(parent_col):
    col = bpy.data.collections.new("08_Cameras")
    parent_col.children.link(col)

    specs = {
        # 1. Hero 3/4 Isometric Overview showing complete square base + tall spire + tram + bakery
        "hero": ((-16.2, -16.2, 12.2), (0.35, 0.45, 4.45), 45.0),
        # 2. Close-up 1: Unobstructed Bakery signboard, cafe terrace, forest-green tram & gas lamp
        "close1": ((-5.4, -7.4, 2.38), (-0.82, 0.32, 1.78), 38.0),
        # 3. Close-up 2: Elevated view ABOVE wire plane -> glowing golden 17:40 clock dials + visible hanging bronze bell + copper spire!
        "close2": ((-3.1, -5.6, 7.25), (2.75, 2.75, 8.20), 42.0),
        # 4. Alternate right 3/4 view with generous finial margin showing east tower, Morris kiosk, curved track & cafe
        "alt": ((16.5, -15.5, 11.7), (0.35, 0.45, 4.65), 44.0),
    }
    cams = {}
    for name, (loc, tgt, lens) in specs.items():
        cd = bpy.data.cameras.new(f"Cam_{name}")
        cd.lens = lens
        cd.sensor_width = 36.0
        cd.clip_start = 0.1
        cd.clip_end = 200.0
        co = bpy.data.objects.new(f"Cam_{name}", cd)
        co.location = loc
        _aim_object(co, tgt)
        col.objects.link(co)
        cams[name] = co
    return cams


def parse_cli_args():
    argv = sys.argv
    if "--" in argv:
        extra = argv[argv.index("--") + 1:]
    else:
        extra = []
    mode = "draft"
    views = ["hero", "close1", "close2", "alt"]
    for a in extra:
        if a in ("draft", "final"):
            mode = a
        elif a.startswith("--views="):
            views = a.split("=", 1)[1].split(",")
    return mode, views


def main():
    mode, views = parse_cli_args()
    res = 1920 if mode == "final" else 1024
    samples = 128 if mode == "final" else 48
    prefix = "final" if mode == "final" else "draft"

    clear_scene()
    scene = bpy.context.scene
    root = scene.collection

    mats = create_all_materials()
    build_cobble_base(mats, root)
    build_clocktower(mats, root)
    build_bakery_cafe(mats, root)
    build_heritage_tram(mats, root)
    build_overhead_wires_and_streetlamps(mats, root)
    build_cafe_terrace_and_plaza_props(mats, root)
    setup_world_dusk(scene)
    setup_lighting(root)
    cams = create_cameras(root)
    scene.camera = cams["hero"]

    configure_quiet_optix(scene, res=res, samples=samples)

    # Pack all PIL image textures and save european_clocktower.blend
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[Saved] {BLEND_PATH}")

    for v in views:
        if v not in cams:
            continue
        scene.camera = cams[v]
        out_png = os.path.join(RENDERS_DIR, f"{prefix}_{v}.png")
        scene.render.filepath = out_png
        print(f"[Rendering] {out_png} ({res}x{res}, {samples} samples)...")
        bpy.ops.render.render(write_still=True)
        print(f"[Done] {out_png}")


if __name__ == "__main__":
    main()
