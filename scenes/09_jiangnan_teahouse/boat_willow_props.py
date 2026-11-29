"""
Hero #3: Moored Black-Canopy Wupeng Boat (乌篷船), Sweeping Weeping Willow Tree (烟雨垂柳),
Open Crimson-Amber Oiled-Paper Umbrella (油纸伞), Stacked Shaoxing Clay Wine/Tea Jars,
Slender Emerald Bamboo Clumps, Floating Lotus Pads, Carved Stone Garden Lantern & Misty Rain Threads.
"""

import math
import random
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from canal_bridge import STREET_Z, WATER_Z, BRIDGE_CX, BRIDGE_CY, _bridge_deck_z


def _link_obj(name, bm, mat, col, smooth=False, cast_shadow=True):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if not cast_shadow:
        obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _cyl(bm, p0, p1, r0, r1=None, segs=8):
    if r1 is None:
        r1 = r0
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-5:
        return []
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=ln)
    quat = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    m = Matrix.Translation((v0 + v1) * 0.5) @ quat.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=ret["verts"])
    return ret["verts"]


def _sweep_tube(bm, pts, radii, segs=8, cap_ends=True):
    """Sweep an organically curving tapered tube along a list of 3D Vector points."""
    if len(pts) < 2:
        return
    rings = []
    prev_n = None
    for i, (pt, rad) in enumerate(zip(pts, radii)):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 0, 1))
        if prev_n is None:
            up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
            n1 = tang.cross(up).normalized()
        else:
            n1 = (prev_n - tang * prev_n.dot(tang))
            n1 = n1.normalized() if n1.length > 1e-5 else tang.cross(Vector((1, 0, 0))).normalized()
        n2 = tang.cross(n1).normalized()
        prev_n = n1
        ring = []
        for s in range(segs):
            a = 2 * math.pi * (s / segs)
            v_pos = pt + (n1 * math.cos(a) + n2 * math.sin(a)) * rad
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new([r0[s], r0[ns], r1[ns], r1[s]])
    if cap_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


# =============================================================================
# 1. MOORED BLACK-CANOPY WUPENG BOAT (乌篷船)
# =============================================================================
def build_wupeng_boat(mats, col):
    """Build authentic curved Shaoxing/Jiangnan Wupeng boat floating unobstructed at (2.78, -3.02, WATER_Z)."""
    boat_pos = Vector((2.78, -3.02, WATER_Z))
    # Bow faces West-Northwest toward the stone arch bridge (+8° yaw) — glowing bow lantern & hull 100% visible in ALL 4 views!
    boat_yaw = math.radians(8.0)
    m_boat = Matrix.Translation(boat_pos) @ Matrix.Rotation(boat_yaw, 4, "Z")

    def xf(pt):
        return m_boat @ Vector(pt)

    bm_hull = bmesh.new()
    bm_wood = bmesh.new()
    bm_canopy = bmesh.new()
    bm_lantern = bmesh.new()
    bm_basket = bmesh.new()
    bm_rope = bmesh.new()
    bm_brass = bmesh.new()

    # --- A. Sculpted Curved Hull (Length 3.50m along local X: bow at -1.75, stern at +1.75) ---
    half_len = 1.75
    nx = 24
    # Cross-section profile points (5 across bottom-to-gunwale, outer & inner shell!)
    outer_rings = []
    inner_rings = []
    for ix in range(nx + 1):
        u = -1.0 + 2.0 * (ix / nx)  # -1 = bow, +1 = stern
        lx = u * half_len
        # Classic spindle hull beam taper (max beam 0.96m amidships, tapered pointed upturned bow & narrow transom stern)
        beam_env = max(0.06, math.cos(u * math.pi * 0.48) ** 0.72)
        hw_top = 0.49 * beam_env
        hw_bot = 0.34 * beam_env
        # Graceful upswept rocker sheer at bow (higher!) & stern
        rocker = 0.32 * (u ** 2) + (0.10 * max(0.0, -u) ** 2.2)
        z_bot = -0.15 + rocker * 0.78
        z_gun = 0.20 + rocker

        prof = [
            (-hw_top, z_gun),
            (-hw_bot * 1.12, z_bot + 0.14),
            (-hw_bot * 0.65, z_bot),
            (0.0, z_bot - 0.02),
            (hw_bot * 0.65, z_bot),
            (hw_bot * 1.12, z_bot + 0.14),
            (hw_top, z_gun),
        ]
        o_ring = [bm_hull.verts.new(xf((lx, py, pz))) for (py, pz) in prof]
        # Inset inner hull wall thickness (3.5cm)
        i_ring = []
        for idx, (py, pz) in enumerate(prof):
            s_y = 0.91 if abs(py) > 0.05 else 1.0
            i_ring.append(bm_hull.verts.new(xf((lx, py * s_y, pz + (0.035 if idx in (2, 3, 4) else 0.0)))))
        outer_rings.append(o_ring)
        inner_rings.append(i_ring)

    np_p = len(outer_rings[0])
    for ix in range(nx):
        for ip in range(np_p - 1):
            bm_hull.faces.new([outer_rings[ix][ip], outer_rings[ix + 1][ip], outer_rings[ix + 1][ip + 1], outer_rings[ix][ip + 1]])
            bm_hull.faces.new([inner_rings[ix][ip + 1], inner_rings[ix + 1][ip + 1], inner_rings[ix + 1][ip], inner_rings[ix][ip]])
        # Gunwale top rim planks linking outer & inner edges
        bm_hull.faces.new([outer_rings[ix][0], inner_rings[ix][0], inner_rings[ix + 1][0], outer_rings[ix + 1][0]])
        bm_hull.faces.new([outer_rings[ix][-1], outer_rings[ix + 1][-1], inner_rings[ix + 1][-1], inner_rings[ix][-1]])

    # Close bow & stern transoms
    for idx_end, flip in ((0, True), (nx, False)):
        o_r, i_r = outer_rings[idx_end], inner_rings[idx_end]
        for ip in range(np_p - 1):
            if flip:
                bm_hull.faces.new([o_r[ip + 1], o_r[ip], i_r[ip], i_r[ip + 1]])
            else:
                bm_hull.faces.new([o_r[ip], o_r[ip + 1], i_r[ip + 1], i_r[ip]])

    # Interior slatted wooden floorboards & curved transverse timber ribs (舱板 & 船肋)
    for k in range(-3, 4):
        rx = k * 0.36
        _cyl(bm_wood, xf((rx, -0.32, 0.04)), xf((rx, 0.32, 0.04)), 0.022, 0.022, segs=6)
    for py in (-0.22, -0.11, 0.0, 0.11, 0.22):
        _cyl(bm_wood, xf((-1.15, py, 0.02)), xf((1.15, py, 0.02)), 0.032, 0.032, segs=4)
    # Bow & stern wooden thwart benches (坐板)
    for bx in (-1.02, 0.96):
        ret_b = bmesh.ops.create_cube(bm_wood, size=1.0)
        m_b = m_boat @ Matrix.Translation((bx, 0.0, 0.24)) @ Matrix.Diagonal((0.28, 0.68, 0.035, 1.0))
        bmesh.ops.transform(bm_wood, matrix=m_b, verts=ret_b["verts"])

    # --- B. Classic 3-Section Telescoping Black Woven Bamboo Arched Canopy (三节乌篷) ---
    sections = [
        # (x0, x1, radius_y, arch_peak_z)
        (-0.84, -0.24, 0.49, 0.90),
        (-0.30, 0.34, 0.515, 0.94),
        (0.28, 0.88, 0.49, 0.90),
    ]
    n_arc = 18
    for (cx0, cx1, ry, peak_z) in sections:
        z_base = 0.21
        rz = peak_z - z_base
        thick = 0.028
        # Sweep arched bamboo shell along local X
        r_a_out, r_b_out = [], []
        r_a_in, r_b_in = [], []
        for ia in range(n_arc + 1):
            ang = math.pi * (ia / n_arc)
            py = -ry * math.cos(ang)
            pz = z_base + rz * math.sin(ang)
            py_in = -(ry - thick) * math.cos(ang)
            pz_in = z_base + (rz - thick) * math.sin(ang)
            r_a_out.append(bm_canopy.verts.new(xf((cx0, py, pz))))
            r_b_out.append(bm_canopy.verts.new(xf((cx1, py, pz))))
            r_a_in.append(bm_canopy.verts.new(xf((cx0, py_in, pz_in))))
            r_b_in.append(bm_canopy.verts.new(xf((cx1, py_in, pz_in))))
        for ia in range(n_arc):
            bm_canopy.faces.new([r_a_out[ia], r_b_out[ia], r_b_out[ia + 1], r_a_out[ia + 1]])
            bm_canopy.faces.new([r_a_in[ia + 1], r_b_in[ia + 1], r_b_in[ia], r_a_in[ia]])
            bm_canopy.faces.new([r_a_out[ia + 1], r_a_in[ia + 1], r_a_in[ia], r_a_out[ia]])
            bm_canopy.faces.new([r_b_out[ia], r_b_in[ia], r_b_in[ia + 1], r_b_out[ia + 1]])
        # Arched split-bamboo exterior edge ribs along each canopy section!
        for rx_rib in (cx0 + 0.03, 0.5 * (cx0 + cx1), cx1 - 0.03):
            rib_pts = [xf((rx_rib, -(ry + 0.012) * math.cos(math.pi * ia / 14), z_base + (rz + 0.012) * math.sin(math.pi * ia / 14))) for ia in range(15)]
            _sweep_tube(bm_wood, rib_pts, [0.014] * len(rib_pts), segs=6, cap_ends=True)

    # --- C. Traditional Wooden Sculling Oar (摇橹) resting at Stern ---
    oar_p0 = xf((0.72, 0.24, 0.56))   # Handle inside stern cockpit
    oar_p1 = xf((1.55, 0.28, 0.34))   # Pivot on stern bronze pin (橹脐)
    oar_p2 = xf((2.58, 0.42, -0.06))  # Blade dipping gracefully into jade water!
    _cyl(bm_wood, oar_p0, oar_p1, 0.024, 0.028, segs=8)
    _cyl(bm_wood, oar_p1, oar_p2, 0.028, 0.020, segs=8)
    # Flat oar blade at water tip
    blade_c = (oar_p1 * 0.25 + oar_p2 * 0.75)
    ret_bl = bmesh.ops.create_cube(bm_wood, size=1.0)
    bl_dir = (oar_p2 - oar_p1).normalized()
    bl_q = Vector((1, 0, 0)).rotation_difference(bl_dir)
    bmesh.ops.transform(bm_wood, matrix=Matrix.Translation(blade_c) @ bl_q.to_matrix().to_4x4() @ Matrix.Diagonal((0.82, 0.13, 0.022, 1.0)), verts=ret_bl["verts"])
    # Bronze stern oar-pin
    _cyl(bm_brass, xf((1.55, 0.28, 0.24)), xf((1.55, 0.28, 0.36)), 0.016, 0.012, segs=8)

    # --- D. Warm Glowing Oiled-Paper Bow Lantern (船头灯笼) on Curved Bamboo Staff ---
    staff_pts = [
        xf((-1.42, -0.08, 0.24)),
        xf((-1.56, -0.06, 0.64)),
        xf((-1.72, -0.02, 0.96)),
        xf((-1.92, 0.00, 1.04)),
        xf((-2.02, 0.00, 0.96)),
    ]
    _sweep_tube(bm_wood, staff_pts, [0.016, 0.014, 0.012, 0.010, 0.008], segs=6)
    lan_c = xf((-2.02, 0.00, 0.78))
    _cyl(bm_brass, xf((-2.02, 0.00, 0.96)), lan_c + Vector((0, 0, 0.12)), 0.005, 0.005, segs=6)
    ret_blan = bmesh.ops.create_uvsphere(bm_lantern, u_segments=14, v_segments=10, radius=0.115)
    for v in ret_blan["verts"]:
        v.co.z *= 1.24
        v.co += lan_c
    _cyl(bm_wood, lan_c + Vector((0, 0, 0.13)), lan_c + Vector((0, 0, 0.16)), 0.062, 0.048, segs=8)
    _cyl(bm_wood, lan_c - Vector((0, 0, 0.16)), lan_c - Vector((0, 0, 0.13)), 0.048, 0.060, segs=8)

    # Paired warm golden-amber Cycles Point Light for boat bow lantern!
    ld = bpy.data.lights.new(name="Boat_Bow_Lantern_Light", type="POINT")
    ld.color = (1.0, 0.56, 0.18)
    ld.energy = 58.0
    ld.shadow_soft_size = 0.12
    lo = bpy.data.objects.new(name="Boat_Bow_Lantern_Light", object_data=ld)
    lo.location = lan_c
    col.objects.link(lo)

    # --- E. Woven Bamboo Tea Basket inside Bow Cockpit & Hemp Mooring Rope to Water Steps ---
    bsk_c = xf((-1.10, 0.06, 0.25))
    _cyl(bm_basket, bsk_c, bsk_c + Vector((0, 0, 0.22)), 0.14, 0.17, segs=12)
    _cyl(bm_basket, bsk_c + Vector((0, 0, 0.22)), bsk_c + Vector((0, 0, 0.26)), 0.175, 0.15, segs=12)
    # Basket arched bamboo handle
    h_pts = [bsk_c + Vector((0.16 * math.cos(math.pi * k / 10), 0.0, 0.24 + 0.16 * math.sin(math.pi * k / 10))) for k in range(11)]
    _sweep_tube(bm_basket, h_pts, [0.011] * 11, segs=6)

    # Graceful catenary hemp mooring rope from boat bow-mid cleat to teahouse mid-west timber stilt (2.51, -1.14, 0.28)
    p_start = xf((-0.35, 0.45, 0.28))
    p_end = Vector((2.51, -1.14, 0.28))
    rope_pts = []
    for k in range(13):
        t = k / 12.0
        p = p_start.lerp(p_end, t)
        p.z -= 0.14 * math.sin(t * math.pi)
        rope_pts.append(p)
    _sweep_tube(bm_rope, rope_pts, [0.012] * len(rope_pts), segs=6)

    _link_obj("Wupeng_Boat_Hull", bm_hull, mats["wupeng_hull"], col, smooth=True)
    _link_obj("Wupeng_Boat_Woodwork", bm_wood, mats["warm_wood"], col, smooth=True)
    _link_obj("Wupeng_Boat_Black_Canopy", bm_canopy, mats["wupeng_canopy"], col, smooth=True)
    _link_obj("Wupeng_Boat_Lantern", bm_lantern, mats["lantern_boat"], col, smooth=True)
    _link_obj("Wupeng_Boat_TeaBasket", bm_basket, mats["bamboo_woven"], col, smooth=True)
    _link_obj("Wupeng_Boat_MooringRope", bm_rope, mats["hemp_rope"], col, smooth=True)
    _link_obj("Wupeng_Boat_Hardware", bm_brass, mats["brass"], col, smooth=True)


# =============================================================================
# 2. GRACEFUL SWEEPING WEEPING WILLOW TREE (烟雨垂柳)
# =============================================================================
def build_weeping_willow(mats, col):
    """
    Sculpt a poetic gnarled leaning Jiangnan weeping willow on the left north bank (-4.40, +1.65, STREET_Z):
    - Carved octagonal stone tree well
    - Twisted leaning mossy trunk + sweeping arching limbs reaching poetically toward the bridge & canal
    - ~165 slender gracefully curving draping fronds clothed in ~5,600 crisp pointed individual willow leaves!
    """
    rng = random.Random(520)
    base = Vector((-4.42, 1.68, STREET_Z))

    bm_well = bmesh.new()
    bm_bark = bmesh.new()
    bm_leaf = bmesh.new()

    # Carved low octagonal bluestone tree-well curb around trunk
    for k in range(8):
        a0 = 2 * math.pi * (k / 8)
        a1 = 2 * math.pi * ((k + 1) / 8)
        r_well = 0.72
        p0 = base + Vector((r_well * math.cos(a0), r_well * math.sin(a0), 0.14))
        p1 = base + Vector((r_well * math.cos(a1), r_well * math.sin(a1), 0.14))
        mid = 0.5 * (p0 + p1)
        ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        ret = bmesh.ops.create_cube(bm_well, size=1.0)
        m = Matrix.Translation(mid) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal(((p1 - p0).length + 0.04, 0.14, 0.28, 1.0))
        bmesh.ops.transform(bm_well, matrix=m, verts=ret["verts"])
    # Earth mound inside tree-well
    _cyl(bm_bark, base + Vector((0, 0, -0.02)), base + Vector((0, 0, 0.16)), 0.66, 0.56, segs=12)

    # Gnarled leaning main trunk curving poetically east-southeast toward bridge & canal!
    trunk_pts = [
        base + Vector((0.0, 0.0, 0.02)),
        base + Vector((0.18, -0.14, 0.72)),
        base + Vector((0.46, -0.34, 1.48)),
        base + Vector((0.76, -0.58, 2.26)),
        base + Vector((0.98, -0.78, 2.94)),
    ]
    trunk_rads = [0.30, 0.24, 0.21, 0.18, 0.14]
    _sweep_tube(bm_bark, trunk_pts, trunk_rads, segs=10)
    # Surface roots gripping earth mound
    for k in range(5):
        ang = k * (2 * math.pi / 5) + 0.3
        r_pts = [
            base + Vector((0.15 * math.cos(ang), 0.15 * math.sin(ang), 0.32)),
            base + Vector((0.36 * math.cos(ang), 0.36 * math.sin(ang), 0.18)),
            base + Vector((0.58 * math.cos(ang), 0.58 * math.sin(ang), 0.06)),
        ]
        _sweep_tube(bm_bark, r_pts, [0.11, 0.07, 0.03], segs=6)

    # 9 Primary Sweeping Limbs forming a lush rounded poetic Song-painting willow dome!
    limb_specs = [
        # (start_idx, mid_offset, tip_offset, r0, r_tip)
        (4, Vector((0.88, -0.85, 1.05)), Vector((1.88, -1.62, 1.15)), 0.110, 0.028),  # Sweeping gracefully toward bridge!
        (4, Vector((0.18, -1.18, 1.18)), Vector((-0.05, -2.28, 0.88)), 0.108, 0.028), # Reaching out over left canal!
        (4, Vector((-0.88, -0.68, 1.28)), Vector((-1.62, -1.52, 1.05)), 0.102, 0.026),# Left canal overhang
        (3, Vector((-0.82, 0.45, 1.48)), Vector((-1.52, 1.25, 1.55)), 0.102, 0.026),  # Back-left lush fullness
        (4, Vector((0.35, 0.65, 1.58)), Vector((0.92, 1.42, 1.75)), 0.098, 0.026),    # High central crown peak
        (3, Vector((1.10, 0.28, 1.12)), Vector((1.95, 0.52, 1.18)), 0.092, 0.024),    # Reaching toward north bridge steps
        (4, Vector((-0.25, -0.20, 1.55)), Vector((-0.55, -0.45, 2.05)), 0.092, 0.024),# Upper central umbrella dome!
        (4, Vector((0.55, -0.25, 1.45)), Vector((1.15, -0.58, 1.82)), 0.088, 0.022),  # Mid-front dome filler!
        (4, Vector((-0.55, 0.15, 1.45)), Vector((-1.08, 0.32, 1.85)), 0.088, 0.022),  # Mid-left dome filler!
    ]

    frond_anchors = []
    for idx, mid_off, tip_off, r0, r_tip in limb_specs:
        p0 = trunk_pts[idx]
        p_mid = p0 + mid_off
        p_tip = p0 + tip_off
        b_pts = []
        b_rads = []
        for s in range(6):
            t = s / 5.0
            pt = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p_mid + t ** 2 * p_tip
            b_pts.append(pt)
            b_rads.append(r0 * (1 - t) + r_tip * t)
        _sweep_tube(bm_bark, b_pts, b_rads, segs=7)

        # Spawn 3 arching secondary twigs from each limb
        for sub_k in range(3):
            t_br = 0.28 + sub_k * 0.30
            sb0 = (1 - t_br) ** 2 * p0 + 2 * (1 - t_br) * t_br * p_mid + t_br ** 2 * p_tip
            yaw_off = (sub_k - 1) * 0.62 + rng.uniform(-0.20, 0.20)
            base_dir = (p_tip - p0)
            base_dir.z = 0.0
            if base_dir.length < 0.01:
                base_dir = Vector((1, 0, 0))
            base_dir.normalize()
            dir_sub = Matrix.Rotation(yaw_off, 3, "Z") @ base_dir
            ln_sub = rng.uniform(0.68, 1.15)
            sb1 = sb0 + dir_sub * (ln_sub * 0.50) + Vector((0, 0, rng.uniform(0.28, 0.52)))
            sb2 = sb0 + dir_sub * ln_sub + Vector((0, 0, rng.uniform(-0.18, 0.18)))
            s_pts = [sb0, sb0.lerp(sb1, 0.5) + Vector((0, 0, 0.10)), sb1, sb1.lerp(sb2, 0.5), sb2]
            _sweep_tube(bm_bark, s_pts, [0.032, 0.025, 0.019, 0.014, 0.009], segs=5)
            for f_t in (0.24, 0.44, 0.64, 0.82, 0.98):
                ap = (1 - f_t) ** 2 * sb0 + 2 * (1 - f_t) * f_t * sb1 + f_t ** 2 * sb2
                frond_anchors.append(ap)
        # Anchor directly along entire upper arch of primary limbs too (zero naked sticks!)
        for f_t in (0.22, 0.38, 0.54, 0.70, 0.84, 0.96):
            ap = (1 - f_t) ** 2 * p0 + 2 * (1 - f_t) * f_t * p_mid + f_t ** 2 * p_tip
            frond_anchors.append(ap)

    # Add lush cascading weeping willow fronds (~380 tendrils) clothed in thousands of delicate leaves!
    def min_safe_z(x, y):
        if -3.20 <= x <= -0.60 and -5.45 <= y <= 0.50:
            return _bridge_deck_z(y) + 0.88
        if y < -0.35:
            return WATER_Z + 0.18
        return STREET_Z + 0.42

    breeze = Vector((0.20, -0.14, 0.0))
    for ap in frond_anchors:
        for _ in range(2):
            start = ap + Vector((rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20), rng.uniform(-0.08, 0.12)))
            z_floor = min_safe_z(start.x, start.y)
            max_drop = max(0.45, start.z - z_floor)
            drop = min(max_drop, rng.uniform(1.45, 3.15))
            sway_f = rng.uniform(0.65, 1.35)
            n_seg = 9
            f_pts = []
            for s in range(n_seg + 1):
                u = s / n_seg
                pt = Vector((
                    start.x + breeze.x * sway_f * (u ** 1.45) + 0.04 * math.sin(u * 3.5 + start.x),
                    start.y + breeze.y * sway_f * (u ** 1.45) + 0.04 * math.cos(u * 3.5 + start.y),
                    start.z - drop * (u ** 1.06),
                ))
                zf = min_safe_z(pt.x, pt.y)
                if pt.z < zf:
                    pt.z = zf
                f_pts.append(pt)

            _sweep_tube(bm_leaf, f_pts, [0.006 * (1.0 - 0.55 * s / n_seg) for s in range(n_seg + 1)], segs=4, cap_ends=False)

            for s in range(1, n_seg + 1):
                p_prev = f_pts[s - 1]
                p_cur = f_pts[s]
                for frac in (0.30, 0.78):
                    base_l = p_prev.lerp(p_cur, frac)
                    for side in (-1, 1):
                        ang_z = rng.uniform(0, 6.28)
                        l_len = rng.uniform(0.12, 0.18)
                        l_wid = rng.uniform(0.020, 0.029)
                        out_v = Vector((math.cos(ang_z), math.sin(ang_z), -rng.uniform(0.65, 1.25))).normalized()
                        side_v = out_v.cross(Vector((0, 0, 1)))
                        if side_v.length < 0.01:
                            side_v = Vector((1, 0, 0))
                        side_v.normalize()
                        v0 = bm_leaf.verts.new(base_l)
                        v1 = bm_leaf.verts.new(base_l + out_v * (l_len * 0.42) + side_v * l_wid)
                        v2 = bm_leaf.verts.new(base_l + out_v * l_len)
                        v3 = bm_leaf.verts.new(base_l + out_v * (l_len * 0.42) - side_v * l_wid)
                        try:
                            bm_leaf.faces.new([v0, v1, v2, v3])
                        except ValueError:
                            pass

    _link_obj("Willow_Stone_TreeWell", bm_well, mats["bridge_stone"], col)
    _link_obj("Hero_Weeping_Willow_Trunk", bm_bark, mats["willow_bark"], col, smooth=True)
    _link_obj("Hero_Weeping_Willow_Fronds", bm_leaf, mats["willow_leaf"], col, smooth=False)


# =============================================================================
# 3. STORYTELLING PROPS: OILED-PAPER UMBRELLA, CLAY JARS, BAMBOO, LOTUS, STONE LANTERN & RAIN
# =============================================================================
def build_storytelling_props(mats, col):
    rng = random.Random(777)

    # --- A. Open Crimson-Amber Oiled-Paper Umbrella (油纸伞) resting prominently on Front-East Bridge Landing ---
    # Resting tilted poetically right next to the south-east drum stone of the bridge (-0.28, -5.26, STREET_Z)
    # so its painted crimson-gold plum-blossom canopy shines unobstructed in hero & alt!
    bm_umb = bmesh.new()
    uv_umb = bm_umb.loops.layers.uv.new("UVMap")
    bm_umb_wood = bmesh.new()
    bm_umb_brass = bmesh.new()

    umb_origin = Vector((-0.34, -5.42, STREET_Z + 0.30))
    umb_rot = Euler((math.radians(46.0), math.radians(-20.0), math.radians(-30.0)), "XYZ").to_matrix().to_4x4()
    m_umb = Matrix.Translation(umb_origin) @ umb_rot

    r_canopy = 0.54
    h_dome = 0.165
    n_ribs = 24
    n_rings = 5

    # Conical slightly scalloped dome with polar UV mapping to umbrella_oilpaper.png!
    apex_v = bm_umb.verts.new(m_umb @ Vector((0.0, 0.0, h_dome)))
    rings_u = []
    for ir in range(1, n_rings + 1):
        rf = ir / n_rings
        rad = r_canopy * rf
        # Subtle graceful pagoda-umbrella profile curve
        z_r = h_dome * (1.0 - (rf ** 1.18))
        ring = []
        for ia in range(n_ribs):
            ang = 2 * math.pi * (ia / n_ribs)
            pt = m_umb @ Vector((rad * math.cos(ang), rad * math.sin(ang), z_r))
            u = 0.5 + 0.48 * rf * math.cos(ang)
            v = 0.5 + 0.48 * rf * math.sin(ang)
            ring.append((bm_umb.verts.new(pt), u, v))
        rings_u.append(ring)

    # Center triangle fan
    for ia in range(n_ribs):
        na = (ia + 1) % n_ribs
        v1, u1, vv1 = rings_u[0][ia]
        v2, u2, vv2 = rings_u[0][na]
        f = bm_umb.faces.new([apex_v, v1, v2])
        for lp, uv in zip(f.loops, [(0.5, 0.5), (u1, vv1), (u2, vv2)]):
            lp[uv_umb].uv = uv
    # Outer quad rings
    for ir in range(n_rings - 1):
        for ia in range(n_ribs):
            na = (ia + 1) % n_ribs
            v00, u00, vv00 = rings_u[ir][ia]
            v10, u10, vv10 = rings_u[ir][na]
            v11, u11, vv11 = rings_u[ir + 1][na]
            v01, u01, vv01 = rings_u[ir + 1][ia]
            f = bm_umb.faces.new([v00, v01, v11, v10])
            for lp, uv in zip(f.loops, [(u00, vv00), (u01, vv01), (u11, vv11), (u10, vv10)]):
                lp[uv_umb].uv = uv

    # Bamboo central shaft, handle ferrule & 24 delicate under-canopy ribs + stretchers
    _cyl(bm_umb_wood, m_umb @ Vector((0, 0, -0.52)), m_umb @ Vector((0, 0, h_dome + 0.05)), 0.011, 0.009, segs=8)
    _cyl(bm_umb_brass, m_umb @ Vector((0, 0, h_dome + 0.01)), m_umb @ Vector((0, 0, h_dome + 0.07)), 0.018, 0.008, segs=8)
    _cyl(bm_umb_wood, m_umb @ Vector((0, 0, -0.54)), m_umb @ Vector((0, 0, -0.44)), 0.018, 0.015, segs=8)
    for ia in range(0, n_ribs, 2):
        ang = 2 * math.pi * (ia / n_ribs)
        p_tip = m_umb @ Vector((r_canopy * math.cos(ang), r_canopy * math.sin(ang), -0.006))
        p_mid = m_umb @ Vector((r_canopy * 0.45 * math.cos(ang), r_canopy * 0.45 * math.sin(ang), h_dome * 0.55 - 0.008))
        _cyl(bm_umb_wood, m_umb @ Vector((0, 0, h_dome - 0.01)), p_tip, 0.004, 0.003, segs=4)
        _cyl(bm_umb_wood, m_umb @ Vector((0, 0, -0.04)), p_mid, 0.0035, 0.003, segs=4)

    _link_obj("Prop_OilPaper_Umbrella_Canopy", bm_umb, mats["umbrella_paper"], col, smooth=True)
    _link_obj("Prop_OilPaper_Umbrella_Frame", bm_umb_wood, mats["warm_wood"], col, smooth=True)
    _link_obj("Prop_OilPaper_Umbrella_Cap", bm_umb_brass, mats["brass"], col, smooth=True)

    # --- B. Stacked Glazed Clay Shaoxing Wine / Tea Jars (绍兴陶茶坛) with Red Cloth Seals ---
    bm_jars = bmesh.new()
    bm_cloth = bmesh.new()
    bm_rack = bmesh.new()

    def add_clay_jar(pos, rad=0.17, h=0.44):
        cx, cy, cz = pos
        # Lathe profile for classic bulbous Shaoxing wine/tea jar
        prof = [
            (0.00, 0.62),
            (0.18, 0.88),
            (0.45, 1.00),
            (0.72, 0.90),
            (0.88, 0.58),
            (0.95, 0.52),
            (1.00, 0.60),
        ]
        segs = 14
        rings = []
        for zf, rf in prof:
            r_cur = rad * rf
            z_cur = cz + h * zf
            rings.append([bm_jars.verts.new((cx + r_cur * math.cos(2 * math.pi * k / segs), cy + r_cur * math.sin(2 * math.pi * k / segs), z_cur)) for k in range(segs)])
        for i in range(len(rings) - 1):
            for k in range(segs):
                nk = (k + 1) % segs
                bm_jars.faces.new([rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]])
        bm_jars.faces.new(list(reversed(rings[0])))
        bm_jars.faces.new(rings[-1])
        # Traditional crimson-cloth mouth seal cap!
        _cyl(bm_cloth, (cx, cy, cz + h * 0.86), (cx, cy, cz + h * 1.04), rad * 0.62, rad * 0.54, segs=12)

    # Cluster 1: West teahouse porch corner beside the white wall
    for pos, r, h in [
        ((0.76, 1.72, STREET_Z), 0.19, 0.48),
        ((0.78, 2.15, STREET_Z), 0.17, 0.42),
        ((0.46, 1.94, STREET_Z), 0.16, 0.38),
        ((0.72, 1.92, STREET_Z + 0.44), 0.14, 0.34),
    ]:
        add_clay_jar(pos, r, h)

    # Cluster 2: East bamboo waterside lane (visible in alt view!)
    for pos, r, h in [
        ((5.52, 0.92, STREET_Z), 0.19, 0.48),
        ((5.54, 1.36, STREET_Z), 0.17, 0.42),
        ((5.50, 1.14, STREET_Z + 0.44), 0.14, 0.34),
    ]:
        add_clay_jar(pos, r, h)

    # Wooden duckboard tray under west jar cluster
    ret_tr = bmesh.ops.create_cube(bm_rack, size=1.0)
    bmesh.ops.transform(bm_rack, matrix=Matrix.Translation((0.68, 1.94, STREET_Z + 0.02)) @ Matrix.Diagonal((0.72, 0.84, 0.04, 1.0)), verts=ret_tr["verts"])

    _link_obj("Props_Shaoxing_Clay_Jars", bm_jars, mats["clay_jar"], col, smooth=True)
    _link_obj("Props_Jar_Red_Cloth_Seals", bm_cloth, mats["tassel_red"], col, smooth=True)
    _link_obj("Props_Jar_Wood_Rack", bm_rack, mats["dark_timber"], col)

    # Woven Jiangnan Fisherman's Bamboo Rain-Hat (竹斗笠) resting beside the west teahouse steps & clay jars!
    bm_hat = bmesh.new()
    hat_c = Vector((0.18, 1.15, STREET_Z + 0.015))
    hat_m = Matrix.Translation(hat_c) @ Euler((math.radians(12.0), math.radians(-8.0), 0.0), "XYZ").to_matrix().to_4x4()
    h_apex = bm_hat.verts.new(hat_m @ Vector((0, 0, 0.22)))
    h_ring_mid = [bm_hat.verts.new(hat_m @ Vector((0.20 * math.cos(2 * math.pi * k / 20), 0.20 * math.sin(2 * math.pi * k / 20), 0.11))) for k in range(20)]
    h_ring_rim = [bm_hat.verts.new(hat_m @ Vector((0.36 * math.cos(2 * math.pi * k / 20), 0.36 * math.sin(2 * math.pi * k / 20), 0.0))) for k in range(20)]
    for k in range(20):
        nk = (k + 1) % 20
        bm_hat.faces.new([h_apex, h_ring_mid[k], h_ring_mid[nk]])
        bm_hat.faces.new([h_ring_mid[k], h_ring_rim[k], h_ring_rim[nk], h_ring_mid[nk]])
    _link_obj("Props_Bamboo_Rain_Hat", bm_hat, mats["bamboo_woven"], col, smooth=True)

    # --- C. Slender Emerald Bamboo Clumps (翠竹映粉墙) ---
    bm_b_stalk = bmesh.new()
    bm_b_leaf = bmesh.new()

    bamboo_origins = [
        # East whitewashed gable wall clump ("粉墙黛瓦映翠竹" — gorgeous in alt & hero!)
        (5.52, 2.35, 3.85, 0.08, -0.05),
        (5.64, 2.68, 4.40, 0.12, 0.06),
        (5.48, 3.05, 3.55, 0.05, 0.10),
        (5.66, 3.38, 4.15, 0.14, -0.08),
        (5.52, 3.72, 3.30, 0.07, 0.09),
        # Far back-left misty courtyard corner framing behind willow
        (-5.42, 4.45, 4.20, 0.10, -0.08),
        (-5.15, 4.78, 3.75, 0.14, 0.06),
        (-5.55, 4.95, 4.55, 0.08, -0.10),
        (-4.88, 5.10, 3.45, 0.12, -0.04),
    ]
    for bx, by, bh, lean_x, lean_y in bamboo_origins:
        n_nodes = 10
        pts = []
        rads = []
        for s in range(n_nodes + 1):
            t = s / n_nodes
            pt = Vector((bx + lean_x * (t ** 1.8) * bh * 0.25, by + lean_y * (t ** 1.8) * bh * 0.25, STREET_Z + bh * t))
            pts.append(pt)
            rads.append(0.030 * (1.0 - 0.55 * t))
        _sweep_tube(bm_b_stalk, pts, rads, segs=7)
        # Bamboo nodal rings + delicate branching leaf fans on upper half!
        for s in range(1, n_nodes):
            _cyl(bm_b_stalk, pts[s] - Vector((0, 0, 0.012)), pts[s] + Vector((0, 0, 0.012)), rads[s] * 1.18, rads[s] * 1.18, segs=7)
            if s >= 4:
                for tw in range(2):
                    ang = rng.uniform(0, 6.28)
                    twig_dir = Vector((math.cos(ang), math.sin(ang), rng.uniform(0.15, 0.55))).normalized()
                    tw_tip = pts[s] + twig_dir * rng.uniform(0.32, 0.58)
                    _cyl(bm_b_stalk, pts[s], tw_tip, 0.006, 0.003, segs=4)
                    # Fan of 5 crisp bamboo leaf blades at twig tip
                    for lf in range(5):
                        la = ang + (lf - 2) * 0.34
                        ldir = Vector((math.cos(la), math.sin(la), rng.uniform(-0.42, 0.08))).normalized()
                        sv = ldir.cross(Vector((0, 0, 1)))
                        sv = sv.normalized() if sv.length > 0.01 else Vector((1, 0, 0))
                        llen = rng.uniform(0.16, 0.24)
                        lwid = 0.024
                        lb = pts[s].lerp(tw_tip, rng.uniform(0.55, 1.0))
                        v0 = bm_b_leaf.verts.new(lb)
                        v1 = bm_b_leaf.verts.new(lb + ldir * (llen * 0.38) + sv * lwid)
                        v2 = bm_b_leaf.verts.new(lb + ldir * llen)
                        v3 = bm_b_leaf.verts.new(lb + ldir * (llen * 0.38) - sv * lwid)
                        try:
                            bm_b_leaf.faces.new([v0, v1, v2, v3])
                        except ValueError:
                            pass

    _link_obj("Props_Bamboo_Stalks", bm_b_stalk, mats["bamboo_stalk"], col, smooth=True)
    _link_obj("Props_Bamboo_Leaves", bm_b_leaf, mats["bamboo_leaf"], col)

    # --- D. Floating Lotus Pads (荷叶) & Pale Pink Lotus Buds in Quiet Canal Pockets ---
    bm_lotus = bmesh.new()
    bm_bud = bmesh.new()
    lotus_specs = [
        # Quiet pocket under weeping willow (north-left canal)
        (-5.25, -0.82, 0.24), (-4.78, -0.68, 0.19), (-4.42, -1.08, 0.27),
        (-3.95, -0.78, 0.18), (-4.96, -1.32, 0.22), (-3.65, -1.25, 0.16),
        # Quiet pocket near front-left embankment
        (-5.18, -4.18, 0.25), (-4.68, -4.32, 0.18), (-4.25, -3.96, 0.22),
        (-3.82, -4.28, 0.16),
        # Quiet pocket far east canal corner
        (5.22, -4.15, 0.23), (4.76, -4.32, 0.18),
    ]
    for lx, ly, lrad in lotus_specs:
        notch_ang = rng.uniform(0, 6.28)
        n_s = 14
        # Slightly cupped lotus leaf with classic V-notch!
        vc = bm_lotus.verts.new((lx, ly, WATER_Z + 0.012))
        ring = []
        for k in range(n_s):
            a = notch_ang + 0.16 + (2 * math.pi - 0.32) * (k / (n_s - 1))
            r_wav = lrad * (1.0 + 0.06 * math.sin(k * 2.3))
            z_wav = WATER_Z + 0.024 + 0.012 * math.sin(k * 1.7)
            ring.append(bm_lotus.verts.new((lx + r_wav * math.cos(a), ly + r_wav * math.sin(a), z_wav)))
        for k in range(n_s - 1):
            bm_lotus.faces.new([vc, ring[k], ring[k + 1]])

    # 2 delicate pale-pink lotus buds rising gracefully from the lotus pads
    for bx, by in [(-4.65, -0.95), (-4.92, -4.16)]:
        _cyl(bm_lotus, (bx, by, WATER_Z - 0.10), (bx, by, WATER_Z + 0.22), 0.010, 0.008, segs=6)
        ret_bd = bmesh.ops.create_uvsphere(bm_bud, u_segments=10, v_segments=8, radius=0.055)
        for v in ret_bd["verts"]:
            if v.co.z > 0:
                t = v.co.z / 0.055
                v.co.x *= (1.0 - 0.55 * t)
                v.co.y *= (1.0 - 0.55 * t)
                v.co.z *= 1.65
            v.co += Vector((bx, by, WATER_Z + 0.26))

    _link_obj("Props_Canal_Lotus_Pads", bm_lotus, mats["lotus_pad"], col, smooth=True)
    _link_obj("Props_Canal_Lotus_Buds", bm_bud, mats["lotus_bud"], col, smooth=True)

    # --- E. Carved Stone Dock Bollards & Back-Street Stone Garden Lantern (石灯笼) ---
    bm_stones = bmesh.new()
    bm_slan_glow = bmesh.new()

    # Low weathered stone mooring bollards on front bank & north bank
    for (px, py, h) in [(3.95, -5.05, 0.44), (-4.75, -5.02, 0.42), (-0.72, 0.65, 0.40)]:
        _cyl(bm_stones, (px, py, STREET_Z), (px, py, STREET_Z + h), 0.13, 0.11, segs=8)
        _cyl(bm_stones, (px, py, STREET_Z + h), (px, py, STREET_Z + h + 0.06), 0.125, 0.09, segs=8)

    # Carved Traditional Stone Garden Lantern (石灯笼) on back riverside street (-2.65, +3.65, STREET_Z)
    sx, sy, sz = -2.65, 3.65, STREET_Z
    _cyl(bm_stones, (sx, sy, sz), (sx, sy, sz + 0.16), 0.30, 0.24, segs=6)          # Hexagonal base
    _cyl(bm_stones, (sx, sy, sz + 0.16), (sx, sy, sz + 0.96), 0.12, 0.10, segs=6)   # Column shaft
    _cyl(bm_stones, (sx, sy, sz + 0.96), (sx, sy, sz + 1.08), 0.24, 0.26, segs=6)   # Platform
    # 6 tiny corner mullions around glowing firebox
    for k in range(6):
        a = 2 * math.pi * k / 6
        _cyl(bm_stones, (sx + 0.18 * math.cos(a), sy + 0.18 * math.sin(a), sz + 1.08), (sx + 0.18 * math.cos(a), sy + 0.18 * math.sin(a), sz + 1.38), 0.025, 0.025, segs=6)
    _cyl(bm_slan_glow, (sx, sy, sz + 1.10), (sx, sy, sz + 1.36), 0.13, 0.13, segs=8) # Warm glowing core
    _cyl(bm_stones, (sx, sy, sz + 1.38), (sx, sy, sz + 1.62), 0.38, 0.08, segs=6)   # Flared hexagonal roof cap
    _cyl(bm_stones, (sx, sy, sz + 1.62), (sx, sy, sz + 1.72), 0.07, 0.02, segs=6)   # Finial

    ld = bpy.data.lights.new(name="Stone_Garden_Lantern_Light", type="POINT")
    ld.color = (1.0, 0.56, 0.22)
    ld.energy = 32.0
    ld.shadow_soft_size = 0.14
    lo = bpy.data.objects.new(name="Stone_Garden_Lantern_Light", object_data=ld)
    lo.location = (sx, sy, sz + 1.24)
    col.objects.link(lo)

    _link_obj("Props_Stone_Bollards_And_Lantern", bm_stones, mats["bridge_stone"], col)
    _link_obj("Props_Stone_Lantern_Core", bm_slan_glow, mats["lantern_boat"], col, smooth=True)

    # --- F. Delicate Sparse Fine Misty Spring Rain Threads (江南烟雨细丝) ---
    # Ultra-gossamer translucent rain streaks (never thick wires!), keeping a 2.8m safety zone clear of close-up lenses!
    bm_rain = bmesh.new()
    rain_slant = Vector((0.15, -0.06, -1.0)).normalized()
    cam_close1_pos = Vector((5.45, -5.85, 2.30))
    cam_close2_pos = Vector((-0.35, -8.85, 3.85))
    for _ in range(210):
        rx = rng.uniform(-5.5, 5.5)
        ry = rng.uniform(-4.8, 4.2)
        rz = rng.uniform(1.15, 7.6)
        p_r = Vector((rx, ry, rz))
        # Keep clear of solid teahouse main interior volume
        if (1.05 <= rx <= 5.25) and (-1.45 <= ry <= 4.85) and (rz < 6.45):
            continue
        # Keep clear of close-up camera lenses so no rain thread ever looks like a wire!
        if (p_r - cam_close1_pos).length < 3.2 or (p_r - cam_close2_pos).length < 3.2:
            continue
        rlen = rng.uniform(0.28, 0.56)
        rrad = rng.uniform(0.0009, 0.0014)
        _cyl(bm_rain, p_r, p_r + rain_slant * rlen, rrad, rrad * 0.35, segs=4)

    _link_obj("Atmosphere_Spring_Rain_Threads", bm_rain, mats["rain_thread"], col, smooth=False, cast_shadow=False)
