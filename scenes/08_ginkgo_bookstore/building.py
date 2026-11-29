"""Two-story concrete-and-glass Ginkgo Bookstore with interior furniture, piano, coffee counter, balcony, and atrium cutout."""
import math
import random
import bpy
import bmesh
from env_base import ensure_collection, add_box, add_cylinder, add_uv_panel, add_tube_curve

# Shared architectural constants so tree_foliage.py aligns to the millimeter!
TREE_CX = 1.55
TREE_CY = 1.75
BLDG_X0, BLDG_X1 = -0.60, 4.40   # width = 5.0m
BLDG_Y0, BLDG_Y1 = -0.40, 4.40   # depth = 4.8m
Z_GROUND = 0.16
Z_FLOOR1 = 0.28
Z_FLOOR2 = 3.18
Z_ROOF = 5.95


def make_slab_with_hole(name, x0, x1, y0, y1, z_bot, z_top, hole_cx, hole_cy, hole_r, mat, col):
    """Create an architectural floor/roof slab with a clean circular tree atrium cutout."""
    bm = bmesh.new()
    segs = 28
    # Outer perimeter projected radially onto rectangle from hole center so topology is clean quad rings!
    outer_pts = []
    inner_pts = []
    for i in range(segs):
        a = (i / segs) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        inner_pts.append((hole_cx + hole_r * ca, hole_cy + hole_r * sa))
        # Ray from (hole_cx, hole_cy) to bounding box [x0,x1] x [y0,y1]
        ts = []
        if ca > 1e-6:
            ts.append((x1 - hole_cx) / ca)
        elif ca < -1e-6:
            ts.append((x0 - hole_cx) / ca)
        if sa > 1e-6:
            ts.append((y1 - hole_cy) / sa)
        elif sa < -1e-6:
            ts.append((y0 - hole_cy) / sa)
        t = min(t for t in ts if t > 0)
        outer_pts.append((hole_cx + t * ca, hole_cy + t * sa))

    in_bot = [bm.verts.new((px, py, z_bot)) for px, py in inner_pts]
    in_top = [bm.verts.new((px, py, z_top)) for px, py in inner_pts]
    out_bot = [bm.verts.new((px, py, z_bot)) for px, py in outer_pts]
    out_top = [bm.verts.new((px, py, z_top)) for px, py in outer_pts]

    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((in_top[i], out_top[i], out_top[j], in_top[j]))
        bm.faces.new((out_bot[i], in_bot[i], in_bot[j], out_bot[j]))
        bm.faces.new((out_bot[i], out_bot[j], out_top[j], out_top[i]))
        bm.faces.new((in_bot[j], in_bot[i], in_top[i], in_top[j]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_bookshelf(name, loc, rot_z, width, height, depth, mats, col, seed=1):
    """Build a detailed wooden bookshelf filled with colorful books of varied heights and slight leans."""
    rng = random.Random(seed)
    book_mats = [mats[k] for k in ("book_red", "book_teal", "book_ochre", "book_navy", "book_cream", "book_sage", "book_plum")]

    cx, cy, cz = loc
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def to_world(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    # Side panels, back panel, top/bottom
    add_box(f"{name}_Back", (width, 0.03, height), to_world(0, depth * 0.5 - 0.015, height * 0.5), (0, 0, rot_z), mats["wood_dark"], col)
    add_box(f"{name}_SideL", (0.04, depth, height), to_world(-width * 0.5 + 0.02, 0, height * 0.5), (0, 0, rot_z), mats["wood_warm"], col, bevel=0.005)
    add_box(f"{name}_SideR", (0.04, depth, height), to_world(width * 0.5 - 0.02, 0, height * 0.5), (0, 0, rot_z), mats["wood_warm"], col, bevel=0.005)

    n_shelves = max(3, int(height / 0.38))
    shelf_step = (height - 0.10) / n_shelves
    for s in range(n_shelves + 1):
        sz = 0.05 + s * shelf_step
        add_box(f"{name}_Shelf_{s}", (width - 0.04, depth, 0.032), to_world(0, 0, sz), (0, 0, rot_z), mats["wood_warm"], col)

    # Populate books on each shelf using a single merged bmesh per material? Keep simple boxes (fast & crisp)
    for s in range(n_shelves):
        base_z = 0.068 + s * shelf_step
        cursor_x = -width * 0.5 + 0.065
        max_x = width * 0.5 - 0.065
        b_idx = 0
        while cursor_x < max_x - 0.06:
            if rng.random() < 0.10:
                cursor_x += rng.uniform(0.06, 0.14)
                continue
            bw = rng.uniform(0.032, 0.062)
            bh = rng.uniform(shelf_step * 0.55, shelf_step * 0.84)
            bd = rng.uniform(depth * 0.62, depth * 0.84)
            lean = rng.uniform(-0.08, 0.08) if rng.random() < 0.18 else 0.0
            bx = cursor_x + bw * 0.5
            bm_mat = rng.choice(book_mats)
            add_box(
                f"{name}_Bk_{s}_{b_idx}",
                (bw, bd, bh),
                to_world(bx, depth * 0.5 - 0.04 - bd * 0.5, base_z + bh * 0.5),
                (0.0, lean, rot_z),
                bm_mat,
                col,
                bevel=0.003,
            )
            cursor_x += bw + 0.004
            b_idx += 1


def build_upright_piano(loc, rot_z, mats, col):
    """Detailed vintage wooden upright piano + matching bench for 2F gallery."""
    cx, cy, cz = loc
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def tw(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

    # Main upper cabinet
    add_box("Piano_Body", (1.36, 0.36, 1.18), tw(0, 0.10, 0.59), (0, 0, rot_z), mats["wood_dark"], col, bevel=0.012)
    add_box("Piano_TopCap", (1.42, 0.42, 0.05), tw(0, 0.10, 1.20), (0, 0, rot_z), mats["wood_dark"], col, bevel=0.01)
    # Keybed protruding forward (-Y local)
    add_box("Piano_Keybed", (1.36, 0.28, 0.09), tw(0, -0.18, 0.72), (0, 0, rot_z), mats["wood_dark"], col, bevel=0.008)
    # Front support legs
    for sx in (-0.60, 0.60):
        add_box(f"Piano_Leg_{sx:.1f}", (0.07, 0.09, 0.68), tw(sx, -0.26, 0.34), (0, 0, rot_z), mats["wood_dark"], col, bevel=0.006)
    # Keyboard white strip + black sharp clusters
    add_box("Piano_WhiteKeys", (1.20, 0.16, 0.035), tw(0, -0.19, 0.78), (0, 0, rot_z), mats["piano_white_key"], col)
    for k in range(28):
        if k % 7 in (0, 1, 3, 4, 5):
            kx = -0.56 + k * 0.041
            add_box(f"Piano_BKey_{k}", (0.022, 0.09, 0.028), tw(kx, -0.15, 0.805), (0, 0, rot_z), mats["piano_black_key"], col)
    # Sheet music stand + open music sheet
    add_box("Piano_MusicStand", (0.58, 0.03, 0.24), tw(0, -0.09, 0.96), (0.24, 0, rot_z), mats["wood_warm"], col)
    add_box("Piano_SheetL", (0.20, 0.01, 0.24), tw(-0.11, -0.105, 0.97), (0.24, 0, rot_z + 0.08), mats["paper_pages"], col)
    add_box("Piano_SheetR", (0.20, 0.01, 0.24), tw(0.11, -0.105, 0.97), (0.24, 0, rot_z - 0.08), mats["paper_pages"], col)
    # Brass pedals
    for px in (-0.09, 0.0, 0.09):
        add_box(f"Piano_Pedal_{px:.2f}", (0.03, 0.10, 0.02), tw(px, -0.11, 0.07), (0, 0, rot_z), mats["brass"], col)
    # Piano bench
    add_box("Piano_BenchTop", (0.76, 0.34, 0.07), tw(0, -0.68, 0.46), (0, 0, rot_z), mats["wood_warm"], col, bevel=0.01)
    add_box("Piano_BenchCushion", (0.72, 0.30, 0.04), tw(0, -0.68, 0.51), (0, 0, rot_z), mats["fabric_teal"], col, bevel=0.012)
    for lx in (-0.32, 0.32):
        for ly in (-0.12, 0.12):
            add_box(f"BenchLeg_{lx:.1f}_{ly:.1f}", (0.045, 0.045, 0.44), tw(lx, -0.68 + ly, 0.22), (0, 0, rot_z), mats["wood_dark"], col)


def build_bookstore(mats):
    col = ensure_collection("02_Bookstore")

    w_bldg = BLDG_X1 - BLDG_X0   # 5.0
    d_bldg = BLDG_Y1 - BLDG_Y0   # 4.8
    mid_x = 0.5 * (BLDG_X0 + BLDG_X1)  # 1.90
    mid_y = 0.5 * (BLDG_Y0 + BLDG_Y1)  # 2.00

    # ============================================================
    # 1. STRUCTURAL SLABS, WALLS & COLUMNS
    # ============================================================
    # Ground floor raised plinth + warm timber floor
    add_box("Bldg_BaseSlab", (w_bldg + 0.16, d_bldg + 0.16, 0.12), (mid_x, mid_y, Z_GROUND + 0.06), mat=mats["concrete_trim"], col=col, bevel=0.015)
    add_box("Bldg_1F_WoodFloor", (w_bldg - 0.16, d_bldg - 0.16, 0.04), (mid_x, mid_y, Z_FLOOR1 + 0.01), mat=mats["wood_light"], col=col)

    # Interior circular stone planter ring around tree trunk on 1F
    add_cylinder("Atrium_1F_Planter", 1.05, 0.40, (TREE_CX, TREE_CY, Z_FLOOR1 + 0.20), segments=28, mat=mats["concrete_trim"], col=col, bevel=0.02)
    add_cylinder("Atrium_1F_Soil", 0.92, 0.36, (TREE_CX, TREE_CY, Z_FLOOR1 + 0.23), segments=24, mat=mats["grass_soil"], col=col)

    # 2nd Floor Slab with circular tree cutout (radius = 1.02m)
    make_slab_with_hole(
        "Bldg_2F_Slab", BLDG_X0 - 0.06, BLDG_X1 + 0.06, BLDG_Y0 - 0.06, BLDG_Y1 + 0.06,
        Z_FLOOR2 - 0.22, Z_FLOOR2, TREE_CX, TREE_CY, 1.02, mats["concrete_wall"], col,
    )
    # 2nd floor thin wood overlay around atrium
    make_slab_with_hole(
        "Bldg_2F_WoodFloor", BLDG_X0 + 0.08, BLDG_X1 - 0.08, BLDG_Y0 + 0.08, BLDG_Y1 - 0.08,
        Z_FLOOR2, Z_FLOOR2 + 0.035, TREE_CX, TREE_CY, 1.04, mats["wood_light"], col,
    )
    # Wooden circular railing ring around 2F tree atrium
    segs_ring = 24
    ring_r = 1.12
    ring_pts = [(TREE_CX + ring_r * math.cos(i * math.tau / segs_ring), TREE_CY + ring_r * math.sin(i * math.tau / segs_ring), Z_FLOOR2 + 0.88) for i in range(segs_ring + 1)]
    add_tube_curve("Atrium_2F_Handrail", ring_pts, radius=0.032, mat=mats["wood_warm"], col=col)
    for i in range(12):
        a = i * math.tau / 12
        add_cylinder(
            f"Atrium_2F_Post_{i}", 0.022, 0.86,
            (TREE_CX + ring_r * math.cos(a), TREE_CY + ring_r * math.sin(a), Z_FLOOR2 + 0.44),
            segments=10, mat=mats["metal_frame"], col=col,
        )

    # Roof Slab with wide circular tree atrium cutout (radius = 1.65m so sculptural boughs show clearly!)
    make_slab_with_hole(
        "Bldg_Roof_Slab", BLDG_X0 - 0.12, BLDG_X1 + 0.12, BLDG_Y0 - 0.12, BLDG_Y1 + 0.12,
        Z_ROOF - 0.22, Z_ROOF, TREE_CX, TREE_CY, 1.65, mats["concrete_wall"], col,
    )
    # Roof parapet walls (back walls taller, front rim slim & low so tree boughs + roof foliage shine!)
    add_box("Parapet_BackX", (0.18, d_bldg + 0.24, 0.44), (BLDG_X1 + 0.03, mid_y, Z_ROOF + 0.20), mat=mats["concrete_wall"], col=col, bevel=0.015)
    add_box("Parapet_BackY", (w_bldg + 0.24, 0.18, 0.44), (mid_x, BLDG_Y1 + 0.03, Z_ROOF + 0.20), mat=mats["concrete_wall"], col=col, bevel=0.015)
    add_box("Parapet_FrontX", (0.14, d_bldg + 0.18, 0.18), (BLDG_X0 - 0.04, mid_y, Z_ROOF + 0.08), mat=mats["concrete_trim"], col=col, bevel=0.015)
    add_box("Parapet_FrontY", (w_bldg + 0.18, 0.14, 0.18), (mid_x, BLDG_Y0 - 0.04, Z_ROOF + 0.08), mat=mats["concrete_trim"], col=col, bevel=0.015)

    # Back Solid Structural Walls (+X back-right and +Y back-left) with warm interior plaster
    add_box("Wall_BackX_1F", (0.24, d_bldg, Z_FLOOR2 - Z_GROUND), (BLDG_X1 - 0.12, mid_y, 0.5 * (Z_GROUND + Z_FLOOR2)), mat=mats["concrete_wall"], col=col, bevel=0.015)
    add_box("Wall_BackX_2F", (0.24, d_bldg - 1.45, Z_ROOF - Z_FLOOR2), (BLDG_X1 - 0.12, mid_y + 0.72, 0.5 * (Z_FLOOR2 + Z_ROOF)), mat=mats["concrete_wall"], col=col, bevel=0.015)
    add_box("Wall_BackY_Full", (w_bldg, 0.24, Z_ROOF - Z_GROUND), (mid_x, BLDG_Y1 - 0.12, 0.5 * (Z_GROUND + Z_ROOF)), mat=mats["concrete_wall"], col=col, bevel=0.015)
    add_box("Plaster_BackX", (0.04, d_bldg - 0.4, Z_ROOF - Z_FLOOR1 - 0.3), (BLDG_X1 - 0.26, mid_y, 0.5 * (Z_FLOOR1 + Z_ROOF)), mat=mats["interior_plaster"], col=col)
    add_box("Plaster_BackY", (w_bldg - 0.4, 0.04, Z_ROOF - Z_FLOOR1 - 0.3), (mid_x, BLDG_Y1 - 0.26, 0.5 * (Z_FLOOR1 + Z_ROOF)), mat=mats["interior_plaster"], col=col)

    # Structural Columns: full height on back corners, 1F concrete + sleek slim dark steel on 2F front corner so 2F interior & tree trunk read completely unobstructed!
    for idx, (px, py) in enumerate([(BLDG_X0 + 0.14, BLDG_Y1 - 0.14), (BLDG_X1 - 0.14, BLDG_Y0 + 0.14)]):
        add_box(f"Struct_Col_Full_{idx}", (0.24, 0.24, Z_ROOF - Z_GROUND), (px, py, 0.5 * (Z_GROUND + Z_ROOF)), mat=mats["concrete_wall"], col=col, bevel=0.015)
    # 1F front corner & mid columns
    for idx, (px, py) in enumerate([(BLDG_X0 + 0.14, BLDG_Y0 + 0.14), (BLDG_X0 + 0.14, 1.95), (1.95, BLDG_Y0 + 0.14)]):
        add_box(f"Struct_Col_1F_{idx}", (0.24, 0.24, Z_FLOOR2 - Z_GROUND), (px, py, 0.5 * (Z_GROUND + Z_FLOOR2)), mat=mats["concrete_wall"], col=col, bevel=0.015)
    # 2F sleek dark architectural steel corner column (keeps wide open cutaway view of tree trunk & piano!)
    add_box("Struct_Col_2F_Corner", (0.11, 0.11, Z_ROOF - Z_FLOOR2), (BLDG_X0 + 0.10, BLDG_Y0 + 0.10, 0.5 * (Z_FLOOR2 + Z_ROOF)), mat=mats["metal_frame"], col=col, bevel=0.008)

    # Partial low knee-walls on front-right (-Y) 1F, and ultra-slim sill curbs on 2F
    add_box("KneeWall_1F_FrontY", (w_bldg - 0.2, 0.18, 0.62), (mid_x, BLDG_Y0 + 0.10, Z_FLOOR1 + 0.31), mat=mats["concrete_wall"], col=col, bevel=0.012)
    add_box("KneeWall_1F_WoodCap", (w_bldg - 0.15, 0.24, 0.05), (mid_x, BLDG_Y0 + 0.10, Z_FLOOR1 + 0.64), mat=mats["wood_warm"], col=col, bevel=0.008)
    add_box("KneeWall_2F_FrontX", (0.14, d_bldg - 0.2, 0.22), (BLDG_X0 + 0.10, mid_y, Z_FLOOR2 + 0.11), mat=mats["concrete_wall"], col=col, bevel=0.01)
    add_box("KneeWall_2F_FrontY", (w_bldg - 0.2, 0.14, 0.22), (mid_x, BLDG_Y0 + 0.10, Z_FLOOR2 + 0.11), mat=mats["concrete_wall"], col=col, bevel=0.01)

    # ============================================================
    # 2. FLOOR-TO-CEILING GLASS CURTAIN WALLS & WOOD/METAL MULLIONS
    # ============================================================
    # 1F Front-Left (-X) storefront: open wooden entrance door in middle + display windows left & right
    # Left display bay (Y in [2.35, 4.15])
    add_box("Glass_1F_Left", (0.03, 1.85, 2.35), (BLDG_X0 + 0.10, 3.22, Z_FLOOR1 + 1.48), mat=mats["glass"], col=col)
    add_box("WindowSill_1F_Left", (0.24, 1.92, 0.36), (BLDG_X0 + 0.10, 3.22, Z_FLOOR1 + 0.18), mat=mats["wood_warm"], col=col, bevel=0.01)
    # Entrance door frame (Y in [0.85, 2.15]) - slightly ajar welcoming glass-wood door!
    add_box("Door_Frame_Top", (0.12, 1.38, 0.08), (BLDG_X0 + 0.10, 1.50, Z_FLOOR1 + 2.32), mat=mats["wood_dark"], col=col)
    add_box("Door_Leaf_Fixed", (0.06, 0.62, 2.26), (BLDG_X0 + 0.10, 1.82, Z_FLOOR1 + 1.15), mat=mats["wood_warm"], col=col, bevel=0.006)
    add_box("Door_Leaf_Glass1", (0.07, 0.44, 1.42), (BLDG_X0 + 0.10, 1.82, Z_FLOOR1 + 1.44), mat=mats["glass"], col=col)
    # Slightly open door leaf
    add_box("Door_Leaf_Open", (0.06, 0.62, 2.26), (BLDG_X0 + 0.26, 1.12, Z_FLOOR1 + 1.15), (0, 0, -0.42), mat=mats["wood_warm"], col=col, bevel=0.006)
    add_box("Door_Handle", (0.03, 0.03, 0.36), (BLDG_X0 + 0.02, 1.56, Z_FLOOR1 + 1.05), mat=mats["brass"], col=col)
    # Right storefront bay (Y in [-0.15, 0.82])
    add_box("Glass_1F_Right", (0.03, 0.96, 2.35), (BLDG_X0 + 0.10, 0.34, Z_FLOOR1 + 1.48), mat=mats["glass"], col=col)
    add_box("WindowSill_1F_Right", (0.24, 1.02, 0.36), (BLDG_X0 + 0.10, 0.34, Z_FLOOR1 + 0.18), mat=mats["wood_warm"], col=col, bevel=0.01)

    # 1F Front-Right (-Y) large café windows above knee wall
    add_box("Glass_1F_FrontY", (w_bldg - 0.36, 0.03, 2.02), (mid_x, BLDG_Y0 + 0.10, Z_FLOOR1 + 1.66), mat=mats["glass"], col=col)
    for mx in (-0.30, 0.82, 2.00, 3.15, 4.15):
        add_box(f"Mullion_1F_Y_{mx:.1f}", (0.06, 0.08, 2.08), (mx, BLDG_Y0 + 0.10, Z_FLOOR1 + 1.66), mat=mats["metal_frame"], col=col)
    add_box("Transom_1F_Y", (w_bldg - 0.30, 0.08, 0.06), (mid_x, BLDG_Y0 + 0.10, Z_FLOOR1 + 2.30), mat=mats["metal_frame"], col=col)

    # 2F Front-Left (-X) & Front-Right (-Y) wide panoramic gallery glass (fewer slim mullions so trunk & piano pop!)
    add_box("Glass_2F_FrontX", (0.02, d_bldg - 0.32, 2.34), (BLDG_X0 + 0.10, mid_y, Z_FLOOR2 + 1.40), mat=mats["glass"], col=col)
    add_box("Glass_2F_FrontY", (w_bldg - 0.32, 0.02, 2.34), (mid_x, BLDG_Y0 + 0.10, Z_FLOOR2 + 1.40), mat=mats["glass"], col=col)
    for my in (1.15, 2.85):
        add_box(f"Mullion_2F_X_{my:.1f}", (0.05, 0.045, 2.38), (BLDG_X0 + 0.10, my, Z_FLOOR2 + 1.40), mat=mats["metal_frame"], col=col)
    for mx in (1.15, 2.85):
        add_box(f"Mullion_2F_Y_{mx:.1f}", (0.045, 0.05, 2.38), (mx, BLDG_Y0 + 0.10, Z_FLOOR2 + 1.40), mat=mats["metal_frame"], col=col)
    add_box("Transom_2F_X", (0.06, d_bldg - 0.28, 0.05), (BLDG_X0 + 0.10, mid_y, Z_FLOOR2 + 2.55), mat=mats["metal_frame"], col=col)
    add_box("Transom_2F_Y", (w_bldg - 0.28, 0.06, 0.05), (mid_x, BLDG_Y0 + 0.10, Z_FLOOR2 + 2.55), mat=mats["metal_frame"], col=col)

    # ============================================================
    # 3. SIGNBOARDS & EMERALD AWNING (SIGNATURE VISUAL IDENTITY!)
    # ============================================================
    # Main emerald fascia signboard along -X (Storefront facing car & bottom-left road)
    add_box("Sign_Box_Main", (0.14, 4.55, 0.72), (BLDG_X0 - 0.06, mid_y, Z_FLOOR2 - 0.02), mat=mats["metal_green"], col=col, bevel=0.015)
    # UV Panel facing -X: local -Y rotated +90 deg around Z? Let's verify:
    # Local quad normal is (0, -1, 0). Rotating by -pi/2 around Z turns (0, -1, 0) -> (-1, 0, 0) AND local +X -> (0, -1, 0)!
    # Wait: if local +X goes to (0, -1, 0), text reads from +Y (left on screen!) to -Y (right on screen!) YES!!
    # Let's double check! From camera at (-22, -22, 19):
    # Left of building is (-0.6, +4.4), right of building front is (-0.6, -0.4).
    # So reading Left->Right across the -X facade means going from +Y toward -Y, which is direction (0, -1, 0)!
    # Under rot_z = -pi/2: local +X = (cos(-90), sin(-90), 0) = (0, -1, 0). Local -Y = (-sin(-90), cos(-90), 0) = (+1, 0, 0)... WAIT!
    # Check rotation matrix Rz(theta):
    # (1, 0) -> (cos t, sin t)
    # (0, 1) -> (-sin t, cos t)
    # So (0, -1) -> (sin t, -cos t)
    # We want local +X -> (0, -1) => cos t = 0, sin t = -1 => t = -pi/2.
    # Then local (0, -1) -> (-1, 0) = -X!! BINGO!! Text faces -X AND reads left-to-right from +Y to -Y!
    add_uv_panel(
        "Sign_Face_Main", 4.46, 0.64,
        loc=(BLDG_X0 - 0.138, mid_y, Z_FLOOR2 - 0.02),
        rot=(0.0, 0.0, -math.pi / 2),
        mat=mats["signboard_main"], col=col,
    )
    # Small warm brass gooseneck lamps illuminating the signboard
    for ly in (0.45, 2.00, 3.55):
        add_tube_curve(
            f"Sign_LampArm_{ly:.1f}",
            [(BLDG_X0 - 0.08, ly, Z_FLOOR2 + 0.42), (BLDG_X0 - 0.36, ly, Z_FLOOR2 + 0.48), (BLDG_X0 - 0.44, ly, Z_FLOOR2 + 0.34)],
            radius=0.018, mat=mats["brass"], col=col,
        )
        add_cylinder(f"Sign_LampShade_{ly:.1f}", 0.09, 0.08, (BLDG_X0 - 0.44, ly, Z_FLOOR2 + 0.30), radius2=0.03, mat=mats["metal_green"], col=col)
        add_cylinder(f"Sign_LampBulb_{ly:.1f}", 0.04, 0.04, (BLDG_X0 - 0.44, ly, Z_FLOOR2 + 0.27), mat=mats["warm_lamp"], col=col)

    # Secondary signboard on -Y facade (facing bottom-right street & bus stop)
    # Reading Left->Right on -Y facade from camera (-22, -22): Left is (-0.6, -0.4), Right is (+4.4, -0.4) => direction (+1, 0, 0) = local +X! Normal = (0, -1, 0) = local -Y! So rot_z = 0!
    add_box("Sign_Box_Side", (2.65, 0.14, 0.64), (1.75, BLDG_Y0 - 0.06, Z_FLOOR2 - 0.02), mat=mats["metal_green"], col=col, bevel=0.015)
    add_uv_panel(
        "Sign_Face_Side", 2.56, 0.56,
        loc=(1.75, BLDG_Y0 - 0.138, Z_FLOOR2 - 0.02),
        rot=(0.0, 0.0, 0.0),
        mat=mats["signboard_side"], col=col,
    )

    # Sloped Striped Canvas Awning along -X Storefront (below main signboard)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    y_a0, y_a1 = BLDG_Y0 + 0.05, BLDG_Y1 - 0.05
    x_top, z_top = BLDG_X0 - 0.02, Z_FLOOR2 - 0.40
    x_bot, z_bot = BLDG_X0 - 0.96, Z_FLOOR2 - 0.82
    z_val = z_bot - 0.18
    # Build scalloped overhang segments
    n_seg = 12
    for i in range(n_seg):
        t0, t1 = i / n_seg, (i + 1) / n_seg
        ya = y_a0 + t0 * (y_a1 - y_a0)
        yb = y_a0 + t1 * (y_a1 - y_a0)
        v0 = bm.verts.new((x_top, ya, z_top))
        v1 = bm.verts.new((x_top, yb, z_top))
        v2 = bm.verts.new((x_bot, yb, z_bot))
        v3 = bm.verts.new((x_bot, ya, z_bot))
        f = bm.faces.new((v0, v1, v2, v3))
        for lp, uv in zip(f.loops, [(t0 * 2.0, 1.0), (t1 * 2.0, 1.0), (t1 * 2.0, 0.15), (t0 * 2.0, 0.15)]):
            lp[uv_layer].uv = uv
        # Front valance drop
        v4 = bm.verts.new((x_bot, yb, z_val))
        v5 = bm.verts.new((x_bot, ya, z_val))
        f2 = bm.faces.new((v3, v2, v4, v5))
        for lp, uv in zip(f2.loops, [(t0 * 2.0, 0.15), (t1 * 2.0, 0.15), (t1 * 2.0, 0.0), (t0 * 2.0, 0.0)]):
            lp[uv_layer].uv = uv
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_aw = bpy.data.meshes.new("Storefront_Awning")
    bm.to_mesh(mesh_aw)
    bm.free()
    obj_aw = bpy.data.objects.new("Storefront_Awning", mesh_aw)
    obj_aw.data.materials.append(mats["awning_fabric"])
    col.objects.link(obj_aw)
    # Give awning slight thickness via Solidify modifier
    mod_sol = obj_aw.modifiers.new("Solidify", "SOLIDIFY")
    mod_sol.thickness = 0.025
    # Awning iron support struts
    for sy in (BLDG_Y0 + 0.25, 1.95, BLDG_Y1 - 0.25):
        add_tube_curve(
            f"Awning_Strut_{sy:.1f}",
            [(BLDG_X0 - 0.02, sy, Z_FLOOR2 - 1.15), (BLDG_X0 - 0.86, sy, z_bot + 0.02)],
            radius=0.018, mat=mats["metal_frame"], col=col,
        )
    # Cozy warm cafe string lights draped gracefully under the emerald awning front edge!
    n_bulbs = 11
    for i in range(n_bulbs):
        t = i / (n_bulbs - 1)
        by = (BLDG_Y0 + 0.18) + t * ((BLDG_Y1 - 0.18) - (BLDG_Y0 + 0.18))
        sag = 0.08 * math.sin((t * 3.0) * math.pi) ** 2
        add_cylinder(f"Awning_StringBulb_{i}", 0.024, 0.036, (x_bot + 0.05, by, z_val - 0.03 - sag), mat=mats["warm_lamp"], col=col)
    # Warm string light bulbs along the 2F balcony outer handrail
    for i in range(6):
        t = i / 5.0
        by = -0.35 + t * 1.60
        add_cylinder(f"Balcony_Bulb_{i}", 0.022, 0.034, (5.30, by, Z_FLOOR2 + 0.85 - 0.04 * math.sin(t * math.pi)), mat=mats["warm_lamp"], col=col)
    # Architectural brass wall sconce & circular bullseye frame on upper right exterior concrete wall (+X) so Alt view shines!
    add_cylinder("BackWall_Bullseye_Rim", 0.44, 0.10, (BLDG_X1 + 0.02, 2.75, Z_FLOOR2 + 1.45), (0, math.pi / 2, 0), segments=28, mat=mats["wood_warm"], col=col, bevel=0.015)
    add_cylinder("BackWall_Bullseye_Glass", 0.36, 0.12, (BLDG_X1 + 0.02, 2.75, Z_FLOOR2 + 1.45), (0, math.pi / 2, 0), segments=24, mat=mats["warm_lamp"], col=col)
    add_cylinder("BackWall_Sconce", 0.07, 0.14, (BLDG_X1 + 0.06, 0.85, Z_FLOOR2 + 1.65), mat=mats["brass"], col=col)
    add_cylinder("BackWall_SconceBulb", 0.05, 0.07, (BLDG_X1 + 0.06, 0.85, Z_FLOOR2 + 1.56), mat=mats["warm_lamp"], col=col)

    # ============================================================
    # 4. RIGHT-SIDE OUTDOOR WOODEN BALCONY BRIDGE & STAIRCASE (2F)
    # ============================================================
    # Cantilevered timber balcony extending on the +X / -Y right corner (X in [3.2, 5.25], Y in [-0.4, 1.35])
    bal_x, bal_y = 4.82, 0.45
    add_box("Balcony_Deck", (1.05, 1.85, 0.12), (bal_x, bal_y, Z_FLOOR2 - 0.04), mat=mats["wood_warm"], col=col, bevel=0.01)
    # Steel brackets underneath
    for by in (-0.25, 1.15):
        add_tube_curve(
            f"Balcony_Brace_{by:.1f}",
            [(BLDG_X1, by, Z_FLOOR2 - 0.95), (bal_x + 0.35, by, Z_FLOOR2 - 0.08)],
            radius=0.032, mat=mats["metal_frame"], col=col,
        )
    # Wooden railing around balcony perimeter
    rail_z = Z_FLOOR2 + 0.92
    add_box("Balcony_Rail_Outer", (0.06, 1.85, 0.06), (bal_x + 0.48, bal_y, rail_z), mat=mats["wood_warm"], col=col, bevel=0.008)
    add_box("Balcony_Rail_Back", (1.02, 0.06, 0.06), (bal_x, bal_y + 0.88, rail_z), mat=mats["wood_warm"], col=col, bevel=0.008)
    add_box("Balcony_Rail_Mid1", (0.03, 1.85, 0.03), (bal_x + 0.48, bal_y, rail_z - 0.40), mat=mats["metal_frame"], col=col)
    add_box("Balcony_Rail_Mid2", (1.02, 0.03, 0.03), (bal_x, bal_y + 0.88, rail_z - 0.40), mat=mats["metal_frame"], col=col)
    for py in (-0.42, 0.15, 0.72, 1.32):
        add_box(f"Balcony_Post_{py:.2f}", (0.055, 0.055, 0.96), (bal_x + 0.48, py, Z_FLOOR2 + 0.44), mat=mats["wood_dark"], col=col)
    # Short decorative wooden bridge/stair leading down from balcony front toward right-side sidewalk
    n_steps = 11
    for i in range(n_steps):
        t = i / (n_steps - 1)
        sx = bal_x + 0.10
        sy = -0.58 - i * 0.13
        sz = (Z_FLOOR2 - 0.14) - t * (Z_FLOOR2 - Z_GROUND - 0.25)
        add_box(f"ExtStair_Step_{i}", (0.72, 0.22, 0.045), (sx, sy, sz), mat=mats["wood_warm"], col=col, bevel=0.006)
    # Stair stringers + handrail
    for off_x in (-0.34, 0.34):
        add_tube_curve(
            f"ExtStair_Stringer_{off_x:.2f}",
            [(bal_x + 0.10 + off_x, -0.45, Z_FLOOR2 - 0.06), (bal_x + 0.10 + off_x, -1.96, Z_GROUND + 0.08)],
            radius=0.035, mat=mats["metal_frame"], col=col,
        )
        add_tube_curve(
            f"ExtStair_Handrail_{off_x:.2f}",
            [(bal_x + 0.10 + off_x, -0.45, Z_FLOOR2 + 0.90), (bal_x + 0.10 + off_x, -1.96, Z_GROUND + 0.98)],
            radius=0.025, mat=mats["wood_warm"], col=col,
        )

    # ============================================================
    # 5. FIRST FLOOR INTERIOR (COFFEE COUNTER, BOOKSHELVES, TABLES, LAMPS)
    # ============================================================
    # Tall wall bookshelves along +Y back wall & +X back wall
    build_bookshelf("Shelf_1F_BackY_L", (0.55, BLDG_Y1 - 0.46, Z_FLOOR1 + 0.02), 0.0, 1.75, 2.35, 0.34, mats, col, seed=21)
    build_bookshelf("Shelf_1F_BackY_R", (2.85, BLDG_Y1 - 0.46, Z_FLOOR1 + 0.02), 0.0, 1.95, 2.35, 0.34, mats, col, seed=22)
    build_bookshelf("Shelf_1F_BackX", (BLDG_X1 - 0.46, 2.85, Z_FLOOR1 + 0.02), -math.pi / 2, 1.80, 2.35, 0.34, mats, col, seed=23)

    # Coffee Bar Counter near front-right interior (visible through -Y windows!)
    add_box("Coffee_Counter_Base", (2.15, 0.68, 0.95), (2.75, 0.55, Z_FLOOR1 + 0.48), mat=mats["wood_warm"], col=col, bevel=0.015)
    add_box("Coffee_Counter_Top", (2.25, 0.78, 0.06), (2.75, 0.55, Z_FLOOR1 + 0.98), mat=mats["wood_dark"], col=col, bevel=0.012)
    # Vintage espresso machine + coffee cups on counter
    add_box("Espresso_Body", (0.52, 0.38, 0.38), (3.18, 0.55, Z_FLOOR1 + 1.20), mat=mats["metal_silver"], col=col, bevel=0.015)
    add_box("Espresso_Top", (0.48, 0.34, 0.08), (3.18, 0.55, Z_FLOOR1 + 1.42), mat=mats["brass"], col=col, bevel=0.01)
    for cx_cup in (2.15, 2.30, 2.48):
        add_cylinder(f"Coffee_Cup_{cx_cup:.2f}", 0.042, 0.085, (cx_cup, 0.48, Z_FLOOR1 + 1.055), mat=mats["ceramic_cream"], col=col)
    # Pastry glass cloche
    add_cylinder("Pastry_Tray", 0.16, 0.025, (2.68, 0.52, Z_FLOOR1 + 1.025), mat=mats["wood_light"], col=col)
    add_cylinder("Pastry_Dome", 0.14, 0.15, (2.68, 0.52, Z_FLOOR1 + 1.11), radius2=0.10, mat=mats["glass"], col=col)

    # Reading Table & Stools near front-left window
    add_cylinder("Cafe_Table1_Top", 0.42, 0.04, (0.35, 0.65, Z_FLOOR1 + 0.74), mat=mats["wood_warm"], col=col, bevel=0.008)
    add_cylinder("Cafe_Table1_Leg", 0.04, 0.72, (0.35, 0.65, Z_FLOOR1 + 0.36), mat=mats["metal_frame"], col=col)
    add_cylinder("Cafe_Table1_Foot", 0.24, 0.03, (0.35, 0.65, Z_FLOOR1 + 0.02), mat=mats["metal_frame"], col=col)
    # Open book + ceramic mug on table
    add_box("Table1_Book", (0.24, 0.18, 0.025), (0.28, 0.60, Z_FLOOR1 + 0.775), (0, 0, 0.35), mats["paper_pages"], col)
    add_cylinder("Table1_Mug", 0.038, 0.075, (0.48, 0.72, Z_FLOOR1 + 0.80), mat=mats["terracotta"], col=col)
    for sx, sy in [(0.05, 0.25), (0.72, 0.95)]:
        add_cylinder(f"Stool_Seat_{sx:.2f}", 0.17, 0.04, (sx, sy, Z_FLOOR1 + 0.46), mat=mats["wood_light"], col=col, bevel=0.006)
        add_cylinder(f"Stool_Leg_{sx:.2f}", 0.028, 0.44, (sx, sy, Z_FLOOR1 + 0.23), mat=mats["metal_frame"], col=col)

    # Hanging warm pendant lamps over coffee counter & entrance
    for px, py in [(2.25, 0.55), (3.15, 0.55), (0.45, 0.70), (0.40, 2.75)]:
        add_cylinder(f"Pend1_Cord_{px:.1f}_{py:.1f}", 0.008, 0.75, (px, py, Z_FLOOR2 - 0.58), mat=mats["wire_dark"], col=col)
        add_cylinder(f"Pend1_Shade_{px:.1f}_{py:.1f}", 0.14, 0.12, (px, py, Z_FLOOR2 - 0.98), radius2=0.04, mat=mats["brass"], col=col)
        add_cylinder(f"Pend1_Bulb_{px:.1f}_{py:.1f}", 0.055, 0.06, (px, py, Z_FLOOR2 - 1.03), mat=mats["warm_lamp"], col=col)

    # Window Art Posters visible from street
    add_uv_panel("Poster_1F_Win1", 0.48, 0.68, (BLDG_X0 + 0.15, 3.65, Z_FLOOR1 + 1.55), (0, 0, -math.pi / 2), mats["poster_autumn"], col)
    add_uv_panel("Poster_1F_Win2", 0.48, 0.68, (0.18, BLDG_Y0 + 0.15, Z_FLOOR1 + 1.55), (0, 0, 0.0), mats["poster_vinyl"], col)

    # ============================================================
    # 6. SECOND FLOOR INTERIOR (PIANO, BOOKSHELVES, ARMCHAIR, VINYL)
    # ============================================================
    # Upright piano positioned cleanly in front-left 2F gallery (clear of tree hole & super visible!)
    build_upright_piano((0.18, 3.15, Z_FLOOR2 + 0.035), -math.pi / 2 + 0.15, mats, col)

    # Tall 2F bookshelves lining back walls
    build_bookshelf("Shelf_2F_BackY", (2.35, BLDG_Y1 - 0.46, Z_FLOOR2 + 0.035), 0.0, 2.65, 2.15, 0.34, mats, col, seed=31)
    build_bookshelf("Shelf_2F_BackX", (BLDG_X1 - 0.46, 2.85, Z_FLOOR2 + 0.035), -math.pi / 2, 1.95, 2.15, 0.34, mats, col, seed=32)

    # Cozy mustard armchair + small round wood coffee table near front-right 2F window
    add_box("Armchair_Seat", (0.72, 0.70, 0.24), (2.95, 0.55, Z_FLOOR2 + 0.30), (0, 0, -0.58), mats["fabric_mustard"], col, bevel=0.05)
    add_box("Armchair_Back", (0.72, 0.22, 0.62), (3.12, 0.82, Z_FLOOR2 + 0.62), (0.16, 0, -0.58), mats["fabric_mustard"], col, bevel=0.05)
    add_box("Armchair_ArmL", (0.16, 0.66, 0.36), (2.66, 0.75, Z_FLOOR2 + 0.46), (0, 0, -0.58), mats["fabric_mustard"], col, bevel=0.04)
    add_box("Armchair_ArmR", (0.16, 0.66, 0.36), (3.24, 0.35, Z_FLOOR2 + 0.46), (0, 0, -0.58), mats["fabric_mustard"], col, bevel=0.04)
    add_cylinder("Table_2F_Top", 0.34, 0.035, (2.25, 0.28, Z_FLOOR2 + 0.52), mat=mats["wood_warm"], col=col, bevel=0.008)
    add_cylinder("Table_2F_Leg", 0.032, 0.50, (2.25, 0.28, Z_FLOOR2 + 0.26), mat=mats["metal_frame"], col=col)
    # Vinyl console & turntable near front-left corner
    add_box("Vinyl_Cabinet", (0.95, 0.42, 0.68), (0.35, 0.35, Z_FLOOR2 + 0.37), (0, 0, 0.0), mats["wood_warm"], col, bevel=0.015)
    add_box("Turntable_Base", (0.42, 0.34, 0.06), (0.25, 0.35, Z_FLOOR2 + 0.74), mat=mats["wood_dark"], col=col, bevel=0.008)
    add_cylinder("Turntable_Vinyl", 0.14, 0.012, (0.23, 0.35, Z_FLOOR2 + 0.78), mat=mats["piano_black_key"], col=col)
    add_cylinder("Turntable_Label", 0.045, 0.015, (0.23, 0.35, Z_FLOOR2 + 0.782), mat=mats["book_ochre"], col=col)
    # Floor standing warm reading lamp beside armchair
    add_cylinder("FloorLamp_Base", 0.16, 0.03, (3.58, 0.65, Z_FLOOR2 + 0.05), mat=mats["brass"], col=col)
    add_cylinder("FloorLamp_Pole", 0.018, 1.52, (3.58, 0.65, Z_FLOOR2 + 0.80), mat=mats["brass"], col=col)
    add_cylinder("FloorLamp_Shade", 0.23, 0.26, (3.58, 0.65, Z_FLOOR2 + 1.54), radius2=0.14, mat=mats["warm_lamp"], col=col)

    # 2F ceiling warm globe lamps
    for px, py in [(0.65, 1.55), (2.55, 0.75)]:
        add_cylinder(f"Pend2_Cord_{px:.1f}", 0.008, 0.55, (px, py, Z_ROOF - 0.48), mat=mats["wire_dark"], col=col)
        add_cylinder(f"Pend2_Globe_{px:.1f}", 0.12, 0.14, (px, py, Z_ROOF - 0.78), radius2=0.12, mat=mats["warm_lamp"], col=col)

    # ============================================================
    # 7. ROOFTOP ARCHITECTURAL DETAILS (SKYLIGHT, AC UNIT, PIPES)
    # ============================================================
    # Rooftop small glass skylight frame on back-left
    add_box("Skylight_Frame", (1.25, 0.95, 0.18), (0.35, 3.65, Z_ROOF + 0.09), mat=mats["metal_frame"], col=col, bevel=0.012)
    add_box("Skylight_Glass", (1.12, 0.82, 0.04), (0.35, 3.65, Z_ROOF + 0.17), mat=mats["glass"], col=col)
    # Rooftop outdoor AC unit tucked neatly near back-right parapet
    add_box("AC_Unit_Body", (0.78, 0.34, 0.58), (3.85, 3.92, Z_ROOF + 0.31), mat=mats["concrete_trim"], col=col, bevel=0.015)
    add_cylinder("AC_Unit_Fan", 0.22, 0.04, (3.70, 3.74, Z_ROOF + 0.32), (math.pi / 2, 0, 0), mat=mats["metal_frame"], col=col)
    # Rainwater downspout running down the back-right corner
    add_cylinder("Downspout_Pipe", 0.045, Z_ROOF - Z_GROUND, (BLDG_X1 + 0.05, BLDG_Y0 + 0.05, 0.5 * (Z_ROOF + Z_GROUND)), mat=mats["metal_frame"], col=col)

    return col
