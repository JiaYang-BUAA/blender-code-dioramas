"""Hero #3: Cantilevered Wooden Airship Mooring Dock, Brass Boarding Gantry & Moored
Cream-and-Burgundy Striped Canvas Steampunk Mini-Airship ('黄铜飞艇') with Mahogany
Gondola, Glowing Portholes, Twin Brass Spinning Propellers & Taut Mooring Ropes.
Pure bmesh + bpy.data.meshes.new + bpy.data.objects.new (Blender 5.2 LTS).
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix


def _make_obj(name: str, bm: bmesh.types.BMesh, mat, col, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def _add_tube(bm: bmesh.types.BMesh, pts, radius: float, segs: int = 8, cap: bool = True):
    if len(pts) < 2:
        return
    rings = []
    prev_n1 = None
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if prev_n1 is None:
            up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
            n1 = tang.cross(up).normalized()
        else:
            n1 = prev_n1 - tang * prev_n1.dot(tang)
            if n1.length < 1e-5:
                up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
                n1 = tang.cross(up)
            n1.normalize()
        prev_n1 = n1
        n2 = tang.cross(n1).normalized()
        ring = []
        for j in range(segs):
            a = (j / segs) * 2.0 * math.pi
            ring.append(bm.verts.new(p + (n1 * math.cos(a) + n2 * math.sin(a)) * radius))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


def _add_catenary(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, sag: float, radius: float, steps: int = 14, segs: int = 8):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        p = p0.lerp(p1, t)
        p.z -= sag * 4.0 * t * (1.0 - t)
        pts.append(p)
    _add_tube(bm, pts, radius, segs=segs, cap=True)


def build_airship_and_dock(mats, col):
    """Build the cantilevered timber pier + gantry + props + moored striped canvas mini-airship."""
    z_deck = 0.40

    bm_cedar = bmesh.new()
    bm_mahog = bmesh.new()
    bm_brass = bmesh.new()
    bm_iron = bmesh.new()
    bm_rope = bmesh.new()
    bm_leather = bmesh.new()
    bm_glow = bmesh.new()
    bm_glass = bmesh.new()
    bm_c_cream = bmesh.new()
    bm_c_burg = bmesh.new()

    # =========================================================================
    # A. CANTILEVERED TIMBER AIRSHIP MOORING DOCK PIER
    # =========================================================================
    # Pier juts outward to front-left (angle = -146 deg) from main promenade deck
    pier_ang = math.radians(-146.0)
    pier_dir = Vector((math.cos(pier_ang), math.sin(pier_ang), 0.0))  # (-0.829, -0.559, 0)
    pier_side = Vector((-pier_dir.y, pier_dir.x, 0.0))                # (+0.559, -0.829, 0)
    pier_rot = Matrix.Rotation(pier_ang, 4, "Z")
    # Pier root sits slightly overlapping promenade deck at r = 3.85m, extending 2.65m out to r = 6.50m
    pier_origin = pier_dir * 3.85 + Vector((0, 0, z_deck))
    pier_len = 2.65
    pier_w = 1.92

    def pier_pt(along: float, across: float, dz: float = 0.0) -> Vector:
        return pier_origin + pier_dir * along + pier_side * across + Vector((0, 0, dz))

    # 1. Longitudinal Heavy Timber Support Stringers underneath pier
    for s_across in (-0.84, 0.0, 0.84):
        bmesh.ops.create_cube(
            bm_cedar, size=1.0,
            matrix=Matrix.Translation(pier_pt(pier_len * 0.5, s_across, -0.10)) @ pier_rot
            @ Matrix.Scale(pier_len + 0.15, 4, (1, 0, 0)) @ Matrix.Scale(0.14, 4, (0, 1, 0)) @ Matrix.Scale(0.14, 4, (0, 0, 1))
        )

    # Diagonal Heavy Timber Cantilever Knee-Braces anchoring pier underside into floating rock cliff!
    for s_across in (-0.78, 0.78):
        p_outer = pier_pt(pier_len - 0.35, s_across, -0.14)
        p_rock = pier_pt(0.15, s_across * 0.85, -1.25)
        vec = p_outer - p_rock
        rot_b = Vector((1, 0, 0)).rotation_difference(vec.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cube(
            bm_cedar, size=1.0,
            matrix=Matrix.Translation(0.5 * (p_outer + p_rock)) @ rot_b
            @ Matrix.Scale(vec.length, 4, (1, 0, 0)) @ Matrix.Scale(0.15, 4, (0, 1, 0)) @ Matrix.Scale(0.16, 4, (0, 0, 1))
        )
        # Riveted brass gusset plates at outer joint
        bmesh.ops.create_cube(
            bm_brass, size=1.0,
            matrix=Matrix.Translation(p_outer + Vector((0, 0, 0.02))) @ pier_rot
            @ Matrix.Scale(0.26, 4, (1, 0, 0)) @ Matrix.Scale(0.20, 4, (0, 1, 0)) @ Matrix.Scale(0.20, 4, (0, 0, 1))
        )

    # 2. Individual Beveled Cedar Deck Planks laid across the pier
    n_planks = 12
    plank_step = pier_len / n_planks
    for i in range(n_planks):
        ax = (i + 0.5) * plank_step
        dz_var = 0.003 * math.sin(i * 1.7)
        bmesh.ops.create_cube(
            bm_cedar, size=1.0,
            matrix=Matrix.Translation(pier_pt(ax, 0.0, -0.02 + dz_var)) @ pier_rot
            @ Matrix.Scale(plank_step - 0.016, 4, (1, 0, 0)) @ Matrix.Scale(pier_w, 4, (0, 1, 0)) @ Matrix.Scale(0.06, 4, (0, 0, 1))
        )

    # Raised Timber & Brass Edge Curb Beams along left & right sides + outer pier nose
    for s_across in (-pier_w * 0.5 + 0.06, pier_w * 0.5 - 0.06):
        bmesh.ops.create_cube(
            bm_mahog, size=1.0,
            matrix=Matrix.Translation(pier_pt(pier_len * 0.5, s_across, 0.055)) @ pier_rot
            @ Matrix.Scale(pier_len, 4, (1, 0, 0)) @ Matrix.Scale(0.10, 4, (0, 1, 0)) @ Matrix.Scale(0.08, 4, (0, 0, 1))
        )

    # 3. Heavy Cast-Iron Mooring Bollards with Coiled Hemp Rope Loops!
    bollard_locs = [
        pier_pt(pier_len - 0.24, +0.76, 0.02),  # Outer-left (front-left) bollard -> stern rope!
        pier_pt(pier_len - 0.24, -0.76, 0.02),  # Outer-right (front-bottom) bollard -> bow rope!
        pier_pt(1.10, +0.76, 0.02),             # Mid-left bollard -> gondola rope!
        pier_pt(1.15, -0.76, 0.02),             # Mid-right bollard -> dockside prop coil!
    ]
    for bpos in bollard_locs:
        # Base flange
        bmesh.ops.create_cone(
            bm_iron, cap_ends=True, segments=12, radius1=0.14, radius2=0.11, depth=0.07,
            matrix=Matrix.Translation(bpos + Vector((0, 0, 0.035)))
        )
        # Bollard stem + mushroom cap + crosshorn pin
        bmesh.ops.create_cone(
            bm_iron, cap_ends=True, segments=12, radius1=0.072, radius2=0.062, depth=0.28,
            matrix=Matrix.Translation(bpos + Vector((0, 0, 0.19)))
        )
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=12, radius1=0.105, radius2=0.085, depth=0.07,
            matrix=Matrix.Translation(bpos + Vector((0, 0, 0.34)))
        )
        # 3 coiled wraps of braided hemp rope around each bollard!
        for k in range(3):
            z_coil = bpos.z + 0.09 + k * 0.048
            c_pts = [Vector((bpos.x + 0.095 * math.cos((j / 14) * 2 * math.pi), bpos.y + 0.095 * math.sin((j / 14) * 2 * math.pi), z_coil)) for j in range(15)]
            _add_tube(bm_rope, c_pts, 0.022, segs=6, cap=False)

    # 4. Brass Boarding Gantry Tower, Hanging Ship Lantern, Pennant & Angled Brass Boarding Ladder!
    # Positioned cleanly on inner-back edge of pier (height 2.22m -> Z=2.62, ZERO collision with gondola at Z=3.18!)
    g_p0 = pier_pt(0.32, -0.78, 0.0)
    g_p1 = pier_pt(1.22, -0.78, 0.0)
    g_h = 2.22
    for gp in (g_p0, g_p1):
        bmesh.ops.create_cone(
            bm_iron, cap_ends=True, segments=10, radius1=0.09, radius2=0.055, depth=0.30,
            matrix=Matrix.Translation(gp + Vector((0, 0, 0.15)))
        )
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=10, radius1=0.042, radius2=0.035, depth=g_h,
            matrix=Matrix.Translation(gp + Vector((0, 0, g_h * 0.5)))
        )
        bmesh.ops.create_icosphere(
            bm_brass, subdivisions=2, radius=0.066,
            matrix=Matrix.Translation(gp + Vector((0, 0, g_h + 0.05)))
        )
    # Arched brass top crossbar + cantilever lantern arm extending out over pier center
    _add_tube(bm_brass, [g_p0 + Vector((0, 0, g_h - 0.10)), g_p1 + Vector((0, 0, g_h - 0.10))], 0.034, segs=8, cap=True)
    lan_arm_root = g_p0 + Vector((0, 0, g_h - 0.18))
    lan_arm_tip = lan_arm_root + pier_side * 0.58 + Vector((0, 0, 0.08))
    _add_tube(bm_brass, [lan_arm_root, lan_arm_tip], 0.024, segs=8, cap=True)
    # Hanging Brass Ship Lantern glowing warmly over pier deck (completely clear of propellers!)
    lan_c = lan_arm_tip + Vector((0, 0, -0.34))
    _add_tube(bm_iron, [lan_arm_tip, lan_c + Vector((0, 0, 0.22))], 0.012, segs=6, cap=True)
    bmesh.ops.create_cone(bm_brass, cap_ends=True, segments=8, radius1=0.15, radius2=0.04, depth=0.14, matrix=Matrix.Translation(lan_c + Vector((0, 0, 0.16))))
    bmesh.ops.create_cone(bm_glow, cap_ends=True, segments=8, radius1=0.095, radius2=0.115, depth=0.22, matrix=Matrix.Translation(lan_c))
    bmesh.ops.create_cone(bm_brass, cap_ends=True, segments=8, radius1=0.06, radius2=0.115, depth=0.10, matrix=Matrix.Translation(lan_c + Vector((0, 0, -0.14))))

    # Hanging Burgundy & Gold Dock Pennant Banner ('云端号 · 07 / AETHER AIRSHIP DOCK') clearly visible!
    pen_center = 0.5 * (g_p0 + g_p1) + Vector((0, 0, g_h - 0.42))
    pen_right = (g_p0 - g_p1).normalized()
    pen_up = Vector((0, 0, 1))
    bm_pen = bmesh.new()
    uv_pen = bm_pen.loops.layers.uv.new("UVMap")
    pw, ph = 0.84, 0.42
    p_verts = [
        bm_pen.verts.new(pen_center - pen_right * (pw * 0.5) - pen_up * (ph * 0.5)),
        bm_pen.verts.new(pen_center + pen_right * (pw * 0.5) - pen_up * (ph * 0.5)),
        bm_pen.verts.new(pen_center + pen_right * (pw * 0.5) + pen_up * (ph * 0.5)),
        bm_pen.verts.new(pen_center - pen_right * (pw * 0.5) + pen_up * (ph * 0.5)),
    ]
    fp = bm_pen.faces.new(p_verts)
    for loop, uv in zip(fp.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_pen].uv = uv
    _make_obj("Dock_AirshipPennant", bm_pen, mats["airship_pennant"], col, smooth=False)

    # Angled Brass Boarding Ladder climbing cleanly from pier up to airship gondola keel rail!
    lad_bot = pier_pt(1.62, -0.22, 0.02)
    lad_top = Vector((-4.65, -3.12, 2.94))
    lad_dir = (lad_top - lad_bot).normalized()
    lad_side = lad_dir.cross(Vector((0, 0, 1))).normalized()
    for sgn in (-1, 1):
        _add_tube(bm_brass, [lad_bot + lad_side * (sgn * 0.21), lad_top + lad_side * (sgn * 0.21)], 0.022, segs=8, cap=True)
    n_rungs = 10
    for r_i in range(1, n_rungs):
        t = r_i / n_rungs
        rp = lad_bot.lerp(lad_top, t)
        _add_tube(bm_brass, [rp - lad_side * 0.21, rp + lad_side * 0.21], 0.015, segs=6, cap=True)

    # 5. Dockside Storytelling Props: Banded Wooden Cargo Crates & Brass-Hooped Supply Barrels!
    crate_specs = [
        (pier_pt(0.55, 0.48, 0.24), 0.48, 0.48, 0.48, 0.22),
        (pier_pt(0.98, 0.58, 0.19), 0.38, 0.38, 0.38, -0.35),
        (pier_pt(0.62, 0.50, 0.64), 0.32, 0.32, 0.32, 0.68),
    ]
    for cpos, cw, cd, ch, cyaw in crate_specs:
        cm = Matrix.Translation(cpos) @ Matrix.Rotation(pier_ang + cyaw, 4, "Z")
        bmesh.ops.create_cube(
            bm_cedar, size=1.0,
            matrix=cm @ Matrix.Scale(cw, 4, (1, 0, 0)) @ Matrix.Scale(cd, 4, (0, 1, 0)) @ Matrix.Scale(ch, 4, (0, 0, 1))
        )
        for sz in (-ch * 0.46, ch * 0.46):
            bmesh.ops.create_cube(
                bm_brass, size=1.0,
                matrix=cm @ Matrix.Translation((0, 0, sz))
                @ Matrix.Scale(cw + 0.025, 4, (1, 0, 0)) @ Matrix.Scale(cd + 0.025, 4, (0, 1, 0)) @ Matrix.Scale(0.045, 4, (0, 0, 1))
            )

    for bp in [pier_pt(0.28, -0.25, 0.26), pier_pt(0.08, 0.22, 0.26)]:
        bmesh.ops.create_cone(
            bm_mahog, cap_ends=True, segments=14, radius1=0.18, radius2=0.18, depth=0.52,
            matrix=Matrix.Translation(bp)
        )
        for hz in (-0.16, 0.0, 0.16):
            bmesh.ops.create_cone(
                bm_brass, cap_ends=True, segments=14, radius1=0.192, radius2=0.192, depth=0.032,
                matrix=Matrix.Translation(bp + Vector((0, 0, hz)))
            )

    # =========================================================================
    # B. CHARMING STYLIZED STEAMPUNK MINI-AIRSHIP ('黄铜飞艇')
    # =========================================================================
    # Positioned cleanly forward-left over the outer pier tip — ZERO gantry collision, proud silhouette!
    ship_c = Vector((-4.72, -3.12, 4.68))
    ship_yaw = math.radians(-14.0)  # Shows proud brass nose + full striped NO.07 flank + 4 glowing portholes!
    ship_pitch = math.radians(4.5)
    ship_m = Matrix.Translation(ship_c) @ Matrix.Rotation(ship_yaw, 4, "Z") @ Matrix.Rotation(-ship_pitch, 4, "Y")

    # Local frame of airship:
    # +X = NOSE, -X = TAIL, +Z = UP, -Y = STARBOARD (facing hero & close2 cameras!)
    env_len = 3.84
    env_half = env_len * 0.5
    env_rmax = 0.96

    def hull_radius(u_norm: float) -> float:
        """Classic tear-drop Zeppelin / dirigible profile for u in [0 (tail)..1 (nose)]."""
        # Smooth asymmetric blimp curve (fuller near nose u~0.60, sleeker taper to tail u=0)
        if u_norm <= 0.001 or u_norm >= 0.999:
            return 0.02
        s = math.sin(u_norm * math.pi)
        bulge = 0.88 + 0.24 * math.sin(u_norm * math.pi * 0.72)
        return env_rmax * (s ** 0.72) * bulge

    # 1. Ribbed Cream-and-Burgundy Striped Canvas Envelope (with crisp UV mapping!)
    bm_env = bmesh.new()
    uv_env = bm_env.loops.layers.uv.new("UVMap")
    n_u = 34
    n_v = 32  # Matches 16 alternating cream/burgundy gores cleanly (2 quads per gore -> rib ridge on seams!)
    env_rings = []
    for iu in range(n_u + 1):
        u_f = iu / n_u  # 0 = tail (-env_half), 1 = nose (+env_half)
        lx = -env_half + u_f * env_len
        r_base = hull_radius(u_f)
        ring = []
        for iv in range(n_v + 1):
            v_f = iv / n_v
            # Angle theta around X axis: start at bottom (-Z) or top (+Z) so v=0.25 sits on starboard (-Y)!
            # Let theta = v_f * 2*pi:
            # At v_f = 0.0: (0, 0, +r) TOP
            # At v_f = 0.25: (0, -r, 0) STARBOARD (-Y, facing camera!)
            # At v_f = 0.50: (0, 0, -r) BOTTOM
            # At v_f = 0.75: (0, +r, 0) PORT (+Y)
            theta = v_f * 2.0 * math.pi
            # Subtle inflated gore pillow puff between the 16 longitudinal seams!
            rib_puff = 1.0 + 0.022 * abs(math.sin(v_f * 16.0 * math.pi)) * math.sin(u_f * math.pi)
            r_eff = r_base * rib_puff
            ly = -r_eff * math.sin(theta)
            lz = r_eff * math.cos(theta)
            ring.append(bm_env.verts.new(ship_m @ Vector((lx, ly, lz))))
        env_rings.append(ring)

    for iu in range(n_u):
        u0 = iu / n_u
        u1 = (iu + 1) / n_u
        for iv in range(n_v):
            v0 = iv / n_v
            v1 = (iv + 1) / n_v
            # On camera-facing starboard (-Y), tail (-X) is on the LEFT and nose (+X) is on the RIGHT!
            # So mapping texture U directly to u_f (0 at tail -> 1 at nose) makes 'NO. 07 / 云端飞艇' read LEFT-TO-RIGHT!
            # And in PIL y=0 is top -> Blender V=1 is top -> set V = 1.0 - v_f so text is right-side up!
            f = bm_env.faces.new((
                env_rings[iu][iv],
                env_rings[iu + 1][iv],
                env_rings[iu + 1][iv + 1],
                env_rings[iu][iv + 1],
            ))
            uvs = [(u0, 1.0 - v0), (u1, 1.0 - v0), (u1, 1.0 - v1), (u0, 1.0 - v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_env].uv = uv

    _make_obj("Airship_StripedEnvelope", bm_env, mats["airship_stripes"], col, smooth=True)

    # 2. Polished Brass Nose Cone Finial, Tail Cap & Longitudinal Spine Trim
    # Nose cone at +X
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=24, radius1=0.32, radius2=0.05, depth=0.34,
        matrix=ship_m @ Matrix.Translation((env_half + 0.04, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    )
    # Delicate brass nose mooring spire & cleat ring!
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=12, radius1=0.045, radius2=0.010, depth=0.38,
        matrix=ship_m @ Matrix.Translation((env_half + 0.34, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    )
    nose_cleat = ship_m @ Vector((env_half + 0.24, 0.0, -0.05))
    bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.055, matrix=Matrix.Translation(nose_cleat))

    # Tail brass cap at -X
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=20, radius1=0.04, radius2=0.28, depth=0.30,
        matrix=ship_m @ Matrix.Translation((-env_half - 0.02, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    )

    # 3. 4 Saddle-Leather & Brass Harness Belly-Bands framing the NO. 07 emblem cleanly (zero overlap!)
    strap_us = [0.22, 0.37, 0.65, 0.80]
    rigging_top_pts = []
    for su in strap_us:
        lx = -env_half + su * env_len
        r_s = hull_radius(su) + 0.032
        # Leather harness belt
        bmesh.ops.create_cone(
            bm_leather, cap_ends=False, segments=32, radius1=r_s, radius2=r_s, depth=0.095,
            matrix=ship_m @ Matrix.Translation((lx, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        )
        # Brass buckle trim rings bordering the leather belt
        for dx_b in (-0.052, 0.052):
            bmesh.ops.create_cone(
                bm_brass, cap_ends=False, segments=32, radius1=r_s + 0.008, radius2=r_s + 0.008, depth=0.018,
                matrix=ship_m @ Matrix.Translation((lx + dx_b, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
            )
        # Side brass harness buckles & suspension D-rings on port & starboard lower flanks
        for sgn in (-1, 1):
            ang_d = math.radians(52)  # Below equator
            by = sgn * r_s * math.cos(ang_d)
            bz = -r_s * math.sin(ang_d)
            dpos = ship_m @ Vector((lx, by, bz))
            bmesh.ops.create_icosphere(bm_brass, subdivisions=2, radius=0.052, matrix=Matrix.Translation(dpos))
            rigging_top_pts.append((su, sgn, dpos))

    # 4. 4 Brass-Framed Doped-Canvas Tail Stabilizer Fins (Top, Bottom, Port, Starboard)
    fin_specs = [
        (0.0, bm_c_burg),          # Top dorsal fin (burgundy)
        (math.pi, bm_c_burg),      # Bottom ventral fin (burgundy)
        (math.pi / 2, bm_c_cream), # Port horizontal fin (cream)
        (-math.pi / 2, bm_c_cream),# Starboard horizontal fin (cream)
    ]
    for f_ang, f_bm in fin_specs:
        fm = ship_m @ Matrix.Rotation(f_ang, 4, "X")
        # Local X along ship length, local +Z radial outward along fin!
        fp = [
            Vector((-env_half + 0.14, 0.0, 0.18)),
            Vector((-env_half + 0.92, 0.0, 0.56)),
            Vector((-env_half + 0.42, 0.0, 1.18)),
            Vector((-env_half - 0.10, 0.0, 1.06)),
            Vector((-env_half - 0.14, 0.0, 0.24)),
        ]
        # Give fin clean thickness
        f_front = [f_bm.verts.new(fm @ (p + Vector((0, 0.016, 0)))) for p in fp]
        f_back = [f_bm.verts.new(fm @ (p - Vector((0, 0.016, 0)))) for p in fp]
        f_bm.faces.new(f_front)
        f_bm.faces.new(list(reversed(f_back)))
        for idx in range(len(fp)):
            jn = (idx + 1) % len(fp)
            f_bm.faces.new((f_back[idx], f_back[jn], f_front[jn], f_front[idx]))
        # Brass tubular perimeter frame along outer fin edges
        frame_world = [fm @ p for p in [fp[1], fp[2], fp[3], fp[4]]]
        _add_tube(bm_brass, frame_world, 0.022, segs=8, cap=True)

    # 5. Suspended Mahogany & Brass Gondola Cabin (directly beneath envelope!)
    gond_z_off = -1.48  # Local Z offset below envelope centerline (world Z ~ 2.98!)
    gond_m = ship_m @ Matrix.Translation((0.05, 0.0, gond_z_off))
    g_len = 1.92
    g_w = 0.66
    g_h = 0.58

    # Sculpted boat-shaped mahogany gondola hull (tapering cleanly at bow & stern!)
    g_stations = [
        (-0.96, 0.10, -0.24, 0.18),
        (-0.68, 0.28, -0.28, 0.26),
        (-0.22, 0.34, -0.29, 0.28),
        (+0.32, 0.34, -0.29, 0.28),
        (+0.72, 0.26, -0.27, 0.25),
        (+0.98, 0.08, -0.20, 0.18),
    ]
    hull_rings = []
    for gx, hw, zb, zt in g_stations:
        prof = [
            Vector((gx, 0.0, zb - 0.03)),
            Vector((gx, hw * 0.72, zb + 0.04)),
            Vector((gx, hw, 0.0)),
            Vector((gx, hw * 0.94, zt)),
            Vector((gx, 0.0, zt + 0.05)),
            Vector((gx, -hw * 0.94, zt)),
            Vector((gx, -hw, 0.0)),
            Vector((gx, -hw * 0.72, zb + 0.04)),
        ]
        hull_rings.append([bm_mahog.verts.new(gond_m @ p) for p in prof])
    for i in range(len(hull_rings) - 1):
        for j in range(8):
            jn = (j + 1) % 8
            bm_mahog.faces.new((hull_rings[i][j], hull_rings[i + 1][j], hull_rings[i + 1][jn], hull_rings[i][jn]))
    bm_mahog.faces.new(list(reversed(hull_rings[0])))
    bm_mahog.faces.new(hull_rings[-1])

    # Gleaming Brass Keel Spine & Brass Rub-Rail along Gondola Hull!
    keel_pts = [gond_m @ Vector((gx, 0.0, zb - 0.05)) for gx, _, zb, _ in g_stations]
    _add_tube(bm_brass, keel_pts, 0.036, segs=8, cap=True)
    for sgn in (-1, 1):
        rail_pts = [gond_m @ Vector((gx, sgn * (hw + 0.018), zt - 0.02)) for gx, hw, _, zt in g_stations]
        _add_tube(bm_brass, rail_pts, 0.026, segs=8, cap=True)

    # Raised Brass-Framed Cabin Roof & Bow Pilot Windscreen + Glowing Warm Amber Portholes!
    bmesh.ops.create_cube(
        bm_brass, size=1.0,
        matrix=gond_m @ Matrix.Translation((0.02, 0.0, 0.34))
        @ Matrix.Scale(1.12, 4, (1, 0, 0)) @ Matrix.Scale(0.56, 4, (0, 1, 0)) @ Matrix.Scale(0.06, 4, (0, 0, 1))
    )
    # Glowing Bow Pilot Windscreen Window
    bmesh.ops.create_cone(
        bm_glow, cap_ends=True, segments=12, radius1=0.22, radius2=0.18, depth=0.18,
        matrix=gond_m @ Matrix.Translation((0.62, 0.0, 0.16))
    )
    # 4 Brass-Rimmed Glowing Amber Portholes clearly unobstructed forward of the stern propellers!
    for sgn in (-1, 1):
        for px in (-0.16, 0.08, 0.32, 0.56):
            ph_pos = gond_m @ Vector((px, sgn * 0.34, 0.06))
            ph_rot = gond_m.to_3x3().to_4x4() @ Matrix.Rotation(math.pi / 2, 4, "X")
            bmesh.ops.create_cone(
                bm_brass, cap_ends=True, segments=14, radius1=0.095, radius2=0.095, depth=0.045,
                matrix=Matrix.Translation(ph_pos) @ ph_rot
            )
            bmesh.ops.create_cone(
                bm_glow, cap_ends=True, segments=14, radius1=0.070, radius2=0.070, depth=0.056,
                matrix=Matrix.Translation(ph_pos) @ ph_rot
            )

    # Brass Gondola Stern Rudder & Mini Brass Exhaust Stack
    bmesh.ops.create_cube(
        bm_brass, size=1.0,
        matrix=gond_m @ Matrix.Translation((-1.08, 0.0, 0.0))
        @ Matrix.Scale(0.28, 4, (1, 0, 0)) @ Matrix.Scale(0.025, 4, (0, 1, 0)) @ Matrix.Scale(0.36, 4, (0, 0, 1))
    )
    bmesh.ops.create_cone(
        bm_brass, cap_ends=True, segments=10, radius1=0.042, radius2=0.032, depth=0.38,
        matrix=gond_m @ Matrix.Translation((-0.62, 0.0, 0.42)) @ Matrix.Rotation(math.radians(-18), 4, "Y")
    )

    # 6. TWIN OUTRIGGER BRASS SPINNING SIDE PROPELLERS mounted cleanly on stern quarter (Port & Starboard!)
    for sgn in (-1, 1):
        p_root = gond_m @ Vector((-0.52, sgn * 0.28, 0.02))
        p_pod = gond_m @ Vector((-0.54, sgn * 0.72, 0.08))
        p_brace = gond_m @ Vector((-0.24, sgn * 0.31, 0.14))
        _add_tube(bm_brass, [p_root, p_pod], 0.034, segs=8, cap=True)
        _add_tube(bm_iron, [p_brace, p_pod], 0.022, segs=8, cap=True)

        # Riveted Brass Propeller Nacelle Pod + Spinner Nose Cone
        pod_m = Matrix.Translation(p_pod) @ ship_m.to_3x3().to_4x4()
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=14, radius1=0.105, radius2=0.085, depth=0.38,
            matrix=pod_m @ Matrix.Rotation(math.pi / 2, 4, "Y")
        )
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, segments=14, radius1=0.085, radius2=0.015, depth=0.14,
            matrix=pod_m @ Matrix.Translation((0.24, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        )
        # 4 Pitched Mahogany & Brass Propeller Blades!
        for ib in range(4):
            ba = (ib / 4.0) * 2 * math.pi + 0.35
            bl_m = (
                pod_m
                @ Matrix.Translation((-0.20, 0.0, 0.0))
                @ Matrix.Rotation(ba, 4, "X")
                @ Matrix.Translation((0.0, 0.0, 0.24))
                @ Matrix.Rotation(math.radians(24), 4, "Z")
                @ Matrix.Scale(0.024, 4, (1, 0, 0))
                @ Matrix.Scale(0.095, 4, (0, 1, 0))
                @ Matrix.Scale(0.42, 4, (0, 0, 1))
            )
            bmesh.ops.create_cube(bm_brass, size=1.0, matrix=bl_m)

    # 7. Crisp Diagonal Rigging Suspension Cables linking Leather Harness Rings -> Gondola Rail!
    for su, sgn, top_pt in rigging_top_pts:
        # Map strap su in [0.26..0.74] cleanly to gondola x in [-0.62..+0.62]
        gx = (su - 0.50) * 2.55
        bot_pt = gond_m @ Vector((gx, sgn * 0.31, 0.26))
        _add_tube(bm_rope, [top_pt, bot_pt], 0.013, segs=6, cap=True)
        # Diagonal cross-brace cable for classic Victorian dirigible rigging silhouette!
        gx2 = max(-0.68, min(0.68, gx + (0.28 if su < 0.5 else -0.28)))
        bot_pt2 = gond_m @ Vector((gx2, sgn * 0.31, 0.26))
        _add_tube(bm_rope, [top_pt, bot_pt2], 0.009, segs=6, cap=True)

    # 8. Taut Braided Hemp Mooring Ropes tying Airship cleanly to Cantilevered Pier Bollards (no slicing across portholes!)
    gond_bow_cleat = gond_m @ Vector((0.92, -0.05, -0.20))
    gond_stern_cleat = gond_m @ Vector((-0.82, -0.14, -0.20))
    # Nose mooring line -> Mid-right forward pier bollard (frames bow cleanly to right of gondola!)
    _add_catenary(bm_rope, nose_cleat, bollard_locs[3] + Vector((0, 0, 0.22)), sag=0.18, radius=0.020)
    # Gondola bow cleat -> Outer-front-right pier bollard (bollard_locs[1])
    _add_catenary(bm_rope, gond_bow_cleat, bollard_locs[1] + Vector((0, 0, 0.22)), sag=0.14, radius=0.019)
    # Gondola stern cleat -> Outer-front-left pier bollard (bollard_locs[0])
    _add_catenary(bm_rope, gond_stern_cleat, bollard_locs[0] + Vector((0, 0, 0.22)), sag=0.16, radius=0.019)

    _make_obj("Dock_CedarTimber", bm_cedar, mats["cedar"], col, smooth=False)
    _make_obj("Airship_MahoganyGondola", bm_mahog, mats["mahogany"], col, smooth=False)
    _make_obj("Airship_BrassHardware", bm_brass, mats["brass"], col, smooth=True)
    _make_obj("Airship_IronHardware", bm_iron, mats["iron"], col, smooth=True)
    _make_obj("Airship_MooringAndRiggingRopes", bm_rope, mats["rope"], col, smooth=True)
    _make_obj("Airship_LeatherHarness", bm_leather, mats["leather"], col, smooth=True)
    _make_obj("Airship_WarmPortholeGlow", bm_glow, mats["porthole_glow"], col, smooth=True)
    _make_obj("Airship_GlassTrim", bm_glass, mats["glass"], col, smooth=True)
    _make_obj("Airship_TailFinsCream", bm_c_cream, mats["canvas_cream"], col, smooth=False)
    _make_obj("Airship_TailFinsBurgundy", bm_c_burg, mats["canvas_burgundy"], col, smooth=False)
