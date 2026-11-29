"""Master builder for Diorama #6: Sakura Railway Crossing & Retro Tram (Quiet CPU-capped OPTIX Cycles + GPU OIDN)."""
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
from env_railway import ensure_collection, build_environment_and_railway, TRACK_Y
from tram_and_station import build_tram_and_station
from crossing_and_props import build_crossing_and_props
from sakura_trees import build_sakura_trees_and_flora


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
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass
    # Keep Blender CPU threads firmly capped so PC stays quiet!
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2

    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 10

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            found = False
            for d in prefs.devices:
                if d.type == backend:
                    d.use = True
                    found = True
                else:
                    d.use = False
            if found:
                print(f"[Cycles] Using {backend} GPU + GPU OIDN")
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
    scene.view_settings.exposure = 0.02


def setup_lighting_and_world():
    col = ensure_collection("05_Lights_And_Cameras")
    scene = bpy.context.scene

    # World: Crisp airy Makoto Shinkai spring powder-blue backdrop for Camera rays,
    # physical warm-afternoon sky ambient fill for lighting rays!
    world = bpy.data.worlds.new("Sakura_Spring_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (600, 0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-200, 260)

    # Clean pastel spring sky-blue studio backdrop (#C8D7E4 under AgX)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.56, 0.65, 0.74, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_cam.location = (80, 140)

    bg_light = nt.nodes.new("ShaderNodeBackground")
    bg_light.location = (80, -100)
    bg_light.inputs["Strength"].default_value = 0.78
    try:
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.location = (-240, -120)
        sky_types = [e.identifier for e in sky.bl_rna.properties["sky_type"].enum_items]
        if "NISHITA" in sky_types:
            sky.sky_type = "NISHITA"
            sky.sun_disc = False
            sky.sun_elevation = math.radians(30)
            sky.sun_rotation = math.radians(124)
            sky.air_density = 1.1
            sky.dust_density = 0.9
            nt.links.new(sky.outputs["Color"], bg_light.inputs["Color"])
            bg_light.inputs["Strength"].default_value = 0.34
        else:
            bg_light.inputs["Color"].default_value = (0.64, 0.80, 0.98, 1.0)
    except Exception:
        bg_light.inputs["Color"].default_value = (0.64, 0.80, 0.98, 1.0)

    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    mix_bg.location = (360, 40)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_bg.inputs["Fac"])
    nt.links.new(bg_light.outputs["Background"], mix_bg.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

    # 1. Crisp Late-Afternoon Spring Sun casting delicate sakura shadows onto road & tram
    sun_d = bpy.data.lights.new("Sun_SpringKey", type="SUN")
    sun_d.energy = 5.0
    sun_d.color = (1.0, 0.88, 0.72)
    sun_d.angle = math.radians(1.4)
    sun_o = bpy.data.objects.new("Sun_SpringKey", sun_d)
    sun_o.rotation_euler = (math.radians(54), math.radians(10), math.radians(-118))
    col.objects.link(sun_o)

    # 2. Gentle Cool Cerulean Sky Rim/Fill from right-front so shadows stay clean spring blue
    fill_d = bpy.data.lights.new("Area_SkyFill", type="AREA")
    fill_d.energy = 95.0
    fill_d.color = (0.68, 0.84, 1.0)
    fill_d.size = 13.0
    fill_o = bpy.data.objects.new("Area_SkyFill", fill_d)
    fill_o.location = (10.5, -14.0, 8.5)
    fill_o.rotation_euler = (Vector((0.2, 0.5, 2.4)) - fill_o.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(fill_o)

    # 3. Practical Accents (Warm tram interior, station lamps, glowing red crossing warning lights, vending glow!)
    practicals = [
        ("Light_Tram_IntL",     (0.70, TRACK_Y, 2.65), 125.0, (1.0, 0.80, 0.44), 0.35),
        ("Light_Tram_IntR",     (3.10, TRACK_Y, 2.65), 125.0, (1.0, 0.80, 0.44), 0.35),
        ("Light_Tram_Head",     (-1.40, TRACK_Y, 3.22), 62.0, (1.0, 0.90, 0.64), 0.22),
        ("Light_Station_L",     (2.55, 4.15, 3.15),    115.0, (1.0, 0.78, 0.42), 0.35),
        ("Light_Station_R",     (4.35, 4.15, 3.15),    115.0, (1.0, 0.78, 0.42), 0.35),
        ("Light_Cross_RedFL",   (-3.72, -0.45, 2.12),   42.0, (1.0, 0.12, 0.08), 0.16),
        ("Light_Cross_RedBR",   (1.28, 3.25, 2.12),     35.0, (1.0, 0.12, 0.08), 0.16),
        ("Light_Vending_Glow",  (1.42, -2.65, 1.15),    34.0, (0.98, 0.90, 0.96), 0.25),
    ]
    for lname, lloc, en, lcol, rad in practicals:
        ld = bpy.data.lights.new(lname, type="POINT")
        ld.energy = en
        ld.color = lcol
        ld.shadow_soft_size = rad
        lo = bpy.data.objects.new(lname, ld)
        lo.location = lloc
        col.objects.link(lo)

    return col


def _add_cam(name, loc, target, ortho_scale=None, lens=55.0, col=None):
    cd = bpy.data.cameras.new(name)
    if ortho_scale is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale
    else:
        cd.type = "PERSP"
        cd.lens = lens
    cd.clip_start = 0.1
    cd.clip_end = 200.0
    co = bpy.data.objects.new(name, cd)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(co)
    return co


def setup_cameras(col):
    cams = {}
    cams["hero"] = _add_cam("Cam_Hero_Iso", (-22.5, -22.5, 16.5), (0.05, 0.15, 2.75), ortho_scale=18.8, col=col)
    cams["close1"] = _add_cam("Cam_Close_TramCrossing", (-11.5, -13.5, 4.8), (-0.40, 0.45, 1.85), lens=54.0, col=col)
    cams["close2"] = _add_cam("Cam_Close_StationSakura", (-6.2, -9.8, 5.8), (3.15, 3.65, 2.35), lens=50.0, col=col)
    cams["alt"] = _add_cam("Cam_Alt_Right", (16.5, -23.5, 16.2), (0.35, 0.45, 2.65), ortho_scale=18.6, col=col)
    bpy.context.scene.camera = cams["hero"]
    return cams


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--res", type=int, default=1024)
    p.add_argument("--views", type=str, default="hero,close1,close2,alt")
    p.add_argument("--tag", type=str, default="draft1")
    return p.parse_args(argv)


def main():
    args = parse_args()
    reset_scene()
    mats = build_material_library()
    _, wire_curves = build_environment_and_railway(mats)
    build_tram_and_station(mats)
    build_crossing_and_props(mats, wire_curves=wire_curves)
    build_sakura_trees_and_flora(mats)
    lc = setup_lighting_and_world()
    cams = setup_cameras(lc)

    configure_render(samples=args.samples, res=args.res)
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print("Pack warning:", e)

    blend_path = os.path.join(SCRIPT_DIR, "sakura_crossing.blend")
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
        print(f"[Rendering] {v} -> {out_path} ({args.res}x{args.res}, {args.samples} spp)")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
