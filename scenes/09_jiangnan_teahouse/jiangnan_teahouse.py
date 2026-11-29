"""
Hero #2: Two-Story Hui/Jiangnan White-Wall Black-Tile Waterside Teahouse ("听雨茶肆")
Cantilevered on timber stilts over the emerald canal, with:
- Stepped 3-tier whitewashed Horse-Head Gable Walls (马头墙) with miniature black-tile caps
- Concave Jiangnan pitched roof with upturned flying eaves (飞檐翘角) & individual 3D cylindrical tiles (黛瓦)
- Cantilevered Waterside Timber Balcony (临水吊脚茶廊) + swan-neck bench railings (美人靠)
- Intricately latticed wooden windows (花格长窗), center bays folded open into glowing amber interior
- Furnished interior: wooden tea tables, stools, Song celadon tea sets, tea counter & hanging ink-wash scroll
- Carved wooden plaque "听雨茶肆", fluttering tea banner "江南茗茶 · 龙井", 7 glowing red silk palace lanterns
"""

import math
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from canal_bridge import STREET_Z, WATER_Z

# Teahouse main architectural coordinates
TH_X0 = 1.15
TH_X1 = 5.15
TH_XC = 0.5 * (TH_X0 + TH_X1)   # 3.15
TH_Y_FRONT = 0.40               # Main hall south facade (at north canal bank)
TH_Y_BACK = 4.65                # Main hall north back wall
TH_Y_DECK = -1.24               # Cantilevered waterside tea deck over canal!

Z_FLOOR1 = 0.68                 # Ground floor timber deck (above bluestone plinth)
Z_FLOOR2 = 3.40                 # Second floor timber deck
Z_EAVE2 = 5.82                  # Upper eaves beam height
Z_RIDGE = 7.38                  # Main roof ridge height


def _link_obj(name, bm, mat, col, smooth=False):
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
    col.objects.link(obj)
    return obj


def _box(bm, center, size, bevel_w=0.006, rot=(0.0, 0.0, 0.0)):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    m = Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=verts)
    if bevel_w > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
    return verts


def _cyl(bm, p0, p1, r0, r1=None, segs=12):
    if r1 is None:
        r1 = r0
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-5:
        return []
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=ln)
    verts = ret["verts"]
    quat = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    m = Matrix.Translation((v0 + v1) * 0.5) @ quat.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=verts)
    return verts


def _add_uv_quad(bm, uv_layer, p00, p10, p11, p01, u0=0.0, u1=1.0, v0=0.0, v1=1.0):
    v00 = bm.verts.new(p00)
    v10 = bm.verts.new(p10)
    v11 = bm.verts.new(p11)
    v01 = bm.verts.new(p01)
    f = bm.faces.new([v00, v10, v11, v01])
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    return f


def _roof_surface_z(x, y, y_ridge, z_ridge, y_eave, z_eave, x_min, x_max, sag=0.22, upturn=0.30):
    """
    Authentic Jiangnan concave pitched roof with graceful flying upturned corners (反宇 + 飞檐翘角).
    t = 0 at ridge, t = 1 at eave.
    """
    span = abs(y_eave - y_ridge)
    t = max(0.0, min(1.0, abs(y - y_ridge) / max(1e-4, span)))
    # Concave catenary drop from ridge to eave
    z_base = z_ridge - (z_ridge - z_eave) * (t ** 0.78) - sag * math.sin(t * math.pi)
    # Graceful corner upturn near x_min / x_max AND near the eave (t -> 1)
    xc = 0.5 * (x_min + x_max)
    hx = 0.5 * (x_max - x_min)
    ux = max(0.0, min(1.0, abs(x - xc) / max(1e-4, hx)))
    corner_lift = upturn * (ux ** 3.0) * (t ** 2.4)
    return z_base + corner_lift


def _build_tiled_roof_slope(bm_tile, bm_trim, x_min, x_max, y_ridge, z_ridge, y_eave, z_eave, sag=0.20, upturn=0.28, n_tiles_x=34):
    """Build a sculpted dark-tile roof slope with curved backing deck + individual 3D cylindrical barrel tiles + eave drip discs (瓦当)."""
    nx = n_tiles_x
    ny = 12
    # 1. Under-deck dark tile pan mesh (so zero light leaks through between tiles)
    grid_top = []
    grid_bot = []
    for ix in range(nx + 1):
        x = x_min + (x_max - x_min) * (ix / nx)
        rt, rb = [], []
        for iy in range(ny + 1):
            y = y_ridge + (y_eave - y_ridge) * (iy / ny)
            z = _roof_surface_z(x, y, y_ridge, z_ridge, y_eave, z_eave, x_min, x_max, sag, upturn)
            rt.append(bm_tile.verts.new((x, y, z)))
            rb.append(bm_tile.verts.new((x, y, z - 0.08)))
        grid_top.append(rt)
        grid_bot.append(rb)

    sign = 1 if y_eave < y_ridge else -1
    for ix in range(nx):
        for iy in range(ny):
            if sign > 0:
                bm_tile.faces.new([grid_top[ix][iy], grid_top[ix][iy + 1], grid_top[ix + 1][iy + 1], grid_top[ix + 1][iy]])
                bm_tile.faces.new([grid_bot[ix][iy], grid_bot[ix + 1][iy], grid_bot[ix + 1][iy + 1], grid_bot[ix][iy + 1]])
            else:
                bm_tile.faces.new([grid_top[ix][iy], grid_top[ix + 1][iy], grid_top[ix + 1][iy + 1], grid_top[ix][iy + 1]])
                bm_tile.faces.new([grid_bot[ix][iy], grid_bot[ix][iy + 1], grid_bot[ix + 1][iy + 1], grid_bot[ix + 1][iy]])

    # Eave fascia edge closure
    for ix in range(nx):
        bm_tile.faces.new([grid_top[ix][ny], grid_bot[ix][ny], grid_bot[ix + 1][ny], grid_top[ix + 1][ny]])
    for iy in range(ny):
        bm_tile.faces.new([grid_top[0][iy], grid_top[0][iy + 1], grid_bot[0][iy + 1], grid_bot[0][iy]])
        bm_tile.faces.new([grid_top[nx][iy + 1], grid_top[nx][iy], grid_bot[nx][iy], grid_bot[nx][iy + 1]])

    # 2. Individual 3D raised cylindrical barrel tile ribs (筒瓦) + round eave drip ends (瓦当)
    rib_r = 0.036
    for ix in range(nx + 1):
        x = x_min + (x_max - x_min) * (ix / nx)
        # Sweep a half-round rib from ridge to eave in 8 segments
        prev_ring = None
        for iy in range(9):
            y = y_ridge + (y_eave - y_ridge) * (iy / 8.0)
            z = _roof_surface_z(x, y, y_ridge, z_ridge, y_eave, z_eave, x_min, x_max, sag, upturn)
            ring = []
            for k in range(5):
                ang = math.pi * (k / 4.0)
                rx = x + rib_r * math.cos(ang)
                rz = z + rib_r * math.sin(ang) * 1.15
                ring.append(bm_tile.verts.new((rx, y, rz)))
            if prev_ring is not None:
                for k in range(4):
                    bm_tile.faces.new([prev_ring[k], prev_ring[k + 1], ring[k + 1], ring[k]])
            prev_ring = ring

        # Circular eave end-cap disc (瓦当) right at the eave tip!
        ze = _roof_surface_z(x, y_eave, y_ridge, z_ridge, y_eave, z_eave, x_min, x_max, sag, upturn)
        dir_e = -1.0 if y_eave < y_ridge else 1.0
        _cyl(bm_tile, (x, y_eave, ze + 0.015), (x, y_eave + dir_e * 0.045, ze + 0.005), 0.042, 0.042, segs=8)

    # 3. Exposed dark-timber rafters (椽子) peeking cleanly beneath the eave overhang!
    for ix in range(0, nx + 1, 2):
        x = x_min + (x_max - x_min) * (ix / nx)
        y_in = y_ridge + (y_eave - y_ridge) * 0.62
        z_in = _roof_surface_z(x, y_in, y_ridge, z_ridge, y_eave, z_eave, x_min, x_max, sag, upturn) - 0.11
        z_out = _roof_surface_z(x, y_eave, y_ridge, z_ridge, y_eave, z_eave, x_min, x_max, sag, upturn) - 0.11
        _cyl(bm_trim, (x, y_in, z_in), (x, y_eave, z_out), 0.024, 0.022, segs=6)


def _add_lattice_door_panel(bm_wood, bm_paper, uv_paper, x_hinge, y_plane, z0, w, h, open_angle=0.0, hinge_side="left"):
    """
    Build a traditional Chinese carved lattice door/window leaf (花格隔扇门):
    - Lower solid carved wood dado panel (裙板, bottom 32%)
    - Upper intricate wooden fretwork lattice (步步锦 / 万字格, top 68%) backed by glowing mulberry paper
    """
    sgn = 1.0 if hinge_side == "left" else -1.0
    rot_m = Matrix.Translation((x_hinge, y_plane, z0)) @ Matrix.Rotation(open_angle, 4, "Z")

    def local_box(lx, ly, lz, sx, sy, sz):
        ret = bmesh.ops.create_cube(bm_wood, size=1.0)
        m = rot_m @ Matrix.Translation((lx * sgn, ly, lz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.transform(bm_wood, matrix=m, verts=ret["verts"])

    frame_t = 0.042
    frame_d = 0.045
    dado_h = h * 0.30

    # Outer stiles & rails
    local_box(frame_t * 0.5, 0.0, h * 0.5, frame_t, frame_d, h)
    local_box(w - frame_t * 0.5, 0.0, h * 0.5, frame_t, frame_d, h)
    local_box(w * 0.5, 0.0, frame_t * 0.5, w, frame_d, frame_t)
    local_box(w * 0.5, 0.0, h - frame_t * 0.5, w, frame_d, frame_t)
    # Mid dado rail & decorative waist panel (绦环板)
    local_box(w * 0.5, 0.0, dado_h, w, frame_d, 0.042)
    local_box(w * 0.5, 0.0, dado_h + 0.14, w, frame_d, 0.032)
    # Solid lower dado board
    local_box(w * 0.5, 0.0, dado_h * 0.5, w - frame_t * 1.6, 0.022, dado_h - frame_t)

    # Upper intricate wooden lattice mullions (3 columns x 5 rows + traditional inner corner fretwork!)
    lat_z0 = dado_h + 0.155
    lat_z1 = h - frame_t
    lat_h = lat_z1 - lat_z0
    lat_w = w - frame_t * 2.0
    m_thick = 0.018

    # Vertical mullions
    for ci in (1, 2):
        lx = frame_t + lat_w * (ci / 3.0)
        local_box(lx, 0.0, 0.5 * (lat_z0 + lat_z1), m_thick, 0.028, lat_h)
    # Horizontal transoms
    for ri in range(1, 5):
        lz = lat_z0 + lat_h * (ri / 5.0)
        local_box(w * 0.5, 0.0, lz, lat_w, 0.028, m_thick)
    # Traditional Hui inner diamond/stepped corner accent bars (步步锦)
    local_box(w * 0.5, 0.0, lat_z0 + lat_h * 0.5, lat_w * 0.56, 0.026, m_thick)
    local_box(frame_t + lat_w * 0.22, 0.0, lat_z0 + lat_h * 0.5, m_thick, 0.026, lat_h * 0.56)
    local_box(w - frame_t - lat_w * 0.22, 0.0, lat_z0 + lat_h * 0.5, m_thick, 0.026, lat_h * 0.56)

    # Translucent glowing mulberry paper pane tucked inside lattice frame
    p_pts = [
        rot_m @ Vector((frame_t * sgn, 0.008, lat_z0)),
        rot_m @ Vector(((w - frame_t) * sgn, 0.008, lat_z0)),
        rot_m @ Vector(((w - frame_t) * sgn, 0.008, lat_z1)),
        rot_m @ Vector((frame_t * sgn, 0.008, lat_z1)),
    ]
    if sgn < 0:
        p_pts = [p_pts[1], p_pts[0], p_pts[3], p_pts[2]]
    _add_uv_quad(bm_paper, uv_paper, p_pts[0], p_pts[1], p_pts[2], p_pts[3])


def _add_palace_lantern(bm_silk, uv_silk, bm_wood, bm_brass, bm_tassel, pos, scale=1.0):
    """Sculpt a ribbed vermilion-red Jiangnan silk palace lantern with carved caps, brass bail & crimson silk tassel."""
    cx, cy, cz = pos
    rx = 0.175 * scale
    rz = 0.215 * scale

    # 1. Ribbed UV-mapped silk body (16 longitudinal segments x 10 latitude rings)
    nu, nv = 16, 10
    rings = []
    for iv in range(nv + 1):
        v = iv / nv
        # Smooth oblate palace-lantern curve
        theta = -math.pi * 0.44 + v * math.pi * 0.88
        r_lat = rx * (math.cos(theta) ** 0.72)
        z_lat = cz + rz * math.sin(theta)
        ring = []
        for iu in range(nu + 1):
            u = iu / nu
            phi = u * 2.0 * math.pi
            # Subtle 12-rib scalloping
            rib = 1.0 + 0.035 * abs(math.sin(phi * 6.0))
            x = cx + r_lat * rib * math.cos(phi)
            y = cy + r_lat * rib * math.sin(phi)
            ring.append((bm_silk.verts.new((x, y, z_lat)), u, v))
        rings.append(ring)

    for iv in range(nv):
        for iu in range(nu):
            v00, u0, vv0 = rings[iv][iu]
            v10, u1, _ = rings[iv][iu + 1]
            v11, _, vv1 = rings[iv + 1][iu + 1]
            v01, _, _ = rings[iv + 1][iu]
            f = bm_silk.faces.new([v00, v10, v11, v01])
            for loop, uv in zip(f.loops, [(u0, vv0), (u1, vv0), (u1, vv1), (u0, vv1)]):
                loop[uv_silk].uv = uv

    # 2. Carved dark-timber hexagonal top & bottom lantern crowns (灯冠)
    _cyl(bm_wood, (cx, cy, cz + rz * 0.90), (cx, cy, cz + rz * 1.15), rx * 0.56, rx * 0.42, segs=6)
    _cyl(bm_wood, (cx, cy, cz - rz * 1.12), (cx, cy, cz - rz * 0.90), rx * 0.40, rx * 0.54, segs=6)

    # 3. Brass hanging rod & cap rings
    _cyl(bm_brass, (cx, cy, cz + rz * 1.15), (cx, cy, cz + rz * 2.05), 0.008 * scale, 0.008 * scale, segs=6)
    _cyl(bm_brass, (cx, cy, cz + rz * 1.13), (cx, cy, cz + rz * 1.24), rx * 0.24, rx * 0.16, segs=8)
    _cyl(bm_brass, (cx, cy, cz - rz * 1.22), (cx, cy, cz - rz * 1.12), rx * 0.18, rx * 0.24, segs=8)

    # 4. Crimson silk tassel (流苏) hanging below
    _cyl(bm_tassel, (cx, cy, cz - rz * 1.22), (cx, cy, cz - rz * 1.38), 0.022 * scale, 0.012 * scale, segs=8)
    _cyl(bm_tassel, (cx, cy, cz - rz * 1.38), (cx, cy, cz - rz * 2.08), 0.028 * scale, 0.014 * scale, segs=8)


def build_jiangnan_teahouse(mats, col):
    """Build Hero #2: Two-story cantilevered waterside teahouse 听雨茶肆."""
    bm_plinth = bmesh.new()
    bm_lime = bmesh.new()
    bm_dark = bmesh.new()
    bm_warm = bmesh.new()
    bm_tile = bmesh.new()
    bm_int_wall = bmesh.new()
    bm_paper = bmesh.new()
    uv_paper = bm_paper.loops.layers.uv.new("UVMap")
    bm_brass = bmesh.new()
    bm_celadon = bmesh.new()
    bm_tassel = bmesh.new()
    bm_lantern = bmesh.new()
    uv_lantern = bm_lantern.loops.layers.uv.new("UVMap")

    # =========================================================================
    # 1. DRESSED BLUESTONE FOUNDATION PLINTH & WEST ENTRANCE STEPS
    # =========================================================================
    _box(bm_plinth, (TH_XC, 0.5 * (TH_Y_FRONT + TH_Y_BACK), 0.55), (TH_X1 - TH_X0 + 0.12, TH_Y_BACK - TH_Y_FRONT + 0.12, 0.28), bevel_w=0.014)
    # 2 bluestone entry steps on west side connecting flagstone street (Z=0.42) up to waterside deck (Z=0.68)
    _box(bm_plinth, (TH_X0 - 0.18, -0.35, 0.48), (0.34, 1.24, 0.14), bevel_w=0.010)
    _box(bm_plinth, (TH_X0 - 0.02, -0.35, 0.59), (0.28, 1.18, 0.16), bevel_w=0.010)

    # =========================================================================
    # 2. CANTILEVERED WATERSIDE TIMBER STILTS (吊脚柱) & DECK STRUCTURE
    # =========================================================================
    stilt_xs = [1.24, 2.51, 3.79, 5.06]
    for sx in stilt_xs:
        # Carved bluestone submerged column base plinth resting on riverbed
        _cyl(bm_plinth, (sx, TH_Y_DECK + 0.10, -1.08), (sx, TH_Y_DECK + 0.10, 0.08), 0.18, 0.14, segs=8)
        # Main vertical dark-timber stilt from waterline base all the way to 2nd floor beam!
        _cyl(bm_dark, (sx, TH_Y_DECK + 0.10, 0.04), (sx, TH_Y_DECK + 0.10, Z_FLOOR2 + 0.06), 0.105, 0.095, segs=12)
        # Secondary mid-bay under-deck cantilever beam locking stilt back into north bank embankment!
        _box(bm_dark, (sx, 0.5 * (TH_Y_DECK + TH_Y_FRONT), Z_FLOOR1 - 0.10), (0.14, TH_Y_FRONT - TH_Y_DECK + 0.35, 0.18), bevel_w=0.008)
        # Diagonal timber knee brace (斜撑) under cantilever over the water
        _cyl(bm_dark, (sx, TH_Y_DECK + 0.12, 0.16), (sx, TH_Y_FRONT - 0.18, Z_FLOOR1 - 0.12), 0.06, 0.055, segs=8)
        # Carved curved timber bracket (雀替) at top of 1st floor columns
        _box(bm_dark, (sx, TH_Y_DECK + 0.10, Z_FLOOR2 - 0.22), (0.42, 0.07, 0.16), bevel_w=0.008)

    # Horizontal longitudinal waterside tie-beams (穿枋) at waterline & deck level
    _box(bm_dark, (TH_XC, TH_Y_DECK + 0.10, 0.22), (TH_X1 - TH_X0 - 0.06, 0.11, 0.12), bevel_w=0.008)
    _box(bm_dark, (TH_XC, TH_Y_DECK + 0.10, Z_FLOOR1 - 0.10), (TH_X1 - TH_X0 + 0.12, 0.16, 0.18), bevel_w=0.008)
    _box(bm_dark, (TH_XC, TH_Y_DECK + 0.10, Z_FLOOR2 - 0.06), (TH_X1 - TH_X0 + 0.18, 0.18, 0.20), bevel_w=0.008)

    # Ground-floor timber floorboards (covering both main hall & cantilevered waterside tea deck!)
    n_planks = 24
    deck_d = TH_Y_BACK - TH_Y_DECK
    pw = (TH_X1 - TH_X0) / n_planks
    for i in range(n_planks):
        px = TH_X0 + (i + 0.5) * pw
        _box(bm_warm, (px, 0.5 * (TH_Y_DECK + TH_Y_BACK), Z_FLOOR1 - 0.02), (pw - 0.006, deck_d, 0.045), bevel_w=0.004)

    # Iconic Jiangnan Swan-Neck Curved Waterside Bench Railings (美人靠 / 飞来椅) along front & east of 1st-floor deck!
    def add_meirenkao_segment(x_a, x_b, y_line, z_base):
        seg_w = abs(x_b - x_a)
        xm = 0.5 * (x_a + x_b)
        # Built-in wooden seat bench
        _box(bm_warm, (xm, y_line + 0.18, z_base + 0.42), (seg_w - 0.04, 0.36, 0.045), bevel_w=0.006)
        # Seat front apron & legs
        _box(bm_dark, (xm, y_line + 0.04, z_base + 0.20), (seg_w - 0.04, 0.05, 0.40), bevel_w=0.005)
        # Outward-curving swan-neck spindles (美人靠弧形靠背)
        n_sp = max(4, int(seg_w / 0.13))
        for k in range(n_sp + 1):
            sx = x_a + 0.05 + (seg_w - 0.10) * (k / n_sp)
            # 3-segment graceful S-curve leaning slightly over the canal!
            p0 = (sx, y_line + 0.04, z_base + 0.42)
            p1 = (sx, y_line - 0.06, z_base + 0.62)
            p2 = (sx, y_line - 0.14, z_base + 0.82)
            p3 = (sx, y_line - 0.11, z_base + 0.96)
            _cyl(bm_dark, p0, p1, 0.016, 0.016, segs=6)
            _cyl(bm_dark, p1, p2, 0.016, 0.016, segs=6)
            _cyl(bm_dark, p2, p3, 0.016, 0.016, segs=6)
        # Top curved lean-rail & mid back-rail
        _box(bm_warm, (xm, y_line - 0.11, z_base + 0.97), (seg_w, 0.075, 0.048), bevel_w=0.008)
        _box(bm_dark, (xm, y_line - 0.09, z_base + 0.68), (seg_w, 0.04, 0.04), bevel_w=0.005)

    for i in range(3):
        add_meirenkao_segment(stilt_xs[i] + 0.08, stilt_xs[i + 1] - 0.08, TH_Y_DECK + 0.10, Z_FLOOR1)

    # East-side deck railing closing east edge (X = 5.06, Y in [-1.10, +0.36])
    _box(bm_warm, (TH_X1 - 0.09, -0.36, Z_FLOOR1 + 0.94), (0.07, 1.44, 0.05), bevel_w=0.006)
    _box(bm_dark, (TH_X1 - 0.09, -0.36, Z_FLOOR1 + 0.46), (0.05, 1.44, 0.05), bevel_w=0.005)
    for k in range(10):
        ry = -1.04 + k * 0.15
        _cyl(bm_dark, (TH_X1 - 0.09, ry, Z_FLOOR1), (TH_X1 - 0.09, ry, Z_FLOOR1 + 0.94), 0.016, 0.016, segs=6)

    # =========================================================================
    # 3. MAIN HALL TIMBER FRAME, SECOND-FLOOR BALCONY & WHITEWASHED LIME WALLS
    # =========================================================================
    # Second floor timber floor slab (extending to cantilevered balcony Y = -1.08)
    _box(bm_warm, (TH_XC, 0.5 * (-1.08 + TH_Y_BACK), Z_FLOOR2 - 0.03), (TH_X1 - TH_X0, TH_Y_BACK + 1.08, 0.09), bevel_w=0.006)
    # Main ceiling slab at Z_EAVE2
    _box(bm_int_wall, (TH_XC, 0.5 * (TH_Y_FRONT + TH_Y_BACK), Z_EAVE2 - 0.05), (TH_X1 - TH_X0 - 0.10, TH_Y_BACK - TH_Y_FRONT - 0.10, 0.10), bevel_w=0.0)

    # Interior wall timber pillars along Y = TH_Y_FRONT (0.40) and Y = TH_Y_BACK (4.65)
    for sx in stilt_xs:
        _cyl(bm_dark, (sx, TH_Y_FRONT, Z_FLOOR1), (sx, TH_Y_FRONT, Z_EAVE2 + 0.05), 0.095, 0.090, segs=10)
        _cyl(bm_dark, (sx, TH_Y_BACK, Z_FLOOR1), (sx, TH_Y_BACK, Z_EAVE2 + 0.05), 0.095, 0.090, segs=10)
        # Second-floor balcony timber columns supporting upper main eave!
        _cyl(bm_dark, (sx, -1.02, Z_FLOOR2), (sx, -1.02, Z_EAVE2 + 0.08), 0.085, 0.080, segs=10)
        # Carved corner fret brackets (雀替) under 2nd floor eave beam
        _box(bm_dark, (sx, -1.02, Z_EAVE2 - 0.22), (0.38, 0.07, 0.16), bevel_w=0.008)
        # Transverse top tie-beam connecting balcony column to main hall
        _box(bm_dark, (sx, 0.5 * (-1.02 + TH_Y_FRONT), Z_EAVE2 - 0.04), (0.12, TH_Y_FRONT + 1.08, 0.16), bevel_w=0.006)

    # Longitudinal upper eave header beam (额枋)
    _box(bm_dark, (TH_XC, -1.02, Z_EAVE2 - 0.04), (TH_X1 - TH_X0 + 0.22, 0.15, 0.18), bevel_w=0.008)

    # Second-floor Balcony Carved Wooden Balustrades (二层花格栏杆) along Y = -1.02 & sides
    for i in range(3):
        xa, xb = stilt_xs[i] + 0.07, stilt_xs[i + 1] - 0.07
        xm = 0.5 * (xa + xb)
        sw = xb - xa
        _box(bm_warm, (xm, -1.02, Z_FLOOR2 + 0.88), (sw, 0.08, 0.055), bevel_w=0.006)
        _box(bm_dark, (xm, -1.02, Z_FLOOR2 + 0.12), (sw, 0.05, 0.05), bevel_w=0.005)
        _box(bm_dark, (xm, -1.02, Z_FLOOR2 + 0.50), (sw, 0.04, 0.04), bevel_w=0.004)
        # Ice-ray / fretwork vertical pickets + inset horizontal bars
        n_p = 7
        for k in range(n_p + 1):
            px = xa + sw * (k / n_p)
            _box(bm_dark, (px, -1.02, Z_FLOOR2 + 0.50), (0.026, 0.032, 0.76), bevel_w=0.003)
    # West & East 2nd-floor balcony side railings
    for sx in (1.24, 5.06):
        _box(bm_warm, (sx, -0.32, Z_FLOOR2 + 0.88), (0.07, 1.38, 0.055), bevel_w=0.006)
        _box(bm_dark, (sx, -0.32, Z_FLOOR2 + 0.12), (0.05, 1.38, 0.05), bevel_w=0.005)
        for k in range(8):
            py = -0.94 + k * 0.18
            _box(bm_dark, (sx, py, Z_FLOOR2 + 0.50), (0.03, 0.028, 0.76), bevel_w=0.003)

    # Back North Whitewashed Lime Wall (Y = TH_Y_BACK) + Warm Interior Backing
    _box(bm_lime, (TH_XC, TH_Y_BACK, 0.5 * (Z_FLOOR1 + Z_EAVE2)), (TH_X1 - TH_X0, 0.24, Z_EAVE2 - Z_FLOOR1), bevel_w=0.010)
    # Interior warm plaster face inside back wall (gives glowing golden interior bounce!)
    _box(bm_int_wall, (TH_XC, TH_Y_BACK - 0.13, 0.5 * (Z_FLOOR1 + Z_EAVE2)), (TH_X1 - TH_X0 - 0.24, 0.03, Z_EAVE2 - Z_FLOOR1 - 0.1), bevel_w=0.0)

    # =========================================================================
    # 4. ICONIC 3-TIER STEPPED WHITEWASHED HORSE-HEAD GABLE WALLS (三叠马头墙)
    # =========================================================================
    # Seamless full-height whitewashed fire-walls enclosing the main hall (Y in [0.22, 4.86]),
    # zero horizontal bevel seams, zero clipping with black roof tiles!
    for side_name, wx in (("west", TH_X0), ("east", TH_X1)):
        # Single continuous seamless vertical whitewashed gable slab (Z_FLOOR1 .. 6.02)
        _box(bm_lime, (wx, 2.54, 0.5 * (Z_FLOOR1 + 6.02)), (0.26, 4.64, 6.02 - Z_FLOOR1), bevel_w=0.012)

        # 3-Tier Stepped Horse-Head Parapet rising cleanly above the dark tiled roof!
        # Center ridge is at Y_RIDGE = 2.48
        y_ridge = 2.48
        tiers = [
            # (y_center, y_len, z_bottom, z_top) — overlapping cleanly downward into continuous wall!
            (y_ridge, 1.54, 5.80, 7.86),          # Top central horse-head tier
            (y_ridge - 1.36, 1.24, 5.78, 7.22),   # Front-mid tier
            (y_ridge + 1.36, 1.24, 5.78, 7.22),   # Back-mid tier
            (y_ridge - 2.26, 0.88, 5.72, 6.60),   # Front outer eave tier (stops flush at front hall line!)
            (y_ridge + 2.26, 0.88, 5.72, 6.60),   # Back outer eave tier
        ]
        for ty, tlen, zb, zt in tiers:
            # Whitewashed plaster tier block
            _box(bm_lime, (wx, ty, 0.5 * (zb + zt)), (0.255, tlen, zt - zb), bevel_w=0.008)
            # Dark grey brick corbelled projection course (叠涩砖雕) directly beneath cap
            _box(bm_tile, (wx, ty, zt + 0.03), (0.35, tlen + 0.10, 0.065), bevel_w=0.006)
            _box(bm_tile, (wx, ty, zt + 0.09), (0.43, tlen + 0.16, 0.06), bevel_w=0.006)
            # Miniature double-pitched dark-tile saddle roof cap (墙头小青瓦)
            cap_h = 0.17
            cap_w = 0.50
            v_f0 = bm_tile.verts.new((wx - cap_w * 0.5, ty - tlen * 0.5 - 0.10, zt + 0.11))
            v_f1 = bm_tile.verts.new((wx + cap_w * 0.5, ty - tlen * 0.5 - 0.10, zt + 0.11))
            v_ft = bm_tile.verts.new((wx, ty - tlen * 0.5 - 0.14, zt + 0.11 + cap_h + 0.06))  # upturned ear horn!
            v_b0 = bm_tile.verts.new((wx - cap_w * 0.5, ty + tlen * 0.5 + 0.10, zt + 0.11))
            v_b1 = bm_tile.verts.new((wx + cap_w * 0.5, ty + tlen * 0.5 + 0.10, zt + 0.11))
            v_bt = bm_tile.verts.new((wx, ty + tlen * 0.5 + 0.14, zt + 0.11 + cap_h + 0.06))  # upturned ear horn!
            bm_tile.faces.new([v_f0, v_f1, v_ft])
            bm_tile.faces.new([v_b1, v_b0, v_bt])
            bm_tile.faces.new([v_f0, v_ft, v_bt, v_b0])
            bm_tile.faces.new([v_f1, v_b1, v_bt, v_ft])
            bm_tile.faces.new([v_f0, v_b0, v_b1, v_f1])

        # Architectural Glowing Lattice Window Accents on West & East Whitewashed Gables!
        out_dir = -1.0 if side_name == "west" else 1.0
        wx_surf = wx + out_dir * 0.135
        if side_name == "west":
            # Classic Hui carved wooden framed upper window + ground-floor tea window on West Gable (facing bridge!)
            for wz0, ww, wh in [(4.15, 0.96, 1.12), (1.58, 0.92, 1.05)]:
                wy_c = 2.45
                # Outer stone/dark-wood frame
                _box(bm_dark, (wx_surf, wy_c, wz0 + wh * 0.5), (0.08, ww + 0.14, 0.07), bevel_w=0.005)
                _box(bm_dark, (wx_surf, wy_c, wz0), (0.09, ww + 0.18, 0.08), bevel_w=0.005)
                _box(bm_dark, (wx_surf, wy_c, wz0 + wh), (0.09, ww + 0.18, 0.08), bevel_w=0.005)
                _box(bm_dark, (wx_surf, wy_c - ww * 0.5, wz0 + wh * 0.5), (0.08, 0.07, wh), bevel_w=0.005)
                _box(bm_dark, (wx_surf, wy_c + ww * 0.5, wz0 + wh * 0.5), (0.08, 0.07, wh), bevel_w=0.005)
                # Fine lattice crossbars
                for ky in (-0.25, 0.0, 0.25):
                    _box(bm_dark, (wx_surf + out_dir * 0.01, wy_c + ky * ww, wz0 + wh * 0.5), (0.03, 0.025, wh - 0.06), bevel_w=0.002)
                for kz in (0.25, 0.50, 0.75):
                    _box(bm_dark, (wx_surf + out_dir * 0.01, wy_c, wz0 + kz * wh), (0.03, ww - 0.06, 0.025), bevel_w=0.002)
                # Glowing backlit paper pane tucked right behind lattice
                px = wx_surf - out_dir * 0.005
                _add_uv_quad(
                    bm_paper, uv_paper,
                    (px, wy_c + ww * 0.46, wz0 + 0.04),
                    (px, wy_c - ww * 0.46, wz0 + 0.04),
                    (px, wy_c - ww * 0.46, wz0 + wh - 0.04),
                    (px, wy_c + ww * 0.46, wz0 + wh - 0.04),
                )
        else:
            # East Gable: Iconic Glowing Circular Moon-Window (月洞花窗) on ground floor + carved lattice window above!
            my_c, mz_c, mr = 2.45, 2.05, 0.58
            # Circular wooden frame (16 segments)
            for k in range(16):
                a0 = 2 * math.pi * (k / 16)
                a1 = 2 * math.pi * ((k + 1) / 16)
                p0 = (wx_surf, my_c + mr * math.cos(a0), mz_c + mr * math.sin(a0))
                p1 = (wx_surf, my_c + mr * math.cos(a1), mz_c + mr * math.sin(a1))
                _cyl(bm_dark, p0, p1, 0.042, 0.042, segs=6)
            # Plum/ice-crack wooden radial lattice bars inside moon window
            for ang in (0.0, math.pi * 0.5, math.pi * 0.25, math.pi * 0.75):
                p0 = (wx_surf + 0.01, my_c - mr * 0.94 * math.cos(ang), mz_c - mr * 0.94 * math.sin(ang))
                p1 = (wx_surf + 0.01, my_c + mr * 0.94 * math.cos(ang), mz_c + mr * 0.94 * math.sin(ang))
                _cyl(bm_dark, p0, p1, 0.016, 0.016, segs=6)
            # Inner smaller ring
            for k in range(12):
                a0 = 2 * math.pi * (k / 12)
                a1 = 2 * math.pi * ((k + 1) / 12)
                p0 = (wx_surf + 0.01, my_c + mr * 0.48 * math.cos(a0), mz_c + mr * 0.48 * math.sin(a0))
                p1 = (wx_surf + 0.01, my_c + mr * 0.48 * math.cos(a1), mz_c + mr * 0.48 * math.sin(a1))
                _cyl(bm_dark, p0, p1, 0.014, 0.014, segs=6)
            # Glowing circular mulberry-paper disc behind lattice
            c_v = bm_paper.verts.new((wx_surf - 0.005, my_c, mz_c))
            ring_v = [bm_paper.verts.new((wx_surf - 0.005, my_c + mr * 0.96 * math.cos(2 * math.pi * k / 16), mz_c + mr * 0.96 * math.sin(2 * math.pi * k / 16))) for k in range(16)]
            for k in range(16):
                nk = (k + 1) % 16
                f = bm_paper.faces.new([c_v, ring_v[k], ring_v[nk]])
                for lp in f.loops:
                    lp[uv_paper].uv = (0.5, 0.5)
            # Upper East lattice window too
            wz0, ww, wh = 4.15, 0.92, 1.08
            wy_c = 2.45
            _box(bm_dark, (wx_surf, wy_c, wz0), (0.09, ww + 0.16, 0.08), bevel_w=0.005)
            _box(bm_dark, (wx_surf, wy_c, wz0 + wh), (0.09, ww + 0.16, 0.08), bevel_w=0.005)
            _box(bm_dark, (wx_surf, wy_c - ww * 0.5, wz0 + wh * 0.5), (0.08, 0.07, wh), bevel_w=0.005)
            _box(bm_dark, (wx_surf, wy_c + ww * 0.5, wz0 + wh * 0.5), (0.08, 0.07, wh), bevel_w=0.005)
            for ky in (-0.25, 0.0, 0.25):
                _box(bm_dark, (wx_surf + 0.01, wy_c + ky * ww, wz0 + wh * 0.5), (0.03, 0.025, wh - 0.06), bevel_w=0.002)
            for kz in (0.33, 0.66):
                _box(bm_dark, (wx_surf + 0.01, wy_c, wz0 + kz * wh), (0.03, ww - 0.06, 0.025), bevel_w=0.002)
            px = wx_surf - 0.005
            _add_uv_quad(
                bm_paper, uv_paper,
                (px, wy_c - ww * 0.46, wz0 + 0.04),
                (px, wy_c + ww * 0.46, wz0 + 0.04),
                (px, wy_c + ww * 0.46, wz0 + wh - 0.04),
                (px, wy_c - ww * 0.46, wz0 + wh - 0.04),
            )

    # =========================================================================
    # 5. INTRICATELY LATTICED CARVED WOODEN WINDOWS & DOORS (花格长窗 / 隔扇门)
    # =========================================================================
    # Ground floor South Facade (Y = TH_Y_FRONT = 0.40): 3 bays between stilt_xs = [1.24, 2.51, 3.79, 5.06]
    # Center bay folded wide open so golden interior tea table & hanging scroll glow warmly out onto the canal!
    g_h = Z_FLOOR2 - Z_FLOOR1 - 0.22
    # Transom header beam across south facade
    _box(bm_dark, (TH_XC, TH_Y_FRONT, Z_FLOOR2 - 0.14), (TH_X1 - TH_X0, 0.14, 0.16), bevel_w=0.006)
    # Left bay (2 closed glowing lattice leaves)
    w_bay_l = (stilt_xs[1] - stilt_xs[0] - 0.18) * 0.5
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[0] + 0.09, TH_Y_FRONT, Z_FLOOR1, w_bay_l, g_h, open_angle=0.0, hinge_side="left")
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[1] - 0.09, TH_Y_FRONT, Z_FLOOR1, w_bay_l, g_h, open_angle=0.22, hinge_side="right")
    # Center bay (2 doors swung wide open inward ~105° so interior & scroll painting are clearly visible!)
    w_bay_c = (stilt_xs[2] - stilt_xs[1] - 0.18) * 0.5
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[1] + 0.09, TH_Y_FRONT, Z_FLOOR1, w_bay_c, g_h, open_angle=1.78, hinge_side="left")
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[2] - 0.09, TH_Y_FRONT, Z_FLOOR1, w_bay_c, g_h, open_angle=-1.78, hinge_side="right")
    # Right bay (1 ajar, 1 closed glowing lattice leaf)
    w_bay_r = (stilt_xs[3] - stilt_xs[2] - 0.18) * 0.5
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[2] + 0.09, TH_Y_FRONT, Z_FLOOR1, w_bay_r, g_h, open_angle=0.32, hinge_side="left")
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[3] - 0.09, TH_Y_FRONT, Z_FLOOR1, w_bay_r, g_h, open_angle=0.0, hinge_side="right")

    # Second floor South Facade (Y = 0.25): 3 bays with upper carved lattice windows + glowing mulberry paper!
    u_h = Z_EAVE2 - Z_FLOOR2 - 0.24
    y_u = 0.28
    _box(bm_dark, (TH_XC, y_u, Z_EAVE2 - 0.14), (TH_X1 - TH_X0, 0.14, 0.16), bevel_w=0.006)
    # Left & Right bays glowing closed; Center bay swung open onto the upper balcony!
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[0] + 0.09, y_u, Z_FLOOR2, w_bay_l, u_h, open_angle=0.0, hinge_side="left")
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[1] - 0.09, y_u, Z_FLOOR2, w_bay_l, u_h, open_angle=0.0, hinge_side="right")
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[1] + 0.09, y_u, Z_FLOOR2, w_bay_c, u_h, open_angle=1.55, hinge_side="left")
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[2] - 0.09, y_u, Z_FLOOR2, w_bay_c, u_h, open_angle=-1.55, hinge_side="right")
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[2] + 0.09, y_u, Z_FLOOR2, w_bay_r, u_h, open_angle=0.0, hinge_side="left")
    _add_lattice_door_panel(bm_warm, bm_paper, uv_paper, stilt_xs[3] - 0.09, y_u, Z_FLOOR2, w_bay_r, u_h, open_angle=0.0, hinge_side="right")

    # =========================================================================
    # 6. CONCAVE BLACK-TILE ROOFS WITH UPTURNED FLYING EAVES (飞檐黛瓦)
    # =========================================================================
    y_ridge = 2.48
    # Main Upper Double-Pitched Roof tucked cleanly INSIDE the stepped horse-head fire-walls (zero clipping!),
    # while the front balcony eave projects forward over the canal with subtle concave sweep!
    _build_tiled_roof_slope(
        bm_tile, bm_dark,
        x_min=TH_X0 + 0.11, x_max=TH_X1 - 0.11,
        y_ridge=y_ridge, z_ridge=Z_RIDGE,
        y_eave=-1.52, z_eave=Z_EAVE2 - 0.08,
        sag=0.22, upturn=0.28, n_tiles_x=34,
    )
    _build_tiled_roof_slope(
        bm_tile, bm_dark,
        x_min=TH_X0 + 0.11, x_max=TH_X1 - 0.11,
        y_ridge=y_ridge, z_ridge=Z_RIDGE,
        y_eave=4.84, z_eave=Z_EAVE2 + 0.08,
        sag=0.18, upturn=0.12, n_tiles_x=34,
    )

    # Sculpted Main Roof Ridge (正脊) sitting cleanly between the two horse-head walls
    _box(bm_tile, (TH_XC, y_ridge, Z_RIDGE + 0.08), (TH_X1 - TH_X0 - 0.18, 0.22, 0.16), bevel_w=0.015)
    _box(bm_lime, (TH_XC, y_ridge, Z_RIDGE + 0.19), (TH_X1 - TH_X0 - 0.30, 0.15, 0.11), bevel_w=0.008)
    _box(bm_tile, (TH_XC, y_ridge, Z_RIDGE + 0.28), (TH_X1 - TH_X0 - 0.16, 0.26, 0.09), bevel_w=0.012)
    # Upturned decorative ridge end horns (吻兽) near both horse-head gables
    for sx in (TH_X0 + 0.30, TH_X1 - 0.30):
        sgn = -1.0 if sx < TH_XC else 1.0
        _box(bm_tile, (sx, y_ridge, Z_RIDGE + 0.42), (0.18, 0.18, 0.26), bevel_w=0.014, rot=(0.0, sgn * 0.28, 0.0))

    # Lower Waterside Porch Swept Skirt Roof (一层腰檐 / 临水飞檐) with dramatic upturned flying corners!
    _build_tiled_roof_slope(
        bm_tile, bm_dark,
        x_min=TH_X0 - 0.30, x_max=TH_X1 + 0.28,
        y_ridge=-0.92, z_ridge=Z_FLOOR2 + 0.22,
        y_eave=-1.70, z_eave=Z_FLOOR2 - 0.22,
        sag=0.07, upturn=0.26, n_tiles_x=38,
    )

    # =========================================================================
    # 7. FURNISHED WARM GLOWING INTERIOR (Tea Tables, Stools, Celadon Tea Sets, Scroll!)
    # =========================================================================
    def add_tea_table_and_set(tx, ty, tz):
        # Classic Chinese square wooden tea table (八仙桌)
        _box(bm_warm, (tx, ty, tz + 0.72), (0.86, 0.86, 0.05), bevel_w=0.008)
        _box(bm_dark, (tx, ty, tz + 0.65), (0.78, 0.78, 0.09), bevel_w=0.006)
        for dx in (-0.36, 0.36):
            for dy in (-0.36, 0.36):
                _box(bm_dark, (tx + dx, ty + dy, tz + 0.35), (0.065, 0.065, 0.70), bevel_w=0.005)
        # 2 carved wooden square stools (方凳) flanking table
        for ox, oy in [(-0.62, 0.0), (0.62, 0.0)]:
            _box(bm_warm, (tx + ox, ty + oy, tz + 0.44), (0.34, 0.34, 0.04), bevel_w=0.006)
            for dx in (-0.13, 0.13):
                for dy in (-0.13, 0.13):
                    _box(bm_dark, (tx + ox + dx, ty + oy + dy, tz + 0.22), (0.036, 0.036, 0.44), bevel_w=0.003)
        # Wooden bamboo tea tray (茶盘)
        _box(bm_dark, (tx, ty, tz + 0.76), (0.42, 0.28, 0.025), bevel_w=0.004)
        # Sculpted Longquan Celadon Teapot (龙泉青瓷茶壶)
        ret_p = bmesh.ops.create_uvsphere(bm_celadon, u_segments=14, v_segments=10, radius=0.068)
        for v in ret_p["verts"]:
            v.co.z *= 0.82
            v.co += Vector((tx - 0.05, ty + 0.02, tz + 0.82))
        # Teapot lid knob + spout + handle
        _cyl(bm_celadon, (tx - 0.05, ty + 0.02, tz + 0.87), (tx - 0.05, ty + 0.02, tz + 0.90), 0.020, 0.012, segs=8)
        _cyl(bm_celadon, (tx - 0.11, ty + 0.02, tz + 0.82), (tx - 0.16, ty + 0.02, tz + 0.87), 0.014, 0.008, segs=6)
        _cyl(bm_celadon, (tx + 0.02, ty + 0.02, tz + 0.85), (tx + 0.05, ty + 0.02, tz + 0.79), 0.009, 0.009, segs=6)
        # 3 delicate celadon teacups (茶杯)
        for cx_o, cy_o in [(0.08, 0.05), (0.12, -0.05), (0.02, -0.07)]:
            _cyl(bm_celadon, (tx + cx_o, ty + cy_o, tz + 0.775), (tx + cx_o, ty + cy_o, tz + 0.82), 0.018, 0.026, segs=10)

    # Tea table #1: right out on the covered cantilevered waterside tea deck over the canal!
    add_tea_table_and_set(3.15, -0.42, Z_FLOOR1)
    # Tea table #2: inside the warm glowing ground-floor main hall (clearly visible through open doors!)
    add_tea_table_and_set(3.15, 2.05, Z_FLOOR1)
    # Tea table #3: low tea table inside the open second-floor balcony doorway!
    add_tea_table_and_set(3.15, 1.35, Z_FLOOR2)

    # Back-wall wooden tea shelf/counter inside ground floor
    _box(bm_dark, (3.15, 4.18, Z_FLOOR1 + 0.46), (2.40, 0.50, 0.92), bevel_w=0.008)
    for k in range(4):
        _cyl(bm_celadon, (2.35 + k * 0.52, 4.16, Z_FLOOR1 + 0.92), (2.35 + k * 0.52, 4.16, Z_FLOOR1 + 1.12), 0.075, 0.062, segs=10)

    # Hanging Song-Dynasty Ink-Wash Landscape Scrolls (山水画轴) positioned right in the open doorway sightlines of BOTH floors!
    bm_scroll = bmesh.new()
    uv_scroll = bm_scroll.loops.layers.uv.new("UVMap")
    # Ground-floor scholar screen scroll (aligned cleanly with close2 sightline through open center door!)
    for (sc_x, sc_y, sc_z, sw_h, sh_h) in [
        (3.52, 2.72, Z_FLOOR1 + 1.52, 0.44, 1.12),   # Ground floor focal scroll
        (3.62, 2.25, Z_FLOOR2 + 1.38, 0.40, 1.02),   # Second floor visible scroll through open balcony door!
    ]:
        _box(bm_dark, (sc_x, sc_y + 0.04, sc_z - 0.12), (sw_h * 2.45, 0.05, sh_h + 0.42), bevel_w=0.008)
        _add_uv_quad(
            bm_scroll, uv_scroll,
            (sc_x - sw_h, sc_y, sc_z - sh_h * 0.5),
            (sc_x + sw_h, sc_y, sc_z - sh_h * 0.5),
            (sc_x + sw_h, sc_y, sc_z + sh_h * 0.5),
            (sc_x - sw_h, sc_y, sc_z + sh_h * 0.5),
        )
        _cyl(bm_dark, (sc_x - sw_h - 0.06, sc_y - 0.015, sc_z + sh_h * 0.5), (sc_x + sw_h + 0.06, sc_y - 0.015, sc_z + sh_h * 0.5), 0.020, 0.020, segs=8)
        _cyl(bm_dark, (sc_x - sw_h - 0.08, sc_y - 0.015, sc_z - sh_h * 0.5), (sc_x + sw_h + 0.08, sc_y - 0.015, sc_z - sh_h * 0.5), 0.026, 0.026, segs=8)
    _link_obj("Teahouse_Interior_Scroll", bm_scroll, mats["scroll_painting"], col)

    # =========================================================================
    # 8. CARVED WOODEN PLAQUE "听雨茶肆" & FLUTTERING TEA BANNER "江南茗茶 · 龙井"
    # =========================================================================
    # Plaque cleanly mounted with generous clearance above the lower skirt roof tiles (facing South -Y, tilted 10° down!)
    pl_w, pl_h = 1.68, 0.56
    pl_pos = Vector((TH_XC, -1.24, Z_FLOOR2 + 0.50))
    pl_rot = Matrix.Rotation(math.radians(-10.0), 4, "X")

    # Carved rosewood frame backing
    ret_pb = bmesh.ops.create_cube(bm_dark, size=1.0)
    m_pb = Matrix.Translation(pl_pos) @ pl_rot @ Matrix.Diagonal((pl_w + 0.08, 0.075, pl_h + 0.08, 1.0))
    bmesh.ops.transform(bm_dark, matrix=m_pb, verts=ret_pb["verts"])
    # Brass mounting brackets
    for bx in (-0.58, 0.58):
        _cyl(bm_brass, (TH_XC + bx, -1.25, Z_FLOOR2 + 0.62), (TH_XC + bx, -1.04, Z_FLOOR2 + 0.78), 0.016, 0.016, segs=6)

    # Crisp UV-mapped front face for plaque_tingyu.png
    bm_plaque = bmesh.new()
    uv_pl = bm_plaque.loops.layers.uv.new("UVMap")
    p_corners = [
        Vector((-pl_w * 0.5, -0.042, -pl_h * 0.5)),
        Vector((pl_w * 0.5, -0.042, -pl_h * 0.5)),
        Vector((pl_w * 0.5, -0.042, pl_h * 0.5)),
        Vector((-pl_w * 0.5, -0.042, pl_h * 0.5)),
    ]
    w_corners = [pl_pos + (pl_rot @ p) for p in p_corners]
    _add_uv_quad(bm_plaque, uv_pl, w_corners[0], w_corners[1], w_corners[2], w_corners[3])
    _link_obj("Teahouse_Plaque_TingYu", bm_plaque, mats["plaque_tingyu"], col)

    # Vertical Fluttering Cloth Tea Banner ("江南茗茶 · 龙井") at Southwest Corner facing the Bridge & Hero Cam!
    # Angled slightly (-22° around Z) so it faces the hero camera AND canal cleanly!
    ban_x, ban_y, ban_z_top = 0.80, -1.32, 2.98
    ban_w, ban_h = 0.48, 1.28
    # Projecting dark-timber banner pole from southwest column (1.24, -1.14, 3.04) out to (0.50, -1.46, 3.08)
    _cyl(bm_dark, (1.24, -1.12, 3.02), (0.48, -1.42, 3.08), 0.026, 0.018, segs=8)
    # Brass pole finial knob
    _cyl(bm_brass, (0.48, -1.42, 3.08), (0.42, -1.44, 3.09), 0.030, 0.016, segs=8)
    # Horizontal top & bottom weighted cloth rods
    ban_yaw = math.radians(-24.0)
    ux = Vector((math.cos(ban_yaw), math.sin(ban_yaw), 0.0))
    uy = Vector((-math.sin(ban_yaw), math.cos(ban_yaw), 0.0))  # normal pointing back-right
    _cyl(bm_dark, Vector((ban_x, ban_y, ban_z_top)) - ux * (ban_w * 0.56), Vector((ban_x, ban_y, ban_z_top)) + ux * (ban_w * 0.56), 0.014, 0.014, segs=6)

    # Subdivided gently billowing double-sided cloth mesh (both front & back readable!)
    bm_ban = bmesh.new()
    uv_ban = bm_ban.loops.layers.uv.new("UVMap")
    nu_b, nv_b = 8, 18
    for side_sign in (1.0, -1.0):
        grid_b = []
        for iv in range(nv_b + 1):
            v = iv / nv_b  # 0 = bottom, 1 = top
            z = ban_z_top - ban_h * (1.0 - v)
            # Graceful breeze billow increasing toward bottom hem
            billow = (1.0 - v) ** 1.35 * (0.065 * math.sin((1.0 - v) * 3.4) + 0.03)
            row = []
            for iu in range(nu_b + 1):
                u = iu / nu_b
                x_loc = (u - 0.5) * ban_w
                ripple = 0.016 * (1.0 - v) * math.sin(u * math.pi * 2.0 + v * 3.0)
                pt = Vector((ban_x, ban_y, z)) + ux * x_loc + uy * (billow + ripple + side_sign * 0.003)
                u_tex = u if side_sign < 0 else (1.0 - u)
                row.append((bm_ban.verts.new(pt), u_tex, v))
            grid_b.append(row)
        for iv in range(nv_b):
            for iu in range(nu_b):
                v00, u00, vv00 = grid_b[iv][iu]
                v10, u10, vv10 = grid_b[iv][iu + 1]
                v11, u11, vv11 = grid_b[iv + 1][iu + 1]
                v01, u01, vv01 = grid_b[iv + 1][iu]
                if side_sign < 0:
                    f = bm_ban.faces.new([v00, v10, v11, v01])
                    uvs = [(u00, vv00), (u10, vv10), (u11, vv11), (u01, vv01)]
                else:
                    f = bm_ban.faces.new([v00, v01, v11, v10])
                    uvs = [(u00, vv00), (u01, vv01), (u11, vv11), (u10, vv10)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_ban].uv = uv
    _link_obj("Teahouse_Tea_Banner", bm_ban, mats["banner_tea"], col, smooth=True)

    # =========================================================================
    # 9. SEVEN GLOWING VERMILION-RED SILK PALACE LANTERNS (红灯笼) + LIGHTS
    # =========================================================================
    lantern_positions = [
        # 3 along lower cantilevered waterside eave (reflecting directly in emerald canal!)
        (1.62, -1.44, 2.66, 1.05),
        (3.15, -1.44, 2.66, 1.10),
        (4.68, -1.44, 2.66, 1.05),
        # 2 beneath upper second-floor flying eave
        (1.92, -1.32, 5.18, 1.00),
        (4.38, -1.32, 5.18, 1.00),
        # 1 welcoming guests at west entrance porch (facing bridge!)
        (0.92, 0.32, 2.74, 0.96),
        # 1 on waterside wooden dock post beside stone water steps!
        (0.88, -0.52, 1.92, 0.92),
    ]
    # Timber lantern post beside the stone water steps supporting lantern #7
    _cyl(bm_dark, (0.94, -0.44, STREET_Z), (0.94, -0.44, 2.48), 0.055, 0.048, segs=8)
    _box(bm_dark, (0.91, -0.50, 2.38), (0.06, 0.28, 0.06), bevel_w=0.005)
    # Tiny pitched cap on top of dock lantern post
    _box(bm_tile, (0.94, -0.44, 2.52), (0.24, 0.24, 0.08), bevel_w=0.015)

    for idx, (lx, ly, lz, sc) in enumerate(lantern_positions):
        _add_palace_lantern(bm_lantern, uv_lantern, bm_dark, bm_brass, bm_tassel, (lx, ly, lz), scale=sc)
        # Deep fiery vermilion-crimson Cycles Point Light casting vivid red reflections onto jade canal!
        ld = bpy.data.lights.new(name=f"Lantern_Light_{idx + 1}", type="POINT")
        ld.color = (1.0, 0.24, 0.06) if idx < 5 else (1.0, 0.34, 0.10)
        ld.energy = 88.0 if idx < 3 else (55.0 if idx < 5 else 30.0)
        ld.shadow_soft_size = 0.15
        lo = bpy.data.objects.new(name=f"Lantern_Light_{idx + 1}", object_data=ld)
        lo.location = (lx, ly, lz - 0.04)
        col.objects.link(lo)

    # Warm Golden-Amber Teahouse Interior Lights (making open lattice doors, scroll & glowing paper windows radiate warmth!)
    interior_lights = [
        ("Interior_Light_Ground_Center", (3.15, 1.95, 2.65), (1.0, 0.62, 0.25), 240.0, 0.42),
        ("Interior_Light_Ground_Scroll", (3.15, 2.75, 2.55), (1.0, 0.74, 0.40), 155.0, 0.32),
        ("Interior_Light_Deck_Warm", (3.15, -0.42, 2.75), (1.0, 0.50, 0.18), 110.0, 0.36),
        ("Interior_Light_Upper_Hall", (3.15, 1.75, 5.15), (1.0, 0.60, 0.24), 210.0, 0.45),
    ]
    for name, loc, color, energy, rad in interior_lights:
        ld = bpy.data.lights.new(name=name, type="POINT")
        ld.color = color
        ld.energy = energy
        ld.shadow_soft_size = rad
        lo = bpy.data.objects.new(name=name, object_data=ld)
        lo.location = loc
        col.objects.link(lo)

    # Link all teahouse geometry objects
    _link_obj("Teahouse_Stone_Plinth", bm_plinth, mats["bridge_stone"], col)
    _link_obj("Teahouse_White_Lime_Walls", bm_lime, mats["lime_wall"], col)
    _link_obj("Teahouse_Dark_Timber", bm_dark, mats["dark_timber"], col)
    _link_obj("Teahouse_Warm_Wood_Lattice", bm_warm, mats["warm_wood"], col)
    _link_obj("Teahouse_Dark_Roof_Tiles", bm_tile, mats["roof_tile"], col)
    _link_obj("Teahouse_Interior_Plaster", bm_int_wall, mats["interior_wall"], col)
    _link_obj("Teahouse_Window_Paper", bm_paper, mats["window_paper"], col)
    _link_obj("Teahouse_Brass_Hardware", bm_brass, mats["brass"], col, smooth=True)
    _link_obj("Teahouse_Celadon_TeaSets", bm_celadon, mats["celadon"], col, smooth=True)
    _link_obj("Teahouse_Lantern_Silk", bm_lantern, mats["lantern_red"], col, smooth=True)
    _link_obj("Teahouse_Lantern_Tassels", bm_tassel, mats["tassel_red"], col, smooth=True)
