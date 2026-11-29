"""Tier 2 & Residential Tower (Z = -1.44 .. +7.35):
- Glowing glass-and-steel Metro Exit Canopy ("地铁口 · METRO")
- Multi-flight rain-dampened Chongqing hillside stone staircases ("山城步道") with teal-iron handrails
- Recessed warm Hillside Noodle & Hotpot Stall ("老山城小面") with Lantern_Emissives & Noodle_Shop_Steam
- Vertical Terracotta-Tiled & Cream-Concrete Residential Tower with a 100% hollow
  monorail tunnel opening (X in [-0.65, +1.55], Z in [+3.32, +4.96]), recessed balconies,
  AC units, clotheslines, warm lit windows, rooftop water tank, penthouse & antenna mast.
"""

import math
import bmesh
from mathutils import Vector, Matrix
from materials import (
    add_box,
    add_box_bounds,
    add_cylinder,
    add_sign_panel,
    finalize_mesh,
)


def _add_handrail_run(bm, p0, p1, h=0.58, posts=4, mat_rail=0):
    """Build a weathered teal-iron tubular handrail + intermediate rail + vertical stanchions."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    # Top rail & mid rail
    add_cylinder(bm, v0 + Vector((0, 0, h)), v1 + Vector((0, 0, h)), 0.022, segments=10, mat_idx=mat_rail)
    add_cylinder(bm, v0 + Vector((0, 0, h * 0.52)), v1 + Vector((0, 0, h * 0.52)), 0.014, segments=8, mat_idx=mat_rail)
    for i in range(posts + 1):
        t = i / max(1, posts)
        p = v0.lerp(v1, t)
        add_cylinder(bm, p, p + Vector((0, 0, h)), 0.018, segments=8, mat_idx=mat_rail)


def _add_metro_exit_and_stairs(mats):
    """Build Metro Exit Canopy ("地铁口 · METRO"), wet hillside stone staircases,
    flagstone street plaza, retaining walls, and hillside greenery.
    """
    mat_list = [
        mats["wet_stone"],         # 0
        mats["wet_puddle"],        # 1
        mats["teal_iron"],         # 2
        mats["cutaway_concrete"],  # 3
        mats["dark_metal"],        # 4
        mats["brushed_steel"],     # 5
        mats["glass_canopy"],      # 6
        mats["emit_fluor"],        # 7
        mats["sign_metro_exit"],   # 8
        mats["moss_green"],        # 9
        mats["metro_emerald"],     # 10
        mats["concrete_cream"],    # 11
    ]
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # --- 1. Metro Exit Terrace & Glass-and-Steel Canopy ("地铁口 · METRO") ---
    # Terrace slab at Z = -1.56..-1.44 around the escalator top landing
    add_box_bounds(bm, 2.90, 3.48, -3.48, -0.82, -1.56, -1.44, mat_idx=0, bevel=0.008)
    add_box_bounds(bm, 1.95, 2.95, -3.48, -2.90, -1.56, -1.44, mat_idx=0, bevel=0.008)
    # Protective low glass-and-steel balustrade on the front/right edge of exit landing
    add_box_bounds(bm, 2.02, 3.46, -3.45, -3.41, -1.44, -0.78, mat_idx=6)
    add_box_bounds(bm, 2.00, 3.48, -3.47, -3.39, -0.80, -0.74, mat_idx=5)

    # Ribbed dark-steel curved architectural portal arches spanning X in [2.10, 3.46], Y in [-3.44, -1.10]
    arch_ys = [-3.40, -2.62, -1.86, -1.14]
    for ay in arch_ys:
        # Right rear vertical steel post (X = 3.42, Z = -1.44 .. +0.44)
        add_box_bounds(bm, 3.36, 3.46, ay - 0.04, ay + 0.04, -1.44, 0.44, mat_idx=4, bevel=0.006)
        # Left canopy support post (only at front/back edges so escalator sightline stays crystal open!)
        if ay in (-3.40, -1.14):
            z_base = -1.44 if ay == -3.40 else -0.80
            add_box_bounds(bm, 2.08, 2.18, ay - 0.04, ay + 0.04, z_base, 0.34, mat_idx=4, bevel=0.006)
        # Gently canted curved roof rib beam connecting left (X=2.04, Z=0.34) to right (X=3.48, Z=0.56)
        add_box(bm, (2.76, ay, 0.45), (1.52, 0.08, 0.09), mat_idx=4, rot_euler=(0.0, -0.15, 0.0), bevel=0.006)

    # Longitudinal canopy purlins & crystal-clear laminated glass roof panes
    for px, pz in [(2.12, 0.35), (2.76, 0.45), (3.42, 0.55)]:
        add_box_bounds(bm, px - 0.035, px + 0.035, -3.44, -1.10, pz - 0.04, pz + 0.04, mat_idx=4)
    add_box(bm, (2.76, -2.27, 0.50), (1.46, 2.34, 0.025), mat_idx=6, rot_euler=(0.0, -0.15, 0.0))
    # Internal glowing linear soffit LED strips under the glass canopy!
    add_box(bm, (2.76, -2.65, 0.40), (1.28, 0.06, 0.025), mat_idx=7, rot_euler=(0.0, -0.15, 0.0))
    add_box(bm, (2.76, -1.85, 0.40), (1.28, 0.06, 0.025), mat_idx=7, rot_euler=(0.0, -0.15, 0.0))

    # Crisp Backlit Cantilevered PIL Fascia Signboard: "地铁口 · METRO" (facing -Y AND +X cleanly clear of steel posts!)
    add_sign_panel(bm, uv_layer, (2.76, -3.48, 0.44), width=1.42, height=0.31, thickness=0.07, facing="-Y", mat_frame=4, mat_face=8, double_sided=True)
    add_sign_panel(bm, uv_layer, (3.56, -2.27, 0.50), width=1.68, height=0.32, thickness=0.07, facing="+X", mat_frame=4, mat_face=8)

    # --- 2. Flight 1 Hillside Stone Staircase (Metro Exit Terrace Z=-1.44 -> Street Plaza Z=-0.20) ---
    # Climbs leftward from X = +2.90 to X = +1.35 along Y in [-1.74, -0.84] (10 wet chiseled stone steps!)
    n_f1 = 10
    x_f1_start, x_f1_end = 2.90, 1.35
    z_f1_start, z_f1_end = -1.44, -0.20
    dx1 = (x_f1_start - x_f1_end) / n_f1
    dz1 = (z_f1_end - z_f1_start) / n_f1
    for i in range(n_f1):
        sx1 = x_f1_start - i * dx1
        sx0 = sx1 - dx1 - 0.04
        sz1 = z_f1_start + (i + 1) * dz1
        add_box_bounds(bm, sx0, sx1, -1.74, -0.84, -1.48, sz1, mat_idx=0, bevel=0.008)
    # Weathered teal-iron handrail on the front (-Y) edge of Flight 1
    _add_handrail_run(bm, (2.88, -1.72, -1.40), (1.36, -1.72, -0.20), h=0.56, posts=4, mat_rail=2)

    # --- 3. Main Wet Flagstone Street Plaza (Z = -0.26..-0.20, X in [-3.48, +1.38], Y in [-3.48, -0.84]) ---
    add_box_bounds(bm, -3.48, 1.38, -3.48, -0.84, -0.28, -0.20, mat_idx=0, bevel=0.01)
    # Subtle flagstone relief tiles across plaza
    for ix in range(8):
        for iy in range(4):
            fx0 = -3.38 + ix * 0.58
            fy0 = -3.38 + iy * 0.60
            add_box_bounds(bm, fx0, fx0 + 0.54, fy0, fy0 + 0.56, -0.205, -0.194, mat_idx=0, bevel=0.004)
    # Glossy rain-puddle sheets catching warm lantern & neon reflections!
    add_box_bounds(bm, -2.45, -0.60, -3.15, -2.35, -0.195, -0.190, mat_idx=1, bevel=0.002)
    add_box_bounds(bm, -0.20, 1.10, -2.80, -1.95, -0.195, -0.190, mat_idx=1, bevel=0.002)

    # Plaza stone curb & teal-iron guardrail along open cliff drop beside escalator shaft
    add_box_bounds(bm, 1.26, 1.38, -3.46, -1.74, -0.20, -0.06, mat_idx=3, bevel=0.008)
    _add_handrail_run(bm, (1.32, -3.42, -0.08), (1.32, -1.74, -0.08), h=0.58, posts=3, mat_rail=2)
    # Low weathered stone safety parapet along front-left edge
    add_box_bounds(bm, -3.48, -2.65, -3.48, -3.34, -0.20, 0.14, mat_idx=3, bevel=0.01)
    _add_handrail_run(bm, (-2.65, -3.40, -0.20), (1.30, -3.40, -0.20), h=0.52, posts=5, mat_rail=2)

    # --- 4. Flight 2 & Flight 3 Dramatic Chongqing Mountain-City Staircases (Left Flank X in [-3.46, -1.96]) ---
    # Flight 2: Climbs from Street Plaza (Y=-2.15, Z=-0.20) rearward-and-upward to Mid Landing (Y=+0.25, Z=+1.32)
    n_f2 = 12
    y_f2_0, y_f2_1 = -2.15, 0.25
    z_f2_0, z_f2_1 = -0.20, 1.32
    dy2 = (y_f2_1 - y_f2_0) / n_f2
    dz2 = (z_f2_1 - z_f2_0) / n_f2
    for i in range(n_f2):
        sy0 = y_f2_0 + i * dy2
        sy1 = sy0 + dy2 + 0.03
        sz1 = z_f2_0 + (i + 1) * dz2
        add_box_bounds(bm, -3.44, -1.96, sy0, sy1, -0.24, sz1, mat_idx=0, bevel=0.008)
    # Concrete cliff retaining cheek wall along outer left edge (-X) of Flight 2 & Mid Landing
    add_box_bounds(bm, -3.48, -3.34, -2.18, 1.42, -0.24, 1.48, mat_idx=3, bevel=0.012)
    # Mid Switchback Landing (X in [-3.46, -1.94], Y in [+0.25, +1.42], Z = +1.32)
    add_box_bounds(bm, -3.46, -1.94, 0.25, 1.42, -0.24, 1.32, mat_idx=0, bevel=0.01)
    # Teal-iron handrails climbing Flight 2 on BOTH sides!
    _add_handrail_run(bm, (-3.36, -2.15, -0.18), (-3.36, 0.25, 1.34), h=0.62, posts=5, mat_rail=2)
    _add_handrail_run(bm, (-2.04, -2.15, -0.18), (-2.04, 0.25, 1.34), h=0.62, posts=5, mat_rail=2)
    _add_handrail_run(bm, (-3.36, 0.28, 1.46), (-3.36, 1.38, 1.46), h=0.54, posts=2, mat_rail=2)

    # Flight 3: Climbs from Mid Landing (Y=+1.42, Z=+1.32) up to Upper Alley Terrace (Y=+2.65, Z=+2.72)
    n_f3 = 10
    y_f3_0, y_f3_1 = 1.42, 2.65
    z_f3_0, z_f3_1 = 1.32, 2.72
    dy3 = (y_f3_1 - y_f3_0) / n_f3
    dz3 = (z_f3_1 - z_f3_0) / n_f3
    for i in range(n_f3):
        sy0 = y_f3_0 + i * dy3
        sy1 = sy0 + dy3 + 0.03
        sz1 = z_f3_0 + (i + 1) * dz3
        add_box_bounds(bm, -3.44, -1.96, sy0, sy1, -0.24, sz1, mat_idx=0, bevel=0.008)
    # Upper Hillside Alley Terrace (connecting directly to Tower's upper-left entrance!)
    add_box_bounds(bm, -3.46, -1.94, 2.65, 3.48, -0.24, 2.72, mat_idx=0, bevel=0.01)
    # Teal-iron handrails along Flight 3 & Upper Alley Terrace
    _add_handrail_run(bm, (-3.38, 1.42, 1.34), (-3.38, 2.65, 2.74), h=0.62, posts=4, mat_rail=2)
    _add_handrail_run(bm, (-3.38, 2.68, 2.74), (-3.38, 3.44, 2.74), h=0.62, posts=2, mat_rail=2)

    # --- 5. Right-Flank Retaining Cliff & Secondary Shortcut Steps (for rich alt right-3/4 view!) ---
    add_box_bounds(bm, 3.04, 3.48, -0.84, 3.48, -0.26, 0.36, mat_idx=3, bevel=0.012)
    # Secondary shortcut stone steps rising along +X flank (Y = -0.60 .. +1.55, Z = +0.36 .. +1.68)
    n_fr = 9
    for i in range(n_fr):
        sy0 = -0.60 + i * 0.24
        sz1 = 0.36 + (i + 1) * 0.145
        add_box_bounds(bm, 3.04, 3.46, sy0, sy0 + 0.27, 0.32, sz1, mat_idx=0, bevel=0.008)
    add_box_bounds(bm, 3.04, 3.48, 1.56, 3.48, 0.32, 1.68, mat_idx=0, bevel=0.01)
    _add_handrail_run(bm, (3.42, -0.58, 0.40), (3.42, 1.56, 1.70), h=0.58, posts=4, mat_rail=2)
    _add_handrail_run(bm, (3.42, 1.60, 1.70), (3.42, 3.42, 1.70), h=0.58, posts=3, mat_rail=2)

    # --- 6. Organic Lush Chongqing Hillside Moss, Ferns & Trailing Vines (ZERO boxy blocks!) ---
    def _add_organic_bush(cx, cy, cz, scale_xyz, vine_drop=0.22):
        sx, sy, sz = scale_xyz
        # Clustered overlapping organic leaf puffs
        offsets = [
            (0.0, 0.0, 0.0, 1.0),
            (0.06 * sx, 0.32 * sy, 0.14 * sz, 0.78),
            (-0.04 * sx, -0.30 * sy, 0.08 * sz, 0.72),
            (0.02 * sx, 0.12 * sy, -0.22 * sz, 0.68),
            (-0.05 * sx, -0.14 * sy, -0.26 * sz, 0.62),
            (0.05 * sx, 0.48 * sy, -0.06 * sz, 0.56),
        ]
        for ox, oy, oz, sc in offsets:
            mat = Matrix.Translation((cx + ox, cy + oy, cz + oz)) @ Matrix.Diagonal((sx * sc, sy * sc, sz * sc, 1.0))
            ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.14, matrix=mat)
            vs = set(ret["verts"])
            for f in bm.faces:
                if all(v in vs for v in f.verts):
                    f.material_index = 9
                    f.smooth = True
        # Delicate trailing hillside vine tendrils hanging down the concrete retaining wall
        for dy in (-0.18 * sy, 0.04 * sy, 0.22 * sy):
            for k in range(3):
                vz = cz - (k + 1) * (vine_drop * 0.38)
                vr = 0.045 * (1.0 - k * 0.22)
                ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=vr, matrix=Matrix.Translation((cx, cy + dy + k * 0.02, vz)))
                vs = set(ret["verts"])
                for f in bm.faces:
                    if all(v in vs for v in f.verts):
                        f.material_index = 9
                        f.smooth = True

    # Draped naturally along the TOP coping ledges & stair corners of retaining walls
    _add_organic_bush(-3.44, -1.92, 1.50, (0.75, 1.35, 0.85), vine_drop=0.38)
    _add_organic_bush(-3.44, -0.65, 1.50, (0.80, 1.55, 0.90), vine_drop=0.45)
    _add_organic_bush(-3.44, 0.88, 1.50, (0.75, 1.40, 0.80), vine_drop=0.35)
    _add_organic_bush(-3.44, 2.30, 2.74, (0.75, 1.50, 0.85), vine_drop=0.42)
    _add_organic_bush(3.46, 0.30, 1.05, (0.70, 1.40, 0.80), vine_drop=0.36)
    _add_organic_bush(3.46, 2.25, 1.72, (0.75, 1.65, 0.85), vine_drop=0.42)
    _add_organic_bush(-2.95, -3.40, 0.18, (1.45, 0.70, 0.72), vine_drop=0.20)

    return finalize_mesh(bm, "Hillside_Stairs_And_Metro_Exit", mat_list, "Tier2_Hillside")


def _add_noodle_stall(mats):
    """Build the warm recessed Hillside Noodle & Hotpot Stall ("老山城小面"), plus
    separate animation-ready objects: Lantern_Emissives and Noodle_Shop_Steam.
    """
    mat_list = [
        mats["noodle_tile"],      # 0
        mats["wood_warm"],        # 1
        mats["dark_metal"],       # 2
        mats["brushed_steel"],    # 3
        mats["copper_rail"],      # 4
        mats["noodle_broth"],     # 5
        mats["stool_red"],        # 6
        mats["ceramic_bowl"],     # 7
        mats["sign_noodle_main"], # 8
        mats["sign_noodle_menu"], # 9
        mats["emit_win_warm1"],   # 10
        mats["terracotta_accent"],# 11
    ]
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Stall footprint: X in [-1.88, +0.08], Y in [-1.92, -0.24], Z in [-0.20, +1.82]
    # Back & inner side tiled walls
    add_box_bounds(bm, -1.88, 0.08, -0.34, -0.22, -0.20, 1.82, mat_idx=0)
    add_box_bounds(bm, -1.92, -1.80, -1.86, -0.24, -0.20, 1.82, mat_idx=0)
    add_box_bounds(bm, -0.02, 0.10, -1.86, -0.24, -0.20, 1.82, mat_idx=0)
    # Warm timber ceiling soffit & warm glowing interior fluorescent/tungsten bar
    add_box_bounds(bm, -1.88, 0.08, -1.88, -0.24, 1.72, 1.82, mat_idx=1)
    add_box_bounds(bm, -1.62, -0.18, -1.30, -1.16, 1.66, 1.72, mat_idx=10)

    # Warm tiled & stainless-steel noodle cooking counter (Y in [-1.52, -1.04], Z = -0.20 .. +0.62)
    add_box_bounds(bm, -1.78, -0.04, -1.52, -1.04, -0.20, 0.58, mat_idx=0, bevel=0.008)
    add_box_bounds(bm, -1.80, -0.02, -1.56, -1.02, 0.58, 0.64, mat_idx=3, bevel=0.008)
    # Wooden sneeze-guard trim & glass-free open serving ledge
    add_box_bounds(bm, -1.78, -0.04, -1.56, -1.48, 0.64, 0.72, mat_idx=1)

    # Two bubbling copper/steel soup pots recessed into the counter!
    for px in (-1.34, -0.78):
        add_cylinder(bm, (px, -1.26, 0.62), (px, -1.26, 0.78), 0.19, segments=20, mat_idx=4)
        add_cylinder(bm, (px, -1.26, 0.76), (px, -1.26, 0.785), 0.165, segments=18, mat_idx=5)
        # Bamboo noodle strainer handle sticking out at angle
        add_cylinder(bm, (px + 0.04, -1.26, 0.74), (px + 0.16, -1.12, 0.96), 0.012, segments=8, mat_idx=1)

    # Ceramic chili-oil jars & chopstick holders on counter
    for jx in (-0.36, -0.22):
        add_cylinder(bm, (jx, -1.32, 0.64), (jx, -1.32, 0.76), 0.045, segments=12, mat_idx=7)
    add_cylinder(bm, (-0.48, -1.36, 0.64), (-0.48, -1.36, 0.78), 0.036, segments=10, mat_idx=6)

    # Back preparation shelf with stacked ceramic bowls
    add_box_bounds(bm, -1.72, -0.10, -0.68, -0.34, -0.20, 0.56, mat_idx=1)
    for bx in (-1.50, -1.26, -1.02):
        for k in range(3):
            add_cylinder(bm, (bx, -0.52, 0.56 + k * 0.055), (bx, -0.52, 0.61 + k * 0.055), 0.072, segments=14, mat_idx=7)

    # Backlit PIL Menu Board on rear tiled wall ("老山城小面 · 价目表")
    add_sign_panel(bm, uv_layer, (-0.90, -0.38, 1.24), width=1.42, height=0.60, thickness=0.05, facing="-Y", mat_frame=1, mat_face=9)

    # Corrugated overhanging shop eaves (Y = -2.14 .. -1.68, Z = +1.50 .. +1.76)
    add_box(bm, (-0.90, -1.94, 1.62), (2.06, 0.52, 0.09), mat_idx=11, rot_euler=(0.24, 0.0, 0.0), bevel=0.008)
    # Main illuminated crimson-and-gold horizontal PIL signboard ("老山城小面")!
    add_sign_panel(bm, uv_layer, (-0.90, -2.12, 1.72), width=1.88, height=0.47, thickness=0.08, facing="-Y", mat_frame=1, mat_face=8)

    # Front street dining ("板凳面"!): 2 low wooden square tables + 4 tiny red stools + noodle bowls!
    tables = [(-1.32, -2.38), (-0.46, -2.42)]
    for tx, ty in tables:
        # Low wooden dining table (Z = -0.20 .. +0.34)
        add_box_bounds(bm, tx - 0.24, tx + 0.24, ty - 0.22, ty + 0.22, 0.30, 0.34, mat_idx=1, bevel=0.008)
        for lx in (-0.20, 0.20):
            for ly in (-0.18, 0.18):
                add_box_bounds(bm, tx + lx - 0.022, tx + lx + 0.022, ty + ly - 0.022, ty + ly + 0.022, -0.20, 0.30, mat_idx=1)
        # 2 steaming noodle bowls + chopsticks on each table
        for ox, oy in [(-0.10, -0.04), (0.10, 0.06)]:
            add_cylinder(bm, (tx + ox, ty + oy, 0.34), (tx + ox, ty + oy, 0.415), 0.068, segments=14, mat_idx=7)
            add_cylinder(bm, (tx + ox, ty + oy, 0.405), (tx + ox, ty + oy, 0.418), 0.058, segments=14, mat_idx=5)
            add_cylinder(bm, (tx + ox - 0.06, ty + oy + 0.02, 0.422), (tx + ox + 0.08, ty + oy + 0.04, 0.422), 0.006, segments=6, mat_idx=1)
        # 2 iconic low red stools flanking each table!
        for sx, sy in [(tx - 0.36, ty - 0.04), (tx + 0.34, ty - 0.14)]:
            add_box_bounds(bm, sx - 0.11, sx + 0.11, sy - 0.11, sy + 0.11, 0.10, 0.14, mat_idx=6, bevel=0.008)
            for flx in (-0.08, 0.08):
                for fly in (-0.08, 0.08):
                    add_box_bounds(bm, sx + flx - 0.015, sx + flx + 0.015, sy + fly - 0.015, sy + fly + 0.015, -0.20, 0.10, mat_idx=6)

    # Lantern hanging cords, dark wood caps, tassels & delicate crimson bamboo structural ribs (static mesh)
    lantern_xs = [-1.62, -1.14, -0.66, -0.18]
    for lx in lantern_xs:
        add_cylinder(bm, (lx, -1.98, 1.56), (lx, -1.98, 1.38), 0.008, segments=6, mat_idx=2)
        add_cylinder(bm, (lx, -1.98, 1.35), (lx, -1.98, 1.395), 0.068, segments=14, mat_idx=2)
        add_cylinder(bm, (lx, -1.98, 1.065), (lx, -1.98, 1.11), 0.064, segments=14, mat_idx=2)
        # Traditional crimson horizontal rib rings wrapping the lantern waist so it reads unmistakably as silk lantern!
        for rz_off, r_rib in [(-0.075, 0.128), (0.0, 0.142), (0.075, 0.128)]:
            add_cylinder(bm, (lx, -1.98, 1.23 + rz_off - 0.007), (lx, -1.98, 1.23 + rz_off + 0.007), r_rib, segments=18, mat_idx=6, cap_ends=False)
        # Tiny red silk tassel
        add_cylinder(bm, (lx, -1.98, 0.94), (lx, -1.98, 1.07), 0.015, segments=8, mat_idx=6)

    stall_obj = finalize_mesh(bm, "Hillside_Noodle_Stall", mat_list, "Tier2_Hillside")

    # --- Separate Animation-Ready Object: Lantern_Emissives ---
    bm_l = bmesh.new()
    for lx in lantern_xs:
        ret = bmesh.ops.create_uvsphere(
            bm_l,
            u_segments=16,
            v_segments=12,
            radius=0.135,
            matrix=Matrix.Translation((lx, -1.98, 1.23)) @ Matrix.Diagonal((1.0, 1.0, 1.12, 1.0)),
        )
        vset = set(ret["verts"])
        for f in bm_l.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 0
                f.smooth = True
    lantern_obj = finalize_mesh(bm_l, "Lantern_Emissives", [mats["emit_lantern"]], "Tier2_Hillside", origin=(-0.90, -1.98, 1.23))

    # --- Separate Animation-Ready Object: Noodle_Shop_Steam ---
    bm_s = bmesh.new()
    # Build soft organically curling vertical plume ribbons rising from pots & bowls!
    plume_bases = [
        (-1.34, -1.26, 0.80, 0.72, 0.14, 0.0),
        (-1.26, -1.24, 0.86, 0.62, 0.11, 1.6),
        (-0.78, -1.26, 0.80, 0.74, 0.15, 0.8),
        (-0.84, -1.28, 0.88, 0.58, 0.10, 2.4),
        (-1.32, -2.38, 0.44, 0.42, 0.08, 0.5),
        (-0.46, -2.42, 0.44, 0.40, 0.08, 2.1),
    ]
    for bx, by, bz, height, rad, phase in plume_bases:
        n_rings = 9
        n_seg = 10
        ring_verts = []
        for r in range(n_rings):
            t = r / (n_rings - 1)
            z = bz + t * height
            # Gentle sinusoidal curl upward + widening soft plume
            wx = bx + math.sin(t * 4.5 + phase) * 0.07 * t
            wy = by + math.cos(t * 3.8 + phase) * 0.05 * t - 0.06 * t
            rr = rad * (0.45 + 1.15 * math.sin(t * math.pi * 0.85))
            ring = []
            for s in range(n_seg):
                ang = 2.0 * math.pi * s / n_seg
                vx = wx + rr * math.cos(ang)
                vy = wy + rr * math.sin(ang)
                ring.append(bm_s.verts.new((vx, vy, z)))
            ring_verts.append(ring)
        for r in range(n_rings - 1):
            for s in range(n_seg):
                s_next = (s + 1) % n_seg
                f = bm_s.faces.new([
                    ring_verts[r][s],
                    ring_verts[r][s_next],
                    ring_verts[r + 1][s_next],
                    ring_verts[r + 1][s],
                ])
                f.material_index = 0
                f.smooth = True

    steam_obj = finalize_mesh(bm_s, "Noodle_Shop_Steam", [mats["steam"]], "Tier2_Hillside", origin=(-1.05, -1.45, 1.05))
    return [stall_obj, lantern_obj, steam_obj]


def _add_window_assembly(bm, center, w, h, depth, facing, mat_frame, mat_glass, add_mullion=True):
    """Build a crisp recessed window frame with sill, mullions & glowing/dark glass pane."""
    cx, cy, cz = center
    hw, hh = w * 0.5, h * 0.5
    if facing in ("-Y", "+Y"):
        sgn = -1.0 if facing == "-Y" else 1.0
        # Recessed inner backing glass plane
        add_box(bm, (cx, cy - sgn * (depth * 0.35), cz), (w, 0.04, h), mat_idx=mat_glass)
        # Outer perimeter frame members
        ft = 0.045
        add_box(bm, (cx, cy, cz + hh), (w + 2 * ft, depth, ft), mat_idx=mat_frame)
        add_box(bm, (cx, cy, cz - hh), (w + 2 * ft, depth + 0.04, ft * 1.2), mat_idx=mat_frame)
        add_box(bm, (cx - hw, cy, cz), (ft, depth, h), mat_idx=mat_frame)
        add_box(bm, (cx + hw, cy, cz), (ft, depth, h), mat_idx=mat_frame)
        if add_mullion:
            add_box(bm, (cx, cy, cz), (0.032, depth * 0.7, h), mat_idx=mat_frame)
            add_box(bm, (cx, cy, cz + hh * 0.35), (w, depth * 0.7, 0.032), mat_idx=mat_frame)
    else:
        sgn = -1.0 if facing == "-X" else 1.0
        add_box(bm, (cx - sgn * (depth * 0.35), cy, cz), (0.04, w, h), mat_idx=mat_glass)
        ft = 0.045
        add_box(bm, (cx, cy, cz + hh), (depth, w + 2 * ft, ft), mat_idx=mat_frame)
        add_box(bm, (cx, cy, cz - hh), (depth + 0.04, w + 2 * ft, ft * 1.2), mat_idx=mat_frame)
        add_box(bm, (cx, cy - hw, cz), (depth, ft, h), mat_idx=mat_frame)
        add_box(bm, (cx, cy + hw, cz), (depth, ft, h), mat_idx=mat_frame)
        if add_mullion:
            add_box(bm, (cx, cy, cz), (depth * 0.7, 0.032, h), mat_idx=mat_frame)


def _add_ac_unit(bm, center, facing, mat_body, mat_dark):
    """Build a recognizable miniature AC outdoor condenser unit with circular fan grille & L-brackets."""
    cx, cy, cz = center
    if facing in ("-Y", "+Y"):
        sgn = -1.0 if facing == "-Y" else 1.0
        add_box(bm, (cx, cy, cz), (0.38, 0.18, 0.28), mat_idx=mat_body, bevel=0.01)
        # Circular fan grille cutout relief
        add_cylinder(bm, (cx - 0.05, cy + sgn * 0.08, cz), (cx - 0.05, cy + sgn * 0.105, cz), 0.095, segments=14, mat_idx=mat_dark)
        # Steel mounting L-brackets underneath
        for bx in (cx - 0.13, cx + 0.13):
            add_box(bm, (bx, cy - sgn * 0.02, cz - 0.16), (0.025, 0.22, 0.025), mat_idx=mat_dark)
    else:
        sgn = -1.0 if facing == "-X" else 1.0
        add_box(bm, (cx, cy, cz), (0.18, 0.38, 0.28), mat_idx=mat_body, bevel=0.01)
        add_cylinder(bm, (cx + sgn * 0.08, cy - 0.05, cz), (cx + sgn * 0.105, cy - 0.05, cz), 0.095, segments=14, mat_idx=mat_dark)


def _add_balcony_railing(bm, x0, x1, y, z0, z1, mat_iron):
    """Build authentic Chongqing wrought-iron vertical-bar balcony railing facing -Y."""
    add_box_bounds(bm, x0, x1, y - 0.02, y + 0.02, z1 - 0.035, z1, mat_idx=mat_iron)
    add_box_bounds(bm, x0, x1, y - 0.018, y + 0.018, z0, z0 + 0.028, mat_idx=mat_iron)
    n_bars = max(4, int((x1 - x0) / 0.11))
    for i in range(n_bars + 1):
        bx = x0 + i * (x1 - x0) / n_bars
        add_box_bounds(bm, bx - 0.010, bx + 0.010, y - 0.012, y + 0.012, z0, z1, mat_idx=mat_iron)


def _add_residential_tower(mats):
    """Build the iconic vertical Terracotta-Tiled & Cream-Concrete Mountain-City Residential Tower
    with a 100% GENUINE HOLLOW Monorail Tunnel Portal carved cleanly through X in [-0.65, +1.55],
    Z in [+3.32, +4.96], Y in [-0.85, +3.15].
    """
    mat_list = [
        mats["terracotta_tile"],   # 0
        mats["concrete_cream"],    # 1
        mats["concrete_pier"],     # 2
        mats["dark_metal"],        # 3
        mats["teal_iron"],         # 4
        mats["ac_white"],          # 5
        mats["emit_win_warm1"],    # 6
        mats["emit_win_warm2"],    # 7
        mats["emit_win_cool"],     # 8
        mats["glass_dark"],        # 9
        mats["laundry_coral"],     # 10
        mats["laundry_sky"],       # 11
        mats["laundry_cream"],     # 12
        mats["moss_green"],        # 13
        mats["roof_tar"],          # 14
        mats["brushed_steel"],     # 15
        mats["emit_beacon_red"],   # 16
        mats["tunnel_wall"],       # 17
        mats["safety_yellow"],     # 18
        mats["emit_fluor"],        # 19
        mats["terracotta_accent"], # 20
    ]
    bm = bmesh.new()

    # Tower outer bounds: X in [-1.96, +3.04], Y in [-0.85, +3.15], Z from -0.20 (rear base) up to +6.66 (roof deck)
    xL, xR = -1.96, 3.04
    yF, yB = -0.85, 3.15

    # --- 1. Lower Rear Base & Transfer Podium (Z = -0.20 .. +3.32) ---
    # Rear solid foundation behind noodle stall (Y in [-0.24, +3.15], Z = -0.20 .. +1.82)
    add_box_bounds(bm, xL, xR, -0.24, yB, -0.20, 1.82, mat_idx=1, bevel=0.015)
    # Concrete overhang right side podium block (right of mid V-pier: X in [+0.86, +3.04], Y in [-0.85, -0.24])
    add_box_bounds(bm, 0.86, xR, yF, -0.22, -0.20, 1.82, mat_idx=1, bevel=0.012)
    # Recessed dark retail/utility roller-shutter doorway on right podium ground level (X = +1.35..+2.55)
    add_box_bounds(bm, 1.32, 2.58, yF - 0.04, yF + 0.04, -0.18, 1.44, mat_idx=3)
    for k in range(12):
        rz = -0.10 + k * 0.125
        add_box_bounds(bm, 1.38, 2.52, yF - 0.05, yF - 0.01, rz, rz + 0.03, mat_idx=2)

    # Podium Floor 2 (Z = +1.82 .. +3.28): Cream-concrete horizontal band + terracotta walls
    add_box_bounds(bm, xL - 0.06, xR + 0.06, yF - 0.12, yB + 0.06, 1.76, 1.94, mat_idx=1, bevel=0.012)
    add_box_bounds(bm, xL, xR, yF, yB, 1.94, 3.20, mat_idx=0, bevel=0.012)
    # Heavy reinforced-concrete transfer floor slab supporting the Monorail Tunnel floor (Z = +3.20 .. +3.34)
    add_box_bounds(bm, xL - 0.08, xR + 0.08, yF - 0.14, yB + 0.08, 3.18, 3.34, mat_idx=1, bevel=0.014)

    # Floor 2 front warm windows (flanking the V-pier cleanly!) & left hillside entrance doorway
    _add_window_assembly(bm, (-1.22, yF - 0.02, 2.58), 0.92, 0.72, 0.12, "-Y", mat_frame=3, mat_glass=6)
    _add_window_assembly(bm, (1.88, yF - 0.02, 2.58), 1.08, 0.72, 0.12, "-Y", mat_frame=3, mat_glass=7)
    _add_ac_unit(bm, (-0.42, yF - 0.09, 2.34), "-Y", mat_body=5, mat_dark=3)
    _add_ac_unit(bm, (2.74, yF - 0.09, 2.34), "-Y", mat_body=5, mat_dark=3)
    # Left-flank upper hillside entrance doorway at Z = +2.72 (connecting to Flight 3 terrace!)
    add_box_bounds(bm, xL - 0.05, xL + 0.05, 2.70, 3.22, 2.72, 3.45, mat_idx=3)
    add_box_bounds(bm, xL - 0.06, xL - 0.01, 2.76, 3.16, 2.74, 3.38, mat_idx=6)

    # --- 2. MONORAIL PIERCING LEVEL (Z = +3.34 .. +5.02) — 100% GENUINE HOLLOW TUNNEL! ---
    # Clear tunnel opening: X in [-0.65, +1.55], Z in [+3.34, +4.96], running full depth Y in [-0.85, +3.15]!
    # Left Solid Tower Wing (X in [-1.96, -0.65])
    add_box_bounds(bm, xL, -0.65, yF, yB, 3.34, 5.02, mat_idx=0, bevel=0.010)
    # Right Solid Tower Wing (X in [+1.55, +3.04])
    add_box_bounds(bm, 1.55, xR, yF, yB, 3.34, 5.02, mat_idx=0, bevel=0.010)

    # Heavy Sculptural Reinforced-Concrete Tunnel Portal Collar (Front -Y AND Rear +Y!)
    # Strictly leaves X in [-0.65, +1.55], Z in [+3.34, +4.96] 100% OPEN!
    for py0, py1 in [(yF - 0.24, yF + 0.04), (yB - 0.04, yB + 0.22)]:
        # Left portal cheek pier
        add_box_bounds(bm, -0.86, -0.65, py0, py1, 3.22, 5.14, mat_idx=2, bevel=0.015)
        # Right portal cheek pier
        add_box_bounds(bm, 1.55, 1.76, py0, py1, 3.22, 5.14, mat_idx=2, bevel=0.015)
        # Top portal lintel beam bridging cleanly over the tunnel
        add_box_bounds(bm, -0.88, 1.78, py0, py1, 4.96, 5.18, mat_idx=2, bevel=0.015)
        # Architectural chamfered upper portal haunches (strictly outside train clearance X in [-0.16, 1.06]!)
        add_box(bm, (-0.54, 0.5 * (py0 + py1), 4.86), (0.30, abs(py1 - py0) - 0.02, 0.22), mat_idx=2, rot_euler=(0, -0.78, 0))
        add_box(bm, (1.44, 0.5 * (py0 + py1), 4.86), (0.30, abs(py1 - py0) - 0.02, 0.22), mat_idx=2, rot_euler=(0, 0.78, 0))
    # Yellow safety clearance stripe bands framing the front tunnel portal cheeks
    add_box_bounds(bm, -0.66, -0.62, yF - 0.25, yF - 0.02, 3.45, 4.78, mat_idx=18)
    add_box_bounds(bm, 1.52, 1.56, yF - 0.25, yF - 0.02, 3.45, 4.78, mat_idx=18)

    # Tunnel Interior Ribbed Acoustic Wall Lining & Overhead Linear Track Lights (inside Y in [-0.85, +3.15])
    for ry in (-0.45, 0.25, 0.95, 1.65, 2.35, 3.00):
        add_box_bounds(bm, -0.65, -0.56, ry - 0.06, ry + 0.06, 3.34, 4.96, mat_idx=17)
        add_box_bounds(bm, 1.46, 1.55, ry - 0.06, ry + 0.06, 3.34, 4.96, mat_idx=17)
        add_box_bounds(bm, -0.62, 1.52, ry - 0.06, ry + 0.06, 4.92, 4.98, mat_idx=17)
    # Glowing interior ceiling strip lights inside the building tunnel so the 2nd monorail car is visibly lit!
    add_box_bounds(bm, -0.42, -0.28, -0.70, 2.95, 4.91, 4.95, mat_idx=19)
    add_box_bounds(bm, 1.18, 1.32, -0.70, 2.95, 4.91, 4.95, mat_idx=19)

    # Windows & mini-balconies on the Left & Right Pier Wings flanking the monorail portal!
    _add_window_assembly(bm, (-1.34, yF - 0.02, 4.22), 0.78, 0.84, 0.12, "-Y", mat_frame=3, mat_glass=7)
    _add_balcony_railing(bm, -1.78, -0.92, yF - 0.12, 3.42, 3.92, mat_iron=4)
    add_box_bounds(bm, -1.84, -0.88, yF - 0.18, yF, 3.34, 3.42, mat_idx=1, bevel=0.008)
    _add_ac_unit(bm, (-1.52, yF - 0.10, 3.60), "-Y", mat_body=5, mat_dark=3)

    _add_window_assembly(bm, (2.34, yF - 0.02, 4.22), 0.86, 0.84, 0.12, "-Y", mat_frame=3, mat_glass=6)
    _add_balcony_railing(bm, 1.84, 2.84, yF - 0.12, 3.42, 3.92, mat_iron=4)
    add_box_bounds(bm, 1.80, 2.88, yF - 0.18, yF, 3.34, 3.42, mat_idx=1, bevel=0.008)
    _add_ac_unit(bm, (2.62, yF - 0.10, 3.60), "-Y", mat_body=5, mat_dark=3)

    # --- 3. Upper Residential Floors ABOVE the Monorail Tunnel (Floor 4 & Floor 5, Z = +5.02 .. +6.68) ---
    # Heavy cream-concrete transfer slab over the monorail tunnel (Z = +4.96 .. +5.14)
    add_box_bounds(bm, xL - 0.08, xR + 0.08, yF - 0.14, yB + 0.08, 4.96, 5.14, mat_idx=1, bevel=0.014)

    # Build Floor 4 (Z = +5.14 .. +5.88) and Floor 5 (Z = +5.98 .. +6.68) with TRUE 3D RECESSED FRONT BALCONIES!
    floor_specs = [
        (5.14, 5.88, [6, 9, 7]),   # Floor 4 windows: warm1, dark reflective, warm2
        (5.98, 6.68, [7, 6, 8]),   # Floor 5 windows: warm2, warm1, subtle cool
    ]
    for f_idx, (fz0, fz1, w_mats) in enumerate(floor_specs):
        # Recessed rear core of floor (Y in [-0.36, yB])
        add_box_bounds(bm, xL, xR, -0.36, yB, fz0, fz1, mat_idx=0, bevel=0.008)
        # Front vertical terracotta wall piers creating 3 deeply recessed front balcony bays!
        # Bay 1: X in [-1.62, -0.24], Bay 2 (center over tunnel): X in [+0.14, +1.28], Bay 3: X in [+1.64, +2.74]
        for px0, px1 in [(xL, -1.62), (-0.24, 0.14), (1.28, 1.64), (2.74, xR)]:
            add_box_bounds(bm, px0, px1, yF, -0.34, fz0, fz1, mat_idx=0, bevel=0.008)
            # Subtle cream pilaster strip on pier fronts
            add_box_bounds(bm, px0 + 0.05, px1 - 0.05, yF - 0.03, yF + 0.01, fz0, fz1, mat_idx=1)

        # Cream-concrete upper floor slab cornice projecting cleanly across the full facade
        slab_z1 = fz1 + 0.10
        add_box_bounds(bm, xL - 0.08, xR + 0.08, yF - 0.16, yB + 0.06, fz1, slab_z1, mat_idx=1, bevel=0.012)

        # Populate the 3 recessed front balconies with warm windows, wrought-iron railings, AC units & clotheslines!
        bays = [(-1.60, -0.26, w_mats[0]), (0.16, 1.26, w_mats[1]), (1.66, 2.72, w_mats[2])]
        for b_i, (bx0, bx1, wm) in enumerate(bays):
            bcx = 0.5 * (bx0 + bx1)
            bw = (bx1 - bx0) * 0.72
            bh = (fz1 - fz0) * 0.74
            # Recessed apartment sliding glass door / window back at Y = -0.36
            _add_window_assembly(bm, (bcx, -0.38, fz0 + 0.04 + bh * 0.5), bw, bh, 0.10, "-Y", mat_frame=3, mat_glass=wm)
            # Wrought-iron balcony railing at front edge Y = yF - 0.04
            _add_balcony_railing(bm, bx0 + 0.02, bx1 - 0.02, yF - 0.03, fz0 + 0.02, fz0 + 0.40, mat_iron=4)
            # Miniature AC outdoor unit tucked inside selected balconies
            if (f_idx + b_i) % 2 == 0:
                _add_ac_unit(bm, (bx1 - 0.24, yF + 0.10, fz0 + 0.20), "-Y", mat_body=5, mat_dark=3)
            # Tiny potted balcony greenery
            if (f_idx + b_i) % 2 == 1:
                add_box(bm, (bx0 + 0.18, yF + 0.08, fz0 + 0.10), (0.16, 0.14, 0.14), mat_idx=20)
                add_box(bm, (bx0 + 0.18, yF + 0.08, fz0 + 0.24), (0.20, 0.18, 0.18), mat_idx=13, bevel=0.04)

        # Projecting bamboo/steel clothes drying poles with colorful fluttering laundry!
        if f_idx == 0:
            # Floor 4 left balcony clothesline
            add_cylinder(bm, (-1.45, yF + 0.05, fz0 + 0.56), (-1.45, yF - 0.42, fz0 + 0.60), 0.012, segments=6, mat_idx=15)
            add_cylinder(bm, (-0.42, yF + 0.05, fz0 + 0.56), (-0.42, yF - 0.42, fz0 + 0.60), 0.012, segments=6, mat_idx=15)
            add_cylinder(bm, (-1.48, yF - 0.36, fz0 + 0.59), (-0.38, yF - 0.36, fz0 + 0.59), 0.010, segments=6, mat_idx=15)
            add_box(bm, (-1.18, yF - 0.36, fz0 + 0.43), (0.22, 0.025, 0.28), mat_idx=10, rot_euler=(0.08, 0.0, 0.05))
            add_box(bm, (-0.86, yF - 0.36, fz0 + 0.45), (0.20, 0.025, 0.24), mat_idx=12, rot_euler=(-0.06, 0.0, -0.04))
        else:
            # Floor 5 right balcony clothesline
            add_cylinder(bm, (1.82, yF + 0.05, fz0 + 0.52), (1.82, yF - 0.40, fz0 + 0.56), 0.012, segments=6, mat_idx=15)
            add_cylinder(bm, (2.58, yF + 0.05, fz0 + 0.52), (2.58, yF - 0.40, fz0 + 0.56), 0.012, segments=6, mat_idx=15)
            add_cylinder(bm, (1.78, yF - 0.34, fz0 + 0.55), (2.62, yF - 0.34, fz0 + 0.55), 0.010, segments=6, mat_idx=15)
            add_box(bm, (2.06, yF - 0.34, fz0 + 0.40), (0.22, 0.025, 0.26), mat_idx=11, rot_euler=(0.07, 0.0, -0.04))
            add_box(bm, (2.36, yF - 0.34, fz0 + 0.42), (0.18, 0.025, 0.22), mat_idx=10, rot_euler=(-0.05, 0.0, 0.05))

    # --- 4. Side Facade (-X and +X) Warm Windows, AC Units & Downspouts (for hero & alt richness!) ---
    side_z_levels = [2.56, 4.18, 5.50, 6.32]
    side_ys = [0.25, 1.85]
    for s_idx, sz in enumerate(side_z_levels):
        for y_idx, sy in enumerate(side_ys):
            wm_l = [6, 7, 9, 6][(s_idx + y_idx) % 4]
            wm_r = [7, 6, 8, 7][(s_idx + y_idx) % 4]
            _add_window_assembly(bm, (xL - 0.02, sy, sz), 0.84, 0.56, 0.10, "-X", mat_frame=3, mat_glass=wm_l)
            _add_window_assembly(bm, (xR + 0.02, sy, sz), 0.84, 0.56, 0.10, "+X", mat_frame=3, mat_glass=wm_r)
            if (s_idx + y_idx) % 2 == 0:
                _add_ac_unit(bm, (xL - 0.09, sy + 0.64, sz - 0.10), "-X", mat_body=5, mat_dark=3)
                _add_ac_unit(bm, (xR + 0.09, sy - 0.64, sz - 0.10), "+X", mat_body=5, mat_dark=3)

    # Vertical PVC/steel rain downspouts running down tower corners
    for dx, dy in [(xL - 0.04, yF + 0.06), (xR + 0.04, yF + 0.06), (xL - 0.04, yB - 0.10), (xR + 0.04, yB - 0.10)]:
        add_cylinder(bm, (dx, dy, 1.82), (dx, dy, 6.76), 0.036, segments=10, mat_idx=3)

    # --- 5. Rooftop Parapet, Elevator Penthouse, Cylindrical Stainless Water Tank & Antenna Mast (Z = +6.76 .. +7.55) ---
    z_roof = 6.78
    # Dark damp tar-concrete roof deck
    add_box_bounds(bm, xL + 0.08, xR - 0.08, yF + 0.08, yB - 0.08, z_roof - 0.06, z_roof, mat_idx=14)
    # Perimeter terracotta-capped parapet walls (Z = +6.78 .. +7.02)
    pt = 0.16
    add_box_bounds(bm, xL, xR, yF, yF + pt, z_roof, z_roof + 0.24, mat_idx=1, bevel=0.01)
    add_box_bounds(bm, xL, xR, yB - pt, yB, z_roof, z_roof + 0.24, mat_idx=1, bevel=0.01)
    add_box_bounds(bm, xL, xL + pt, yF + pt, yB - pt, z_roof, z_roof + 0.24, mat_idx=1, bevel=0.01)
    add_box_bounds(bm, xR - pt, xR, yF + pt, yB - pt, z_roof, z_roof + 0.24, mat_idx=1, bevel=0.01)
    # Terracotta coping cap on parapet
    add_box_bounds(bm, xL - 0.03, xR + 0.03, yF - 0.03, yF + pt + 0.02, z_roof + 0.24, z_roof + 0.29, mat_idx=20)
    add_box_bounds(bm, xL - 0.03, xR + 0.03, yB - pt - 0.02, yB + 0.03, z_roof + 0.24, z_roof + 0.29, mat_idx=20)
    add_box_bounds(bm, xL - 0.03, xL + pt + 0.02, yF + pt, yB - pt, z_roof + 0.24, z_roof + 0.29, mat_idx=20)
    add_box_bounds(bm, xR - pt - 0.02, xR + 0.03, yF + pt, yB - pt, z_roof + 0.24, z_roof + 0.29, mat_idx=20)

    # Elevator/stairhead mechanical penthouse (X in [0.75, 2.35], Y in [0.95, 2.55], Z = 6.78 .. 7.36)
    add_box_bounds(bm, 0.75, 2.35, 0.95, 2.55, z_roof, 7.34, mat_idx=1, bevel=0.015)
    add_box_bounds(bm, 0.68, 2.42, 0.88, 2.62, 7.32, 7.40, mat_idx=2, bevel=0.01)
    add_box_bounds(bm, 1.15, 1.62, 0.92, 0.98, z_roof, 7.22, mat_idx=3)  # Rooftop access door
    # Louver vent on penthouse
    add_box_bounds(bm, 1.82, 2.18, 0.92, 0.98, 7.02, 7.22, mat_idx=3)

    # Classic cylindrical stainless-steel Rooftop Water Tank ("水塔") prominently visible in hero & alt!
    wx, wy = -0.96, 0.42
    for lx, ly in [(-0.26, -0.26), (0.26, -0.26), (-0.26, 0.26), (0.26, 0.26)]:
        add_cylinder(bm, (wx + lx, wy + ly, z_roof), (wx + lx * 0.86, wy + ly * 0.86, z_roof + 0.46), 0.026, segments=8, mat_idx=3)
    # Cross-bracing on water tank frame
    add_cylinder(bm, (wx - 0.24, wy - 0.24, z_roof + 0.10), (wx + 0.22, wy - 0.24, z_roof + 0.42), 0.014, segments=6, mat_idx=3)
    add_cylinder(bm, (wx + 0.24, wy - 0.24, z_roof + 0.10), (wx - 0.22, wy - 0.24, z_roof + 0.42), 0.014, segments=6, mat_idx=3)
    add_cylinder(bm, (wx, wy, z_roof + 0.44), (wx, wy, z_roof + 1.04), 0.39, segments=24, mat_idx=15)
    # Conical top lid of stainless tank
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        segments=24,
        radius1=0.40,
        radius2=0.05,
        depth=0.16,
        matrix=Matrix.Translation((wx, wy, z_roof + 1.12)),
    )
    for f in bm.faces:
        if all(v in set(ret["verts"]) for v in f.verts):
            f.material_index = 15
            f.smooth = True
    # Tank outlet plumbing pipe running down into roof slab
    add_cylinder(bm, (wx + 0.24, wy - 0.26, z_roof), (wx + 0.24, wy - 0.26, z_roof + 0.46), 0.034, segments=10, mat_idx=4)

    # Twin rooftop HVAC condenser boxes near rear-left roof
    add_box_bounds(bm, -1.52, -0.96, 1.55, 2.15, z_roof, z_roof + 0.36, mat_idx=5, bevel=0.01)
    add_box_bounds(bm, -0.82, -0.30, 1.55, 2.15, z_roof, z_roof + 0.36, mat_idx=5, bevel=0.01)

    # Rooftop Telecom / TV Steel Antenna Mast with Glowing Red Aviation Beacon (reaching Z = +7.95 -> keep tidy ~7.68!)
    ax, ay = 1.98, 2.02
    add_cylinder(bm, (ax, ay, 7.36), (ax, ay, 7.82), 0.032, segments=10, mat_idx=15)
    add_cylinder(bm, (ax - 0.28, ay, 7.62), (ax + 0.28, ay, 7.62), 0.012, segments=6, mat_idx=15)
    add_cylinder(bm, (ax, ay - 0.22, 7.72), (ax, ay + 0.22, 7.72), 0.012, segments=6, mat_idx=15)
    # Glowing red aviation obstruction beacon at tip
    ret_b = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.045, matrix=Matrix.Translation((ax, ay, 7.85)))
    for f in bm.faces:
        if all(v in set(ret_b["verts"]) for v in f.verts):
            f.material_index = 16
            f.smooth = True

    return finalize_mesh(bm, "Mountain_City_Residential_Tower", mat_list, "Tier3_Tower")


def build_hillside_and_tower(mats):
    """Build Tier 2 (Metro Exit, Hillside Stairs, Noodle Stall + Lanterns + Steam) and Tier 3 Tower."""
    objs = []
    objs.append(_add_metro_exit_and_stairs(mats))
    objs.extend(_add_noodle_stall(mats))
    objs.append(_add_residential_tower(mats))
    return objs
