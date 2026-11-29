"""Tier 1 (Z = -5.20 .. -0.20): Stratified cutaway bedrock, utility conduits, culvert,
steel X-bracing, Underground Metro Station ("山城地铁 · 2号线"), Subway_Train_Body,
and diagonal Subterranean Escalator Shaft with Escalator_Steps.
"""

import math
import bmesh
from mathutils import Vector, Matrix
from materials import (
    add_box,
    add_box_bounds,
    add_cylinder,
    add_uv_quad,
    add_sign_panel,
    finalize_mesh,
)


def _add_ibeam(bm, p0, p1, width=0.14, depth=0.18, thick=0.026, mat_idx=0):
    """Build a realistic structural steel I-beam / H-beam between p0 and p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-4:
        return
    z_axis = dv.normalized()
    up_ref = Vector((0, 1, 0)) if abs(z_axis.y) < 0.9 else Vector((1, 0, 0))
    x_axis = up_ref.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot = Matrix((x_axis, y_axis, z_axis)).transposed().to_4x4()
    mid = 0.5 * (v0 + v1)

    parts = [
        # Web
        ((0.0, 0.0, 0.0), (thick, depth - 2 * thick, length)),
        # Top & bottom flanges
        ((0.0, (depth - thick) * 0.5, 0.0), (width, thick, length)),
        ((0.0, -(depth - thick) * 0.5, 0.0), (width, thick, length)),
    ]
    for offset, dims in parts:
        world_pos = mid + (rot.to_3x3() @ Vector(offset))
        mat = Matrix.Translation(world_pos) @ rot @ Matrix.Diagonal((*dims, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        vset = set(ret["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mat_idx


def _add_flanged_pipe(bm, points, radius, mat_pipe, mat_flange, flange_step=1.15):
    """Build a continuous industrial pipe along polyline points with elbow joints & bolted flanges."""
    for i in range(len(points) - 1):
        p0 = Vector(points[i])
        p1 = Vector(points[i + 1])
        add_cylinder(bm, p0, p1, radius, segments=16, mat_idx=mat_pipe)
        dv = p1 - p0
        length = dv.length
        direction = dv.normalized()
        n_flanges = max(1, int(length / flange_step))
        for k in range(1, n_flanges + 1):
            t = k / (n_flanges + 1)
            c = p0 + dv * t
            add_cylinder(bm, c - direction * 0.025, c + direction * 0.025, radius * 1.32, segments=16, mat_idx=mat_flange)
        # Joint collar at corner
        if i > 0:
            add_cylinder(bm, p0 - direction * 0.04, p0 + direction * 0.04, radius * 1.28, segments=14, mat_idx=mat_flange)


def _add_bedrock_and_structure(mats):
    """Build the stratified subterranean bedrock slice, concrete walls, culvert, pipes, and steel X-bracing."""
    mat_list = [
        mats["bedrock_dark"],      # 0
        mats["bedrock_slate"],     # 1
        mats["bedrock_sandstone"], # 2
        mats["cutaway_concrete"],  # 3
        mats["steel_ibeam"],       # 4
        mats["pipe_crimson"],      # 5
        mats["pipe_teal"],         # 6
        mats["pipe_amber"],        # 7
        mats["dark_metal"],        # 8
        mats["culvert_water"],     # 9
        mats["moss_green"],        # 10
        mats["brushed_steel"],     # 11
    ]
    bm = bmesh.new()

    # --- 1. Bottom Stratified Bedrock Foundation (Z = -5.20 .. -4.16) with carved front-right culvert ---
    # Culvert channel cavity: X in [1.35, 2.85], Y in [-3.56, -1.50], Z in [-5.00, -4.24]
    # Invert floor slab under everything
    add_box_bounds(bm, -3.56, 3.56, -3.56, 3.56, -5.20, -5.00, mat_idx=0, bevel=0.015)

    # Layer 1 (dark bedrock): Z = -5.00 .. -4.72
    add_box_bounds(bm, -3.55, 1.35, -3.54, 3.54, -5.00, -4.72, mat_idx=0, bevel=0.012)
    add_box_bounds(bm, 2.85, 3.55, -3.54, 3.54, -5.00, -4.72, mat_idx=0, bevel=0.012)
    add_box_bounds(bm, 1.35, 2.85, -1.50, 3.54, -5.00, -4.72, mat_idx=0, bevel=0.012)

    # Layer 2 (slate shale): Z = -4.72 .. -4.44
    add_box_bounds(bm, -3.52, 1.35, -3.52, 3.52, -4.72, -4.44, mat_idx=1, bevel=0.010)
    add_box_bounds(bm, 2.85, 3.52, -3.52, 3.52, -4.72, -4.44, mat_idx=1, bevel=0.010)
    add_box_bounds(bm, 1.35, 2.85, -1.50, 3.52, -4.72, -4.44, mat_idx=1, bevel=0.010)

    # Layer 3 (sandstone/concrete transition): Z = -4.44 .. -4.16
    add_box_bounds(bm, -3.50, 1.35, -3.50, 3.50, -4.44, -4.16, mat_idx=2, bevel=0.008)
    add_box_bounds(bm, 2.85, 3.50, -3.50, 3.50, -4.44, -4.16, mat_idx=2, bevel=0.008)
    add_box_bounds(bm, 1.35, 2.85, -1.50, 3.50, -4.44, -4.16, mat_idx=2, bevel=0.008)
    # Culvert concrete arch roof slab over cavity
    add_box_bounds(bm, 1.28, 2.92, -3.50, -1.45, -4.28, -4.12, mat_idx=3, bevel=0.012)

    # Culvert dark architectural interior walls, water ribbon & rusted-iron trash-rack grate
    add_box_bounds(bm, 1.35, 1.46, -3.50, -1.50, -5.00, -4.26, mat_idx=3)
    add_box_bounds(bm, 2.74, 2.85, -3.50, -1.50, -5.00, -4.26, mat_idx=3)
    # Vault haunches inside culvert
    add_box(bm, (1.56, -2.50, -4.34), (0.28, 1.98, 0.16), mat_idx=3, rot_euler=(0, 0.55, 0))
    add_box(bm, (2.64, -2.50, -4.34), (0.28, 1.98, 0.16), mat_idx=3, rot_euler=(0, -0.55, 0))
    # Dark glistening trickle water surface inside culvert
    add_box_bounds(bm, 1.46, 2.74, -3.52, -1.52, -5.00, -4.91, mat_idx=9)
    # Iron trash-rack bar screen at culvert mouth
    for i in range(8):
        bx = 1.54 + i * (1.12 / 7.0)
        add_cylinder(bm, (bx, -3.40, -4.96), (bx, -3.40, -4.28), 0.016, segments=8, mat_idx=8)
    add_box_bounds(bm, 1.46, 2.74, -3.42, -3.37, -4.64, -4.60, mat_idx=8)
    # Organic damp moss tufts clinging near culvert mouth (multi-sphere irregular clusters)
    for mx, my, mz in [(1.40, -3.50, -4.86), (2.82, -3.50, -4.82), (1.38, -3.51, -4.34)]:
        for ox, oy, oz, rr in [(0, 0, 0, 0.075), (0.04, -0.02, 0.05, 0.055), (-0.04, -0.01, -0.04, 0.06)]:
            ret_m = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rr, matrix=Matrix.Translation((mx + ox, my + oy, mz + oz)))
            vsm = set(ret_m["verts"])
            for f in bm.faces:
                if all(v in vsm for v in f.verts):
                    f.material_index = 10
                    f.smooth = True

    # --- 2. Rear & Side Subterranean Geological Strata Wall (Y in [1.30, 3.50], Z = -4.16 .. -0.20) ---
    strata_z = [
        (-4.16, -3.35, 0, 3.50),
        (-3.35, -2.55, 1, 3.53),
        (-2.55, -1.75, 2, 3.48),
        (-1.75, -0.95, 1, 3.52),
        (-0.95, -0.20, 0, 3.50),
    ]
    for z0, z1, m_id, half_xy in strata_z:
        add_box_bounds(bm, -half_xy, half_xy, 1.32, half_xy, z0, z1, mat_idx=m_id, bevel=0.018)
    # Sculpted fractured geological rock strata outcrops protruding slightly on -X and +X cutaway faces!
    rock_ledges = [
        (-3.55, 1.95, -3.72, (0.12, 0.95, 0.34), 0),
        (-3.56, 2.75, -2.92, (0.14, 1.05, 0.38), 1),
        (-3.54, 2.15, -2.12, (0.12, 0.88, 0.32), 2),
        (-3.56, 2.85, -1.32, (0.14, 1.02, 0.36), 1),
        (3.55, 0.20, -3.58, (0.12, 1.10, 0.32), 0),
        (3.56, 1.85, -2.85, (0.14, 1.25, 0.36), 1),
        (3.54, 2.55, -2.18, (0.12, 1.00, 0.30), 2),
        (3.56, 0.65, -0.72, (0.13, 1.35, 0.34), 0),
        (3.55, 2.35, -0.58, (0.14, 1.15, 0.38), 1),
    ]
    for rx, ry, rz, rsz, rm in rock_ledges:
        add_box(bm, (rx, ry, rz), rsz, mat_idx=rm, rot_euler=(0.03, 0.0, 0.0), bevel=0.035, bevel_segs=2)

    # Right cutaway concrete diaphragm retaining wall behind escalator & along +X face
    add_box_bounds(bm, 3.28, 3.50, -1.75, 1.38, -4.16, -1.40, mat_idx=3, bevel=0.012)
    # Back concrete retaining wall behind escalator shaft (Y in [-1.75, 1.35], X in [1.22, 3.32])
    add_box_bounds(bm, 1.22, 3.32, -1.72, 1.35, -4.16, -1.40, mat_idx=3, bevel=0.010)

    # --- 3. Structural Transfer Deck Above Metro Station (X in [-3.50, 0.96], Z = -1.48 .. -0.20) ---
    # Bottom concrete transfer beam
    add_box_bounds(bm, -3.50, 0.96, -3.50, 1.38, -1.48, -1.14, mat_idx=3, bevel=0.012)
    # Mid dark bedrock/earth fill stratum (exposed cleanly on front cutaway)
    add_box_bounds(bm, -3.52, 0.96, -3.48, 1.38, -1.14, -0.52, mat_idx=1, bevel=0.014)
    # Upper concrete street sub-slab
    add_box_bounds(bm, -3.50, 0.96, -3.50, 1.38, -0.52, -0.26, mat_idx=3, bevel=0.010)

    # Concrete backing behind Flight 1 stairs (keep Y in [-1.75, -0.85] clear for Flight 1 steps X=1.35..2.90!)
    add_box_bounds(bm, 0.96, 3.48, -0.85, 1.38, -1.42, -0.26, mat_idx=3, bevel=0.010)
    add_box_bounds(bm, 0.96, 1.35, -1.75, -0.85, -1.42, -0.26, mat_idx=3, bevel=0.010)
    # Clean flush architectural concrete reveal capping the right edge of the metro ceiling (no awkward protruding ramp!)
    add_box_bounds(bm, 0.92, 1.06, -3.48, -1.74, -1.48, -0.26, mat_idx=3, bevel=0.010)

    # --- 4. Exposed Steel Cross-Bracing I-Beams (Subterranean Cutaway Engineering!) ---
    # Vertical steel H-beam columns along the front cutaway structural bay (underneath the escalator!)
    # Escalator underside runs roughly from (X=0.95, Z=-4.05) up to (X=3.35, Z=-1.65)
    # Build exposed concrete foundation frame + steel I-beam cross-bracing in the triangle below it!
    add_box_bounds(bm, 0.96, 3.46, -2.85, -1.72, -4.16, -3.98, mat_idx=3)
    # Right cutaway vertical column (X=3.40, Y=-2.90, Z=-4.16..-1.55)
    _add_ibeam(bm, (3.38, -2.92, -4.14), (3.38, -2.92, -1.52), width=0.16, depth=0.18, mat_idx=4)
    # Mid vertical column under escalator (X=2.25, Y=-2.92, Z=-4.14..-2.75)
    _add_ibeam(bm, (2.25, -2.92, -4.14), (2.25, -2.92, -2.72), width=0.14, depth=0.16, mat_idx=4)
    # Horizontal strut at Z = -3.96 and Z = -2.85
    _add_ibeam(bm, (1.10, -2.92, -4.04), (3.44, -2.92, -4.04), width=0.14, depth=0.14, mat_idx=4)
    _add_ibeam(bm, (2.22, -2.92, -2.86), (3.42, -2.92, -2.86), width=0.12, depth=0.14, mat_idx=4)
    # Diagonal X-bracing struts inside the lower-right structural bay!
    _add_ibeam(bm, (2.28, -2.92, -4.00), (3.34, -2.92, -2.90), width=0.10, depth=0.11, mat_idx=4)
    _add_ibeam(bm, (2.28, -2.92, -2.90), (3.34, -2.92, -4.00), width=0.10, depth=0.11, mat_idx=4)
    # Secondary diagonal brace in the upper triangle (Z = -2.86 .. -1.60)
    _add_ibeam(bm, (2.30, -2.88, -2.82), (3.34, -2.88, -1.70), width=0.10, depth=0.11, mat_idx=4)
    # Diagonal I-beam stringer supporting the underside of the escalator
    _add_ibeam(bm, (0.98, -2.94, -4.08), (3.38, -2.94, -1.68), width=0.14, depth=0.18, mat_idx=4)
    _add_ibeam(bm, (0.98, -1.78, -4.08), (3.38, -1.78, -1.68), width=0.14, depth=0.18, mat_idx=4)

    # Exposed horizontal front transfer steel I-beam girder along the Metro ceiling cutaway edge
    _add_ibeam(bm, (-3.48, -3.48, -1.32), (0.96, -3.48, -1.32), width=0.14, depth=0.22, mat_idx=4)
    # Left cutaway vertical steel retention soldier-piles (-X face, rear of tunnel)
    for py in (1.55, 2.45, 3.30):
        _add_ibeam(bm, (-3.51, py, -4.95), (-3.51, py, -0.30), width=0.14, depth=0.16, mat_idx=4)
    # Left X-brace between piles
    _add_ibeam(bm, (-3.52, 1.58, -4.05), (-3.52, 3.26, -2.10), width=0.10, depth=0.10, mat_idx=4)
    _add_ibeam(bm, (-3.52, 1.58, -2.10), (-3.52, 3.26, -4.05), width=0.10, depth=0.10, mat_idx=4)

    # Right cutaway (+X face) vertical soldier piles & dramatic steel X-bracing (visible in alt!)
    for py in (-2.90, -1.10, 0.70, 2.45, 3.35):
        z_top = -1.45 if py < -1.2 else -0.30
        _add_ibeam(bm, (3.51, py, -4.95), (3.51, py, z_top), width=0.14, depth=0.16, mat_idx=4)
    # Right-face X-bracing bays
    _add_ibeam(bm, (3.52, -1.05, -4.00), (3.52, 0.65, -1.95), width=0.10, depth=0.10, mat_idx=4)
    _add_ibeam(bm, (3.52, -1.05, -1.95), (3.52, 0.65, -4.00), width=0.10, depth=0.10, mat_idx=4)
    _add_ibeam(bm, (3.52, 0.75, -4.00), (3.52, 2.40, -1.95), width=0.10, depth=0.10, mat_idx=4)
    _add_ibeam(bm, (3.52, 0.75, -1.95), (3.52, 2.40, -4.00), width=0.10, depth=0.10, mat_idx=4)
    # Horizontal waler beam on +X face
    _add_ibeam(bm, (3.52, -2.95, -4.04), (3.52, 3.40, -4.04), width=0.12, depth=0.15, mat_idx=4)
    _add_ibeam(bm, (3.52, -1.15, -1.92), (3.52, 3.40, -1.92), width=0.12, depth=0.15, mat_idx=4)

    # --- 5. Color-Coded Underground Utility Conduits (Crimson Fire, Teal Water, Amber Power) ---
    # Front cutaway utility gallery (wrapping smoothly around left -X face!)
    _add_flanged_pipe(
        bm,
        [(-3.55, 3.20, -4.92), (-3.55, -3.55, -4.92), (1.22, -3.55, -4.92)],
        radius=0.088,
        mat_pipe=5,  # Crimson fire pipe
        mat_flange=8,
    )
    _add_flanged_pipe(
        bm,
        [(-3.55, 3.20, -4.62), (-3.55, -3.55, -4.62), (1.22, -3.55, -4.62)],
        radius=0.102,
        mat_pipe=6,  # Teal water main
        mat_flange=11,
    )
    _add_flanged_pipe(
        bm,
        [(-3.55, 3.20, -4.32), (-3.55, -3.55, -4.32), (1.22, -3.55, -4.32)],
        radius=0.078,
        mat_pipe=7,  # Amber power trunk
        mat_flange=8,
    )

    # Red fire-main shutoff handwheel valve prominently visible on front cutaway!
    vx, vy, vz = -0.35, -3.65, -4.92
    add_cylinder(bm, (vx, -3.55, vz), (vx, vy - 0.06, vz), 0.032, segments=12, mat_idx=8)
    # Valve wheel ring (approximated with 8 segments)
    n_sp = 10
    r_wh = 0.115
    for k in range(n_sp):
        a0 = 2 * math.pi * k / n_sp
        a1 = 2 * math.pi * (k + 1) / n_sp
        p_a = (vx + r_wh * math.cos(a0), vy - 0.06, vz + r_wh * math.sin(a0))
        p_b = (vx + r_wh * math.cos(a1), vy - 0.06, vz + r_wh * math.sin(a1))
        add_cylinder(bm, p_a, p_b, 0.018, segments=8, mat_idx=5)
    add_cylinder(bm, (vx - r_wh, vy - 0.06, vz), (vx + r_wh, vy - 0.06, vz), 0.014, segments=8, mat_idx=5)
    add_cylinder(bm, (vx, vy - 0.06, vz - r_wh), (vx, vy - 0.06, vz + r_wh), 0.014, segments=8, mat_idx=5)

    # Pipe bracket saddles along front wall
    for bx in (-2.80, -1.60, -0.85, 0.35, 1.05):
        add_box_bounds(bm, bx - 0.03, bx + 0.03, -3.64, -3.48, -5.02, -4.22, mat_idx=8)

    # Right cutaway (+X face) utility conduits (both lower gallery + upper pressurized corridor)
    _add_flanged_pipe(bm, [(3.56, -3.20, -4.92), (3.56, 3.30, -4.92)], 0.088, 5, 8)
    _add_flanged_pipe(bm, [(3.56, -3.20, -4.62), (3.56, 3.30, -4.62)], 0.102, 6, 11)
    _add_flanged_pipe(bm, [(3.56, -3.20, -4.32), (3.56, 3.30, -4.32)], 0.078, 7, 8)
    # Upper conduit bundle on +X face (Z = -1.65 .. -1.15, Y in [-0.95, 3.30])
    _add_flanged_pipe(bm, [(3.56, -0.95, -1.62), (3.56, 3.30, -1.62)], 0.070, 5, 8)
    _add_flanged_pipe(bm, [(3.56, -0.95, -1.36), (3.56, 3.30, -1.36)], 0.080, 6, 11)
    _add_flanged_pipe(bm, [(3.56, -0.95, -1.12), (3.56, 3.30, -1.12)], 0.065, 7, 8)

    # Small utility conduit run tucked inside under-escalator bay (connecting front right)
    _add_flanged_pipe(bm, [(1.60, -2.55, -3.72), (3.25, -2.55, -3.72)], 0.068, 5, 8)
    _add_flanged_pipe(bm, [(1.85, -2.55, -3.44), (3.25, -2.55, -3.44)], 0.076, 6, 11)
    _add_flanged_pipe(bm, [(2.12, -2.55, -3.18), (3.25, -2.55, -3.18)], 0.062, 7, 8)

    # Drainage weep pipes sticking subtly out of the transfer wall above metro ceiling
    for wx in (-2.90, -1.65, -0.45, 0.55):
        add_cylinder(bm, (wx, -3.48, -0.98), (wx, -3.57, -1.00), 0.042, segments=10, mat_idx=8)

    return finalize_mesh(bm, "Subterranean_Bedrock_And_Utilities", mat_list, "Tier1_Subterranean")


def _add_metro_station(mats):
    """Build the illuminated Underground Metro Station: terrazzo platform, safety strip,
    coffer ceiling with fluorescent strips, hanging PIL signs, PSD glass doors, and bored tunnel.
    """
    mat_list = [
        mats["terrazzo"],              # 0
        mats["safety_yellow"],         # 1
        mats["metro_wall_tile"],       # 2
        mats["metro_ceiling"],         # 3
        mats["brushed_steel"],         # 4
        mats["dark_metal"],            # 5
        mats["metro_emerald"],         # 6
        mats["glass_psd"],             # 7
        mats["emit_fluor"],            # 8
        mats["emit_green_led"],        # 9
        mats["tunnel_wall"],           # 10
        mats["ballast"],               # 11
        mats["wood_warm"],             # 12
        mats["sign_metro_header"],     # 13
        mats["sign_metro_wayfinding"], # 14
        mats["sign_metro_map"],        # 15
        mats["cutaway_concrete"],      # 16
        mats["emit_escalator_led"],    # 17
        mats["black_rubber"],          # 18
    ]
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # --- 1. Polished Terrazzo Platform Floor (X in [-3.46, 1.32], Y in [-3.48, -1.06], Z = -4.16..-3.90) ---
    add_box_bounds(bm, -3.46, 1.32, -3.48, -1.06, -4.16, -3.90, mat_idx=0, bevel=0.008)
    # Platform edge granite coping right in front of PSD
    add_box_bounds(bm, -3.44, 0.96, -1.16, -1.05, -3.905, -3.892, mat_idx=5)
    # Bright yellow tactile safety strip along Y = -1.36..-1.18
    add_box_bounds(bm, -3.38, 0.94, -1.36, -1.18, -3.902, -3.890, mat_idx=1)
    # Raised tactile indicator ribs along the yellow strip
    for i in range(44):
        tx = -3.32 + i * 0.098
        add_box_bounds(bm, tx, tx + 0.055, -1.33, -1.21, -3.891, -3.884, mat_idx=1)

    # --- 2. Recessed Coffer Ceiling & Cool-White Fluorescent Strip Lights (Z = -1.70..-1.48) ---
    add_box_bounds(bm, -3.46, 0.98, -3.46, -1.06, -1.56, -1.48, mat_idx=3)
    # Recessed coffer ribs along X
    for ry in (-3.38, -2.65, -1.92, -1.14):
        add_box_bounds(bm, -3.44, 0.96, ry - 0.08, ry + 0.08, -1.68, -1.55, mat_idx=3)
    # Cross baffle louvers along Y
    for rx in (-3.20, -2.35, -1.50, -0.65, 0.20, 0.92):
        add_box_bounds(bm, rx - 0.04, rx + 0.04, -3.40, -1.12, -1.66, -1.55, mat_idx=3)
    # Crisp glowing cool-white fluorescent strip lights recessed inside the 3 coffers!
    for ly in (-3.02, -2.28, -1.53):
        add_box_bounds(bm, -3.30, 0.84, ly - 0.065, ly + 0.065, -1.61, -1.565, mat_idx=8)
        # Sleek brushed aluminum housing rails flanking the LED strip
        add_box_bounds(bm, -3.32, 0.86, ly - 0.09, ly - 0.065, -1.62, -1.56, mat_idx=4)
        add_box_bounds(bm, -3.32, 0.86, ly + 0.065, ly + 0.09, -1.62, -1.56, mat_idx=4)

    # --- 3. Platform Columns, Bench, Bin & Route Map Lightbox ---
    # Place right column cleanly at outer corner (0.94, -3.32) so hanging EXIT sign & arrow stay 100% unobstructed!
    for cx, cy, cw in [(-3.18, -2.72, 0.13), (0.94, -3.30, 0.10)]:
        # Granite plinth base
        add_box_bounds(bm, cx - cw - 0.02, cx + cw + 0.02, cy - cw - 0.02, cy + cw + 0.02, -3.90, -3.64, mat_idx=5, bevel=0.01)
        # Brushed steel shaft
        add_box_bounds(bm, cx - cw, cx + cw, cy - cw, cy + cw, -3.64, -1.64, mat_idx=4, bevel=0.012)
        # Signature Line-2 emerald band
        add_box_bounds(bm, cx - cw - 0.008, cx + cw + 0.008, cy - cw - 0.008, cy + cw + 0.008, -2.68, -2.42, mat_idx=6)

    # Modern passenger bench (X = -2.05 .. -0.95, Y = -2.95)
    add_box_bounds(bm, -2.10, -1.00, -3.12, -2.74, -3.44, -3.38, mat_idx=12, bevel=0.012)
    add_box_bounds(bm, -2.08, -1.02, -2.80, -2.74, -3.38, -3.04, mat_idx=4, bevel=0.008)
    for lx in (-1.96, -1.14):
        add_box_bounds(bm, lx - 0.035, lx + 0.035, -3.08, -2.78, -3.90, -3.44, mat_idx=5)
    # Sleek metro trash/recycling bin near left column
    add_box_bounds(bm, -2.86, -2.58, -3.14, -2.88, -3.90, -3.26, mat_idx=4, bevel=0.012)
    add_box_bounds(bm, -2.84, -2.60, -3.12, -2.90, -3.26, -3.22, mat_idx=6)

    # Illuminated platform tile back/right concourse wall beside escalator start (X = 0.94..1.26, Y = -1.72..-1.05)
    add_box_bounds(bm, 0.94, 1.26, -1.72, -1.05, -3.90, -1.48, mat_idx=2, bevel=0.008)
    # Line-2 Route Map Lightbox mounted cleanly on the tiled pier facing -Y (visible in hero & close1!)
    add_sign_panel(bm, uv_layer, (0.48, -1.12, -2.55), width=0.84, height=0.22, thickness=0.04, facing="-Y", mat_frame=5, mat_face=15)

    # --- 4. Hanging Illuminated PIL Wayfinding Signs (100% unobstructed, facing -Y directly at camera!) ---
    # Sign A: Main Station Header ("山城地铁 · 2号线")
    sh_cx, sh_cy, sh_cz = -1.94, -2.56, -1.94
    sh_w, sh_h = 1.92, 0.40
    add_sign_panel(bm, uv_layer, (sh_cx, sh_cy, sh_cz), sh_w, sh_h, 0.075, "-Y", mat_frame=5, mat_face=13, double_sided=True)
    for rx in (sh_cx - 0.74, sh_cx + 0.74):
        add_cylinder(bm, (rx, sh_cy, sh_cz + sh_h * 0.5), (rx, sh_cy, -1.55), 0.015, segments=8, mat_idx=4)

    # Sign B: Directional Hanging Sign ("← 2号线 · 往江北 | 出口 EXIT ↗") pointing cleanly toward the escalator!
    sw_cx, sw_cy, sw_cz = -0.14, -2.56, -1.94
    sw_w, sw_h = 1.44, 0.32
    add_sign_panel(bm, uv_layer, (sw_cx, sw_cy, sw_cz), sw_w, sw_h, 0.07, "-Y", mat_frame=5, mat_face=14, double_sided=True)
    for rx in (sw_cx - 0.52, sw_cx + 0.52):
        add_cylinder(bm, (rx, sw_cy, sw_cz + sw_h * 0.5), (rx, sw_cy, -1.55), 0.014, segments=8, mat_idx=4)

    # --- 5. Brushed-Steel Glass Platform Screen Doors (屏蔽门, Y = -1.08, X in [-3.36, 0.92]) ---
    psd_y = -1.08
    # Continuous overhead mechanical lintel header housing (Z = -2.02 .. -1.66)
    add_box_bounds(bm, -3.38, 0.94, psd_y - 0.08, psd_y + 0.08, -2.02, -1.66, mat_idx=4, bevel=0.008)
    # Illuminated Line-2 route map strips inlaid into the PSD header lintel!
    add_sign_panel(bm, uv_layer, (-2.38, psd_y - 0.065, -1.84), 1.44, 0.24, 0.03, "-Y", mat_frame=5, mat_face=15)
    add_sign_panel(bm, uv_layer, (-0.18, psd_y - 0.065, -1.84), 1.44, 0.24, 0.03, "-Y", mat_frame=5, mat_face=15)
    # Glowing emerald LED door-open indicator bars above the open center doorway!
    add_box_bounds(bm, -1.50, -0.70, psd_y - 0.088, psd_y - 0.072, -2.00, -1.96, mat_idx=9)
    # Brushed-steel bottom threshold track
    add_box_bounds(bm, -3.38, 0.94, psd_y - 0.05, psd_y + 0.05, -3.90, -3.84, mat_idx=4)

    # Modular PSD bays across X = [-3.36 .. +0.92]:
    # Bay 1 (closed fixed): [-3.36, -2.42]
    # Bay 2 (closed sliding): [-2.42, -1.62]
    # Bay 3 (CENTER OPEN DOORWAY!): [-1.62, -0.58] — leaves slid cleanly open so train cabin shines straight out!
    # Bay 4 (closed sliding): [-0.58, +0.20]
    # Bay 5 (closed fixed): [+0.20, +0.92]
    mullion_xs = [-3.36, -2.42, -1.62, -0.58, 0.20, 0.92]
    for mx in mullion_xs:
        add_box_bounds(bm, mx - 0.04, mx + 0.04, psd_y - 0.045, psd_y + 0.045, -3.86, -2.00, mat_idx=4, bevel=0.006)

    closed_bays = [(-3.32, -2.46), (-2.38, -1.66), (-0.54, 0.16), (0.24, 0.88)]
    for bx0, bx1 in closed_bays:
        # Bottom brushed kickplate
        add_box_bounds(bm, bx0, bx1, psd_y - 0.032, psd_y + 0.032, -3.85, -3.66, mat_idx=4)
        # Mid slim horizontal steel bar + yellow safety stripe
        add_box_bounds(bm, bx0, bx1, psd_y - 0.025, psd_y + 0.025, -2.92, -2.86, mat_idx=1)
        # Crystal-clear tempered architectural glass sheet
        add_box_bounds(bm, bx0, bx1, psd_y - 0.010, psd_y + 0.010, -3.66, -2.02, mat_idx=7)

    # Slid-open sliding door edges peeking neatly at the sides of the open center bay (-1.62 .. -0.58)
    for ox0, ox1 in [(-1.60, -1.46), (-0.74, -0.60)]:
        add_box_bounds(bm, ox0, ox1, psd_y - 0.068, psd_y - 0.036, -3.85, -2.02, mat_idx=4)
        add_box_bounds(bm, ox0 + 0.02, ox1 - 0.02, psd_y - 0.062, psd_y - 0.042, -3.64, -2.06, mat_idx=7)

    # --- 6. Subway Track Bed, Steel Rails & Bored Concrete Tunnel Portal (Y in [-1.05, 1.32]) ---
    # Dark gravel ballast trough
    add_box_bounds(bm, -3.56, 1.34, -1.04, 1.24, -4.16, -4.06, mat_idx=11)
    # Concrete sleepers along X
    for i in range(15):
        sx = -3.48 + i * 0.34
        add_box_bounds(bm, sx - 0.07, sx + 0.07, -0.78, 0.82, -4.08, -4.01, mat_idx=16)
    # Twin gleaming steel rails running cleanly out the left portal (-3.72 .. +1.28)
    for ry in (-0.48, 0.52):
        add_box_bounds(bm, -3.72, 1.28, ry - 0.035, ry + 0.035, -4.01, -3.94, mat_idx=4)
        add_box_bounds(bm, -3.72, 1.28, ry - 0.055, ry + 0.055, -4.02, -3.995, mat_idx=5)

    # Tunnel back wall & segmented lining ribs (Y = 1.14 .. 1.34)
    add_box_bounds(bm, -3.50, 1.34, 1.16, 1.34, -4.16, -1.48, mat_idx=10)
    # Curved/ribbed tunnel concrete arch ribs inside the tunnel
    for rx in (-3.20, -2.45, -1.70, -0.95, -0.20, 0.55, 1.22):
        add_box_bounds(bm, rx - 0.07, rx + 0.07, 1.08, 1.20, -4.12, -1.52, mat_idx=16)
        add_box_bounds(bm, rx - 0.07, rx + 0.07, -1.04, 1.18, -1.62, -1.48, mat_idx=16)
    # Tunnel back wall high-voltage power cables & yellow clearance band
    for cz in (-3.40, -3.15, -2.90):
        add_cylinder(bm, (-3.48, 1.12, cz), (1.28, 1.12, cz), 0.028, segments=8, mat_idx=5)
    add_box_bounds(bm, -3.48, 1.28, 1.13, 1.17, -2.62, -2.52, mat_idx=1)

    # Dramatic Sculptural Ribbed Circular/Horseshoe Concrete Tunnel Portal Ring on Left Cutaway Face (X = -3.50)!
    # Centered at (Y = +0.02, Z = -2.95), clearing the train cleanly (inner half-width ~1.06, top ~ -1.72)
    n_arc = 20
    cy_p, cz_p = 0.02, -3.02
    r_in, r_out = 1.16, 1.38
    for i in range(n_arc):
        a0 = -0.18 * math.pi + (1.36 * math.pi) * (i / n_arc)
        a1 = -0.18 * math.pi + (1.36 * math.pi) * ((i + 1) / n_arc)
        am = 0.5 * (a0 + a1)
        seg_len = r_out * abs(a1 - a0) * 1.12
        py = cy_p + 0.5 * (r_in + r_out) * math.cos(am)
        pz = cz_p + 0.5 * (r_in + r_out) * math.sin(am)
        if pz < -4.08 or pz > -1.35 or py < -1.16 or py > 1.32:
            continue
        add_box(bm, (-3.50, py, pz), (0.24, r_out - r_in, seg_len), mat_idx=16, rot_euler=(am, 0.0, 0.0), bevel=0.01)
    # Left portal concrete collar piers grounding the tunnel ring cleanly to the track slab
    add_box_bounds(bm, -3.60, -3.40, -1.16, -0.96, -4.16, -2.95, mat_idx=16, bevel=0.01)
    add_box_bounds(bm, -3.60, -3.40, 1.00, 1.32, -4.16, -2.95, mat_idx=16, bevel=0.01)

    # --- 7. Diagonal Steel-and-Glass Escalator Frame, Truss, Glass Balustrades & Handrails ---
    # Escalator rises 45° from (X0=0.92, Z0=-3.90) up to (X1=3.32, Z1=-1.50), spanning Y in [-2.88, -1.80]
    p_bot = Vector((0.96, -2.34, -3.90))
    p_top = Vector((3.30, -2.34, -1.56))
    dv = p_top - p_bot
    esc_len = dv.length
    mid = 0.5 * (p_bot + p_top)
    angle_y = -math.atan2(dv.z, dv.x)  # ~ -45 deg in XZ plane!
    w_esc = 1.06

    # Solid underside brushed-steel escalator truss box
    add_box(bm, (mid.x + 0.14, mid.y, mid.z - 0.14), (esc_len + 0.16, w_esc + 0.12, 0.34), mat_idx=5, rot_euler=(0.0, angle_y, 0.0), bevel=0.01)
    # Bottom & top brushed stainless landing comb-plates
    add_box_bounds(bm, 0.55, 1.05, -2.92, -1.76, -3.90, -3.86, mat_idx=4)
    add_box_bounds(bm, 3.16, 3.46, -2.92, -1.76, -1.56, -1.44, mat_idx=4)
    # Yellow comb-plate safety lines at top & bottom landings
    add_box_bounds(bm, 0.90, 1.00, -2.86, -1.82, -3.865, -3.852, mat_idx=1)
    add_box_bounds(bm, 3.18, 3.28, -2.86, -1.82, -1.445, -1.432, mat_idx=1)

    # Left (-Y front) and Right (+Y back) escalator side skirts, glowing cyan LED strips, glass balustrades & rubber handrails!
    for side_y in (-2.88, -1.80):
        # Brushed steel inner/outer skirt housing
        add_box(bm, (mid.x, side_y, mid.z + 0.08), (esc_len + 0.12, 0.08, 0.24), mat_idx=4, rot_euler=(0.0, angle_y, 0.0))
        # Glowing cyan-white recessed LED skirt strip lighting every step!
        inner_y = side_y + (0.045 if side_y < mid.y else -0.045)
        add_box(bm, (mid.x, inner_y, mid.z + 0.17), (esc_len + 0.02, 0.024, 0.036), mat_idx=17, rot_euler=(0.0, angle_y, 0.0))
        # Tempered glass balustrade panel
        add_box(bm, (mid.x - 0.24, side_y, mid.z + 0.44), (esc_len + 0.06, 0.024, 0.62), mat_idx=7, rot_euler=(0.0, angle_y, 0.0))
        # Continuous sleek black rubber moving handrail capping the glass!
        add_box(bm, (mid.x - 0.48, side_y, mid.z + 0.68), (esc_len + 0.18, 0.072, 0.068), mat_idx=18, rot_euler=(0.0, angle_y, 0.0), bevel=0.018)
        # Bottom & top curved newel end-caps
        add_box_bounds(bm, 0.56, 0.94, side_y - 0.042, side_y + 0.042, -3.88, -3.14, mat_idx=4, bevel=0.012)
        add_box_bounds(bm, 0.54, 0.98, side_y - 0.046, side_y + 0.046, -3.16, -3.09, mat_idx=18, bevel=0.015)
        add_box_bounds(bm, 3.22, 3.46, side_y - 0.042, side_y + 0.042, -1.52, -0.78, mat_idx=4, bevel=0.012)
        add_box_bounds(bm, 3.18, 3.48, side_y - 0.046, side_y + 0.046, -0.80, -0.73, mat_idx=18, bevel=0.015)

    return finalize_mesh(bm, "Underground_Metro_Station", mat_list, "Tier1_Subterranean")


def _add_escalator_steps(mats):
    """Build animation-ready separate named object: Escalator_Steps."""
    mat_list = [
        mats["escalator_step"], # 0
        mats["safety_yellow"],  # 1
        mats["dark_metal"],     # 2
    ]
    bm = bmesh.new()

    n_steps = 17
    x0, z0 = 1.00, -3.86
    x1, z1 = 3.20, -1.56
    dx = (x1 - x0) / n_steps
    dz = (z1 - z0) / n_steps

    for i in range(n_steps):
        sx = x0 + (i + 0.5) * dx
        sz = z0 + (i + 0.5) * dz
        # Metallic grooved step tread + riser
        add_box(bm, (sx, -2.34, sz - dz * 0.25), (dx * 1.15, 0.96, dz * 0.95), mat_idx=0, bevel=0.004)
        # Bright yellow safety comb-edge along front & side borders of each step
        add_box(bm, (sx - dx * 0.45, -2.34, sz + dz * 0.20), (0.025, 0.94, 0.018), mat_idx=1)
        add_box(bm, (sx, -2.80, sz + dz * 0.20), (dx * 1.08, 0.024, 0.018), mat_idx=1)
        add_box(bm, (sx, -1.88, sz + dz * 0.20), (dx * 1.08, 0.024, 0.018), mat_idx=1)

    return finalize_mesh(bm, "Escalator_Steps", mat_list, "Tier1_Subterranean", origin=(2.10, -2.34, -2.71))


def _add_subway_train(mats):
    """Build animation-ready separate named object: Subway_Train_Body.
    Sleek silver-and-amber modern metro train visible behind the PSD glass & emerging
    out of the left circular cutaway tunnel portal with glowing headlights & warm interior.
    """
    mat_list = [
        mats["subway_silver"],    # 0
        mats["subway_amber"],     # 1
        mats["dark_metal"],       # 2
        mats["glass_train"],      # 3
        mats["emit_headlight"],   # 4
        mats["emit_taillight"],   # 5
        mats["emit_train_cabin"], # 6
        mats["train_seat_teal"],  # 7
        mats["brushed_steel"],    # 8
        mats["sign_train_dest"],  # 9
        mats["train_cabin_wall"], # 10
    ]
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Train sits cleanly on rails (rail top Z = -3.94), centered at Y = +0.02, width = 1.56 (Y in [-0.76, +0.80])
    # Length: X in [-3.92, +1.18] (nose protrudes 0.42m out of the X = -3.50 tunnel portal!)
    x_nose = -3.92
    x_body0 = -3.42
    x_end = 1.16
    y0, y1 = -0.76, 0.80
    ym = 0.02
    z_floor = -3.72
    z_sill = -2.96
    z_win_top = -2.26
    z_roof = -2.02

    # --- 1. Underframe Bogies, Wheelsets & Dark Equipment Skirts ---
    add_box_bounds(bm, x_body0, x_end, y0 + 0.08, y1 - 0.08, -3.92, z_floor, mat_idx=2, bevel=0.01)
    for bx in (-2.90, -1.75, -0.35, 0.72):
        # Twin wheel axles resting cleanly on rails Z = -3.94
        add_cylinder(bm, (bx, -0.58, -3.82), (bx, 0.62, -3.82), 0.05, segments=10, mat_idx=2)
        for wy in (-0.48, 0.52):
            add_cylinder(bm, (bx, wy - 0.04, -3.81), (bx, wy + 0.04, -3.81), 0.135, segments=16, mat_idx=8)

    # --- 2. Hollow Cabin Interior (Warmly Lit, Tactile Seats & Poles Clearly Visible Through Windows!) ---
    # Cabin floor
    add_box_bounds(bm, x_body0, x_end, y0 + 0.04, y1 - 0.04, z_floor, z_floor + 0.06, mat_idx=2)
    # Matte warm-cream inner cabin liner wall (+Y inside) with subtle recessed dark window mullions so depth reads!
    add_box_bounds(bm, x_body0, x_end, y1 - 0.12, y1 - 0.02, z_floor + 0.06, z_roof - 0.06, mat_idx=10)
    for bx_w in (-2.95, -2.10, -1.25, -0.40, 0.45):
        add_box_bounds(bm, bx_w - 0.28, bx_w + 0.28, y1 - 0.14, y1 - 0.11, z_sill + 0.08, z_win_top - 0.06, mat_idx=2)
    # Warm glowing overhead ceiling light strips running the whole interior length (no blown-out white wall!)
    add_box_bounds(bm, x_body0 + 0.15, x_end - 0.10, ym - 0.30, ym + 0.30, z_roof - 0.15, z_roof - 0.10, mat_idx=6)

    # Interior longitudinal contoured teal passenger seats + dark armrests along back wall
    add_box_bounds(bm, x_body0 + 0.18, x_end - 0.12, y1 - 0.46, y1 - 0.14, z_floor + 0.06, z_floor + 0.38, mat_idx=7, bevel=0.02)
    add_box_bounds(bm, x_body0 + 0.18, x_end - 0.12, y1 - 0.24, y1 - 0.13, z_floor + 0.38, z_floor + 0.72, mat_idx=7, bevel=0.02)
    for arm_x in (-2.80, -2.00, -1.20, -0.40, 0.40):
        add_box_bounds(bm, arm_x - 0.02, arm_x + 0.02, y1 - 0.46, y1 - 0.14, z_floor + 0.34, z_floor + 0.56, mat_idx=8)
    # Vertical brushed-steel passenger grab poles + overhead hand-strap rail & hanging loops!
    for gx in (-2.95, -2.15, -1.35, -0.82, -0.10, 0.65):
        add_cylinder(bm, (gx, ym - 0.06, z_floor + 0.06), (gx, ym - 0.06, z_roof - 0.14), 0.020, segments=8, mat_idx=8)
    add_cylinder(bm, (x_body0 + 0.20, ym - 0.26, z_roof - 0.28), (x_end - 0.12, ym - 0.26, z_roof - 0.28), 0.016, segments=8, mat_idx=8)
    add_cylinder(bm, (x_body0 + 0.20, ym + 0.26, z_roof - 0.28), (x_end - 0.12, ym + 0.26, z_roof - 0.28), 0.016, segments=8, mat_idx=8)
    for hx in (-2.75, -2.35, -1.75, -1.10, -0.60, 0.10, 0.55):
        add_cylinder(bm, (hx, ym - 0.26, z_roof - 0.28), (hx, ym - 0.26, z_roof - 0.44), 0.010, segments=6, mat_idx=2)
        add_box(bm, (hx, ym - 0.26, z_roof - 0.48), (0.045, 0.02, 0.055), mat_idx=1)

    # --- 3. Exterior Silver-and-Amber Car Body Shell (Front -Y Wall with Windows & Open Doorway!) ---
    # Lower side body wall (silver + bold amber Line-2 waist stripe!)
    # Open center doorway aligned with open PSD bay: X in [-1.52, -0.68]
    lower_segs = [(x_body0, -1.52), (-0.68, x_end)]
    for sx0, sx1 in lower_segs:
        add_box_bounds(bm, sx0, sx1, y0, y0 + 0.08, z_floor, z_sill, mat_idx=0, bevel=0.008)
        # Signature vibrant amber stripe band along lower waist!
        add_box_bounds(bm, sx0 - 0.005, sx1 + 0.005, y0 - 0.012, y0 + 0.02, -3.38, -3.14, mat_idx=1)

    # Upper header cantrail & sculpted rounded silver roof shell
    add_box_bounds(bm, x_body0, x_end, y0, y0 + 0.08, z_win_top, z_roof, mat_idx=0, bevel=0.008)
    add_box_bounds(bm, x_body0, x_end, y0 + 0.04, y1 - 0.04, z_roof - 0.08, z_roof + 0.06, mat_idx=0, bevel=0.04, bevel_segs=3)
    # Roof HVAC pod fairings
    add_box_bounds(bm, -2.65, -1.45, ym - 0.42, ym + 0.42, z_roof + 0.04, z_roof + 0.16, mat_idx=2, bevel=0.025)
    add_box_bounds(bm, -0.45, 0.75, ym - 0.42, ym + 0.42, z_roof + 0.04, z_roof + 0.16, mat_idx=2, bevel=0.025)

    # Window pillars & crystal-clear panoramic side windows on -Y face
    pillar_xs = [(-3.42, -3.18), (-2.42, -2.24), (-1.62, -1.50), (-0.70, -0.56), (0.18, 0.34), (1.02, 1.16)]
    for px0, px1 in pillar_xs:
        add_box_bounds(bm, px0, px1, y0, y0 + 0.08, z_sill, z_win_top, mat_idx=0)
    # Black flush window frames + crystal-clear glass (skipping center open doorway [-1.50, -0.70]!)
    win_spans = [(-3.18, -2.42), (-2.24, -1.62), (-0.56, 0.18), (0.34, 1.02)]
    for wx0, wx1 in win_spans:
        add_box_bounds(bm, wx0, wx1, y0 + 0.015, y0 + 0.045, z_sill, z_win_top, mat_idx=3)
        add_box_bounds(bm, wx0, wx1, y0 - 0.005, y0 + 0.02, z_sill - 0.02, z_sill + 0.03, mat_idx=2)
        add_box_bounds(bm, wx0, wx1, y0 - 0.005, y0 + 0.02, z_win_top - 0.03, z_win_top + 0.02, mat_idx=2)

    # Rear solid end bulkhead at X = x_end
    add_box_bounds(bm, x_end - 0.08, x_end, y0, y1, z_floor, z_roof, mat_idx=2)

    # --- 4. Aerodynamic Sculpted Front Cab Nose Emerging Out of the -X Tunnel Portal! ---
    # Lower bumper & nose fairing (X = -3.92 .. -3.40)
    add_box_bounds(bm, -3.86, x_body0 + 0.04, y0 + 0.04, y1 - 0.04, -3.84, z_sill + 0.04, mat_idx=0, bevel=0.08, bevel_segs=3)
    # Bold amber wraparound nose stripe chevron
    add_box_bounds(bm, -3.90, x_body0 + 0.02, y0 + 0.02, y1 - 0.02, -3.40, -3.14, mat_idx=1, bevel=0.05, bevel_segs=2)
    # Dark front coupler bumper skirt
    add_box_bounds(bm, -3.94, -3.62, ym - 0.56, ym + 0.56, -3.90, -3.66, mat_idx=2, bevel=0.03)
    # Slanted dark aerodynamic panoramic cab windshield mask (angled ~20 deg!)
    add_box(bm, (-3.64, ym, -2.56), (0.42, 1.44, 0.92), mat_idx=2, rot_euler=(0.0, 0.28, 0.0), bevel=0.05, bevel_segs=2)
    add_box(bm, (-3.69, ym, -2.58), (0.38, 1.24, 0.62), mat_idx=3, rot_euler=(0.0, 0.28, 0.0), bevel=0.03)
    # Sculpted upper cab roof brow
    add_box(bm, (-3.52, ym, -2.06), (0.48, 1.42, 0.24), mat_idx=0, rot_euler=(0.0, 0.14, 0.0), bevel=0.05, bevel_segs=2)

    # Glowing twin LED warm-white headlights + sleek red marker accents on nose!
    for hy in (ym - 0.44, ym + 0.44):
        add_box(bm, (-3.91, hy, -3.48), (0.06, 0.24, 0.11), mat_idx=4, bevel=0.015)
        add_box(bm, (-3.90, hy, -3.60), (0.05, 0.18, 0.05), mat_idx=5, bevel=0.008)

    # Illuminated LED front destination display ("2号线 · 李子坝") proud & crisp on outer cab brow facing -X!
    add_sign_panel(bm, uv_layer, (-3.76, ym, -2.20), width=0.84, height=0.18, thickness=0.04, facing="-X", mat_frame=2, mat_face=9)

    return finalize_mesh(bm, "Subway_Train_Body", mat_list, "Tier1_Subterranean", origin=(-1.38, ym, -2.96))


def build_subterranean_tier(mats):
    """Build all Tier 1 subterranean cutaway structures, metro station, escalator & subway train."""
    objs = []
    objs.append(_add_bedrock_and_structure(mats))
    objs.append(_add_metro_station(mats))
    objs.append(_add_escalator_steps(mats))
    objs.append(_add_subway_train(mats))
    return objs
