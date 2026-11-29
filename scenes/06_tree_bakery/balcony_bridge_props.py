"""Floor 2 Cantilevered Circular Tea Balcony, Pulley Flour Basket Hoist,
Curved Rope-and-Plank Suspension Bridge, Red Forest Owl Mailbox ("林间邮筒"),
Crooked Copper Bakery Flue Chimney + Smoke Puffs, Bunting & Fairy Lanterns,
and Forest Fireflies for Diorama #17.

Animation-ready separate named objects created here:
- Pulley_Flour_Basket
- Suspended_Rope_Bridge
- Bakery_Chimney_Smoke
- Hanging_Bunting_And_Lanterns
- Forest_Fireflies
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
    Z_FLOOR2,
    Z_FLOOR3,
    BALCONY_CENTER,
    BALCONY_RADIUS,
    MAILBOX_PLATFORM,
    trunk_center_xy,
    trunk_radii,
)


def _add_cafe_chair(bm, pos, yaw, mat_wood=1, mat_cushion=10):
    """Charming miniature bentwood-style wooden cafe chair."""
    xf = Matrix.Translation(Vector(pos)) @ Euler((0, 0, yaw), 'XYZ').to_matrix().to_4x4()

    def P(v):
        return xf @ Vector(v)

    # Seat disc + soft cushion
    add_cylinder(bm, P((0, 0, 0.36)), P((0, 0, 0.40)), 0.18, 0.18, segments=14, mat_idx=mat_wood)
    add_uv_sphere(bm, center=P((0, 0, 0.415)), radius=(0.155, 0.155, 0.032), u_seg=12, v_seg=6, mat_idx=mat_cushion)
    # 4 splayed turned legs
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_cylinder(bm, P((sx * 0.15, sy * 0.15, 0.0)), P((sx * 0.11, sy * 0.11, 0.37)), 0.018, 0.020, segments=8, mat_idx=mat_wood)
    # Curved bentwood backrest loop
    back_pts = []
    for i in range(9):
        t = i / 8.0
        ang = math.pi * t
        lx = 0.155 * math.cos(ang)
        ly = 0.145
        lz = 0.40 + 0.36 * math.sin(ang)
        back_pts.append(P((lx, ly, lz)))
    add_swept_tube(bm, back_pts, 0.020, segments=6, mat_idx=mat_wood)
    add_cylinder(bm, P((0, 0.145, 0.40)), P((0, 0.145, 0.75)), 0.014, 0.014, segments=6, mat_idx=mat_wood)


def _add_tea_table_set(bm, pos, yaw=0.0, mat_top=0, mat_leg=1, mat_linen=4, mat_porc=5, mat_teal=6, mat_sponge=7, mat_icing=8, mat_berry=9):
    """Miniature round wood cafe table with linen doily, porcelain teapot, teacups & pastel berry cake slice."""
    p = Vector(pos)
    # Turned pedestal table
    add_cylinder(bm, p, p + Vector((0, 0, 0.05)), 0.22, 0.11, segments=14, mat_idx=mat_leg)
    add_cylinder(bm, p + Vector((0, 0, 0.05)), p + Vector((0, 0, 0.62)), 0.042, 0.036, segments=12, mat_idx=mat_leg)
    add_cylinder(bm, p + Vector((0, 0, 0.62)), p + Vector((0, 0, 0.665)), 0.34, 0.34, segments=20, mat_idx=mat_top)
    # Scalloped warm linen cloth runner/doily
    add_cylinder(bm, p + Vector((0, 0, 0.666)), p + Vector((0, 0, 0.674)), 0.23, 0.23, segments=18, mat_idx=mat_linen)

    zt = p.z + 0.675
    xf = Matrix.Translation(Vector((p.x, p.y, zt))) @ Euler((0, 0, yaw), 'XYZ').to_matrix().to_4x4()

    # Cream porcelain teapot
    tp = xf @ Vector((-0.09, 0.04, 0.0))
    add_uv_sphere(bm, center=tp + Vector((0, 0, 0.075)), radius=(0.082, 0.082, 0.070), u_seg=14, v_seg=10, mat_idx=mat_porc)
    add_uv_sphere(bm, center=tp + Vector((0, 0, 0.155)), radius=0.020, u_seg=8, v_seg=6, mat_idx=mat_porc)
    add_cylinder(bm, tp + Vector((-0.07, 0, 0.075)), tp + Vector((-0.135, 0, 0.125)), 0.018, 0.010, segments=8, mat_idx=mat_porc)
    add_torus_ring(bm, tp + Vector((0.08, 0, 0.075)), 0.038, 0.010, maj_seg=10, min_seg=6, rot=(math.pi * 0.5, 0, 0), mat_idx=mat_porc)

    # Two porcelain saucers & teacups
    for cx, cy in ((0.12, -0.09), (-0.06, -0.14)):
        cp = xf @ Vector((cx, cy, 0.0))
        add_cylinder(bm, cp, cp + Vector((0, 0, 0.012)), 0.048, 0.058, segments=12, mat_idx=mat_porc)
        add_cylinder(bm, cp + Vector((0, 0, 0.012)), cp + Vector((0, 0, 0.062)), 0.028, 0.036, segments=12, mat_idx=mat_porc)
        add_torus_ring(bm, cp + Vector((0.036, 0, 0.038)), 0.016, 0.005, maj_seg=8, min_seg=5, rot=(math.pi * 0.5, 0, 0), mat_idx=mat_porc)

    # Pastel berry cake slice on porcelain plate!
    kp = xf @ Vector((0.11, 0.09, 0.0))
    add_cylinder(bm, kp, kp + Vector((0, 0, 0.012)), 0.075, 0.082, segments=14, mat_idx=mat_porc)
    # Layered sponge + pink cream icing + tiny ruby berries
    add_box(bm, center=kp + Vector((0, 0, 0.042)), size=(0.095, 0.075, 0.055), rot=(0, 0, yaw + 0.35), mat_idx=mat_sponge)
    add_box(bm, center=kp + Vector((0, 0, 0.076)), size=(0.100, 0.080, 0.022), rot=(0, 0, yaw + 0.35), mat_idx=mat_icing)
    add_uv_sphere(bm, center=kp + Vector((0.015, 0.0, 0.098)), radius=0.018, u_seg=8, v_seg=6, mat_idx=mat_berry)
    add_uv_sphere(bm, center=kp + Vector((-0.020, 0.01, 0.095)), radius=0.015, u_seg=8, v_seg=6, mat_idx=mat_berry)


def build_floor2_cantilevered_balcony(M):
    """Build the cantilevered circular timber Tea Balcony cradled atop the living branches,
    with curved twig-and-rope balustrade, 2 miniature cafe tables, chairs, porcelain teapots & berry cake slices.
    """
    bm = bmesh.new()
    # Materials: 0=floor_oak, 1=walnut, 2=bark_dark, 3=rope, 4=linen,
    #            5=porcelain, 6=ceramic_teal, 7=cake_sponge, 8=cake_icing, 9=berry,
    #            10=bunt_terra, 11=sapwood

    bc = BALCONY_CENTER
    br = BALCONY_RADIUS

    # Circular timber plank deck + live-edge sapwood rim
    add_cylinder(bm, bc - Vector((0, 0, 0.14)), bc, br, br + 0.04, segments=32, mat_idx=11)
    add_cylinder(bm, bc - Vector((0, 0, 0.03)), bc + Vector((0, 0, 0.01)), br - 0.02, br - 0.02, segments=32, mat_idx=0)
    # Connecting deck walkway bridging seamlessly into Floor 2 right cutaway threshold
    add_box(bm, center=Vector((1.45, -1.08, bc.z - 0.06)), size=(1.55, 1.48, 0.14), rot=(0, 0, math.radians(-32)), mat_idx=0, bevel=0.01)

    # Plank seams on balcony deck
    for i in range(-4, 5):
        y_o = i * 0.24
        if abs(y_o) < br * 0.85:
            hx = math.sqrt(max(0.05, (br * 0.90) ** 2 - y_o ** 2))
            add_box(bm, center=(bc.x, bc.y + y_o, bc.z + 0.012), size=(hx * 1.9, 0.012, 0.006), mat_idx=1)

    # Curved Twig-and-Rope Balustrade around the outer arc!
    # Leave open doorway to Floor 2 interior (+115 .. +178 deg) AND open exit to Suspension Bridge (-14 .. +26 deg)!
    bal_arcs = [
        (-176.0, -16.0, 14),  # Sweeping front-left to front-right arc (prime hero sightline!)
        (28.0,   112.0, 7),   # Back-right arc
    ]
    for a0_d, a1_d, n_p in bal_arcs:
        rail_pts = []
        rope_pts = []
        for k in range(n_p):
            t = k / (n_p - 1)
            th = math.radians(a0_d + (a1_d - a0_d) * t)
            r_post = br - 0.06
            pb = Vector((bc.x + r_post * math.cos(th), bc.y + r_post * math.sin(th), bc.z))
            h = 0.86 if (k == 0 or k == n_p - 1) else 0.78
            pt = pb + Vector((0, 0, h))
            mid = (pb + pt) * 0.5 + Vector((0.02 * math.sin(k * 1.9), 0.02 * math.cos(k * 1.7), 0.0))
            rad = 0.044 if (k == 0 or k == n_p - 1) else 0.026
            add_swept_tube(bm, [pb, mid, pt], [rad, rad * 0.88, rad * 0.95], segments=7, mat_idx=2, smooth=True)
            rail_pts.append(pt - Vector((0, 0, 0.04 if h > 0.8 else 0.0)))
            rope_pts.append(pb + Vector((0, 0, 0.42)))
            if k == 0 or k == n_p - 1:
                add_uv_sphere(bm, center=pt + Vector((0, 0, 0.03)), radius=0.056, u_seg=10, v_seg=8, mat_idx=1)
        # Curved bent-branch top railing + mid-height woven hemp rope
        add_swept_tube(bm, rail_pts, 0.036, segments=8, mat_idx=2, smooth=True, furrow_amp=0.08)
        add_swept_tube(bm, rope_pts, 0.020, segments=6, mat_idx=3, smooth=True)

    # Two Miniature Round Wooden Cafe Tables with Porcelain Tea Sets & Pastel Berry Cake Slices!
    t1_pos = bc + Vector((-0.36, -0.44, 0.01))
    t2_pos = bc + Vector((0.46,  0.34, 0.01))
    _add_tea_table_set(bm, t1_pos, yaw=math.radians(18))
    _add_tea_table_set(bm, t2_pos, yaw=math.radians(-42))

    # Three Bentwood Cafe Chairs tucked cozily around the balcony tables
    _add_cafe_chair(bm, t1_pos + Vector((-0.44, -0.10, 0.0)), yaw=math.radians(-78))
    _add_cafe_chair(bm, t1_pos + Vector((0.36, -0.34, 0.0)), yaw=math.radians(38))
    _add_cafe_chair(bm, t2_pos + Vector((0.36, 0.30, 0.0)), yaw=math.radians(135))

    return link_mesh_object(
        "Floor2_Cantilevered_Balcony", bm,
        [M["floor_oak"], M["walnut"], M["bark_dark"], M["rope"], M["linen"],
         M["porcelain"], M["ceramic_teal"], M["cake_sponge"], M["cake_icing"], M["berry"],
         M["bunt_terra"], M["sapwood"]]
    )


def build_pulley_flour_basket(M):
    """Build the animation-ready rustic wooden rope-and-pulley flour basket hoist dangling
    alongside the Floor 2 cantilevered balcony!
    Named object: Pulley_Flour_Basket
    """
    bm = bmesh.new()
    # Materials: 0=walnut, 1=honey_wood, 2=iron, 3=rope, 4=wicker, 5=burlap, 6=bread

    # Timber jib-beam jutting cleanly from Floor 3 underside / right-front trunk bark out over balcony edge
    anchor = Vector((1.56, -1.65, 5.45))
    jib_tip = Vector((1.62, -2.92, 5.26))
    # Horizontal timber beam + angled knee brace
    add_swept_tube(bm, [anchor, jib_tip], [0.09, 0.07], segments=8, mat_idx=0, smooth=False)
    add_swept_tube(bm, [anchor - Vector((0, 0, 0.58)), (anchor + jib_tip) * 0.5 - Vector((0, 0, 0.04))], 0.055, segments=6, mat_idx=0)
    # Iron strap & pulley wheel housing at tip
    wheel_c = jib_tip - Vector((0.0, 0.08, 0.18))
    add_box(bm, center=wheel_c + Vector((0, 0, 0.12)), size=(0.08, 0.06, 0.16), mat_idx=2)
    add_torus_ring(bm, wheel_c, 0.14, 0.032, maj_seg=18, min_seg=8, rot=(0, math.pi * 0.5, 0), mat_idx=1)
    add_cylinder(bm, wheel_c - Vector((0.05, 0, 0)), wheel_c + Vector((0.05, 0, 0)), 0.032, 0.032, segments=10, mat_idx=2)
    # Spokes on wooden pulley wheel
    for k in range(4):
        a = k * math.pi * 0.25
        add_cylinder(bm, wheel_c + Vector((0, -0.13 * math.cos(a), -0.13 * math.sin(a))),
                     wheel_c + Vector((0, 0.13 * math.cos(a), 0.13 * math.sin(a))), 0.014, 0.014, segments=6, mat_idx=0)

    # Braided hemp hoist rope descending cleanly down alongside the balcony front!
    basket_top = Vector((wheel_c.x, wheel_c.y - 0.10, 2.52))
    add_cylinder(bm, wheel_c + Vector((0, -0.12, 0.0)), basket_top + Vector((0, 0, 0.24)), 0.020, 0.020, segments=8, mat_idx=3)
    # Rope tail tying back to balcony railing
    add_swept_tube(bm, [wheel_c + Vector((0, 0.12, 0.0)), Vector((1.75, -2.42, 4.10)), Vector((1.88, -2.62, 3.85))], 0.018, segments=6, mat_idx=3)

    # Iron hook & 4 suspension ropes fanning down to wicker basket rim
    hook_c = basket_top + Vector((0, 0, 0.24))
    add_torus_ring(bm, hook_c, 0.045, 0.014, maj_seg=12, min_seg=6, mat_idx=2)
    for k in range(4):
        a = k * math.pi * 0.5 + 0.4
        rim_pt = basket_top + Vector((0.26 * math.cos(a), 0.26 * math.sin(a), 0.0))
        add_cylinder(bm, hook_c - Vector((0, 0, 0.03)), rim_pt, 0.012, 0.012, segments=6, mat_idx=3)

    # Woven Wicker Hoist Basket (Z = 2.08 .. 2.52m, super readable in hero & close2!)
    b_bot = basket_top - Vector((0, 0, 0.44))
    add_cylinder(bm, b_bot, basket_top, 0.21, 0.28, segments=18, mat_idx=4)
    # Woven rim bands around basket
    for rz in (0.04, 0.18, 0.32, 0.44):
        rr = 0.21 + 0.07 * (rz / 0.44)
        add_torus_ring(bm, b_bot + Vector((0, 0, rz)), rr, 0.022, maj_seg=18, min_seg=6, mat_idx=4)

    # Miniature tied burlap flour sacks & warm golden baguettes overflowing out of hoist basket!
    for sx, sy, sc in ((-0.08, -0.04, 0.65), (0.09, 0.05, 0.58)):
        sp = basket_top + Vector((sx, sy, -0.12))
        add_uv_sphere(bm, center=sp + Vector((0, 0, 0.12 * sc)), radius=(0.14 * sc, 0.12 * sc, 0.16 * sc), u_seg=12, v_seg=8, mat_idx=5)
        add_cylinder(bm, sp + Vector((0, 0, 0.24 * sc)), sp + Vector((0, 0, 0.33 * sc)), 0.05 * sc, 0.09 * sc, segments=10, mat_idx=5)
        add_torus_ring(bm, sp + Vector((0, 0, 0.25 * sc)), 0.055 * sc, 0.012 * sc, maj_seg=12, min_seg=6, mat_idx=3)
    # Two golden baguettes poking playfully up from basket
    for bx, by, rz in ((0.06, -0.10, 0.4), (-0.09, 0.09, -0.6)):
        p0 = basket_top + Vector((bx, by, -0.06))
        p1 = p0 + Vector((0.08 * math.cos(rz), 0.08 * math.sin(rz), 0.32))
        add_swept_tube(bm, [p0, (p0 + p1) * 0.5, p1], [0.028, 0.042, 0.016], segments=8, mat_idx=6)

    return link_mesh_object(
        "Pulley_Flour_Basket", bm,
        [M["walnut"], M["honey_wood"], M["iron"], M["rope"], M["wicker"], M["burlap"], M["bread"]]
    )


def build_suspended_rope_bridge(M):
    """Build the curved Rope-and-Plank Mini Suspension Bridge extending from the right side
    of the 2F Tea Balcony over to the forked outer right oak bough!
    Animation-ready separate named object: Suspended_Rope_Bridge
    """
    bm = bmesh.new()
    # Materials: 0=floor_oak, 1=walnut, 2=bark_dark, 3=rope, 4=iron

    p_start = Vector((BALCONY_CENTER.x + BALCONY_RADIUS - 0.05, BALCONY_CENTER.y + 0.06, BALCONY_CENTER.z + 0.02))
    p_end = Vector((MAILBOX_PLATFORM.x - 0.56, MAILBOX_PLATFORM.y - 0.02, MAILBOX_PLATFORM.z + 0.02))

    span = p_end - p_start
    span_xy = Vector((span.x, span.y, 0.0))
    fwd = span_xy.normalized()
    side = Vector((-fwd.y, fwd.x, 0.0))
    bridge_yaw = math.atan2(fwd.y, fwd.x)

    sag = 0.36
    half_w = 0.40

    def deck_pt(t):
        base = p_start.lerp(p_end, t)
        # Graceful outward bow (-side = slightly toward front) + natural catenary sag
        bow = -0.16 * math.sin(t * math.pi)
        dz = -sag * 4.0 * t * (1.0 - t)
        return base + side * bow + Vector((0, 0, dz))

    # 15 weathered oak bridge planks following the curved catenary!
    n_planks = 15
    for i in range(n_planks):
        t = (i + 0.5) / n_planks
        c = deck_pt(t)
        c_prev = deck_pt(max(0.0, t - 0.03))
        c_next = deck_pt(min(1.0, t + 0.03))
        tang = (c_next - c_prev).normalized()
        pitch = -math.asin(max(-0.9, min(0.9, tang.z)))
        yaw_i = math.atan2(tang.y, tang.x)
        # Plank runs across bridge (size_y = width, size_x = plank breadth)
        add_box(
            bm, center=c, size=(0.14, half_w * 2.04, 0.042),
            rot=(0.0, pitch, yaw_i), mat_idx=0 if i % 2 == 0 else 1, smooth=False, bevel=0.008
        )

    # Rustic sturdy timber bridge anchor posts at both ends (4 posts total)
    for t_end in (0.0, 1.0):
        c_e = deck_pt(t_end)
        for sgn in (-1, 1):
            pb = c_e + side * (sgn * (half_w + 0.04)) - Vector((0, 0, 0.14))
            pt = pb + Vector((0, 0, 1.10))
            add_swept_tube(bm, [pb, (pb + pt) * 0.5, pt], [0.058, 0.050, 0.052], segments=8, mat_idx=2, smooth=True)
            add_uv_sphere(bm, center=pt + Vector((0, 0, 0.03)), radius=0.062, u_seg=10, v_seg=8, mat_idx=1)

    # Continuous twin lower deck ropes & twin sweeping handrail ropes + vertical stanchion ropes!
    n_r = 22
    for sgn in (-1, 1):
        low_pts = []
        mid_pts = []
        hi_pts = []
        for k in range(n_r):
            t = k / (n_r - 1)
            c = deck_pt(t)
            off = side * (sgn * (half_w + 0.02))
            low_pts.append(c + off - Vector((0, 0, 0.02)))
            # Handrail sags slightly more gracefully between high end posts
            h_rail = 0.88 - 0.18 * 4.0 * t * (1.0 - t)
            hi_pts.append(c + off + Vector((0, 0, h_rail)))
            mid_pts.append(c + off + Vector((0, 0, h_rail * 0.50)))
        add_swept_tube(bm, low_pts, 0.026, segments=7, mat_idx=3)
        add_swept_tube(bm, hi_pts, 0.032, segments=8, mat_idx=3)
        add_swept_tube(bm, mid_pts, 0.016, segments=6, mat_idx=3)

        # Vertical rope netting hangers every 2nd plank
        for k in range(2, n_r - 2, 2):
            add_cylinder(bm, low_pts[k], hi_pts[k], 0.012, 0.012, segments=5, mat_idx=3)

    return link_mesh_object(
        "Suspended_Rope_Bridge", bm,
        [M["floor_oak"], M["walnut"], M["bark_dark"], M["rope"], M["iron"]]
    )


def build_forest_owl_mailbox(M):
    """Build the timber outer-bough landing platform, charming red Forest Owl Mailbox & Birdhouse,
    peeking sculpted woodland owl, letters in mail slot, and crisp '"林间邮筒 · OWL POST"' micro-sign!
    """
    bm = bmesh.new()
    # Materials: 0=floor_oak, 1=walnut, 2=mailbox_red, 3=shingle_dark, 4=owl_brown,
    #            5=owl_cream, 6=owl_eye, 7=bunt_gold, 8=linen, 9=sign_mailbox, 10=iron, 11=bark_dark

    mp = MAILBOX_PLATFORM
    # Circular plank landing platform perched atop the gnarled outer right oak bough
    add_cylinder(bm, mp - Vector((0, 0, 0.14)), mp, 0.72, 0.76, segments=22, mat_idx=1)
    add_cylinder(bm, mp - Vector((0, 0, 0.03)), mp + Vector((0, 0, 0.01)), 0.70, 0.70, segments=22, mat_idx=0)
    # Short rustic edge balusters on back/right rim of mailbox deck
    for deg in (-60, -25, 10, 45, 80, 115):
        th = math.radians(deg)
        pb = mp + Vector((0.64 * math.cos(th), 0.64 * math.sin(th), 0.0))
        add_cylinder(bm, pb, pb + Vector((0, 0, 0.56)), 0.026, 0.024, segments=6, mat_idx=11)

    # Carved Oak Post & Charming Crimson-Red Chalet Owl Mailbox/Birdhouse
    mb_c = mp + Vector((0.14, 0.04, 0.0))
    mb_yaw = math.radians(-16.0)  # Faces squarely toward hero & close2!
    mxf = Matrix.Translation(mb_c) @ Euler((0, 0, mb_yaw), 'XYZ').to_matrix().to_4x4()

    def MB(v):
        return mxf @ Vector(v)

    # Sturdy timber pedestal post + corbel brackets
    add_cylinder(bm, MB((0, 0, 0.0)), MB((0, 0, 0.88)), 0.085, 0.075, segments=10, mat_idx=1)
    add_box(bm, center=MB((0, 0, 0.86)), size=(0.66, 0.58, 0.06), rot=(0, 0, mb_yaw), mat_idx=1, bevel=0.01)

    # Painted Crimson-Red Wooden Birdhouse / Mailbox Body (Z_local = 0.89 .. 1.66)
    add_box(bm, center=MB((0, 0, 1.28)), size=(0.58, 0.50, 0.76), rot=(0, 0, mb_yaw), mat_idx=2, bevel=0.02)
    # Cream wooden corner trim posts
    for sx in (-0.28, 0.28):
        for sy in (-0.24, 0.24):
            add_box(bm, center=MB((sx, sy, 1.28)), size=(0.055, 0.055, 0.78), rot=(0, 0, mb_yaw), mat_idx=1)

    # Pitched Dark Slate-Shingle Chalet Roof (generous storybook overhanging eaves!)
    for side in (-1, 1):
        add_box(
            bm, center=MB((side * 0.24, 0.0, 1.78)),
            size=(0.56, 0.70, 0.065),
            rot=(0.0, side * math.radians(36.0), mb_yaw),
            mat_idx=3, bevel=0.012
        )
    # Gable triangle infill & dark ridge cap
    add_box(bm, center=MB((0.0, 0.0, 1.74)), size=(0.42, 0.46, 0.30), rot=(0, math.radians(45), mb_yaw), mat_idx=2)
    add_cylinder(bm, MB((0.0, -0.36, 1.94)), MB((0.0, +0.36, 1.94)), 0.042, 0.042, segments=10, mat_idx=1)

    # Dark recessed birdhouse hole + Cute Sculpted Woodland Owl Peeking Out!
    hole_c = MB((0.0, -0.255, 1.44))
    add_cylinder(bm, hole_c + Vector((0, 0.06, 0)), hole_c - Vector((0, 0.01, 0)), 0.145, 0.145, segments=16, mat_idx=10)
    add_torus_ring(bm, hole_c, 0.15, 0.022, maj_seg=16, min_seg=6, rot=(math.pi * 0.5, 0, mb_yaw), mat_idx=1)
    # Little wooden owl perch peg right below hole
    add_cylinder(bm, MB((0.0, -0.25, 1.26)), MB((0.0, -0.38, 1.26)), 0.018, 0.016, segments=8, mat_idx=1)

    # Adorable Woodland Owl nestled right in the entrance hole!
    owl_c = MB((0.0, -0.24, 1.42))
    # Plump feathered owl head & cream chest
    add_uv_sphere(bm, center=owl_c, radius=(0.115, 0.11, 0.115), u_seg=14, v_seg=10, mat_idx=4)
    add_uv_sphere(bm, center=owl_c + Vector((0.0, -0.055, -0.04)), radius=(0.08, 0.06, 0.075), u_seg=12, v_seg=8, mat_idx=5)
    # Cute ear tufts
    for sx in (-0.075, 0.075):
        add_cylinder(bm, owl_c + Vector((sx, -0.02, 0.08)), owl_c + Vector((sx * 1.25, -0.02, 0.15)), 0.028, 0.006, segments=6, mat_idx=4)
    # Facial discs + big glowing golden owl eyes + dark pupils + tiny golden beak
    for sx in (-0.044, 0.044):
        add_uv_sphere(bm, center=owl_c + Vector((sx, -0.088, 0.022)), radius=(0.042, 0.022, 0.042), u_seg=10, v_seg=8, mat_idx=5)
        add_uv_sphere(bm, center=owl_c + Vector((sx, -0.105, 0.022)), radius=0.024, u_seg=10, v_seg=8, mat_idx=6)
        add_uv_sphere(bm, center=owl_c + Vector((sx, -0.122, 0.022)), radius=0.011, u_seg=8, v_seg=6, mat_idx=10)
    add_cylinder(bm, owl_c + Vector((0, -0.10, -0.01)), owl_c + Vector((0, -0.155, -0.028)), 0.022, 0.004, segments=6, mat_idx=7)

    # Lower Brass Mail Slot with 2 Cream Envelopes Peeking Out!
    add_box(bm, center=MB((0.0, -0.26, 1.06)), size=(0.30, 0.03, 0.065), rot=(0, 0, mb_yaw), mat_idx=10)
    add_box(bm, center=MB((-0.03, -0.32, 1.06)), size=(0.18, 0.14, 0.016), rot=(0.14, 0.0, mb_yaw + 0.12), mat_idx=8)
    add_box(bm, center=MB((0.05, -0.31, 1.08)), size=(0.17, 0.13, 0.016), rot=(0.10, 0.0, mb_yaw - 0.18), mat_idx=8)

    # Crisp PIL-Textured Micro-Sign Plate reading "林间邮筒 · OWL POST" mounted clearly in front!
    sign_p = MB((0.0, -0.31, 0.62))
    add_textured_sign_board(
        bm, center=sign_p, width=0.76, height=0.32, thickness=0.045,
        yaw=mb_yaw, face_mat_idx=9, edge_mat_idx=1, double_sided=True
    )
    # Little wooden support pegs holding the sign cleanly onto the post
    add_box(bm, center=MB((0.0, -0.16, 0.62)), size=(0.12, 0.28, 0.08), rot=(0, 0, mb_yaw), mat_idx=1)

    return link_mesh_object(
        "Forest_Owl_Mailbox", bm,
        [M["floor_oak"], M["walnut"], M["mailbox_red"], M["shingle_dark"], M["owl_brown"],
         M["owl_cream"], M["owl_eye"], M["bunt_gold"], M["linen"], M["sign_mailbox"], M["iron"], M["bark_dark"]]
    )


def build_chimney_and_smoke(M):
    """Build:
    1) Crooked Copper-and-Stone Bakery Flue Chimney rising along the left-back exterior bark up past canopy
    2) Animation-ready separate object Bakery_Chimney_Smoke (curling soft translucent white hearth smoke puffs!)
    """
    bm = bmesh.new()
    # Materials: 0=stone_warm, 1=copper, 2=iron, 3=soot

    # Stone hearth-back exhaust collar emerging from left exterior bark behind Floor 1 brick oven
    stone_pts = [
        Vector((-2.12, 0.92, 2.38)),
        Vector((-2.48, 0.85, 2.55)),
        Vector((-2.62, 0.80, 3.10)),
        Vector((-2.64, 0.78, 3.85)),
    ]
    add_swept_tube(bm, stone_pts, [0.34, 0.32, 0.28, 0.24], segments=10, mat_idx=0, smooth=False)
    add_torus_ring(bm, Vector((-2.64, 0.78, 3.85)), 0.25, 0.045, maj_seg=14, min_seg=6, mat_idx=0)

    # Tall crooked riveted copper chimney flue curving gracefully OUT past left canopy edge up to Z=10.25m!
    flue_pts = [
        Vector((-2.64, 0.78, 3.85)),
        Vector((-2.66, 0.72, 5.15)),
        Vector((-2.74, 0.62, 6.40)),
        Vector((-3.28, 0.45, 7.55)),  # Storybook crooked dogleg bend outward!
        Vector((-3.96, 0.26, 8.85)),
        Vector((-4.18, 0.14, 10.22)),
    ]
    add_swept_tube(bm, flue_pts, [0.20, 0.19, 0.185, 0.18, 0.175, 0.19], segments=16, mat_idx=1, smooth=True)

    # Riveted copper collar seam rings & wrought-iron wall-brace brackets hugging the tree bark!
    for idx_b, pt in enumerate(flue_pts[1:-1]):
        add_torus_ring(bm, pt, 0.205, 0.025, maj_seg=16, min_seg=6, mat_idx=2)
        if idx_b < 2:
            # Horizontal iron wall-anchor strap into bark
            cx, cy = trunk_center_xy(pt.z)
            in_dir = (Vector((cx, cy, pt.z)) - pt).normalized()
            add_cylinder(bm, pt, pt + in_dir * 0.72, 0.024, 0.024, segments=8, mat_idx=2)

    # Flared chimney crown, dark soot opening & conical copper rain cap on 4 iron struts
    top_p = flue_pts[-1]
    add_torus_ring(bm, top_p, 0.22, 0.036, maj_seg=18, min_seg=6, mat_idx=1)
    add_cylinder(bm, top_p - Vector((0, 0, 0.05)), top_p + Vector((0, 0, 0.02)), 0.17, 0.17, segments=14, mat_idx=3)
    for k in range(4):
        a = k * math.pi * 0.5
        sp = top_p + Vector((0.18 * math.cos(a), 0.18 * math.sin(a), 0.02))
        add_cylinder(bm, sp, sp + Vector((0, 0, 0.28)), 0.014, 0.014, segments=6, mat_idx=2)
    # Conical copper rain hat
    add_cylinder(bm, top_p + Vector((0, 0, 0.26)), top_p + Vector((0, 0, 0.48)), 0.34, 0.025, segments=18, mat_idx=1)
    add_uv_sphere(bm, center=top_p + Vector((0, 0, 0.50)), radius=0.042, u_seg=10, v_seg=8, mat_idx=1)

    chimney_obj = link_mesh_object(
        "Bakery_Copper_Chimney", bm,
        [M["stone_warm"], M["copper"], M["iron"], M["soot"]]
    )

    # --- Animation-Ready Separate Object: Bakery_Chimney_Smoke ---
    bm_sm = bmesh.new()
    rng = random.Random(1755)
    # 7 distinct softly curling airy hearth smoke puffs drifting gracefully into the twilight sky!
    puff_specs = [
        # (dx, dy, dz, radius)
        (0.02, -0.05, 0.62, 0.14),
        (-0.08, -0.10, 0.98, 0.19),
        (-0.24, -0.14, 1.42, 0.24),
        (-0.18, -0.18, 1.92, 0.28),
        (-0.36, -0.22, 2.48, 0.33),
        (-0.56, -0.26, 3.05, 0.38),
        (-0.42, -0.30, 3.65, 0.32),
    ]
    for i, (dx, dy, dz, r_main) in enumerate(puff_specs):
        center = top_p + Vector((dx, dy, dz))
        add_icosphere(bm_sm, center=center, radius=(r_main, r_main * 0.90, r_main * 0.78), subdivisions=2, mat_idx=0, smooth=True)
        for j in range(3):
            a = j * 2.094 + i * 1.1
            sub_c = center + Vector((r_main * 0.56 * math.cos(a), r_main * 0.45 * math.sin(a), rng.uniform(-0.16, 0.18) * r_main))
            add_icosphere(bm_sm, center=sub_c, radius=r_main * rng.uniform(0.50, 0.68), subdivisions=2, mat_idx=0, smooth=True)

    smoke_obj = link_mesh_object("Bakery_Chimney_Smoke", bm_sm, [M["smoke"]])
    return chimney_obj, smoke_obj


def build_bunting_lanterns_and_fireflies(M):
    """Build two animation-ready separate named objects:
    1) Hanging_Bunting_And_Lanterns (warm draped catenary bunting flags + 3 hanging brass fairy lanterns)
    2) Forest_Fireflies (~48 glowing golden woodland fireflies)
    """
    # --- 1. Hanging_Bunting_And_Lanterns ---
    bm = bmesh.new()
    # Materials: 0=rope, 1=bunt_terra, 2=bunt_gold, 3=bunt_sage, 4=bunt_cream,
    #            5=brass, 6=iron, 7=lantern_glow

    def add_bunting_strand(p0, p1, sag=0.28, n_flags=9, flag_size=0.16):
        v0, v1 = Vector(p0), Vector(p1)
        pts = []
        for k in range(n_flags + 2):
            t = k / (n_flags + 1)
            p = v0.lerp(v1, t) - Vector((0, 0, sag * 4.0 * t * (1.0 - t)))
            pts.append(p)
        add_swept_tube(bm, pts, 0.010, segments=5, mat_idx=0)
        # Triangular pennant flags hanging cleanly from cord
        for k in range(1, n_flags + 1):
            pa = pts[k - 1].lerp(pts[k], 0.55)
            pb = pts[k].lerp(pts[k + 1], 0.45)
            mid = (pa + pb) * 0.5
            tip = mid - Vector((0, 0, flag_size * 1.35)) + (pb - pa).cross(Vector((0, 0, 1))).normalized() * 0.025
            va = bm.verts.new(pa)
            vb = bm.verts.new(pb)
            vt = bm.verts.new(tip)
            # Slight thickness via dual-face or tiny back offset
            f = bm.faces.new((va, vb, vt))
            f.material_index = 1 + ((k - 1) % 4)
            f.smooth = False

    # Bunting Strand 1: Across Floor 2 tea lounge upper cutaway arch -> right balcony post!
    add_bunting_strand((-1.58, -1.35, 5.42), (1.15, -2.02, 5.38), sag=0.24, n_flags=11, flag_size=0.15)
    # Bunting Strand 2: Across front of cantilevered Tea Balcony railing posts!
    add_bunting_strand((1.15, -2.02, 5.38), (3.40, -1.65, 4.18), sag=0.28, n_flags=9, flag_size=0.14)
    # Bunting Strand 3: Over the curved Suspension Bridge entrance!
    add_bunting_strand((3.44, -1.96, 4.16), (5.35, -1.42, 4.30), sag=0.32, n_flags=8, flag_size=0.13)

    # 3 Hanging Warm Brass Fairy Lanterns suspended on delicate iron chains from outer canopy boughs!
    lantern_specs = [
        # (bough_top_pos, hang_drop)
        (Vector((-3.45, -1.35, 9.15)), 2.25),  # Left outer bough lantern (frames left silhouette!)
        (Vector((3.55,  -1.95, 9.05)), 2.20),  # Right-front balcony/bridge lantern!
        (Vector((6.56,  -1.22, 5.42)), 0.88),  # Outer-right of mailbox bough (100% clear of owl & sign!)
    ]
    for top_p, drop in lantern_specs:
        lp = top_p - Vector((0, 0, drop))
        # Delicate wrought-iron suspension chain
        add_cylinder(bm, top_p, lp + Vector((0, 0, 0.24)), 0.012, 0.012, segments=6, mat_idx=6)
        add_torus_ring(bm, lp + Vector((0, 0, 0.26)), 0.036, 0.010, maj_seg=10, min_seg=5, mat_idx=5)
        # Conical antique brass lantern roof & flared bottom finial
        add_cylinder(bm, lp + Vector((0, 0, 0.14)), lp + Vector((0, 0, 0.25)), 0.16, 0.035, segments=8, mat_idx=5)
        add_cylinder(bm, lp - Vector((0, 0, 0.16)), lp - Vector((0, 0, 0.10)), 0.09, 0.14, segments=8, mat_idx=5)
        add_uv_sphere(bm, center=lp - Vector((0, 0, 0.19)), radius=0.032, u_seg=8, v_seg=6, mat_idx=5)
        # 4 delicate brass corner cage bars
        for k in range(4):
            a = k * math.pi * 0.5 + 0.4
            add_cylinder(bm, lp + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), -0.10)),
                         lp + Vector((0.13 * math.cos(a), 0.13 * math.sin(a), 0.14)), 0.010, 0.010, segments=5, mat_idx=5)
        # Warm glowing golden lantern glass core
        add_uv_sphere(bm, center=lp + Vector((0, 0, 0.02)), radius=(0.095, 0.095, 0.115), u_seg=12, v_seg=8, mat_idx=7)

    bunt_obj = link_mesh_object(
        "Hanging_Bunting_And_Lanterns", bm,
        [M["rope"], M["bunt_terra"], M["bunt_gold"], M["bunt_sage"], M["bunt_cream"],
         M["brass"], M["iron"], M["lantern_glow"]]
    )

    # --- 2. Forest_Fireflies (~46 luminous warm-gold fireflies with soft glowing halos!) ---
    bm_ff = bmesh.new()
    rng = random.Random(1799)

    # Curated positions around roots, outer air-space, balcony, bridge & canopy (never over text signs!)
    ff_positions = [
        # Near mossy roots & mushrooms (floating gracefully above mushroom caps!)
        (-3.9, -2.0, 0.92), (-3.1, -2.9, 0.78), (-1.7, -3.5, 1.25), (-0.5, -3.6, 0.88),
        (0.9, -3.5, 0.96), (2.2, -3.1, 1.08), (3.4, -2.3, 0.95), (-4.1, -0.8, 1.45),
        # Drifting softly along left & right woodland margins
        (-3.8, -1.8, 2.25), (-4.2, -1.1, 3.35), (-3.9, -2.1, 4.55), (-4.3, -0.6, 5.75),
        (-3.8, -1.5, 6.95), (-4.4, -0.9, 8.15), (-4.9, -0.4, 9.35), (-3.2, -2.2, 8.35),
        # Floating gracefully around Floor 2 balcony, pulley & suspension bridge
        (1.3, -3.3, 2.35), (2.7, -3.2, 2.85), (3.7, -2.7, 3.65), (4.5, -2.3, 3.85),
        (5.2, -2.1, 4.45), (6.7, -1.7, 3.95), (6.9, -1.2, 4.95), (4.8, -2.0, 2.65),
        (3.9, -2.5, 5.25), (3.1, -2.7, 5.95), (3.6, -1.9, 7.10), (2.8, -2.2, 7.65),
        # Drifting softly around the lush oak canopy crown!
        (-4.6, -1.1, 8.75), (-4.3, -0.2, 9.65), (-3.2, -2.0, 9.35), (-1.8, -2.5, 8.95),
        (0.2, -2.6, 8.85), (1.9, -2.4, 9.15), (3.7, -1.8, 8.85), (4.8, -0.9, 9.25),
        (4.5, 0.6, 9.95), (-4.7, 0.5, 10.25), (-2.2, -2.2, 10.75), (1.6, -2.1, 10.95),
        (-0.5, -2.3, 11.55), (2.9, -1.6, 10.55), (-3.7, -1.7, 10.45), (6.1, -1.7, 5.85),
        (4.3, -2.6, 4.55), (0.3, -3.3, 1.48),
    ]
    for fp in ff_positions:
        r_core = rng.uniform(0.017, 0.026)
        r_halo = r_core * 3.1
        # Smooth golden amber core + concentric soft translucent golden halo shell!
        add_uv_sphere(bm_ff, center=fp, radius=r_core, u_seg=10, v_seg=8, mat_idx=0, smooth=True)
        add_uv_sphere(bm_ff, center=fp, radius=r_halo, u_seg=12, v_seg=8, mat_idx=1, smooth=True)

    ff_obj = link_mesh_object("Forest_Fireflies", bm_ff, [M["firefly"], M["firefly_halo"]])
    return bunt_obj, ff_obj
