"""Master scene builder & renderer for Diorama #17:
Organic Spiral-Cutaway Giant Tree Trunk Diorama ("百年巨树树干里的三层森林面包房").

Usage:
  blender -b -t 2 --factory-startup --python build_scene.py -- --mode draft
  blender -b -t 2 --factory-startup --python build_scene.py -- --mode final
"""
import os
import sys
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from materials import build_all_materials
from giant_tree_shell import (
    Z_FLOOR1,
    Z_FLOOR2,
    Z_FLOOR3,
    BALCONY_CENTER,
    MAILBOX_PLATFORM,
    build_mossy_earth_mound,
    build_buttress_roots,
    build_giant_trunk_shell,
    build_crown_and_support_boughs,
    build_canopy_leaf_clusters,
    build_woodland_ground_flora,
)
from bakery_and_interiors import (
    build_hobbit_door_and_signboard,
    build_floor1_bakery,
    build_spiral_wooden_staircase,
    build_floor2_tea_lounge,
    build_floor3_attic_loft,
)
from balcony_bridge_props import (
    build_floor2_cantilevered_balcony,
    build_pulley_flour_basket,
    build_suspended_rope_bridge,
    build_forest_owl_mailbox,
    build_chimney_and_smoke,
    build_bunting_lanterns_and_fireflies,
)

BLEND_OUT = os.path.join(SCRIPT_DIR, "spiral_tree_bakery.blend")
RENDER_DIR = os.path.join(SCRIPT_DIR, "renders")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles_gpu(scene, res=1024, samples=48):
    """Configure Cycles strictly on GPU (OPTIX with CUDA fallback, CPU disabled) + quiet 2-thread limit."""
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'

    prefs = bpy.context.preferences.addons['cycles'].preferences
    activated_backend = None
    for backend in ('OPTIX', 'CUDA'):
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
                activated_backend = backend
                break
        except Exception:
            continue
    print(f"[Cycles GPU] Backend: {activated_backend}")
    for d in prefs.devices:
        print(f"   Device: {d.name} ({d.type}) use={d.use}")

    # Mandatory quiet CPU thread caps
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2

    # Resolution & sampling
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 8.0

    # Mandatory GPU OpenImageDenoise
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_use_gpu = True

    # AgX Color Management
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.15


def setup_woodland_twilight_world(scene):
    """Velvety Deep Woodland Sage-Teal Twilight studio backdrop (Is Camera Ray radial gradient)
    paired with soft balanced twilight sky fill for non-camera rays.
    """
    world = bpy.data.worlds.new("Woodland_Twilight_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (700, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (180, 260)

    # Camera-visible velvety radial sage-teal twilight gradient
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-560, -120)
    # Use Window coords centered at (0.5, 0.5) for crisp radial studio vignette!
    vec_sub = nt.nodes.new("ShaderNodeVectorMath")
    vec_sub.operation = 'SUBTRACT'
    vec_sub.inputs[1].default_value = (0.5, 0.52, 0.0)
    vec_sub.location = (-360, -120)
    nt.links.new(tc.outputs["Window"], vec_sub.inputs[0])

    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = 'LENGTH'
    vec_len.location = (-160, -120)
    nt.links.new(vec_sub.outputs["Vector"], vec_len.inputs[0])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (40, -120)
    # Soft misty sage-teal center -> deep velvety pine-teal outer edges
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = (0.068, 0.165, 0.175, 1.0)
    el_mid = ramp.color_ramp.elements.new(0.45)
    el_mid.color = (0.030, 0.088, 0.102, 1.0)
    ramp.color_ramp.elements[2].position = 0.85
    ramp.color_ramp.elements[2].color = (0.012, 0.036, 0.048, 1.0)
    nt.links.new(vec_len.outputs["Value"], ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (320, -120)
    bg_cam.inputs["Strength"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    # Soft twilight ambient lighting for GI/reflections (cool woodland blue-sage so warm bakery pops!)
    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.location = (320, 120)
    bg_env.inputs["Color"].default_value = (0.26, 0.42, 0.48, 1.0)
    bg_env.inputs["Strength"].default_value = 0.55

    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    mix_bg.location = (520, 0)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_bg.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix_bg.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])


def _add_light(name, ltype, loc, energy, color, size=0.5, rot=None, look_at=None, hide_ray_boxes=True):
    ld = bpy.data.lights.new(name=name + "_Data", type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'SUN':
        ld.angle = math.radians(2.8)
    elif ltype == 'AREA':
        ld.size = size
    elif ltype == 'POINT':
        ld.shadow_soft_size = size
    obj = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    if look_at is not None:
        direction = Vector(look_at) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    elif rot is not None:
        obj.rotation_euler = rot
    if hide_ray_boxes and ltype in ('AREA', 'POINT'):
        obj.visible_camera = False
        obj.visible_transmission = False
        obj.visible_glossy = False
    return obj


def setup_lighting():
    """Late-afternoon golden sun raking from upper-left + intensely cozy 2400K oven firelight
    + warm golden interior lamps + gentle rim light to sculpt the gnarled tree silhouette.
    """
    # 1. Warm late-afternoon golden SUN raking from upper-left (-X, -Y, +Z)
    _add_light(
        "Sun_LateAfternoon_Gold", 'SUN',
        loc=(-12.0, -9.0, 14.0), energy=3.8, color=(1.0, 0.84, 0.62),
        look_at=(0.5, 0.0, 4.5), hide_ray_boxes=False
    )

    # 2. Cool-sage twilight rim/back-right fill light to separate oak canopy & right bridge cleanly
    _add_light(
        "Rim_Twilight_Right", 'AREA',
        loc=(10.5, 5.5, 9.5), energy=520.0, color=(0.55, 0.84, 0.96),
        size=4.5, look_at=(1.2, -0.5, 5.0), hide_ray_boxes=True
    )

    # 3. Gentle front-left fill to keep mossy roots, Hobbit door & signboard beautifully readable
    _add_light(
        "Fill_Front_Soft", 'AREA',
        loc=(-7.5, -10.5, 5.2), energy=260.0, color=(0.94, 0.88, 0.80),
        size=4.0, look_at=(-0.4, -0.5, 3.2), hide_ray_boxes=True
    )

    # 4. FLOOR 1: Intensely cozy 2400K Brick-Oven Hearth Firelight + Bakery Pendant Warmth!
    _add_light(
        "Light_Oven_Firebox", 'POINT',
        loc=(-0.55, 0.56, Z_FLOOR1 + 1.24), energy=340.0, color=(1.0, 0.44, 0.12),
        size=0.22, hide_ray_boxes=True
    )
    _add_light(
        "Light_Floor1_WarmFill", 'AREA',
        loc=(0.22, -0.25, Z_FLOOR2 - 0.32), energy=150.0, color=(1.0, 0.74, 0.38),
        size=1.35, look_at=(0.0, 0.15, Z_FLOOR1 + 0.6), hide_ray_boxes=True
    )
    # Subtle accent right on signboard & Hobbit door step
    _add_light(
        "Light_Signboard_Accent", 'POINT',
        loc=(-2.55, -2.55, 3.05), energy=55.0, color=(1.0, 0.82, 0.52),
        size=0.45, hide_ray_boxes=True
    )

    # 5. FLOOR 2: Cozy Tea Lounge Warm Interior + Cantilevered Balcony Glow
    _add_light(
        "Light_Floor2_TeaLounge", 'AREA',
        loc=(0.15, -0.10, Z_FLOOR3 - 0.30), energy=165.0, color=(1.0, 0.76, 0.42),
        size=1.40, look_at=(0.1, 0.2, Z_FLOOR2 + 0.5), hide_ray_boxes=True
    )
    _add_light(
        "Light_Balcony_WarmGlow", 'POINT',
        loc=(BALCONY_CENTER.x + 0.1, BALCONY_CENTER.y - 0.2, Z_FLOOR2 + 1.55),
        energy=110.0, color=(1.0, 0.78, 0.46), size=0.45, hide_ray_boxes=True
    )

    # 6. FLOOR 3: Intimate Attic Table Lamp Warmth + Skylight Soft Cool-Gold Accent
    _add_light(
        "Light_Floor3_AtticLamp", 'POINT',
        loc=(-0.22, 0.52, Z_FLOOR3 + 0.92), energy=125.0, color=(1.0, 0.72, 0.34),
        size=0.22, hide_ray_boxes=True
    )
    _add_light(
        "Light_Floor3_AtticFill", 'AREA',
        loc=(0.25, -0.35, 7.62), energy=95.0, color=(1.0, 0.80, 0.50),
        size=1.10, look_at=(0.20, 0.35, Z_FLOOR3 + 0.45), hide_ray_boxes=True
    )

    # 7. Hanging Fairy Lanterns & Hobbit Door / Mailbox Warm Accents
    for idx_l, lp in enumerate([
        (-3.45, -1.35, 6.82),
        (3.55,  -1.95, 6.78),
        (6.56,  -1.22, 4.53),
    ]):
        _add_light(
            f"Light_FairyLantern_{idx_l+1}", 'POINT',
            loc=lp, energy=72.0, color=(1.0, 0.68, 0.26), size=0.18, hide_ray_boxes=True
        )
    # Soft warm doorstep welcome glow highlighting the Hobbit arched door & baguette crate
    _add_light(
        "Light_HobbitDoor_Welcome", 'POINT',
        loc=(-2.95, -2.15, 1.35), energy=52.0, color=(1.0, 0.78, 0.44),
        size=0.35, hide_ray_boxes=True
    )


def _create_camera(name, loc, target, lens=44.0):
    cam_d = bpy.data.cameras.new(name + "_Data")
    cam_d.lens = lens
    cam_d.clip_start = 0.1
    cam_d.clip_end = 200.0
    cam_obj = bpy.data.objects.new(name, cam_d)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return cam_obj


def setup_cameras():
    """Set up the 4 required storytelling cameras with clean generous margins:
    - hero: full monumental organic tree silhouette (roots -> 3 spiral floors -> balcony/bridge -> canopy & chimney smoke)
    - close1: intimate Floor 1 Brick-Oven Bakery + signboard + spiral stairs + unobstructed Hobbit root doorway & crate
    - close2: storybook Floor 2 & 3 — cantilevered tea balcony, pulley basket, bridge, FULL red owl mailbox, attic & chimney
    - alt: dramatic right-3/4 elevated view showcasing exterior furrowed bark, balcony branches, bridge & full canopy
    """
    cams = {}
    cams["hero"] = _create_camera(
        "hero",
        loc=(-4.2, -23.8, 6.3),
        target=(0.55, 0.0, 5.95),
        lens=42.0
    )
    cams["close1"] = _create_camera(
        "close1",
        loc=(-3.45, -8.35, 2.25),
        target=(-0.75, -0.35, 1.58),
        lens=41.0
    )
    cams["close2"] = _create_camera(
        "close2",
        loc=(1.45, -13.6, 5.85),
        target=(1.82, -0.25, 5.45),
        lens=40.0
    )
    cams["alt"] = _create_camera(
        "alt",
        loc=(15.2, -17.2, 9.2),
        target=(0.95, -0.20, 5.80),
        lens=41.0
    )
    bpy.context.scene.camera = cams["hero"]
    return cams


def parse_args():
    mode = "draft"
    if "--" in sys.argv:
        argv = sys.argv[sys.argv.index("--") + 1:]
        for i, a in enumerate(argv):
            if a == "--mode" and i + 1 < len(argv):
                mode = argv[i + 1]
    return mode


def main():
    mode = parse_args()
    if mode == "final":
        res, samples, prefix = 1920, 128, "final"
    else:
        res, samples, prefix = 1024, 48, "draft"

    print(f"=== Building Diorama #17 (mode={mode}, {res}x{res}, {samples} samples) ===")
    clear_scene()
    scene = bpy.context.scene
    configure_cycles_gpu(scene, res=res, samples=samples)
    setup_woodland_twilight_world(scene)

    # Materials
    M = build_all_materials()

    # 1. Giant Organic Tree Shell, Mossy Earth Knoll, Buttress Roots, Boughs & Botanical Canopy
    build_mossy_earth_mound(M)
    build_buttress_roots(M)
    build_giant_trunk_shell(M)
    _, canopy_anchors, mailbox_anchors = build_crown_and_support_boughs(M)
    build_canopy_leaf_clusters(M, canopy_anchors, mailbox_anchors)
    build_woodland_ground_flora(M)

    # 2. Hobbit Doorway, Signboard, 3 Spiral Interior Floors & Winding Spiral Staircase
    build_hobbit_door_and_signboard(M)
    build_floor1_bakery(M)
    build_spiral_wooden_staircase(M)
    build_floor2_tea_lounge(M)
    build_floor3_attic_loft(M)

    # 3. Cantilevered Balcony, Pulley Hoist, Suspension Bridge, Owl Mailbox, Chimney/Smoke, Bunting & Fireflies
    build_floor2_cantilevered_balcony(M)
    build_pulley_flour_basket(M)
    build_suspended_rope_bridge(M)
    build_forest_owl_mailbox(M)
    build_chimney_and_smoke(M)
    build_bunting_lanterns_and_fireflies(M)

    # Lighting & Cameras
    setup_lighting()
    cams = setup_cameras()

    # Pack all PIL textures and save .blend
    bpy.ops.file.pack_all()
    os.makedirs(RENDER_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"Saved packed blend: {BLEND_OUT}")

    # Verify animation-ready named objects exist
    required_objs = [
        "Bakery_Chimney_Smoke",
        "Forest_Fireflies",
        "Canopy_Leaf_Clusters",
        "Hanging_Bunting_And_Lanterns",
        "Suspended_Rope_Bridge",
        "Pulley_Flour_Basket",
    ]
    for rname in required_objs:
        assert rname in bpy.data.objects, f"Missing required object: {rname}"
    print("Verified all 6 animation-ready named objects present!")

    # Render all 4 camera views
    for cname in ("hero", "close1", "close2", "alt"):
        scene.camera = cams[cname]
        out_png = os.path.join(RENDER_DIR, f"{prefix}_{cname}.png")
        scene.render.filepath = out_png
        print(f"Rendering {cname} -> {out_png} ...")
        bpy.ops.render.render(write_still=True)
        print(f"Done: {out_png}")


if __name__ == "__main__":
    main()
