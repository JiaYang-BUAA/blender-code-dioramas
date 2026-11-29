"""Animate and render native 3:4 vertical (1080x1440, 30fps) Live Photo sequences
for the 6 Season-3 structural innovation Blender 5.2 dioramas (#12-#17).

Strict Quiet Mode:
- Cycles OPTIX GPU + GPU OpenImageDenoise (denoising_use_gpu = True)
- Fixed Blender CPU threads = 3 (paired with PowerShell BelowNormal + 4-core affinity 0x0F)
- Brief 0.10s per-frame breather in full mode to keep fan acoustics calm.
"""
import os
import sys
import math
import time
import random
import argparse
from collections import deque
import bpy
import bmesh
from mathutils import Vector, Matrix

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND_MAP = {
    "12_book":     os.path.join(_REPO_ROOT, "scenes", "01_popup_book", "popup_book_library.blend"),
    "13_suitcase": os.path.join(_REPO_ROOT, "scenes", "02_suitcase_amalfi", "suitcase_amalfi.blend"),
    "14_metro":    os.path.join(_REPO_ROOT, "scenes", "03_vertical_metro", "vertical_metro_city.blend"),
    "15_iceberg":  os.path.join(_REPO_ROOT, "scenes", "04_iceberg_aurora", "iceberg_aurora.blend"),
    "16_viaduct":  os.path.join(_REPO_ROOT, "scenes", "05_cloud_viaduct", "cloud_viaduct_train.blend"),
    "17_tree":     os.path.join(_REPO_ROOT, "scenes", "06_tree_bakery", "spiral_tree_bakery.blend"),
}


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def configure_optix_vertical(res_x=1080, res_y=1440, samples=36, persistent=True):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.022
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass

    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.use_persistent_data = persistent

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
                print(f"[Cycles] Active GPU backend: {backend} + GPU OIDN (threads=3, {res_x}x{res_y})")
                break
        except Exception:
            continue

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"


def aim_camera(cam, loc, target):
    cam.location = Vector(loc)
    direction = (Vector(target) - Vector(loc)).normalized()
    if cam.rotation_mode == "QUATERNION":
        cam.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    else:
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def derive_camera_target(cam, approx_center):
    """Project approx_center onto the camera's exact initial -Z optical ray so mid-clip matches hero aim."""
    loc = cam.location.copy()
    fwd = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    dist = max(4.0, (Vector(approx_center) - loc).dot(fwd))
    return loc + fwd * dist


def make_vertical_orbit_updater(cam, approx_center, deg_span=5.5, dz_span=-0.28, zoom_ratio=0.965, r_start_mult=1.02):
    """Smooth ease-in-out parallax orbit preserving FULL horizontal FOV on 3:4 vertical canvas."""
    cam.data.sensor_fit = "HORIZONTAL"
    tgt = derive_camera_target(cam, approx_center)
    base_off = cam.location.copy() - tgt
    base_r = math.hypot(base_off.x, base_off.y) * r_start_mult
    base_ang = math.atan2(base_off.y, base_off.x)
    base_z = base_off.z * r_start_mult

    def update(u):
        s = smoothstep(u)
        ang = base_ang + math.radians(-deg_span + 2.0 * deg_span * s)
        z = base_z + dz_span * math.sin(s * math.pi)
        r = base_r * (1.0 - (1.0 - zoom_ratio) * s)
        loc = Vector((tgt.x + r * math.cos(ang), tgt.y + r * math.sin(ang), tgt.z + z))
        aim_camera(cam, loc, tgt)

    return update


def get_mesh_islands(mesh):
    """Return list of vertex-index lists for connected mesh islands."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    visited = [False] * len(bm.verts)
    islands = []
    for v in bm.verts:
        if visited[v.index]:
            continue
        q = deque([v])
        visited[v.index] = True
        comp = []
        while q:
            cur = q.popleft()
            comp.append(cur.index)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if not visited[nb.index]:
                    visited[nb.index] = True
                    q.append(nb)
        islands.append(comp)
    bm.free()
    return islands


def cluster_islands_by_proximity(base_co, islands, merge_dist=0.26):
    """Merge multi-shell components (e.g., firefly core + outer halo) whose centroids are within merge_dist."""
    cents = []
    for comp in islands:
        c = Vector((0.0, 0.0, 0.0))
        for vi in comp:
            c.x += base_co[3 * vi]
            c.y += base_co[3 * vi + 1]
            c.z += base_co[3 * vi + 2]
        cents.append(c / max(1, len(comp)))

    used = [False] * len(islands)
    groups = []
    d2 = merge_dist * merge_dist
    for i in range(len(islands)):
        if used[i]:
            continue
        used[i] = True
        merged = list(islands[i])
        ci = cents[i]
        for j in range(i + 1, len(islands)):
            if not used[j] and (cents[j] - ci).length_squared <= d2:
                used[j] = True
                merged.extend(islands[j])
        groups.append((merged, ci))
    return groups


def parent_group_to_pivot(objs, pivot_loc, name, col):
    pivot = bpy.data.objects.new(name, None)
    pivot.location = Vector(pivot_loc)
    col.objects.link(pivot)
    bpy.context.view_layer.update()
    inv = pivot.matrix_world.inverted()
    for ob in objs:
        if ob is None or ob == pivot:
            continue
        ob.parent = pivot
        ob.matrix_parent_inverse = inv.copy()
    return pivot


# ==============================================================================
# SCENE 12: 摊开立体书《古书里长出的悬崖树屋与浮空图书馆》
# ==============================================================================
def setup_12_book(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Camera_Hero"]
    scene.camera = cam
    cam_update = make_vertical_orbit_updater(cam, (0.0, 0.0, 4.2), deg_span=5.4, dz_span=-0.26, zoom_ratio=0.968, r_start_mult=1.03)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)
    rng = random.Random(202612)

    # 1. Floating spiraling parchment pages (individual connected sheets bobbing, fluttering & spiraling!)
    pages_obj = bpy.data.objects.get("Floating_Pages_Spiral")
    pages_base = None
    page_groups = []
    if pages_obj and pages_obj.type == "MESH":
        pages_base = [0.0] * (len(pages_obj.data.vertices) * 3)
        pages_obj.data.vertices.foreach_get("co", pages_base)
        for comp in get_mesh_islands(pages_obj.data):
            c = sum((Vector((pages_base[3 * vi], pages_base[3 * vi + 1], pages_base[3 * vi + 2])) for vi in comp), Vector()) / len(comp)
            page_groups.append((comp, c, rng.uniform(0, 6.28), rng.uniform(1.6, 2.8), rng.uniform(0.10, 0.22)))

    # 2. Soaring Origami Paper Birds (gliding smoothly around spire & oak crown with wing flutter!)
    birds_obj = bpy.data.objects.get("Origami_Paper_Birds")
    birds_base = None
    bird_groups = []
    if birds_obj and birds_obj.type == "MESH":
        birds_base = [0.0] * (len(birds_obj.data.vertices) * 3)
        birds_obj.data.vertices.foreach_get("co", birds_base)
        for comp in get_mesh_islands(birds_obj.data):
            c = sum((Vector((birds_base[3 * vi], birds_base[3 * vi + 1], birds_base[3 * vi + 2])) for vi in comp), Vector()) / len(comp)
            bird_groups.append((comp, c, rng.uniform(0, 6.28), rng.uniform(0.32, 0.55)))

    # 3. Rotating Brass Armillary Sphere Rings
    arm_obj = bpy.data.objects.get("Armillary_Sphere_Rings")
    arm_base = None
    arm_center = Vector((3.88, -1.36, 3.88))
    if arm_obj and arm_obj.type == "MESH":
        arm_base = [0.0] * (len(arm_obj.data.vertices) * 3)
        arm_obj.data.vertices.foreach_get("co", arm_base)
        bb = [arm_obj.matrix_world @ Vector(c) for c in arm_obj.bound_box]
        arm_center = sum(bb, Vector()) / 8.0

    # 4. Magical Firefly Motes (drifting golden orbs!)
    ff_obj = bpy.data.objects.get("Magic_Firefly_Motes")
    ff_base = None
    ff_groups = []
    if ff_obj and ff_obj.type == "MESH":
        ff_base = [0.0] * (len(ff_obj.data.vertices) * 3)
        ff_obj.data.vertices.foreach_get("co", ff_base)
        for comp, _ in cluster_islands_by_proximity(ff_base, get_mesh_islands(ff_obj.data), 0.16):
            ff_groups.append((comp, rng.uniform(0, 6.28), rng.uniform(1.4, 2.8), rng.uniform(0.08, 0.18)))

    # 5. Flowing Spine Brook Water + Gentle Oak Canopy Breeze + Soft Bookmark Ribbon Sway
    brook = bpy.data.objects.get("Spine_Brook_Water")
    brook_base = None
    if brook and brook.type == "MESH":
        brook_base = [0.0] * (len(brook.data.vertices) * 3)
        brook.data.vertices.foreach_get("co", brook_base)

    canopy = bpy.data.objects.get("Oak_Canopy_Leaves")
    canopy_base = None
    if canopy and canopy.type == "MESH":
        canopy_base = [0.0] * (len(canopy.data.vertices) * 3)
        canopy.data.vertices.foreach_get("co", canopy_base)

    ribbon = bpy.data.objects.get("Book_Bookmark_Ribbon")
    ribbon_base = None
    if ribbon and ribbon.type == "MESH":
        ribbon_base = [0.0] * (len(ribbon.data.vertices) * 3)
        ribbon.data.vertices.foreach_get("co", ribbon_base)

    # 6. Warm Storybook Lanterns & Brook Glow breathing
    warm_lights = [
        (ob, ob.data.energy)
        for ob in bpy.data.objects
        if ob.type == "LIGHT" and ob.data.type == "POINT"
    ]

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Floating spiraling pages
        if pages_obj and pages_base is not None:
            p_co = pages_base.copy()
            for comp, c0, ph, spd, amp in page_groups:
                dz = amp * math.sin(t * spd + ph) + 0.12 * math.sin(u * math.tau + ph)
                dx = amp * 0.75 * math.cos(t * spd * 0.8 + ph)
                dy = amp * 0.65 * math.sin(t * spd * 0.7 + ph * 1.4)
                rot = Matrix.Rotation(0.18 * math.sin(t * spd + ph), 3, "X") @ Matrix.Rotation(0.22 * math.cos(t * spd * 0.9 + ph), 3, "Z")
                for vi in comp:
                    p = Vector((pages_base[3 * vi], pages_base[3 * vi + 1], pages_base[3 * vi + 2]))
                    q = c0 + Vector((dx, dy, dz)) + rot @ (p - c0)
                    p_co[3 * vi], p_co[3 * vi + 1], p_co[3 * vi + 2] = q.x, q.y, q.z
            pages_obj.data.vertices.foreach_set("co", p_co)
            pages_obj.data.update()

        # Soaring origami birds
        if birds_obj and birds_base is not None:
            b_co = birds_base.copy()
            for comp, c0, ph, amp in bird_groups:
                ang = 0.24 * math.sin(t * 1.4 + ph)
                dx = amp * math.sin(t * 1.3 + ph)
                dy = amp * 0.7 * math.cos(t * 1.1 + ph)
                dz = 0.18 * math.sin(t * 2.2 + ph)
                flap = math.sin(t * 7.5 + ph)
                rot = Matrix.Rotation(ang, 3, "Z")
                for vi in comp:
                    p = Vector((birds_base[3 * vi], birds_base[3 * vi + 1], birds_base[3 * vi + 2]))
                    rel = p - c0
                    # Gentle wing-tip vertical flap proportional to lateral distance from bird center!
                    w_flap = 0.14 * flap * math.hypot(rel.x, rel.y)
                    q = c0 + Vector((dx, dy, dz + w_flap)) + rot @ rel
                    b_co[3 * vi], b_co[3 * vi + 1], b_co[3 * vi + 2] = q.x, q.y, q.z
            birds_obj.data.vertices.foreach_set("co", b_co)
            birds_obj.data.update()

        # Rotating brass armillary sphere
        if arm_obj and arm_base is not None:
            a_co = arm_base.copy()
            rm = Matrix.Rotation(t * 0.85, 3, "Z") @ Matrix.Rotation(0.18 * math.sin(t * 1.1), 3, "X")
            for i in range(len(arm_base) // 3):
                p = Vector((arm_base[3 * i], arm_base[3 * i + 1], arm_base[3 * i + 2]))
                q = arm_center + rm @ (p - arm_center)
                a_co[3 * i], a_co[3 * i + 1], a_co[3 * i + 2] = q.x, q.y, q.z
            arm_obj.data.vertices.foreach_set("co", a_co)
            arm_obj.data.update()

        # Magical firefly drift
        if ff_obj and ff_base is not None:
            f_co = ff_base.copy()
            for comp, ph, spd, amp in ff_groups:
                dx = amp * math.sin(t * spd + ph)
                dy = amp * math.cos(t * spd * 0.85 + ph * 1.2)
                dz = amp * 0.8 * math.sin(t * spd * 1.15 + ph * 0.6)
                for vi in comp:
                    f_co[3 * vi] = ff_base[3 * vi] + dx
                    f_co[3 * vi + 1] = ff_base[3 * vi + 1] + dy
                    f_co[3 * vi + 2] = ff_base[3 * vi + 2] + dz
            ff_obj.data.vertices.foreach_set("co", f_co)
            ff_obj.data.update()

        # Spine brook flowing ripples
        if brook and brook_base is not None:
            w_co = brook_base.copy()
            for i in range(len(brook_base) // 3):
                bx, by, bz = brook_base[3 * i], brook_base[3 * i + 1], brook_base[3 * i + 2]
                if bz > 0.0:
                    w_co[3 * i + 2] = bz + 0.018 * math.sin(by * 3.8 + t * 6.5 + bx * 2.0)
                else:
                    w_co[3 * i] = bx + 0.016 * math.sin(bz * 5.0 + t * 8.0)
            brook.data.vertices.foreach_set("co", w_co)
            brook.data.update()

        # Oak canopy breeze
        if canopy and canopy_base is not None:
            c_co = canopy_base.copy()
            for i in range(len(canopy_base) // 3):
                bx, by, bz = canopy_base[3 * i], canopy_base[3 * i + 1], canopy_base[3 * i + 2]
                sw = 0.055 * math.sin(t * 2.1 + bx * 0.8 + bz * 0.7)
                c_co[3 * i] = bx + sw
                c_co[3 * i + 1] = by + sw * 0.6
            canopy.data.vertices.foreach_set("co", c_co)
            canopy.data.update()

        # Bookmark ribbon gentle hang breeze
        if ribbon and ribbon_base is not None:
            r_co = ribbon_base.copy()
            for i in range(len(ribbon_base) // 3):
                bx, by, bz = ribbon_base[3 * i], ribbon_base[3 * i + 1], ribbon_base[3 * i + 2]
                w = max(0.0, min(1.0, (0.2 - bz) / 2.0))
                r_co[3 * i] = bx + 0.075 * (w ** 1.3) * math.sin(t * 2.5 - bz * 1.4)
                r_co[3 * i + 1] = by + 0.040 * (w ** 1.3) * math.cos(t * 2.1 - bz * 1.1)
            ribbon.data.vertices.foreach_set("co", r_co)
            ribbon.data.update()

        for idx, (lo, e0) in enumerate(warm_lights):
            lo.data.energy = e0 * (1.0 + 0.11 * math.sin(t * 3.6 + idx * 1.3))

    return update


# ==============================================================================
# SCENE 13: 90° 开合复古皮箱《地中海海岸悬崖山城》
# ==============================================================================
def setup_13_suitcase(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero"]
    scene.camera = cam
    cam_update = make_vertical_orbit_updater(cam, (0.0, 0.3, 3.3), deg_span=5.4, dz_span=-0.25, zoom_ratio=0.968, r_start_mult=1.03)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)
    rng = random.Random(202613)

    # 1. Sparkling Mediterranean Cove Sea Waves
    sea = bpy.data.objects.get("Mediterranean_Sea_Water")
    sea_base = None
    sea_top_idx = []
    if sea and sea.type == "MESH":
        sea_base = [0.0] * (len(sea.data.vertices) * 3)
        sea.data.vertices.foreach_get("co", sea_base)
        for i in range(len(sea_base) // 3):
            if sea_base[3 * i + 2] > 1.35:
                sea_top_idx.append(i)

    foam = bpy.data.objects.get("Cove_Shoreline_Foam")
    foam_loc0 = foam.location.copy() if foam else None

    # 2. Bobbing & Rocking Moored Wooden Fishing Boat
    boat = bpy.data.objects.get("Moored_Fishing_Boat")
    boat_pivot = None
    boat_c = Vector((-3.08, -1.56, 1.48))
    if boat:
        bb = [boat.matrix_world @ Vector(c) for c in boat.bound_box]
        boat_c = sum(bb, Vector()) / 8.0
        boat_c.z = 1.48
        boat_pivot = parent_group_to_pivot([boat], boat_c, "Anim_FishingBoat_Pivot", col_anim)

    # 3. Soaring Coastal Seagulls above the Amalfi Cliff Village
    gulls = bpy.data.objects.get("Coastal_Seagulls")
    gulls_base = None
    gull_groups = []
    if gulls and gulls.type == "MESH":
        gulls_base = [0.0] * (len(gulls.data.vertices) * 3)
        gulls.data.vertices.foreach_get("co", gulls_base)
        for comp in get_mesh_islands(gulls.data):
            c = sum((Vector((gulls_base[3 * vi], gulls_base[3 * vi + 1], gulls_base[3 * vi + 2])) for vi in comp), Vector()) / len(comp)
            gull_groups.append((comp, c, rng.uniform(0, 6.28), rng.uniform(0.32, 0.55)))

    # 4. Coastal Breeze on Lemon Trees, Cypresses, Bougainvillea & Beach Umbrellas
    breeze_objs = []
    for bname in ("Lemon_Trees_Foliage", "Cliff_Italian_Cypresses", "Cliff_Bougainvillea_Cascades"):
        ob = bpy.data.objects.get(bname)
        if ob and ob.type == "MESH":
            co = [0.0] * (len(ob.data.vertices) * 3)
            ob.data.vertices.foreach_get("co", co)
            breeze_objs.append((ob, co))

    sun = bpy.data.objects.get("Mediterranean_Golden_Sun")
    sun_rot0 = sun.rotation_euler.copy() if sun else None
    alley_lights = [(bpy.data.objects[n], bpy.data.objects[n].data.energy) for n in ("Warm_Alley_Bounce_0", "Warm_Alley_Bounce_1", "Warm_Alley_Bounce_2") if n in bpy.data.objects]

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Sea waves
        if sea and sea_base is not None:
            s_co = sea_base.copy()
            for i in sea_top_idx:
                bx, by, bz = sea_base[3 * i], sea_base[3 * i + 1], sea_base[3 * i + 2]
                dz = 0.024 * math.sin(bx * 1.45 + by * 1.10 - t * 3.4) + 0.014 * math.cos(bx * 2.4 - by * 1.8 + t * 2.7)
                s_co[3 * i + 2] = bz + dz
            sea.data.vertices.foreach_set("co", s_co)
            sea.data.update()

        if foam and foam_loc0:
            foam.location = (foam_loc0.x + 0.045 * math.sin(t * 2.4), foam_loc0.y, foam_loc0.z + 0.008 * math.sin(t * 2.4))

        # Bobbing boat
        if boat_pivot:
            boat_pivot.location = (boat_c.x + 0.03 * math.sin(t * 1.3), boat_c.y + 0.02 * math.cos(t * 1.1), boat_c.z + 0.036 * math.sin(t * 2.8))
            boat_pivot.rotation_euler = (0.055 * math.sin(t * 2.6 + 0.4), 0.042 * math.cos(t * 2.2), 0.035 * math.sin(t * 1.0))

        # Soaring coastal gulls
        if gulls and gulls_base is not None:
            g_co = gulls_base.copy()
            for comp, c0, ph, amp in gull_groups:
                dx = amp * math.sin(t * 1.35 + ph)
                dy = amp * 0.45 * math.cos(t * 1.15 + ph)
                dz = 0.14 * math.sin(t * 2.1 + ph)
                flap = math.sin(t * 6.8 + ph)
                for vi in comp:
                    p = Vector((gulls_base[3 * vi], gulls_base[3 * vi + 1], gulls_base[3 * vi + 2]))
                    rel = p - c0
                    g_co[3 * vi] = p.x + dx
                    g_co[3 * vi + 1] = p.y + dy
                    g_co[3 * vi + 2] = p.z + dz + 0.11 * flap * math.hypot(rel.x, rel.y)
            gulls.data.vertices.foreach_set("co", g_co)
            gulls.data.update()

        # Coastal foliage breeze
        for ob, base_co in breeze_objs:
            n_co = base_co.copy()
            for i in range(len(base_co) // 3):
                bx, by, bz = base_co[3 * i], base_co[3 * i + 1], base_co[3 * i + 2]
                sw = 0.036 * math.sin(t * 2.4 + bx * 0.9 + bz * 0.7)
                n_co[3 * i] = bx + sw
                n_co[3 * i + 1] = by + sw * 0.5
            ob.data.vertices.foreach_set("co", n_co)
            ob.data.update()

        if sun and sun_rot0:
            sun.rotation_euler = (sun_rot0.x + math.radians(1.4 * math.sin(u * math.pi)), sun_rot0.y, sun_rot0.z + math.radians(3.2 * (u - 0.5)))
        for idx, (lo, e0) in enumerate(alley_lights):
            lo.data.energy = e0 * (1.0 + 0.14 * math.sin(t * 4.2 + idx * 1.7))

    return update


# ==============================================================================
# SCENE 14: 窄高地上地下双层剖面《山城穿楼轻轨与地下发光地铁站》
# ==============================================================================
def setup_14_metro(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero"]
    scene.camera = cam
    # Tall narrow monolith looks incredible on 3:4 vertical canvas — pull in slightly!
    cam_update = make_vertical_orbit_updater(cam, (0.0, 0.0, 1.35), deg_span=5.8, dz_span=-0.26, zoom_ratio=0.965, r_start_mult=0.98)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)

    # 1. Monorail Train emerging straight out of the hollow apartment tunnel portal along -Y!
    mono_objs = [
        (bpy.data.objects[n], bpy.data.objects[n].location.copy())
        for n in ("Monorail_Train_Body", "Monorail_Headlight_Spill", "Monorail_Cabin_Warm")
        if n in bpy.data.objects
    ]

    # 2. Underground Subway Train gliding smoothly left (-X) into station & emerging at bored tunnel!
    sub_objs = [
        (bpy.data.objects[n], bpy.data.objects[n].location.copy())
        for n in ("Subway_Train_Body", "Subway_Headlight_Glow", "Subway_Cabin_Warm")
        if n in bpy.data.objects
    ]

    # 3. Continuously climbing Escalator Steps (diagonal step-pitch cyclic wrap!)
    esc_obj = bpy.data.objects.get("Escalator_Steps")
    esc_loc0 = esc_obj.location.copy() if esc_obj else None

    # 4. Rising Noodle Shop Steam wisps + swaying red lanterns
    steam_obj = bpy.data.objects.get("Noodle_Shop_Steam")
    steam_base = None
    if steam_obj and steam_obj.type == "MESH":
        steam_base = [0.0] * (len(steam_obj.data.vertices) * 3)
        steam_obj.data.vertices.foreach_get("co", steam_base)

    lantern_obj = bpy.data.objects.get("Lantern_Emissives")
    lantern_base = None
    if lantern_obj and lantern_obj.type == "MESH":
        lantern_base = [0.0] * (len(lantern_obj.data.vertices) * 3)
        lantern_obj.data.vertices.foreach_get("co", lantern_base)

    # 5. Vibrant cyber-Chongqing neon & warm stall breathing
    neon_lights = [
        (bpy.data.objects[n], bpy.data.objects[n].data.energy)
        for n in ("Neon_Coral_Spill", "Neon_Cyan_Spill", "Neon_Nightmarket_Spill", "Noodle_Lantern_Spill")
        if n in bpy.data.objects
    ]

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Monorail smoothly emerging out of building portal (+1.60m -> 0.00m along -Y!)
        s_mono = 1.0 - (1.0 - u) ** 1.35
        dy_mono = 1.60 * (1.0 - s_mono)
        vib_m = 0.005 * (1.0 - s_mono) * math.sin(t * 20.0)
        for ob, loc0 in mono_objs:
            ob.location = (loc0.x, loc0.y + dy_mono, loc0.z + vib_m)

        # Underground subway gliding smoothly left into station (+1.55m -> -0.05m along -X!)
        s_sub = smoothstep(u)
        dx_sub = 1.55 * (1.0 - s_sub) - 0.05 * s_sub
        for ob, loc0 in sub_objs:
            ob.location = (loc0.x + dx_sub, loc0.y, loc0.z)

        # Escalator diagonal cyclic upward step shimmer (pitch ~0.18m along (+X, +Z) 45 deg)
        if esc_obj and esc_loc0:
            cyc = (t * 2.4) % 1.0
            d_step = (cyc - 0.5) * 0.14
            esc_obj.location = (esc_loc0.x + d_step, esc_loc0.y, esc_loc0.z + d_step)

        # Curling noodle shop steam
        if steam_obj and steam_base is not None:
            st_co = steam_base.copy()
            for i in range(len(steam_base) // 3):
                bx, by, bz = steam_base[3 * i], steam_base[3 * i + 1], steam_base[3 * i + 2]
                hf = max(0.0, (bz - 0.44) / 1.1)
                st_co[3 * i] = bx + 0.065 * hf * math.sin(t * 3.8 + bz * 4.5)
                st_co[3 * i + 1] = by + 0.045 * hf * math.cos(t * 3.2 + bz * 4.0)
                st_co[3 * i + 2] = bz + 0.045 * math.sin(t * 2.6 + bx * 3.0)
            steam_obj.data.vertices.foreach_set("co", st_co)
            steam_obj.data.update()

        # Gentle breeze sway on noodle shop lanterns
        if lantern_obj and lantern_base is not None:
            l_co = lantern_base.copy()
            for i in range(len(lantern_base) // 3):
                bx, by, bz = lantern_base[3 * i], lantern_base[3 * i + 1], lantern_base[3 * i + 2]
                sw = 0.025 * max(0.0, (1.42 - bz) / 0.35) * math.sin(t * 3.2 + bx * 2.4)
                l_co[3 * i] = bx + sw
            lantern_obj.data.vertices.foreach_set("co", l_co)
            lantern_obj.data.update()

        # Cyber-Chongqing neon pulse + one quick authentic rain-night micro-flicker!
        flick = 0.55 if (32 <= frame <= 34 or 76 <= frame <= 77) else 1.0
        for idx, (lo, e0) in enumerate(neon_lights):
            f_use = flick if idx == 1 else 1.0
            lo.data.energy = e0 * f_use * (1.0 + 0.10 * math.sin(t * 5.2 + idx * 1.5))

    return update


# ==============================================================================
# SCENE 15: 倒锥冰山反转结构《极光浮冰科考站与冰下蓝鲸》
# ==============================================================================
def setup_15_iceberg(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero"]
    scene.camera = cam
    cam_update = make_vertical_orbit_updater(cam, (0.0, 0.0, -1.2), deg_span=5.5, dz_span=-0.25, zoom_ratio=0.968, r_start_mult=1.00)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)
    rng = random.Random(202615)

    # 1. Flowing Dancing Aurora Borealis Curtains!
    aurora = bpy.data.objects.get("Aurora_Curtains")
    aurora_base = None
    if aurora and aurora.type == "MESH":
        aurora_base = [0.0] * (len(aurora.data.vertices) * 3)
        aurora.data.vertices.foreach_get("co", aurora_base)

    # 2. Gracefully Swimming Arctic Blue Whale (smooth sinusoidal spine + fluke undulation + glide!)
    whale = bpy.data.objects.get("Underwater_Blue_Whale")
    whale_base = None
    whale_head = Vector((1.6, -1.0, -3.7))
    whale_axis = Vector((-0.85, -0.52, -0.25)).normalized()
    if whale and whale.type == "MESH":
        whale_base = [0.0] * (len(whale.data.vertices) * 3)
        whale.data.vertices.foreach_get("co", whale_base)
        # Head is at highest +X end (~2.2), tail fluke at lowest -X end (~-3.99)
        pts = [Vector((whale_base[3 * i], whale_base[3 * i + 1], whale_base[3 * i + 2])) for i in range(len(whale_base) // 3)]
        p_head = max(pts, key=lambda p: p.x)
        p_tail = min(pts, key=lambda p: p.x)
        whale_head = p_head
        whale_axis = (p_tail - p_head).normalized()

    # 3. Playfully Diving Underwater Penguins (separate connected islands!)
    peng = bpy.data.objects.get("Swimming_Penguins")
    peng_base = None
    peng_groups = []
    if peng and peng.type == "MESH":
        peng_base = [0.0] * (len(peng.data.vertices) * 3)
        peng.data.vertices.foreach_get("co", peng_base)
        for comp, c0 in cluster_islands_by_proximity(peng_base, get_mesh_islands(peng.data), 0.45):
            peng_groups.append((comp, c0, rng.uniform(0, 6.28)))

    # 4. Continuously Rising Underwater Bubbles!
    bub = bpy.data.objects.get("Underwater_Bubbles")
    bub_base = None
    bub_groups = []
    if bub and bub.type == "MESH":
        bub_base = [0.0] * (len(bub.data.vertices) * 3)
        bub.data.vertices.foreach_get("co", bub_base)
        for comp in get_mesh_islands(bub.data):
            c = sum((Vector((bub_base[3 * vi], bub_base[3 * vi + 1], bub_base[3 * vi + 2])) for vi in comp), Vector()) / len(comp)
            bub_groups.append((comp, c, rng.uniform(0, 6.28), rng.uniform(0.35, 0.70)))

    # 5. Water Surface Rim + Drifting Brash Ice + Bobbing Zodiac Boat + Spinning Weather Anemometer
    rim = bpy.data.objects.get("Water_Surface_Rim")
    rim_base = None
    if rim and rim.type == "MESH":
        rim_base = [0.0] * (len(rim.data.vertices) * 3)
        rim.data.vertices.foreach_get("co", rim_base)

    brash = bpy.data.objects.get("Drifting_Brash_Ice")
    brash_loc0 = brash.location.copy() if brash else None

    zodiac = bpy.data.objects.get("Research_Zodiac_Boat")
    zodiac_pivot = None
    zodiac_c = Vector((-2.42, -2.31, 0.05))
    if zodiac:
        bb = [zodiac.matrix_world @ Vector(c) for c in zodiac.bound_box]
        zodiac_c = sum(bb, Vector()) / 8.0
        zodiac_c.z = 0.05
        zodiac_pivot = parent_group_to_pivot([zodiac], zodiac_c, "Anim_Zodiac_Pivot", col_anim)

    anemo = bpy.data.objects.get("Weather_Anemometer")
    anemo_rot0 = anemo.rotation_euler.copy() if anemo else None

    l_aurora = bpy.data.objects.get("Aurora_Overhead_CanopyLight")
    l_aurora_e0 = l_aurora.data.energy if l_aurora else 360.0
    l_arch = bpy.data.objects.get("Ice_Arch_Cavern_Glow")
    l_arch_e0 = l_arch.data.energy if l_arch else 255.0

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Dancing Aurora Borealis curtains!
        if aurora and aurora_base is not None:
            a_co = aurora_base.copy()
            for i in range(len(aurora_base) // 3):
                bx, by, bz = aurora_base[3 * i], aurora_base[3 * i + 1], aurora_base[3 * i + 2]
                hf = max(0.0, (bz - 1.8) / 3.9)
                wave1 = 0.34 * math.sin(bx * 0.72 - t * 2.1 + by * 0.35)
                wave2 = 0.16 * math.cos(bx * 1.45 + t * 3.0)
                a_co[3 * i] = bx + 0.12 * hf * wave2
                a_co[3 * i + 1] = by + (0.45 + 0.55 * hf) * (wave1 + wave2)
                a_co[3 * i + 2] = bz + 0.18 * math.sin(bx * 0.55 - t * 1.6)
            aurora.data.vertices.foreach_set("co", a_co)
            aurora.data.update()

        # Gracefully swimming Blue Whale (gentle forward glide + organic vertical fluke wave!)
        if whale and whale_base is not None:
            w_co = whale_base.copy()
            # Gentle forward swim surge along -whale_axis (toward head!) + graceful buoyancy bob
            glide = (-whale_axis) * (0.65 * (u - 0.5)) + Vector((0, 0, 0.14 * math.sin(t * 1.6)))
            for i in range(len(whale_base) // 3):
                p = Vector((whale_base[3 * i], whale_base[3 * i + 1], whale_base[3 * i + 2]))
                s_along = max(0.0, (p - whale_head).dot(whale_axis))  # 0 at head -> ~6.0 at tail fluke
                tail_fac = min(1.0, (s_along / 5.5) ** 1.65)
                fluke_dz = 0.36 * tail_fac * math.sin(t * 2.8 - s_along * 0.85)
                q = p + glide + Vector((0.0, 0.0, fluke_dz))
                w_co[3 * i], w_co[3 * i + 1], w_co[3 * i + 2] = q.x, q.y, q.z
            whale.data.vertices.foreach_set("co", w_co)
            whale.data.update()

        # Diving underwater penguins
        if peng and peng_base is not None:
            p_co = peng_base.copy()
            for comp, c0, ph in peng_groups:
                dx = 0.28 * math.sin(t * 1.5 + ph)
                dy = 0.20 * math.cos(t * 1.3 + ph)
                dz = 0.16 * math.sin(t * 2.4 + ph)
                for vi in comp:
                    p_co[3 * vi] = peng_base[3 * vi] + dx
                    p_co[3 * vi + 1] = peng_base[3 * vi + 1] + dy
                    p_co[3 * vi + 2] = peng_base[3 * vi + 2] + dz
            peng.data.vertices.foreach_set("co", p_co)
            peng.data.update()

        # Continuously rising bubbles wrapping smoothly up to waterline!
        if bub and bub_base is not None:
            b_co = bub_base.copy()
            for comp, c0, ph, spd in bub_groups:
                # Wrap vertical offset cleanly within [-4.8, -0.15]
                z_span = max(1.2, -0.15 - (-4.75))
                dz_raw = (t * spd * 1.8) % z_span
                new_z = c0.z + dz_raw
                if new_z > -0.15:
                    new_z -= z_span
                dz = new_z - c0.z
                wob_x = 0.08 * math.sin(t * 4.5 + ph)
                wob_y = 0.08 * math.cos(t * 4.0 + ph)
                for vi in comp:
                    b_co[3 * vi] = bub_base[3 * vi] + wob_x
                    b_co[3 * vi + 1] = bub_base[3 * vi + 1] + wob_y
                    b_co[3 * vi + 2] = bub_base[3 * vi + 2] + dz
            bub.data.vertices.foreach_set("co", b_co)
            bub.data.update()

        # Arctic meltwater surface gentle swell
        if rim and rim_base is not None:
            r_co = rim_base.copy()
            for i in range(len(rim_base) // 3):
                bx, by, bz = rim_base[3 * i], rim_base[3 * i + 1], rim_base[3 * i + 2]
                r_co[3 * i + 2] = bz + 0.016 * math.sin(bx * 1.2 + by * 0.9 - t * 2.5)
            rim.data.vertices.foreach_set("co", r_co)
            rim.data.update()

        if brash and brash_loc0:
            brash.location = (brash_loc0.x + 0.05 * math.sin(t * 1.1), brash_loc0.y + 0.03 * math.cos(t * 0.9), brash_loc0.z + 0.016 * math.sin(t * 2.2))

        if zodiac_pivot:
            zodiac_pivot.location = (zodiac_c.x + 0.025 * math.sin(t * 1.2), zodiac_c.y + 0.02 * math.cos(t * 1.0), zodiac_c.z + 0.025 * math.sin(t * 2.4))
            zodiac_pivot.rotation_euler = (0.045 * math.sin(t * 2.2), 0.035 * math.cos(t * 1.9), 0.02 * math.sin(t * 0.9))

        # Spinning weather anemometer cups cleanly around its own local Z mast axis!
        if anemo and anemo_rot0:
            anemo.rotation_euler = (anemo_rot0.x, anemo_rot0.y, anemo_rot0.z + t * 7.5)

        if l_aurora:
            l_aurora.data.energy = l_aurora_e0 * (1.0 + 0.22 * math.sin(t * 2.1))
        if l_arch:
            l_arch.data.energy = l_arch_e0 * (1.0 + 0.14 * math.sin(t * 1.7 + 0.8))

    return update


# ==============================================================================
# SCENE 16: 横向双崖悬跨镂空《云海峡谷蒸汽火车石拱桥》
# ==============================================================================
def setup_16_viaduct(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["Cam_Hero"]
    scene.camera = cam
    cam_update = make_vertical_orbit_updater(cam, (0.0, 0.0, 2.15), deg_span=4.6, dz_span=-0.22, zoom_ratio=0.972, r_start_mult=1.05)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)
    rng = random.Random(202616)

    # 1. Hero Steam Train Consist + its practical lights chugging smoothly across the 3 stone arches (+X)!
    train_root = bpy.data.objects.get("Steam_Train_Consist")
    train_lights = [
        bpy.data.objects[n]
        for n in (
            "Loco_Firebox_Light", "Loco_Headlamp_Spot",
            "Passenger_Coach_01_WindowGlow_1", "Passenger_Coach_01_WindowGlow_2",
            "Passenger_Coach_02_WindowGlow_1", "Passenger_Coach_02_WindowGlow_2",
        )
        if n in bpy.data.objects
    ]
    train_movers = []
    if train_root:
        train_movers.append((train_root, train_root.location.copy()))
    for lo in train_lights:
        if lo.parent != train_root:
            train_movers.append((lo, lo.location.copy()))

    # 2. Billowing Train Steam Plume locked to moving smokestack nozzle + trailing wave curl!
    plume = bpy.data.objects.get("Train_Steam_Plume")
    plume_base = None
    if plume and plume.type == "MESH":
        plume_base = [0.0] * (len(plume.data.vertices) * 3)
        plume.data.vertices.foreach_get("co", plume_base)

    # 3. Mechanical Semaphore Signal Arm pivoting smoothly to "ALL CLEAR" salute!
    sem = bpy.data.objects.get("Semaphore_Signal_Arm")
    sem_rot0 = sem.rotation_euler.copy() if sem else None

    # 4. Slowly Drifting Sea of Clouds + Shimmering Cliff Waterfall + Soaring Alpine Eagles!
    clouds = bpy.data.objects.get("Cloud_Sea_Layers")
    clouds_base = None
    if clouds and clouds.type == "MESH":
        clouds_base = [0.0] * (len(clouds.data.vertices) * 3)
        clouds.data.vertices.foreach_get("co", clouds_base)

    wfall = bpy.data.objects.get("Cliff_Waterfall")
    wfall_base = None
    if wfall and wfall.type == "MESH":
        wfall_base = [0.0] * (len(wfall.data.vertices) * 3)
        wfall.data.vertices.foreach_get("co", wfall_base)

    birds = bpy.data.objects.get("Soaring_Birds")
    birds_base = None
    bird_groups = []
    if birds and birds.type == "MESH":
        birds_base = [0.0] * (len(birds.data.vertices) * 3)
        birds.data.vertices.foreach_get("co", birds_base)
        for comp in get_mesh_islands(birds.data):
            c = sum((Vector((birds_base[3 * vi], birds_base[3 * vi + 1], birds_base[3 * vi + 2])) for vi in comp), Vector()) / len(comp)
            bird_groups.append((comp, c, rng.uniform(0, 6.28), rng.uniform(0.55, 1.05)))

    l_fire = bpy.data.objects.get("Loco_Firebox_Light")
    fire_e0 = l_fire.data.energy if l_fire else 26.0

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Steam train gliding smoothly across the 3-arch stone viaduct (-0.95m -> +1.15m along +X!)
        dx_train = -0.95 + 2.10 * u
        chug_dz = 0.006 * math.sin(t * 22.0)
        for ob, loc0 in train_movers:
            ob.location = (loc0.x + dx_train, loc0.y, loc0.z + chug_dz)

        # Billowing steam plume stays attached to moving smokestack tip (x_tip ~ 1.98) and curls backward!
        if plume and plume_base is not None:
            p_co = plume_base.copy()
            for i in range(len(plume_base) // 3):
                bx, by, bz = plume_base[3 * i], plume_base[3 * i + 1], plume_base[3 * i + 2]
                trail = max(0.0, (2.05 - bx) / 6.5)  # 0 at smokestack -> 1 at far tail
                puff_z = 0.24 * (trail ** 1.15) * math.sin(bx * 1.35 + t * 5.2)
                puff_y = 0.16 * trail * math.cos(bx * 1.1 + t * 4.0)
                p_co[3 * i] = bx + dx_train
                p_co[3 * i + 1] = by + puff_y
                p_co[3 * i + 2] = bz + puff_z + chug_dz
            plume.data.vertices.foreach_set("co", p_co)
            plume.data.update()

        # Semaphore arm smoothly lowering/raising in greeting as train approaches!
        if sem and sem_rot0:
            salute = smoothstep((u - 0.12) / 0.35)
            sem.rotation_euler = (sem_rot0.x, sem_rot0.y + math.radians(18.0 * salute), sem_rot0.z)

        # Billowing sunlit cloud sea slowly drifting through the hollow chasm!
        if clouds and clouds_base is not None:
            c_co = clouds_base.copy()
            drift_x = 0.42 * (u - 0.5)
            for i in range(len(clouds_base) // 3):
                bx, by, bz = clouds_base[3 * i], clouds_base[3 * i + 1], clouds_base[3 * i + 2]
                c_co[3 * i] = bx + drift_x
                c_co[3 * i + 1] = by + 0.10 * math.sin(bx * 0.4 + t * 1.2)
                c_co[3 * i + 2] = bz + 0.12 * math.sin(bx * 0.55 - t * 1.5 + by * 0.4)
            clouds.data.vertices.foreach_set("co", c_co)
            clouds.data.update()

        # Shimmering cliffside waterfall flow
        if wfall and wfall_base is not None:
            wf_co = wfall_base.copy()
            for i in range(len(wfall_base) // 3):
                bx, by, bz = wfall_base[3 * i], wfall_base[3 * i + 1], wfall_base[3 * i + 2]
                wf_co[3 * i] = bx + 0.025 * math.sin(bz * 3.8 + t * 11.0)
                wf_co[3 * i + 1] = by + 0.025 * math.cos(bz * 4.2 + t * 10.0)
            wfall.data.vertices.foreach_set("co", wf_co)
            wfall.data.update()

        # Soaring alpine eagles gliding through the sunlit valley
        if birds and birds_base is not None:
            b_co = birds_base.copy()
            for comp, c0, ph, amp in bird_groups:
                dx = amp * math.sin(t * 1.15 + ph)
                dz = 0.24 * math.sin(t * 1.7 + ph)
                flap = math.sin(t * 5.8 + ph)
                for vi in comp:
                    p = Vector((birds_base[3 * vi], birds_base[3 * vi + 1], birds_base[3 * vi + 2]))
                    rel = p - c0
                    b_co[3 * vi] = p.x + dx
                    b_co[3 * vi + 1] = p.y + 0.16 * math.cos(t * 1.1 + ph)
                    b_co[3 * vi + 2] = p.z + dz + 0.12 * flap * math.hypot(rel.x, rel.y)
            birds.data.vertices.foreach_set("co", b_co)
            birds.data.update()

        if l_fire:
            l_fire.data.energy = fire_e0 * (1.0 + 0.28 * math.sin(t * 11.0) + 0.14 * math.cos(t * 17.5))

    return update


# ==============================================================================
# SCENE 17: 有机树干螺旋剖面《百年巨树树干里的三层森林面包房》
# ==============================================================================
def setup_17_tree(total_frames, fps):
    scene = bpy.context.scene
    cam = bpy.data.objects["hero"]
    scene.camera = cam
    cam_update = make_vertical_orbit_updater(cam, (0.65, 0.0, 5.9), deg_span=5.5, dz_span=-0.28, zoom_ratio=0.968, r_start_mult=0.99)

    col_anim = bpy.data.collections.new("99_Animation_FX")
    scene.collection.children.link(col_anim)
    rng = random.Random(202617)

    # 1. Animated Rising Curling Bakery Hearth Chimney Smoke (replace static Bakery_Chimney_Smoke!)
    old_smoke = bpy.data.objects.get("Bakery_Chimney_Smoke")
    smoke_mat = None
    if old_smoke:
        if old_smoke.data.materials:
            smoke_mat = old_smoke.data.materials[0]
        old_smoke.hide_render = True
        old_smoke.hide_viewport = True

    bm_s = bmesh.new()
    for ox, oy, oz, rr in [(0, 0, 0, 1.0), (0.48, 0.15, 0.14, 0.70), (-0.38, -0.14, -0.10, 0.66)]:
        ret = bmesh.ops.create_icosphere(bm_s, subdivisions=2, radius=rr)
        for v in ret["verts"]:
            v.co = Vector((v.co.x + ox, v.co.y + oy, v.co.z * 0.82 + oz))
    puff_me = bpy.data.meshes.new("AnimTreeBakerySmoke")
    bm_s.to_mesh(puff_me)
    bm_s.free()
    puff_me.polygons.foreach_set("use_smooth", [True] * len(puff_me.polygons))
    if smoke_mat:
        puff_me.materials.append(smoke_mat)

    chimney_tip = Vector((-4.22, -0.05, 10.72))
    smoke_puffs = []
    for k in range(7):
        ob = bpy.data.objects.new(f"TreeSmokePuff_{k}", puff_me)
        ob.visible_shadow = False
        col_anim.objects.link(ob)
        smoke_puffs.append((ob, k / 7.0, k * 1.05))

    # 2. Magical Golden Forest Fireflies (cluster dual-shell core+halo by proximity so they stay locked!)
    ff_obj = bpy.data.objects.get("Forest_Fireflies")
    ff_base = None
    ff_groups = []
    if ff_obj and ff_obj.type == "MESH":
        ff_base = [0.0] * (len(ff_obj.data.vertices) * 3)
        ff_obj.data.vertices.foreach_get("co", ff_base)
        for comp, _ in cluster_islands_by_proximity(ff_base, get_mesh_islands(ff_obj.data), 0.25):
            ff_groups.append((comp, rng.uniform(0, 6.28), rng.uniform(1.4, 2.7), rng.uniform(0.10, 0.22)))

    # 3. Gently Swaying Pulley Flour Basket (anchored at top rope z = 5.54!)
    pulley = bpy.data.objects.get("Pulley_Flour_Basket")
    pulley_base = None
    if pulley and pulley.type == "MESH":
        pulley_base = [0.0] * (len(pulley.data.vertices) * 3)
        pulley.data.vertices.foreach_get("co", pulley_base)

    # 4. Gentle Woodland Breeze on Canopy, Bunting/Lanterns & Rope Bridge
    canopy = bpy.data.objects.get("Canopy_Leaf_Clusters")
    canopy_base = None
    if canopy and canopy.type == "MESH":
        canopy_base = [0.0] * (len(canopy.data.vertices) * 3)
        canopy.data.vertices.foreach_get("co", canopy_base)

    bunting = bpy.data.objects.get("Hanging_Bunting_And_Lanterns")
    bunting_base = None
    if bunting and bunting.type == "MESH":
        bunting_base = [0.0] * (len(bunting.data.vertices) * 3)
        bunting.data.vertices.foreach_get("co", bunting_base)

    bridge = bpy.data.objects.get("Suspended_Rope_Bridge")
    bridge_base = None
    if bridge and bridge.type == "MESH":
        bridge_base = [0.0] * (len(bridge.data.vertices) * 3)
        bridge.data.vertices.foreach_get("co", bridge_base)

    # 5. Blazing Brick-Oven Firebox Flicker + Warm Fairy Lantern Breathing
    l_oven = bpy.data.objects.get("Light_Oven_Firebox")
    oven_e0 = l_oven.data.energy if l_oven else 340.0
    fairy_lights = [
        (bpy.data.objects[n], bpy.data.objects[n].data.energy)
        for n in ("Light_FairyLantern_1", "Light_FairyLantern_2", "Light_FairyLantern_3", "Light_Balcony_WarmGlow", "Light_Floor3_AtticLamp")
        if n in bpy.data.objects
    ]

    def update(frame):
        u = (frame - 1) / max(1, total_frames - 1)
        t = (frame - 1) / fps
        cam_update(u)

        # Rising billowing bakery hearth smoke
        for ob, ph, rot_ph in smoke_puffs:
            p = (ph + u * 1.45) % 1.0
            ob.location = (
                chimney_tip.x - 0.72 * p + 0.16 * math.sin(p * 5.5 + rot_ph),
                chimney_tip.y + 0.12 * math.cos(p * 4.5 + rot_ph),
                chimney_tip.z + 3.15 * (p ** 0.88),
            )
            ob.rotation_euler = (0.2 * p, 0.25 * math.sin(t + rot_ph), rot_ph + p * 1.3)
            fade = min(1.0, p / 0.12) * min(1.0, (1.0 - p) / 0.24)
            rad = (0.12 + 0.26 * p) * fade
            ob.scale = (rad, rad, rad)

        # Forest fireflies
        if ff_obj and ff_base is not None:
            f_co = ff_base.copy()
            for comp, ph, spd, amp in ff_groups:
                dx = amp * math.sin(t * spd + ph)
                dy = amp * math.cos(t * spd * 0.85 + ph * 1.2)
                dz = amp * 0.75 * math.sin(t * spd * 1.15 + ph * 0.7)
                for vi in comp:
                    f_co[3 * vi] = ff_base[3 * vi] + dx
                    f_co[3 * vi + 1] = ff_base[3 * vi + 1] + dy
                    f_co[3 * vi + 2] = ff_base[3 * vi + 2] + dz
            ff_obj.data.vertices.foreach_set("co", f_co)
            ff_obj.data.update()

        # Pulley flour basket gentle pendulum sway anchored at pulley wheel z = 5.54
        if pulley and pulley_base is not None:
            p_co = pulley_base.copy()
            sw_ang = 0.055 * math.sin(t * 2.1)
            for i in range(len(pulley_base) // 3):
                bx, by, bz = pulley_base[3 * i], pulley_base[3 * i + 1], pulley_base[3 * i + 2]
                drop = max(0.0, 5.45 - bz)
                p_co[3 * i] = bx + drop * sw_ang
                p_co[3 * i + 1] = by + drop * sw_ang * 0.45
            pulley.data.vertices.foreach_set("co", p_co)
            pulley.data.update()

        # Oak canopy soft woodland breeze
        if canopy and canopy_base is not None:
            c_co = canopy_base.copy()
            for i in range(len(canopy_base) // 3):
                bx, by, bz = canopy_base[3 * i], canopy_base[3 * i + 1], canopy_base[3 * i + 2]
                sw = 0.065 * math.sin(t * 1.9 + bx * 0.55 + bz * 0.45)
                c_co[3 * i] = bx + sw
                c_co[3 * i + 1] = by + sw * 0.5
            canopy.data.vertices.foreach_set("co", c_co)
            canopy.data.update()

        # Gentle bunting & fairy lantern breeze
        if bunting and bunting_base is not None:
            bu_co = bunting_base.copy()
            for i in range(len(bunting_base) // 3):
                bx, by, bz = bunting_base[3 * i], bunting_base[3 * i + 1], bunting_base[3 * i + 2]
                sw = 0.042 * math.sin(t * 2.5 + bx * 0.8 + bz * 0.5)
                bu_co[3 * i] = bx + sw
                bu_co[3 * i + 1] = by + sw * 0.6
            bunting.data.vertices.foreach_set("co", bu_co)
            bunting.data.update()

        # Gentle suspension bridge sway (pinned cleanly at both ends x=3.35 & x=5.48!)
        if bridge and bridge_base is not None:
            br_co = bridge_base.copy()
            for i in range(len(bridge_base) // 3):
                bx, by, bz = bridge_base[3 * i], bridge_base[3 * i + 1], bridge_base[3 * i + 2]
                span_u = max(0.0, min(1.0, (bx - 3.35) / 2.13))
                env = math.sin(span_u * math.pi)
                br_co[3 * i + 1] = by + 0.048 * env * math.sin(t * 2.2)
                br_co[3 * i + 2] = bz + 0.025 * env * math.cos(t * 2.2)
            bridge.data.vertices.foreach_set("co", br_co)
            bridge.data.update()

        # Lively brick-oven wood fire flicker + warm lanterns
        if l_oven:
            l_oven.data.energy = oven_e0 * (1.0 + 0.24 * math.sin(t * 9.5) + 0.14 * math.cos(t * 15.8))
        for idx, (lo, e0) in enumerate(fairy_lights):
            lo.data.energy = e0 * (1.0 + 0.11 * math.sin(t * 3.4 + idx * 1.4))

    return update


SETUP_MAP = {
    "12_book":     setup_12_book,
    "13_suitcase": setup_13_suitcase,
    "14_metro":    setup_14_metro,
    "15_iceberg":  setup_15_iceberg,
    "16_viaduct":  setup_16_viaduct,
    "17_tree":     setup_17_tree,
}


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--scene", required=True, choices=list(BLEND_MAP.keys()))
    p.add_argument("--mode", default="preview", choices=["preview", "full"])
    p.add_argument("--frames", type=int, default=105)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--samples", type=int, default=36)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=0)
    return p.parse_args(argv)


def main():
    args = parse_args()
    blend_path = BLEND_MAP[args.scene]
    print(f"[Open] {blend_path}")
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    if args.mode == "preview":
        rx, ry, spp = 540, 720, 24
        out_dir = os.path.join(BASE_DIR, "preview_s3_3x4", args.scene)
        frame_list = [1, (args.frames + 1) // 2, args.frames]
    else:
        rx, ry, spp = 1080, 1440, args.samples
        out_dir = os.path.join(BASE_DIR, "frames_s3_3x4", args.scene)
        end_f = args.end if args.end > 0 else args.frames
        frame_list = list(range(args.start, end_f + 1))

    configure_optix_vertical(res_x=rx, res_y=ry, samples=spp, persistent=True)
    updater = SETUP_MAP[args.scene](args.frames, args.fps)

    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    t0 = time.time()
    for idx, f in enumerate(frame_list, 1):
        scene.frame_set(f)
        updater(f)
        bpy.context.view_layer.update()
        out_path = os.path.join(out_dir, f"frame_{f:04d}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        if args.mode == "full":
            time.sleep(0.10)
        if idx == 1 or idx % 15 == 0 or idx == len(frame_list):
            dt = time.time() - t0
            rate = dt / idx
            eta = rate * (len(frame_list) - idx)
            print(f"[{args.scene}] {idx}/{len(frame_list)} (frame {f:04d}) | elapsed={dt:.1f}s | avg={rate:.2f}s/f | ETA={eta:.1f}s", flush=True)


if __name__ == "__main__":
    main()
