"""Floor 1 Glowing Brick-Oven Bakery, Hobbit Doorway & Signboard,
Winding 2-Flight Spiral Wooden Staircase, Floor 2 Tree-Hollow Tea Lounge,
and Floor 3 Baker's Skylight Attic Loft for Diorama #17.
"""
import math
import random
import bmesh
from mathutils import Vector, Matrix, Euler

from mesh_utils import (
    link_mesh_object,
    add_box,
    add_cylinder,
    add_uv_sphere,
    add_icosphere,
    add_swept_tube,
    add_textured_sign_board,
    add_torus_ring,
)
from giant_tree_shell import (
    Z_FLOOR1,
    Z_FLOOR2,
    Z_FLOOR3,
    trunk_center_xy,
    trunk_radii,
)


def _add_baguette(bm, pos, rot_z=0.0, rot_x=0.0, rot_y=0.0, length=0.42, rad=0.045, mat_idx=0):
    """Sculpted crusty golden baguette with diagonal baker's score ridges."""
    xform = Matrix.Translation(Vector(pos)) @ Euler((rot_x, rot_y, rot_z), 'XYZ').to_matrix().to_4x4()
    pts = []
    rads = []
    for i in range(9):
        t = i / 8.0
        x = (t - 0.5) * length
        # Tapered ends + slight score ripples
        profile = math.sin(t * math.pi) ** 0.45
        ripple = 1.0 + 0.08 * math.sin(t * math.pi * 6.0)
        pts.append(xform @ Vector((x, 0.0, 0.0)))
        rads.append(max(0.008, rad * profile * ripple))
    add_swept_tube(bm, pts, rads, segments=10, mat_idx=mat_idx, smooth=True)


def _add_croissant(bm, pos, rot_z=0.0, scale=1.0, mat_idx=1):
    """Sculpted curved flaky multi-lobe crescent croissant."""
    xform = Matrix.Translation(Vector(pos)) @ Euler((0.0, 0.0, rot_z), 'XYZ').to_matrix().to_4x4()
    pts = []
    rads = []
    for i in range(11):
        t = i / 10.0
        ang = (t - 0.5) * 2.15  # crescent arc
        arc_r = 0.085 * scale
        p = Vector((arc_r * math.sin(ang), arc_r * (math.cos(ang) - 0.75), 0.025 * scale * math.sin(t * math.pi)))
        pts.append(xform @ p)
        # Plump middle tapering to crisp pointed horns, with folded pastry segments
        seg_bump = 1.0 + 0.14 * abs(math.sin(t * math.pi * 5.0))
        r = (0.042 * scale) * (0.28 + 0.82 * math.sin(t * math.pi)) * seg_bump
        rads.append(r)
    add_swept_tube(bm, pts, rads, segments=10, mat_idx=mat_idx, smooth=True)


def _add_brioche_braid(bm, pos, rot_z=0.0, scale=1.0, mat_idx=2):
    """Braided golden glazed brioche loaf built from 3 intertwined pastry strands."""
    xform = Matrix.Translation(Vector(pos)) @ Euler((0.0, 0.0, rot_z), 'XYZ').to_matrix().to_4x4()
    length = 0.28 * scale
    for strand in range(3):
        phase = strand * (2.0 * math.pi / 3.0)
        pts = []
        rads = []
        for i in range(12):
            t = i / 11.0
            x = (t - 0.5) * length
            y = 0.026 * scale * math.sin(t * math.pi * 3.0 + phase)
            z = 0.032 * scale + 0.016 * scale * math.cos(t * math.pi * 3.0 + phase)
            pts.append(xform @ Vector((x, y, z)))
            rads.append(0.025 * scale * (0.55 + 0.45 * math.sin(t * math.pi)))
        add_swept_tube(bm, pts, rads, segments=8, mat_idx=mat_idx, smooth=True)


def _add_boule_loaf(bm, pos, rad=0.13, mat_idx=0):
    """Round artisan sourdough boule loaf with raised baked top."""
    p = Vector(pos)
    add_uv_sphere(bm, center=p + Vector((0, 0, rad * 0.48)), radius=(rad, rad * 0.96, rad * 0.62), u_seg=16, v_seg=10, mat_idx=mat_idx, smooth=True)
    # Subtle crust score ridges on top
    add_box(bm, center=p + Vector((0, 0, rad * 1.06)), size=(rad * 1.1, 0.016, 0.016), rot=(0, 0, 0.4), mat_idx=mat_idx, smooth=True)
    add_box(bm, center=p + Vector((0, 0, rad * 1.06)), size=(rad * 1.1, 0.016, 0.016), rot=(0, 0, -1.1), mat_idx=mat_idx, smooth=True)


def _add_flour_sack(bm, base_pos, scale=1.0, rot_z=0.0, mat_burlap=4, mat_rope=5):
    """Plump rustic tied burlap flour sack."""
    p = Vector(base_pos)
    # Plump lower belly
    add_uv_sphere(
        bm, center=p + Vector((0, 0, 0.21 * scale)),
        radius=(0.20 * scale, 0.17 * scale, 0.23 * scale),
        u_seg=14, v_seg=10, rot=(0.06, -0.04, rot_z), mat_idx=mat_burlap, smooth=True
    )
    # Cinched neck + flared ruffled top
    add_cylinder(bm, p + Vector((0, 0, 0.39 * scale)), p + Vector((0, 0, 0.45 * scale)), 0.095 * scale, 0.065 * scale, segments=12, mat_idx=mat_burlap)
    add_cylinder(bm, p + Vector((0, 0, 0.44 * scale)), p + Vector((0, 0, 0.53 * scale)), 0.065 * scale, 0.135 * scale, segments=12, mat_idx=mat_burlap)
    # Twine tie collar
    add_torus_ring(bm, p + Vector((0, 0, 0.43 * scale)), 0.072 * scale, 0.016 * scale, maj_seg=16, min_seg=6, mat_idx=mat_rope)


def _add_pendant_lamp(bm, ceiling_pos, drop_len=0.45, mat_brass=6, mat_iron=7, mat_glow=8):
    """Vintage warm brass dome pendant lamp hanging on cord."""
    cp = Vector(ceiling_pos)
    bot = cp - Vector((0, 0, drop_len))
    # Ceiling rosette & dark drop cord
    add_cylinder(bm, cp, cp - Vector((0, 0, 0.04)), 0.06, 0.04, segments=12, mat_idx=mat_brass)
    add_cylinder(bm, cp - Vector((0, 0, 0.04)), bot + Vector((0, 0, 0.12)), 0.012, 0.012, segments=8, mat_idx=mat_iron)
    # Flared brass dome shade
    add_cylinder(bm, bot + Vector((0, 0, 0.14)), bot + Vector((0, 0, 0.02)), 0.055, 0.19, segments=18, mat_idx=mat_brass)
    add_torus_ring(bm, bot + Vector((0, 0, 0.02)), 0.19, 0.014, maj_seg=18, min_seg=6, mat_idx=mat_brass)
    # Glowing warm bulb globe
    add_uv_sphere(bm, center=bot + Vector((0, 0, 0.01)), radius=0.075, u_seg=14, v_seg=10, mat_idx=mat_glow, smooth=True)


def build_hobbit_door_and_signboard(M):
    """Build:
    1) Hobbit-style arched timber doorway on left root-flank + wooden delivery crate of golden baguettes
    2) Prominent hanging signboard ('橡树面包房 · OAK TREE BAKERY') on scrolled wrought-iron branch bracket
    """
    # --- 1. Hobbit Doorway & Baguette Delivery Crate ---
    bm = bmesh.new()
    # Materials: 0=bark, 1=honey_wood, 2=walnut, 3=stone_warm, 4=iron, 5=brass,
    #            6=window_warm, 7=bread, 8=linen, 9=wicker

    # Positioned cleanly on left-front root cheek facing front-left (-36 deg) — 100% UNOBSTRUCTED!
    door_pos = Vector((-2.48, -1.28, Z_FLOOR1 - 0.08))
    door_yaw = math.radians(-34.0)  # local -Y faces front-left toward hero & close1!
    xform = Matrix.Translation(door_pos) @ Euler((0.0, 0.0, door_yaw), 'XYZ').to_matrix().to_4x4()

    def D(v):
        return xform @ Vector(v)

    # Projecting sculpted gnarly bark door hood & arched stone surround
    hood_pts = []
    hood_rads = []
    for i in range(13):
        t = i / 12.0
        ang = math.pi * t  # 0 to pi arch
        lx = 0.62 * math.cos(ang)
        lz = 0.56 + 0.66 * math.sin(ang)
        if i == 0 or i == 12:
            lz = 0.02
        hood_pts.append(D((lx, -0.18, lz)))
        hood_rads.append(0.20 + 0.04 * math.sin(t * math.pi))
    add_swept_tube(bm, hood_pts, hood_rads, segments=10, mat_idx=0, smooth=True, furrow_amp=0.14)

    # Inner arched fieldstone jamb surround
    stone_pts = []
    for i in range(13):
        t = i / 12.0
        ang = math.pi * t
        lx = 0.48 * math.cos(ang)
        lz = 0.56 + 0.52 * math.sin(ang) if 0 < i < 12 else 0.02
        stone_pts.append(D((lx, -0.10, lz)))
    add_swept_tube(bm, stone_pts, 0.11, segments=8, mat_idx=3, smooth=False)

    # Welcoming stone threshold step
    add_box(bm, center=D((0.0, -0.24, -0.03)), size=(1.15, 0.55, 0.12), rot=(0, 0, door_yaw), mat_idx=3, smooth=False, bevel=0.02)

    # Rounded Hobbit planked timber door (vertical planks arched at top)
    n_planks = 7
    door_w = 0.86
    for i in range(n_planks):
        lx = -door_w * 0.5 + (i + 0.5) * (door_w / n_planks)
        arch_h = 0.56 + math.sqrt(max(0.01, 0.46 ** 2 - lx ** 2))
        add_box(
            bm, center=D((lx, -0.02, arch_h * 0.5)),
            size=(door_w / n_planks - 0.014, 0.09, arch_h),
            rot=(0, 0, door_yaw), mat_idx=1, smooth=False, bevel=0.008
        )
    # Dark walnut curved cross braces & door frame trim
    add_box(bm, center=D((0.0, -0.07, 0.25)), size=(0.82, 0.04, 0.07), rot=(0, 0, door_yaw), mat_idx=2)
    add_box(bm, center=D((0.0, -0.07, 0.72)), size=(0.76, 0.04, 0.07), rot=(0, 0, door_yaw), mat_idx=2)

    # Wrought-iron decorative strap hinges & central brass ring knob
    for hz in (0.25, 0.72):
        add_box(bm, center=D((-0.24, -0.095, hz)), size=(0.34, 0.02, 0.045), rot=(0, 0, door_yaw), mat_idx=4)
    add_torus_ring(bm, D((0.26, -0.11, 0.50)), 0.055, 0.014, maj_seg=14, min_seg=6, rot=(math.pi * 0.5, 0.0, door_yaw), mat_idx=5)
    add_uv_sphere(bm, center=D((0.26, -0.09, 0.54)), radius=0.032, u_seg=10, v_seg=8, mat_idx=5)

    # Charming glowing round peephole window in upper Hobbit door!
    add_cylinder(bm, D((0.0, -0.09, 0.82)), D((0.0, 0.04, 0.82)), 0.13, 0.13, segments=18, mat_idx=6)
    add_torus_ring(bm, D((0.0, -0.09, 0.82)), 0.135, 0.024, maj_seg=18, min_seg=8, rot=(math.pi * 0.5, 0.0, door_yaw), mat_idx=2)
    # Tiny cross mullions on peephole
    add_box(bm, center=D((0.0, -0.10, 0.82)), size=(0.25, 0.018, 0.018), rot=(0, 0, door_yaw), mat_idx=4)
    add_box(bm, center=D((0.0, -0.10, 0.82)), size=(0.018, 0.018, 0.25), rot=(0, 0, door_yaw), mat_idx=4)

    # Tiny wooden delivery crate overflowing with golden baguettes beside the Hobbit doorstep!
    crate_c = Vector((-2.08, -2.26, 0.22))
    cyaw = math.radians(22.0)
    cxform = Matrix.Translation(crate_c) @ Euler((0.0, 0.0, cyaw), 'XYZ').to_matrix().to_4x4()
    # Bottom board & corner posts
    add_box(bm, center=cxform @ Vector((0, 0, 0.02)), size=(0.56, 0.40, 0.04), rot=(0, 0, cyaw), mat_idx=1)
    for sx in (-0.25, 0.25):
        for sy in (-0.17, 0.17):
            add_box(bm, center=cxform @ Vector((sx, sy, 0.18)), size=(0.05, 0.05, 0.34), rot=(0, 0, cyaw), mat_idx=2)
    # Slatted crate sides
    for sz in (0.10, 0.22, 0.33):
        add_box(bm, center=cxform @ Vector((0, -0.19, sz)), size=(0.58, 0.025, 0.075), rot=(0, 0, cyaw), mat_idx=1)
        add_box(bm, center=cxform @ Vector((0, +0.19, sz)), size=(0.58, 0.025, 0.075), rot=(0, 0, cyaw), mat_idx=1)
        add_box(bm, center=cxform @ Vector((-0.28, 0, sz)), size=(0.025, 0.40, 0.075), rot=(0, 0, cyaw), mat_idx=1)
        add_box(bm, center=cxform @ Vector((+0.28, 0, sz)), size=(0.025, 0.40, 0.075), rot=(0, 0, cyaw), mat_idx=1)
    # Linen cloth lining peeking over rim
    add_box(bm, center=cxform @ Vector((0.02, -0.19, 0.34)), size=(0.30, 0.06, 0.12), rot=(0.15, 0.0, cyaw), mat_idx=8, smooth=True, bevel=0.015)
    # 6 crusty golden baguettes poking enthusiastically out of the crate!
    bag_offsets = [
        (-0.16, -0.05, 0.36, 0.28, 0.42, 0.2),
        (-0.07,  0.04, 0.39, -0.22, 0.55, -0.1),
        ( 0.02, -0.06, 0.40, 0.18, 0.48, 0.3),
        ( 0.11,  0.03, 0.38, -0.15, 0.62, -0.2),
        ( 0.18, -0.04, 0.35, 0.30, 0.38, 0.1),
        (-0.02,  0.08, 0.36, -0.35, 0.52, 0.25),
    ]
    for bx, by, bz, rx, ry, rz in bag_offsets:
        _add_baguette(
            bm, cxform @ Vector((bx, by, bz)),
            rot_x=rx, rot_y=ry + 1.15, rot_z=cyaw + rz,
            length=0.52, rad=0.046, mat_idx=7
        )

    door_obj = link_mesh_object(
        "Hobbit_Doorway_And_Crate", bm,
        [M["bark"], M["honey_wood"], M["walnut"], M["stone_warm"], M["iron"],
         M["brass"], M["window_warm"], M["bread"], M["linen"], M["wicker"]]
    )

    # --- 2. Prominent Hanging Bakery Signboard ("橡树面包房 · OAK TREE BAKERY") ---
    bm_s = bmesh.new()
    # Materials: 0=walnut, 1=sign_bakery, 2=iron, 3=brass
    sign_c = Vector((-2.28, -1.62, 2.74))
    sign_yaw = math.radians(-18.0)  # Faces front-left squarely toward hero & close1!
    sxform = Matrix.Translation(sign_c) @ Euler((0.0, 0.0, sign_yaw), 'XYZ').to_matrix().to_4x4()

    # Crisp double-sided UV-mapped sign panel (1.48m x 0.63m)
    add_textured_sign_board(
        bm_s, center=sign_c, width=1.48, height=0.63, thickness=0.075,
        yaw=sign_yaw, face_mat_idx=1, edge_mat_idx=0, double_sided=True
    )
    # Chunky carved walnut bezel rails around top/bottom/sides for 3D depth
    add_box(bm_s, center=sxform @ Vector((0, 0, +0.33)), size=(1.56, 0.11, 0.055), rot=(0, 0, sign_yaw), mat_idx=0, bevel=0.01)
    add_box(bm_s, center=sxform @ Vector((0, 0, -0.33)), size=(1.56, 0.11, 0.055), rot=(0, 0, sign_yaw), mat_idx=0, bevel=0.01)
    add_box(bm_s, center=sxform @ Vector((-0.76, 0, 0)), size=(0.055, 0.11, 0.68), rot=(0, 0, sign_yaw), mat_idx=0, bevel=0.01)
    add_box(bm_s, center=sxform @ Vector((+0.76, 0, 0)), size=(0.055, 0.11, 0.68), rot=(0, 0, sign_yaw), mat_idx=0, bevel=0.01)

    # Scrolled wrought-iron hanging bracket anchored cleanly into left trunk bark
    bar_left = sxform @ Vector((-0.82, 0.0, 0.56))
    bar_right = sxform @ Vector((+0.86, 0.0, 0.56))
    wall_anchor = Vector((-2.35, -0.62, 3.30))
    add_swept_tube(bm_s, [wall_anchor, bar_right, bar_left], [0.036, 0.030, 0.026], segments=8, mat_idx=2, smooth=True)
    # Lower curved diagonal iron brace into bark
    brace_wall = Vector((-2.36, -0.64, 2.75))
    brace_mid = (brace_wall + sxform @ Vector((0.35, 0.0, 0.55))) * 0.5 + Vector((-0.05, -0.10, -0.10))
    add_swept_tube(bm_s, [brace_wall, brace_mid, sxform @ Vector((0.35, 0.0, 0.55))], 0.022, segments=8, mat_idx=2)
    # Decorative wrought-iron curl finial on left tip
    curl_pts = []
    for k in range(12):
        t = k / 11.0
        a = t * 4.5
        r_c = 0.11 * (1.0 - 0.65 * t)
        curl_pts.append(sxform @ Vector((-0.82 - 0.08 + r_c * math.cos(a), 0.0, 0.56 + 0.06 + r_c * math.sin(a))))
    add_swept_tube(bm_s, curl_pts, 0.018, segments=6, mat_idx=2)

    # Twin iron hanging chains & brass rings connecting bar -> sign top
    for hx in (-0.50, +0.50):
        p_top = sxform @ Vector((hx, 0.0, 0.55))
        p_bot = sxform @ Vector((hx, 0.0, 0.35))
        add_cylinder(bm_s, p_top, p_bot, 0.014, 0.014, segments=8, mat_idx=2)
        add_torus_ring(bm_s, p_bot + Vector((0, 0, 0.03)), 0.032, 0.010, maj_seg=12, min_seg=6, mat_idx=3)
        add_torus_ring(bm_s, p_top - Vector((0, 0, 0.02)), 0.032, 0.010, maj_seg=12, min_seg=6, mat_idx=3)

    sign_obj = link_mesh_object(
        "Oak_Bakery_Signboard", bm_s,
        [M["walnut"], M["sign_bakery"], M["iron"], M["brass"]]
    )
    return door_obj, sign_obj


def build_floor1_bakery(M):
    """Build Floor 1 Glowing Brick-Oven Forest Bakery:
    - Domed Stone & Red-Brick Wood-Fired Bakery Oven with blazing hearth fire, embers, logs & baker's peel + boule
    - Curved Oak Bakery Counter with glass display cloche, chalkboard menu & abundant sculpted breads/pastries
    - Curved tiered bread shelves with loaves, wicker baskets, ceramic jars, burlap flour sacks, warm rug & pendant lamps
    """
    bm = bmesh.new()
    # Materials list:
    # 0=bread, 1=croissant, 2=brioche, 3=wicker, 4=burlap, 5=rope,
    # 6=brass, 7=iron, 8=lamp_glow, 9=stone_warm, 10=brick, 11=soot,
    # 12=ember, 13=flame, 14=honey_wood, 15=walnut, 16=glass,
    # 17=ceramic_teal, 18=ceramic_terra, 19=chalk_menu, 20=rug_warm, 21=copper

    z0 = Z_FLOOR1

    # Warm rust-red oval braided floor rug in center of Floor 1
    add_uv_sphere(bm, center=(0.05, -0.35, z0 + 0.010), radius=(1.02, 0.72, 0.015), u_seg=28, v_seg=8, mat_idx=20, smooth=True)

    # --- 1. DOMED STONE & RED-BRICK WOOD-FIRED BAKERY OVEN ---
    oven_c = Vector((-0.68, 0.88, z0))
    oven_yaw = math.radians(-22.0)  # faces front-right squarely toward hero & close1!
    oxf = Matrix.Translation(oven_c) @ Euler((0.0, 0.0, oven_yaw), 'XYZ').to_matrix().to_4x4()

    def O(v):
        return oxf @ Vector(v)

    # Rustic fieldstone lower pedestal (left/right cheeks + back, leaving firewood storage alcove in front!)
    add_box(bm, center=O((-0.52, 0.0, 0.44)), size=(0.40, 1.08, 0.88), rot=(0, 0, oven_yaw), mat_idx=9, bevel=0.03)
    add_box(bm, center=O((+0.52, 0.0, 0.44)), size=(0.40, 1.08, 0.88), rot=(0, 0, oven_yaw), mat_idx=9, bevel=0.03)
    add_box(bm, center=O((0.0, 0.34, 0.44)), size=(0.80, 0.42, 0.88), rot=(0, 0, oven_yaw), mat_idx=9, bevel=0.02)
    add_box(bm, center=O((0.0, -0.05, 0.04)), size=(1.36, 1.05, 0.08), rot=(0, 0, oven_yaw), mat_idx=9)

    # Stacked split birch/oak firewood logs tucked neatly inside the lower stone alcove!
    log_pos = [
        (-0.22, 0.14), (-0.07, 0.14), (0.08, 0.14), (0.22, 0.14),
        (-0.15, 0.27), (0.00, 0.27), (0.15, 0.27),
        (-0.08, 0.40), (0.08, 0.40), (0.00, 0.52),
    ]
    for lx, lz in log_pos:
        add_cylinder(bm, O((lx, -0.44, lz)), O((lx, 0.08, lz)), 0.068, 0.064, segments=8, mat_idx=15)

    # Thick curved fieldstone hearth counter slab (Z_local = 0.88 .. 1.02)
    add_box(bm, center=O((0.0, -0.08, 0.95)), size=(1.52, 1.24, 0.14), rot=(0, 0, oven_yaw), mat_idx=9, bevel=0.025)
    # Dark firebrick hearth floor top
    add_box(bm, center=O((0.0, 0.05, 1.03)), size=(1.15, 0.90, 0.04), rot=(0, 0, oven_yaw), mat_idx=11)

    # Iconic Domed Red-Brick Oven Vault (hemisphere shell with open front firebox tunnel!)
    vault_c = O((0.0, 0.12, 1.04))
    # Back/side solid domed brick shell
    vs_dome, _ = add_uv_sphere(
        bm, center=vault_c, radius=(0.74, 0.72, 1.08),
        u_seg=24, v_seg=14, rot=(0, 0, oven_yaw), mat_idx=10, smooth=True
    )
    # Trim bottom of dome to rest cleanly on hearth shelf & push front face back for firebox mouth
    inv_oxf = oxf.inverted()
    for v in vs_dome:
        lv = inv_oxf @ v.co
        if lv.z < 1.02:
            lv.z = 1.02
        # Carve recessed firebox mouth on front (-Y)
        if lv.y < -0.24 and abs(lv.x) < 0.36 and 1.02 < lv.z < 1.66:
            lv.y = 0.06
        v.co = oxf @ lv

    # Sculpted arched red-brick voussoir collar ring framing the open firebox mouth!
    n_vous = 11
    for i in range(n_vous):
        t = i / (n_vous - 1)
        ang = math.pi * t
        vx = 0.40 * math.cos(ang)
        vz = 1.08 + 0.54 * math.sin(ang)
        add_box(
            bm, center=O((vx, -0.46, vz)),
            size=(0.15, 0.24, 0.12),
            rot=(0.0, -ang + math.pi * 0.5, oven_yaw),
            mat_idx=10, smooth=False, bevel=0.012
        )
    # Side brick jamb pillars of firebox mouth
    for sx in (-0.42, +0.42):
        add_box(bm, center=O((sx, -0.46, 1.10)), size=(0.16, 0.24, 0.18), rot=(0, 0, oven_yaw), mat_idx=10, bevel=0.01)

    # Dark soot interior backdrop inside firebox
    add_uv_sphere(bm, center=O((0.0, 0.10, 1.32)), radius=(0.36, 0.28, 0.32), u_seg=12, v_seg=8, mat_idx=11)

    # Blazing Incandescent Ember Bed + Burning Logs + Sculpted Translucent Flame Tongues!
    add_uv_sphere(bm, center=O((0.0, -0.14, 1.08)), radius=(0.34, 0.26, 0.085), u_seg=14, v_seg=8, mat_idx=12, smooth=True)
    # Glowing fire logs crossed on embers
    add_cylinder(bm, O((-0.24, -0.22, 1.13)), O((0.20, -0.05, 1.16)), 0.048, 0.042, segments=8, mat_idx=12)
    add_cylinder(bm, O((0.22, -0.24, 1.12)), O((-0.18, -0.02, 1.18)), 0.046, 0.040, segments=8, mat_idx=12)
    # 7 licking incandescent flame tongues
    flame_specs = [
        (0.00, -0.16, 1.18, 0.11, 0.34),
        (-0.14, -0.14, 1.16, 0.085, 0.26),
        (0.14, -0.14, 1.16, 0.090, 0.28),
        (-0.06, -0.22, 1.15, 0.075, 0.24),
        (0.08, -0.22, 1.15, 0.070, 0.22),
        (-0.20, -0.18, 1.14, 0.060, 0.19),
        (0.20, -0.18, 1.14, 0.060, 0.18),
    ]
    for fx, fy, fz, fr, fh in flame_specs:
        pts = [
            O((fx, fy, fz)),
            O((fx + 0.02, fy - 0.01, fz + fh * 0.5)),
            O((fx - 0.02, fy + 0.02, fz + fh)),
        ]
        add_swept_tube(bm, pts, [fr, fr * 0.65, 0.008], segments=8, mat_idx=13, smooth=True)

    # Brick flue hood rising smoothly from oven top back into left trunk wall (connects to exterior copper chimney!)
    add_swept_tube(
        bm,
        [O((0.0, 0.05, 2.02)), O((-0.25, 0.22, 2.40)), O((-0.82, 0.45, 2.68))],
        [0.24, 0.20, 0.18], segments=12, mat_idx=10, smooth=True
    )

    # Wooden Baker's Peel resting across hearth shelf holding a freshly baked crusty boule loaf!
    peel_p0 = O((0.02, -0.46, 1.06))
    peel_p1 = O((0.46, -1.18, 1.05))
    peel_dir = (peel_p1 - peel_p0).normalized()
    peel_yaw = math.atan2(peel_dir.y, peel_dir.x)
    # Flat paddle blade
    add_box(bm, center=peel_p0, size=(0.40, 0.34, 0.024), rot=(0, 0, peel_yaw), mat_idx=14, bevel=0.008)
    # Long turned wooden handle
    add_cylinder(bm, peel_p0 + peel_dir * 0.16, peel_p1, 0.024, 0.020, segments=8, mat_idx=14)
    # Fresh steaming crusty boule loaf right on the peel paddle!
    _add_boule_loaf(bm, peel_p0 + Vector((0, 0, 0.012)), rad=0.16, mat_idx=0)

    # --- 2. CURVED OAK BAKERY COUNTER & PASTRY SHOWCASE ---
    # Sweeps gracefully across front-center-right (avoiding Floor 1 stairs at theta=-22..+46, R>1.24!)
    n_cseg = 10
    c_r_in, c_r_out = 0.72, 1.24
    c_center = Vector((0.18, 0.18, z0))
    c_a0, c_a1 = math.radians(-122.0), math.radians(-26.0)
    for i in range(n_cseg):
        t0 = i / n_cseg
        t1 = (i + 1) / n_cseg
        a_mid = c_a0 + (c_a1 - c_a0) * (t0 + t1) * 0.5
        seg_len = ((c_r_in + c_r_out) * 0.5) * abs(c_a1 - c_a0) / n_cseg + 0.03
        rmid = 0.5 * (c_r_in + c_r_out)
        px = c_center.x + rmid * math.cos(a_mid)
        py = c_center.y + rmid * math.sin(a_mid)
        yaw_s = a_mid + math.pi * 0.5
        # Walnut base plinth
        add_box(bm, center=(px, py, z0 + 0.05), size=(seg_len, 0.48, 0.10), rot=(0, 0, yaw_s), mat_idx=15)
        # Honey-oak paneled counter body
        add_box(bm, center=(px, py, z0 + 0.46), size=(seg_len, 0.46, 0.74), rot=(0, 0, yaw_s), mat_idx=14, bevel=0.01)
        # Heavy overhanging walnut oak countertop
        add_box(bm, center=(px, py, z0 + 0.86), size=(seg_len + 0.02, 0.58, 0.075), rot=(0, 0, yaw_s), mat_idx=15, bevel=0.012)
        # Vertical decorative front pilasters
        px_f = c_center.x + (c_r_out + 0.01) * math.cos(a_mid)
        py_f = c_center.y + (c_r_out + 0.01) * math.sin(a_mid)
        add_box(bm, center=(px_f, py_f, z0 + 0.46), size=(0.045, 0.045, 0.72), rot=(0, 0, yaw_s), mat_idx=15)

    # Brass customer footrail curving along front bottom of counter
    rail_pts = [
        (c_center.x + (c_r_out + 0.10) * math.cos(c_a0 + (c_a1 - c_a0) * k / 12.0),
         c_center.y + (c_r_out + 0.10) * math.sin(c_a0 + (c_a1 - c_a0) * k / 12.0),
         z0 + 0.14)
        for k in range(13)
    ]
    add_swept_tube(bm, rail_pts, 0.018, segments=8, mat_idx=6)

    # Baked Goods Showcase ON TOP of the Curved Counter (Z_top = z0 + 0.90)
    z_cnt = z0 + 0.90

    def C_pos(deg, r_off=0.98):
        a = math.radians(deg)
        return Vector((c_center.x + r_off * math.cos(a), c_center.y + r_off * math.sin(a), z_cnt))

    # Mini PIL Chalkboard Menu standing on left end of counter (-114 deg), facing front!
    menu_p = C_pos(-114.0, 0.96) + Vector((0, 0, 0.24))
    add_textured_sign_board(
        bm, center=menu_p, width=0.32, height=0.42, thickness=0.025,
        yaw=math.radians(-14.0), pitch=math.radians(-10.0),
        face_mat_idx=19, edge_mat_idx=15, double_sided=False
    )
    add_box(bm, center=menu_p + Vector((0, 0.06, -0.05)), size=(0.04, 0.16, 0.32), rot=(0.25, 0, -0.24), mat_idx=15)

    # Wicker Basket of Golden Baguettes on counter (-94 deg)
    bp1 = C_pos(-94.0, 0.98)
    add_cylinder(bm, bp1, bp1 + Vector((0, 0, 0.16)), 0.15, 0.21, segments=14, mat_idx=3)
    for bi in range(6):
        ba = math.radians(-85 + bi * 22)
        _add_baguette(
            bm, bp1 + Vector((0.055 * math.cos(ba), 0.055 * math.sin(ba), 0.27)),
            rot_x=0.35, rot_y=0.92, rot_z=ba, length=0.46, rad=0.044, mat_idx=0
        )

    # Wooden Pastry Tray with Flaky Crescent Croissants (-72 deg)
    tp1 = C_pos(-72.0, 1.00)
    add_box(bm, center=tp1 + Vector((0, 0, 0.015)), size=(0.42, 0.30, 0.025), rot=(0, 0, math.radians(18)), mat_idx=14, bevel=0.006)
    for cx_o, cy_o, crz in [(-0.10, -0.05, 0.3), (0.09, -0.05, -0.2), (-0.01, 0.07, 0.1), (0.10, 0.08, 0.5)]:
        _add_croissant(bm, tp1 + Vector((cx_o, cy_o, 0.038)), rot_z=crz, scale=1.28, mat_idx=1)

    # Glass Cloche Dome Display covering Braided Golden Brioche Loaf (-50 deg)
    gp1 = C_pos(-50.0, 0.96)
    add_cylinder(bm, gp1, gp1 + Vector((0, 0, 0.03)), 0.20, 0.21, segments=18, mat_idx=14)
    _add_brioche_braid(bm, gp1 + Vector((0, 0, 0.035)), rot_z=0.45, scale=1.25, mat_idx=2)
    # Clear glass cloche dome & brass top knob
    vs_g, _ = add_uv_sphere(bm, center=gp1 + Vector((0, 0, 0.04)), radius=(0.195, 0.195, 0.25), u_seg=18, v_seg=10, mat_idx=16, smooth=True)
    for v in vs_g:
        if v.co.z < gp1.z + 0.03:
            v.co.z = gp1.z + 0.03
    add_uv_sphere(bm, center=gp1 + Vector((0, 0, 0.30)), radius=0.028, u_seg=10, v_seg=8, mat_idx=6)

    # Additional Artisan Boule & Braided Loaf on right counter end (-33 deg)
    ep1 = C_pos(-33.0, 0.98)
    _add_boule_loaf(bm, ep1, rad=0.145, mat_idx=0)

    # --- 3. TIERED CURVED WOODEN BREAD SHELVES ALONG BACK-RIGHT INNER WALL ---
    # Theta = +52 .. +98 deg (cleanly clear of Floor 1 stairs at +14..+46 and oven at +125!)
    sh_r = 1.66
    cx1, cy1 = trunk_center_xy(1.6)
    shelf_zs = [z0 + 0.62, z0 + 1.08, z0 + 1.54, z0 + 2.00]
    for s_idx, sz in enumerate(shelf_zs):
        # Curved wooden shelf segments
        for k in range(5):
            a = math.radians(52.0 + (k + 0.5) * 9.0)
            px = cx1 + sh_r * math.cos(a)
            py = cy1 + sh_r * math.sin(a)
            add_box(bm, center=(px, py, sz), size=(0.32, 0.34, 0.045), rot=(0, 0, a + math.pi * 0.5), mat_idx=14, bevel=0.008)
        # Side wooden shelf uprights
        if s_idx == 0:
            for a_end in (50.0, 74.0, 98.0):
                ar = math.radians(a_end)
                add_box(bm, center=(cx1 + sh_r * math.cos(ar), cy1 + sh_r * math.sin(ar), z0 + 1.15), size=(0.06, 0.30, 2.25), rot=(0, 0, ar + math.pi * 0.5), mat_idx=15)

        # Populate each shelf richly with breads, baskets & ceramic jars!
        for k in range(4):
            a = math.radians(57.0 + k * 11.5)
            item_p = Vector((cx1 + (sh_r - 0.04) * math.cos(a), cy1 + (sh_r - 0.04) * math.sin(a), sz + 0.025))
            kind = (s_idx + k) % 4
            if kind == 0:
                _add_boule_loaf(bm, item_p, rad=0.11, mat_idx=0)
            elif kind == 1:
                _add_brioche_braid(bm, item_p, rot_z=a + 1.4, scale=0.88, mat_idx=2)
            elif kind == 2:
                # Glazed ceramic flour/jam jar
                jmat = 17 if (s_idx % 2 == 0) else 18
                add_uv_sphere(bm, center=item_p + Vector((0, 0, 0.11)), radius=(0.085, 0.085, 0.115), u_seg=12, v_seg=8, mat_idx=jmat)
                add_cylinder(bm, item_p + Vector((0, 0, 0.20)), item_p + Vector((0, 0, 0.25)), 0.06, 0.07, segments=12, mat_idx=jmat)
                add_cylinder(bm, item_p + Vector((0, 0, 0.25)), item_p + Vector((0, 0, 0.275)), 0.065, 0.05, segments=12, mat_idx=15)
            else:
                # Wicker bread basket with croissants
                add_cylinder(bm, item_p, item_p + Vector((0, 0, 0.09)), 0.11, 0.13, segments=12, mat_idx=3)
                _add_croissant(bm, item_p + Vector((0, 0, 0.10)), rot_z=a, scale=0.85, mat_idx=1)

    # Plump Burlap Flour Sacks on Floor 1 beside the oven and counter
    _add_flour_sack(bm, (-1.45, 0.20, z0), scale=1.08, rot_z=0.3)
    _add_flour_sack(bm, (-1.18, -0.22, z0), scale=0.88, rot_z=-0.5)
    _add_flour_sack(bm, (0.35, 1.32, z0), scale=0.95, rot_z=0.8)

    # Hanging Copper Skillets on wall beside oven
    for idx_p, (px, py, pz, pr) in enumerate([(-1.55, 0.85, z0 + 1.78, 0.15), (-1.48, 0.56, z0 + 1.56, 0.12)]):
        add_cylinder(bm, (px, py, pz), (px + 0.05, py - 0.02, pz), pr, pr, segments=16, mat_idx=21)
        add_cylinder(bm, (px, py, pz + pr), (px, py, pz + pr + 0.18), 0.015, 0.015, segments=6, mat_idx=7)

    # Two Warm Brass Dome Pendant Lamps hanging from Floor 2 underside
    _add_pendant_lamp(bm, (-0.25, -0.35, Z_FLOOR2 - 0.18), drop_len=0.46)
    _add_pendant_lamp(bm, (0.72, 0.28, Z_FLOOR2 - 0.18), drop_len=0.44)

    return link_mesh_object(
        "Floor1_Bakery_Interior", bm,
        [M["bread"], M["croissant"], M["brioche"], M["wicker"], M["burlap"], M["rope"],
         M["brass"], M["iron"], M["lamp_glow"], M["stone_warm"], M["brick"], M["soot"],
         M["ember"], M["flame"], M["honey_wood"], M["walnut"], M["glass"],
         M["ceramic_teal"], M["ceramic_terra"], M["chalk_menu"], M["rug_warm"], M["copper"]]
    )


def build_spiral_wooden_staircase(M):
    """Build the exposed winding 2-flight spiral wooden staircase physically connecting:
    Flight 1: Floor 1 (Z=0.55) -> Floor 2 (Z=3.20) sweeping up the RIGHT rim/hollow (-22 deg -> +46 deg)
    Flight 2: Floor 2 (Z=3.20) -> Floor 3 (Z=5.80) sweeping up the LEFT hollow/rim (+126 deg -> +212 deg)
    Complete with cantilevered timber treads, brackets, twig-baluster posts, and curved bent-branch handrails!
    """
    bm = bmesh.new()
    # Materials: 0=floor_oak, 1=walnut, 2=bark_dark, 3=honey_wood

    def build_flight(z_start, z_end, deg_start, deg_end, r_in, r_out, n_steps=14, outward_cantilever_arc=None):
        dz = (z_end - z_start) / n_steps
        d_deg = (deg_end - deg_start) / n_steps
        rail_outer_pts = []
        rail_inner_pts = []
        stringer_pts = []

        for i in range(n_steps):
            t = (i + 0.5) / n_steps
            z_step = z_start + (i + 1) * dz - 0.03
            deg = deg_start + (i + 0.5) * d_deg
            th = math.radians(deg)
            cx, cy = trunk_center_xy(z_step)

            # Slight picturesque cantilever outward when passing exterior cutaway rim!
            r_o_cur = r_out
            if outward_cantilever_arc is not None:
                a0, a1 = outward_cantilever_arc
                if a0 <= deg <= a1:
                    r_o_cur = r_out + 0.24

            r_mid = 0.5 * (r_in + r_o_cur)
            tread_w = r_o_cur - r_in
            tread_d = max(0.24, r_mid * abs(math.radians(d_deg)) * 1.25)

            px = cx + r_mid * math.cos(th)
            py = cy + r_mid * math.sin(th)
            # Chunky hand-hewn oak stair tread
            add_box(
                bm, center=(px, py, z_step),
                size=(tread_w, tread_d, 0.065),
                rot=(0.0, 0.0, th), mat_idx=0, smooth=False, bevel=0.010
            )
            # Carved triangular underside timber bracket
            add_box(
                bm, center=(cx + (r_mid + 0.05) * math.cos(th), cy + (r_mid + 0.05) * math.sin(th), z_step - 0.075),
                size=(tread_w * 0.72, 0.06, 0.085),
                rot=(0.0, 0.0, th), mat_idx=1, smooth=False
            )

            # Stringer curve
            stringer_pts.append((cx + r_mid * math.cos(th), cy + r_mid * math.sin(th), z_step - 0.11))

            # Outer twig baluster post + handrail point
            p_out_base = Vector((cx + (r_o_cur - 0.05) * math.cos(th), cy + (r_o_cur - 0.05) * math.sin(th), z_step + 0.02))
            p_out_top = p_out_base + Vector((0, 0, 0.78))
            rail_outer_pts.append(p_out_top)

            # Inner baluster post + handrail point
            p_in_base = Vector((cx + (r_in + 0.04) * math.cos(th), cy + (r_in + 0.04) * math.sin(th), z_step + 0.02))
            p_in_top = p_in_base + Vector((0, 0, 0.76))
            rail_inner_pts.append(p_in_top)

            # Organic slightly crooked twig balusters every step (outer) and every 2nd step (inner)
            mid_o = (p_out_base + p_out_top) * 0.5 + Vector((0.02 * math.sin(i * 1.7), 0.02 * math.cos(i * 1.3), 0.0))
            add_swept_tube(bm, [p_out_base, mid_o, p_out_top], [0.026, 0.022, 0.024], segments=6, mat_idx=2, smooth=True)
            if i % 2 == 0 or i == n_steps - 1:
                mid_i = (p_in_base + p_in_top) * 0.5 + Vector((0.015 * math.cos(i * 1.5), 0.015 * math.sin(i * 1.5), 0.0))
                add_swept_tube(bm, [p_in_base, mid_i, p_in_top], [0.024, 0.020, 0.022], segments=6, mat_idx=2, smooth=True)

        # Continuous sweeping curved wooden stringer + bent-branch handrails!
        add_swept_tube(bm, stringer_pts, 0.075, segments=8, mat_idx=1, smooth=True)
        add_swept_tube(bm, rail_outer_pts, 0.042, segments=8, mat_idx=2, smooth=True, furrow_amp=0.08)
        add_swept_tube(bm, rail_inner_pts, 0.036, segments=8, mat_idx=3, smooth=True)

        # Carved newel post caps at bottom and top
        for p_end in (rail_outer_pts[0], rail_outer_pts[-1], rail_inner_pts[0], rail_inner_pts[-1]):
            add_uv_sphere(bm, center=p_end + Vector((0, 0, 0.04)), radius=0.055, u_seg=10, v_seg=8, mat_idx=1)

    # Flight 1: Floor 1 -> Floor 2 along RIGHT rim (-22 deg -> +46 deg)
    # Cantilevers charmingly outside the right cutaway rim between -22 and +8 deg!
    build_flight(
        Z_FLOOR1, Z_FLOOR2, deg_start=-22.0, deg_end=46.0,
        r_in=1.26, r_out=1.94, n_steps=14, outward_cantilever_arc=(-24.0, 10.0)
    )

    # Flight 2: Floor 2 -> Floor 3 along LEFT hollow/rim (+126 deg -> +210 deg = -150 deg)
    # Steps partially out along left cutaway rim between +188 and +212 deg!
    build_flight(
        Z_FLOOR2, Z_FLOOR3, deg_start=126.0, deg_end=210.0,
        r_in=1.18, r_out=1.84, n_steps=14, outward_cantilever_arc=(188.0, 214.0)
    )

    return link_mesh_object(
        "Spiral_Wooden_Staircase", bm,
        [M["floor_oak"], M["walnut"], M["bark_dark"], M["honey_wood"]]
    )


def _add_arched_leaded_window(bm, pos, yaw, width=0.72, height=1.08, mat_frame=1, mat_glass=9, mat_iron=4):
    """Curved arched storybook leaded-glass window set into trunk bark."""
    xf = Matrix.Translation(Vector(pos)) @ Euler((0.0, 0.0, yaw), 'XYZ').to_matrix().to_4x4()

    def W(v):
        return xf @ Vector(v)

    hw = width * 0.5
    rect_h = height * 0.62
    arch_r = hw

    # Glowing amber glass backing (rect + arched dome)
    add_box(bm, center=W((0, 0, rect_h * 0.5)), size=(width - 0.06, 0.04, rect_h), rot=(0, 0, yaw), mat_idx=mat_glass)
    add_cylinder(bm, W((0, -0.02, rect_h)), W((0, 0.02, rect_h)), arch_r - 0.03, arch_r - 0.03, segments=16, mat_idx=mat_glass)

    # Thick curved wooden outer arch frame
    arch_pts = [W((-hw, -0.04, 0.0))]
    for i in range(11):
        ang = math.pi * (1.0 - i / 10.0)
        arch_pts.append(W((hw * math.cos(ang), -0.04, rect_h + arch_r * math.sin(ang))))
    arch_pts.append(W((+hw, -0.04, 0.0)))
    add_swept_tube(bm, arch_pts, 0.055, segments=8, mat_idx=mat_frame)
    # Chunky curved wooden windowsill
    add_box(bm, center=W((0, -0.07, -0.02)), size=(width + 0.16, 0.18, 0.06), rot=(0, 0, yaw), mat_idx=mat_frame, bevel=0.01)

    # Leaded-glass diamond/cross iron mullions
    add_box(bm, center=W((0, -0.03, height * 0.45)), size=(0.022, 0.025, height * 0.88), rot=(0, 0, yaw), mat_idx=mat_iron)
    for hz in (rect_h * 0.48, rect_h):
        add_box(bm, center=W((0, -0.03, hz)), size=(width - 0.06, 0.025, 0.022), rot=(0, 0, yaw), mat_idx=mat_iron)
    # Diagonal diamond lead bars
    for sign in (-1, 1):
        add_cylinder(bm, W((-hw * 0.8, -0.03, rect_h * 0.15)), W((+hw * 0.8, -0.03, rect_h * 0.92)), 0.010, 0.010, segments=6, mat_idx=mat_iron)
        add_cylinder(bm, W((+hw * 0.8, -0.03, rect_h * 0.15)), W((-hw * 0.8, -0.03, rect_h * 0.92)), 0.010, 0.010, segments=6, mat_idx=mat_iron)


def build_floor2_tea_lounge(M):
    """Build Floor 2 Cozy Tree-Hollow Tea Lounge interior:
    - Arched leaded-glass bark windows (2 inside back wall + 1 exterior left-front bark cheek)
    - Interior coffee & tea bar with antique brass samovar, tiered cake stand, teapots & mugs
    - Cozy cushioned corner bench, miniature interior table, shelves & warm brass pendant lamps
    """
    bm = bmesh.new()
    # Materials: 0=honey_wood, 1=walnut, 2=brass, 3=porcelain, 4=iron, 5=lamp_glow,
    #            6=cake_sponge, 7=cake_icing, 8=berry, 9=window_warm, 10=ceramic_teal,
    #            11=rug_warm, 12=bunt_sage, 13=linen, 14=bark

    z0 = Z_FLOOR2
    cx2, cy2 = trunk_center_xy(z0 + 1.2)

    # Cozy braided oval rug in lounge center
    add_uv_sphere(bm, center=(0.05, -0.18, z0 + 0.010), radius=(0.92, 0.68, 0.014), u_seg=24, v_seg=8, mat_idx=11, smooth=True)

    # --- 1. Curved Arched Leaded-Glass Bark Windows ---
    # Back-left interior window (+104 deg) & Back-right interior window (+64 deg)
    for w_deg in (102.0, 64.0):
        th = math.radians(w_deg)
        wx = cx2 + 1.84 * math.cos(th)
        wy = cy2 + 1.84 * math.sin(th)
        # Local -Y should point INWARD toward room center -> yaw = th + pi/2
        _add_arched_leaded_window(bm, (wx, wy, z0 + 0.72), yaw=th + math.pi * 0.5, width=0.68, height=1.08)

    # Exterior arched leaded-glass bark window on protruding Floor 2 left-front bark cheek (-154 deg)
    th_ext = math.radians(-154.0)
    ro2, _ = trunk_radii(z0 + 1.2)
    wx_e = cx2 + (ro2 - 0.04) * math.cos(th_ext)
    wy_e = cy2 + (ro2 - 0.04) * math.sin(th_ext)
    # Local -Y points OUTWARD along th_ext -> yaw = th_ext + pi/2? Let's verify:
    # Local (0, -1) rotated by yaw gives (+sin(yaw), -cos(yaw)). We want (cos(th_ext), sin(th_ext)).
    # sin(yaw)=cos(th_ext), -cos(yaw)=sin(th_ext) => yaw = th_ext + pi/2!
    _add_arched_leaded_window(bm, (wx_e, wy_e, z0 + 0.76), yaw=th_ext + math.pi * 0.5, width=0.68, height=1.05)

    # --- 2. Cozy Interior Coffee & Tea Counter (center-back) ---
    bar_c = Vector((0.05, 0.85, z0))
    bar_yaw = math.radians(-6.0)
    bxf = Matrix.Translation(bar_c) @ Euler((0, 0, bar_yaw), 'XYZ').to_matrix().to_4x4()

    def B(v):
        return bxf @ Vector(v)

    # Main tea bar cabinet + overhanging oak counter
    add_box(bm, center=B((0.0, 0.0, 0.44)), size=(1.55, 0.52, 0.86), rot=(0, 0, bar_yaw), mat_idx=0, bevel=0.015)
    add_box(bm, center=B((0.0, -0.03, 0.89)), size=(1.66, 0.62, 0.07), rot=(0, 0, bar_yaw), mat_idx=1, bevel=0.012)
    # Decorative panel trim on front of bar
    for px in (-0.48, 0.0, 0.48):
        add_box(bm, center=B((px, -0.27, 0.44)), size=(0.36, 0.03, 0.62), rot=(0, 0, bar_yaw), mat_idx=1, bevel=0.008)

    # Gleaming Antique Brass Samovar / Espresso Urn on left side of tea bar
    sam_p = B((-0.48, 0.0, 0.925))
    add_cylinder(bm, sam_p, sam_p + Vector((0, 0, 0.08)), 0.13, 0.09, segments=16, mat_idx=2)
    add_uv_sphere(bm, center=sam_p + Vector((0, 0, 0.24)), radius=(0.145, 0.145, 0.17), u_seg=16, v_seg=10, mat_idx=2)
    add_cylinder(bm, sam_p + Vector((0, 0, 0.39)), sam_p + Vector((0, 0, 0.47)), 0.085, 0.095, segments=14, mat_idx=2)
    add_uv_sphere(bm, center=sam_p + Vector((0, 0, 0.50)), radius=0.035, u_seg=10, v_seg=8, mat_idx=2)
    # Brass spout & side handles
    add_cylinder(bm, sam_p + Vector((0, -0.13, 0.20)), sam_p + Vector((0, -0.21, 0.18)), 0.018, 0.012, segments=8, mat_idx=2)
    for sx in (-0.15, 0.15):
        add_torus_ring(bm, sam_p + Vector((sx, 0, 0.26)), 0.05, 0.012, maj_seg=12, min_seg=6, rot=(0, math.pi * 0.5, 0), mat_idx=2)

    # Two-Tier Porcelain Pastry Cake Stand in center of tea bar
    cs_p = B((0.05, -0.02, 0.925))
    add_cylinder(bm, cs_p, cs_p + Vector((0, 0, 0.34)), 0.018, 0.014, segments=10, mat_idx=2)
    add_cylinder(bm, cs_p + Vector((0, 0, 0.03)), cs_p + Vector((0, 0, 0.055)), 0.19, 0.20, segments=18, mat_idx=3)
    add_cylinder(bm, cs_p + Vector((0, 0, 0.21)), cs_p + Vector((0, 0, 0.23)), 0.13, 0.14, segments=18, mat_idx=3)
    # Miniature layered berry cupcakes on both tiers
    for ang_c in range(4):
        a = ang_c * math.pi * 0.5 + 0.3
        cp = cs_p + Vector((0.105 * math.cos(a), 0.105 * math.sin(a), 0.055))
        add_cylinder(bm, cp, cp + Vector((0, 0, 0.055)), 0.042, 0.048, segments=10, mat_idx=6)
        add_uv_sphere(bm, center=cp + Vector((0, 0, 0.065)), radius=(0.048, 0.048, 0.032), u_seg=10, v_seg=6, mat_idx=7)
        add_uv_sphere(bm, center=cp + Vector((0, 0, 0.098)), radius=0.016, u_seg=8, v_seg=6, mat_idx=8)
    # Whole berry cake on top tier
    add_cylinder(bm, cs_p + Vector((0, 0, 0.23)), cs_p + Vector((0, 0, 0.31)), 0.085, 0.085, segments=14, mat_idx=6)
    add_cylinder(bm, cs_p + Vector((0, 0, 0.295)), cs_p + Vector((0, 0, 0.325)), 0.088, 0.086, segments=14, mat_idx=7)
    add_uv_sphere(bm, center=cs_p + Vector((0, 0, 0.345)), radius=0.022, u_seg=8, v_seg=6, mat_idx=8)

    # Porcelain Teapot & Stacked Cups on right end of tea bar
    tp = B((0.52, -0.02, 0.925))
    add_uv_sphere(bm, center=tp + Vector((0, 0, 0.095)), radius=(0.10, 0.10, 0.088), u_seg=14, v_seg=10, mat_idx=10)
    add_uv_sphere(bm, center=tp + Vector((0, 0, 0.195)), radius=0.024, u_seg=8, v_seg=6, mat_idx=10)
    add_cylinder(bm, tp + Vector((-0.09, 0, 0.10)), tp + Vector((-0.16, 0, 0.15)), 0.022, 0.012, segments=8, mat_idx=10)
    add_torus_ring(bm, tp + Vector((0.10, 0, 0.10)), 0.048, 0.012, maj_seg=12, min_seg=6, rot=(math.pi * 0.5, 0, 0), mat_idx=10)
    for k in range(3):
        add_cylinder(bm, B((0.36 + k * 0.08, -0.14, 0.925)), B((0.36 + k * 0.08, -0.14, 0.985)), 0.028, 0.034, segments=10, mat_idx=3)

    # --- 3. Cozy Cushioned Lounge Bench & Interior Bistro Table (left-front of Floor 2) ---
    # Positioned cleanly at (-0.65, -0.58, z0), well clear of Flight 2 stairs starting at +126 deg!
    tb_p = Vector((-0.45, -0.62, z0))
    add_cylinder(bm, tb_p, tb_p + Vector((0, 0, 0.66)), 0.055, 0.045, segments=12, mat_idx=1)
    add_cylinder(bm, tb_p, tb_p + Vector((0, 0, 0.06)), 0.24, 0.12, segments=14, mat_idx=1)
    add_cylinder(bm, tb_p + Vector((0, 0, 0.66)), tb_p + Vector((0, 0, 0.71)), 0.36, 0.36, segments=20, mat_idx=0)
    # Linen doily + teacup & slice of cake on interior table
    add_cylinder(bm, tb_p + Vector((0, 0, 0.712)), tb_p + Vector((0, 0, 0.720)), 0.24, 0.24, segments=18, mat_idx=13)
    add_cylinder(bm, tb_p + Vector((-0.08, -0.04, 0.72)), tb_p + Vector((-0.08, -0.04, 0.78)), 0.032, 0.040, segments=10, mat_idx=3)
    add_box(bm, center=tb_p + Vector((0.09, 0.02, 0.75)), size=(0.11, 0.09, 0.065), rot=(0, 0, 0.4), mat_idx=6)
    add_box(bm, center=tb_p + Vector((0.09, 0.02, 0.79)), size=(0.115, 0.095, 0.025), rot=(0, 0, 0.4), mat_idx=7)
    add_uv_sphere(bm, center=tb_p + Vector((0.09, 0.02, 0.815)), radius=0.018, u_seg=8, v_seg=6, mat_idx=8)

    # Cushioned woodland-sage armchair tucked beside left interior table
    ch_p = Vector((-1.08, -0.58, z0))
    ch_yaw = math.radians(-78.0)
    cxf = Matrix.Translation(ch_p) @ Euler((0, 0, ch_yaw), 'XYZ').to_matrix().to_4x4()
    add_box(bm, center=cxf @ Vector((0, 0, 0.36)), size=(0.50, 0.48, 0.14), rot=(0, 0, ch_yaw), mat_idx=12, smooth=True, bevel=0.04)
    add_box(bm, center=cxf @ Vector((0, 0.20, 0.66)), size=(0.50, 0.14, 0.56), rot=(0, 0, ch_yaw), mat_idx=12, smooth=True, bevel=0.04)
    for lx in (-0.20, 0.20):
        for ly in (-0.18, 0.18):
            add_cylinder(bm, cxf @ Vector((lx, ly, 0.0)), cxf @ Vector((lx, ly, 0.32)), 0.025, 0.028, segments=8, mat_idx=1)

    # Two Warm Brass Globe Pendant Lamps hanging from Floor 3 underside
    _add_pendant_lamp(bm, (-0.32, -0.25, Z_FLOOR3 - 0.16), drop_len=0.45, mat_brass=2, mat_iron=4, mat_glow=5)
    _add_pendant_lamp(bm, (0.68, 0.18, Z_FLOOR3 - 0.16), drop_len=0.42, mat_brass=2, mat_iron=4, mat_glow=5)

    return link_mesh_object(
        "Floor2_Tea_Lounge_Interior", bm,
        [M["honey_wood"], M["walnut"], M["brass"], M["porcelain"], M["iron"], M["lamp_glow"],
         M["cake_sponge"], M["cake_icing"], M["berry"], M["window_warm"], M["ceramic_teal"],
         M["rug_warm"], M["bunt_sage"], M["linen"], M["bark"]]
    )


def build_floor3_attic_loft(M):
    """Build Floor 3 Baker's Skylight Attic Loft:
    - Cozy attic bed with UV-mapped colorful PIL Patchwork Quilt & plump cream pillows
    - Miniature wooden bookshelf packed with colorful recipe books & scrolls
    - Nightstand with warm glowing brass/linen table lamp
    - Glowing arched skylight window in upper attic vault
    - Round porthole window peeking through right exterior bark wall with tiny flower box!
    """
    bm = bmesh.new()
    # Materials: 0=honey_wood, 1=walnut, 2=quilt, 3=linen, 4=brass, 5=lamp_glow,
    #            6=skylight_glow, 7=window_warm, 8=bunt_terra, 9=bunt_sage, 10=bunt_gold,
    #            11=book_navy, 12=rug_warm, 13=ceramic_terra, 14=fern, 15=iron, 16=berry

    z0 = Z_FLOOR3
    cx3, cy3 = trunk_center_xy(z0 + 1.0)

    # Warm oval braided rug in attic center
    add_uv_sphere(bm, center=(0.05, -0.22, z0 + 0.010), radius=(0.82, 0.56, 0.014), u_seg=22, v_seg=8, mat_idx=12, smooth=True)

    # --- 1. COZY ATTIC BED WITH COLORFUL PATCHWORK QUILT ---
    # Angled cleanly so the vibrant draped patchwork quilt faces hero, close2 AND alt!
    bed_c = Vector((0.46, 0.34, z0))
    bed_yaw = math.radians(-58.0)
    bxf = Matrix.Translation(bed_c) @ Euler((0, 0, bed_yaw), 'XYZ').to_matrix().to_4x4()

    def BD(v):
        return bxf @ Vector(v)

    # Carved oak bed frame, legs, arched headboard & low footboard (keeps quilt fully visible!)
    add_box(bm, center=BD((0.0, 0.0, 0.24)), size=(1.12, 1.48, 0.16), rot=(0, 0, bed_yaw), mat_idx=0, bevel=0.015)
    for sx in (-0.52, 0.52):
        for sy in (-0.70, 0.70):
            h_post = 0.90 if sy > 0 else 0.42
            add_cylinder(bm, BD((sx, sy, 0.0)), BD((sx, sy, h_post)), 0.042, 0.038, segments=10, mat_idx=1)
            add_uv_sphere(bm, center=BD((sx, sy, h_post + 0.03)), radius=0.046, u_seg=10, v_seg=8, mat_idx=1)
    # Headboard & low footboard panels
    add_box(bm, center=BD((0.0, 0.70, 0.62)), size=(1.04, 0.06, 0.52), rot=(0, 0, bed_yaw), mat_idx=0, bevel=0.015)
    add_box(bm, center=BD((0.0, -0.70, 0.30)), size=(1.04, 0.06, 0.18), rot=(0, 0, bed_yaw), mat_idx=0, bevel=0.010)

    # Soft cream linen mattress
    add_box(bm, center=BD((0.0, 0.0, 0.40)), size=(1.04, 1.36, 0.22), rot=(0, 0, bed_yaw), mat_idx=3, smooth=True, bevel=0.04)

    # Two plump cream pillows against headboard
    for px in (-0.25, 0.25):
        add_uv_sphere(
            bm, center=BD((px, 0.44, 0.56)), radius=(0.24, 0.17, 0.10),
            u_seg=14, v_seg=10, rot=(0.25, 0.0, bed_yaw + (0.08 if px < 0 else -0.08)),
            mat_idx=3, smooth=True
        )

    # Sculpted Draped Patchwork Quilt Blanket with Clean UV Mapping (mat_idx = 2 = quilt!)
    uv_layer = bm.loops.layers.uv.verify()
    nu_q, nv_q = 16, 16
    q_grid = []
    for iv in range(nv_q):
        v_frac = iv / (nv_q - 1)  # 0 at foot (-0.72), 1 at upper chest (+0.26)
        ly = -0.73 + 1.00 * v_frac
        row = []
        for iu in range(nu_q):
            u_frac = iu / (nu_q - 1)  # 0 left drape .. 1 right drape
            # Across bed top (0.14 .. 0.86) and draping gently down left/right sides!
            if u_frac < 0.14:
                side_t = (0.14 - u_frac) / 0.14
                lx = -0.54 - 0.03 * side_t
                lz = 0.525 - 0.26 * (side_t ** 1.25)
            elif u_frac > 0.86:
                side_t = (u_frac - 0.86) / 0.14
                lx = +0.54 + 0.03 * side_t
                lz = 0.525 - 0.26 * (side_t ** 1.25)
            else:
                top_u = (u_frac - 0.14) / 0.72
                lx = -0.54 + 1.08 * top_u
                # Soft quilted puffiness & gentle wave
                puff = 0.032 * math.sin(top_u * math.pi) + 0.012 * math.sin(top_u * 14.0) * math.cos(v_frac * 12.0)
                lz = 0.525 + puff
            # Front foot edge tuck
            if v_frac < 0.08:
                lz -= 0.14 * ((0.08 - v_frac) / 0.08)
            row.append(bm.verts.new(BD((lx, ly, lz))))
        q_grid.append(row)

    for iv in range(nv_q - 1):
        for iu in range(nu_q - 1):
            f = bm.faces.new((q_grid[iv][iu], q_grid[iv][iu + 1], q_grid[iv + 1][iu + 1], q_grid[iv + 1][iu]))
            f.material_index = 2
            f.smooth = True
            uvs = [
                (iu / (nu_q - 1), iv / (nv_q - 1)),
                ((iu + 1) / (nu_q - 1), iv / (nv_q - 1)),
                ((iu + 1) / (nu_q - 1), (iv + 1) / (nv_q - 1)),
                (iu / (nu_q - 1), (iv + 1) / (nv_q - 1)),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    # --- 2. NIGHTSTAND & WARM GLOWING TABLE LAMP ---
    ns_p = Vector((-0.34, 0.62, z0))
    add_cylinder(bm, ns_p, ns_p + Vector((0, 0, 0.52)), 0.19, 0.21, segments=16, mat_idx=0)
    add_cylinder(bm, ns_p + Vector((0, 0, 0.52)), ns_p + Vector((0, 0, 0.56)), 0.25, 0.25, segments=18, mat_idx=1)
    # Warm glowing brass & cream fabric table lamp
    lp = ns_p + Vector((0, 0, 0.56))
    add_cylinder(bm, lp, lp + Vector((0, 0, 0.05)), 0.09, 0.06, segments=14, mat_idx=4)
    add_cylinder(bm, lp + Vector((0, 0, 0.05)), lp + Vector((0, 0, 0.25)), 0.025, 0.020, segments=10, mat_idx=4)
    # Glowing translucent lampshade
    add_cylinder(bm, lp + Vector((0, 0, 0.20)), lp + Vector((0, 0, 0.40)), 0.15, 0.095, segments=16, mat_idx=5)
    add_torus_ring(bm, lp + Vector((0, 0, 0.20)), 0.15, 0.010, maj_seg=16, min_seg=6, mat_idx=4)
    add_torus_ring(bm, lp + Vector((0, 0, 0.40)), 0.095, 0.010, maj_seg=16, min_seg=6, mat_idx=4)

    # --- 3. MINIATURE WOODEN BOOKSHELF WITH COLORFUL RECIPE BOOKS ---
    bs_p = Vector((-0.94, 0.68, z0))
    bs_yaw = math.radians(28.0)
    bsxf = Matrix.Translation(bs_p) @ Euler((0, 0, bs_yaw), 'XYZ').to_matrix().to_4x4()

    def BS(v):
        return bsxf @ Vector(v)

    # Bookshelf carcass (width 0.78m, height 1.24m)
    add_box(bm, center=BS((-0.38, 0, 0.62)), size=(0.05, 0.30, 1.24), rot=(0, 0, bs_yaw), mat_idx=1)
    add_box(bm, center=BS((+0.38, 0, 0.62)), size=(0.05, 0.30, 1.24), rot=(0, 0, bs_yaw), mat_idx=1)
    add_box(bm, center=BS((0.0, 0.13, 0.62)), size=(0.76, 0.03, 1.24), rot=(0, 0, bs_yaw), mat_idx=0)
    for sz in (0.06, 0.38, 0.70, 1.00, 1.24):
        add_box(bm, center=BS((0.0, 0.0, sz)), size=(0.82, 0.32, 0.045), rot=(0, 0, bs_yaw), mat_idx=0, bevel=0.008)

    # Colorful miniature baking books lined neatly across shelves
    book_mats = [8, 9, 10, 11, 1, 8, 10, 9]
    rng = random.Random(303)
    for sh_idx, sz in enumerate((0.085, 0.405, 0.725)):
        bx = -0.30
        b_i = 0
        while bx < 0.27:
            bw = rng.uniform(0.042, 0.068)
            bh = rng.uniform(0.18, 0.25)
            lean = rng.uniform(-0.08, 0.08) if b_i > 4 else 0.0
            add_box(
                bm, center=BS((bx + bw * 0.5, -0.02, sz + bh * 0.5)),
                size=(bw - 0.004, 0.18, bh),
                rot=(0.0, lean, bs_yaw), mat_idx=book_mats[(sh_idx * 3 + b_i) % len(book_mats)],
                bevel=0.004
            )
            bx += bw + 0.006
            b_i += 1

    # Cute terracotta potted fern plant on top of the bookshelf
    pot_p = BS((0.12, -0.02, 1.265))
    add_cylinder(bm, pot_p, pot_p + Vector((0, 0, 0.14)), 0.065, 0.095, segments=12, mat_idx=13)
    for k in range(6):
        a = k * math.pi / 3.0
        add_uv_sphere(bm, center=pot_p + Vector((0.055 * math.cos(a), 0.055 * math.sin(a), 0.18)), radius=(0.06, 0.04, 0.05), rot=(0.4, 0, a), mat_idx=14, smooth=False)

    # --- 4. GLOWING ARCHED SKYLIGHT WINDOW IN UPPER ATTIC CEILING ---
    sky_th = math.radians(58.0)
    sky_p = Vector((cx3 + 1.05 * math.cos(sky_th), cy3 + 1.05 * math.sin(sky_th), 7.62))
    sky_rot = (math.radians(38.0), 0.0, sky_th + math.pi * 0.5)
    add_box(bm, center=sky_p, size=(0.76, 0.06, 0.62), rot=sky_rot, mat_idx=6)
    add_torus_ring(bm, sky_p, 0.36, 0.045, maj_seg=18, min_seg=6, rot=(math.radians(128.0), 0.0, sky_th + math.pi * 0.5), mat_idx=1)

    # --- 5. ROUND PORTHOLE WINDOW PEEKING THROUGH RIGHT EXTERIOR BARK ---
    # Set at theta = -2 deg on Floor 3 right bark wall (visible from hero & alt!)
    ph_th = math.radians(-2.0)
    ro3, _ = trunk_radii(z0 + 1.05)
    ph_p = Vector((cx3 + (ro3 - 0.02) * math.cos(ph_th), cy3 + (ro3 - 0.02) * math.sin(ph_th), z0 + 1.02))
    ph_yaw = ph_th + math.pi * 0.5  # local -Y points outward along ph_th!
    pxf = Matrix.Translation(ph_p) @ Euler((0, 0, ph_yaw), 'XYZ').to_matrix().to_4x4()

    # Thick protruding circular walnut porthole casing
    add_cylinder(bm, pxf @ Vector((0, 0.25, 0)), pxf @ Vector((0, -0.14, 0)), 0.36, 0.36, segments=24, mat_idx=1)
    # Glowing warm amber glass pane
    add_cylinder(bm, pxf @ Vector((0, 0.06, 0)), pxf @ Vector((0, -0.10, 0)), 0.28, 0.28, segments=22, mat_idx=7)
    # Turned wooden bevel bezel ring & brass rim
    add_torus_ring(bm, pxf @ Vector((0, -0.14, 0)), 0.33, 0.055, maj_seg=24, min_seg=8, rot=(math.pi * 0.5, 0, ph_yaw), mat_idx=0)
    add_torus_ring(bm, pxf @ Vector((0, -0.16, 0)), 0.285, 0.018, maj_seg=22, min_seg=6, rot=(math.pi * 0.5, 0, ph_yaw), mat_idx=4)
    # Cross iron mullions
    add_box(bm, center=pxf @ Vector((0, -0.12, 0)), size=(0.56, 0.024, 0.024), rot=(0, 0, ph_yaw), mat_idx=15)
    add_box(bm, center=pxf @ Vector((0, -0.12, 0)), size=(0.024, 0.024, 0.56), rot=(0, 0, ph_yaw), mat_idx=15)
    # Tiny charming flower box tucked under the round porthole!
    fb_c = pxf @ Vector((0, -0.18, -0.40))
    add_box(bm, center=fb_c, size=(0.48, 0.18, 0.13), rot=(0, 0, ph_yaw), mat_idx=0, bevel=0.01)
    for fx in (-0.16, -0.05, 0.06, 0.16):
        add_icosphere(bm, center=pxf @ Vector((fx, -0.18, -0.30)), radius=0.075, subdivisions=1, mat_idx=14, smooth=False)
        add_uv_sphere(bm, center=pxf @ Vector((fx, -0.21, -0.26)), radius=0.032, u_seg=8, v_seg=6, mat_idx=16 if fx < 0 else 10)

    return link_mesh_object(
        "Floor3_Attic_Loft_Interior", bm,
        [M["honey_wood"], M["walnut"], M["quilt"], M["linen"], M["brass"], M["lamp_glow"],
         M["skylight_glow"], M["window_warm"], M["bunt_terra"], M["bunt_sage"], M["bunt_gold"],
         M["book_navy"], M["rug_warm"], M["ceramic_terra"], M["fern"], M["iron"], M["berry"]]
    )
