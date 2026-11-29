"""Hero Architecture: Two-Story Snow-Capped Wooden Ryokan Inn (雪见温泉旅馆).
Features:
- Raised stone foundation & dark timber post-and-beam structure (真壁造)
- L-shaped hinoki Engawa veranda overlooking the steaming rotenburo pool
- Backlit warm amber Shoji sliding doors on 1F & 2F + iconic circular Marumado window
- Grand curved Kawara-tile roofs (1F eaves & 2F Irimoya gabled roof) loaded with sculpted pillows of snow + hanging crystal icicles
- 3-panel fluttering Onsen Noren curtain (温 | ゆ | 泉), carved signboard (雪见温泉 · SNOW ONSEN), vertical pillar plaque (露天风吕), glowing washi hanging lanterns
- Cozy veranda chabudai tea table, steaming kyusu teapot, cups, zabuton cushions & wooden geta sandals
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

from terrain_pool import ensure_collection, link_obj, terrain_height


def _add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, rot_x=0.0, rot_y=0.0, mat_idx=0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    mat = (
        Matrix.Translation((cx, cy, cz))
        @ Matrix.Rotation(rot_z, 4, "Z")
        @ Matrix.Rotation(rot_y, 4, "Y")
        @ Matrix.Rotation(rot_x, 4, "X")
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    for v in verts:
        v.co = mat @ v.co
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
    return verts


def _add_cyl(bm, p0, p1, r0, r1=None, segs=12):
    if r1 is None:
        r1 = r0
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-5:
        return
    z_axis = dv.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()

    ring0, ring1 = [], []
    for i in range(segs):
        a = (i / segs) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        off0 = (x_axis * ca + y_axis * sa) * r0
        off1 = (x_axis * ca + y_axis * sa) * r1
        ring0.append(bm.verts.new(v0 + off0))
        ring1.append(bm.verts.new(v1 + off1))

    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((ring0[i], ring0[inext], ring1[inext], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)


def _add_shoji_panel(bm_wood, bm_paper, cx, cy, z0, width, height, normal_axis="-Y", cols=4, rows=6):
    """Build a traditional Japanese Shoji sliding door panel with real 3D kumiko mullions & backlit paper."""
    frame_t = 0.048
    frame_d = 0.042
    mul_t = 0.016
    mul_d = 0.022
    kick_h = 0.28  # lower wood kick panel (腰板)

    def place_local(bm, lx, ly, lz, sx, sy, sz):
        # Local X along panel width, Local Y along panel normal thickness, Local Z vertical
        if normal_axis == "-Y":
            _add_box(bm, cx + lx, cy + ly, z0 + lz, sx, sy, sz)
        elif normal_axis == "-X":
            _add_box(bm, cx + ly, cy + lx, z0 + lz, sy, sx, sz)
        elif normal_axis == "+X":
            _add_box(bm, cx - ly, cy + lx, z0 + lz, sy, sx, sz)

    # Outer timber stiles & rails
    place_local(bm_wood, -width / 2 + frame_t / 2, 0, height / 2, frame_t, frame_d, height)
    place_local(bm_wood, width / 2 - frame_t / 2, 0, height / 2, frame_t, frame_d, height)
    place_local(bm_wood, 0, 0, height - frame_t / 2, width, frame_d, frame_t)
    place_local(bm_wood, 0, 0, kick_h / 2, width - frame_t, frame_d * 0.85, kick_h)

    # Inner glowing paper sheet
    paper_h = height - kick_h - frame_t
    paper_w = width - 2 * frame_t
    place_local(bm_paper, 0, 0.008, kick_h + paper_h / 2, paper_w + 0.01, 0.012, paper_h + 0.01)

    # Fine kumiko vertical & horizontal wooden grid mullions
    for ic in range(1, cols):
        lx = -paper_w / 2 + paper_w * (ic / cols)
        place_local(bm_wood, lx, -0.004, kick_h + paper_h / 2, mul_t, mul_d, paper_h)
    for ir in range(1, rows):
        lz = kick_h + paper_h * (ir / rows)
        place_local(bm_wood, 0, -0.004, lz, paper_w, mul_d, mul_t)


def _build_curved_roof_slope(bm_tile, bm_snow, bm_wood, x0, x1, y_eave, y_ridge, z_eave, z_ridge,
                             sag=0.22, slope_dir=-1, snow_thick=0.22, tile_ribs=26, seed=10):
    """Build one sweeping concave Japanese kawara-tile roof plane + sculpted thick white snow pillow + rafters.
    slope_dir = -1 means eave is at smaller Y (front slope); +1 means eave is at larger Y (back slope).
    """
    nu = 36
    nv = 14
    width = x1 - x0

    def roof_pt(u, v):
        # u in [0, 1] along X; v in [0, 1] from eave (0) to ridge (1)
        x = x0 + width * u
        y = y_eave + (y_ridge - y_eave) * v
        # Concave Japanese roof curve (反り) + gentle upward flip at eave corners!
        corner_lift = 0.14 * ((abs(u - 0.5) * 2.0) ** 3) * (1.0 - v) ** 1.4
        z = z_eave + (z_ridge - z_eave) * (v ** 1.18) - sag * math.sin(v * math.pi) + corner_lift
        return Vector((x, y, z))

    # 1. Base solid tiled roof deck (thickness 0.11m)
    top_g = [[bm_tile.verts.new(roof_pt(iu / nu, iv / nv)) for iu in range(nu + 1)] for iv in range(nv + 1)]
    bot_g = [[bm_tile.verts.new(roof_pt(iu / nu, iv / nv) - Vector((0, 0, 0.11))) for iu in range(nu + 1)] for iv in range(nv + 1)]

    flip = (slope_dir > 0)
    for iv in range(nv):
        for iu in range(nu):
            q_top = (top_g[iv][iu], top_g[iv][iu + 1], top_g[iv + 1][iu + 1], top_g[iv + 1][iu])
            q_bot = (bot_g[iv][iu], bot_g[iv + 1][iu], bot_g[iv + 1][iu + 1], bot_g[iv][iu + 1])
            bm_tile.faces.new(tuple(reversed(q_top)) if flip else q_top)
            bm_tile.faces.new(tuple(reversed(q_bot)) if flip else q_bot)

    # Perimeter fascia edges of roof deck
    for iu in range(nu):
        q0 = (bot_g[0][iu], bot_g[0][iu + 1], top_g[0][iu + 1], top_g[0][iu])
        bm_tile.faces.new(tuple(reversed(q0)) if flip else q0)
        q1 = (bot_g[nv][iu + 1], bot_g[nv][iu], top_g[nv][iu], top_g[nv][iu + 1])
        bm_tile.faces.new(tuple(reversed(q1)) if flip else q1)
    for iv in range(nv):
        ql = (bot_g[iv + 1][0], bot_g[iv][0], top_g[iv][0], top_g[iv + 1][0])
        bm_tile.faces.new(tuple(reversed(ql)) if flip else ql)
        qr = (bot_g[iv][nu], bot_g[iv + 1][nu], top_g[iv + 1][nu], top_g[iv][nu])
        bm_tile.faces.new(tuple(reversed(qr)) if flip else qr)

    # 2. Raised half-round Kawara tile ribs (半丸瓦) running from ridge down to exposed eave nibs!
    for ir in range(tile_ribs + 1):
        u = (ir + 0.25) / (tile_ribs + 0.5)
        u = max(0.015, min(0.985, u))
        for iv in range(nv):
            p0 = roof_pt(u, iv / nv) + Vector((0, 0, 0.025))
            p1 = roof_pt(u, (iv + 1) / nv) + Vector((0, 0, 0.025))
            _add_cyl(bm_tile, p0, p1, 0.032, 0.032, segs=6)
        # Round end-cap tile ornament (轩丸瓦) peeking right out below snow at eave!
        pe = roof_pt(u, 0.0) + Vector((0, slope_dir * 0.04, 0.015))
        _add_cyl(bm_tile, pe, pe + Vector((0, -slope_dir * 0.06, 0.01)), 0.042, 0.042, segs=8)

    # 3. Exposed Cedar Rafters (垂木) neatly arrayed underneath the overhanging eaves!
    n_rafters = max(8, int(width * 2.8))
    for ir in range(n_rafters):
        u = 0.03 + 0.94 * (ir / max(1, n_rafters - 1))
        p_eave = roof_pt(u, 0.03) - Vector((0, 0, 0.14))
        p_in = roof_pt(u, 0.52) - Vector((0, 0, 0.14))
        _add_cyl(bm_wood, p_eave, p_in, 0.036, 0.036, segs=6)

    # 4. Lush Sculpted Fresh Snow Pillow Blanket draped organically over the curved tiles!
    # Leaves dark gable bargeboard edges slightly crisp while piling thick pillowy snow across the slope!
    snu, snv = 34, 14
    s_top = [[None] * (snu + 1) for _ in range(snv + 1)]
    s_bot = [[None] * (snu + 1) for _ in range(snv + 1)]

    for iv in range(snv + 1):
        v = iv / snv
        # Slight soft pillow droop right at the front eave edge (v=0) and tuck smoothly at ridge (v=1)
        v_eff = -0.025 + 1.025 * v
        v_clamped = max(0.0, min(1.0, v_eff))
        for iu in range(snu + 1):
            u = iu / snu
            u_in = 0.022 + 0.956 * u
            base_p = roof_pt(u_in, v_clamped)
            # Soft rounded thickness envelope: thick fluffy pillows in middle, rounded lip at perimeter
            edge_u = math.sin(u * math.pi) ** 0.38
            edge_v = math.sin(v * math.pi) ** 0.34
            # Slight wavy wind-sculpted drifts in the snow pillow
            drift = (
                1.0
                + 0.24 * math.sin(u * 9.5 + seed) * math.cos(v * 5.0 + seed * 0.5)
                + 0.14 * math.cos(u * 17.0 - v * 8.5 + seed)
            )
            h_snow = snow_thick * edge_u * edge_v * drift + 0.022
            # Soft overhang roll right at eave lip
            lip_out = slope_dir * 0.075 * ((1.0 - v) ** 2.4) * edge_u
            lip_drop = -0.045 * ((1.0 - v) ** 3.0) * edge_u
            s_top[iv][iu] = bm_snow.verts.new(base_p + Vector((0.0, lip_out, h_snow + lip_drop + 0.025)))
            s_bot[iv][iu] = bm_snow.verts.new(base_p + Vector((0.0, lip_out * 0.3, 0.015 + lip_drop * 0.5)))

    for iv in range(snv):
        for iu in range(snu):
            qt = (s_top[iv][iu], s_top[iv][iu + 1], s_top[iv + 1][iu + 1], s_top[iv + 1][iu])
            qb = (s_bot[iv][iu], s_bot[iv + 1][iu], s_bot[iv + 1][iu + 1], s_bot[iv][iu + 1])
            bm_snow.faces.new(tuple(reversed(qt)) if flip else qt)
            bm_snow.faces.new(tuple(reversed(qb)) if flip else qb)

    for iu in range(snu):
        q0 = (s_bot[0][iu], s_bot[0][iu + 1], s_top[0][iu + 1], s_top[0][iu])
        bm_snow.faces.new(tuple(reversed(q0)) if flip else q0)
        q1 = (s_bot[snv][iu + 1], s_bot[snv][iu], s_top[snv][iu], s_top[snv][iu + 1])
        bm_snow.faces.new(tuple(reversed(q1)) if flip else q1)
    for iv in range(snv):
        ql = (s_bot[iv + 1][0], s_bot[iv][0], s_top[iv][0], s_top[iv + 1][0])
        bm_snow.faces.new(tuple(reversed(ql)) if flip else ql)
        qr = (s_bot[iv][snu], s_bot[iv + 1][snu], s_top[iv + 1][snu], s_top[iv][snu])
        bm_snow.faces.new(tuple(reversed(qr)) if flip else qr)


def _add_icicle_row(bm_ice, p_start, p_end, count=18, seed=55, min_len=0.09, max_len=0.25):
    """Hang glistening tapered crystal icicles along roof eave edges."""
    rng = random.Random(seed)
    p0, p1 = Vector(p_start), Vector(p_end)
    for i in range(count):
        t = (i + rng.uniform(0.15, 0.85)) / count
        top = p0.lerp(p1, t)
        # Clusteric natural rhythm: alternating longer & shorter icicles
        ln = rng.uniform(min_len, max_len) * (0.75 + 0.45 * math.sin(t * 14.0 + seed))
        rad = rng.uniform(0.011, 0.022)
        mid = top - Vector((0, 0, ln * 0.45))
        tip = top - Vector((0, 0, ln))
        # Tapered two-segment crystal icicle
        segs = 6
        r0, r1 = [], []
        for k in range(segs):
            a = (k / segs) * math.tau
            r0.append(bm_ice.verts.new(top + Vector((math.cos(a) * rad, math.sin(a) * rad, 0.02))))
            r1.append(bm_ice.verts.new(mid + Vector((math.cos(a) * rad * 0.48, math.sin(a) * rad * 0.48, 0.0))))
        v_tip = bm_ice.verts.new(tip)
        bm_ice.faces.new(r0)
        for k in range(segs):
            kn = (k + 1) % segs
            bm_ice.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            bm_ice.faces.new((r1[k], r1[kn], v_tip))


def _build_textured_signboard(col, mats):
    """Carved wooden '雪见温泉 · SNOW ONSEN' signboard mounted cleanly ABOVE the 1F eave snow pillow."""
    cx, cy, cz = 3.92, -0.80, 3.14
    w, h, d = 1.54, 0.58, 0.075
    tilt = math.radians(-4.0)  # tilted slightly downward toward viewer

    # Dark timber frame backing + vertical struts anchored into 1F eave roof!
    bm_fr = bmesh.new()
    _add_box(bm_fr, 0, 0.02, 0, w + 0.09, d, h + 0.09)
    _add_box(bm_fr, -w * 0.36, 0.06, -h * 0.55, 0.065, 0.065, 0.32)
    _add_box(bm_fr,  w * 0.36, 0.06, -h * 0.55, 0.065, 0.065, 0.32)
    _add_box(bm_fr, -w * 0.36, 0.28, -0.10, 0.06, 0.44, 0.065)
    _add_box(bm_fr,  w * 0.36, 0.28, -0.10, 0.06, 0.44, 0.065)
    fr_obj = link_obj(col, "Ryokan_Signboard_Frame", bm_fr, mat=mats["dark_wood"], smooth=False)
    fr_obj.location = (cx, cy, cz)
    fr_obj.rotation_euler = (tilt, 0, 0)

    # Front UV-mapped sign face facing -Y
    bm_face = bmesh.new()
    uv_layer = bm_face.loops.layers.uv.new("UVMap")
    v0 = bm_face.verts.new((-w / 2, -d / 2 + 0.015, -h / 2))
    v1 = bm_face.verts.new(( w / 2, -d / 2 + 0.015, -h / 2))
    v2 = bm_face.verts.new(( w / 2, -d / 2 + 0.015,  h / 2))
    v3 = bm_face.verts.new((-w / 2, -d / 2 + 0.015,  h / 2))
    face = bm_face.faces.new((v0, v1, v2, v3))
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    face_obj = link_obj(col, "Ryokan_Signboard_Face", bm_face, mat=mats["sign_onsen"], smooth=False)
    face_obj.location = (cx, cy, cz)
    face_obj.rotation_euler = (tilt, 0, 0)

    # Neat little snow cap sitting right on top of the signboard frame!
    bm_sn = bmesh.new()
    ret = bmesh.ops.create_icosphere(bm_sn, subdivisions=3, radius=1.0)
    for v in ret["verts"]:
        p = v.co
        v.co = Vector((p.x * (w * 0.52), p.y * 0.085, p.z * 0.065 * (0.4 if p.z < 0 else 1.0)))
    sn_obj = link_obj(col, "Ryokan_Signboard_Snow", bm_sn, mat=mats["snow"], smooth=True)
    sn_obj.location = (cx, cy + 0.02, cz + h / 2 + 0.048)


def _build_pillar_plaque(col, mats):
    """Vertical cedar plaque '露天风吕 · 营业中' mounted proud on the FRONT face of entrance column (3.06, -0.02)."""
    px, py, pz = 3.06, -0.122, 1.56
    w, h = 0.23, 0.54

    bm_bk = bmesh.new()
    _add_box(bm_bk, px, py + 0.014, pz, w + 0.026, 0.024, h + 0.026)
    link_obj(col, "Ryokan_Plaque_Back", bm_bk, mat=mats["dark_wood"], smooth=False)

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    v0 = bm.verts.new((px - w / 2, py, pz - h / 2))
    v1 = bm.verts.new((px + w / 2, py, pz - h / 2))
    v2 = bm.verts.new((px + w / 2, py, pz + h / 2))
    v3 = bm.verts.new((px - w / 2, py, pz + h / 2))
    f = bm.faces.new((v0, v1, v2, v3))
    for loop, coord in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv].uv = coord
    link_obj(col, "Ryokan_Pillar_Plaque", bm, mat=mats["ryokan_plaque"], smooth=False)


def _build_noren_curtain(col, mats):
    """3-panel crimson Onsen Noren curtain (温 | ゆ | 泉) hung on bamboo rod across the bathhouse entrance."""
    x_left, x_right = 3.24, 4.64
    y_rod = 0.08
    z_rod = 2.48
    curtain_h = 0.72
    total_w = x_right - x_left
    gap = 0.028
    panel_w = (total_w - 2.0 * gap) / 3.0

    # Bamboo hanging rod + brackets
    bm_rod = bmesh.new()
    _add_cyl(bm_rod, (x_left - 0.10, y_rod, z_rod), (x_right + 0.10, y_rod, z_rod), 0.022, 0.022, segs=10)
    link_obj(col, "Noren_Bamboo_Rod", bm_rod, mat=mats["bamboo_dry"], smooth=True)

    # 3 gently billowing fabric panels with exact 1/3 UV slice mapping
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nu, nv = 6, 10

    for p_idx in range(3):
        px0 = x_left + p_idx * (panel_w + gap)
        u0 = p_idx / 3.0 + 0.008
        u1 = (p_idx + 1) / 3.0 - 0.008
        # Subtle breeze sway per panel
        sway_amp = [0.055, 0.078, 0.048][p_idx]
        grid = []
        for iv in range(nv + 1):
            v_frac = iv / nv  # 0 at top rod, 1 at bottom hem
            z = z_rod - v_frac * curtain_h
            # Organic fabric billow slightly outward (-Y) in gentle night breeze
            y_sway = -sway_amp * (v_frac ** 1.65)
            row = []
            for iu in range(nu + 1):
                u_frac = iu / nu
                x = px0 + u_frac * panel_w
                ripple = 0.012 * math.sin(u_frac * math.pi) * v_frac
                row.append(bm.verts.new((x, y_rod + y_sway - ripple, z)))
            grid.append(row)

        for iv in range(nv):
            for iu in range(nu):
                # Face normal points -Y (toward front viewer)
                v00 = grid[iv + 1][iu]
                v10 = grid[iv + 1][iu + 1]
                v11 = grid[iv][iu + 1]
                v01 = grid[iv][iu]
                f = bm.faces.new((v00, v10, v11, v01))
                ua = u0 + (u1 - u0) * (iu / nu)
                ub = u0 + (u1 - u0) * ((iu + 1) / nu)
                # Note PIL top is V=1.0, bottom is V=0.0
                va = 1.0 - (iv + 1) / nv
                vb = 1.0 - iv / nv
                for loop, coord in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                    loop[uv_layer].uv = coord

    # Solidify slightly (6mm) so curtain reads double-sided cleanly from all angles!
    obj = link_obj(col, "Onsen_Noren_Curtain", bm, mat=mats["noren_onsen"], smooth=True)
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = 0.008
    mod.offset = 0.0
    return obj


def _build_hanging_lantern(col, mats, name, loc, hang_top_z, yaw=0.0):
    """Handmade Japanese Washi Paper Hanging Lantern (和纸灯笼 / Chōchin) with glowing calligraphy facing viewer."""
    lx, ly, lz = loc
    h = 0.44
    r_mid = 0.155
    segs = 24
    rings = 14

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    ring_verts = []

    for ir in range(rings + 1):
        v_frac = ir / rings  # 0 bottom -> 1 top
        z = lz - h / 2 + v_frac * h
        # Classic oval lantern barrel bulge with delicate bamboo rib undulations
        profile = math.sin(0.18 * math.pi + v_frac * 0.64 * math.pi)
        rib = 1.0 + 0.022 * math.sin(v_frac * 11.0 * math.pi)
        rad = r_mid * profile * rib
        ring = []
        for iseg in range(segs + 1):
            u_frac = iseg / segs
            # Offset by -pi so U=0.25 ('汤 · 温泉') faces directly -Y (front camera!), rotated by yaw!
            ang = u_frac * math.tau - math.pi + yaw
            ring.append(bm.verts.new((lx + math.cos(ang) * rad, ly + math.sin(ang) * rad, z)))
        ring_verts.append(ring)

    for ir in range(rings):
        for iseg in range(segs):
            v00 = ring_verts[ir][iseg]
            v10 = ring_verts[ir][iseg + 1]
            v11 = ring_verts[ir + 1][iseg + 1]
            v01 = ring_verts[ir + 1][iseg]
            f = bm.faces.new((v00, v10, v11, v01))
            ua, ub = iseg / segs, (iseg + 1) / segs
            va, vb = ir / rings, (ir + 1) / rings
            for loop, coord in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                loop[uv_layer].uv = coord

    link_obj(col, f"{name}_Paper", bm, mat=mats["lantern_washi"], smooth=True)

    # Dark lacquer top/bottom rims + suspension rod up into eaves
    bm_cap = bmesh.new()
    _add_cyl(bm_cap, (lx, ly, lz + h / 2 - 0.01), (lx, ly, lz + h / 2 + 0.032), r_mid * 0.56, r_mid * 0.52, segs=16)
    _add_cyl(bm_cap, (lx, ly, lz - h / 2 - 0.032), (lx, ly, lz - h / 2 + 0.01), r_mid * 0.52, r_mid * 0.56, segs=16)
    # Suspension cord/wire
    _add_cyl(bm_cap, (lx, ly, lz + h / 2 + 0.03), (lx, ly, hang_top_z), 0.008, 0.008, segs=6)
    # Small decorative bottom tassel ring
    _add_cyl(bm_cap, (lx, ly, lz - h / 2 - 0.09), (lx, ly, lz - h / 2 - 0.03), 0.014, 0.008, segs=8)
    link_obj(col, f"{name}_Hardware", bm_cap, mat=mats["dark_wood"], smooth=True)


def _build_veranda_tea_set(col, mats):
    """Low hinoki Chabudai table, cast-iron teapot, green-tea cups, zabuton cushions & wooden geta sandals."""
    deck_z = 0.695
    tx, ty = 1.68, 0.34

    # 1. Chabudai low tea table
    bm_tbl = bmesh.new()
    _add_box(bm_tbl, tx, ty, deck_z + 0.255, 0.78, 0.52, 0.038)
    for dx in (-0.31, 0.31):
        for dy in (-0.19, 0.19):
            _add_box(bm_tbl, tx + dx, ty + dy, deck_z + 0.122, 0.042, 0.042, 0.244)
    # Lacquered serving tray on table
    link_obj(col, "Veranda_Chabudai_Table", bm_tbl, mat=mats["dark_wood"], smooth=False)

    bm_tray = bmesh.new()
    _add_box(bm_tray, tx, ty, deck_z + 0.282, 0.38, 0.26, 0.016)
    for dx in (-0.185, 0.185):
        _add_box(bm_tray, tx + dx, ty, deck_z + 0.296, 0.014, 0.26, 0.024)
    for dy in (-0.125, 0.125):
        _add_box(bm_tray, tx, ty + dy, deck_z + 0.296, 0.38, 0.014, 0.024)
    link_obj(col, "Veranda_Tea_Tray", bm_tray, mat=mats["crimson_lacquer"], smooth=False)

    # 2. Cast-iron Tetsubin teapot (铁壶) + spout + arch handle
    bm_pot = bmesh.new()
    pot_c = Vector((tx - 0.07, ty + 0.01, deck_z + 0.355))
    ret = bmesh.ops.create_uvsphere(bm_pot, u_segments=18, v_segments=12, radius=1.0)
    for v in ret["verts"]:
        v.co = Vector((v.co.x * 0.072, v.co.y * 0.072, v.co.z * 0.056)) + pot_c
    # Lid knob
    _add_cyl(bm_pot, pot_c + Vector((0, 0, 0.052)), pot_c + Vector((0, 0, 0.075)), 0.016, 0.010, segs=10)
    # Spout
    _add_cyl(bm_pot, pot_c + Vector((0.055, 0, 0.005)), pot_c + Vector((0.115, 0, 0.045)), 0.016, 0.008, segs=8)
    # Arch handle
    prev = None
    for k in range(11):
        a = (k / 10) * math.pi
        p = pot_c + Vector((0.0, math.cos(a) * 0.068, 0.03 + math.sin(a) * 0.095))
        if prev is not None:
            _add_cyl(bm_pot, prev, p, 0.007, 0.007, segs=6)
        prev = p
    link_obj(col, "Veranda_Tetsubin_Teapot", bm_pot, mat=mats["iron_dark"], smooth=True)

    # 3. Two ceramic teacups + green matcha tea inside
    bm_cup = bmesh.new()
    bm_tea = bmesh.new()
    for cx_c, cy_c in [(tx + 0.09, ty - 0.05), (tx + 0.11, ty + 0.055)]:
        cz0 = deck_z + 0.290
        _add_cyl(bm_cup, (cx_c, cy_c, cz0), (cx_c, cy_c, cz0 + 0.055), 0.024, 0.032, segs=14)
        _add_cyl(bm_tea, (cx_c, cy_c, cz0 + 0.044), (cx_c, cy_c, cz0 + 0.049), 0.027, 0.027, segs=12)
    link_obj(col, "Veranda_Tea_Cups", bm_cup, mat=mats["ceramic_cream"], smooth=True)
    link_obj(col, "Veranda_Tea_Liquid", bm_tea, mat=mats["tea_liquid"], smooth=True)

    # 4. Two plump indigo Zabuton floor cushions flanking the chabudai table
    bm_zab = bmesh.new()
    for zx, zy in [(tx - 0.62, ty + 0.02), (tx + 0.62, ty + 0.02)]:
        ret = bmesh.ops.create_icosphere(bm_zab, subdivisions=3, radius=1.0)
        for v in ret["verts"]:
            p = v.co
            # Soft squarish pillow shaping
            sx = math.copysign(abs(p.x) ** 0.72, p.x) * 0.23
            sy = math.copysign(abs(p.y) ** 0.72, p.y) * 0.23
            sz = p.z * 0.052
            v.co = Vector((zx + sx, zy + sy, deck_z + 0.046 + sz))
    link_obj(col, "Veranda_Zabuton_Cushions", bm_zab, mat=mats["zabuton_indigo"], smooth=True)

    # 5. Neat pair of wooden Geta sandals (木屐) resting on the entrance threshold stone (3.88, -0.44)
    gs_z = terrain_height(3.88, -0.44) + 0.082
    bm_geta = bmesh.new()
    bm_strap = bmesh.new()
    for gx, yaw in [(3.78, 0.06), (3.96, -0.04)]:
        gy = -0.42
        _add_box(bm_geta, gx, gy, gs_z + 0.042, 0.095, 0.23, 0.022, rot_z=yaw)
        _add_box(bm_geta, gx, gy - 0.055, gs_z + 0.016, 0.090, 0.022, 0.032, rot_z=yaw)
        _add_box(bm_geta, gx, gy + 0.055, gs_z + 0.016, 0.090, 0.022, 0.032, rot_z=yaw)
        # Crimson V-straps (鼻绪)
        _add_cyl(bm_strap, (gx, gy + 0.06, gs_z + 0.055), (gx - 0.038, gy - 0.02, gs_z + 0.055), 0.010, 0.010, segs=6)
        _add_cyl(bm_strap, (gx, gy + 0.06, gs_z + 0.055), (gx + 0.038, gy - 0.02, gs_z + 0.055), 0.010, 0.010, segs=6)
    link_obj(col, "Entrance_Geta_Wood", bm_geta, mat=mats["hinoki_wood"], smooth=False)
    link_obj(col, "Entrance_Geta_Straps", bm_strap, mat=mats["crimson_lacquer"], smooth=True)


def build_ryokan_inn(mats):
    col = ensure_collection("02_Ryokan_Inn_Hero")

    bm_stone = bmesh.new()
    bm_dark = bmesh.new()
    bm_hinoki = bmesh.new()
    bm_plaster = bmesh.new()
    bm_shoji1 = bmesh.new()
    bm_shoji2 = bmesh.new()
    bm_tile = bmesh.new()
    bm_snow = bmesh.new()
    bm_ice = bmesh.new()
    bm_tatami = bmesh.new()

    # =========================================================================
    # 1. RAISED CUT-STONE FOUNDATION & L-SHAPED HINOKI ENGAWA VERANDA
    # =========================================================================
    # Main stone foundation plinth (X in [0.45, 5.05], Y in [0.75, 4.95], Z in [-0.05, 0.62])
    _add_box(bm_stone, 2.75, 2.85, 0.28, 4.62, 4.22, 0.68)
    # Stepped granite sill under entrance porch
    _add_box(bm_stone, 3.92, 0.38, 0.22, 1.88, 0.96, 0.56)

    # Individual Hinoki wood deck planks for Front Engawa (X in [0.10, 3.08], Y in [-0.12, 0.92], Z = 0.68)
    deck_z = 0.68
    n_planks_f = 9
    for i in range(n_planks_f):
        py = -0.07 + i * 0.112
        _add_box(bm_hinoki, 1.59, py, deck_z, 3.00, 0.104, 0.034)
    # Entrance vestibule deck (X in [3.08, 4.92], Y in [0.16, 0.92], Z = 0.68)
    for i in range(7):
        py = 0.20 + i * 0.110
        _add_box(bm_hinoki, 4.00, py, deck_z, 1.84, 0.102, 0.034)
    # Left Pool-Facing Engawa Veranda (X in [-0.26, 0.60], Y in [0.55, 3.95], Z = 0.68)
    for i in range(8):
        px = -0.20 + i * 0.106
        _add_box(bm_hinoki, px, 2.25, deck_z, 0.098, 3.42, 0.034)

    # Dark wood deck fascia beams & support posts resting cleanly on cut stone footings!
    _add_box(bm_dark, 1.59, -0.11, deck_z - 0.06, 3.04, 0.06, 0.11)
    _add_box(bm_dark, -0.25, 2.25, deck_z - 0.06, 0.06, 3.48, 0.11)
    support_pts = [
        (0.18, -0.08), (1.15, -0.08), (2.15, -0.08), (3.06, -0.08), (4.82, 0.08),
        (-0.20, 0.65), (-0.20, 1.75), (-0.20, 2.85), (-0.20, 3.85),
    ]
    for sx, sy in support_pts:
        gz = terrain_height(sx, sy)
        h_post = (deck_z - 0.04) - (gz - 0.08)
        _add_box(bm_dark, sx, sy, gz - 0.08 + h_post / 2, 0.11, 0.11, h_post)
        # Cut stone footing pad
        _add_box(bm_stone, sx, sy, gz + 0.02, 0.20, 0.20, 0.16)

    # Low wooden step down from Entrance Vestibule to stone threshold
    _add_box(bm_hinoki, 3.92, 0.02, 0.50, 1.55, 0.34, 0.055)

    # Warm tatami interior room floor behind the slightly-ajar shoji door
    _add_box(bm_tatami, 2.75, 2.85, deck_z - 0.01, 4.18, 3.82, 0.04)

    # =========================================================================
    # 2. 1F TIMBER POST-AND-BEAM WALLS & GLOWING SHOJI DOORS
    # =========================================================================
    z1_bot = deck_z
    z1_top = 3.08
    h1 = z1_top - z1_bot

    # Solid core interior warm light-box / back walls (prevent any stray sky light leak!)
    _add_box(bm_plaster, 2.75, 4.82, z1_bot + h1 / 2, 4.46, 0.14, h1)  # Back wall (+Y)
    _add_box(bm_plaster, 4.94, 2.85, z1_bot + h1 / 2, 0.14, 4.02, h1)  # Right wall (+X)
    _add_box(bm_plaster, 0.56, 4.18, z1_bot + h1 / 2, 0.14, 1.32, h1)  # Left-back solid wall
    # Front-left wall spandrel above shoji & between veranda and entrance
    _add_box(bm_plaster, 1.80, 0.88, z1_top - 0.22, 2.52, 0.14, 0.44)
    _add_box(bm_plaster, 3.92, 0.88, z1_top - 0.22, 1.98, 0.14, 0.44)
    _add_box(bm_plaster, 0.56, 2.15, z1_top - 0.22, 0.14, 2.65, 0.44)

    # Structural dark cedar core columns (full height to Z=3.08)
    cols_core = [
        (0.55, 0.86), (3.06, 0.86), (4.94, 0.86),
        (0.55, 3.55), (0.55, 4.85), (4.94, 4.85), (4.94, 2.85),
    ]
    for cx_p, cy_p in cols_core:
        _add_box(bm_dark, cx_p, cy_p, z1_bot + h1 / 2, 0.15, 0.15, h1)

    # Outer veranda eave columns (capped strictly BELOW roof deck at Z=2.76 so ZERO posts poke through snow!)
    h_eave_col = 2.76 - z1_bot
    cols_outer = [
        (0.22, -0.06), (3.06, -0.02), (4.82, 0.04),
        (-0.20, 0.65), (-0.20, 3.82),
    ]
    for cx_p, cy_p in cols_outer:
        _add_box(bm_dark, cx_p, cy_p, z1_bot + h_eave_col / 2, 0.15, 0.15, h_eave_col)

    # Solid 1F ceiling/2F floor slab cap sealing the 1F-to-2F seam completely (ZERO light leak on right side!)
    _add_box(bm_dark, 2.75, 2.85, 3.16, 4.54, 4.14, 0.22)

    # Horizontal dark cedar girts / tie beams (桁・貫)
    for bz in (z1_bot + 0.06, z1_top - 0.44, z1_top - 0.06):
        _add_box(bm_dark, 2.75, 0.86, bz, 4.52, 0.16, 0.11)
        _add_box(bm_dark, 2.75, 4.85, bz, 4.52, 0.16, 0.11)
        _add_box(bm_dark, 0.55, 2.85, bz, 0.16, 4.12, 0.11)
        _add_box(bm_dark, 4.94, 2.85, bz, 0.16, 4.12, 0.11)
    # Outer eaves top tie beams supporting 1F porch roof (strictly below roof deck!)
    _add_box(bm_dark, 2.52, -0.04, 2.72, 4.78, 0.14, 0.14)
    _add_box(bm_dark, -0.20, 2.24, 2.72, 0.14, 3.35, 0.14)

    # 1F Front-Left Glowing Shoji Doors (3 panels, facing -Y onto the cozy Engawa veranda!)
    shoji_h1 = 1.94
    _add_shoji_panel(bm_dark, bm_shoji1, 1.04, 0.86, z1_bot + 0.04, 0.82, shoji_h1, "-Y", cols=4, rows=6)
    _add_shoji_panel(bm_dark, bm_shoji1, 1.82, 0.90, z1_bot + 0.04, 0.82, shoji_h1, "-Y", cols=4, rows=6)
    _add_shoji_panel(bm_dark, bm_shoji1, 2.60, 0.86, z1_bot + 0.04, 0.82, shoji_h1, "-Y", cols=4, rows=6)

    # 1F Front-Right Bathhouse Entrance Glowing Sliding Doors (behind the crimson Noren!)
    _add_shoji_panel(bm_dark, bm_shoji2, 3.55, 0.86, z1_bot + 0.04, 0.84, shoji_h1, "-Y", cols=4, rows=6)
    _add_shoji_panel(bm_dark, bm_shoji2, 4.38, 0.90, z1_bot + 0.04, 0.84, shoji_h1, "-Y", cols=4, rows=6)

    # 1F Left Pool-Facing Glowing Shoji Doors (3 wide panels radiating warm golden glow onto pool!)
    _add_shoji_panel(bm_dark, bm_shoji1, 0.55, 1.38, z1_bot + 0.04, 0.86, shoji_h1, "-X", cols=4, rows=6)
    _add_shoji_panel(bm_dark, bm_shoji1, 0.55, 2.22, z1_bot + 0.04, 0.86, shoji_h1, "-X", cols=4, rows=6)
    _add_shoji_panel(bm_dark, bm_shoji1, 0.55, 3.06, z1_bot + 0.04, 0.86, shoji_h1, "-X", cols=4, rows=6)

    # 1F Right Wall Glowing Lattice Window (proud of plaster wall X=4.94 so 'alt' view shines warmly!)
    _add_shoji_panel(bm_dark, bm_shoji1, 5.04, 2.45, z1_bot + 0.52, 1.38, 1.24, "+X", cols=8, rows=4)
    # Protective vertical dark timber koshi lattice bars outside the right window
    for ik in range(13):
        ky = 1.80 + ik * (1.30 / 12.0)
        _add_box(bm_dark, 5.10, ky, z1_bot + 1.14, 0.026, 0.024, 1.26)
    _add_box(bm_dark, 5.09, 2.45, z1_bot + 1.78, 0.08, 1.44, 0.06)
    _add_box(bm_dark, 5.09, 2.45, z1_bot + 0.50, 0.08, 1.44, 0.06)

    # Low balustrade rail along back half of Left Pool-Facing Engawa + subtle snow cap on rail
    _add_box(bm_dark, -0.20, 2.96, deck_z + 0.56, 0.08, 1.72, 0.06)
    _add_box(bm_dark, -0.20, 2.96, deck_z + 0.16, 0.06, 1.72, 0.05)
    for ir in range(11):
        ry = 2.15 + ir * (1.62 / 10.0)
        _add_box(bm_dark, -0.20, ry, deck_z + 0.36, 0.032, 0.032, 0.38)
    _add_box(bm_snow, -0.20, 2.96, deck_z + 0.61, 0.09, 1.66, 0.055)

    # =========================================================================
    # 3. 1F UNIFIED 3-SIDED HIP-MITERED WRAPAROUND EAVES ROOF (庇) + CONTINUOUS SNOW + ICICLES
    # =========================================================================
    # Mathematically seamless 45-deg Japanese hip roof wrapping Front (-Y), Left (-X), AND Right (+X)!
    # Inner core box: X in [0.65, 4.80], Y in [0.98, 4.95]; Outer eaves: X in [-0.74, 5.56], Y in [-0.82, 4.95].
    in_xl, in_xr, in_yf = 0.68, 4.78, 1.02
    out_xl, out_xr, out_yf = -0.74, 5.56, -0.82
    y_back_eave = 4.96

    def build_hip_trapezoid(p_in0, p_in1, p_out0, p_out1, z_in=3.34, z_out=2.66, snow_t=0.19, ribs=20, seed=11, flip=False):
        nu_h, nv_h = max(12, ribs), 10
        v_in0, v_in1 = Vector((p_in0[0], p_in0[1], 0)), Vector((p_in1[0], p_in1[1], 0))
        v_out0, v_out1 = Vector((p_out0[0], p_out0[1], 0)), Vector((p_out1[0], p_out1[1], 0))

        def hp(u, v):
            # v=0 at outer eave, v=1 at inner wall
            xy = v_out0.lerp(v_out1, u).lerp(v_in0.lerp(v_in1, u), v)
            z = z_out + (z_in - z_out) * (v ** 1.12) - 0.06 * math.sin(v * math.pi)
            return Vector((xy.x, xy.y, z))

        tg = [[bm_tile.verts.new(hp(iu / nu_h, iv / nv_h)) for iu in range(nu_h + 1)] for iv in range(nv_h + 1)]
        bg = [[bm_tile.verts.new(hp(iu / nu_h, iv / nv_h) - Vector((0, 0, 0.10))) for iu in range(nu_h + 1)] for iv in range(nv_h + 1)]
        st = [[None] * (nu_h + 1) for _ in range(nv_h + 1)]
        sb = [[None] * (nu_h + 1) for _ in range(nv_h + 1)]

        for iv in range(nv_h + 1):
            v = iv / nv_h
            for iu in range(nu_h + 1):
                u = iu / nu_h
                p = hp(u, v)
                ev = math.sin(v * math.pi) ** 0.38
                drift = 1.0 + 0.18 * math.sin(p.x * 1.9 + p.y * 1.7 + seed)
                hs = snow_t * ev * drift + 0.025
                st[iv][iu] = bm_snow.verts.new(p + Vector((0, 0, hs + 0.02)))
                sb[iv][iu] = bm_snow.verts.new(p + Vector((0, 0, 0.008)))

        for iv in range(nv_h):
            for iu in range(nu_h):
                qt = (tg[iv][iu], tg[iv][iu + 1], tg[iv + 1][iu + 1], tg[iv + 1][iu])
                qb = (bg[iv][iu], bg[iv + 1][iu], bg[iv + 1][iu + 1], bg[iv][iu + 1])
                qst = (st[iv][iu], st[iv][iu + 1], st[iv + 1][iu + 1], st[iv + 1][iu])
                qsb = (sb[iv][iu], sb[iv + 1][iu], sb[iv + 1][iu + 1], sb[iv][iu + 1])
                bm_tile.faces.new(tuple(reversed(qt)) if flip else qt)
                bm_tile.faces.new(tuple(reversed(qb)) if flip else qb)
                bm_snow.faces.new(tuple(reversed(qst)) if flip else qst)
                bm_snow.faces.new(tuple(reversed(qsb)) if flip else qsb)

        # Outer eave fascia + snow lip
        for iu in range(nu_h):
            qf = (bg[0][iu], bg[0][iu + 1], tg[0][iu + 1], tg[0][iu])
            qs = (sb[0][iu], sb[0][iu + 1], st[0][iu + 1], st[0][iu])
            bm_tile.faces.new(tuple(reversed(qf)) if flip else qf)
            bm_snow.faces.new(tuple(reversed(qs)) if flip else qs)

        # Tile ribs & eave round end-cap tiles (轩丸瓦) + underside cedar rafters
        for ir in range(ribs):
            u = (ir + 0.5) / ribs
            p0 = hp(u, 0.0) + Vector((0, 0, 0.02))
            p1 = hp(u, 1.0) + Vector((0, 0, 0.02))
            _add_cyl(bm_tile, p0, p1, 0.028, 0.028, segs=6)
            out_dir = (p0 - p1); out_dir.z = 0
            if out_dir.length > 1e-4:
                out_dir.normalize()
            _add_cyl(bm_tile, p0 - out_dir * 0.02, p0 + out_dir * 0.04, 0.040, 0.040, segs=8)
            _add_cyl(bm_dark, hp(u, 0.03) - Vector((0, 0, 0.13)), hp(u, 0.65) - Vector((0, 0, 0.13)), 0.032, 0.032, segs=6)

        # Crisp hip ridge tile beam (隅棟) along miter seams!
        _add_cyl(bm_tile, hp(0.0, 0.0) + Vector((0, 0, 0.035)), hp(0.0, 1.0) + Vector((0, 0, 0.035)), 0.045, 0.045, segs=8)
        _add_cyl(bm_tile, hp(1.0, 0.0) + Vector((0, 0, 0.035)), hp(1.0, 1.0) + Vector((0, 0, 0.035)), 0.045, 0.045, segs=8)

    # Front trapezoid (-Y)
    build_hip_trapezoid((in_xl, in_yf), (in_xr, in_yf), (out_xl, out_yf), (out_xr, out_yf),
                        z_in=3.30, z_out=2.66, snow_t=0.19, ribs=26, seed=11, flip=False)
    # Left trapezoid (-X)
    build_hip_trapezoid((in_xl, y_back_eave), (in_xl, in_yf), (out_xl, y_back_eave), (out_xl, out_yf),
                        z_in=3.30, z_out=2.66, snow_t=0.19, ribs=20, seed=12, flip=False)
    # Right trapezoid (+X) — seals right wall cleanly and looks stunning in 'alt' view!
    build_hip_trapezoid((in_xr, in_yf), (in_xr, y_back_eave), (out_xr, out_yf), (out_xr, y_back_eave),
                        z_in=3.30, z_out=2.66, snow_t=0.17, ribs=18, seed=13, flip=False)

    # Crystal icicles hanging from 1F front, left & right eaves!
    _add_icicle_row(bm_ice, (out_xl + 0.12, out_yf, 2.60), (2.95, out_yf, 2.60), count=16, seed=101, min_len=0.08, max_len=0.22)
    _add_icicle_row(bm_ice, (4.76, out_yf, 2.60), (out_xr - 0.10, out_yf, 2.60), count=5, seed=102, min_len=0.08, max_len=0.18)
    _add_icicle_row(bm_ice, (out_xl, out_yf + 0.15, 2.60), (out_xl, y_back_eave - 0.2, 2.60), count=18, seed=103, min_len=0.09, max_len=0.23)
    _add_icicle_row(bm_ice, (out_xr, out_yf + 0.15, 2.60), (out_xr, y_back_eave - 0.2, 2.60), count=14, seed=104, min_len=0.08, max_len=0.20)

    # =========================================================================
    # 4. 2F UPPER STORY, BALCONY, GLOWING SHOJI & ICONIC ROUND MARUMADO WINDOW
    # =========================================================================
    z2_bot = 3.22
    z2_top = 5.18
    h2 = z2_top - z2_bot

    # 2F Balcony deck (X in [0.68, 4.86], Y in [0.46, 1.24])
    _add_box(bm_hinoki, 2.77, 0.85, z2_bot, 4.18, 0.78, 0.08)
    # 2F Balcony traditional Japanese balustrade (高栏) + snow strip along top rail!
    rail_z = z2_bot + 0.68
    _add_box(bm_dark, 2.77, 0.50, rail_z, 4.24, 0.09, 0.075)
    _add_box(bm_dark, 2.77, 0.50, z2_bot + 0.20, 4.18, 0.06, 0.05)
    # Side returns of balcony rail
    for rx in (0.70, 4.84):
        _add_box(bm_dark, rx, 0.86, rail_z, 0.09, 0.74, 0.075)
        _add_box(bm_dark, rx, 0.86, z2_bot + 0.20, 0.06, 0.74, 0.05)
    # Balcony vertical balusters
    for ib in range(21):
        bx = 0.76 + ib * (4.02 / 20.0)
        _add_box(bm_dark, bx, 0.50, z2_bot + 0.44, 0.036, 0.036, 0.48)
    # Balcony corner newel posts
    for bx in (0.70, 2.08, 3.46, 4.84):
        _add_box(bm_dark, bx, 0.50, z2_bot + 0.38, 0.10, 0.10, 0.78)
    # Soft pillowy snow resting on the 2F balcony handrail!
    bm_rail_sn = bmesh.new()
    ret = bmesh.ops.create_cube(bm_rail_sn, size=1.0)
    bmesh.ops.subdivide_edges(bm_rail_sn, edges=bm_rail_sn.edges, cuts=6, use_grid_fill=True)
    for v in bm_rail_sn.verts:
        p = v.co
        puff = 0.015 * math.sin(p.x * 16.0)
        v.co = Vector((2.77 + p.x * 4.18, 0.50 + p.y * 0.11, rail_z + 0.055 + p.z * 0.065 + puff))
    for f in bm_rail_sn.faces:
        pass
    link_obj(col, "Ryokan_2F_Rail_Snow", bm_rail_sn, mat=mats["snow"], smooth=True)

    # 2F Main Structural Core Walls (X in [0.85, 4.68], Y in [1.22, 4.65])
    _add_box(bm_plaster, 2.76, 4.62, z2_bot + h2 / 2, 3.86, 0.14, h2)  # Back wall (+Y)
    _add_box(bm_plaster, 4.66, 2.92, z2_bot + h2 / 2, 0.14, 3.46, h2)  # Right wall (+X)
    _add_box(bm_plaster, 0.87, 2.92, z2_bot + h2 / 2, 0.14, 3.46, h2)  # Left wall (-X, holds Marumado!)
    _add_box(bm_plaster, 2.76, 1.24, z2_top - 0.18, 3.86, 0.14, 0.36)  # Front top spandrel

    # 2F Timber corner columns & horizontal lintels
    for cx_p, cy_p in [(0.86, 1.22), (2.76, 1.22), (4.66, 1.22), (0.86, 4.64), (4.66, 4.64)]:
        _add_box(bm_dark, cx_p, cy_p, z2_bot + h2 / 2, 0.14, 0.14, h2)
    for bz in (z2_bot + 0.06, z2_top - 0.36, z2_top - 0.04):
        _add_box(bm_dark, 2.76, 1.22, bz, 3.92, 0.16, 0.10)
        _add_box(bm_dark, 2.76, 4.64, bz, 3.92, 0.16, 0.10)
        _add_box(bm_dark, 0.86, 2.93, bz, 0.16, 3.52, 0.10)
        _add_box(bm_dark, 4.66, 2.93, bz, 0.16, 3.52, 0.10)

    # 2F Front Glowing Shoji Sliding Doors (4 elegant panels across front balcony!)
    shoji_h2 = 1.56
    for idx_p in range(4):
        px_p = 1.38 + idx_p * 0.92
        py_off = 1.22 if idx_p % 2 == 0 else 1.26
        _add_shoji_panel(bm_dark, bm_shoji1, px_p, py_off, z2_bot + 0.04, 0.88, shoji_h2, "-Y", cols=4, rows=5)

    # 2F Left Wall Iconic Round Marumado Window (雪见圆窗) overlooking the hot spring!
    mx, my, mz = 0.78, 2.88, 4.18
    m_rad = 0.54
    # Circular dark wood outer ring frame
    segs_m = 28
    for i in range(segs_m):
        a0 = (i / segs_m) * math.tau
        a1 = ((i + 1) / segs_m) * math.tau
        p0 = (mx, my + math.cos(a0) * m_rad, mz + math.sin(a0) * m_rad)
        p1 = (mx, my + math.cos(a1) * m_rad, mz + math.sin(a1) * m_rad)
        _add_cyl(bm_dark, p0, p1, 0.048, 0.048, segs=8)
    # Glowing circular warm amber paper disc inside Marumado
    disc_verts = []
    for i in range(segs_m):
        a = (i / segs_m) * math.tau
        disc_verts.append(bm_shoji2.verts.new((mx + 0.015, my + math.cos(a) * (m_rad - 0.02), mz + math.sin(a) * (m_rad - 0.02))))
    bm_shoji2.faces.new(list(reversed(disc_verts)))
    # Delicate vertical & horizontal bamboo mullions across Marumado
    for dy_m in (-0.34, -0.17, 0.0, 0.17, 0.34):
        half_h = math.sqrt(max(0.01, (m_rad - 0.03) ** 2 - dy_m ** 2))
        _add_cyl(bm_dark, (mx - 0.01, my + dy_m, mz - half_h), (mx - 0.01, my + dy_m, mz + half_h), 0.012, 0.012, segs=6)
    for dz_m in (-0.22, 0.22):
        half_w = math.sqrt(max(0.01, (m_rad - 0.03) ** 2 - dz_m ** 2))
        _add_cyl(bm_dark, (mx - 0.01, my - half_w, mz + dz_m), (mx - 0.01, my + half_w, mz + dz_m), 0.012, 0.012, segs=6)

    # 2F Right Wall Glowing Lattice Window (proud of plaster wall X=4.66 so 'alt' view glows warmly!)
    _add_shoji_panel(bm_dark, bm_shoji1, 4.76, 2.88, z2_bot + 0.32, 1.48, 1.18, "+X", cols=6, rows=4)

    # =========================================================================
    # 5. GRAND CURVED 2F GABLED / IRIMOYA ROOF (大屋顶 + 厚雪枕 + 鬼瓦 + 冰棱)
    # =========================================================================
    rx0, rx1 = -0.12, 5.66
    ry_mid = 2.90
    ry_front = -0.05
    ry_back = 5.75
    rz_eave = 5.06
    rz_ridge = 6.76

    # Front grand curved slope
    _build_curved_roof_slope(
        bm_tile, bm_snow, bm_dark,
        x0=rx0, x1=rx1, y_eave=ry_front, y_ridge=ry_mid,
        z_eave=rz_eave, z_ridge=rz_ridge, sag=0.22, slope_dir=-1,
        snow_thick=0.28, tile_ribs=28, seed=21
    )
    # Back grand curved slope
    _build_curved_roof_slope(
        bm_tile, bm_snow, bm_dark,
        x0=rx0, x1=rx1, y_eave=ry_back, y_ridge=ry_mid,
        z_eave=rz_eave, z_ridge=rz_ridge, sag=0.22, slope_dir=+1,
        snow_thick=0.26, tile_ribs=28, seed=22
    )

    # Traditional Gable Pediment Triangles (Shikkui white plaster + dark timber decorative beams!)
    for gx in (0.86, 4.66):
        v_fl = bm_plaster.verts.new((gx, 1.24, z2_top - 0.05))
        v_bl = bm_plaster.verts.new((gx, 4.62, z2_top - 0.05))
        v_tp = bm_plaster.verts.new((gx, ry_mid, rz_ridge - 0.16))
        if gx < 2.0:
            bm_plaster.faces.new((v_bl, v_fl, v_tp))
        else:
            bm_plaster.faces.new((v_fl, v_bl, v_tp))
        # Decorative gable king-post & collar beam
        _add_box(bm_dark, gx + (-0.06 if gx < 2.0 else 0.06), ry_mid, (z2_top + rz_ridge) * 0.5 - 0.15, 0.11, 0.14, 1.35)
        _add_box(bm_dark, gx + (-0.06 if gx < 2.0 else 0.06), ry_mid, z2_top + 0.55, 0.11, 2.25, 0.11)

    # Heavy Curved Gable Bargeboards (破风板) at left & right roof ends
    for gx in (rx0 + 0.04, rx1 - 0.04):
        for y_e in (ry_front, ry_back):
            prev = None
            for k in range(11):
                v = k / 10.0
                y = y_e + (ry_mid - y_e) * v
                z = rz_eave + (rz_ridge - rz_eave) * (v ** 1.18) - 0.22 * math.sin(v * math.pi) + 0.14 * (1.0 - v) ** 1.4 - 0.06
                p = Vector((gx, y, z))
                if prev is not None:
                    _add_cyl(bm_dark, prev, p, 0.075, 0.075, segs=6)
                prev = p

    # Ornate Stacked Kawara Main Ridge Beam (大栋) + Onigawara End Ornaments (鬼瓦) + Ridge Snow Cap!
    _add_box(bm_tile, (rx0 + rx1) / 2, ry_mid, rz_ridge + 0.08, (rx1 - rx0) + 0.12, 0.26, 0.24)
    _add_cyl(bm_tile, (rx0 - 0.08, ry_mid, rz_ridge + 0.22), (rx1 + 0.08, ry_mid, rz_ridge + 0.22), 0.11, 0.11, segs=10)
    # Dramatic Onigawara (鬼瓦) sculpted ridge end finials
    for ox in (rx0 - 0.06, rx1 + 0.06):
        _add_box(bm_tile, ox, ry_mid, rz_ridge + 0.24, 0.14, 0.34, 0.42)
        _add_cyl(bm_tile, (ox, ry_mid - 0.14, rz_ridge + 0.42), (ox, ry_mid + 0.14, rz_ridge + 0.42), 0.065, 0.065, segs=8)

    # Fluffy sculpted snow ridge pillow sitting neatly along the main roof ridge!
    bm_ridge_sn = bmesh.new()
    ret = bmesh.ops.create_icosphere(bm_ridge_sn, subdivisions=3, radius=1.0)
    for v in ret["verts"]:
        p = v.co
        wavy = 0.025 * math.sin(p.x * 14.0)
        v.co = Vector((
            (rx0 + rx1) / 2 + p.x * ((rx1 - rx0) * 0.48),
            ry_mid + p.y * 0.24,
            rz_ridge + 0.32 + p.z * 0.14 * (0.45 if p.z < 0 else 1.0) + wavy,
        ))
    link_obj(col, "Ryokan_Ridge_SnowCap", bm_ridge_sn, mat=mats["snow"], smooth=True)

    # Shimmering crystal icicles hanging from the grand 2F front eaves!
    _add_icicle_row(bm_ice, (rx0 + 0.15, ry_front, rz_eave - 0.04), (rx1 - 0.15, ry_front, rz_eave - 0.04),
                    count=26, seed=201, min_len=0.10, max_len=0.28)

    # =========================================================================
    # 6. FINALIZE GEOMETRY OBJECTS & ATTACH HERO SIGNAGE / NOREN / LANTERNS / TEA SET
    # =========================================================================
    link_obj(col, "Ryokan_Stone_Foundation", bm_stone, mat=mats["stepping_stone"], smooth=False)
    link_obj(col, "Ryokan_Timber_Structure", bm_dark, mat=mats["dark_wood"], smooth=False)
    link_obj(col, "Ryokan_Hinoki_Decks", bm_hinoki, mat=mats["hinoki_wood"], smooth=False)
    link_obj(col, "Ryokan_Plaster_Walls", bm_plaster, mat=mats["plaster"], smooth=False)
    link_obj(col, "Ryokan_Shoji_Glow1", bm_shoji1, mat=mats["shoji_glow"], smooth=False)
    link_obj(col, "Ryokan_Shoji_Glow2", bm_shoji2, mat=mats["shoji_warm2"], smooth=False)
    link_obj(col, "Ryokan_Tatami_Interior", bm_tatami, mat=mats["tatami"], smooth=False)
    link_obj(col, "Ryokan_Kawara_Roofs", bm_tile, mat=mats["kawara_tile"], smooth=True)
    link_obj(col, "Ryokan_Roof_SnowPillows", bm_snow, mat=mats["snow"], smooth=True)
    link_obj(col, "Ryokan_Eave_Icicles", bm_ice, mat=mats["icicle"], smooth=True)

    _build_textured_signboard(col, mats)
    _build_pillar_plaque(col, mats)
    _build_noren_curtain(col, mats)

    # 3 Warm Glowing Washi Paper Hanging Lanterns under the 1F eaves (calligraphy facing outward!)
    lantern_locs = [
        ("Lantern_Front_Left",  (0.32, -0.44, 2.24), 2.72, 0.0),
        ("Lantern_Front_Right", (4.86, -0.44, 2.24), 2.72, 0.0),
        ("Lantern_Pool_Side",   (-0.46, 2.20, 2.26), 2.72, -math.pi / 2.0),
    ]
    for lname, lloc, top_z, lyaw in lantern_locs:
        _build_hanging_lantern(col, mats, lname, lloc, top_z, yaw=lyaw)

    _build_veranda_tea_set(col, mats)

    return {
        "lantern_locs": [loc for _, loc, _, _ in lantern_locs],
    }
