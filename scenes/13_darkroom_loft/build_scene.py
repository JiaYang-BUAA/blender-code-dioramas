import argparse
import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from materials import build_material_library, ensure_collection, link_obj
from loft_shell import build_loft_shell
from darkroom_zone import build_darkroom_zone
from desk_camera_zone import build_desk_camera_zone

RENDER_DIR = os.path.join(SCRIPT_DIR, "renders")
BLEND_PATH = os.path.join(SCRIPT_DIR, "darkroom_loft.blend")
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles_gpu(samples=48, res=1024):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 10.0

    # Enable OPTIX (fallback CUDA) on RTX 5070 Ti
    prefs = bpy.context.preferences.addons['cycles'].preferences
    activated = False
    for backend in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpu_devs = [d for d in prefs.devices if d.type == backend]
            if gpu_devs:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                print(f"[Cycles] Enabled GPU backend: {backend} ({[d.name for d in gpu_devs]})")
                activated = True
                break
        except Exception as exc:
            print(f"[Cycles] Backend {backend} probe note: {exc}")
    if not activated:
        print("[Cycles] Falling back to CPU")
        scene.cycles.device = 'CPU'

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    # AgX Color Management
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.15


def setup_world():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("LoftStudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    mix = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")

    # Non-camera rays: ultra-subtle twilight interior ambient fill so shadows stay dramatic
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.022, 0.028, 0.044, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.35

    # Camera rays: deep rich warm-charcoal studio backdrop so diorama floats cleanly!
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.075, 0.078, 0.098, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0

    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def point_object_at(obj, target):
    direction = Vector(target) - obj.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    obj.rotation_euler = rot_quat.to_euler()


def add_light(name, ltype, loc, target=None, color=(1, 1, 1), energy=100.0, size=0.5, size_y=None, spread=None, spot_size=None, spot_blend=0.4, radius=0.1, col=None):
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.color = color
    ldata.energy = energy
    if ltype == 'AREA':
        if size_y is not None:
            ldata.shape = 'RECTANGLE'
            ldata.size = size
            ldata.size_y = size_y
        else:
            ldata.shape = 'SQUARE'
            ldata.size = size
        if spread is not None:
            ldata.spread = math.radians(spread)
    elif ltype == 'POINT':
        ldata.shadow_soft_size = radius
    elif ltype == 'SPOT':
        ldata.shadow_soft_size = radius
        if spot_size is not None:
            ldata.spot_size = math.radians(spot_size)
        ldata.spot_blend = spot_blend
    obj = bpy.data.objects.new(name, ldata)
    obj.location = loc
    if target is not None:
        point_object_at(obj, target)
    link_obj(obj, col)
    return obj


def build_tricolor_lighting(loft_info, darkroom_info, desk_info):
    col = ensure_collection("04_TriColor_Lighting")

    # ============================================================
    # 1. ZONE A: RUBY-CRIMSON DARKROOM LIGHTING
    # ============================================================
    # Hero hanging safelight point glow (rich saturated crimson-ruby!)
    add_light(
        "Light_Darkroom_SafelightPoint",
        'POINT',
        loc=(-2.20, 1.55, 2.50),
        color=(1.0, 0.030, 0.020),
        energy=165.0,
        radius=0.14,
        col=col,
    )
    # Focused crimson downwash illuminating the wet sink trays, enlarger, & hanging B&W prints
    add_light(
        "Light_Darkroom_CrimsonWash",
        'AREA',
        loc=(-2.08, 1.68, 2.75),
        target=(-2.78, 1.88, 0.65),
        color=(1.0, 0.040, 0.025),
        energy=260.0,
        size=1.20,
        size_y=1.60,
        spread=82.0,
        col=col,
    )
    # Wall safelight grazing the amber chemical bottles, GraLab timer & enlarger bellows
    add_light(
        "Light_Darkroom_WallSafe",
        'AREA',
        loc=(-2.22, 3.55, 2.04),
        target=(-2.22, 3.35, 0.90),
        color=(1.0, 0.065, 0.035),
        energy=60.0,
        size=0.45,
        size_y=0.22,
        spread=100.0,
        col=col,
    )
    # Gentle low crimson bounce fill inside darkroom so hanging prints & film negative strips pop!
    add_light(
        "Light_Darkroom_PrintRim",
        'AREA',
        loc=(-1.65, -0.25, 1.55),
        target=(-2.35, 2.25, 1.65),
        color=(1.0, 0.08, 0.05),
        energy=32.0,
        size=0.90,
        size_y=0.60,
        spread=95.0,
        col=col,
    )
    # Subtle warm enlarger projection pool directly over the print easel paper
    add_light(
        "Light_Darkroom_EnlargerBeam",
        'SPOT',
        loc=(-2.22, 3.38, 1.32),
        target=(-2.22, 3.40, 0.94),
        color=(1.0, 0.42, 0.22),
        energy=18.0,
        radius=0.025,
        spot_size=46.0,
        spot_blend=0.35,
        col=col,
    )

    # ============================================================
    # 2. ZONE B: COZY GOLDEN-AMBER DESK & CAMERA STUDIO LIGHTING
    # ============================================================
    # Warm brass architect desk lamp casting golden-amber pool onto walnut corner & turntable
    add_light(
        "Light_Desk_BrassLamp",
        'SPOT',
        loc=desk_info["lamp_bulb_pos"],
        target=(2.35, 2.75, 0.76),
        color=(1.0, 0.62, 0.22),
        energy=185.0,
        radius=0.055,
        spot_size=92.0,
        spot_blend=0.55,
        col=col,
    )
    # Monitor Light Bar focused subtle warm-neutral glow straight onto custom mechanical keyboard!
    add_light(
        "Light_Desk_MonitorLightBar",
        'AREA',
        loc=desk_info["lightbar_pos"],
        target=(3.24, 0.92, 0.76),
        color=(1.0, 0.78, 0.50),
        energy=15.0,
        size=0.44,
        size_y=0.05,
        spread=62.0,
        col=col,
    )
    # Under-shelf warm amber LED strips grazing cameras, telephoto lens, & exposed brick!
    add_light(
        "Light_Shelf_WarmLED1",
        'AREA',
        loc=(3.68, 1.15, 1.85),
        target=(3.68, 1.15, 0.80),
        color=(1.0, 0.64, 0.26),
        energy=36.0,
        size=0.14,
        size_y=2.60,
        spread=92.0,
        col=col,
    )
    add_light(
        "Light_Shelf_WarmLED2",
        'AREA',
        loc=(3.68, 1.15, 2.41),
        target=(3.68, 1.15, 1.88),
        color=(1.0, 0.64, 0.26),
        energy=18.0,
        size=0.14,
        size_y=2.60,
        spread=92.0,
        col=col,
    )
    # Gentle warm accent grazing the vinyl turntable, propped colorful album sleeves & return-desk rangefinder
    add_light(
        "Light_Turntable_WarmAccent",
        'SPOT',
        loc=(1.75, 2.65, 2.15),
        target=(1.68, 3.48, 0.85),
        color=(1.0, 0.68, 0.32),
        energy=55.0,
        radius=0.10,
        spot_size=72.0,
        spot_blend=0.65,
        col=col,
    )
    # Focused golden-amber overhead studio key strictly bathing the walnut desk, brick wall & camera corner!
    add_light(
        "Light_ZoneB_WarmEdisonKey",
        'AREA',
        loc=(2.85, 0.85, 4.10),
        target=(3.20, 0.55, 1.15),
        color=(1.0, 0.58, 0.22),
        energy=145.0,
        size=1.40,
        size_y=2.20,
        spread=72.0,
        col=col,
    )
    # Subtle warm grazing accent on the leaning teal road bicycle & right brick wall end
    add_light(
        "Light_RoadBike_WarmAccent",
        'SPOT',
        loc=(2.35, -2.55, 2.55),
        target=(3.55, -2.85, 0.45),
        color=(1.0, 0.68, 0.34),
        energy=75.0,
        radius=0.12,
        spot_size=54.0,
        spot_blend=0.65,
        col=col,
    )
    # Warm Edison practical point accents along rafter bulbs (gentle local glow on rafters & gable brick!)
    for idx, bpos in enumerate(loft_info["bulb_locs"][::3]):
        add_light(
            f"Light_EdisonBulb_{idx}",
            'POINT',
            loc=(bpos.x, bpos.y, bpos.z - 0.14),
            color=(1.0, 0.60, 0.22),
            energy=28.0,
            radius=0.06,
            col=col,
        )
    # Subtle cool-white interior LED inside the camera dry cabinet so stored lenses pop through glass without clipping!
    add_light(
        "Light_DryCabinet_Interior",
        'POINT',
        loc=desk_info["drycab_center"],
        color=(0.82, 0.93, 1.0),
        energy=3.2,
        radius=0.12,
        col=col,
    )

    # ============================================================
    # 3. SKYLIGHT: CRISP COOL TWILIGHT SAPPHIRE MOONLIGHT BEAM!
    # ============================================================
    # High-power narrow directional sapphire twilight moonbeam streaming diagonally THROUGH the skylight
    # window mullions, projecting unmistakable cool sapphire skylight panes onto the rug, chair & floorboards!
    add_light(
        "Light_Skylight_Moonbeam",
        'SPOT',
        loc=(1.88, 3.88, 5.65),
        target=(1.05, -0.85, 0.05),
        color=(0.24, 0.56, 1.0),
        energy=3600.0,
        radius=0.045,
        spot_size=36.0,
        spot_blend=0.16,
        col=col,
    )
    # Soft sapphire sky bounce bathing the skylight timber well & trailing pothos vines!
    add_light(
        "Light_Skylight_SkyFill",
        'AREA',
        loc=(1.78, 2.85, 4.18),
        target=(1.45, 0.25, 0.30),
        color=(0.30, 0.60, 1.0),
        energy=165.0,
        size=2.05,
        size_y=1.40,
        spread=76.0,
        col=col,
    )

    # ============================================================
    # 4. ULTRA-SUBTLE ARCHITECTURAL CUTAWAY RIM FILL
    # ============================================================
    # Low-energy cool-indigo fill defining the dark plinth chamfer & cutaway silhouette without diluting tri-color split!
    add_light(
        "Light_Studio_FrontRim",
        'AREA',
        loc=(-6.5, -7.8, 5.8),
        target=(0.4, -1.5, 0.5),
        color=(0.55, 0.72, 1.0),
        energy=68.0,
        size=4.5,
        size_y=3.5,
        spread=105.0,
        col=col,
    )


def create_cameras():
    col = ensure_collection("05_Cameras")
    cams = {}

    def add_cam(name, loc, target, cam_type='PERSP', lens=45.0, ortho_scale=12.0, shift_y=0.0):
        cdata = bpy.data.cameras.new(name)
        cdata.type = cam_type
        if cam_type == 'ORTHO':
            cdata.ortho_scale = ortho_scale
        else:
            cdata.lens = lens
        cdata.shift_y = shift_y
        cdata.clip_start = 0.05
        cdata.clip_end = 150.0
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = loc
        point_object_at(cobj, target)
        link_obj(cobj, col)
        cams[name] = cobj
        return cobj

    # 1. Hero Isometric Orthographic Cutaway View: (-18, -18, 14.5) looking at (0, 0, 1.90)
    add_cam("hero", loc=(-18.0, -18.0, 14.5), target=(0.0, 0.0, 1.90), cam_type='ORTHO', ortho_scale=12.0)

    # 2. Close1: Walnut Desk Setup / Custom Mechanical Keyboard / Dual Monitors / Headphones / Floating Camera Shelves!
    add_cam("close1", loc=(0.55, -0.78, 2.02), target=(3.32, 0.96, 1.24), cam_type='PERSP', lens=35.0)

    # 3. Close2: Crimson Analog Darkroom Enlarger / Wet Sink Trays / Hanging Prints & Film Strips!
    add_cam("close2", loc=(-0.92, -0.78, 2.02), target=(-2.62, 2.05, 1.26), cam_type='PERSP', lens=30.5)

    # 4. Alt: Dramatic Perspective Showcase Angle highlighting Slanted Skylight Moonbeam, Split Crimson/Amber Mood, & Road Bike!
    add_cam("alt", loc=(-5.6, -8.1, 5.05), target=(0.48, 0.62, 1.68), cam_type='PERSP', lens=34.0)

    return cams


def render_views(cams, prefix, views_to_render):
    scene = bpy.context.scene
    for vname in views_to_render:
        if vname not in cams:
            continue
        scene.camera = cams[vname]
        out_path = os.path.join(RENDER_DIR, f"{prefix}_{vname}.png")
        scene.render.filepath = out_path
        print(f"[Render] Rendering {vname} -> {out_path} ...")
        bpy.ops.render.render(write_still=True)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["draft", "final", "build_only"], default="draft")
    parser.add_argument("--views", nargs="+", default=["hero", "close1", "close2", "alt"])
    return parser.parse_args(argv)


def main():
    args = parse_args()
    clear_scene()

    M = build_material_library()
    loft_info = build_loft_shell(M)
    darkroom_info = build_darkroom_zone(M)
    desk_info = build_desk_camera_zone(M)
    setup_world()
    build_tricolor_lighting(loft_info, darkroom_info, desk_info)
    cams = create_cameras()
    bpy.context.scene.camera = cams["hero"]

    if args.mode == "draft":
        configure_cycles_gpu(samples=48, res=1024)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        render_views(cams, "draft", args.views)
    elif args.mode == "final":
        configure_cycles_gpu(samples=128, res=1920)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        render_views(cams, "final", args.views)
    else:
        configure_cycles_gpu(samples=48, res=1024)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    print("[Done] Diorama #5 build & render complete.")


if __name__ == "__main__":
    main()
