"""Open Antique Hardcover Book Base, Curved Layered Pages, Spine Canyon Brook & Arched Footbridge.

Core structural innovation: ZERO flat square plinth — an unmistakably open ~148° antique leather book
with curved sinusoidal parchment spreads, 34 visibly stacked deckled page edges, curled corner pages,
crimson silk bookmark ribbon, glowing central spine brook with waterfall, and arched timber-rope footbridge.
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

# ==============================================================================
# SHARED PARAMETRIC OPEN-BOOK SURFACE MATH (imported by all scene builders!)
# ==============================================================================
COVER_HALF_X = 5.85      # Total width ~11.7m
COVER_HALF_Y = 4.05      # Total depth ~8.1m
PAGE_HALF_X = 5.36       # Page block fore-edge
PAGE_HALF_Y = 3.68       # Page block head/tail edge
SPINE_HINGE_X = 0.42     # Where rigid cover boards begin
COVER_TILT_RAD = math.radians(16.2)  # 180 - 2*16.2 = 147.6 deg open book!
BOARD_THICKNESS = 0.19


def cover_top_z(x):
    """Top surface Z of the rigid angled leather cover board (and rounded spine cradle)."""
    ax = abs(x)
    if ax <= SPINE_HINGE_X:
        u = ax / SPINE_HINGE_X
        return -0.06 + 0.08 * (u * u)
    return 0.02 + (ax - SPINE_HINGE_X) * math.tan(COVER_TILT_RAD)


def page_block_thickness(x):
    """Vertical thickness of the stacked parchment page block from cover up to top page surface.

    Creates the classic voluptuous open-book double-bell arch:
    - Deep canyon crease at spine (x=0)
    - Steep curved parchment rise into lush convex page crown around |x|=2.4..3.8
    - Graceful slight downward lip curl at the fore-edge |x|=5.36!
    """
    ax = min(abs(x), PAGE_HALF_X)
    u = ax / PAGE_HALF_X  # 0 at spine -> 1 at outer page fore-edge
    # Smooth S-rise from spine + bold bell swell + gentle fore-edge compression
    spine_dip = 0.28 + 0.56 * (1.0 - math.exp(-u * 6.5))
    arch_swell = 0.58 * math.sin(math.pi * (u ** 0.78))
    fore_taper = -0.22 * (u ** 2.4)
    return spine_dip + arch_swell + fore_taper


def book_surface_z(x, y):
    """Exact top parchment surface height Z at any (x, y) on the open book spread."""
    base = cover_top_z(x) + page_block_thickness(x)
    # Subtle natural parchment ripple along Y (gentle 2.5cm organic undulation)
    ny = max(-1.0, min(1.0, y / PAGE_HALF_Y))
    ax = min(abs(x), PAGE_HALF_X)
    u = ax / PAGE_HALF_X
    # Very slight lift at front/back outer corners for handcrafted paper softness
    corner_lift = 0.045 * (u ** 1.8) * (ny ** 4)
    # Deepen central spine canyon channel for the woodland brook (|x| < 0.58)
    brook_carve = 0.0
    if abs(x) < 0.65:
        c = math.cos(abs(x) / 0.65 * math.pi * 0.5) ** 2
        # Slight downhill slope toward front (-Y) so water cascades naturally forward!
        y_slope = 0.16 * (ny * 0.5 + 0.5)
        brook_carve = -0.26 * c + y_slope * c
    return base + corner_lift + brook_carve


def book_surface_normal(x, y, eps=0.05):
    """Approximate upward normal vector of the curved top page surface."""
    dzdx = (book_surface_z(x + eps, y) - book_surface_z(x - eps, y)) / (2.0 * eps)
    dzdy = (book_surface_z(x, y + eps) - book_surface_z(x, y - eps)) / (2.0 * eps)
    return Vector((-dzdx, -dzdy, 1.0)).normalized()


def brook_water_z(y):
    """Stepped waterfall height profile of the central Spine Canyon Brook along Y."""
    # Back (+3.3) is higher, cascading in 3 gentle pools toward front (-3.68)
    ny = max(-1.0, min(1.0, y / PAGE_HALF_Y))
    base = 0.36 + 0.24 * (ny * 0.5 + 0.5)
    # Smooth step cascades at y = +1.35, -0.35, -2.35
    step1 = 0.065 * (0.5 + 0.5 * math.tanh((y - 1.35) * 4.5))
    step2 = 0.065 * (0.5 + 0.5 * math.tanh((y + 0.35) * 4.5))
    step3 = 0.055 * (0.5 + 0.5 * math.tanh((y + 2.35) * 5.0))
    return base + step1 + step2 + step3


# ==============================================================================
# BMESH HELPERS
# ==============================================================================
def link_obj(name, mesh, col, mat=None):
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if mat is not None:
        if isinstance(mat, list):
            for m in mat:
                obj.data.materials.append(m)
        else:
            obj.data.materials.append(mat)
    return obj


def set_smooth(mesh, smooth=True):
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def add_box(bm, center, size, rot_euler=(0.0, 0.0, 0.0), mat_idx=0):
    mat = Matrix.Translation(center) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
    return ret["verts"]


def add_tube(bm, points, radii, segs=12, cap_ends=True, mat_idx=0):
    """Sweep a circular cross-section along 3D centerline points."""
    rings = []
    n = len(points)
    prev_up = Vector((0, 0, 1))
    for i, pt in enumerate(points):
        p = Vector(pt)
        if i == 0:
            tang = (Vector(points[1]) - p).normalized()
        elif i == n - 1:
            tang = (p - Vector(points[i - 1])).normalized()
        else:
            tang = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 0, 1))
        if abs(tang.dot(prev_up)) > 0.96:
            ref = Vector((1, 0, 0)) if abs(tang.x) < 0.8 else Vector((0, 1, 0))
        else:
            ref = prev_up
        side = tang.cross(ref).normalized()
        up = side.cross(tang).normalized()
        prev_up = up
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            v = bm.verts.new(p + (side * math.cos(ang) + up * math.sin(ang)) * r)
            ring.append(v)
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
    if cap_ends and len(rings) >= 2:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_idx
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_idx


# ==============================================================================
# 1. ANTIQUE LEATHER COVER BOARDS, RIBBED SPINE, MARBLED ENDPAPERS & BRASS CORNERS
# ==============================================================================
def build_leather_cover_and_spine(col, mats):
    """Build thick beveled open leather cover boards, rounded ribbed spine, gold filigree & brass corners."""
    bm = bmesh.new()
    # Materials on cover mesh: 0=leather, 1=leather_emerald, 2=gold, 3=endpaper
    tan_t = math.tan(COVER_TILT_RAD)
    cos_t = math.cos(COVER_TILT_RAD)
    sin_t = math.sin(COVER_TILT_RAD)

    # --- A. Left & Right Stiff Beveled Hardcover Boards ---
    for side in (-1, 1):
        # Local board frame: origin at spine hinge (side*SPINE_HINGE_X, 0, 0.02)
        # Outward along board = (side*cos_t, 0, sin_t), Normal upward = (-side*sin_t, 0, cos_t)
        board_len = (COVER_HALF_X - SPINE_HINGE_X) / cos_t
        board_w = COVER_HALF_Y * 2.0
        half_len = board_len * 0.5

        origin = Vector((side * SPINE_HINGE_X, 0.0, 0.02))
        u_dir = Vector((side * cos_t, 0.0, sin_t))
        v_dir = Vector((0.0, 1.0, 0.0))
        n_dir = Vector((-side * sin_t, 0.0, cos_t))

        center = origin + u_dir * half_len - n_dir * (BOARD_THICKNESS * 0.5)
        # Rotation matrix matching (u_dir, v_dir, n_dir)
        rot = Matrix((
            (u_dir.x, v_dir.x, n_dir.x, 0),
            (u_dir.y, v_dir.y, n_dir.y, 0),
            (u_dir.z, v_dir.z, n_dir.z, 0),
            (0, 0, 0, 1),
        ))
        if rot.determinant() < 0:
            # Keep right-handed frame for left side
            rot = Matrix((
                (-u_dir.x, v_dir.x, n_dir.x, 0),
                (-u_dir.y, v_dir.y, n_dir.y, 0),
                (-u_dir.z, v_dir.z, n_dir.z, 0),
                (0, 0, 0, 1),
            ))

        m_board = Matrix.Translation(center) @ rot @ Matrix.Diagonal((board_len, board_w, BOARD_THICKNESS, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m_board)
        b_edges = list({e for v in ret["verts"] for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=b_edges, offset=0.042, segments=2, affect="EDGES", clamp_overlap=True)
        for v in bm.verts:
            pass

        # --- Inside Emerald Marbled Endpaper Sheet (resting cleanly on top of board) ---
        ep_len = board_len - 0.34
        ep_w = board_w - 0.34
        ep_center = origin + u_dir * (half_len - 0.02) + n_dir * 0.008
        m_ep = Matrix.Translation(ep_center) @ rot @ Matrix.Diagonal((ep_len, ep_w, 0.014, 1.0))
        ret_ep = bmesh.ops.create_cube(bm, size=1.0, matrix=m_ep)
        for v in ret_ep["verts"]:
            for f in v.link_faces:
                f.material_index = 3

        # --- Gold Filigree Recessed Border Frame (both inside top margin & underside cover!) ---
        for z_off, mat_i, inset, bar_w, bar_h in [
            (0.015, 2, 0.14, 0.042, 0.018),                        # Top inner gold-tooled border
            (-BOARD_THICKNESS - 0.004, 2, 0.24, 0.065, 0.024),     # Underside gold outer filigree frame
            (-BOARD_THICKNESS - 0.006, 1, 0.48, 0.18, 0.016),      # Underside emerald inlaid band
        ]:
            # 4 strips along board perimeter
            c_base = origin + u_dir * half_len + n_dir * z_off
            fl = board_len - inset * 2.0
            fw = board_w - inset * 2.0
            # Front & back gold bars
            for sy in (-1, 1):
                p = c_base + v_dir * (sy * (fw * 0.5))
                m_bar = Matrix.Translation(p) @ rot @ Matrix.Diagonal((fl, bar_w, bar_h, 1.0))
                r_b = bmesh.ops.create_cube(bm, size=1.0, matrix=m_bar)
                for vv in r_b["verts"]:
                    for f in vv.link_faces:
                        f.material_index = mat_i
            # Outer & inner gold bars
            for su in (-1, 1):
                p = c_base + u_dir * (su * (fl * 0.5))
                m_bar = Matrix.Translation(p) @ rot @ Matrix.Diagonal((bar_w, fw + bar_w, bar_h, 1.0))
                r_b = bmesh.ops.create_cube(bm, size=1.0, matrix=m_bar)
                for vv in r_b["verts"]:
                    for f in vv.link_faces:
                        f.material_index = mat_i

    # --- B. Rounded Leather Spine Shell Underneath (`x in [-0.46, +0.46]`) ---
    ny_seg = 24
    nx_seg = 16
    spine_rings_outer = []
    spine_rings_inner = []
    for iy in range(ny_seg + 1):
        y = -COVER_HALF_Y + (2.0 * COVER_HALF_Y) * (iy / ny_seg)
        r_out = []
        r_in = []
        for ix in range(nx_seg + 1):
            t = ix / nx_seg  # 0..1
            ang = math.pi * (1.0 - t)  # pi -> 0
            x = -0.46 * math.cos(ang)
            # Rounded downward belly under spine
            z_out = -0.17 - 0.24 * math.sin(ang)
            z_in = z_out + 0.16
            r_out.append(bm.verts.new((x, y, z_out)))
            r_in.append(bm.verts.new((x, y, z_in)))
        spine_rings_outer.append(r_out)
        spine_rings_inner.append(r_in)

    for iy in range(ny_seg):
        for ix in range(nx_seg):
            # Outer spine shell
            f1 = bm.faces.new((spine_rings_outer[iy][ix], spine_rings_outer[iy][ix + 1],
                               spine_rings_outer[iy + 1][ix + 1], spine_rings_outer[iy + 1][ix]))
            f1.material_index = 0
            # Inner spine cradle
            f2 = bm.faces.new((spine_rings_inner[iy][ix + 1], spine_rings_inner[iy][ix],
                               spine_rings_inner[iy + 1][ix], spine_rings_inner[iy + 1][ix + 1]))
            f2.material_index = 0
    # Cap front & back ends of rounded spine (very visible in hero!)
    for iy, rev in [(0, False), (ny_seg, True)]:
        for ix in range(nx_seg):
            quad = (spine_rings_outer[iy][ix], spine_rings_inner[iy][ix],
                    spine_rings_inner[iy][ix + 1], spine_rings_outer[iy][ix + 1])
            if rev:
                quad = tuple(reversed(quad))
            f = bm.faces.new(quad)
            f.material_index = 0

    # --- C. 6 Classic Raised Leather Spine Ribs + Gold-Leaf Spine Bands ---
    rib_ys = [-3.35, -2.05, -0.70, 0.70, 2.05, 3.35]
    for ry in rib_ys:
        pts = []
        for k in range(13):
            ang = math.pi * (1.0 - k / 12.0)
            x = -0.49 * math.cos(ang)
            z = -0.17 - 0.28 * math.sin(ang)
            pts.append((x, ry, z))
        add_tube(bm, pts, 0.075, segs=10, cap_ends=True, mat_idx=0)
        # Twin gilded lines flanking each raised rib
        for dy in (-0.11, 0.11):
            pts_g = [(p[0], ry + dy, p[2] + 0.02) for p in pts]
            add_tube(bm, pts_g, 0.022, segs=8, cap_ends=True, mat_idx=2)

    # Headband & tailband (classic striped woven spine lip at front & back spine ends!)
    for ey in (-PAGE_HALF_Y + 0.04, PAGE_HALF_Y - 0.04):
        pts_hb = []
        for k in range(11):
            ang = math.pi * (1.0 - k / 10.0)
            x = -0.42 * math.cos(ang)
            z = -0.05 - 0.14 * math.sin(ang)
            pts_hb.append((x, ey, z))
        add_tube(bm, pts_hb, 0.048, segs=8, cap_ends=True, mat_idx=2)

    # Box-project UV for marbled endpaper faces cleanly
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for loop in f.loops:
            co = loop.vert.co
            loop[uv_layer].uv = ((co.x / COVER_HALF_X) * 0.5 + 0.5, (co.y / COVER_HALF_Y) * 0.5 + 0.5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Book_Leather_Cover_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, False)
    cover_obj = link_obj("Antique_Book_Cover", mesh, col, [mats["leather"], mats["leather_emerald"], mats["gold"], mats["endpaper"]])

    # --- D. Ornate Riveted Brass Corner Protectors (all 4 outer corners!) ---
    bm_c = bmesh.new()
    for sx in (-1, 1):
        origin = Vector((sx * SPINE_HINGE_X, 0.0, 0.02))
        u_dir = Vector((sx * cos_t, 0.0, sin_t))
        v_dir = Vector((0.0, 1.0, 0.0))
        n_dir = Vector((-sx * sin_t, 0.0, cos_t))
        board_len = (COVER_HALF_X - SPINE_HINGE_X) / cos_t

        rot = Matrix((
            (u_dir.x, v_dir.x, n_dir.x, 0),
            (u_dir.y, v_dir.y, n_dir.y, 0),
            (u_dir.z, v_dir.z, n_dir.z, 0),
            (0, 0, 0, 1),
        ))
        if rot.determinant() < 0:
            rot = Matrix((
                (-u_dir.x, v_dir.x, n_dir.x, 0),
                (-u_dir.y, v_dir.y, n_dir.y, 0),
                (-u_dir.z, v_dir.z, n_dir.z, 0),
                (0, 0, 0, 1),
            ))

        for sy in (-1, 1):
            # Exact outer corner of cover board
            corner = origin + u_dir * board_len + v_dir * (sy * COVER_HALF_Y)
            arm = 0.88
            thk = BOARD_THICKNESS + 0.06
            # L-shaped brass corner clasp wrapping both outer edges + triangular top/bottom filigree plate
            # Arm along U (inward from outer edge)
            p1 = corner - u_dir * (arm * 0.5 - 0.03) - v_dir * (sy * 0.06) - n_dir * (BOARD_THICKNESS * 0.5)
            m1 = Matrix.Translation(p1) @ rot @ Matrix.Diagonal((arm, 0.22, thk, 1.0))
            bmesh.ops.create_cube(bm_c, size=1.0, matrix=m1)
            # Arm along V (inward from front/back edge)
            p2 = corner - u_dir * 0.06 - v_dir * (sy * (arm * 0.5 - 0.03)) - n_dir * (BOARD_THICKNESS * 0.5)
            m2 = Matrix.Translation(p2) @ rot @ Matrix.Diagonal((0.22, arm, thk, 1.0))
            bmesh.ops.create_cube(bm_c, size=1.0, matrix=m2)

            # Triangular brass corner faceplates (top and bottom of cover board)
            for zn in (0.028, -BOARD_THICKNESS - 0.028):
                a0 = corner + n_dir * zn + u_dir * 0.03 + v_dir * (sy * 0.03)
                a1 = a0 - u_dir * arm
                a2 = a0 - v_dir * (sy * arm)
                # Slightly thickened prism
                b0 = a0 - n_dir * (0.024 if zn > 0 else -0.024)
                b1 = a1 - n_dir * (0.024 if zn > 0 else -0.024)
                b2 = a2 - n_dir * (0.024 if zn > 0 else -0.024)
                va = [bm_c.verts.new(p) for p in (a0, a1, a2)]
                vb = [bm_c.verts.new(p) for p in (b0, b1, b2)]
                bm_c.faces.new(va)
                bm_c.faces.new(list(reversed(vb)))
                for k in range(3):
                    kn = (k + 1) % 3
                    bm_c.faces.new((va[k], vb[k], vb[kn], va[kn]))

            # 3 Raised dome brass rivets on each corner plate (top + bottom)
            for du, dv in [(0.18, 0.18), (0.60, 0.16), (0.16, 0.60)]:
                for zn in (0.042, -BOARD_THICKNESS - 0.042):
                    rp = corner - u_dir * du - v_dir * (sy * dv) + n_dir * zn
                    bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=0.048, matrix=Matrix.Translation(rp))

    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    mesh_c = bpy.data.meshes.new("Brass_Corner_Protectors_Mesh")
    bm_c.to_mesh(mesh_c)
    bm_c.free()
    set_smooth(mesh_c, True)
    link_obj("Book_Brass_Corners", mesh_c, col, mats["brass"])
    return cover_obj


# ==============================================================================
# 2. CURVED PARCHMENT PAGE BLOCKS, 34 STACKED DECKLED LAYERS & CURLED TOP PAGES
# ==============================================================================
def build_parchment_pages(col, mats):
    """Build volumetric curved parchment spreads, 34 physical deckled page strata, and 5 curling top pages."""
    # --- A. Left & Right Curved Page Blocks with Clean Manuscript UVs on Top Spreads ---
    nx = 40
    ny = 36
    for side, name, top_mat in [
        (-1, "Book_Pages_Left", mats["page_left"]),
        (1, "Book_Pages_Right", mats["page_right"]),
    ]:
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        # Mat 0 = printed top manuscript page, Mat 1 = striated page edge
        top_grid = []
        bot_grid = []
        x_start = 0.04 * side
        x_end = PAGE_HALF_X * side
        for iy in range(ny + 1):
            ty = iy / ny
            y = -PAGE_HALF_Y + 2.0 * PAGE_HALF_Y * ty
            row_t = []
            row_b = []
            for ix in range(nx + 1):
                tx = ix / nx
                x = x_start + (x_end - x_start) * tx
                zt = book_surface_z(x, y)
                zb = cover_top_z(x) + 0.015
                if zb > zt - 0.06:
                    zb = zt - 0.06
                row_t.append(bm.verts.new((x, y, zt)))
                row_b.append(bm.verts.new((x, y, zb)))
            top_grid.append(row_t)
            bot_grid.append(row_b)

        # Top surface faces (with exact UV mapping: PIL top y=0 -> V=1 -> Blender +Y back; PIL bottom y=h -> V=0 -> Blender -Y front!)
        for iy in range(ny):
            for ix in range(nx):
                if side > 0:
                    verts = (top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix])
                    u0, u1 = ix / nx, (ix + 1) / nx
                else:
                    verts = (top_grid[iy][ix + 1], top_grid[iy][ix], top_grid[iy + 1][ix], top_grid[iy + 1][ix + 1])
                    # Left page reads left-to-right from outer left (-5.36 -> u=0) to spine (0 -> u=1)!
                    u0, u1 = 1.0 - (ix + 1) / nx, 1.0 - ix / nx
                v0, v1 = iy / ny, (iy + 1) / ny
                f = bm.faces.new(verts)
                f.material_index = 0
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv

        # Bottom faces (resting on cover)
        for iy in range(ny):
            for ix in range(nx):
                if side > 0:
                    verts = (bot_grid[iy][ix + 1], bot_grid[iy][ix], bot_grid[iy + 1][ix], bot_grid[iy + 1][ix + 1])
                else:
                    verts = (bot_grid[iy][ix], bot_grid[iy][ix + 1], bot_grid[iy + 1][ix + 1], bot_grid[iy + 1][ix])
                f = bm.faces.new(verts)
                f.material_index = 1

        # Side walls (Front y=-PAGE_HALF_Y, Back y=+PAGE_HALF_Y, Fore-edge ix=nx, Spine ix=0)
        # Front & back
        for iy, rev in [(0, side < 0), (ny, side > 0)]:
            for ix in range(nx):
                q = (bot_grid[iy][ix], bot_grid[iy][ix + 1], top_grid[iy][ix + 1], top_grid[iy][ix])
                if rev:
                    q = tuple(reversed(q))
                f = bm.faces.new(q)
                f.material_index = 1
                for idx_l, loop in enumerate(f.loops):
                    u_e = (ix + (1 if idx_l in (1, 2) else 0)) / nx * 3.0
                    v_e = 1.0 if idx_l in (2, 3) else 0.0
                    loop[uv_layer].uv = (u_e, v_e)
        # Fore-edge & spine wall
        for ix, rev in [(nx, side < 0), (0, side > 0)]:
            for iy in range(ny):
                q = (bot_grid[iy][ix], bot_grid[iy + 1][ix], top_grid[iy + 1][ix], top_grid[iy][ix])
                if rev:
                    q = tuple(reversed(q))
                f = bm.faces.new(q)
                f.material_index = 1
                for idx_l, loop in enumerate(f.loops):
                    u_e = (iy + (1 if idx_l in (1, 2) else 0)) / ny * 3.0
                    v_e = 1.0 if idx_l in (2, 3) else 0.0
                    loop[uv_layer].uv = (u_e, v_e)

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        set_smooth(mesh, True)
        link_obj(name, mesh, col, [top_mat, mats["page_edge_0"]])

    # --- B. 34 Physically Stacked Deckled Page Strata Around Front, Back & Left/Right Fore-Edges ---
    # This guarantees crisp physical shadow lines between individual curved paper layers!
    bm_layers = bmesh.new()
    uv_l = bm_layers.loops.layers.uv.verify()
    rng = random.Random(1204)
    num_layers = 34

    for side in (-1, 1):
        for k in range(num_layers):
            frac = (k + 0.5) / num_layers  # 0.015 .. 0.985
            mat_i = k % 2
            # Subtle deckled overhang jitter per sheet (looks handcrafted, not extruded slab!)
            jitter_x = rng.uniform(-0.022, 0.032) + 0.045 * ((frac - 0.5) ** 2) * 2.5
            jitter_y = rng.uniform(-0.018, 0.028)
            sheet_h = 0.012

            # 1) Front & Back curved page-edge ledges (wrapping smoothly along the open-book curve!)
            for sy in (-1, 1):
                y_out = sy * (PAGE_HALF_Y + 0.012 + jitter_y)
                y_in = sy * (PAGE_HALF_Y - 0.14)
                segs = 28
                ring_top_out, ring_bot_out, ring_top_in, ring_bot_in = [], [], [], []
                for ix in range(segs + 1):
                    tx = ix / segs
                    x = side * (0.28 + (PAGE_HALF_X + jitter_x - 0.28) * tx)
                    zb = cover_top_z(x) + 0.02
                    zt = book_surface_z(x, sy * PAGE_HALF_Y) - 0.015
                    z_layer = zb + (zt - zb) * frac
                    ring_top_out.append(bm_layers.verts.new((x, y_out, z_layer + sheet_h * 0.5)))
                    ring_bot_out.append(bm_layers.verts.new((x, y_out, z_layer - sheet_h * 0.5)))
                    ring_top_in.append(bm_layers.verts.new((x, y_in, z_layer + sheet_h * 0.5)))
                    ring_bot_in.append(bm_layers.verts.new((x, y_in, z_layer - sheet_h * 0.5)))
                for ix in range(segs):
                    # Outer vertical ribbon + top/bottom bevel lip so light catches every page edge!
                    f_out = bm_layers.faces.new((ring_bot_out[ix], ring_bot_out[ix + 1], ring_top_out[ix + 1], ring_top_out[ix]))
                    f_top = bm_layers.faces.new((ring_top_out[ix], ring_top_out[ix + 1], ring_top_in[ix + 1], ring_top_in[ix]))
                    f_bot = bm_layers.faces.new((ring_bot_in[ix], ring_bot_in[ix + 1], ring_bot_out[ix + 1], ring_bot_out[ix]))
                    for f in (f_out, f_top, f_bot):
                        f.material_index = mat_i
                        for lp in f.loops:
                            lp[uv_l].uv = (ix / segs * 2.0, frac)

            # 2) Outer Left/Right Fore-Edge stacked strata
            segs_y = 22
            x_edge = side * (PAGE_HALF_X + 0.014 + jitter_x)
            x_in = side * (PAGE_HALF_X - 0.14)
            r_to, r_bo, r_ti, r_bi = [], [], [], []
            for iy in range(segs_y + 1):
                ty = iy / segs_y
                y = -PAGE_HALF_Y + 2.0 * PAGE_HALF_Y * ty
                # Subtle organic fore-edge paper deckle wave
                dw = 0.012 * math.sin(ty * math.pi * 5.0 + k * 0.7)
                xo = x_edge + side * dw
                zb = cover_top_z(PAGE_HALF_X) + 0.02
                zt = book_surface_z(side * PAGE_HALF_X, y) - 0.015
                z_layer = zb + (zt - zb) * frac
                r_to.append(bm_layers.verts.new((xo, y, z_layer + sheet_h * 0.5)))
                r_bo.append(bm_layers.verts.new((xo, y, z_layer - sheet_h * 0.5)))
                r_ti.append(bm_layers.verts.new((x_in, y, z_layer + sheet_h * 0.5)))
                r_bi.append(bm_layers.verts.new((x_in, y, z_layer - sheet_h * 0.5)))
            for iy in range(segs_y):
                f_out = bm_layers.faces.new((r_bo[iy], r_bo[iy + 1], r_to[iy + 1], r_to[iy]))
                f_top = bm_layers.faces.new((r_to[iy], r_to[iy + 1], r_ti[iy + 1], r_ti[iy]))
                f_bot = bm_layers.faces.new((r_bi[iy], r_bi[iy + 1], r_bo[iy + 1], r_bo[iy]))
                for f in (f_out, f_top, f_bot):
                    f.material_index = mat_i
                    for lp in f.loops:
                        lp[uv_l].uv = (iy / segs_y * 2.0, frac)

    bmesh.ops.recalc_face_normals(bm_layers, faces=bm_layers.faces)
    mesh_l = bpy.data.meshes.new("Stacked_Deckled_Pages_Mesh")
    bm_layers.to_mesh(mesh_l)
    bm_layers.free()
    set_smooth(mesh_l, False)
    link_obj("Book_Stacked_Page_Edges", mesh_l, col, [mats["page_edge_0"], mats["page_edge_1"]])

    # --- C. 5 Dynamically Curling Topmost Pages Lifting Off the Book Corners! ---
    # Each page starts flush on the spread and gracefully curls upward toward its outer corner!
    curl_specs = [
        # (name, side, y_sign, x_min_u, y_min_v, curl_height, extra_lift, mat)
        ("Curled_Page_FrontLeft_Top", -1, -1, 0.35, 0.38, 0.68, 0.045, mats["page_floating"]),
        ("Curled_Page_FrontLeft_Sub", -1, -1, 0.48, 0.48, 0.34, 0.022, mats["page_floating"]),
        ("Curled_Page_FrontRight_Top", 1, -1, 0.36, 0.40, 0.76, 0.045, mats["page_floating"]),
        ("Curled_Page_FrontRight_Sub", 1, -1, 0.52, 0.50, 0.36, 0.022, mats["page_floating"]),
        ("Curled_Page_BackRight", 1, 1, 0.42, 0.42, 0.62, 0.040, mats["page_floating"]),
        ("Curled_Page_BackLeft", -1, 1, 0.44, 0.44, 0.54, 0.036, mats["page_floating"]),
    ]
    for cname, side, y_sign, u_start, v_start, curl_h, base_z_off, pmat in curl_specs:
        bm_p = bmesh.new()
        uv_p = bm_p.loops.layers.uv.verify()
        nu, nv = 18, 18
        top_g, bot_g = [], []
        thk = 0.012
        for iv in range(nv + 1):
            tv = iv / nv  # 0 inner -> 1 outer Y corner
            y = y_sign * (v_start + (1.0 - v_start) * tv) * PAGE_HALF_Y
            rt, rb = [], []
            for iu in range(nu + 1):
                tu = iu / nu  # 0 inner -> 1 outer X corner
                x = side * (u_start + (1.0 - u_start) * tu) * PAGE_HALF_X
                # Smooth diagonal curl concentrated near outer corner (tu*tv)
                diag = max(0.0, (tu + tv - 0.85) / 1.15)
                curl = curl_h * (diag ** 2.35)
                # Slight inward pullback as paper curls upward (realistic arc length conservation!)
                pull_x = -side * 0.22 * (diag ** 2.6) * (curl_h / 0.7)
                pull_y = -y_sign * 0.16 * (diag ** 2.6) * (curl_h / 0.7)
                # Flutter wave along outer tip
                flutter = 0.03 * math.sin(tu * 5.0 - tv * 3.0) * diag
                z0 = book_surface_z(x, y) + base_z_off + curl + flutter
                rt.append(bm_p.verts.new((x + pull_x, y + pull_y, z0 + thk * 0.5)))
                rb.append(bm_p.verts.new((x + pull_x, y + pull_y, z0 - thk * 0.5)))
            top_g.append(rt)
            bot_g.append(rb)

        for iv in range(nv):
            for iu in range(nu):
                ft = bm_p.faces.new((top_g[iv][iu], top_g[iv][iu + 1], top_g[iv + 1][iu + 1], top_g[iv + 1][iu]))
                fb = bm_p.faces.new((bot_g[iv][iu + 1], bot_g[iv][iu], bot_g[iv + 1][iu], bot_g[iv + 1][iu + 1]))
                for f in (ft, fb):
                    for idx_l, lp in enumerate(f.loops):
                        u_raw = (iu + (1 if idx_l in (1, 2) else 0)) / nu
                        v_raw = (iv + (1 if idx_l in (2, 3) else 0)) / nv
                        # Orient UV right-side-up when viewed from front (-Y) on both left & right pages!
                        u_uv = (1.0 - u_raw) if side < 0 else u_raw
                        v_uv = (1.0 - v_raw) if y_sign < 0 else v_raw
                        lp[uv_p].uv = (u_uv, v_uv)
        # Stitch outer paper perimeter edges cleanly
        for iu in range(nu):
            bm_p.faces.new((bot_g[nv][iu], bot_g[nv][iu + 1], top_g[nv][iu + 1], top_g[nv][iu]))
            bm_p.faces.new((top_g[0][iu], top_g[0][iu + 1], bot_g[0][iu + 1], bot_g[0][iu]))
        for iv in range(nv):
            bm_p.faces.new((bot_g[iv][nu], bot_g[iv + 1][nu], top_g[iv + 1][nu], top_g[iv][nu]))
            bm_p.faces.new((top_g[iv][0], top_g[iv + 1][0], bot_g[iv + 1][0], bot_g[iv][0]))

        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
        mp = bpy.data.meshes.new(cname + "_Mesh")
        bm_p.to_mesh(mp)
        bm_p.free()
        set_smooth(mp, True)
        link_obj(cname, mp, col, pmat)


# ==============================================================================
# 3. FLOWING CRIMSON SILK BOOKMARK RIBBON
# ==============================================================================
def build_bookmark_ribbon(col, mats):
    """Organic crimson silk ribbon draping off the front-bottom spine lip with forked swallowtail tip."""
    bm = bmesh.new()
    # Ribbon emerges from inside the front spine gutter (offset gently right of waterfall spout x ~ +0.34)
    # and cascades down gracefully below the book cover to z ~ -1.68 with flowing S-curves!
    spine_pts = [
        (0.28, -2.55, book_surface_z(0.28, -2.55) + 0.035),
        (0.32, -3.15, book_surface_z(0.32, -3.15) + 0.045),
        (0.35, -3.65, book_surface_z(0.35, -3.65) + 0.025),
        (0.38, -3.96, 0.22),
        (0.42, -4.18, -0.18),
        (0.48, -4.34, -0.62),
        (0.36, -4.48, -1.04),
        (0.20, -4.56, -1.42),
        (0.30, -4.64, -1.78),
    ]
    # Catmull-like smooth dense subdivision
    dense = []
    sub = 6
    for i in range(len(spine_pts) - 1):
        p0 = Vector(spine_pts[max(0, i - 1)])
        p1 = Vector(spine_pts[i])
        p2 = Vector(spine_pts[i + 1])
        p3 = Vector(spine_pts[min(len(spine_pts) - 1, i + 2)])
        for s in range(sub):
            t = s / sub
            t2, t3 = t * t, t * t * t
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            dense.append(pt)
    dense.append(Vector(spine_pts[-1]))

    n = len(dense)
    half_w = 0.23
    thk = 0.016
    top_l, top_m, top_r = [], [], []
    bot_l, bot_m, bot_r = [], [], []

    for i, pt in enumerate(dense):
        frac = i / (n - 1)
        if i == 0:
            tang = (dense[1] - pt).normalized()
        elif i == n - 1:
            tang = (pt - dense[i - 1]).normalized()
        else:
            tang = (dense[i + 1] - dense[i - 1]).normalized()
        # Subtle graceful twist as ribbon drapes in mid-air
        twist = 0.28 * math.sin(frac * math.pi * 2.2) * max(0.0, frac - 0.35)
        right = Vector((math.cos(twist), 0.0, math.sin(twist)))
        right = (right - tang * right.dot(tang)).normalized()
        norm = right.cross(tang).normalized()
        if norm.y > 0 and frac > 0.4:
            norm = -norm
        w_cur = half_w * (0.85 + 0.25 * math.sin(frac * math.pi * 0.8))
        # Forked swallowtail notch at the very tip (last 4 steps)
        notch = 0.0
        if frac > 0.86:
            k = (frac - 0.86) / 0.14
            notch = 0.30 * k
        pt_m = pt - tang * notch
        # Subtle silk wave convexity across width so moonlight catches flowing satin folds!
        cup_mid = norm * (0.022 * math.sin(frac * math.pi * 2.5))
        top_l.append(bm.verts.new(pt - right * w_cur + norm * (thk * 0.5)))
        top_m.append(bm.verts.new(pt_m + cup_mid + norm * (thk * 0.5)))
        top_r.append(bm.verts.new(pt + right * w_cur + norm * (thk * 0.5)))
        bot_l.append(bm.verts.new(pt - right * w_cur - norm * (thk * 0.5)))
        bot_m.append(bm.verts.new(pt_m + cup_mid - norm * (thk * 0.5)))
        bot_r.append(bm.verts.new(pt + right * w_cur - norm * (thk * 0.5)))

    # Material 0 = crimson silk, Material 1 = gold edge trim
    for i in range(n - 1):
        for a, b, c, d in [
            (top_l[i], top_m[i], top_m[i + 1], top_l[i + 1]),
            (top_m[i], top_r[i], top_r[i + 1], top_m[i + 1]),
            (bot_m[i], bot_l[i], bot_l[i + 1], bot_m[i + 1]),
            (bot_r[i], bot_m[i], bot_m[i + 1], bot_r[i + 1]),
        ]:
            f = bm.faces.new((a, b, c, d))
            f.material_index = 0
        # Gold stitched side edges!
        for a, b, c, d in [
            (bot_l[i], top_l[i], top_l[i + 1], bot_l[i + 1]),
            (top_r[i], bot_r[i], bot_r[i + 1], top_r[i + 1]),
        ]:
            f = bm.faces.new((a, b, c, d))
            f.material_index = 1

    # Cap tip
    for a, b, c, d in [
        (top_l[-1], bot_l[-1], bot_m[-1], top_m[-1]),
        (top_m[-1], bot_m[-1], bot_r[-1], top_r[-1]),
    ]:
        f = bm.faces.new((a, b, c, d))
        f.material_index = 1

    # Gold stitched accent lines running down both outer edges of the silk ribbon
    edge_l_pts = [dense[i] - Vector((half_w * 0.78, 0, 0)) + Vector((0, -0.015, 0.014)) for i in range(0, n, 2)]
    edge_r_pts = [dense[i] + Vector((half_w * 0.78, 0, 0)) + Vector((0, -0.015, 0.014)) for i in range(0, n, 2)]
    add_tube(bm, edge_l_pts, 0.011, segs=6, cap_ends=True, mat_idx=1)
    add_tube(bm, edge_r_pts, 0.011, segs=6, cap_ends=True, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Bookmark_Ribbon_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, True)
    link_obj("Book_Bookmark_Ribbon", mesh, col, [mats["crimson_silk"], mats["gold"]])


# ==============================================================================
# 4. CENTRAL SPINE CANYON BROOK, WATERFALL, MOSSY ROCKS & ARCHED FOOTBRIDGE
# ==============================================================================
def build_spine_brook_and_bridge(col, mats):
    """Build luminous turquoise spine brook (Spine_Brook_Water), mossy stones, arched bridge & Bridge_Hanging_Lanterns."""
    # --- A. Spine_Brook_Water (DISTINCT NAMED OBJECT FOR FUTURE ANIMATION!) ---
    bm_w = bmesh.new()
    # Mat 0 = luminous turquoise water, Mat 1 = white-cyan waterfall foam
    ny = 56
    nx = 14
    grid = []
    for iy in range(ny + 1):
        ty = iy / ny
        y = PAGE_HALF_Y - 0.25 - ty * (2.0 * PAGE_HALF_Y - 0.18)  # +3.43 down to -3.75
        zw = brook_water_z(y)
        # Gentle winding width along spine canyon
        meander = 0.09 * math.sin(y * 1.15)
        half_w = 0.46 + 0.10 * math.sin(y * 1.7 + 0.5)
        row = []
        for ix in range(nx + 1):
            tx = ix / nx * 2.0 - 1.0  # -1..+1
            x = meander + tx * half_w
            # Sculpted gentle water ripples
            ripple = 0.016 * math.sin(y * 6.5 + tx * 4.2) * math.cos(tx * 2.5)
            edge_dip = -0.04 * (tx ** 4)
            row.append(bm_w.verts.new((x, y, zw + ripple + edge_dip)))
        grid.append(row)

    for iy in range(ny):
        y_mid = PAGE_HALF_Y - 0.25 - ((iy + 0.5) / ny) * (2.0 * PAGE_HALF_Y - 0.18)
        # Highlight foam crests right on the 3 miniature cascade lips!
        is_foam = any(abs(y_mid - yc) < 0.14 for yc in (1.35, -0.35, -2.35)) or y_mid < -3.55
        for ix in range(nx):
            f = bm_w.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.material_index = 1 if (is_foam and 1 <= ix <= nx - 2) else 0

    # --- Graceful Organic Multi-Strand Miniature Waterfall Spilling Off the Front Spine Lip! ---
    # 3 curved translucent tapering ribbons + airy mist droplets (replaces boxy straight sheet!)
    z_top_wf = brook_water_z(-3.68)
    strand_specs = [
        # (x_center, half_width, drop_h, y_arc, mat_tip)
        (-0.14, 0.13, 1.18, 0.44, 1),
        (-0.02, 0.085, 0.96, 0.38, 0),
        (-0.26, 0.065, 0.82, 0.34, 1),
    ]
    for sx0, hw0, drop_h, y_arc, mat_tip in strand_specs:
        wf_ny = 18
        wf_nx = 6
        wf_grid = []
        for iy in range(wf_ny + 1):
            t = iy / wf_ny
            y = -3.66 - y_arc * math.sin(t * math.pi * 0.52) - 0.14 * (t ** 1.3)
            z = z_top_wf - drop_h * (t ** 1.85)
            # Taper gracefully into delicate water tendrils!
            width = hw0 * (1.0 - 0.72 * (t ** 1.3))
            row = []
            for ix in range(wf_nx + 1):
                tx = ix / wf_nx * 2.0 - 1.0
                wave = 0.020 * math.sin(t * 10.0 + tx * 2.5 + sx0 * 8.0)
                arch_y = -0.028 * (1.0 - tx * tx)
                row.append(bm_w.verts.new((sx0 + tx * width + wave, y + arch_y, z)))
            wf_grid.append(row)
        for iy in range(wf_ny):
            for ix in range(wf_nx):
                f = bm_w.faces.new((wf_grid[iy][ix], wf_grid[iy][ix + 1], wf_grid[iy + 1][ix + 1], wf_grid[iy + 1][ix]))
                f.material_index = 1 if (iy == 0 or iy >= wf_ny - 3) else mat_tip

    # Delicate foaming crest + shimmering fine mist droplets at waterfall lip & plume tail
    rng = random.Random(808)
    for _ in range(34):
        t = rng.uniform(0.08, 1.08)
        dx = -0.14 + rng.uniform(-0.24, 0.22) * (0.6 + 0.6 * t)
        dy = -3.72 - 0.42 * math.sin(min(t, 1.0) * math.pi * 0.5) - rng.uniform(0.02, 0.26)
        dz = z_top_wf - 1.18 * (min(t, 1.0) ** 1.8) + rng.uniform(-0.18, 0.16)
        rad = rng.uniform(0.014, 0.038)
        ret = bmesh.ops.create_icosphere(bm_w, subdivisions=2, radius=rad, matrix=Matrix.Translation((dx, dy, dz)))
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 1 if rng.random() < 0.70 else 0

    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    mesh_w = bpy.data.meshes.new("Spine_Brook_Water_Mesh")
    bm_w.to_mesh(mesh_w)
    bm_w.free()
    set_smooth(mesh_w, True)
    link_obj("Spine_Brook_Water", mesh_w, col, [mats["water"], mats["foam"]])

    # --- B. Mossy Stepping Rocks, Dark Riverbed Pebble Liner & Organic Moss-Draped Bank Boulders ---
    bm_r = bmesh.new()
    # Mat 0 = river_rock, Mat 1 = brook_moss
    rng_r = random.Random(909)
    # Dark wet riverbed channel liner directly under translucent brook water (gives deep jewel refraction!)
    rb_ny = 28
    rb_l, rb_m, rb_r = [], [], []
    for iy in range(rb_ny + 1):
        y = PAGE_HALF_Y - 0.22 - (iy / rb_ny) * (2.0 * PAGE_HALF_Y - 0.22)
        zw = brook_water_z(y) - 0.14
        meander = 0.09 * math.sin(y * 1.15)
        rb_l.append(bm_r.verts.new((meander - 0.52, y, zw + 0.08)))
        rb_m.append(bm_r.verts.new((meander, y, zw - 0.04)))
        rb_r.append(bm_r.verts.new((meander + 0.52, y, zw + 0.08)))
    for iy in range(rb_ny):
        for q in [
            (rb_l[iy], rb_m[iy], rb_m[iy + 1], rb_l[iy + 1]),
            (rb_m[iy], rb_r[iy], rb_r[iy + 1], rb_m[iy + 1]),
        ]:
            f = bm_r.faces.new(q)
            f.material_index = 0

    # Organic mixed-size angular bank boulders + smaller pebbles + draped moss cushions
    for side in (-1, 1):
        for i in range(34):
            y = -3.52 + i * (6.85 / 33.0) + rng_r.uniform(-0.08, 0.08)
            meander = 0.09 * math.sin(y * 1.15)
            is_pebble = (i % 3 == 1)
            x = meander + side * rng_r.uniform(0.36, 0.84)
            z = book_surface_z(x, y)
            rx = rng_r.uniform(0.07, 0.15) if is_pebble else rng_r.uniform(0.14, 0.28)
            ry = rng_r.uniform(0.07, 0.16) if is_pebble else rng_r.uniform(0.15, 0.30)
            rz = rng_r.uniform(0.05, 0.10) if is_pebble else rng_r.uniform(0.09, 0.20)
            rot = Euler((rng_r.uniform(-0.3, 0.3), rng_r.uniform(-0.3, 0.3), rng_r.uniform(0, 6.28)), "XYZ").to_matrix().to_4x4()
            m = Matrix.Translation((x, y, z + rz * 0.22)) @ rot @ Matrix.Diagonal((rx, ry, rz, 1.0))
            ret = bmesh.ops.create_icosphere(bm_r, subdivisions=2, radius=1.0, matrix=m)
            for v in ret["verts"]:
                # Craggy sculpted stone facets
                v.co.x += rng_r.uniform(-0.032, 0.032)
                v.co.y += rng_r.uniform(-0.032, 0.032)
                v.co.z += rng_r.uniform(-0.022, 0.022)
                for f in v.link_faces:
                    f.material_index = 0
            # Soft velvety moss tufts tucked organically into cracks & crests
            if not is_pebble and rng_r.random() < 0.72:
                for _ in range(2):
                    ox = rng_r.uniform(-rx * 0.35, rx * 0.35)
                    oy = rng_r.uniform(-ry * 0.35, ry * 0.35)
                    mm = Matrix.Translation((x + ox, y + oy, z + rz * 0.68)) @ rot @ Matrix.Diagonal((rx * 0.52, ry * 0.52, rz * 0.36, 1.0))
                    ret_m = bmesh.ops.create_icosphere(bm_r, subdivisions=2, radius=1.0, matrix=mm)
                    for v in ret_m["verts"]:
                        v.co.z += rng_r.uniform(-0.015, 0.015)
                        for f in v.link_faces:
                            f.material_index = 1

    # Stepping stones right inside the turquoise brook (upstream & downstream of bridge)
    for sx, sy in [(-0.06, -2.75), (0.14, -2.15), (-0.12, -0.55), (0.12, 0.45), (-0.08, 1.55), (0.08, 2.45)]:
        zw = brook_water_z(sy)
        m = Matrix.Translation((sx, sy, zw - 0.02)) @ Matrix.Diagonal((0.22, 0.18, 0.09, 1.0))
        ret = bmesh.ops.create_icosphere(bm_r, subdivisions=2, radius=1.0, matrix=m)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0

    # Back spring stone grotto arch where brook emerges at y = +3.35
    for k in range(9):
        ang = math.pi * k / 8.0
        gx = -0.68 * math.cos(ang)
        gz = brook_water_z(3.35) + 0.15 + 0.62 * math.sin(ang)
        m = Matrix.Translation((gx, 3.35, gz)) @ Matrix.Diagonal((0.26, 0.30, 0.22, 1.0))
        ret = bmesh.ops.create_icosphere(bm_r, subdivisions=2, radius=1.0, matrix=m)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 1 if (k in (3, 4, 5)) else 0

    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    mesh_r = bpy.data.meshes.new("Spine_Brook_Rocks_Mesh")
    bm_r.to_mesh(mesh_r)
    bm_r.free()
    set_smooth(mesh_r, False)
    link_obj("Spine_Brook_Rocks_Moss", mesh_r, col, [mats["river_rock"], mats["moss"]])

    # --- C. Arched Timber-and-Rope Footbridge Spanning the Spine Canyon (`y = -1.30`) ---
    bm_b = bmesh.new()
    # Mat 0 = dark_timber, Mat 1 = warm_timber, Mat 2 = rope, Mat 3 = stone, Mat 4 = iron
    y_br = -1.30
    x_span = 1.62  # x from -1.62 to +1.62
    z_end = book_surface_z(x_span, y_br) - 0.04
    arch_rise = 0.68

    def bridge_z(x):
        u = x / x_span  # -1..+1
        return z_end + arch_rise * (1.0 - u * u)

    # 1) Stone masonry bridge abutments firmly grounded onto curved parchment banks
    for sx in (-1, 1):
        ax = sx * (x_span + 0.14)
        az = book_surface_z(ax, y_br)
        add_box(bm_b, (ax, y_br, az - 0.10), (0.58, 1.24, 0.48), rot_euler=(0, -sx * 0.22, 0), mat_idx=3)
        # Flanking low stone parapet cheek-blocks
        for sy in (-0.54, 0.54):
            add_box(bm_b, (ax, y_br + sy, az + 0.14), (0.52, 0.18, 0.28), rot_euler=(0, -sx * 0.22, 0), mat_idx=3)

    # 2) Twin curved dark-timber structural arch beams
    for sy in (-0.44, 0.44):
        arch_pts = []
        for k in range(21):
            u = -1.0 + 2.0 * (k / 20.0)
            x = u * x_span
            arch_pts.append((x, y_br + sy, bridge_z(x) - 0.07))
        add_tube(bm_b, arch_pts, 0.068, segs=8, cap_ends=True, mat_idx=0)
        # Secondary lower arch rib bracing
        arch_low = [(p[0], p[1], p[2] - 0.14 * (1.0 - (p[0] / x_span) ** 2)) for p in arch_pts]
        add_tube(bm_b, arch_low, 0.045, segs=8, cap_ends=True, mat_idx=0)

    # 3) 19 Individually Placed Slightly Rustic Warm Timber Deck Planks
    n_planks = 19
    rng_p = random.Random(333)
    for i in range(n_planks):
        u = -0.96 + 1.92 * (i / (n_planks - 1))
        x = u * x_span
        z = bridge_z(x)
        # Slope angle along arch
        dzdx = -2.0 * arch_rise * u / x_span
        tilt_y = -math.atan(dzdx)
        pw = 0.145
        pl = 1.06 + rng_p.uniform(-0.04, 0.04)
        add_box(bm_b, (x, y_br, z + 0.025), (pw, pl, 0.055), rot_euler=(0.0, tilt_y, rng_p.uniform(-0.02, 0.02)), mat_idx=1)

    # 4) Vertical Handrail Timber Posts & Sagged Braided Hemp Ropes
    post_us = [-0.95, -0.50, 0.0, 0.50, 0.95]
    for sy in (-0.49, 0.49):
        top_rope_pts = []
        mid_rope_pts = []
        for idx_p, u in enumerate(post_us):
            x = u * x_span
            z = bridge_z(x)
            ph = 0.62 if abs(u) < 0.9 else 0.72
            add_box(bm_b, (x, y_br + sy, z + ph * 0.5), (0.085, 0.085, ph), mat_idx=0)
            # Decorative finial cap on each post
            bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=0.062,
                                       matrix=Matrix.Translation((x, y_br + sy, z + ph + 0.03)))
            # Build sagging rope segments between consecutive posts
            if idx_p < len(post_us) - 1:
                u2 = post_us[idx_p + 1]
                x2 = u2 * x_span
                z2 = bridge_z(x2)
                ph2 = 0.62 if abs(u2) < 0.9 else 0.72
                for s in range(7):
                    t = s / 6.0
                    rx = x + (x2 - x) * t
                    rz_top = (z + ph - 0.06) * (1 - t) + (z2 + ph2 - 0.06) * t - 0.095 * math.sin(t * math.pi)
                    rz_mid = (z + ph * 0.52) * (1 - t) + (z2 + ph2 * 0.52) * t - 0.065 * math.sin(t * math.pi)
                    top_rope_pts.append((rx, y_br + sy, rz_top))
                    mid_rope_pts.append((rx, y_br + sy, rz_mid))
                    # Vertical rope balusters every 2 steps
                    if s in (2, 4):
                        add_tube(bm_b, [(rx, y_br + sy, bridge_z(rx) + 0.03), (rx, y_br + sy, rz_top)],
                                 0.014, segs=6, cap_ends=False, mat_idx=2)
        add_tube(bm_b, top_rope_pts, 0.030, segs=8, cap_ends=True, mat_idx=2)
        add_tube(bm_b, mid_rope_pts, 0.020, segs=6, cap_ends=True, mat_idx=2)

    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    mesh_b = bpy.data.meshes.new("Spine_Footbridge_Mesh")
    bm_b.to_mesh(mesh_b)
    bm_b.free()
    set_smooth(mesh_b, False)
    link_obj("Spine_Canyon_Footbridge", mesh_b, col, [mats["dark_timber"], mats["warm_timber"], mats["rope"], mats["stone"], mats["iron"]])

    # --- D. Bridge_Hanging_Lanterns (DISTINCT NAMED OBJECT FOR FUTURE ANIMATION!) ---
    bm_lan = bmesh.new()
    # Mat 0 = wrought iron, Mat 1 = warm lantern glow, Mat 2 = brass
    lantern_positions = []
    for sx in (-1, 1):
        for sy in (-0.54, 0.54):
            px = sx * (x_span * 0.95)
            py = y_br + sy
            pz = bridge_z(px)
            # Curved wrought-iron shepherd-crook post rising from bridge corner post
            crook_pts = [
                (px, py, pz + 0.66),
                (px, py, pz + 1.16),
                (px - sx * 0.08, py, pz + 1.32),
                (px - sx * 0.24, py, pz + 1.30),
                (px - sx * 0.28, py, pz + 1.18),
            ]
            add_tube(bm_lan, crook_pts, 0.022, segs=8, cap_ends=True, mat_idx=0)
            # Lantern body hanging at crook tip
            lx, ly, lz = px - sx * 0.28, py, pz + 1.03
            lantern_positions.append((lx, ly, lz))
            # Iron chain link
            add_tube(bm_lan, [(lx, ly, lz + 0.16), (lx, ly, lz + 0.09)], 0.010, segs=6, cap_ends=False, mat_idx=0)
            # Lantern cap cone
            ret_cap = bmesh.ops.create_cone(bm_lan, cap_ends=True, cap_tris=False, segments=6,
                                            radius1=0.115, radius2=0.025, depth=0.09,
                                            matrix=Matrix.Translation((lx, ly, lz + 0.095)))
            for v in ret_cap["verts"]:
                for f in v.link_faces:
                    f.material_index = 0
            # Glowing hexagonal warm amber glass core
            ret_g = bmesh.ops.create_cone(bm_lan, cap_ends=True, cap_tris=False, segments=6,
                                          radius1=0.068, radius2=0.088, depth=0.16,
                                          matrix=Matrix.Translation((lx, ly, lz - 0.02)))
            for v in ret_g["verts"]:
                for f in v.link_faces:
                    f.material_index = 1
            # Brass base cup + 4 corner cage ribs
            ret_base = bmesh.ops.create_cone(bm_lan, cap_ends=True, cap_tris=False, segments=6,
                                             radius1=0.045, radius2=0.075, depth=0.05,
                                             matrix=Matrix.Translation((lx, ly, lz - 0.12)))
            for v in ret_base["verts"]:
                for f in v.link_faces:
                    f.material_index = 2
            for k in range(6):
                a = k * math.pi / 3.0
                p_top = (lx + math.cos(a) * 0.095, ly + math.sin(a) * 0.095, lz + 0.06)
                p_bot = (lx + math.cos(a) * 0.072, ly + math.sin(a) * 0.072, lz - 0.10)
                add_tube(bm_lan, [p_bot, p_top], 0.008, segs=5, cap_ends=False, mat_idx=0)

    bmesh.ops.recalc_face_normals(bm_lan, faces=bm_lan.faces)
    mesh_lan = bpy.data.meshes.new("Bridge_Hanging_Lanterns_Mesh")
    bm_lan.to_mesh(mesh_lan)
    bm_lan.free()
    set_smooth(mesh_lan, False)
    link_obj("Bridge_Hanging_Lanterns", mesh_lan, col, [mats["iron"], mats["lantern_glow"], mats["brass"]])
    return lantern_positions


def build_open_book_world(col, mats):
    """Master entry point for Open Antique Book Base, Pages, Ribbon, Brook & Bridge."""
    build_leather_cover_and_spine(col, mats)
    build_parchment_pages(col, mats)
    build_bookmark_ribbon(col, mats)
    lantern_positions = build_spine_brook_and_bridge(col, mats)
    return lantern_positions
